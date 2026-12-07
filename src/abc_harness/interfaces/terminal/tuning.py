"""`abc-harness tune`: run the fixed tuning tasks unattended, judge each answer, and sum up the metrics.

A tuning run measures the harness itself, so prompts and architecture can be compared before and after a
change (docs/test/tuning.md). No researcher is present: the script approves every plan a task proposes and
answers the agent's questions with a fixed reply. Every approval record names the tuning script as the one
who approved, and the report says so. A task with no judge score counts as 0 in the mean, with the reason.
"""

from __future__ import annotations

import json
import statistics
import tomllib
from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from typing import Any

from abc_harness.execution import record
from abc_harness.execution.money import jpy, to_jpy
from abc_harness.execution.trace import summarize_events
from abc_harness.interfaces.common.events import Write, estimated_cost
from abc_harness.planning.approval import AutoApprove

DECIDED_BY = "tuning script"
QUESTION = "question"  # a task kind that needs no simulation, scored on answer_quality against its reference
KINDS = (QUESTION, "parameter", "code")
MODES = {"easy": QUESTION, "medium": "parameter", "hard": "code"}  # what --mode takes for a whole kind
NO_RESEARCHER_REPLY = (
    "No researcher is available during this run. Decide yourself, choose the most reasonable reading of the "
    "request, and state that assumption in the plan."
)


def tuning_approver() -> AutoApprove:
    """Approves every plan it is shown; the approval record names the tuning script."""
    return AutoApprove(DECIDED_BY)


def load_tasks(path: Path) -> list[dict[str, str]]:
    tasks = tomllib.loads(path.read_text(encoding="utf-8")).get("tasks") or []
    for task in tasks:
        missing = [k for k in ("id", "request") + (("reference",) if task.get("kind") == QUESTION else ())
                   if not task.get(k)]  # fmt: skip
        if missing:
            raise ValueError(f"{path}: a task lacks {', '.join(missing)}")
    return tasks


def select_tasks(tasks: list[dict[str, str]], ids: list[str] | None = None,
                 modes: list[str] | None = None) -> list[dict[str, str]]:
    """The tasks `--only` names by ID and those of each `--mode` (easy: questions, medium: parameter, hard: code,
    all: every kind), in file order; every task when neither is given. Raises ValueError for an ID or mode that matches nothing."""
    if not ids and not modes or any(m.lower() == "all" for m in modes or []):
        return tasks
    known = {t["id"].upper(): t["id"] for t in tasks}
    unknown = sorted(i for i in ids or [] if i.upper() not in known)
    if unknown:
        raise ValueError(f"no tuning task {', '.join(unknown)} (tasks: {', '.join(known.values())}); "
                         "use --mode for a whole kind")  # fmt: skip
    bad = sorted(m for m in modes or [] if m.lower() not in MODES)
    if bad:
        raise ValueError(f"no mode {', '.join(bad)} (modes: {', '.join(MODES)})")
    wanted = {known[i.upper()] for i in ids or []}
    kinds = {MODES[m.lower()] for m in modes or []}
    return [t for t in tasks if t["id"] in wanted or t.get("kind") in kinds]


def task_metrics(
    task: dict[str, str], task_dir: Path, judgment: dict[str, Any] | None, refusal: str, model: str = ""
) -> dict:
    """One row: the judge score (0 without one, with the reason) and the efficiency numbers from the trace.
    `model` prices calls whose trace event names no model, as a compaction call does."""
    events = record.task_events(task_dir)
    summary = summarize_events(events)
    tokens = summary.get("tokens") or {}
    totals, _, unknown = estimated_cost(events, model)
    scored = judgment is not None and judgment.get("status") == "scored"
    note = "" if scored else (refusal or (judgment or {}).get("reason") or "no verdict")
    return {
        "id": task["id"],
        "kind": task.get("kind", ""),
        "task_id": record.manifest(task_dir).get("task_id", task_dir.name),
        "status": summary.get("status"),
        "score": judgment["score"] if scored else 0,
        "scored": scored,
        "score_note": note,
        "model_calls": summary.get("model_calls", 0),
        "tool_errors": summary.get("tool_errors", 0),
        "active_seconds": round(summary.get("active_seconds") or 0.0, 1),
        "input_tokens": sum(v for k, v in tokens.items() if "input" in k),
        "output_tokens": sum(v for k, v in tokens.items() if "output" in k),
        "cost_jpy": round(to_jpy(totals), 2),  # every currency, at the fixed rates in execution/money.py
        "cost_unpriced": sorted(unknown),
    }


