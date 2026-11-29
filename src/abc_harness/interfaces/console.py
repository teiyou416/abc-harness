"""Terminal output shared by every command: live trace events and the run statistics at the end."""

from __future__ import annotations

import json
import os
import shutil
import sys
import threading
import time
from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from typing import Any, TextIO

from abc_harness.agent.judge import latest as latest_judgment
from abc_harness.agent.model import price_for
from abc_harness.execution.money import jpy, to_jpy, usd_in_jpy
from abc_harness.execution.results import folder_of
from abc_harness.execution.trace import MODEL_CALL_EVENTS, read_trace, summarize_trace

Write = Callable[[str], None]

PREVIEW_CHARS = 200
SPINNER = "₿|"  # a coin turning: its face, then its edge
SPINNER_COLOR = "\033[38;5;214m"  # bitcoin gold
# Each search tool's marker frames: a light sweeping across the literature, and files flipped through one by one.
SEARCH_TOOLS = {"search_papers": ("•··", "·•·", "··•", "·•·"), "search_files": ("■□□", "□■□", "□□■", "□■□")}
# The ₿ cut out of the coin in the chat's opening screen, before it is scaled.
COIN_GLYPH = (
    ".....###.###......",
    ".....###.###......",
    "##############....",
    "...####.....####..",
    "...####......####.",
    "...####......####.",
    "...####.....####..",
    "...############...",
    "...####.......####",
    "...####........###",
    "...####........###",
    "...####.......####",
    "##############....",
    ".....###.###......",
    ".....###.###......",
)
COIN_DIAMETER, COIN_GLYPH_SHARE = 34, 0.56
COIN_SIZES = (34, 32, 30, 28, 26, 24)  # diameters to try, largest first; smaller ones no longer read as ₿
SPLASH_CREDIT = "From Shudo Lab@KyotoU"  # centred under the coin
SPLASH_GAP = 1  # blank rows between the credit and the greeting
SPLASH_BELOW = 6  # rows kept under the coin: the greeting lines and the input box with its status line
# The tool argument that best says what a call is about, in this order.
TARGET_KEYS = ("path", "pattern", "query", "command", "name", "simulator", "paper", "figure")


