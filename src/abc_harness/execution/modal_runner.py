"""Runs the execution images in Modal Sandboxes instead of local Docker (M5.4).

It implements the same `Runner` protocol as `DockerRunner`, so tasks, tools, and the agent do not change. Every
rule of the Docker runner holds: each sandbox has no network (`block_network`), the same CPU and memory as its
container, no environment variable from the host, and a tag naming its task, so `cleanup` can find and end every
sandbox of a task. Modal also ends a sandbox on its own after the run's timeout plus `MODAL_GRACE_SECONDS`, the
backstop if the harness itself dies.

Modal builds each image from its Dockerfile in the researcher's own account and caches it there. Inputs go into a
sandbox as a tar stream on stdin, and the run directory comes back the same way.

Sandbox commands (`run_command`) are the exception to one sandbox per command: a task keeps one sandbox for them,
so a command pays neither a sandbox start nor the transfer of all of scratch/. Only files that changed travel, in
either direction, and Modal ends the sandbox after `IDLE_SECONDS` without a command.

All Modal calls go through `ModalApi`, so tests use a fake (tests/doubles/fake_modal.py) and never reach Modal.
The Modal token goes only to the Modal client (AGENTS.md hard rule 5); no key enters a sandbox.
"""

from __future__ import annotations

import contextlib
import io
import shlex
import shutil
import tarfile
import tempfile
import time
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from dataclasses import dataclass, field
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
# The sandbox a task keeps for its sandbox commands: Modal ends it after this long without one, and the harness
# starts a new one a little earlier, so a command never meets a sandbox Modal is ending.
IDLE_SECONDS = 300
IDLE_MARGIN_SECONDS = 30
SANDBOX_LIFETIME_SECONDS = 3600  # the most a kept sandbox lives; a command that would outlive it gets a new one
# One line per file or folder: type, mtime in seconds, size, path relative to the folder; NUL-terminated.
LISTING_FORMAT = "%y %T@ %s %P\\0"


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
                       tags: Mapping[str, str], idle_timeout_seconds: int | None = None) -> Sandbox: ...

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
        self._kept: dict[str, _Kept] = {}  # task ID -> the sandbox kept for its sandbox commands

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
        """Sandbox exec: the edited source at /work/src that the command cannot change, scratch writable.

        The task's kept sandbox runs it. Files changed on the host since the last command go up, then the files the
        command created or changed come back, and files it deleted are deleted here, so scratch_dir always holds
        the sandbox's scratch/. A change is a new type, size, or mtime (in seconds).
        """
        started = time.monotonic()
        roots = {SANDBOX_SOURCE: source_dir, SANDBOX_SCRATCH: scratch_dir}
        local = {folder: _listing(root) for folder, root in roots.items()}
        kept = self._kept.get(task_id)
        if kept is not None:
            upload = {folder: _changed(local[folder], kept.remote[folder]) for folder in roots}
            if not kept.usable(image, source_dir, scratch_dir, timeout_seconds + _transfer_seconds(local, upload)):
                self._end(task_id)
                kept = None
        if kept is None:
            upload = {folder: _changed(local[folder], {}) for folder in roots}
        size = _upload_bytes(local, upload)
        try:
            if kept is None:
                kept = self._keep(image, task_id, source_dir, scratch_dir)
            sandbox = kept.sandbox
            for folder, root in roots.items():
                gone = [f"{folder}/{path}" for path in kept.remote[folder] if path not in local[folder]]
                if gone:
                    sandbox.exec(["rm", "-rf", "--", *gone])
                if upload[folder]:
                    archive = _tar_files({path: root / path for path in upload[folder]}, recursive=False)
                    code, _ = sandbox.exec(["tar", "-x", "-C", folder], stdin=archive)
                    if code != 0:
                        raise RunnerError(f"could not upload {folder} to the sandbox")
            kept.remote[SANDBOX_SOURCE] = local[SANDBOX_SOURCE]  # the command cannot change the source
            code, output = sandbox.exec(["sh", "-c", _limited(_as_nobody(command, SANDBOX_SCRATCH), timeout_seconds)
                                         + " 2>&1"], workdir=SANDBOX_SCRATCH)  # fmt: skip
            _, listed = sandbox.exec(["find", SANDBOX_SCRATCH, "-mindepth", "1", "-printf", LISTING_FORMAT])
            remote = _parse_listing(listed)
            fetch = _changed(remote, local[SANDBOX_SCRATCH])
            data = sandbox.exec(["tar", "-c", "-C", SANDBOX_SCRATCH, "--no-recursion", "--", *fetch])[1] if fetch else b""
        except Exception as e:
            self._end(task_id)
            if isinstance(e, RunnerError):
                raise
            # e.g. Modal ended the sandbox at the end of its lifetime
            raise RunnerError(f"the Modal sandbox stopped before the command finished "
                              f"({size / 1e6:.0f} MB uploaded): {type(e).__name__}: {e}") from e
        for path in sorted(set(local[SANDBOX_SCRATCH]) - set(remote), reverse=True):
            target = scratch_dir / path
            if target.is_dir() and not target.is_symlink():
                shutil.rmtree(target)
            elif target.is_symlink() or target.exists():
                target.unlink()
        if data:
            _untar(data, scratch_dir)
        kept.remote[SANDBOX_SCRATCH] = remote
        kept.used = time.monotonic()
        self._charge(kept, kept.used)
        text = output.decode(errors="replace")[-MAX_SANDBOX_OUTPUT:]
        timed_out = code == TIMEOUT_EXIT
        return RunOutcome(None if timed_out else code, timed_out, time.monotonic() - started, text)

    def _keep(self, image: str, task_id: str, source_dir: Path, scratch_dir: Path) -> _Kept:
        sandbox = self._create(image, task_id, self.cpus, self.memory_mb,
                               SANDBOX_LIFETIME_SECONDS - MODAL_GRACE_SECONDS, idle=IDLE_SECONDS)  # fmt: skip
        now = time.monotonic()
        kept = _Kept(sandbox, image, source_dir, scratch_dir, now, now, now)
        self._kept[task_id] = kept
        sandbox.exec(["mkdir", "-p", SANDBOX_SOURCE, SANDBOX_SCRATCH])
        return kept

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
    """The sandbox a task keeps for its sandbox commands, and what its source and scratch folders hold."""

    sandbox: Sandbox
    image: str
    source_dir: Path
    scratch_dir: Path
    created: float
    used: float  # when its last command ended
    charged: float  # its lifetime is in spent_usd up to here
    remote: dict[str, dict[str, tuple[str, int, int]]] = field(
        default_factory=lambda: {SANDBOX_SOURCE: {}, SANDBOX_SCRATCH: {}})

    def usable(self, image: str, source_dir: Path, scratch_dir: Path, seconds: float) -> bool:
        """Whether a command of `seconds` (transfer included) can run here before Modal ends the sandbox."""
        now = time.monotonic()
        return ((image, source_dir, scratch_dir) == (self.image, self.source_dir, self.scratch_dir)
                and now - self.used < IDLE_SECONDS - IDLE_MARGIN_SECONDS
                and now - self.created + seconds + IDLE_MARGIN_SECONDS < SANDBOX_LIFETIME_SECONDS)


