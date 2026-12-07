"""What to say about a task, for any front end: a line for each trace event and the status beside it, what to
show at its end (the run statistics in developer mode), and the estimated cost. How it is drawn is the front end's own: `terminal.console`
paints it under a live status line, `web.page_chat` sends it to the page."""

from __future__ import annotations

import json
import threading
from collections.abc import Callable
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Literal

from abc_harness.agent.judge import latest as latest_judgment
from abc_harness.agent.model import price_for
from abc_harness.execution import record
from abc_harness.execution.money import jpy, to_jpy, usd_in_jpy
from abc_harness.execution.task import FAILED, PARTIAL, STOPPED
from abc_harness.execution.trace import MODEL_CALL_EVENTS, summarize_events

Write = Callable[[str], None]

# What a lasting line is, which sets its color in the terminal:
# text: plain; answer: the agent's final reply, in Markdown (plain in the terminal, rendered on the dashboard);
# tool: a tool call (cyan marker); ok: a success (green marker); warn: a problem the researcher should see (red);
# note: an outcome the agent handles itself (dim).
Kind = Literal["text", "answer", "tool", "ok", "warn", "note"]


class Animation(Enum):
    """What the status line is doing, which picks the terminal's marker in front of it."""

    COIN = "coin"  # a coin turning: its face, then its edge
    PROMPT = "prompt"  # a blinking shell prompt in front of the command
    SEARCH_PAPERS = "search_papers"  # a light sweeping across the literature
    SEARCH_FILES = "search_files"  # files flipped through one by one


Status = tuple[str, Animation]

PREVIEW_CHARS = 200
SEARCHES = {"search_papers": Animation.SEARCH_PAPERS, "search_files": Animation.SEARCH_FILES}
# The tool argument that best says what a call is about, in this order.
TARGET_KEYS = ("path", "pattern", "query", "command", "name", "simulator", "paper", "figure")


class EventText:
    """What to say about each trace event of a task: the new status (None keeps the current one, "" text removes
    it) and the lines that stay, each with its kind. It remembers what it needs across events: the tool calls the
    model asked for, and how many runs the approved plan has and how many have started.

    Details stay in trace.jsonl and history.md.
    """

    def __init__(self) -> None:
        self._pending_tools: list[dict[str, Any]] = []
        self._runs = self._validation_runs = self._started_runs = 0

    def __call__(self, e: dict[str, Any]) -> tuple[Status | None, list[tuple[Kind, str]]]:
        coin, gone = Animation.COIN, ("", Animation.COIN)
        event = e.get("event")
        if event == "task_started":
            self._pending_tools, self._started_runs = [], 0
            return None, []
        if event in ("human_wait_started", "task_finished"):
            return gone, []
        if event == "model_call_started":
            return ("Summarizing context" if e.get("purpose") == "summary" else "Thinking", coin), []
        if event == "model_retry":
            return None, [("text", (f"↻ {e.get('reason', '')} Retry {e.get('retry')}/{e.get('max_retries')} "
                                   f"in {e.get('delay_seconds', 0):.1f}s."))]  # fmt: skip
        if event == "model_call":
            self._pending_tools = list(e.get("tool_uses") or [])
            if e.get("stop_reason") == "end_turn" and not self._pending_tools and e.get("text"):
                return gone, [("answer", e["text"].strip())]
            return None, []
        if event == "tool_started":
            name = e.get("name", "")
            target = ""
            if self._pending_tools and self._pending_tools[0].get("name") == name:
                target = _target(self._pending_tools.pop(0).get("input"))
            action = [("tool", f"● {name}" + (f" {target}" if target else ""))]
            if name == "run_command":  # the status line shows the command at a prompt
                return (target or "…", Animation.PROMPT), action
            if name in SEARCHES:
                return (f"Searching {target}" if target else "Searching", SEARCHES[name]), action
            return (f"Using {action[0][1][2:]}", coin), action
        if event == "tool_call" and e.get("is_error"):
            return None, [("warn", f"! {e.get('tool', '')}: {_short(e.get('result', ''))}")]
        if event == "pdf_parse_started":
            return (f"Parsing {Path(str(e.get('pdf', ''))).name}", coin), []
        if event == "sandbox_started":
            return (_short(e.get("command", ""), 60) or "…", Animation.PROMPT), []
        if event == "sandbox_finished" and e.get("timed_out"):
            return None, [("warn", "! Sandbox command timed out")]
        if event == "sandbox_finished" and e.get("exit_code") != 0:
            # A failing command in the playground is routine (grep finding nothing, a failing test); the agent
            # reads the exit code itself, so the line stays quiet.
            return None, [("note", f"⎿ Exited with code {e.get('exit_code')}")]
        if event == "figure_started":
            return (f"Drawing figure {e.get('name', '')}", coin), []
        if event == "figure_finished":
            if e.get("ok"):
                return None, [("ok", f"✓ Figure {e.get('name', '')} saved")]
            return None, [("warn", f"! Figure {e.get('name', '')} failed: {_short(e.get('error', ''))}")]
        if event == "plan_proposed":
            self._runs, self._validation_runs = e.get("runs") or 0, e.get("validation_runs") or 0
            return None, []
        if event == "plan_decision":
            self._started_runs = 0
            return None, [_decision_line(e, self._runs, self._validation_runs)]
        if event == "run_started":
            self._started_runs += 1
            n = self._started_runs
            if n <= self._validation_runs:
                return (f"Validation run {n}/{self._validation_runs}", coin), []
            n -= self._validation_runs
            return (f"Running simulation {n}/{self._runs}" if self._runs else f"Running {e.get('run_id', '')}", coin), []
        if event in ("run_finished", "run_measured") and e.get("status") not in ("completed", "ran"):
            detail = f": {_short(e['error'])}" if e.get("error") else ""
            return None, [("warn", f"! Simulation {e.get('run_id', '')} {e.get('status')}{detail}")]
        if event == "validation_finished":
            return None, [("ok", "✓ Validation passed") if e.get("passed") else ("warn", "! Validation failed")]
        if event in ("pdf_parse_failed", "error", "cleanup_failed"):
            return None, [("warn", f"! {event.replace('_', ' ')}: {_short(e.get('error', ''))}")]
        if event == "library_paper_added":
            return None, [("ok", f"✓ Saved to the local library: {e.get('file', '')}")]
        if event == "library_large":
            return None, [("warn", (f"! The local library {e.get('library')}/ holds {e.get('papers')} PDFs, more than "
                                   f"{e.get('threshold')}; every task lists them all, so consider removing some."))]
        if event == "limit_reached":
            return None, [("warn", f"! Limit reached: {_short(e.get('detail', ''))}")]
        return None, []


