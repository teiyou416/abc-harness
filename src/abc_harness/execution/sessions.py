"""A session's folder: its kept tasks, `session.md`, and the session's trace (docs/project-spec.md, "What each
task saves").

A chat session, one `abc-harness ask`, one `abc-harness run`, and one tuning run are each a session. The folder
is created when the session starts, named by its start time, and holds `trace.jsonl` from the first event on:
`session_started`, which records the session's kind.
A task gets a folder in it only when it is kept (`place`). `session.md` (every request with its full answer) is
written each time a request ends (`add`), so a crash loses no finished request; a request the crash cut off is
added afterwards from the trace (`recover_session_file` in execution/results.py). When the session ends, `close`
writes the end time into it, adds a title to the folder name, and rebuilds `runs/README.md`. A session
listed there also rebuilds the experiment index (execution/experiment_index.py) when it starts, when one of its
kept tasks ends, and when it ends.

A chat session can be resumed later (`resume`): the session writes into the same folder again. The trace is
appended to, kept tasks continue the numbering, the folder keeps its name, and `session.md` keeps its earlier
requests as they are, because it is the only place a chat reply's answer is saved.
"""

from __future__ import annotations

import os
import re
import secrets
import sqlite3
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

from abc_harness.execution.trace import TRACE_FILE, Trace, TraceFile

CHAT, ASK, RUN, TUNING = "chat", "ask", "run", "tuning"  # a session's kind

SESSION_FILE = "session.md"
ACTIVE_FILE = "active.pid"  # in a running session's folder: the process ID that owns it
REPLIES = "replies"
SLUG_CHARS = 48
QUESTION, ANSWER = "**Question**", "**Answer**"  # the two parts of a request in session.md


def slug(text: str, fallback: str = "task") -> str:
    """Lowercase ASCII letters, digits and hyphens: 'Selfish mining (γ=0) vs honest' -> 'selfish-mining-0-vs-honest'."""
    words = re.findall(r"[a-z0-9]+", text.lower())
    out = ""
    for word in words:
        candidate = f"{out}-{word}" if out else word
        if len(candidate) > SLUG_CHARS:
            break
        out = candidate
    return out or fallback


def mark_active(folder: Path) -> None:
    (folder / ACTIVE_FILE).write_text(str(os.getpid()), encoding="utf-8")


def is_active(folder: Path) -> bool:
    """Whether a running harness owns the session: its process is alive."""
    try:
        pid = int((folder / ACTIVE_FILE).read_text(encoding="utf-8").strip())
        os.kill(pid, 0)
    except (OSError, ValueError):
        return False
    return True


class ResumeError(ValueError):
    """A session folder that cannot be resumed; the message says why."""


@dataclass
class Entry:
    """One request of the session, as session.md lists it."""

    task_id: str
    question: str
    answer: str | None
    status: str
    stop_reason: str
    folder: Path | None  # the task folder, if the task was kept (or its reply kept)
    model: str = ""
    started: str = ""  # local time, HH:MM


