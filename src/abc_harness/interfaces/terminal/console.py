"""Live terminal output of a task: what `common.events` says about each trace event, drawn under the status
line."""

from __future__ import annotations

import sys
from typing import Any, TextIO

from abc_harness.interfaces.common.events import EventText, Write
from abc_harness.interfaces.terminal.display import StatusLine, colors_on


class Console:
    """Live progress: one status line, redrawn in place, says what the task is doing now; each tool call,
    milestones, errors, and the final answer stay on screen above it.

    `common.events.EventText` decides what to say about each trace event; `display.StatusLine` draws it. The
    status line is drawn only on a terminal (`live`); elsewhere only the lasting lines are written.
    """

    def __init__(self, write: Write = print, color: bool | None = None, live: bool | None = None,
                 stream: TextIO | None = None, tick_seconds: float = 0.2) -> None:  # fmt: skip
        self.write = write
        self.line = StatusLine(stream or sys.stdout, sys.stdout.isatty() if live is None else live,
                               colors_on() if color is None else color, tick_seconds)  # fmt: skip
        self.text = EventText()

    @property
    def status(self) -> str:
        return self.line.text

    def __call__(self, event: dict[str, Any]) -> None:
        if event.get("event") == "task_started":
            self.line.restart_clock()
        status, lines = self.text(event)
        self.line.update(lines, self.write, status)

    def idle(self) -> None:
        """Remove the status line, for example before the terminal reads input."""
        self.line.hide()
