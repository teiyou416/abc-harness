"""`abc-harness clean` and `/clean`: free disk space in `runs/` (docs/project-spec.md, "What each task saves").

Kept tasks stay until the researcher deletes them. `plan_cleanup` lists what the harness may remove without
being told which task:

- a task's temporary folder (`runs/.cache/tmp/<task_id>/`, its workspace) left by a harness that crashed,
  a day after it last changed;
- the kept replies (`replies/`) of a session that has ended.

The researcher deletes kept evidence by name: `plan_task_removal` for one task folder, `plan_session_removal`
for a whole session folder, `plan_tuning_removal` for the tasks of one tuning run (its `summary.md` and
`results.jsonl` stay). `session.md` and `runs/README.md` keep a deleted task's line, marked as having no
evidence left. Callers show the list and ask before `apply_cleanup`.
"""

from __future__ import annotations

import os
import shutil
import time
from dataclasses import dataclass
from pathlib import Path

from abc_harness.execution import record
from abc_harness.execution.sessions import REPLIES, SESSION_FILE, is_active

LARGE_RUNS_BYTES = 5 * 1024**3  # above this, chat says where the space goes
LEFTOVER_SECONDS = 24 * 3600  # a temporary folder is listed once it is this old


class CleanupError(Exception):
    """A named task, session or tuning run that cannot be deleted; the message is for the researcher."""


@dataclass(frozen=True)
class Removal:
    path: Path
    size: int
    what: str  # "leftover", "reply", "task", "session", or "tuning"
    detail: str


def plan_cleanup(runs_root: Path, now: float | None = None) -> list[Removal]:
    """What the harness may remove under `runs_root` without being told which task, removing nothing."""
    now = time.time() if now is None else now
    removals = []
    tmp = runs_root / ".cache" / "tmp"
    for folder in sorted(p for p in tmp.iterdir() if p.is_dir()) if tmp.is_dir() else []:
        if now - _changed(folder) > LEFTOVER_SECONDS:
            removals.append(Removal(folder, dir_size(folder), "leftover", "working files left by a crash"))
    for replies in sorted(runs_root.glob(f"*/{REPLIES}")):
        if replies.is_dir() and not is_active(replies.parent):
            for reply in sorted(p for p in replies.iterdir() if p.is_dir()):
                removals.append(Removal(reply, dir_size(reply), "reply", "kept reply of an ended session"))
    return removals


def _inside(runs_root: Path, name: str) -> Path:
    """A path the researcher named: as given, or relative to runs_root; it must lie inside runs_root."""
    path = Path(name)
    if not path.exists():
        path = runs_root / name
    try:
        path.resolve().relative_to(runs_root.resolve())
    except ValueError as e:
        raise CleanupError(f"{name} is not inside {runs_root}") from e
    return path


def plan_task_removal(runs_root: Path, name: str) -> list[Removal]:
    """Delete one kept task folder. Refuses a path that is not an ended task folder in runs_root."""
    folder = _inside(runs_root, name)
    if not record.is_task_folder(folder):
        raise CleanupError(f"no task folder {name!r} in {runs_root}; name it as <session folder>/<task folder>")
    status = record.manifest(folder).get("status")
    session = record.session_of(folder)
    if status is None and session is not None and is_active(session):
        raise CleanupError(f"{name} has no end record yet; it may still be running")
    return [Removal(folder, dir_size(folder), "task", str(status or "no end record"))]


def plan_session_removal(runs_root: Path, name: str) -> list[Removal]:
    """Delete a whole session folder: its tasks, session.md, and trace."""
    folder = _inside(runs_root, name)
    if folder.parent.resolve() != runs_root.resolve() or not folder.is_dir() or not (
            (folder / SESSION_FILE).is_file() or (folder / "trace.jsonl").is_file()):  # fmt: skip
        raise CleanupError(f"no session folder {name!r} in {runs_root}")
    if is_active(folder):
        raise CleanupError(f"{name} is still running")
    tasks = sum(1 for p in folder.iterdir() if p.is_dir() and record.is_task_folder(p))
    return [Removal(folder, dir_size(folder), "session", f"{tasks} kept tasks")]


def plan_tuning_removal(runs_root: Path, run_id: str) -> list[Removal]:
    """Delete the tasks of one tuning run, keeping its summary and rows."""
    run_dir = runs_root / "tuning" / run_id
    if "/" in run_id or run_id.startswith(".") or not run_dir.is_dir():
        raise CleanupError(f"no tuning run {run_id!r} in {runs_root / 'tuning'}")
    tasks = [p for p in sorted(run_dir.iterdir()) if p.is_dir()]
    return [Removal(p, dir_size(p), "tuning", f"task of {run_id}") for p in tasks]


def apply_cleanup(removals: list[Removal]) -> int:
    """Remove what a plan listed. Returns the bytes freed."""
    freed = 0
    for r in removals:
        if not r.path.exists():
            continue
        session = record.session_of(r.path) if r.what == "task" else None
        shutil.rmtree(r.path)
        freed += r.size
        if session is not None:
            _mark_deleted(session, r.path)
    return freed


def _mark_deleted(session: Path, folder: Path) -> None:
    """Say in session.md that a task folder it links to was deleted."""
    path = session / SESSION_FILE
    if not path.is_file():
        return
    rel = folder.relative_to(session).as_posix()
    text = path.read_text(encoding="utf-8")
    link = f"[{rel}/report.md]({rel}/report.md)"
    path.write_text(text.replace(link, f"{rel}/ (deleted: no evidence left)"), encoding="utf-8")


def describe(removals: list[Removal], runs_root: Path) -> list[str]:
    """One line per removal and a total, for the preview."""
    kinds = {"leftover": "working files", "reply": "kept reply", "task": "kept task", "session": "session",
             "tuning": "tuning task"}  # fmt: skip
    lines = []
    for r in removals:
        path = r.path.relative_to(runs_root) if r.path.is_relative_to(runs_root) else r.path
        lines.append(f"  {human_size(r.size):>9}  {kinds[r.what]} {path} ({r.detail})")
    lines.append(f"  {human_size(sum(r.size for r in removals)):>9}  in total")
    return lines


def kept_tasks(runs_root: Path) -> list[Path]:
    """Every kept task folder in the session folders under runs_root."""
    return record.task_folders(runs_root)


def dir_size(path: Path) -> int:
    total = 0
    for root, _dirs, files in os.walk(path):
        for name in files:
            try:
                total += os.lstat(os.path.join(root, name)).st_size
            except OSError:
                pass
    return total


def human_size(size: float) -> str:
    for unit in ("B", "KB", "MB"):
        if size < 1024:
            return f"{size:.0f} {unit}" if unit == "B" else f"{size:.1f} {unit}"
        size /= 1024
    return f"{size:.1f} GB"


def _changed(folder: Path) -> float:
    """The last time anything under the folder changed."""
    times = [folder.stat().st_mtime]
    for root, dirs, files in os.walk(folder):
        for name in dirs + files:
            try:
                times.append(os.lstat(os.path.join(root, name)).st_mtime)
            except OSError:
                pass
    return max(times)
