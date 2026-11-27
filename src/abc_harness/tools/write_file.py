"""Write a whole file: the metric script, a permitted file of the edited simulator source, or a scratch file."""

from __future__ import annotations

from typing import Any

from abc_harness.tools.base import ToolContext, ToolError
from abc_harness.tools.edits import write_path, write_target

MAX_FILE_CHARS = 200_000

SPEC: dict[str, Any] = {
    "name": "write_file",
    "description": "Create or overwrite a file, after the researcher approved a plan. analysis/metrics.py is the "
    "metric script every plan needs before run_plan; files under scratch/ (tests and notes) are always allowed; "
    "any other path is relative to the simulator source root and must be a permitted edit of the approved plan, "
    "until the plan runs. Read the original source with read_file (source/<simulator>/...) and your files at "
    "task/workspace/edited/..., task/workspace/analysis/..., and task/workspace/scratch/...",
    "input_schema": {
        "type": "object",
        "properties": {
            "path": {"type": "string", "description": "e.g. analysis/metrics.py, Models/Bitcoin/Node.py, or scratch/test_strategy.py"},
            "content": {"type": "string", "description": "The complete new content of the file."},
        },
        "required": ["path", "content"],
    },
}


def run(ctx: ToolContext, args: dict[str, Any]) -> str:
    path, content = write_path(str(args.get("path", ""))), args.get("content")
    if not isinstance(content, str):
        raise ToolError("content must be text")
    if len(content) > MAX_FILE_CHARS:
        raise ToolError(f"content is longer than {MAX_FILE_CHARS} characters")
    target = write_target(ctx, path)
    existed = target.exists()
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    ctx.task.trace.event("file_written", path=path, chars=len(content), created=not existed)
    return f"{'replaced' if existed else 'created'} {path} ({len(content.splitlines())} lines)"
