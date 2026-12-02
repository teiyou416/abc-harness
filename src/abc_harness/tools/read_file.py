"""Read lines of an example plan or of a file in the task's artifact directory."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from abc_harness.execution import raw_archive
from abc_harness.tools.base import ToolContext, ToolError
from abc_harness.tools.paths import resolve

READ_DEFAULT_LINES = 400

SPEC: dict[str, Any] = {
    "name": "read_file",
    "description": "Read lines of a text file on the host, or list a directory: `examples/<file>` (example "
    "plans), `task/<path>` (this task's artifact directory, for example a saved paper text "
    "under `task/papers/`, `task/history.md`, or `task/raw/<run_id>/stdout.txt`), and in a chat session "
    "`previous/<task_id>/<path>` (an earlier task's directory, e.g. its report.md). Simulator source is not "
    "here: read and search it in your playground with run_command. "
    "Returns at most `limit` lines starting at line `offset`.",
    "input_schema": {
        "type": "object",
        "properties": {
            "path": {"type": "string"},
            "offset": {"type": "integer", "description": "First line to return, starting at 1. Default 1."},
            "limit": {"type": "integer", "description": f"Number of lines. Default {READ_DEFAULT_LINES}."},
        },
        "required": ["path"],
    },
}


def run(ctx: ToolContext, args: dict[str, Any]) -> str:
    path = str(args.get("path", ""))
    try:
        offset = max(1, int(args.get("offset") or 1))
        limit = max(1, int(args.get("limit") or READ_DEFAULT_LINES))
    except (TypeError, ValueError) as e:
        raise ToolError("offset and limit must be whole numbers") from e
    root, target, _ = resolve(ctx, path)
    if target.is_dir():
        entries = sorted(target.iterdir())
        listing = [f"{e.name}/" if e.is_dir() else f"{e.name} ({e.stat().st_size} bytes)" for e in entries]
        return f"[{path}: directory, {len(entries)} entries]\n" + "\n".join(listing[:500])
    if not target.is_file():
        text = _packed_text(root, target, path)
        if text is None:
            raise ToolError(f"no readable file at {path}")
        if isinstance(text, list):
            return f"[{path}: folder in {raw_archive.ARCHIVE}, {len(text)} files]\n" + "\n".join(text[:500])
    else:
        text = target.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()
    chunk = lines[offset - 1 : offset - 1 + limit]
    last = offset - 1 + len(chunk)
    header = f"[{path}: lines {offset}-{last} of {len(lines)}]"
    if last < len(lines):
        header += f" [more: use offset {last + 1}]"
    return header + "\n" + "\n".join(chunk)


def _packed_text(root: Path, target: Path, path: str) -> str | list[str] | None:
    """A file or folder under `raw/` of a task whose raw output is packed: the file's text, or the folder's file
    names; None when there is no such file."""
    rel = target.relative_to(root).as_posix()
    if not raw_archive.packed(root) or not (rel == raw_archive.RAW_DIR or rel.startswith(raw_archive.RAW_DIR + "/")):
        return None
    data = raw_archive.read_member(root, rel)
    if data is not None:
        return data.decode("utf-8", errors="replace")
    names = raw_archive.members(root, rel)
    return [n.removeprefix(rel + "/") for n in names] or None
