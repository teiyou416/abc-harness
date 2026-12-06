"""`runs/README.md`: one line per session folder, newest first (docs/project-spec.md, "What each task saves").

`write_index` rebuilds it from the session folders, so it never disagrees with them; a session writes it when
it ends. `rebuild` (`abc-harness results`) first adds to each `session.md` the requests a crash left out of it
(`recover_session_file`), from the session's trace and its task folders.
"""

from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path

from abc_harness.execution import record
from abc_harness.execution.sessions import (
    SESSION_FILE,
    Entry,
    is_active,
    read_session_file,
    session_counts,
    write_session_file,
)
from abc_harness.execution.trace import TRACE_FILE, read_trace

INDEX_FILE = "README.md"


def session_folders(runs_root: Path) -> list[Path]:
    """The session folders in runs/: each holds a trace or a session.md."""
    if not runs_root.is_dir():
        return []
    return sorted(p for p in runs_root.iterdir() if p.is_dir() and not p.name.startswith(".")
                  and ((p / TRACE_FILE).is_file() or (p / SESSION_FILE).is_file()))  # fmt: skip


def write_index(runs_root: Path) -> None:
    rows = []
    for folder in sorted(session_folders(runs_root), key=lambda p: p.name, reverse=True):
        tasks = [p for p in sorted(folder.iterdir()) if p.is_dir() and record.is_task_folder(p)]
        requests = _requests(folder)
        state = " (running)" if is_active(folder) else "" if (folder / SESSION_FILE).is_file() else " (no session.md)"
        cells = ", ".join(f"[{t.name}]({folder.name}/{t.name}/report.md)" for t in tasks) or "-"
        link = f"[{folder.name}]({folder.name}/{SESSION_FILE})" if (folder / SESSION_FILE).is_file() else folder.name
        rows.append(f"| {link}{state} | {requests} | {len(tasks)} | {cells} |")
    lines = [
        "# Runs",
        "",
        "One line per session (a chat, one `ask`, or one `run`), newest first. A session's `session.md` lists every",
        "request with its answer; each kept task's folder holds `report.md`, `figures/`, and `record/` (the evidence).",
        "Rebuild this file with `abc-harness results`; tuning runs are under `tuning/`.",
        "",
        "| Session | Requests | Kept tasks | Task folders |",
        "|---|---|---|---|",
        *rows,
    ]
    (runs_root / INDEX_FILE).write_text("\n".join(lines) + "\n", encoding="utf-8")


def rebuild(runs_root: Path) -> list[Path]:
    """Recover session.md in each session folder a crash left behind, then write the index. Returns the folders
    whose session.md was written."""
    written = [folder for folder in session_folders(runs_root) if recover_session_file(folder)]
    if runs_root.is_dir():
        write_index(runs_root)
    return written


def recover_session_file(folder: Path) -> bool:
    """Add to session.md each task the trace shows as started and the file does not list: a crash left it out.
    The requests already in the file stay as written. A session a running harness owns is left alone, and so is
    a file whose third line cannot be read. Returns whether it wrote the file."""
    if is_active(folder):
        return False
    path = folder / SESSION_FILE
    earlier = path.read_text(encoding="utf-8") if path.is_file() else None
    if earlier is not None and session_counts(earlier) is None:
        return False
    listed = {e.task_id for e in read_session_file(folder)} if earlier is not None else set()
    missing = [e for e in _entries_from_trace(folder) if e.task_id not in listed]
    if earlier is not None and not missing:
        return False
    write_session_file(folder, missing, None, None, earlier=earlier)
    return True


def _entries_from_trace(folder: Path) -> list[Entry]:
    events = read_trace(folder / TRACE_FILE)
    folders = {record.manifest(p).get("task_id"): p for p in folder.iterdir() if p.is_dir() and record.is_task_folder(p)}
    entries: dict[str, Entry] = {}
    last_text: dict[str, str | None] = {}
    for e in events:
        task_id = e.get("task_id")
        if not task_id:
            continue
        if e["event"] == "task_started":
            when = _local_time(e.get("ts", ""))
            entries[task_id] = Entry(task_id, str(e.get("question") or e.get("plan_file") or ""), None,
                                     "unfinished", "the harness stopped before the request ended",
                                     folders.get(task_id), str(e.get("model") or ""), when)  # fmt: skip
        elif e["event"] == "task_finished" and task_id in entries:
            entries[task_id].status, entries[task_id].stop_reason = str(e.get("status")), str(e.get("stop_reason"))
        elif e["event"] == "model_call" and task_id in entries:
            last_text[task_id] = None if e.get("tool_uses") else e.get("text") or None
    for entry in entries.values():
        if entry.folder is not None:
            report = (entry.folder / record.REPORT)
            entry.answer = _answer(report.read_text(encoding="utf-8")) if report.is_file() else None
        elif entry.status == "not_executed":  # a finished reply: its answer is the text of its last model call
            entry.answer = last_text.get(entry.task_id)
    return list(entries.values())


def _answer(report: str) -> str | None:
    from abc_harness.execution.report import ANSWER_END, ANSWER_START, split_summary

    if ANSWER_START in report:  # the answer may hold ## headings, which end the section for split_summary
        answer = report.split(ANSWER_START, 1)[1].split(ANSWER_END, 1)[0]
    else:
        answer, _ = split_summary(report)
    return answer.strip() or None


def _requests(folder: Path) -> int:
    path = folder / SESSION_FILE
    if not path.is_file():
        return sum(1 for e in read_trace(folder / TRACE_FILE) if e.get("event") == "task_started")
    text = path.read_text(encoding="utf-8")
    # The count write_session_file puts on line 3; the headings below it can also come from a question or answer.
    counts = session_counts(text)
    return counts[1] if counts else sum(1 for line in text.splitlines() if re.match(r"## \d+\. ", line))


def _local_time(ts: str) -> str:
    try:
        return f"{datetime.fromisoformat(ts).astimezone():%H:%M}"
    except ValueError:
        return ""