def _listing(folder: Path) -> dict[str, tuple[str, int, int]]:
    """Every file, link, and folder under `folder`: relative path -> (type, mtime in seconds, size)."""
    found = {}
    for path in folder.rglob("*"):
        st = path.lstat()
        kind = "l" if path.is_symlink() else "d" if path.is_dir() else "f"
        found[path.relative_to(folder).as_posix()] = (kind, int(st.st_mtime), 0 if kind == "d" else st.st_size)
    return found


def _parse_listing(data: bytes) -> dict[str, tuple[str, int, int]]:
    """`find -printf LISTING_FORMAT` output, in the form `_listing` returns."""
    found = {}
    for entry in data.decode(errors="surrogateescape").split("\0"):
        if entry:
            kind, mtime, size, path = entry.split(" ", 3)
            kind = kind if kind in "ld" else "f"
            found[path] = (kind, int(float(mtime)), 0 if kind == "d" else int(size))
    return found


def _changed(new: Mapping[str, tuple[str, int, int]], old: Mapping[str, tuple[str, int, int]]) -> list[str]:
    """Paths in `new` that `old` lacks or lists differently; a folder only when it is new."""
    return sorted(p for p, entry in new.items()
                  if old.get(p) != entry and not (entry[0] == "d" and old.get(p, ("",))[0] == "d"))


def _upload_bytes(local: Mapping[str, Mapping[str, tuple[str, int, int]]], upload: Mapping[str, list[str]]) -> int:
    return sum(local[folder][path][2] for folder, paths in upload.items() for path in paths)


def _transfer_seconds(local: Mapping[str, Mapping[str, tuple[str, int, int]]], upload: Mapping[str, list[str]]) -> float:
    """Time to allow for an upload and a download of about the same size."""
    return 2 * _upload_bytes(local, upload) / TRANSFER_BYTES_PER_SECOND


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

    def build_image(self, context: Path) -> str:
        image = self._modal.Image.from_dockerfile(context / "Dockerfile", context_dir=context)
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