def _decision_line(e: dict[str, Any], runs: int, validation_runs: int) -> tuple[Kind, str]:
    plan = f"Plan {str(e.get('plan_version', ''))[:12]}"
    decision = e.get("decision")
    if decision == "approve":
        extra = f", {validation_runs} validation runs" if validation_runs else ""
        return "ok", f"✓ {plan} approved ({runs} runs{extra})"
    if decision == "revise":
        return "text", f"↺ {plan} sent back for revision"
    return "text", f"✗ {plan} {decision or 'rejected'}"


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


def folder_summary(folder: Path, developer: bool = True) -> list[str]:
    """task_end for a kept task folder: by default its run statistics."""
    return task_end(record.manifest(folder), record.task_events(folder), record.runs(folder), folder, developer)


def task_summary(manifest: dict[str, Any], events: list[dict[str, Any]], records: list[dict[str, Any]],
                 folder: Path | None) -> list[str]:  # fmt: skip
    """Run statistics, for the terminal and the dashboard: time, model calls and tokens, tool calls, and simulation runs.

    Experiment results stay in report.md; this is about what the task used, not what it measured.
    """
    lines = ["", f"── Run statistics of task {manifest.get('task_id', '')} ──",
             f"Status: {manifest.get('status')} ({manifest.get('stop_reason')})"]  # fmt: skip
    trace = summarize_events(events) if events else {}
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
        lines.append(cost_line(*estimated_cost(events, str(manifest.get("model") or ""))))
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
    judged = latest_judgment(folder) if folder is not None else None
    if judged:
        lines += judgment_lines(judged)
    if folder is not None:
        lines.append(f"Report: {folder / record.REPORT} (evidence in {folder / record.RECORD}/)")
    else:
        lines.append("Not kept: no simulation run started; the answer goes into the session's session.md.")
    return lines


def task_end(manifest: dict[str, Any], events: list[dict[str, Any]], records: list[dict[str, Any]],
             folder: Path | None, developer: bool) -> list[str]:  # fmt: skip
    """What a front end shows after a task: the run statistics in developer mode; otherwise only how a task
    that did not finish ended, and where a kept task's report is."""
    if developer:
        return task_summary(manifest, events, records, folder)
    lines = [""]
    if manifest.get("status") in (PARTIAL, STOPPED, FAILED):
        lines.append(f"Status: {manifest.get('status')} ({manifest.get('stop_reason')})")
    if folder is not None:
        lines.append(f"Report: {folder / record.REPORT}")
    return lines if len(lines) > 1 else []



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


def estimated_cost(events: list[dict[str, Any]], default_model: str = "") -> tuple[dict[str, float], set[str], set[str]]:
    """(total per currency, models priced, models without a known price) over every model call, summary calls
    included. Currencies stay apart: a chat session may mix USD-priced and CNY-priced models.

    Each call is priced by the model that answered it (a server-side fallback may answer with another model),
    from its own usage: uncached input, output (thinking included), cache reads, and cache writes.
    """
    totals: dict[str, float] = {}
    priced: set[str] = set()
    unknown: set[str] = set()
    for e in events:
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


def cost_line(totals: dict[str, float], priced: set[str], unknown: set[str]) -> str:
    if not priced:
        return f"Estimated cost: unknown (no list price for {', '.join(sorted(unknown))})"
    line = f"Estimated cost: {jpy(to_jpy(totals))} at list prices for {', '.join(sorted(priced))} (an estimate, not a bill)"
    if unknown:
        line += f"; calls to {', '.join(sorted(unknown))} are not included"
    return line


