"""Execute an approved plan version and summarise its results for the model."""

from __future__ import annotations

import json
import statistics
from typing import Any

from abc_harness.execution.metrics import NoMetricScript
from abc_harness.execution.task import STOPPED, Task
from abc_harness.planning.approval import NotApproved
from abc_harness.tools.base import EndTask, ToolContext, ToolError

SPEC: dict[str, Any] = {
    "name": "run_plan",
    "description": "Execute an approved plan version and return per-configuration results. Refused unless the "
    "researcher approved exactly this plan_version, and until analysis/metrics.py exists: the harness runs that "
    "metric script on each completed run's raw output to get the plan's metrics. A task runs at most one plan. "
    "Calling it again for the same version runs no simulation twice: it measures every run again with the "
    "current metric script and runs what has not run yet, so after a metric script error, fix the script and "
    "call it again.",
    "input_schema": {
        "type": "object",
        "properties": {"plan_version": {"type": "string", "description": "The full plan_version string."}},
        "required": ["plan_version"],
    },
}


def run(ctx: ToolContext, args: dict[str, Any]) -> str:
    version = str(args.get("plan_version", ""))
    plan = ctx.task.plans.get(version)
    if plan is None:
        raise ToolError(f"unknown plan_version {version!r}; use the full string returned by propose_plan")
    if ctx.task.executed is not None and ctx.task.executed.version != version:
        raise ToolError("this task already ran another plan")
    try:
        status, reason = ctx.task.execute(plan)
    except NotApproved as e:
        raise ToolError(f"refused: {e}") from e
    except NoMetricScript as e:
        raise ToolError(str(e)) from e
    ctx.execution = (status, reason)
    if status == STOPPED:
        raise EndTask(status, reason)
    return json.dumps(run_summary(ctx.task, status, reason), ensure_ascii=False)


def run_summary(task: Task, status: str, reason: str) -> dict[str, Any]:
    """What the model sees after a run: statuses and per-configuration statistics from results."""
    plan = task.executed
    assert plan is not None
    by_config: dict[str, Any] = {}
    for config in plan.data["configurations"]:
        rs = [r for r in task.records if r.configuration == config["name"]]
        done = [r for r in rs if r.status == "completed"]
        stats = {}
        for metric in plan.metrics:
            values = [r.metrics[metric] for r in done if metric in r.metrics]
            stats[metric] = {
                "mean": statistics.fmean(values) if values else None,
                "stdev": statistics.stdev(values) if len(values) > 1 else None,
                "n": len(values),
            }
        by_config[config["name"]] = {
            "planned_runs": len(rs),
            "completed_runs": len(done),
            "not_completed": {r.run_id: f"{r.status}: {r.error}" for r in rs if r.status != "completed"},
            "metrics": stats,
        }
    validation = None if task.validation is None else {k: v for k, v in task.validation.items() if k != "runs"}
    return {
        "plan_version": plan.version,
        "status": status,
        "status_reason": reason,
        "configurations": by_config,
        "validation": validation,
        "metric_script": task.manifest.get("metric_script"),
        "report": "task/report.md (written when the task ends)",
        "raw_output": "task/raw/<run_id>/",
    }