class SessionFolder:
    """`path` puts the session in a given folder (a tuning run's) and keeps that name; tasks placed with a `name`
    get that folder name instead of a number and their plan title. `kind` is CHAT, ASK, RUN or TUNING; a
    session made without one (a task outside any session) records none. `resume` continues the session in an
    existing session folder, or raises ResumeError."""

    def __init__(self, runs_root: Path, path: Path | None = None, keep_replies: bool = False,
                 index: bool = True, kind: str | None = None, resume: Path | None = None) -> None:  # fmt: skip
        self.runs_root = runs_root
        self.earlier: str | None = None  # a resumed session: session.md as the session left it
        if resume is not None:
            self.earlier = _earlier_session_file(resume)
            path = resume
        self.started = datetime.now().astimezone()
        self.session_id = f"{self.started:%Y%m%d-%H%M%S}-{secrets.token_hex(3)}"
        self.fixed_name = path is not None
        self.dir = path if path is not None else _unique(runs_root / f"{self.started:%Y-%m-%d-%H%M}")
        self.dir.mkdir(parents=True, exist_ok=True)
        mark_active(self.dir)
        self.trace_file = TraceFile(self.dir / TRACE_FILE)
        Trace(self.trace_file).event("session_started" if resume is None else "session_resumed",
                                     session_id=self.session_id, kind=kind)  # fmt: skip
        self.keep_replies = keep_replies
        self.index = index  # list the session in runs/README.md and the experiment index
        # A tuning run measures the harness, so the researcher's earlier experiments must not change its numbers.
        self.reads_index = kind != TUNING
        self.entries: list[Entry] = []
        self.kept = 0 if resume is None else _highest_number(self.dir)
        self.title: str | None = None  # the first approved plan's title
        self.closed = False
        self.reindex()

    def reindex(self) -> None:
        """Rebuild the experiment index, if it lists this session. A failure leaves the old index in place."""
        if not self.index:
            return
        from abc_harness.execution.experiment_index import rebuild

        try:
            rebuild(self.runs_root)
        except (OSError, sqlite3.Error):
            pass  # the next session, or `abc-harness results`, rebuilds it

    def trace(self, task_id: str, redact: Callable[[str], str] | None = None,
              listener: Callable[[dict[str, Any]], None] | None = None) -> Trace:  # fmt: skip
        return Trace(self.trace_file, redact, listener, task_id)

    def place(self, task_id: str, title: str, reply: bool = False, name: str | None = None) -> Path:
        """Create a task's folder: `<NN>-<title>` for a kept task, `replies/<task_id>` for a kept reply, or
        `name` as given."""
        if reply:
            folder = self.dir / REPLIES / task_id
        elif name is not None:
            folder = _unique(self.dir / slug(name))
        else:
            self.kept += 1
            folder = _unique(self.dir / f"{self.kept:02d}-{slug(title)}")
            if self.title is None:
                self.title = title
        folder.mkdir(parents=True)
        return folder

    def add(self, entry: Entry) -> None:
        """A request ended: list it in session.md now, so that it is there if the harness dies."""
        self.entries.append(entry)
        write_session_file(self.dir, self.entries, self.started, None, earlier=self.earlier)

    def close(self) -> Path:
        """End the session: write its end time into session.md, name the folder by its title, and rebuild the runs index. Returns
        the folder's final path. Safe to call twice."""
        if self.closed:
            return self.dir
        self.closed = True
        self.trace_file.close()
        write_session_file(self.dir, self.entries, self.started, datetime.now().astimezone(), earlier=self.earlier)
        (self.dir / ACTIVE_FILE).unlink(missing_ok=True)
        if not self.fixed_name:
            title = self.title or _question_title(self.entries)
            target = _unique(self.dir.with_name(f"{self.dir.name}-{slug(title, 'chat')}"))
            try:
                self.dir.rename(target)
                for entry in self.entries:
                    if entry.folder is not None and entry.folder.is_relative_to(self.dir):
                        entry.folder = target / entry.folder.relative_to(self.dir)
                self.dir = target
            except OSError:
                pass  # the folder keeps its start-time name
        if self.index:
            from abc_harness.execution.results import write_index

            try:
                write_index(self.runs_root)
            except OSError:
                pass  # `abc-harness results` rebuilds it
            self.reindex()  # the folder has its final name now
        return self.dir


def write_session_file(folder: Path, entries: list[Entry], started: datetime | None, ended: datetime | None,
                       earlier: str | None = None) -> None:  # fmt: skip
    """`session.md`: every request of the session, its outcome, its full answer, and its task folder.

    `earlier` is the file as a resumed session or a recovery found it. Its requests stay exactly as written and
    `entries` are added after them: a chat reply's answer is saved nowhere else, so it is never written again
    from other records. Without `ended` the third line gives no end time: the session is running, or crashed."""
    kept = sum(1 for e in entries if e.folder is not None and e.folder.parent == folder)
    counts = session_counts(earlier) if earlier is not None else None
    if earlier is not None and counts is not None:
        old = earlier.rstrip("\n").split("\n")
        span = f"{counts[0]}, ended {ended:%Y-%m-%d %H:%M:%S}" if ended else counts[0]
        lines = [old[0], "", (f"{span}. {counts[1] + len(entries)} requests, {counts[2] + kept} kept tasks. "
                             f"Every event: [trace.jsonl]({TRACE_FILE})."), *old[3:], ""]  # fmt: skip
    else:
        when = f"{started:%Y-%m-%d %H:%M}" if started else folder.name[:15]
        lines = [f"# Session {when}", ""]
        span = f"Started {started:%Y-%m-%d %H:%M:%S}" if started else "Start time unknown"
        if ended:
            span += f", ended {ended:%H:%M:%S}"
        lines += [f"{span}. {len(entries)} requests, {kept} kept tasks. Every event: [trace.jsonl]({TRACE_FILE}).", ""]
    for number, e in enumerate(entries, start=counts[1] + 1 if counts else 1):
        first = " ".join(e.question.split())
        heading = first if len(first) <= 80 else first[:79] + "…"
        lines += [f"## {number}. {e.started + ' ' if e.started else ''}{heading}", ""]
        if e.folder is not None:
            rel = e.folder.relative_to(folder).as_posix() if e.folder.is_relative_to(folder) else str(e.folder)
            outcome = f"{e.status} ({e.stop_reason}): [{rel}/report.md]({rel}/report.md)"
        elif e.status == "not_executed":
            outcome = "answered without a simulation run"
        else:
            outcome = f"{e.status} ({e.stop_reason}); not kept, no simulation run started"
        model = f", model {e.model}" if e.model else ""
        lines += [f"Task `{e.task_id}`{model}. Outcome: {outcome}.", "", QUESTION, "", e.question.strip(), ""]
        lines += [ANSWER, "", (e.answer or "(no answer)").strip(), ""]
    (folder / SESSION_FILE).write_text("\n".join(lines), encoding="utf-8")


