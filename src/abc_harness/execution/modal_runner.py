"""Runs the execution images in Modal Sandboxes instead of local Docker (M5.4).

It implements the same `Runner` protocol as `DockerRunner`, so tasks, tools, and the agent do not change. Every
rule of the Docker runner holds: each sandbox has no network (`block_network`), the same CPU and memory as its
container, no environment variable from the host, and a tag naming its task, so `cleanup` can find and end every
sandbox of a task. Modal also ends a sandbox on its own after the run's timeout plus `MODAL_GRACE_SECONDS`, the
backstop if the harness itself dies.

Modal builds each image from its Dockerfile in the researcher's own account and caches it there. Inputs go into a
sandbox as a tar stream on stdin, and the run directory comes back the same way.

All Modal calls go through `ModalApi`, so tests use a fake (tests/doubles/fake_modal.py) and never reach Modal.
The Modal token goes only to the Modal client (AGENTS.md hard rule 5); no key enters a sandbox.
"""

from __future__ import annotations

import io
import shlex
import shutil
import tarfile
import tempfile
import time
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol

from abc_harness.execution.runner import (
    CONTAINER_WORKDIR,
    MAX_SANDBOX_OUTPUT,
    PDF_COMMAND,
    PDF_INPUT,
    PDF_OUTPUT,
    PLOT_DATA,
    PLOT_OUTPUT,
    PLOT_SCRIPT,
    SANDBOX_SCRATCH,
    SANDBOX_SOURCE,
    RunnerError,
    RunOutcome,
)

TASK_TAG = "abc-harness-task"
APP_NAME = "abc-harness"
MODAL_GRACE_SECONDS = 300  # Modal ends a sandbox this long after its command's timeout, whatever the harness does
TIMEOUT_EXIT = 124  # what `timeout` returns when it stops a command
# The sandbox's first process. Process 1 ignores a signal it has no handler for, so an image's own default command
# (python in the BlockSim image) ignored terminate and Modal waited out its 30-second grace period. A shell that
# traps TERM stops within a second.
IDLE_ENTRYPOINT = ("sh", "-c", "trap 'exit 0' TERM; while :; do sleep 1; done")
# Modal's list prices for Sandboxes, per second: CPU per requested core (Modal's `cpu` unit), memory per GiB.
# Taken from third-party summaries on 2026-11-24; Modal's usage page is the bill. Used only to estimate spend.
USD_PER_CORE_SECOND = 0.0000394
USD_PER_GIB_SECOND = 0.0000067


NOBODY = 65534
# Docker mounts inputs read-only. A sandbox has no such mount, and root ignores file modes, so commands that must not
# change their inputs run as `nobody`, with only their output folder theirs to write.
PARALLEL_RUNS = 8  # simulation runs of one plan at once
STDIN_CHUNK = 256 * 1024  # bytes per write to a sandbox's stdin, drained after each
# Uploads and downloads count against a sandbox's lifetime, so it gets this many seconds per byte uploaded, once for the
# upload and once for a download of about the same size. 1.3 GB of scratch went past a 300 s grace in a tuning run.
TRANSFER_BYTES_PER_SECOND = 5 * 1024 * 1024


def _as_nobody(command: str, writable: str) -> str:
    return (f"chown -R {NOBODY}:{NOBODY} {writable} && "
            f"setpriv --reuid={NOBODY} --regid={NOBODY} --clear-groups env HOME=/tmp sh -c {shlex.quote(command)}")


def estimated_usd(seconds: float, cpu: float, memory_mb: int) -> float:
    return seconds * (cpu * USD_PER_CORE_SECOND + memory_mb / 1024 * USD_PER_GIB_SECOND)


class Sandbox(Protocol):
    """One running Modal sandbox."""

    def exec(self, args: list[str], stdin: bytes | None = None, workdir: str | None = None) -> tuple[int, bytes]: ...

    def terminate(self) -> None: ...


class ModalApi(Protocol):
    """The few Modal calls the runner makes."""

    def build_image(self, context: Path) -> str: ...

    def create_sandbox(self, image_id: str, cpu: float, memory_mb: int, timeout_seconds: int,
                       tags: Mapping[str, str]) -> Sandbox: ...

    def list_sandboxes(self, tags: Mapping[str, str]) -> list[Sandbox]: ...


