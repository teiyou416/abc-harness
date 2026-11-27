"""What the code tools share. write_file and edit_file work after any approval: on analysis/ (the metric script)
and scratch/ always, and on source files when the approved plan permits them. run_command works for an approved
plan with permitted edits. Edits after a plan ran are allowed: each run records the source it ran, and changed
source is validated again before it runs."""

from __future__ import annotations

from pathlib import Path

from abc_harness.execution.workspace import ANALYSIS_PREFIX, SCRATCH_PREFIX, EditRefused
from abc_harness.planning.plan import Plan
from abc_harness.tools.base import ToolContext, ToolError


def approved_plan(ctx: ToolContext) -> Plan:
    plan = ctx.task.approved_plan() or ctx.task.executed
    if plan is None:
        raise ToolError("no approved plan: propose a plan and wait for approval first")
    return plan


def approved_plan_with_edits(ctx: ToolContext) -> Plan:
    plan = approved_plan(ctx)
    if not plan.permitted_paths:
        raise ToolError("the approved plan permits no edits; propose a new plan version with permitted_edits")
    return plan


# read_file paths of the writable folders, which the model often reuses for writes
READ_PREFIXES = {"task/workspace/edited/": "", "task/workspace/analysis/": ANALYSIS_PREFIX,
                 "task/workspace/scratch/": SCRATCH_PREFIX}  # fmt: skip


def write_path(path: str) -> str:
    """The write path for `path`, accepting the read_file path of the same file."""
    for prefix, replacement in READ_PREFIXES.items():
        if path.startswith(prefix):
            return replacement + path[len(prefix) :]
    return path


def write_target(ctx: ToolContext, path: str) -> Path:
    """Where a write_file or edit_file path lands, or a ToolError saying why it may not."""
    plan = approved_plan(ctx)
    path = write_path(path)
    if not path.startswith((ANALYSIS_PREFIX, SCRATCH_PREFIX)):
        if not plan.permitted_paths:
            raise ToolError(f"the approved plan permits no source edits; write {ANALYSIS_PREFIX}metrics.py or "
                            f"files under {SCRATCH_PREFIX}")  # fmt: skip
        ctx.task.workspace.edited(plan.simulator, ctx.task.simulator_image(plan.simulator))
    try:
        return ctx.task.workspace.target(path, plan.permitted_paths)
    except EditRefused as e:
        raise ToolError(str(e)) from e
