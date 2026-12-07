"""Validate a plan, show it to the researcher, and return their decision."""

from __future__ import annotations

import dataclasses
import json
from typing import Any

from abc_harness.execution.runner import RunnerError
from abc_harness.execution.task import FAILED, MAX_PLANS, REJECTED
from abc_harness.execution.workspace import Snapshot
from abc_harness.literature.library import MIN_QUOTE_CHARS
from abc_harness.planning.plan import PlanError, validate_plan
from abc_harness.simulators import SIMULATORS, SimulatorError
from abc_harness.tools.base import EndTask, ToolContext, ToolError

PLAN_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "title": {"type": "string", "description": "Short name of the experiment."},
        "question": {"type": "string", "description": "The research question this plan answers."},
        "simulator": {"type": "string", "enum": sorted(SIMULATORS)},
        "rationale": {
            "type": "string",
            "description": "Why this simulator fits, citing capability card entry IDs, plus assumptions and limits; compare with the other simulators only if you chose it.",
        },
        "seeds": {"type": "array", "items": {"type": "integer"}, "description": "Distinct integer seeds."},
        "metrics": {
            "type": "array",
            "description": "What each run measures. Your metric script /work/analysis/metrics.py (in the playground) "
            "computes every metric here from one run's raw output; the card lists common ones and an example "
            "script. A quantity the raw output lacks (for example an attacker's revenue in a strategy you add) needs "
            "a code change that prints it, for example a stdout line the script reads.",
            "items": {
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "Lowercase letters, digits, _; e.g. orphan_rate."},
                    "definition": {"type": "string", "description": "What is counted and divided by what, from "
                                   "which file, e.g. 'blocks mined by node 0 on the final main chain / all "
                                   "main-chain blocks, from Chain.csv'."},
                },
                "required": ["name", "definition"],
            },
        },
        "run_timeout_seconds": {"type": "integer", "description": "Timeout for one simulation run."},
        "baseline": {"type": "object", "description": "Parameters shared by every configuration."},
        "code_change": {
            "type": "object",
            "description": "Only when the simulator lacks a capability the question needs and you changed its "
            "source in the playground. The harness takes /work/src/<simulator>/ as it is now as the plan's source "
            "snapshot and shows the researcher its diff; the runs use exactly that snapshot. Leave this out when "
            "/work/src/<simulator>/ matches the original. It takes only `description`: a validation check is the "
            "plan's separate `validation` field, not a part of code_change.",
            "properties": {
                "description": {"type": "string", "description": "What the change does and why, file by file."},
            },
            "required": ["description"],
        },
        "validation": {
            "type": "object",
            "description": "Optional, only with code_change, and a field of the plan itself, next to code_change, "
            "not inside it; without one the review and report say the edited source is not validated. A check "
            "the harness runs on the source snapshot "
            "before any configuration: it runs the simulator with these params and seeds, measures each run with "
            "your metric script, then runs `script`, which must exit 0 to pass. If it fails, no configuration "
            "runs; fix the code in the playground and propose a new plan version.",
            "properties": {
                "description": {"type": "string", "description": "What the check shows and why it passes only if "
                                "the changed behaviour is right; where any expected value comes from."},
                "params": {"type": "object", "description": "Parameters that differ from the baseline for the check."},
                "seeds": {"type": "array", "items": {"type": "integer"}},
                "script": {"type": "string", "description": "Python 3 source (numpy, pandas, and scipy "
                           "available, no network). Each validation run's raw output is under /data/<run id>/ (with params.json), "
                           "and /data/metrics.json maps run id to its metrics. Print what you checked; exit 0 if the "
                           "check passes, non-zero if it fails. Part of the plan: changing it needs a new version."},
            },
            "required": ["description", "params", "seeds", "script"],
        },
        "citations": {
            "type": "array",
            "description": "Papers from search_papers that justify a choice in this plan. Leave out when none does.",
            "items": {
                "type": "object",
                "properties": {
                    "paper": {"type": "string", "description": "The paper id returned by search_papers."},
                    "supports": {
                        "type": "string",
                        "description": "The parameter, assumption, or metric it justifies, e.g. 'Bdelay = 12.6'.",
                    },
                    "quote": {
                        "type": "string",
                        "description": "A sentence copied verbatim from the abstract or the saved full text. "
                        "Give either quote, or figure and reading.",
                    },
                    "figure": {"type": "string", "description": "A figure you viewed, e.g. 'Figure 3'."},
                    "reading": {
                        "type": "string",
                        "description": "The value read off the figure with its uncertainty and where on the axes, "
                        "e.g. '0.954 ± 0.003 at horizon 10 (log x axis), curve alpha = 0.45'.",
                    },
                },
                "required": ["paper", "supports"],
            },
        },
        "configurations": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "Letters, digits, - and _ only."},
                    "params": {"type": "object", "description": "Parameters that differ from the baseline."},
                    "edits": {
                        "type": "boolean",
                        "description": "Only with code_change: run the edited source (default true) or the "
                        "original source (false), e.g. for an honest-mining comparison.",
                    },
                },
                "required": ["name"],
            },
        },
    },
    "required": [
        "title", "question", "simulator", "rationale", "seeds", "metrics",
        "run_timeout_seconds", "baseline", "configurations",
    ],
}  # fmt: skip

