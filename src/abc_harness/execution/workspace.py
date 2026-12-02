"""The task workspace: the original simulator source, the host copy of the playground, and source snapshots.

It is working state, never evidence, in a temporary folder outside every task folder
(`runs/.cache/tmp/<task_id>/`), removed whole when the task ends:

    original/<simulator>/      exported from the simulator's run image (through cached_export); never changed
    playground/src/<simulator>/  the host copy of the playground's /work/src, changed only by copy-back
    playground/analysis/       the host copy of /work/analysis: the agent's metric script
    scratch/                   /work/scratch of the Docker playground (Modal keeps it in the sandbox)
    snapshots/<sha256>/        a plan version's source snapshot: what its runs copy
    runs/<run_id>/             one copy per simulation run, removed after its output is saved

A kept task keeps each approved snapshot as its diff and its changed files (`save_snapshot`), from which
`rebuild_snapshot` makes it again on the original source, checked against its hash.

The agent changes source only in its playground (docs/project-spec.md, "Playground"). At `propose_plan` the
harness takes a source snapshot of the plan's simulator from the host copy; approval covers its hash, and every
run, the validation check, and export use that snapshot (AGENTS.md hard rules 3 and 4).
"""

from __future__ import annotations

import difflib
import hashlib
import io
import secrets
import shutil
import tarfile
from dataclasses import dataclass
from pathlib import Path

from abc_harness.execution.runner import Runner
from abc_harness.simulators import REPO_ROOT, get_simulator

PLAYGROUND = "playground"
SCRATCH = "scratch"
SCRIPT = f"{PLAYGROUND}/analysis/metrics.py"  # the metric script's host copy, under the workspace
EXAMPLE_METRICS = REPO_ROOT / "examples" / "metrics"  # copied to /work/analysis/examples/ for the agent to start from


class SnapshotError(Exception):
    """A source snapshot is missing or no longer matches its hash; the message goes back to the model."""


@dataclass(frozen=True)
class Snapshot:
    """A plan's code change: the source tree its runs use, and how it differs from the original."""

    sha256: str
    path: Path
    files: list[str]  # changed, added, or deleted, relative to the simulator's source root
    left_out: list[str]  # new files that are not source (bytecode, class files, output)
    rewritten: list[str]  # changed files the entrypoint rewrites before every run
    diff: str


class Workspace:
    def __init__(self, root: Path, runner: Runner, export_cache: Path) -> None:
        self.root = root  # a temporary folder of the task's own
        self.runner = runner
        self.export_cache = export_cache  # files exported from images, shared by tasks (cached_export)
        self.images: dict[str, str] = {}  # simulator -> image ID its original source came from

    @property
    def playground_dir(self) -> Path:
        return self.root / PLAYGROUND

    @property
    def scratch_dir(self) -> Path:
        return self.root / SCRATCH

    @property
    def originals_dir(self) -> Path:
        return self.root / "original"

    def original(self, simulator_name: str, image: str) -> Path:
        """The simulator's source as its run image holds it, exported on first use."""
        path = self.originals_dir / simulator_name
        if path.exists():
            if self.images[simulator_name] != image:
                raise SnapshotError(f"the workspace holds {simulator_name} source from image "
                                    f"{self.images[simulator_name]}, but the task now uses {image}; start a new task")  # fmt: skip
            return path
        cached_export(self.runner, self.export_cache, image, get_simulator(simulator_name).source_path_in_image, path)
        self.images[simulator_name] = image
        return path

    def remove(self) -> None:
        """Remove the whole workspace once the task has ended."""
        shutil.rmtree(self.root, ignore_errors=True)

    def prepare_playground(self, images: dict[str, str]) -> None:
        """The host copy the playground opens from: every simulator's original source, on first use."""
        for name, image in images.items():
            original = self.original(name, image)
            copy = self.playground_dir / "src" / name
            if not copy.exists():
                shutil.copytree(original, copy)
        examples = self.playground_dir / "analysis" / "examples"
        if not examples.exists():
            shutil.copytree(EXAMPLE_METRICS, examples, ignore=shutil.ignore_patterns("__pycache__"))

    def snapshot(self, simulator_name: str) -> Snapshot | None:
        """Take the plan's code change from the host copy: the original source with every changed or deleted
        original file and every new file with a source extension. None when the copy matches the original."""
        simulator = get_simulator(simulator_name)
        original, copy = self.originals_dir / simulator_name, self.playground_dir / "src" / simulator_name
        if not copy.is_dir() or not original.is_dir():
            return None
        before, after = _files(original), _files(copy)
        files, left_out = [], []
        for name in sorted(set(before) | set(after)):
            if name not in after:
                files.append(name)
            elif name not in before:
                (files if name.endswith(simulator.source_extensions) else left_out).append(name)
            elif _entry(original / name) != _entry(copy / name):
                files.append(name)
        if not files:
            return None
        staging = self.root / "snapshots" / ".staging"
        if staging.exists():
            shutil.rmtree(staging)
        shutil.copytree(original, staging)
        for name in files:
            target = staging / name
            if name in after:
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(copy / name, target)
            else:
                target.unlink()
        sha = tree_sha256(staging)
        path = self.root / "snapshots" / sha
        if path.exists():
            shutil.rmtree(staging)
        else:
            staging.rename(path)
        diff = diff_text(original, path, files)
        rewritten = [f for f in files if f in simulator.rewritten_files]
        return Snapshot(sha, path, files, left_out, rewritten, diff)

    def snapshot_path(self, sha: str) -> Path:
        """An approved snapshot, checked against its hash before a batch uses it."""
        path = self.root / "snapshots" / sha
        if not path.is_dir() or tree_sha256(path) != sha:
            raise SnapshotError(f"the source snapshot {sha[:12]} is missing or changed; propose the plan again")
        return path


