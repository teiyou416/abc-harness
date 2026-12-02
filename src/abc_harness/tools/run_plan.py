"""Execute an approved plan version and summarise its results for the model."""

from __future__ import annotations

import json
from typing import Any

from abc_harness.execution.metrics import NoMetricScript
from abc_harness.execution.report import metric_stats
from abc_harness.execution.task import MAX_PLANS, STOPPED, RunRefused, Task
from abc_harness.planning.approval import NotApproved
from abc_harness.planning.plan import Plan
from abc_harness.tools.base import EndTask, ToolContext, ToolError

SPEC: dict[str, Any] = {
    "name": "run_plan",
    "description": "Run simulation runs of an approved plan version and return its per-configuration results. "
    "Refused unless the researcher approved exactly this plan_version, and until /work/analysis/metrics.py exists "
    "in your playground: the harness takes it from there and runs that metric script on each completed run's raw output to get the plan's metrics. Without "
    "configurations and seeds it runs the whole plan; with them, their cross product, for example one seed of "
    "each configuration as a pilot. Run only missing selections. To measure existing outputs without a simulation, "
    "supply remeasure_with and select the configurations and seeds to analyze. Prior values are kept in the trace. "
    "For edited source with a validation check, the check runs first and must pass with the metric script used; if it fails, "
    "no configuration runs and the result says why: fix the code in the playground and propose a new plan version, "
    "since runs use only the approved source snapshot. To fix only the metric script, change it in the playground "
    "and call again. A task may run up "
    f"to {MAX_PLANS} plan versions, each approved, with distinct configuration names; they share its limits.",
    "input_schema": {
        "type": "object",
        "properties": {
            "plan_version": {"type": "string", "description": "The full plan_version string."},
            "configurations": {"type": "array", "items": {"type": "string"},
                               "description": "Only these configurations. Default: all."},
            "remeasure_with": {"type": "string", "description": "Measurement only. Use analysis/metrics.py (the playground's /work/analysis/metrics.py) or a saved code/metrics-<hash>.py path (from task/record/code/)."},
            "seeds": {"type": "array", "items": {"type": "integer"}, "description": "Only these seeds. Default: all."},
        },
        "required": ["plan_version"],
    },
}


def run(ctx: ToolContext, args: dict[str, Any]) -> str:
    version = str(args.get("plan_version", ""))
    plan = ctx.task.plans.get(version)
    if plan is None:
        raise ToolError(f"unknown plan_version {version!r}; use the full string returned by propose_plan")
    configurations, seeds = args.get("configurations"), args.get("seeds")
    for name, values, kind in (("configurations", configurations, str), ("seeds", seeds, int)):
        if name in args and (not isinstance(values, list) or not values or any(type(v) is not kind for v in values)):
            raise ToolError(f"{name} must be a non-empty list of {kind.__name__} values")
    script = args.get("remeasure_with")
    if "remeasure_with" in args and not isinstance(script, str):
        raise ToolError("remeasure_with must be a metric script path")
    try:
        status, reason = ctx.task.execute(plan, configurations, seeds, remeasure_with=script)
    except (NotApproved, RunRefused) as e:
        raise ToolError(f"refused: {e}") from e
    except NoMetricScript as e:
        raise ToolError(str(e)) from e
    if status == STOPPED:
        raise EndTask(status, reason)
    return json.dumps(run_summary(ctx.task, plan, status, reason), ensure_ascii=False)


def run_summary(task: Task, plan: Plan, status: str, reason: str) -> dict[str, Any]:
    """What the model sees of one plan: its runs' statuses and per-configuration statistics from results, and
    the task's status over every plan it ran."""
    execution = next(e for e in task.executions if e.plan.version == plan.version)
    by_config: dict[str, Any] = {}
    for config in plan.data["configurations"]:
        rs = [r for r in execution.records if r.configuration == config["name"]]
        done = [r for r in rs if r.status == "completed"]
        stats = {}
        for metric in plan.metrics:
            mean, sd, n = metric_stats(rs, metric)
            stats[metric] = {"mean": mean, "stdev": sd, "n": n}
        by_config[config["name"]] = {
            "planned_runs": len(rs),
            "completed_runs": len(done),
            "not_run": [r.run_id for r in rs if r.status == "missing"],
            "not_completed": {r.run_id: f"{r.status}: {r.error}" for r in rs if r.status not in ("completed", "missing")},
            "metrics": stats,
        }
    versions = {r.run_id: r.metric_script for r in execution.records if r.metric_script}
    scripts = set(versions.values())
    if plan.validation is None:
        # Said in words: a bare null read as "not found yet" and sent the model searching for a result.
        validation: Any = "none: this plan has no validation check, so its edited source is not validated"
    elif execution.validation is None:
        validation = None
    else:
        validation = {k: v for k, v in execution.validation.items() if k != "runs"}
    return {
        "plan_version": plan.version,
        "task_status": status,
        "task_status_reason": reason,
        "plans_run": f"{len(task.executions)} of {MAX_PLANS}",
        "configurations": by_config,
        "validation": validation,
        "metric_script": next(iter(scripts)) if len(scripts) == 1 else None,
        "metric_scripts": versions,
        "report": "task/report.md (written when the task ends)",
        "raw_output": "task/record/raw/<run_id>/",
    }