class Console:
    """Live progress: one status line, redrawn in place, says what the task is doing now; each tool call,
    milestones, errors, and the final answer stay on screen above it. Details stay in trace.jsonl and
    history.md.

    The status line is drawn only on a terminal (`live`); elsewhere only the lasting lines are written.
    """

    def __init__(self, write: Write = print, color: bool | None = None, live: bool | None = None,
                 stream: TextIO | None = None, tick_seconds: float = 0.2) -> None:  # fmt: skip
        self.write = write
        tty = sys.stdout.isatty()
        self.color = tty and "NO_COLOR" not in os.environ if color is None else color
        self.live = tty if live is None else live
        self.stream = stream or sys.stdout
        self.tick_seconds = tick_seconds
        self.status = ""
        self._lock = threading.RLock()
        self._drawn = False
        self._frame = 0
        self._marker = ""  # "prompt" for a command, a search tool's name for a search, "" for the coin
        self._ticker: threading.Thread | None = None
        self._task_started = time.monotonic()
        self._pending_tools: list[dict[str, Any]] = []
        self._runs = self._validation_runs = self._started_runs = 0

    def __call__(self, event: dict[str, Any]) -> None:
        status, lines = self._describe(event)
        with self._lock:
            self._clear()
            for line in lines:
                self.write(self._paint(line))
            if status is not None:
                self.status = status
                tool = event.get("name") if event["event"] == "tool_started" else None
                if event["event"] == "sandbox_started" or tool == "run_command":
                    self._marker = "prompt"
                else:
                    self._marker = tool if tool in SEARCH_TOOLS else ""
            self._draw()
        if self.status and self.live and self.tick_seconds and self._ticker is None:
            self._ticker = threading.Thread(target=self._tick, daemon=True)
            self._ticker.start()

    def print_line(self, line: str) -> None:
        with self._lock:
            self._clear()
            self.write(self._paint(line))
            self._draw()

    def idle(self) -> None:
        """Remove the status line, for example before the terminal reads input."""
        with self._lock:
            self._clear()
            self.status = ""

    def _tick(self) -> None:
        while True:
            time.sleep(self.tick_seconds)
            with self._lock:
                if self.status:
                    self._frame += 1
                    self._clear()
                    self._draw()

    def _clear(self) -> None:
        if self._drawn:
            self.stream.write("\r\033[K")
            self.stream.flush()
            self._drawn = False

    def _draw(self) -> None:
        if not (self.live and self.status):
            return
        elapsed = int(time.monotonic() - self._task_started)
        clock = f"{elapsed // 60}m{elapsed % 60:02d}s" if elapsed >= 60 else f"{elapsed}s"
        width = max(20, shutil.get_terminal_size().columns - 1)
        if self._marker == "prompt":
            # A terminal: a blinking prompt, then the command.
            prompt = "$" if self._frame // 3 % 2 == 0 else " "
            room = width - len(f"{prompt}  · {clock}")
            command = self.status if len(self.status) <= room else self.status[: max(0, room - 1)] + "…"
            if self.color:
                text = f"\033[32m{prompt}\033[0m {command} · {clock}"
            else:
                text = f"{prompt} {command} · {clock}"
        else:
            frames = SEARCH_TOOLS.get(self._marker, SPINNER)
            marker = frames[self._frame % len(frames)]
            text = f"{marker} {self.status} · {clock}"
            text = text if len(text) <= width else text[: width - 1] + "…"
            if self.color:
                text = f"{SPINNER_COLOR}{marker}\033[0m{text[len(marker):]}"
        self.stream.write("\r" + text)
        self.stream.flush()
        self._drawn = True

    def _paint(self, line: str) -> str:
        if not self.color:
            return line
        if line.startswith(("PASS:", "✓")):
            word = "PASS" if line.startswith("PASS:") else "✓"
            return f"\033[32m{word}\033[0m" + line[len(word):]
        if line.startswith("!"):
            return f"\033[31m{line}\033[0m"
        if line.startswith("⎿"):  # an outcome the agent sees and handles, not a harness error
            return f"\033[2m{line}\033[0m"
        if line.startswith("●"):
            return f"\033[36m●\033[0m{line[1:]}"
        return line

    def _describe(self, e: dict[str, Any]) -> tuple[str | None, list[str]]:
        """The new status line (None keeps the current one, "" removes it) and the lines that stay."""
        kind = e.get("event")
        if kind == "task_started":
            self._task_started = time.monotonic()
            self._pending_tools, self._started_runs = [], 0
            return None, []
        if kind in ("human_wait_started", "task_finished"):
            return "", []
        if kind == "model_call_started":
            return ("Summarizing context" if e.get("purpose") == "summary" else "Thinking"), []
        if kind == "model_retry":
            return None, [(f"↻ {e.get('reason', '')} Retry {e.get('retry')}/{e.get('max_retries')} "
                           f"in {e.get('delay_seconds', 0):.1f}s.")]  # fmt: skip
        if kind == "model_call":
            self._pending_tools = list(e.get("tool_uses") or [])
            if e.get("stop_reason") == "end_turn" and not self._pending_tools and e.get("text"):
                return "", [e["text"].strip()]
            return None, []
        if kind == "tool_started":
            name = e.get("name", "")
            target = ""
            if self._pending_tools and self._pending_tools[0].get("name") == name:
                target = _target(self._pending_tools.pop(0).get("input"))
            action = name + (f" {target}" if target else "")
            if name == "run_command":  # the status line shows the command at a prompt
                return target or "…", [f"● {action}"]
            if name in SEARCH_TOOLS:
                return f"Searching {target}" if target else "Searching", [f"● {action}"]
            return f"Using {action}", [f"● {action}"]
        if kind == "tool_call" and e.get("is_error"):
            return None, [f"! {e.get('tool', '')}: {_short(e.get('result', ''))}"]
        if kind == "pdf_parse_started":
            return f"Parsing {Path(str(e.get('pdf', ''))).name}", []
        if kind == "sandbox_started":
            return _short(e.get("command", ""), 60) or "…", []
        if kind == "sandbox_finished" and e.get("timed_out"):
            return None, ["! Sandbox command timed out"]
        if kind == "sandbox_finished" and e.get("exit_code") != 0:
            # A failing command in the playground is routine (grep finding nothing, a failing test); the agent
            # reads the exit code itself, so the line stays quiet.
            return None, [f"⎿ Exited with code {e.get('exit_code')}"]
        if kind == "figure_started":
            return f"Drawing figure {e.get('name', '')}", []
        if kind == "figure_finished":
            if e.get("ok"):
                return None, [f"✓ Figure {e.get('name', '')} saved"]
            return None, [f"! Figure {e.get('name', '')} failed: {_short(e.get('error', ''))}"]
        if kind == "plan_proposed":
            self._runs, self._validation_runs = e.get("runs") or 0, e.get("validation_runs") or 0
            return None, []
        if kind == "plan_decision":
            self._started_runs = 0
            return None, [_decision_line(e, self._runs, self._validation_runs)]
        if kind == "run_started":
            self._started_runs += 1
            n = self._started_runs
            if n <= self._validation_runs:
                return f"Validation run {n}/{self._validation_runs}", []
            n -= self._validation_runs
            return (f"Running simulation {n}/{self._runs}" if self._runs else f"Running {e.get('run_id', '')}"), []
        if kind in ("run_finished", "run_measured") and e.get("status") not in ("completed", "ran"):
            detail = f": {_short(e['error'])}" if e.get("error") else ""
            return None, [f"! Simulation {e.get('run_id', '')} {e.get('status')}{detail}"]
        if kind == "validation_finished":
            return None, ["✓ Validation passed" if e.get("passed") else "! Validation failed"]
        if kind in ("pdf_parse_failed", "error", "cleanup_failed"):
            return None, [f"! {kind.replace('_', ' ')}: {_short(e.get('error', ''))}"]
        if kind == "library_paper_added":
            return None, [f"✓ Saved to the local library: {e.get('file', '')}"]
        if kind == "library_large":
            return None, [(f"! The local library {e.get('library')}/ holds {e.get('papers')} PDFs, more than "
                           f"{e.get('threshold')}; every task lists them all, so consider removing some.")]
        if kind == "limit_reached":
            return None, [f"! Limit reached: {_short(e.get('detail', ''))}"]
        return None, []


