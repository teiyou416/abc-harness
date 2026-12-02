"""A kept task's raw output, packed into one archive when the task ends (docs/project-spec.md, "What each task
saves").

During a task `raw/<run_id>/` holds plain files, so measuring, remeasuring, the validation check and figures read
them directly. When a kept task ends, `pack` writes the whole folder to `raw.tar.gz` and removes it; the files keep
their paths (`raw/<run_id>/stdout.txt`) inside the archive, which `results.json` names. `read_member` and
`members` let read_file and search_files reach them in a packed task.
"""

from __future__ import annotations

import shutil
import tarfile
from pathlib import Path

RAW_DIR = "raw"
ARCHIVE = "raw.tar.gz"


def folder_bytes(folder: Path) -> int:
    return sum(f.stat().st_size for f in folder.rglob("*") if f.is_file()) if folder.is_dir() else 0


def pack(task_dir: Path) -> int:
    """Pack `raw/` into `raw.tar.gz` and remove the folder; returns the bytes saved (0 when there is nothing to
    pack). The archive is written under a temporary name and renamed, so a crash never leaves a partial one; a
    folder left beside a finished archive is the end of an interrupted pack and is removed."""
    raw, archive = task_dir / RAW_DIR, task_dir / ARCHIVE
    if not raw.is_dir():
        return 0
    if archive.is_file():
        shutil.rmtree(raw)
        return 0
    before = folder_bytes(raw)
    partial = archive.with_name(ARCHIVE + ".partial")
    with tarfile.open(partial, "w:gz") as tar:
        tar.add(raw, arcname=RAW_DIR)
    partial.replace(archive)
    shutil.rmtree(raw)
    return before - archive.stat().st_size


def packed(task_dir: Path) -> bool:
    return (task_dir / ARCHIVE).is_file() and not (task_dir / RAW_DIR).exists()


def members(task_dir: Path, folder: str = RAW_DIR) -> list[str]:
    """The files in the archive under `folder` (a path such as `raw/<run_id>`), in archive order."""
    prefix = folder.rstrip("/") + "/"
    with tarfile.open(task_dir / ARCHIVE, "r:gz") as tar:
        return [m.name for m in tar.getmembers() if m.isfile() and m.name.startswith(prefix)]


def read_member(task_dir: Path, name: str) -> bytes | None:
    """One file of the archive by its path (`raw/<run_id>/stdout.txt`), or None if it holds no such file. Reading
    streams through the archive up to that file, so a large archive can take seconds."""
    with tarfile.open(task_dir / ARCHIVE, "r:gz") as tar:
        for member in tar:
            if member.name == name and member.isfile():
                f = tar.extractfile(member)
                return f.read() if f else None
    return None