def cached_export(runner: Runner, cache_root: Path, image: str, image_path: str, dest: Path) -> None:
    """Copy a file or folder out of an image to `dest`, as `Runner.export` does, through a host cache shared by
    the tasks under one runs folder. An image ID names fixed content, so an entry stays valid until it is
    changed on the host: it keeps its tree hash, and an entry that no longer matches is exported again."""
    name = image_path.rstrip("/").rpartition("/")[2]
    key = hashlib.sha256(image_path.encode()).hexdigest()[:16]
    entry = cache_root / image.replace(":", "-").replace("/", "-") / key
    tree, recorded = entry / "tree", entry / "tree.sha256"
    if tree.is_dir() and recorded.is_file() and tree_sha256(tree) == recorded.read_text().strip():
        _copy(tree / name, dest)
        return
    staging = entry.with_name(f".{key}.{secrets.token_hex(4)}")
    try:
        (staging / "tree").mkdir(parents=True)
        runner.export(image, image_path, staging / "tree" / name)
        (staging / "tree.sha256").write_text(tree_sha256(staging / "tree") + "\n")
        _copy(staging / "tree" / name, dest)
        shutil.rmtree(entry, ignore_errors=True)  # a changed entry
        try:
            staging.rename(entry)
        except OSError:  # another task stored the same export first; either copy is fine
            pass
    finally:
        shutil.rmtree(staging, ignore_errors=True)


def _copy(source: Path, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if source.is_dir():
        shutil.copytree(source, dest, symlinks=True)
    else:
        shutil.copy2(source, dest)


def tree_sha256(root: Path) -> str:
    """One hash of every file's path, executable bit, and content under root."""
    digest = hashlib.sha256()
    for path in sorted(p for p in root.rglob("*") if p.is_file()):
        executable, content = _entry(path)
        digest.update(path.relative_to(root).as_posix().encode() + (b"\1" if executable else b"\0")
                      + content + b"\0")  # fmt: skip
    return digest.hexdigest()


def diff_text(before_root: Path, after_root: Path, files: list[str]) -> str:
    """A unified diff of `files` (paths relative to both roots). An added or removed file is diffed against
    /dev/null; a file that is not UTF-8 text on either side gets git's one-line "Binary files ... differ"; a
    changed executable bit is noted."""
    chunks: list[str] = []
    for name in files:
        a_path, b_path = before_root / name, after_root / name
        a = f"a/src/{name}" if a_path.is_file() else "/dev/null"
        b = f"b/src/{name}" if b_path.is_file() else "/dev/null"
        if a_path.is_file() and b_path.is_file() and _entry(a_path)[0] != _entry(b_path)[0]:
            chunks.append(f"mode of src/{name}: {'executable' if _entry(b_path)[0] else 'not executable'}\n")
        try:
            before, after = _lines(a_path), _lines(b_path)
        except UnicodeDecodeError:
            chunks.append(f"Binary files {a} and {b} differ\n")
            continue
        chunks.extend(difflib.unified_diff(before, after, a, b))
    return "".join(chunks)


def save_snapshot(original: Path, snapshot: Path, files: list[str], dest: Path) -> None:
    """Keep a snapshot as the files it changes: `files/<path>` for each changed or new file (with its mode), and
    `deleted.txt` listing the original files it removes."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w:gz") as tar:
        deleted = []
        for name in files:
            if (snapshot / name).is_file():
                tar.add(snapshot / name, arcname=f"files/{name}")
            else:
                deleted.append(name)
        data = "".join(f"{name}\n" for name in deleted).encode()
        info = tarfile.TarInfo("deleted.txt")
        info.size = len(data)
        tar.addfile(info, io.BytesIO(data))
    dest.write_bytes(buffer.getvalue())


def rebuild_snapshot(original: Path, saved: Path, dest: Path, sha256: str) -> None:
    """Make a kept snapshot again at `dest`: the original source with the saved files applied. Raises
    SnapshotError unless the result has the approved hash."""
    shutil.copytree(original, dest, symlinks=True)
    with tarfile.open(saved, "r:gz") as tar:
        deleted = tar.extractfile("deleted.txt")
        for name in (deleted.read().decode().splitlines() if deleted else []):
            (dest / name).unlink(missing_ok=True)
        members = [m for m in tar.getmembers() if m.name.startswith("files/") and m.isfile()]
        for member in members:
            member.name = member.name.removeprefix("files/")
        tar.extractall(dest, members=members, filter="data")
    if tree_sha256(dest) != sha256:
        raise SnapshotError(f"the rebuilt source does not match the approved snapshot {sha256[:12]}")


def write_diff(before_root: Path, after_root: Path, files: list[str], dest: Path) -> None:
    """Write diff_text to `dest`."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(diff_text(before_root, after_root, files), encoding="utf-8")


def _files(root: Path) -> set[str]:
    return {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()}


def _entry(path: Path) -> tuple[bool, bytes]:
    return bool(path.stat().st_mode & 0o111), path.read_bytes()


def _lines(path: Path) -> list[str]:
    return path.read_bytes().decode("utf-8").splitlines(keepends=True) if path.is_file() else []