def coin(diameter: int = COIN_DIAMETER, samples: int = 4) -> list[str]:
    """A gold coin with a ₿ cut out of it, as text. Each character cell holds two square pixels
    (half blocks), and each pixel is gold when most of its samples are, which smooths the edges."""
    glyph_h, glyph_w = len(COIN_GLYPH), len(COIN_GLYPH[0])
    scale = diameter * COIN_GLYPH_SHARE / glyph_h
    r = diameter / 2

    def gold(x: float, y: float) -> bool:
        cx, cy = x - r, y - r
        if cx * cx + cy * cy > r * r:
            return False
        gx, gy = cx / scale + glyph_w / 2, cy / scale + glyph_h / 2
        return not (0 <= gx < glyph_w and 0 <= gy < glyph_h and COIN_GLYPH[int(gy)][int(gx)] == "#")

    def pixel(x: int, y: int) -> bool:
        hits = sum(gold(x + (i + 0.5) / samples, y + (j + 0.5) / samples) for i in range(samples) for j in range(samples))
        return hits * 2 >= samples * samples

    cells = {(True, True): "█", (True, False): "▀", (False, True): "▄", (False, False): " "}
    return ["".join(cells[pixel(x, y), pixel(x, y + 1)] for x in range(diameter)).rstrip()
            for y in range(0, diameter, 2)]  # fmt: skip


