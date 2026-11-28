"""FakeModal replaces Modal in tests: `ModalApi` without the network or an account.

Each sandbox is a temporary folder standing in for the sandbox's filesystem. It understands the commands the
runner sends: `mkdir -p`, `rm -rf --`, `chmod -R`, `tar -x -C <dir>` with the archive on stdin, `tar -c -C <dir>
<names>` (with `--`, `--no-recursion --`, or neither), `find <dir> -mindepth 1 -printf <format>`, the playground's
scan (`python3 -c <script> <base> <folders>`, run here on the folder), and `sh -c <command>`. The last one does not run the command: `on_command(command, workdir, image)` decides what
happens and returns an exit code, or an exit code and the output. By default it writes the fixture output a FakeRunner run would, so a whole
task can run through ModalRunner. Every sandbox records how it was created and whether it was terminated.
"""

from __future__ import annotations

import io
import json
import shutil
import subprocess
import sys
import tarfile
import tempfile
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from pathlib import Path

from abc_harness.execution import playground
from abc_harness.execution.runner import ANALYSIS_PYTHON
from abc_harness.execution.task import VERSIONS_FILE
from abc_harness.simulators import SIMULATORS
from doubles.fake_runner import FakeRunner, _fixtures


@dataclass
class FakeSandbox:
    image_id: str
    image: str  # the build context's folder name, e.g. "simblock"
    cpu: float
    memory_mb: int
    timeout_seconds: int
    tags: dict[str, str]
    idle_timeout_seconds: int | None
    on_command: Callable[[str, Path, str], int]
    root: Path = field(default_factory=lambda: Path(tempfile.mkdtemp(prefix="fake-modal-")))
    commands: list[list[str]] = field(default_factory=list)
    uploads: list[tuple[list[str], bytes]] = field(default_factory=list)  # (command, archive) of each upload
    terminated: bool = False
    gone: bool = False  # Modal ended it: every exec raises

    def _path(self, path: str) -> Path:
        return self.root / path.lstrip("/")

    def exec(self, args: list[str], stdin: bytes | None = None, workdir: str | None = None) -> tuple[int, bytes]:
        assert not self.terminated, "exec on a terminated sandbox"
        if self.gone:
            raise ConnectionError("SandboxTerminatedError")
        self.commands.append(args)
        if args[:2] == ["mkdir", "-p"]:
            for path in args[2:]:
                self._path(path).mkdir(parents=True, exist_ok=True)
            return 0, b""
        if args[:3] == ["ls", "-d", "--"]:
            base = self._path(workdir or "/")
            found = [name for name in args[3:] if (base / name).exists()]
            return (0 if len(found) == len(args) - 3 else 2), "".join(f"{n}\n" for n in found).encode()
        if args[:2] == ["chmod", "-R"]:
            return 0, b""
        if args[:2] == ["python3", "-c"] and args[2] == playground.SCAN_SCRIPT:
            found = playground._namespace["scan"](str(self._path(args[3])), args[4:])
            return 0, json.dumps(found).encode()
        if args[:3] == ["rm", "-rf", "--"]:
            for path in map(self._path, args[3:]):
                shutil.rmtree(path) if path.is_dir() and not path.is_symlink() else path.unlink(missing_ok=True)
            return 0, b""
        if args[0] == "find" and args[2:5] == ["-mindepth", "1", "-printf"]:
            base, out = self._path(args[1]), b""
            for path in sorted(base.rglob("*")):
                st, kind = path.lstat(), "l" if path.is_symlink() else "d" if path.is_dir() else "f"
                out += f"{kind} {st.st_mtime:.6f} {st.st_size} {path.relative_to(base).as_posix()}\0".encode()
            return 0, out
        if args[:3] == ["tar", "-x", "-C"]:
            self.uploads.append((args, stdin or b""))
            with tarfile.open(fileobj=io.BytesIO(stdin or b"")) as tar:
                tar.extractall(self._path(args[3]), filter="data")
            return 0, b""
        if args[:3] == ["tar", "-c", "-C"]:
            base, names, recursive = self._path(args[3]), args[4:], True
            if names[:2] == ["--no-recursion", "--"]:
                names, recursive = names[2:], False
            elif names[:1] == ["--"]:
                names = names[1:]
            if not all((base / name).exists() for name in names):
                return 2, b""
            buffer = io.BytesIO()
            with tarfile.open(fileobj=buffer, mode="w") as tar:
                for name in names:
                    tar.add(base / name, arcname=name, recursive=recursive)
            return 0, buffer.getvalue()
        if args[:2] == ["sh", "-c"]:
            result = self.on_command(args[2], self._path(workdir or "/"), self.image)
            return result if isinstance(result, tuple) else (result, b"")
        raise AssertionError(f"unexpected command {args}")

    def terminate(self) -> None:
        self.terminated = True


def _simulate(command: str, workdir: Path, image: str) -> int | tuple[int, bytes]:
    """Write what a completed run of this image writes, as FakeRunner does; for a figure or metric script, run it."""
    if f"{ANALYSIS_PYTHON} /work/figure.py" in command:
        root = workdir.parent
        code = (root / "work" / "figure.py").read_text()
        code = code.replace('"/data"', repr(str(root / "data"))).replace('"/out"', repr(str(root / "out")))
        done = subprocess.run([sys.executable, "-I", "-c", code], check=False, capture_output=True)
        return done.returncode, done.stdout + done.stderr
    return FakeRunner.entrypoint(workdir, image)


@dataclass
class FakeModal:
    on_command: Callable[[str, Path, str], int] = _simulate
    files: dict[str, str] = field(default_factory=dict)  # path in every image -> text, for export
    builds: list[str] = field(default_factory=list)
    sandboxes: list[FakeSandbox] = field(default_factory=list)
    fail_create: bool = False
    fail_list: bool = False

    def build_image(self, dockerfile: Path, context: Path) -> str:
        self.builds.append(dockerfile.parent.name)
        return f"im-{dockerfile.parent.name}"

    def create_sandbox(self, image_id: str, cpu: float, memory_mb: int, timeout_seconds: int,
                       tags: Mapping[str, str], idle_timeout_seconds: int | None = None) -> FakeSandbox:
        if self.fail_create:
            raise ConnectionError("Modal is unreachable")
        sandbox = FakeSandbox(image_id, image_id.removeprefix("im-"), cpu, memory_mb, timeout_seconds, dict(tags),
                              idle_timeout_seconds, self.on_command)  # fmt: skip
        simulator = SIMULATORS.get(sandbox.image)
        if simulator is not None:  # the image's own files, from the same fixtures FakeRunner uses
            shutil.copytree(_fixtures(sandbox.image) / "source", sandbox._path(simulator.source_path_in_image))
            shutil.copyfile(_fixtures(sandbox.image) / "REVISION", sandbox._path(simulator.revision_path_in_image))
        versions = sandbox._path(VERSIONS_FILE)
        versions.parent.mkdir(parents=True, exist_ok=True)
        versions.write_text(f"## python\nfake==1.0\n## source\n{sandbox.image}\n", encoding="utf-8")
        for path, text in self.files.items():
            target = sandbox._path(path)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text, encoding="utf-8")
        self.sandboxes.append(sandbox)
        return sandbox

    def list_sandboxes(self, tags: Mapping[str, str]) -> list[FakeSandbox]:
        if self.fail_list:
            raise ConnectionError("Modal is unreachable")
        return [s for s in self.sandboxes if not s.terminated and all(s.tags.get(k) == v for k, v in tags.items())]