SPEC: dict[str, Any] = {
    "name": "propose_plan",
    "description": "Submit a complete experiment plan. The harness validates it, shows it to the researcher, "
    "and returns their decision (approve, revise with a comment, or reject) and the plan_version.",
    "input_schema": PLAN_SCHEMA,
}


def run(ctx: ToolContext, args: dict[str, Any]) -> str:
    if len(ctx.task.executions) >= MAX_PLANS:
        raise ToolError(f"this task already ran {MAX_PLANS} plans, its limit; write your final answer instead")
    data = dict(args)
    snapshot = _code_change(ctx, data)
    try:
        plan = validate_plan(data)
        simulator = SIMULATORS[plan.simulator]
        for name, params in _parameter_sets(plan):
            try:
                simulator.check_params(params)
            except SimulatorError as e:
                raise PlanError(f"configuration {name}: {e}") from e
    except (PlanError, SimulatorError) as e:
        raise ToolError(f"plan refused: {e}") from e
    # Citations are checked, not refused: the researcher sees what was not found and decides.
    problems = check_citations(ctx, plan.data.get("citations", []))
    code_notes = _code_notes(ctx, snapshot) if snapshot else []
    plan = dataclasses.replace(plan, citation_notes=tuple(problems), code_notes=tuple(code_notes),
                               code_diff=snapshot.diff if snapshot else "")  # fmt: skip
    try:
        ctx.task.simulator_image(plan.simulator)  # a missing image ends the task before the review
    except RunnerError as e:
        raise EndTask(FAILED, str(e)) from e
    ctx.task.add_plan(plan)
    decision, comment = ctx.task.review(plan, ctx.review)
    if decision == "reject":
        raise EndTask(REJECTED, "plan rejected by researcher" + (f": {comment}" if comment else ""))
    result = {"plan_version": plan.version, "decision": decision, "comment": comment}
    if problems:
        result["citation_problems"] = problems  # shown to the researcher with the plan
    if snapshot:
        result["source_snapshot"] = snapshot.sha256[:12]
        result["code_change_files"] = snapshot.files
        if code_notes:
            result["code_change_notes"] = code_notes  # shown to the researcher with the plan
    return json.dumps(result)


