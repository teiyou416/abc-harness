"""Show where an executed plan stands: which runs completed, failed, or have not run, with the metrics so far."""

from __future__ import annotations

import json
from typing import Any

from abc_harness.tools.base import ToolContext, ToolError
from abc_harness.tools.run_plan import run_summary

SPEC: dict[str, Any] = {
    "name": "plan_status",
    "description": "Show a plan this task has run: per configuration the completed, failed, and not yet run "
    "runs, the metrics so far, and the validation check. Runs nothing. Use it to pick up after a new "
    "context window or before running the rest of a plan.",
    "input_schema": {
        "type": "object",
        "properties": {"plan_version": {"type": "string", "description": "Default: the plan run last."}},
    },
}


def run(ctx: ToolContext, args: dict[str, Any]) -> str:
    if not ctx.task.executions:
        raise ToolError("no plan has run yet")
    version = str(args.get("plan_version") or ctx.task.executions[-1].plan.version)
    plan = next((e.plan for e in ctx.task.executions if e.plan.version == version), None)
    if plan is None:
        raise ToolError(f"plan {version!r} has not run in this task")
    status, reason = ctx.task.status()
    return json.dumps(run_summary(ctx.task, plan, status, reason), ensure_ascii=False)
