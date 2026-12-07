"""Append-only event log of one session: `trace.jsonl` in the session folder, every task event naming its task.

A session (a chat, one `ask`, one `run`, or one tuning run) owns one `TraceFile`; each task writes through its
own `Trace`, which adds the task ID, redacts, and passes the event to the task's listener (the live terminal
output). `task_events` reads one task's events back (docs/project-spec.md, "What each task saves").
"""

from __future__ import annotations

import json
import threading
from collections import Counter
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

TRACE_FILE = "trace.jsonl"


class TraceFile:
    """The session's trace file: one JSON object per line, flushed after every event, so the trace stays
    readable after a crash or a kill. Safe to write from several threads, as parallel simulation runs do."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self._lock = threading.Lock()
        self._file = path.open("a", encoding="utf-8")

    def write(self, line: str) -> None:
        with self._lock:
            if self._file.closed:  # an event after the session ended still lands in the file
                self._file = self.path.open("a", encoding="utf-8")
            self._file.write(line + "\n")
            self._file.flush()

    def close(self) -> None:
        with self._lock:
            self._file.close()


class Trace:
    """One task's view of the session trace. Every line passes through `redact` first, so a secret that reaches
    an event by accident (for example inside an error message) is never written. An optional `listener`
    receives each event as written, for live display.

    `Trace(path)` opens a trace file of its own, for a task outside any session (tests)."""

    def __init__(
        self,
        file: TraceFile | Path,
        redact: Callable[[str], str] | None = None,
        listener: Callable[[dict[str, Any]], None] | None = None,
        task_id: str | None = None,
    ) -> None:
        self._owned = not isinstance(file, TraceFile)
        self.file = TraceFile(file) if isinstance(file, Path) else file
        self.path = self.file.path
        self.task_id = task_id
        self._redact = redact or (lambda text: text)
        self._listener = listener
        self._lock = threading.Lock()

    def event(self, kind: str, /, **fields: Any) -> None:
        """Append one event."""
        record: dict[str, Any] = {"ts": datetime.now(UTC).isoformat(timespec="milliseconds"), "event": kind}
        if self.task_id is not None:
            record["task_id"] = self.task_id
        record.update(fields)
        line = self._redact(json.dumps(record, ensure_ascii=False, default=str))
        with self._lock:
            self.file.write(line)
            if self._listener:
                # The listener sees the event exactly as written, after redaction.
                self._listener(json.loads(line))

    def close(self) -> None:
        """Close the file if this trace opened it; a session's file stays open for its next task."""
        if self._owned:
            self.file.close()


def read_trace(path: Path, task_id: str | None = None) -> list[dict[str, Any]]:
    """Every event in a trace file, in order; with `task_id`, only that task's."""
    if not path.is_file():
        return []
    with path.open(encoding="utf-8") as f:
        events = [json.loads(line) for line in f if line.strip()]
    return events if task_id is None else [e for e in events if e.get("task_id") == task_id]


# Events that each record one LLM call with its usage: an agent turn, and a summary of a full context window.
MODEL_CALL_EVENTS = ("model_call", "compaction")


def summarize_events(events: list[dict[str, Any]]) -> dict[str, Any]:
    """Count model calls, tokens, latency, tool calls, and errors in one task's events.

    Model calls and tokens include the calls that summarized a full context window, as the cost estimate and
    the LLM call limit do; `compactions` says how many of the calls those were.
    """
    calls = [e for e in events if e["event"] in MODEL_CALL_EVENTS]
    tools = [e for e in events if e["event"] == "tool_call"]
    finished = next((e for e in reversed(events) if e["event"] == "task_finished"), {})
    tokens: Counter[str] = Counter()
    for call in calls:
        tokens.update({k: v for k, v in (call.get("usage") or {}).items() if isinstance(v, int)})
    return {
        "status": finished.get("status", "unfinished"),
        "stop_reason": finished.get("stop_reason"),
        "active_seconds": finished.get("active_seconds"),
        "model_calls": len(calls),
        "compactions": sum(1 for c in calls if c["event"] == "compaction"),
        "model_latency_seconds": round(sum(c.get("latency_seconds", 0) for c in calls), 3),
        "tokens": dict(tokens),
        "tool_calls": dict(Counter(t["tool"] for t in tools)),
        "tool_errors": sum(1 for t in tools if t.get("is_error")),
        "errors": [e.get("error") for e in events if e["event"] == "error"],
        "pdf_parses": [{k: e.get(k) for k in ("pdf", "seconds", "cached")} for e in events
                       if e["event"] == "pdf_parse_finished"],
        "simulation_runs": dict(Counter(e["status"] for e in events if e["event"] == "run_finished")),
    }
