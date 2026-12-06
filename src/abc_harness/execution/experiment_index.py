"""The experiment index: `runs/.cache/index.sqlite`, a disposable SQLite index of what earlier sessions ran
(docs/project-spec.md, "What each task saves").

The files in the session folders stay the only place evidence lives. `rebuild` is the one code path that writes
the index: it reads every session folder and builds the whole database again, so there is no sync and no
migration, and deleting the file loses nothing. Tuning runs and `runs/.cache/` are left out.
"""

from __future__ import annotations

import json
import os
import sqlite3
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any

from abc_harness.execution import record
from abc_harness.execution.results import session_folders
from abc_harness.execution.sessions import is_active
from abc_harness.execution.trace import TRACE_FILE
from abc_harness.planning.approval import read_decisions

INDEX_FILE = "index.sqlite"
TUNING = "tuning"
UNKNOWN_KIND = "unknown"  # a session started before the trace recorded its kind
_EVENTS = ("session_started", "session_resumed", "task_started", "task_finished")

# Also shown to the agent in the description of query_experiments. Parameter and metric names differ per
# simulator and plan, so they are JSON columns.
SCHEMA = """\
CREATE TABLE sessions (  -- one row per session folder
  folder TEXT PRIMARY KEY,  -- its name under the runs folder
  kind TEXT,  -- chat, ask, run, or unknown
  started TEXT,  -- local time, ISO 8601
  title TEXT,  -- the first kept task's plan title, else the first question
  requests INTEGER,
  kept_tasks INTEGER,
  active INTEGER  -- 1 while a running harness owns the session
);
CREATE TABLE tasks (  -- one row per request of a session
  session TEXT,  -- sessions.folder
  task_id TEXT,
  kept INTEGER,  -- 1 if the task has a task folder; 0 for a chat reply or a plan that never ran
  folder TEXT,  -- '<session folder>/<task folder>', NULL unless kept; read it at sessions/<folder>/
  started TEXT,
  question TEXT,
  title TEXT,  -- the title of the plan run last
  simulator TEXT,
  status TEXT,  -- completed, partial, stopped_by_limit, rejected, not_executed, failed, or unfinished
  approved_by TEXT  -- who approved the plan run last: researcher, auto mode, ...
);
CREATE TABLE runs (  -- one row per simulation run of a kept task
  task_folder TEXT,  -- tasks.folder
  run_id TEXT,
  configuration TEXT,
  seed INTEGER,
  status TEXT,  -- completed, failed, timeout, or missing
  duration_seconds REAL,
  plan_version TEXT,
  source_sha256 TEXT,  -- the source snapshot the run used
  params TEXT,  -- JSON object, e.g. params->>'INTERVAL'
  metrics TEXT  -- JSON object, e.g. metrics->>'stale_rate'
);
"""


def index_path(runs_root: Path) -> Path:
    return runs_root / ".cache" / INDEX_FILE


def rebuild(runs_root: Path) -> Path:
    """Build the whole index from the session folders into a temporary file, then put it in place of the old
    one, so a reader never sees a half-built index. A session folder that cannot be read is left out."""
    path = index_path(runs_root)
    path.parent.mkdir(parents=True, exist_ok=True)
    handle, temp_name = tempfile.mkstemp(dir=path.parent, prefix=INDEX_FILE, suffix=".tmp")
    os.close(handle)
    temp = Path(temp_name)
    try:
        db = sqlite3.connect(temp)
        try:
            db.executescript(SCHEMA)
            for folder in session_folders(runs_root):
                if folder.name == TUNING:
                    continue
                try:
                    session, tasks, runs = _session_rows(folder)
                except Exception:  # noqa: BLE001, S112 - a damaged session folder must not stop a session
                    continue
                db.execute("INSERT INTO sessions VALUES (?, ?, ?, ?, ?, ?, ?)", session)
                db.executemany("INSERT INTO tasks VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", tasks)
                db.executemany("INSERT INTO runs VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", runs)
            db.commit()
        finally:
            db.close()
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)
    return path


def session_rows(runs_root: Path) -> list[dict[str, Any]]:
    """The `sessions` table of a fresh index, newest first: what `chat --resume` lists and checks."""
    db = sqlite3.connect(rebuild(runs_root))
    try:
        db.row_factory = sqlite3.Row
        return [dict(row) for row in db.execute("SELECT * FROM sessions ORDER BY started DESC, folder DESC")]
    finally:
        db.close()