@dataclass
class ModalRunner:
    """`images` maps each image tag the harness knows to its Docker build context."""

    api: ModalApi
    images: Mapping[str, Path]
    cpus: float = 2.0
    memory_mb: int = 4096
    pdf_cpus: float = 6.0
    pdf_memory_mb: int = 6144
    name: str = "modal"
    parallel_runs: int = PARALLEL_RUNS

    def __post_init__(self) -> None:
        self._built: dict[str, str] = {}
        self.spent_usd = 0.0  # estimated spend on every sandbox this runner started, at list prices

    def image_info(self, image: str) -> dict[str, str]:
        """Build (or take from Modal's cache) the image for a tag. A Modal image ID passes through unchanged."""
        if image.startswith("im-"):
            return {"image": image, "image_id": image}
        if image not in self._built:
            context = self.images.get(image)
            if context is None:
                raise RunnerError(f"no Dockerfile for image {image}")
            try:
                self._built[image] = self.api.build_image(context)
            except Exception as e:
                raise RunnerError(f"Modal could not build {image} from {context}: {e}") from e
        return {"image": image, "image_id": self._built[image]}

    def export(self, image: str, image_path: str, dest: Path) -> None:
        """Copy a file or folder out of the image to `dest`, as `docker cp` does."""
        with self._sandbox(image, "export", self.cpus, self.memory_mb, 120) as sandbox:
            parent, _, name = image_path.rstrip("/").rpartition("/")
            code, data = sandbox.exec(["tar", "-c", "-C", parent or "/", name])
            if code != 0:
                raise RunnerError(f"{image_path} is not in image {image}")
        with tempfile.TemporaryDirectory() as tmp:
            _untar(data, Path(tmp))
            shutil.move(str(Path(tmp) / name), dest)

    def run(
        self, image: str, task_id: str, run_id: str, workdir: Path, command: str, timeout_seconds: float
    ) -> RunOutcome:
        """One simulation run: upload the run directory, run the command, and bring the directory back."""
        started = time.monotonic()
        with self._sandbox(image, task_id, self.cpus, self.memory_mb, timeout_seconds) as sandbox:
            sandbox.exec(["mkdir", "-p", CONTAINER_WORKDIR])
            code, _ = sandbox.exec(["tar", "-x", "-C", CONTAINER_WORKDIR], stdin=_tar(workdir))
            if code != 0:
                raise RunnerError(f"could not upload {workdir.name} to the sandbox")
            code, _ = sandbox.exec(["sh", "-c", _limited(command, timeout_seconds)], workdir=CONTAINER_WORKDIR)
            _, data = sandbox.exec(["tar", "-c", "-C", CONTAINER_WORKDIR, "."])
        _untar(data, workdir)
        timed_out = code == TIMEOUT_EXIT
        return RunOutcome(None if timed_out else code, timed_out, time.monotonic() - started)

    def sandbox(
        self, image: str, task_id: str, name: str, source_dir: Path, scratch_dir: Path, command: str,
        timeout_seconds: float,
    ) -> RunOutcome:
        """Sandbox exec: the edited source at /work/src that the command cannot change, scratch writable."""
        uploads = {SANDBOX_SOURCE: _tar(source_dir), SANDBOX_SCRATCH: _tar(scratch_dir)}
        outcome, data = self._capture(image, task_id, self.cpus, self.memory_mb, timeout_seconds, uploads,
                                      _as_nobody(command, SANDBOX_SCRATCH), SANDBOX_SCRATCH, SANDBOX_SCRATCH)  # fmt: skip
        _replace_with(scratch_dir, data)
        return outcome

    def convert_pdf(self, image: str, task_id: str, name: str, pdf: Path, out_dir: Path,
                    timeout_seconds: float) -> RunOutcome:  # fmt: skip
        """Parse one PDF with the parser image; its output folder comes back to `out_dir`."""
        parent = PDF_INPUT.rsplit("/", 1)[0]
        uploads = {parent: _tar_files({PDF_INPUT.rsplit("/", 1)[1]: pdf}), PDF_OUTPUT: b""}
        outcome, data = self._capture(image, task_id, self.pdf_cpus, self.pdf_memory_mb, timeout_seconds, uploads,
                                      PDF_COMMAND, None, PDF_OUTPUT)  # fmt: skip
        out_dir.mkdir(parents=True, exist_ok=True)
        _untar(data, out_dir)
        return outcome

    def plot(self, image: str, task_id: str, name: str, data: list[Path], script: Path, out_dir: Path,
             timeout_seconds: float) -> RunOutcome:  # fmt: skip
        """Run one figure script as `nobody`: the data and the script readable, only /out writable."""
        parent, script_name = PLOT_SCRIPT.rsplit("/", 1)
        uploads = {PLOT_DATA: _tar_files({p.name: p for p in data}), parent: _tar_files({script_name: script}),
                   PLOT_OUTPUT: b""}  # fmt: skip
        outcome, out = self._capture(image, task_id, self.cpus, self.memory_mb, timeout_seconds, uploads,
                                     _as_nobody(f"python {PLOT_SCRIPT}", PLOT_OUTPUT), PLOT_OUTPUT, PLOT_OUTPUT)  # fmt: skip
        out_dir.mkdir(parents=True, exist_ok=True)
        _untar(out, out_dir)
        return outcome

    def _capture(self, image: str, task_id: str, cpu: float, memory_mb: int, timeout_seconds: float,
                 uploads: Mapping[str, bytes], command: str, workdir: str | None,
                 download: str) -> tuple[RunOutcome, bytes]:  # fmt: skip
        """Upload each folder's tar, run the command with stdout and stderr together, and download one folder."""
        started = time.monotonic()
        size = sum(len(archive) for archive in uploads.values())
        transfer = int(2 * size / TRANSFER_BYTES_PER_SECOND)
        with self._sandbox(image, task_id, cpu, memory_mb, timeout_seconds + transfer) as sandbox:
            try:
                for folder, archive in uploads.items():
                    sandbox.exec(["mkdir", "-p", folder])
                    if archive:
                        code, _ = sandbox.exec(["tar", "-x", "-C", folder], stdin=archive)
                        if code != 0:
                            raise RunnerError(f"could not upload {folder} to the sandbox")
                code, output = sandbox.exec(["sh", "-c", _limited(command, timeout_seconds) + " 2>&1"],
                                            workdir=workdir)  # fmt: skip
                _, data = sandbox.exec(["tar", "-c", "-C", download, "."])
            except RunnerError:
                raise
            except Exception as e:  # e.g. Modal ended the sandbox at the end of its lifetime
                raise RunnerError(f"the Modal sandbox stopped before the command finished "
                                  f"({size / 1e6:.0f} MB uploaded): {type(e).__name__}: {e}") from e
        text = output.decode(errors="replace")[-MAX_SANDBOX_OUTPUT:]
        timed_out = code == TIMEOUT_EXIT
        return RunOutcome(None if timed_out else code, timed_out, time.monotonic() - started, text), data

    def cleanup(self, task_id: str) -> None:
        """End every sandbox of the task. Raises RunnerError if that cannot be confirmed."""
        try:
            sandboxes = self.api.list_sandboxes({TASK_TAG: task_id})
            for sandbox in sandboxes:
                sandbox.terminate()
        except Exception as e:
            raise RunnerError(f"could not end the task's Modal sandboxes: {e}") from e

    @contextmanager
    def _sandbox(self, image: str, task_id: str, cpu: float, memory_mb: int,
                 timeout_seconds: float) -> Iterator[Sandbox]:  # fmt: skip
        """A sandbox that is terminated on the way out, whatever happens, and whose lifetime is charged."""
        sandbox = self._create(image, task_id, cpu, memory_mb, timeout_seconds)
        started = time.monotonic()
        try:
            yield sandbox
        finally:
            try:
                sandbox.terminate()
            finally:
                self.spent_usd += estimated_usd(time.monotonic() - started, cpu, memory_mb)

    def _create(self, image: str, task_id: str, cpu: float, memory_mb: int, timeout_seconds: float) -> Sandbox:
        image_id = self.image_info(image)["image_id"]
        lifetime = int(timeout_seconds) + MODAL_GRACE_SECONDS
        try:
            return self.api.create_sandbox(image_id, cpu, memory_mb, lifetime, {TASK_TAG: task_id})
        except Exception as e:
            raise RunnerError(f"Modal could not start a sandbox: {e}") from e