def _code_change(ctx: ToolContext, data: dict[str, Any]) -> Snapshot | None:
    """Fill the plan's code change from the playground: its source snapshot and changed files. A plan must
    describe a change the playground holds, and must not leave one out."""
    simulator = data.get("simulator")
    if simulator not in SIMULATORS:
        return None
    snapshot = ctx.task.take_snapshot(simulator)
    change = data.get("code_change")
    if isinstance(change, str):  # the description alone
        change = {"description": change}
    if change is None:
        if snapshot:
            raise ToolError(f"plan refused: /work/src/{simulator}/ in your playground differs from the original "
                            f"({', '.join(snapshot.files[:10])}). Describe the change in code_change, or restore it "
                            f"with `rm -rf /work/src/{simulator} && cp -a /work/original/{simulator} /work/src/` "
                            "and propose again.")  # fmt: skip
        return None
    if not snapshot:
        raise ToolError(f"plan refused: code_change is given, but /work/src/{simulator}/ in your playground matches "
                        "the original. Change the source with run_command first, or leave code_change out.")  # fmt: skip
    # A field the harness would drop is refused, so a check or a note put here by mistake is not lost unseen.
    extra = sorted(set(change) - {"description", "source_snapshot", "files"}) if isinstance(change, dict) else []
    if extra:
        raise ToolError(f"plan refused: code_change takes only `description`, but it also has {', '.join(extra)}. "
                        "A validation check goes in the plan's own `validation` field, next to code_change, not "
                        "inside it; `edits` goes on a configuration; put any other text in `description`.")
    description = change.get("description") if isinstance(change, dict) else None
    data["code_change"] = {"description": description, "source_snapshot": snapshot.sha256, "files": snapshot.files}
    return snapshot


def _code_notes(ctx: ToolContext, snapshot: Snapshot) -> list[str]:
    """What the researcher should know about the code change beyond its diff."""
    notes = []
    if snapshot.rewritten:
        notes.append(f"it changes {', '.join(snapshot.rewritten)}, which the entrypoint rewrites before every run "
                     "(parameters and seed); an edit inside the rewritten parts does not take effect in the runs")  # fmt: skip
    if snapshot.left_out:
        shown = ", ".join(snapshot.left_out[:10]) + (" ..." if len(snapshot.left_out) > 10 else "")
        notes.append(f"new files that are not source were left out: {shown}")
    previous = next((p for p in reversed(ctx.task.plans.values()) if p.source_snapshot), None)
    if previous and previous.source_snapshot != snapshot.sha256:
        changed = sorted(set(previous.code_change["files"]) ^ set(snapshot.files)) if previous.code_change else []
        notes.append(f"the source differs from the previous plan version's snapshot {previous.source_snapshot[:12]}"
                     + (f" (files added to or removed from the change: {', '.join(changed)})" if changed else ""))  # fmt: skip
    return notes


def _parameter_sets(plan: Any) -> list[tuple[str, dict[str, Any]]]:
    """Each configuration's parameters (baseline merged in), and the validation check's."""
    sets = {spec.configuration: spec.params for spec in plan.runs() + plan.validation_runs()}
    return list(sets.items())


def check_citations(ctx: ToolContext, citations: list[dict[str, str]]) -> list[str]:
    """Every cited paper must come from this task's searches; a quote must appear in it verbatim, and a
    figure reading must come from a figure viewed in this task."""
    problems = []
    for c in citations:
        if ctx.library is None or c["paper"] not in ctx.library.papers:
            problems.append(f"{c['paper']} was not returned by search_papers or listed from the local library in this task")
        elif "figure" in c:
            if ctx.library.figure(c["paper"], c["figure"]) is None:
                problems.append(f"{c['paper']} has no {c['figure']!r} in its saved full text")
            elif not any(label.lower() == c["figure"].strip().lower()
                         for label in ctx.library.viewed.get(c["paper"], {})):  # fmt: skip
                problems.append(f"{c['figure']} of {c['paper']} was not viewed with view_figure in this task")
        elif ctx.library.in_pdf_table(c["paper"], c["quote"]):
            problems.append(f"the quote for {c['paper']} comes from a table recognized from the PDF, whose numbers "
                            "may be wrong; view the table with view_figure and cite the value as a figure reading")  # fmt: skip
        elif ctx.library.locate(c["paper"], c["quote"]) is None:
            where = "its abstract or saved full text" if c["paper"] in ctx.library.full_texts else "its abstract"
            problems.append(f"the quote for {c['paper']} does not appear verbatim in {where} "
                            f"(at least {MIN_QUOTE_CHARS} characters; read_paper first to quote the full text)")  # fmt: skip
    return problems