_COUNTS = re.compile(r"((?:Started|Start time unknown)[^.]*?)(?:, ended [^.]*)?\. (\d+) requests, (\d+) kept tasks\.")
_TASK_LINE = re.compile(r"Task `([^`]+)`(?:, model (.+?))?\. Outcome: (.*)\.$")
_KEPT_OUTCOME = re.compile(r"(\w+) \((.*)\): \[(.+)/report\.md\]\(")
_DROPPED_OUTCOME = re.compile(r"(\w+) \((.*)\); not kept")


def session_counts(text: str) -> tuple[str, int, int] | None:
    """What write_session_file puts on line 3: the start of the session, its requests, and its kept tasks."""
    lines = text.split("\n")
    found = _COUNTS.match(lines[2]) if len(lines) > 2 else None
    return (found[1], int(found[2]), int(found[3])) if found else None


def read_session_file(folder: Path) -> list[Entry]:
    """The requests `session.md` lists, for the session summary of a resumed chat session. A request heading
    counts only with the next number, its `Task` line and its question, since a question or an answer can hold headings too."""
    lines = (folder / SESSION_FILE).read_text(encoding="utf-8").rstrip("\n").split("\n")
    starts = []
    for i, line in enumerate(lines[:-4]):
        if line.startswith(f"## {len(starts) + 1}. ") and _TASK_LINE.match(lines[i + 2]) and lines[i + 4] == QUESTION:
            starts.append(i)
    entries = []
    for start, end in zip(starts, [*starts[1:], len(lines)], strict=False):
        section = lines[start:end]
        task_id, model, outcome = _TASK_LINE.match(section[2]).groups()  # type: ignore[union-attr]
        status, stop_reason, task_folder = "not_executed", "answered without a simulation run", None
        if found := _KEPT_OUTCOME.match(outcome):
            status, stop_reason = found[1], found[2]
            task_folder = folder / found[3] if (folder / found[3]).is_dir() else None  # None once it is deleted
        elif found := _DROPPED_OUTCOME.match(outcome):
            status, stop_reason = found[1], found[2]
        answer_at = section.index(ANSWER) if ANSWER in section else len(section)
        question = "\n".join(section[5:answer_at]).strip()
        answer = "\n".join(section[answer_at + 1:]).strip()
        entries.append(Entry(task_id, question, None if answer in ("", "(no answer)") else answer, status,
                             stop_reason, task_folder, model or ""))  # fmt: skip
    return entries


def _earlier_session_file(folder: Path) -> str:
    """`session.md` of a session folder about to be resumed, after adding what a crash left out of it."""
    if is_active(folder):
        raise ResumeError(f"{folder.name} is open in a running harness")
    from abc_harness.execution.results import recover_session_file

    try:
        recover_session_file(folder)
        text = (folder / SESSION_FILE).read_text(encoding="utf-8")
    except OSError as e:
        raise ResumeError(f"{folder.name} cannot be resumed: {e}") from e
    if session_counts(text) is None:
        raise ResumeError(f"{folder.name} cannot be resumed: line 3 of its {SESSION_FILE} does not give its "
                          "request count, so new requests cannot be added to it")  # fmt: skip
    return text


def _highest_number(folder: Path) -> int:
    """The highest number a task folder in the session folder starts with: '02-title' -> 2."""
    numbers = (re.match(r"(\d+)-", p.name) for p in folder.iterdir() if p.is_dir())
    return max((int(n[1]) for n in numbers if n), default=0)


def _question_title(entries: list[Entry]) -> str:
    """The first ASCII words of the first question, for a session that kept no task."""
    return " ".join(re.findall(r"[A-Za-z0-9]+", entries[0].question)[:6]) if entries else ""


def _unique(path: Path) -> Path:
    if not path.exists():
        return path
    n = 2
    while path.with_name(f"{path.name}-{n}").exists():
        n += 1
    return path.with_name(f"{path.name}-{n}")
