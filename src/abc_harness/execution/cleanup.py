"""`abc-harness clean` and `/clean`: free disk space in `runs/` (docs/project-spec.md, "What each task saves").

Only a task that started an approved run is kept, until the researcher deletes it. `plan_cleanup` lists what
the harness may remove without being told which task, all of it from tasks that have ended:

- working files (`workspace/playground/`, `workspace/scratch/`) of a kept task that ended before the harness
  removed them itself;
- a task that ran no plan: one in `runs/` from before such tasks stopped being kept, or a chat reply in a
  session that has ended (a running chat's replies stay: its later requests read them);
- a task directory with no end record and no plan run, left by a harness that crashed. One a few hours old
  may still be running in another window, so these are listed only after a day.

The researcher deletes kept evidence by name: `plan_task_removal` for one task, `plan_tuning_removal` for the
tasks of one tuning run (its `summary.md` and `results.jsonl` stay). A deleted task's copy in `results/`
stays; the index marks its source as deleted. `plan_raw_packing` lists the ended kept and tuning tasks whose
`raw/` is not yet packed into `raw.tar.gz` (from before packing, or left by a crash); packing keeps the evidence.
Callers show the list and ask before `apply_cleanup`.
"""

from __future__ import annotations

import json
import os
import shutil
import time
from dataclasses import dataclass
from pathlib import Path

from abc_harness.execution import raw_archive
from abc_harness.execution.task import ran_a_plan
from abc_harness.execution.workspace import WORKING_DIRS

LARGE_RUNS_BYTES = 5 * 1024**3  # above this, chat says where the space goes
ACTIVE_FILE = "active.pid"  # in a running chat session's directory: the process ID that owns it
LEFTOVER_SECONDS = 24 * 3600  # a task with no end record is listed once its trace is this old
SPECIAL = ("sessions", "tuning")  # folders in runs/ that hold no task directly


class CleanupError(Exception):
    """A named task or tuning run that cannot be deleted; the message is for the researcher."""


@dataclass(frozen=True)
class Removal:
    path: Path
    size: int
    what: str  # "working", "unrun", "leftover", "task", "tuning", or "pack" (size: the raw/ folder)
    detail: str


def plan_cleanup(runs_root: Path, now: float | None = None) -> list[Removal]:
    """What the harness may remove under `runs_root` without being told which task, removing nothing."""
    now = time.time() if now is None else now
    removals = []
    for task_dir in _task_dirs(runs_root):
        status = _status(task_dir)
        if status is None:
            trace = task_dir / "trace.jsonl"
            age = now - (trace.stat().st_mtime if trace.exists() else task_dir.stat().st_mtime)
            if not ran_a_plan(task_dir) and age > LEFTOVER_SECONDS:
                removals.append(Removal(task_dir, dir_size(task_dir), "leftover", "no end record; no plan ran"))
        elif not ran_a_plan(task_dir):
            removals.append(Removal(task_dir, dir_size(task_dir), "unrun", status or "no status"))
        elif size := sum(dir_size(task_dir / "workspace" / name) for name in WORKING_DIRS):
            removals.append(Removal(task_dir / "workspace", size, "working", status))
    for replies in sorted(runs_root.glob("sessions/*/replies")):
        if replies.is_dir() and not _active(replies.parent):
            for reply in sorted(p for p in replies.iterdir() if p.is_dir()):
                removals.append(Removal(reply, dir_size(reply), "unrun", "chat reply of an ended chat"))
    return removals


def plan_task_removal(runs_root: Path, task_id: str) -> list[Removal]:
    """Delete one kept task: `runs/<task_id>/`. Refuses a name that is not an ended task there."""
    task_dir = runs_root / task_id
    if "/" in task_id or task_id in SPECIAL or task_id.startswith(".") or not task_dir.is_dir():
        raise CleanupError(f"no task {task_id!r} in {runs_root}")
    if _status(task_dir) is None and not _stale(task_dir):
        raise CleanupError(f"{task_id} has no end record yet; it may still be running")
    return [Removal(task_dir, dir_size(task_dir), "task", _status(task_dir) or "no end record")]


