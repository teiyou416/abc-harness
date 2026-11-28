"""The playground's copy-back (docs/project-spec.md, "Playground").

The agent changes simulator source and its metric script inside its playground sandbox. After each command the
runner compares the sandbox's `/work/src` and `/work/analysis` with the host copy in the task workspace by
content, and brings back what changed as a `CopyBack`; the task commits it to the host copy all at once, or not at
all. Only regular files travel: a symlink, hard link, device or other special file is refused and named. The same
scan runs on the host and, as a Python script, inside the sandbox, so both sides list files the same way.
"""

from __future__ import annotations

import shutil
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from typing import Any

# Where the playground keeps each folder; the host copy holds src/ and analysis/ under the same names.
SOURCE = "/work/src"  # one folder per simulator, writable
ORIGINAL = "/work/original"  # one folder per simulator, read-only
ANALYSIS = "/work/analysis"  # the metric script
SCRATCH = "/work/scratch"  # builds and trial output; the working directory; never copied back
WORK = "/work"
COPIED = ("src", "analysis")  # the folders under /work that come back to the host copy

MAX_FILES = 10_000  # changed files one command may bring back
MAX_BYTES = 100 * 1024 * 1024  # and their total size

# The scan, as source: run here through `scan()`, and in the sandbox with `python3 -c SCAN_SCRIPT /work src analysis`.
SCAN_SCRIPT = r'''
import hashlib, json, os, stat, sys

def scan(base, folders):
    """Every regular file under base/<folder>: relative path -> [sha256, executable, size]; the rest is refused."""
    files, refused = {}, []
    for folder in folders:
        for top, dirs, names in os.walk(os.path.join(base, folder)):
            for name in list(dirs):
                if os.path.islink(os.path.join(top, name)):
                    dirs.remove(name)
                    names.append(name)
            for name in names:
                path = os.path.join(top, name)
                rel = os.path.relpath(path, base).replace(os.sep, "/")
                st = os.lstat(path)
                if not stat.S_ISREG(st.st_mode) or st.st_nlink > 1:
                    refused.append(rel)
                    continue
                digest = hashlib.sha256()
                with open(path, "rb") as f:
                    for chunk in iter(lambda: f.read(1 << 20), b""):
                        digest.update(chunk)
                files[rel] = [digest.hexdigest(), bool(st.st_mode & 0o111), st.st_size]
    return {"files": files, "refused": sorted(refused)}

if __name__ == "__main__":
    print(json.dumps(scan(sys.argv[1], sys.argv[2:])))
'''
_namespace: dict[str, Any] = {"__name__": "abc_harness_scan"}
exec(compile(SCAN_SCRIPT, "playground scan", "exec"), _namespace)  # noqa: S102 - our own source, shared with the sandbox


class CopyBackError(Exception):
    """The command's changes could not come back; the host copy stays as it was."""


@dataclass
class CopyBack:
    """What one command changed under /work/src and /work/analysis, relative to /work."""

    files: dict[str, bytes] = field(default_factory=dict)  # new or changed content
    executable: dict[str, bool] = field(default_factory=dict)
    deleted: list[str] = field(default_factory=list)
    refused: list[str] = field(default_factory=list)  # special files, left out
    error: str | None = None  # set when nothing may be committed

    @property
    def changed(self) -> list[str]:
        return sorted([*self.files, *self.deleted])


def scan(base: Path) -> dict[str, Any]:
    """The scan of a host copy (or a Docker command's copy), in the sandbox script's form."""
    return _namespace["scan"](str(base), list(COPIED))


def compare(remote: dict[str, Any], local: dict[str, Any]) -> tuple[list[str], list[str]]:
    """(paths to fetch, paths to delete) for the host copy to match the command's result. Raises CopyBackError past
    the limits. A refused path is neither fetched nor deleted: the host keeps its last regular file."""
    theirs, ours = remote["files"], local["files"]
    for path in theirs:
        _check(path)
    fetch = sorted(p for p, entry in theirs.items() if ours.get(p, [None, None])[:2] != entry[:2])
    deleted = sorted(p for p in ours if p not in theirs and p not in remote["refused"])
    size = sum(theirs[p][2] for p in fetch)
    if len(fetch) > MAX_FILES or size > MAX_BYTES:
        raise CopyBackError(f"the command changed {len(fetch)} files ({size / 1e6:.1f} MB) under /work/src and "
                            f"/work/analysis, more than the {MAX_FILES} files and {MAX_BYTES // 2**20} MB that may "
                            "come back; keep build and run output in /work/scratch")  # fmt: skip
    return fetch, deleted


def commit(host: Path, changes: CopyBack) -> None:
    """Apply a copy-back to the host copy all at once: build the new copy beside it, then swap the two."""
    staging, old = host.with_name(f"{host.name}.new"), host.with_name(f"{host.name}.old")
    for leftover in (staging, old):
        if leftover.exists():
            shutil.rmtree(leftover)
    shutil.copytree(host, staging)
    for rel in changes.deleted:
        (staging / rel).unlink(missing_ok=True)
    for rel, data in changes.files.items():
        target = staging / rel
        for parent in reversed(target.relative_to(staging).parents[:-1]):
            if (staging / parent).is_file():  # a file became a folder
                (staging / parent).unlink()
        if target.is_dir():  # a folder became a file
            shutil.rmtree(target)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        target.chmod(0o755 if changes.executable.get(rel) else 0o644)
    _prune(staging)
    host.rename(old)
    staging.rename(host)
    shutil.rmtree(old)


def _prune(root: Path) -> None:
    """Remove folders left empty by deletions, below the copied folders and each simulator's source folder."""
    keep = {root / name for name in COPIED} | {p for p in (root / "src").iterdir() if p.is_dir()}
    for folder in sorted((p for p in root.rglob("*") if p.is_dir()), key=lambda p: len(p.parts), reverse=True):
        if folder not in keep and not any(folder.iterdir()):
            folder.rmdir()


def _check(path: str) -> None:
    parts = PurePosixPath(path).parts
    if PurePosixPath(path).is_absolute() or ".." in parts or not parts or parts[0] not in COPIED:
        raise CopyBackError(f"unexpected path {path!r} in the playground's listing")