def _limited(command: str, timeout_seconds: float) -> str:
    """The command under coreutils `timeout`, which exits with TIMEOUT_EXIT when it stops it."""
    return f"timeout -k 10 {max(1, int(timeout_seconds))} sh -c {shlex.quote(command)}"


def _tar(folder: Path) -> bytes:
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w") as tar:
        for path in sorted(folder.iterdir()):
            tar.add(path, arcname=path.name)
    return buffer.getvalue()


def _tar_files(files: Mapping[str, Path]) -> bytes:
    """A tar of the given files or folders, each under its name."""
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w") as tar:
        for name, path in files.items():
            tar.add(path, arcname=name)
    return buffer.getvalue()


def _replace_with(folder: Path, data: bytes) -> None:
    """Make `folder` hold exactly the tar's contents, as a writable mount would after the command."""
    for child in folder.iterdir():
        shutil.rmtree(child) if child.is_dir() and not child.is_symlink() else child.unlink()
    _untar(data, folder)


def _untar(data: bytes, dest: Path) -> None:
    with tarfile.open(fileobj=io.BytesIO(data)) as tar:
        tar.extractall(dest, filter="data")  # refuses absolute paths, "..", and links out of dest


class ModalSdk:
    """`ModalApi` on the real Modal SDK. `token_id` and `token_secret` come from .env and go only here."""

    def __init__(self, token_id: str, token_secret: str, app_name: str = APP_NAME) -> None:
        import modal

        self._modal = modal
        self._client = modal.Client.from_credentials(token_id, token_secret)
        self._app = modal.App.lookup(app_name, create_if_missing=True, client=self._client)

    def build_image(self, context: Path) -> str:
        image = self._modal.Image.from_dockerfile(context / "Dockerfile", context_dir=context)
        return image.build(self._app).object_id

    def create_sandbox(self, image_id: str, cpu: float, memory_mb: int, timeout_seconds: int,
                       tags: Mapping[str, str]) -> Sandbox:
        sandbox = self._modal.Sandbox.create(
            *IDLE_ENTRYPOINT, app=self._app, image=self._modal.Image.from_id(image_id, client=self._client), cpu=cpu,
            memory=memory_mb, timeout=timeout_seconds, block_network=True, client=self._client,
        )  # fmt: skip
        sandbox.set_tags(dict(tags))
        return _SdkSandbox(sandbox)

    def list_sandboxes(self, tags: Mapping[str, str]) -> list[Sandbox]:
        """The task's sandboxes still running. Modal keeps listing a terminated sandbox for a few seconds, with
        its exit code set, so those are left out."""
        found = self._modal.Sandbox.list(app_id=self._app.app_id, tags=dict(tags), client=self._client)
        return [_SdkSandbox(s) for s in found if s.poll() is None]


class _SdkSandbox:
    def __init__(self, sandbox: Any) -> None:
        self._sandbox = sandbox

    def exec(self, args: list[str], stdin: bytes | None = None, workdir: str | None = None) -> tuple[int, bytes]:
        process = self._sandbox.exec(*args, text=False, workdir=workdir)
        if stdin is not None:
            # Modal's stdin buffer is bounded: one large write raises BufferError, so write in chunks and drain each.
            for start in range(0, len(stdin), STDIN_CHUNK):
                process.stdin.write(stdin[start:start + STDIN_CHUNK])
                process.stdin.drain()
            process.stdin.write_eof()
            process.stdin.drain()
        out = process.stdout.read()
        process.wait()
        return process.returncode, out

    def terminate(self) -> None:
        self._sandbox.terminate(wait=True)  # returns once the sandbox has stopped, not when the request is sent