def run_tuning(
    tasks: list[dict[str, str]],
    run_task: Callable[[dict[str, str]], Path],
    judge_task: Callable[[dict[str, str], Path], tuple[dict[str, Any] | None, str]],
    out_dir: Path,
    meta: dict[str, Any],
    write: Write = print,
) -> list[dict[str, Any]]:
    """Run and judge every task in order, appending one row per task to `results.jsonl` as it finishes, so an
    interrupted run keeps the finished rows. `run_task` returns the task directory; `judge_task` gets the task
    and its directory and returns the judgment, or None and why the task could not be judged. Writes `summary.md` at the end."""
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "meta.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    rows = []
    for task in tasks:
        write(f"\n=== Tuning task {task['id']}: {task.get('title', task['request'])}")
        task_dir = run_task(task)
        judgment, refusal = judge_task(task, task_dir)
        row = task_metrics(task, task_dir, judgment, refusal, meta.get("model", ""))
        rows.append(row)
        with (out_dir / "results.jsonl").open("a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
        write(f"=== {task['id']}: score {row['score']}{' (' + row['score_note'] + ')' if row['score_note'] else ''}, "
              f"{row['model_calls']} calls, {row['tool_errors']} tool errors, {row['active_seconds']:.0f}s, {jpy(row['cost_jpy'])}")  # fmt: skip
    text = summary_markdown(rows, meta)
    (out_dir / "summary.md").write_text(text, encoding="utf-8")
    write("\n" + text)
    write(f"Saved in {out_dir}; copy summary.md into docs/test/tuning.md to keep it.")
    return rows


def summary_markdown(rows: list[dict[str, Any]], meta: dict[str, Any]) -> str:
    """The run as a section of docs/test/tuning.md: what was measured, one row per task, and the means."""
    lines = [
        f"### {meta.get('run_id', '')}",
        "",
        (f"- Commit: `{meta.get('commit', '?')}`; agent: {meta.get('model', '?')}, "
         f"effort {meta.get('effort', '?')}; judge: {meta.get('judge_model', '?')}"),
        f"- Change under test: {meta.get('note') or '(none given)'}",
        "",
        "| Task | Kind | Status | Score | Calls | Tool errors | Active | Input tokens | Output tokens | Cost (JPY) | Task directory |",
        "|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        score = f"{r['score']}" + ("" if r["scored"] else f" ({r['score_note']})")
        lines.append(f"| {r['id']} | {r['kind']} | {r['status']} | {score} | {r['model_calls']} | {r['tool_errors']} | "
                     f"{_minutes(r['active_seconds'])} | {r['input_tokens']:,} | {r['output_tokens']:,} | "
                     f"{jpy(r['cost_jpy'])} | `{r['task_id']}` |")  # fmt: skip
    if rows:
        mean = statistics.fmean
        lines.append(f"| **Mean** | | | **{mean(r['score'] for r in rows):.1f}** | "
                     f"{mean(r['model_calls'] for r in rows):.0f} | {mean(r['tool_errors'] for r in rows):.1f} | "
                     f"{_minutes(mean(r['active_seconds'] for r in rows))} | "
                     f"{mean(r['input_tokens'] for r in rows):,.0f} | {mean(r['output_tokens'] for r in rows):,.0f} | "
                     f"{jpy(mean(r['cost_jpy'] for r in rows))} | |")  # fmt: skip
    kinds = sorted({r["kind"] for r in rows}, key=lambda k: KINDS.index(k) if k in KINDS else len(KINDS))
    if len(kinds) > 1:
        lines.append("\nMean score by kind: " + " · ".join(
            f"{k or 'unknown'} {statistics.fmean(r['score'] for r in rows if r['kind'] == k):.1f}"
            f" ({sum(r['kind'] == k for r in rows)})" for k in kinds))
    if any(r["kind"] == QUESTION for r in rows):
        lines.append("\nQuestion tasks are scored on answer_quality, the others on conclusion_supported.")
    unpriced = sorted({m for r in rows for m in r["cost_unpriced"]})
    if unpriced:
        lines.append(f"\nCost excludes calls to {', '.join(unpriced)} (no list price).")
    return "\n".join(lines) + "\n"


def new_run_id(now: Callable[[], datetime] = datetime.now) -> str:
    return now().strftime("tune-%Y%m%d-%H%M%S")


def _minutes(seconds: float) -> str:
    return f"{seconds / 60:.1f} min"