def _session_rows(folder: Path) -> tuple[tuple[Any, ...], list[tuple[Any, ...]], list[tuple[Any, ...]]]:
    """The rows of one session folder: its requests from the trace, and each kept task from its record."""
    kind, started = UNKNOWN_KIND, None
    tasks: dict[str, dict[str, Any]] = {}  # by task ID, in the order the requests started
    for event in _trace_events(folder / TRACE_FILE):
        name, task_id = event.get("event"), event.get("task_id")
        if name not in _EVENTS:
            continue
        if name == "session_started":
            kind, started = str(event.get("kind") or UNKNOWN_KIND), _local(event.get("ts"))
        elif name == "session_resumed":  # a resumed session is a chat session from then on
            kind = str(event.get("kind") or kind)
        elif name == "task_started" and task_id:
            tasks[task_id] = {"started": _local(event.get("ts")), "status": "unfinished",
                              "question": str(event.get("question") or event.get("plan_file") or "")}  # fmt: skip
        elif name == "task_finished" and task_id in tasks:
            tasks[task_id]["status"] = str(event.get("status"))
    runs: list[tuple[Any, ...]] = []
    for task_folder in sorted(p for p in folder.iterdir() if p.is_dir() and record.is_task_folder(p)):
        manifest = record.manifest(task_folder)
        task = tasks.setdefault(str(manifest.get("task_id") or task_folder.name), {})  # a session without a trace
        plans = record.executed_plan_data(task_folder)
        approvals = [d for d in read_decisions(record.record_of(task_folder)) if d.decision == "approve"]
        rel = f"{folder.name}/{task_folder.name}"
        task.update(
            folder=rel,
            started=task.get("started") or _local(manifest.get("created_at")),
            question=task.get("question") or str(manifest.get("question") or ""),
            title=plans[-1].get("title") if plans else None,
            simulator=manifest.get("simulator") or (plans[-1].get("simulator") if plans else None),
            status=manifest.get("status") or task.get("status") or "unfinished",
            approved_by=approvals[-1].decided_by if approvals else None,
        )
        runs += [(rel, r.get("run_id"), r.get("configuration"), r.get("seed"), r.get("status"),
                  r.get("duration_seconds"), r.get("plan_version"), r.get("source_sha256"),
                  json.dumps(r.get("params") or {}), json.dumps(r.get("metrics") or {}))
                 for r in record.runs(task_folder)]  # fmt: skip
    rows = [(folder.name, task_id, int("folder" in t), t.get("folder"), t.get("started"), t.get("question"),
             t.get("title"), t.get("simulator"), t.get("status"), t.get("approved_by"))
            for task_id, t in tasks.items()]  # fmt: skip
    kept = [t for t in tasks.values() if "folder" in t]
    first = next(iter(tasks.values()), {})
    title = next((t["title"] for t in kept if t.get("title")), None) or " ".join(str(first.get("question", "")).split())[:120]
    started = started or _from_name(folder.name) or first.get("started")
    return (folder.name, kind, started, title or None, len(tasks), len(kept), int(is_active(folder))), rows, runs


def _trace_events(path: Path) -> list[dict[str, Any]]:
    """The session and task start and end events of a trace. Other lines are not parsed, and neither is a line
    cut short by a crash or still being written."""
    if not path.is_file():
        return []
    events = []
    with path.open(encoding="utf-8") as f:
        for line in f:
            if not any(f'"event": "{name}"' in line for name in _EVENTS):  # skip the long lines unparsed
                continue
            try:
                events.append(json.loads(line))
            except ValueError:
                continue
    return events


def _local(timestamp: Any) -> str | None:
    try:
        return datetime.fromisoformat(str(timestamp)).astimezone().isoformat(timespec="seconds")
    except ValueError:
        return None


def _from_name(name: str) -> str | None:
    """The start time a session folder's name begins with: '2026-12-02-1430-title' -> its local time."""
    try:
        return datetime.strptime(name[:15], "%Y-%m-%d-%H%M").astimezone().isoformat(timespec="seconds")
    except ValueError:
        return None
