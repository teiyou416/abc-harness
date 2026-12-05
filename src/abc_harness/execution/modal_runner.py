"""Runs the execution images in Modal Sandboxes instead of local Docker (M5.4).

It implements the same `Runner` protocol as `DockerRunner`, so tasks, tools, and the agent do not change. Every
rule of the Docker runner holds: each sandbox has no network (`block_network`), the same CPU and memory as its
container, no environment variable from the host, and a tag naming its task, so `cleanup` can find and end every
sandbox of a task. Modal also ends a sandbox on its own after the run's timeout plus `MODAL_GRACE_SECONDS`, the
backstop if the harness itself dies.

Modal builds each image from its Dockerfile in the researcher's own account and caches it there. Inputs go into a
sandbox as a tar stream on stdin, and the run directory comes back the same way.

Playground commands (`run_command`) are the exception to one sandbox per command: a task keeps one playground
sandbox, opened from the host copy of the playground (src/ and analysis/) and the original source. After each
command the files that changed under /work/src and /work/analysis come back by content (execution/playground.py);
/work/scratch stays in the sandbox. The task closes the playground while the agent waits for the researcher, and
Modal ends it after `IDLE_SECONDS` without a command; the next command reopens it from the host copy.

All Modal calls go through `ModalApi`, so tests use a fake (tests/doubles/fake_modal.py) and never reach Modal.
The Modal token goes only to the Modal client (AGENTS.md hard rule 5); no key enters a sandbox.
"""

from __future__ import annotations

import contextlib
import io
import json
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

