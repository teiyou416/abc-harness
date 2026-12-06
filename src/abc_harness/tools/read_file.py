"""Read lines of an example plan, of a file of this task, of an earlier task of the chat session, or of a kept
task of any session."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from abc_harness.execution import raw_archive
from abc_harness.execution.record import RECORD
from abc_harness.tools.base import ToolContext, ToolError
from abc_harness.tools.paths import Location, resolve

READ_DEFAULT_LINES = 400

SPEC: dict[str, Any] = {
    "name": "read_file",
    "description": "Read lines of a text file on the host, or list a directory: `examples/<file>` (example "
    "plans); `task/<path>`, this task: `task/history.md` and `task/history-index.md` (the transcript), "
    "`task/papers/<id>.txt` (paper texts you opened), `task/commands/<n>.log` (full playground output), and once "
    "a plan is approved `task/report.md`, `task/figures/` and `task/record/` (for example "
    "`task/record/raw/<run_id>/stdout.txt`); and in a chat session `previous/<task_id>/<path>` (an earlier task, "
    "e.g. its report.md); and `sessions/<session folder>/<task folder>/<path>`, a kept task of any session, with "
    "the folder as query_experiments gives it in `tasks.folder` (`report.md`, `figures/`, `record/`). Simulator source is not here: read and search it in your playground with run_command. "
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
    where = resolve(ctx, path)
    target = where.target
    if where.rel in where.memory:
        text = where.memory[where.rel]
    elif target is not None and target.is_dir() or (target is None or not target.exists()) and where.memory_under(where.rel):
        return _listing(where, path)
    elif target is not None and target.is_file():
        text = target.read_text(encoding="utf-8", errors="replace")
    else:
        packed = _packed_text(where)
        if packed is None:
            raise ToolError(f"no readable file at {path}" + _not_kept_hint(where))
        if isinstance(packed, list):
            return f"[{path}: folder in {raw_archive.ARCHIVE}, {len(packed)} files]\n" + "\n".join(packed[:500])
        text = packed
    lines = text.splitlines()
    chunk = lines[offset - 1 : offset - 1 + limit]
    last = offset - 1 + len(chunk)
    header = f"[{path}: lines {offset}-{last} of {len(lines)}]"
    if last < len(lines):
        header += f" [more: use offset {last + 1}]"
    return header + "\n" + "\n".join(chunk)


def _listing(where: Location, path: str) -> str:
    """A folder on disk with the in-memory files under it; nested entries shown as their first folder."""
    entries: dict[str, str] = {}
    target = where.target
    if target is not None and target.is_dir():
        for e in sorted(target.iterdir()):
            entries[e.name] = f"{e.name}/" if e.is_dir() else f"{e.name} ({e.stat().st_size} bytes)"
    prefix = f"{where.rel}/" if where.rel else ""
    for name in where.memory_under(where.rel):
        first, _, rest = name.removeprefix(prefix).partition("/")
        entries.setdefault(first, f"{first}/" if rest else f"{first} ({len(where.memory[name])} characters, in memory)")
    listing = [entries[k] for k in sorted(entries)]
    return f"[{path}: directory, {len(listing)} entries]\n" + "\n".join(listing[:500])


def _packed_text(where: Location) -> str | list[str] | None:
    """A file or folder under `record/raw/` of a task whose raw output is packed: the file's text, or the folder's
    file names; None when there is no such file."""
    if where.root is None:
        return None
    record, rel = where.root / RECORD, where.rel.removeprefix(f"{RECORD}/")
    if not where.rel.startswith(f"{RECORD}/") or not raw_archive.packed(record):
        return None
    if not (rel == raw_archive.RAW_DIR or rel.startswith(raw_archive.RAW_DIR + "/")):
        return None
    data = raw_archive.read_member(record, rel)
    if data is not None:
        return data.decode("utf-8", errors="replace")
    names = raw_archive.members(record, rel)
    return [n.removeprefix(rel + "/") for n in names] or None


def _not_kept_hint(where: Location) -> str:
    if where.prefix == "task" and where.root is None and Path(where.rel).parts[:1] in (("record",), ("figures",),
                                                                                       ("report.md",)):  # fmt: skip
        return "; this task has no folder yet: report.md, figures/ and record/ exist once a plan is approved"
    return ""