def splash(columns: int, lines: int, color: bool = True) -> str:
    """One screen for the chat to open on: the largest coin that fits, with the credit under it, centred across
    and placed just above the greeting and the input box, then blank lines down to the last row. A terminal too small for the smallest coin gets the credit alone."""
    size = next((d for d in COIN_SIZES if columns >= d + 4 and lines >= d // 2 + 2 + SPLASH_BELOW + SPLASH_GAP), 0)
    credit = " " * ((columns - len(SPLASH_CREDIT)) // 2) + SPLASH_CREDIT
    art = [" " * ((columns - size) // 2) + row if row else "" for row in coin(size)] + ["", credit] if size else [credit]
    if columns < len(SPLASH_CREDIT) or lines < len(art) + SPLASH_BELOW + SPLASH_GAP:
        return "\n" * (lines - 1)
    top = lines - len(art) - SPLASH_BELOW - SPLASH_GAP  # just above the greeting and the input box
    body = [f"{SPINNER_COLOR}{row}\033[0m" if color and row else row for row in art]
    return "\n" * top + "\n".join(body) + "\n" * (lines - top - len(art))


def _decision_line(e: dict[str, Any], runs: int, validation_runs: int) -> str:
    plan = f"Plan {str(e.get('plan_version', ''))[:12]}"
    decision = e.get("decision")
    if decision == "approve":
        extra = f", {validation_runs} validation runs" if validation_runs else ""
        return f"✓ {plan} approved ({runs} runs{extra})"
    if decision == "revise":
        return f"↺ {plan} sent back for revision"
    return f"✗ {plan} {decision or 'rejected'}"


def _target(args: Any) -> str:
    if not isinstance(args, dict):
        return ""
    for key in TARGET_KEYS:
        if isinstance(args.get(key), str) and args[key].strip():
            return _short(args[key], 60)
    return ""


def _short(value: Any, limit: int = PREVIEW_CHARS) -> str:
    text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
    text = " ".join(text.split())
    return text if len(text) <= limit else text[: limit - 1] + "…"


def task_summary(task_dir: Path) -> list[str]:
    """Run statistics for the terminal: time, model calls and tokens, tool calls, and simulation runs.

    Experiment results stay in report.md; this is about what the task used, not what it measured.
    """
    manifest = _read_json(task_dir / "manifest.json") or {}
    lines = ["", f"── Run statistics of task {manifest.get('task_id', task_dir.name)} ──",
             f"Status: {manifest.get('status')} ({manifest.get('stop_reason')})"]  # fmt: skip
    records = _read_json(task_dir / "results.json") or []
    trace = summarize_trace(task_dir / "trace.jsonl") if (task_dir / "trace.jsonl").exists() else {}
    tokens = trace.get("tokens", {})
    cached = tokens.get("cache_read_input_tokens", 0)
    tokens_in = tokens.get("input_tokens", 0) + cached + tokens.get("cache_creation_input_tokens", 0)
    time_line = (f"Time: {manifest.get('active_seconds', 0):.1f}s active of "
                 f"{(manifest.get('limits') or {}).get('time_limit_seconds', 0):.0f}s, "
                 f"{manifest.get('waiting_seconds', 0):.1f}s waiting for you")  # fmt: skip
    if manifest.get("pdf_parse_seconds"):
        time_line += f", {manifest['pdf_parse_seconds']:.1f}s parsing PDFs (not counted)"
    lines.append(time_line)
    if trace.get("model_calls"):
        compactions = f" ({trace['compactions']} summarizing the context)" if trace.get("compactions") else ""
        lines.append(f"Model: {trace['model_calls']} calls of {(manifest.get('limits') or {}).get('llm_call_limit')}"
                     f"{compactions}, "
                     f"{trace.get('model_latency_seconds', 0):.1f}s waiting for answers; tokens {tokens_in:,} in "
                     f"({cached:,} from cache), {tokens.get('output_tokens', 0):,} out")  # fmt: skip
    if trace.get("model_calls"):
        lines.append(estimated_cost_line(task_dir / "trace.jsonl", str(manifest.get("model") or "")))
    if manifest.get("runner") == "modal" or manifest.get("cloud_usd"):
        limit = (manifest.get("limits") or {}).get("cloud_limit_usd")
        of = f" of {usd_in_jpy(limit)}" if limit is not None else ""
        lines.append(f"Cloud: an estimated {usd_in_jpy(manifest.get('cloud_usd', 0))}{of} on Modal sandboxes at list prices "
                     "(Modal's usage page is the bill)")  # fmt: skip
    if trace.get("tool_calls"):
        calls = ", ".join(f"{name} {n}" for name, n in sorted(trace["tool_calls"].items()))
        lines.append(f"Tools: {calls}; {trace.get('tool_errors', 0)} refused or failed")
    if records:
        done = sum(r.get("status") == "completed" for r in records)
        lines.append(f"Simulation runs: {done} of {len(records)} completed")
    record = latest_judgment(task_dir)
    if record:
        lines += judgment_lines(record)
    folder = folder_of(task_dir)
    if folder is not None:
        lines.append(f"Results: {folder}/ (answer, report, figures, code); full record in {task_dir}")
    else:
        lines.append(f"Report: {task_dir / 'report.md'}")
    return lines



class Spend:
    """What this chat process has spent so far, estimated at list prices: model calls per currency (tasks,
    context summaries, and judgments) and Modal sandboxes. It lives in memory, so it starts at zero with each
    `abc-harness chat` and ends when the chat ends."""

    def __init__(self) -> None:
        self.models: dict[str, float] = {}
        self.priced: set[str] = set()
        self.unpriced: set[str] = set()
        self.cloud_usd = 0.0
        self._last_model = ""  # prices a call whose event names no model, as estimated_cost does with the task's
        self._lock = threading.Lock()

    def __call__(self, event: dict[str, Any]) -> None:
        """Count one trace event: a model call or summary, or a Modal charge."""
        with self._lock:
            if event.get("event") == "cloud_cost":
                self.cloud_usd += float(event.get("usd") or 0.0)
            elif event.get("event") in MODEL_CALL_EVENTS:
                self._last_model = str(event.get("model") or self._last_model)
                _add_call(event, self._last_model, self.models, self.priced, self.unpriced)

    def add_judgment(self, record: dict[str, Any]) -> None:
        with self._lock:
            if record.get("estimated_cost"):
                self.priced.add(str(record.get("judge_model") or "judge"))
            for currency, amount in (record.get("estimated_cost") or {}).items():
                self.models[currency] = self.models.get(currency, 0.0) + float(amount)

    def short(self) -> str:
        """For the bottom line of the input box: `model JPY 66.9 · Modal JPY 12.7`."""
        return f"model {jpy(to_jpy(self.models))}{'+?' if self.unpriced else ''} · Modal {usd_in_jpy(self.cloud_usd)}"

    def lines(self) -> list[str]:
        """For /status."""
        line = cost_line(self.models, self.priced, self.unpriced) if self.priced or self.unpriced \
            else "Estimated cost: no model call yet"
        return [f"Models this chat (since it started; /quit ends it): {line.removeprefix('Estimated cost: ')}",
                (f"Modal this chat: an estimated {usd_in_jpy(self.cloud_usd)} on sandboxes at list prices "
                 "(Modal's usage page is the bill)")]


def judgment_lines(record: dict[str, Any]) -> list[str]:
    """A judgment for the terminal, always labelled as model-assessed."""
    who = f"{record['judge_model']}, model-assessed" + (", the task's own model" if record.get("same_model_as_task")
                                                         else "")  # fmt: skip
    if record["status"] != "scored":
        return [f"Judge ({who}): no verdict: {record['reason']}"]
    lines = [f"Judge ({who}): {record['dimension']} {record['score']}/10. {record['reason']}"]
    lines += [f"  faulted: \"{s}\"" for s in record.get("faulted") or []]
    return lines


def estimated_cost(trace_file: Path, default_model: str = "") -> tuple[dict[str, float], set[str], set[str]]:
    """(total per currency, models priced, models without a known price) over every model call, summary calls
    included. Currencies stay apart: a conversation may mix USD-priced and CNY-priced models.

    Each call is priced by the model that answered it (a server-side fallback may answer with another model),
    from its own usage: uncached input, output (thinking included), cache reads, and cache writes.
    """
    totals: dict[str, float] = {}
    priced: set[str] = set()
    unknown: set[str] = set()
    for e in read_trace(trace_file):
        if e["event"] in MODEL_CALL_EVENTS:
            _add_call(e, default_model, totals, priced, unknown)
    return totals, priced, unknown


def _add_call(event: dict[str, Any], default_model: str, totals: dict[str, float], priced: set[str],
              unknown: set[str]) -> None:  # fmt: skip
    """Price one model call or summary call into `totals`, the one pricing rule for the live chat cost and the
    task's statistics: the model that answered, else `default_model`; at its list price for that time."""
    model = str(event.get("model") or default_model)
    price = price_for(model)
    if price is None:
        unknown.add(model or "unknown")
        return
    priced.add(model)
    when = datetime.fromisoformat(event["ts"]) if event.get("ts") else None  # DeepSeek prices by time of day
    totals[price.currency] = totals.get(price.currency, 0.0) + price.cost(event.get("usage") or {}, when)


def estimated_cost_line(trace_file: Path, default_model: str = "") -> str:
    return cost_line(*estimated_cost(trace_file, default_model))


def cost_line(totals: dict[str, float], priced: set[str], unknown: set[str]) -> str:
    if not priced:
        return f"Estimated cost: unknown (no list price for {', '.join(sorted(unknown))})"
    line = f"Estimated cost: {jpy(to_jpy(totals))} at list prices for {', '.join(sorted(priced))} (an estimate, not a bill)"
    if unknown:
        line += f"; calls to {', '.join(sorted(unknown))} are not included"
    return line


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None