from abc_harness.execution import playground
from abc_harness.execution.playground import CopyBack, CopyBackError
from abc_harness.execution.runner import (
    ANALYSIS_PYTHON,
    CONTAINER_WORKDIR,
    MAX_SANDBOX_OUTPUT,
    PDF_COMMAND,
    PDF_INPUT,
    PDF_OUTPUT,
    PLOT_DATA,
    PLOT_OUTPUT,
    PLOT_SCRIPT,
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
PARALLEL_RUNS = 16  # simulation runs of one plan at once
# Bytes per write to a sandbox's stdin, drained after each. Each drain is a round trip, so larger chunks upload
# faster: 11.6 MB took a median 7.6 s at 256 KiB and 4.0 s at 4 MiB, and 100 MB 71 s and 32 s (2026-11-28).
# 8 MiB was no faster; neither size hit Modal's BufferError, which one unchunked write does.
STDIN_CHUNK = 4 * 1024 * 1024
# Uploads and downloads count against a sandbox's lifetime, so it gets this many seconds per byte uploaded, once for the
# upload and once for a download of about the same size. 1.3 GB of scratch went past a 300 s grace in a tuning run.
TRANSFER_BYTES_PER_SECOND = 5 * 1024 * 1024
# A simulation run's sandbox also gets this long to bring its raw output back, which its upload cannot predict.
RUN_TRANSFER_SECONDS = 120
# The playground a task keeps: Modal ends it after this long without a command, and the harness opens a new one a
# little earlier, so a command never meets a sandbox Modal is ending.
IDLE_SECONDS = 600
IDLE_MARGIN_SECONDS = 30
SANDBOX_LIFETIME_SECONDS = 7200  # the most a playground lives; a command that would outlive it gets a new one


def _as_nobody(command: str, writable: str) -> str:
    """`writable` is one or more folders, separated by spaces."""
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

    def build_image(self, dockerfile: Path, context: Path) -> str: ...

    def create_sandbox(self, image_id: str, cpu: float, memory_mb: int, timeout_seconds: int,
                       tags: Mapping[str, str], idle_timeout_seconds: int | None = None) -> Sandbox: ...

    def list_sandboxes(self, tags: Mapping[str, str]) -> list[Sandbox]: ...


@dataclass
class ModalRunner:
    """`images` maps each image tag the harness knows to its Dockerfile and build context."""

    api: ModalApi
    images: Mapping[str, tuple[Path, Path]]
    cpus: float = 2.0
    memory_mb: int = 4096
    pdf_cpus: float = 6.0
    pdf_memory_mb: int = 6144
    name: str = "modal"
    parallel_runs: int = PARALLEL_RUNS

    def __post_init__(self) -> None:
        self._built: dict[str, str] = {}
        self.spent_usd = 0.0  # estimated spend on every sandbox this runner started, at list prices
        self._kept: dict[str, _Kept] = {}  # task ID -> the sandbox kept for its sandbox commands

    def image_info(self, image: str) -> dict[str, str]:
        """Build (or take from Modal's cache) the image for a tag. A Modal image ID passes through unchanged."""
        if image.startswith("im-"):
            return {"image": image, "image_id": image}
        if image not in self._built:
            source = self.images.get(image)
            if source is None:
                raise RunnerError(f"no Dockerfile for image {image}")
            try:
                self._built[image] = self.api.build_image(*source)
            except Exception as e:
                raise RunnerError(f"Modal could not build {image} from {source[0]}: {e}") from e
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
        self, image: str, task_id: str, run_id: str, workdir: Path, command: str, timeout_seconds: float,
        keep: tuple[str, ...] = (),
    ) -> RunOutcome:
        """One simulation run: upload the run directory, run the command, and bring back the paths in `keep`
        (the whole directory when it is empty). The sandbox lives for the timeout plus time to move the files.
        A sandbox that stops before the run is done is a RunnerError."""
        started = time.monotonic()
        archive = _tar(workdir)
        lifetime = timeout_seconds + 2 * len(archive) / TRANSFER_BYTES_PER_SECOND + RUN_TRANSFER_SECONDS
        try:
            with self._sandbox(image, task_id, self.cpus, self.memory_mb, lifetime) as sandbox:
                sandbox.exec(["mkdir", "-p", CONTAINER_WORKDIR])
                code, _ = sandbox.exec(["tar", "-x", "-C", CONTAINER_WORKDIR], stdin=archive)
                if code != 0:
                    raise RunnerError(f"could not upload {workdir.name} to the sandbox")
                code, _ = sandbox.exec(["sh", "-c", _limited(command, timeout_seconds)], workdir=CONTAINER_WORKDIR)
                names = ["."]
                if keep:
                    _, listed = sandbox.exec(["ls", "-d", "--", *keep], workdir=CONTAINER_WORKDIR)
                    names = listed.decode(errors="replace").split()
                _, data = sandbox.exec(["tar", "-c", "-C", CONTAINER_WORKDIR, "--", *names]) if names else (0, b"")
        except RunnerError:
            raise
        except Exception as e:  # e.g. Modal ended the sandbox at the end of its lifetime
            raise RunnerError(f"the Modal sandbox stopped before the run finished: {type(e).__name__}: {e}") from e
        if data:
            _untar(data, workdir)
        timed_out = code == TIMEOUT_EXIT
        return RunOutcome(None if timed_out else code, timed_out, time.monotonic() - started)

    def playground(
        self, image: str, task_id: str, name: str, host: Path, original: Path, scratch: Path, command: str,
        timeout_seconds: float,
    ) -> tuple[RunOutcome, CopyBack]:
        """One command in the task's kept playground, opened from the host copy when there is none. The command
        runs as `nobody`, with /work/original root's and read-only. Then the changed files come back by content.
        If the copy-back fails, the playground is ended, so the next command reopens it from the host copy."""
        started = time.monotonic()
        kept = self._kept.get(task_id)
        if kept is not None and not kept.usable(image, timeout_seconds):
            self._end(task_id)
            kept = None
        try:
            if kept is None:
                kept = self._open(image, task_id, host, original)
            sandbox = kept.sandbox
            writable = f"{playground.SOURCE} {playground.ANALYSIS} {playground.SCRATCH}"
            # Stdin is empty, as in a Docker container: a command that reads it (grep with no file) ends at once
            # instead of waiting out its timeout on a stream that Modal never closes.
            code, output = sandbox.exec(["sh", "-c", _limited(_as_nobody(command, writable), timeout_seconds)
                                         + " < /dev/null 2>&1"], workdir=playground.SCRATCH)  # fmt: skip
            copy_back = self._copy_back(sandbox, host)
        except Exception as e:
            self._end(task_id)
            if isinstance(e, RunnerError):
                raise
            # e.g. Modal ended the sandbox at the end of its lifetime
            raise RunnerError(f"the playground stopped before the command finished: {type(e).__name__}: {e}") from e
        if copy_back.error:
            self._end(task_id)
        else:
            kept.used = time.monotonic()
            self._charge(kept, kept.used)
        text = output.decode(errors="replace")[-MAX_SANDBOX_OUTPUT:]
        timed_out = code == TIMEOUT_EXIT
        return RunOutcome(None if timed_out else code, timed_out, time.monotonic() - started, text), copy_back

    def _open(self, image: str, task_id: str, host: Path, original: Path) -> _Kept:
        """Start the task's playground: the host copy at /work/src and /work/analysis, the original source at
        /work/original (owned by root, so `nobody` cannot change it), and an empty /work/scratch."""
        sandbox = self._create(image, task_id, self.cpus, self.memory_mb,
                               SANDBOX_LIFETIME_SECONDS - MODAL_GRACE_SECONDS, idle=IDLE_SECONDS)  # fmt: skip
        now = time.monotonic()
        kept = _Kept(sandbox, image, now, now, now)
        self._kept[task_id] = kept
        sandbox.exec(["mkdir", "-p", playground.SOURCE, playground.ANALYSIS, playground.ORIGINAL, playground.SCRATCH])
        for folder, archive in ((playground.WORK, _tar_files({n: host / n for n in playground.COPIED})),
                                (playground.ORIGINAL, _tar(original))):  # fmt: skip
            code, _ = sandbox.exec(["tar", "-x", "-C", folder], stdin=archive)
            if code != 0:
                raise RunnerError(f"could not upload {folder} to the playground")
        code, _ = sandbox.exec(["chmod", "-R", "a-w", playground.ORIGINAL])
        if code != 0:
            raise RunnerError("could not make /work/original read-only in the playground")
        return kept

    def _copy_back(self, sandbox: Sandbox, host: Path) -> CopyBack:
        """What the command changed under /work/src and /work/analysis that the host copy lacks."""
        code, listed = sandbox.exec(["python3", "-c", playground.SCAN_SCRIPT, playground.WORK, *playground.COPIED])
        if code != 0:
            return CopyBack(error="could not list the playground's files")
        after = json.loads(listed)
        try:
            fetch, deleted = playground.compare(after, playground.scan(host))
        except CopyBackError as e:
            return CopyBack(refused=after["refused"], error=str(e))
        files: dict[str, bytes] = {}
        if fetch:
            code, data = sandbox.exec(["tar", "-c", "-C", playground.WORK, "--", *fetch])
            if code != 0:
                return CopyBack(refused=after["refused"], error="could not copy the changed files back")
            with tempfile.TemporaryDirectory() as tmp:
                _untar(data, Path(tmp))
                files = {p: (Path(tmp) / p).read_bytes() for p in fetch}
        return CopyBack(files, {p: after["files"][p][1] for p in fetch}, deleted, after["refused"])

    def close_playground(self, task_id: str) -> None:
        """End the task's playground, for example while the agent waits for the researcher; the next command
        reopens it from the host copy."""
        self._end(task_id)

    def _end(self, task_id: str) -> None:
        """Stop using the task's kept sandbox: terminate it if it may still run, and charge its lifetime."""
        kept = self._kept.pop(task_id, None)
        if kept is None:
            return
        now = time.monotonic()
        if now - kept.used < IDLE_SECONDS:
            with contextlib.suppress(Exception):  # already gone; Modal's own timeouts end it in any case
                kept.sandbox.terminate()
        self._charge(kept, min(now, kept.used + IDLE_SECONDS))

    def _charge(self, kept: _Kept, until: float) -> None:
        if until > kept.charged:
            self.spent_usd += estimated_usd(until - kept.charged, self.cpus, self.memory_mb)
            kept.charged = until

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
                                     _as_nobody(f"{ANALYSIS_PYTHON} {PLOT_SCRIPT}", PLOT_OUTPUT), PLOT_OUTPUT, PLOT_OUTPUT)  # fmt: skip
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
        self._end(task_id)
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

    def _create(self, image: str, task_id: str, cpu: float, memory_mb: int, timeout_seconds: float,
                idle: int | None = None) -> Sandbox:  # fmt: skip
        image_id = self.image_info(image)["image_id"]
        lifetime = int(timeout_seconds) + MODAL_GRACE_SECONDS
        try:
            if idle is None:
                return self.api.create_sandbox(image_id, cpu, memory_mb, lifetime, {TASK_TAG: task_id})
            return self.api.create_sandbox(image_id, cpu, memory_mb, lifetime, {TASK_TAG: task_id}, idle)
        except Exception as e:
            raise RunnerError(f"Modal could not start a sandbox: {e}") from e


