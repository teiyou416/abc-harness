"""What the code tools share. write_file and edit_file work after any approval: on analysis/ (the metric script)
and scratch/ always, and on source files only when the approved plan permits them and has not run yet.
run_command works only for an approved plan with permitted edits that has not run yet."""

from __future__ import annotations

from pathlib import Path

from abc_harness.execution.workspace import ANALYSIS_PREFIX, SCRATCH_PREFIX, EditRefused
from abc_harness.planning.plan import Plan
from abc_harness.tools.base import ToolContext, ToolError


def approved_plan(ctx: ToolContext) -> Plan:
    plan = ctx.task.executed or ctx.task.approved_plan()
    if plan is None:
        raise ToolError("no approved plan: propose a plan and wait for approval first")
    return plan


def approved_plan_with_edits(ctx: ToolContext) -> Plan:
    if ctx.execution:
        raise ToolError("the plan has already run; the edited source is frozen")
    plan = approved_plan(ctx)
    if not plan.permitted_paths:
        raise ToolError("the approved plan permits no edits; propose a new plan version with permitted_edits")
    return plan


def write_target(ctx: ToolContext, path: str) -> Path:
    """Where a write_file or edit_file path lands, or a ToolError saying why it may not."""
    plan = approved_plan(ctx)
    if not path.startswith((ANALYSIS_PREFIX, SCRATCH_PREFIX)):
        if not plan.permitted_paths:
            raise ToolError(f"the approved plan permits no source edits; write {ANALYSIS_PREFIX}metrics.py or "
                            f"files under {SCRATCH_PREFIX}")  # fmt: skip
        if ctx.execution:
            raise ToolError("the plan has already run; the edited source is frozen (analysis/ is still writable)")
        ctx.task.workspace.edited(plan.simulator, ctx.task.simulator_image(plan.simulator))
    try:
        return ctx.task.workspace.target(path, plan.permitted_paths)
    except EditRefused as e:
        raise ToolError(str(e)) from e