def plan_tuning_removal(runs_root: Path, run_id: str) -> list[Removal]:
    """Delete the tasks of one tuning run, keeping its summary and rows."""
    run_dir = runs_root / "tuning" / run_id
    if "/" in run_id or run_id.startswith(".") or not run_dir.is_dir():
        raise CleanupError(f"no tuning run {run_id!r} in {runs_root / 'tuning'}")
    tasks = [p for p in sorted(run_dir.iterdir()) if p.is_dir()]
    return [Removal(p, dir_size(p), "tuning", f"task of {run_id}") for p in tasks]


def plan_raw_packing(runs_root: Path) -> list[Removal]:
    """The ended kept and tuning tasks whose raw output is still a plain `raw/` folder."""
    tuning = runs_root / "tuning"
    tasks = kept_tasks(runs_root) + sorted(t for run in (tuning.iterdir() if tuning.is_dir() else []) if run.is_dir()
                                           for t in run.iterdir() if t.is_dir())  # fmt: skip
    return [Removal(t, raw_archive.folder_bytes(t / raw_archive.RAW_DIR), "pack", "raw/ to raw.tar.gz")
            for t in tasks if (t / raw_archive.RAW_DIR).is_dir() and _status(t) is not None]


def apply_cleanup(removals: list[Removal]) -> int:
    """Remove (or, for "pack", pack) what a plan listed. Returns the bytes freed."""
    freed = 0
    for r in removals:
        if not r.path.exists():
            continue
        if r.what == "pack":
            freed += raw_archive.pack(r.path)
            continue
        if r.what == "working":
            for name in WORKING_DIRS:
                shutil.rmtree(r.path / name, ignore_errors=True)
        else:
            shutil.rmtree(r.path)
        freed += r.size
    return freed


def describe(removals: list[Removal], runs_root: Path) -> list[str]:
    """One line per removal and a total, for the preview."""
    kinds = {"working": "working files in", "unrun": "task that ran no plan", "leftover": "unfinished task",
             "task": "kept task", "tuning": "tuning task", "pack": "raw output to pack in"}  # fmt: skip
    lines = []
    for r in removals:
        path = r.path.relative_to(runs_root) if r.path.is_relative_to(runs_root) else r.path
        lines.append(f"  {human_size(r.size):>9}  {kinds[r.what]} {path} ({r.detail})")
    lines.append(f"  {human_size(sum(r.size for r in removals)):>9}  in total")
    return lines


def kept_tasks(runs_root: Path) -> list[Path]:
    """The kept tasks: those in `runs/` that started an approved run."""
    return [p for p in _task_dirs(runs_root) if ran_a_plan(p)]


def mark_active(session_dir: Path) -> None:
    (session_dir / ACTIVE_FILE).write_text(str(os.getpid()), encoding="utf-8")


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


def _task_dirs(runs_root: Path) -> list[Path]:
    if not runs_root.is_dir():
        return []
    return sorted(p for p in runs_root.iterdir() if p.is_dir() and not p.name.startswith(".") and p.name not in SPECIAL)


def _status(task_dir: Path) -> str | None:
    """The task's end status, "" for an end record without one, or None while it has no end record."""
    try:
        manifest = json.loads((task_dir / "manifest.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return str(manifest["status"] or "") if "status" in manifest else None


def _stale(task_dir: Path) -> bool:
    trace = task_dir / "trace.jsonl"
    return time.time() - (trace.stat().st_mtime if trace.exists() else task_dir.stat().st_mtime) > LEFTOVER_SECONDS


def _active(session_dir: Path) -> bool:
    """Whether a running chat owns the session: its process is alive."""
    try:
        pid = int((session_dir / ACTIVE_FILE).read_text(encoding="utf-8").strip())
        os.kill(pid, 0)
    except (OSError, ValueError):
        return False
    return True