@dataclass
class _Kept:
    """The playground a task keeps between its commands."""

    sandbox: Sandbox
    image: str
    created: float
    used: float  # when its last command ended
    charged: float  # its lifetime is in spent_usd up to here

    def usable(self, image: str, seconds: float) -> bool:
        """Whether a command of `seconds` can run here before Modal ends the sandbox."""
        now = time.monotonic()
        return (image == self.image and now - self.used < IDLE_SECONDS - IDLE_MARGIN_SECONDS
                and now - self.created + seconds + IDLE_MARGIN_SECONDS < SANDBOX_LIFETIME_SECONDS)


def _limited(command: str, timeout_seconds: float) -> str:
    """The command under coreutils `timeout`, which exits with TIMEOUT_EXIT when it stops it."""
    return f"timeout -k 10 {max(1, int(timeout_seconds))} sh -c {shlex.quote(command)}"


def _tar(folder: Path) -> bytes:
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w") as tar:
        for path in sorted(folder.iterdir()):
            tar.add(path, arcname=path.name)
    return buffer.getvalue()


def _tar_files(files: Mapping[str, Path], recursive: bool = True) -> bytes:
    """A tar of the given files or folders, each under its name; a folder without its contents if not recursive."""
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w") as tar:
        for name, path in files.items():
            tar.add(path, arcname=name, recursive=recursive)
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

    def build_image(self, dockerfile: Path, context: Path) -> str:
        image = self._modal.Image.from_dockerfile(dockerfile, context_dir=context)
        return image.build(self._app).object_id

    def create_sandbox(self, image_id: str, cpu: float, memory_mb: int, timeout_seconds: int,
                       tags: Mapping[str, str], idle_timeout_seconds: int | None = None) -> Sandbox:
        sandbox = self._modal.Sandbox.create(
            *IDLE_ENTRYPOINT, app=self._app, image=self._modal.Image.from_id(image_id, client=self._client), cpu=cpu,
            memory=memory_mb, timeout=timeout_seconds, idle_timeout=idle_timeout_seconds, block_network=True,
            client=self._client,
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
