"""`runs/README.md`: one line per session folder, newest first (docs/project-spec.md, "What each task saves").

`write_index` rebuilds it from the session folders, so it never disagrees with them; a session writes it when
it ends. `rebuild` (`abc-harness results`) also writes `session.md` for a session folder a crash left without
one, from its trace and its task folders.
"""

from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path

from abc_harness.execution import record
from abc_harness.execution.sessions import SESSION_FILE, Entry, is_active, session_counts, write_session_file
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
    """Write session.md for each ended session folder without one, then the index. Returns the folders written."""
    written = []
    for folder in session_folders(runs_root):
        if write_missing_session_file(folder):
            written.append(folder)
    if runs_root.is_dir():
        write_index(runs_root)
    return written


def write_missing_session_file(folder: Path) -> bool:
    """Write session.md from the trace for an ended session folder without one. Returns whether it wrote it."""
    if (folder / SESSION_FILE).is_file() or is_active(folder):
        return False
    write_session_file(folder, _entries_from_trace(folder), None, None,
                       note="Written afterwards from the trace: the session ended without writing this file, "
                            "so answers of tasks that were not kept are missing.")  # fmt: skip
    return True


def _entries_from_trace(folder: Path) -> list[Entry]:
    events = read_trace(folder / TRACE_FILE)
    folders = {record.manifest(p).get("task_id"): p for p in folder.iterdir() if p.is_dir() and record.is_task_folder(p)}
    entries: dict[str, Entry] = {}
    for e in events:
        task_id = e.get("task_id")
        if not task_id:
            continue
        if e["event"] == "task_started":
            when = _local_time(e.get("ts", ""))
            entries[task_id] = Entry(task_id, str(e.get("question") or e.get("plan_file") or ""), None,
                                     "unfinished", "no end record", folders.get(task_id), str(e.get("model") or ""), when)  # fmt: skip
        elif e["event"] == "task_finished" and task_id in entries:
            entries[task_id].status, entries[task_id].stop_reason = str(e.get("status")), str(e.get("stop_reason"))
    for entry in entries.values():
        if entry.folder is not None:
            report = (entry.folder / record.REPORT)
            entry.answer = _answer(report.read_text(encoding="utf-8")) if report.is_file() else None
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
