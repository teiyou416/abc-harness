"""Look up what earlier sessions ran: one read-only SQL statement against the experiment index.

The index (execution/experiment_index.py) is rebuilt from the session folders and holds no evidence itself; a
row's `folder` says where the evidence is. Read-only is enforced here, not asked of the model: the file is
opened read-only, a call takes one statement, and an authorizer allows only SELECT, column reads and functions.
A tuning run is not offered the tool and is refused if it calls it.
"""

from __future__ import annotations

import sqlite3
import time
from typing import Any

from abc_harness.execution.experiment_index import SCHEMA, index_path, rebuild
from abc_harness.tools.base import ToolContext, ToolError

MAX_ROWS = 200
MAX_SECONDS = 5.0
MAX_CELL_CHARS = 400
MAX_VALUE_BYTES = 1_000_000  # the longest string or blob a statement may build
ALLOWED_ACTIONS = (sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_FUNCTION)

SPEC: dict[str, Any] = {
    "name": "query_experiments",
    "description": "Look up experiments run in earlier sessions (and earlier in this one) in the experiment "
    "index: one read-only SQLite SELECT statement per call. The index is rebuilt from the saved task folders; it "
    "lists what ran, and the evidence is in each kept task's folder: read `sessions/<tasks.folder>/report.md` or "
    f"`.../record/results.json` with read_file. Returns the column names and at most {MAX_ROWS} rows. "
    "Tuning runs are not listed. Schema:\n" + SCHEMA + "Example: SELECT t.folder, r.configuration, r.seed, "
    "r.metrics->>'stale_rate' FROM runs r JOIN tasks t ON t.folder = r.task_folder WHERE t.simulator = 'blocksim' "
    "AND r.status = 'completed'",
    "input_schema": {
        "type": "object",
        "properties": {"sql": {"type": "string", "description": "One SELECT statement."}},
        "required": ["sql"],
    },
}


def run(ctx: ToolContext, args: dict[str, Any]) -> str:
    sql = str(args.get("sql") or "").strip()
    if not sql:
        raise ToolError("sql is required: one SELECT statement")
    if not ctx.task.session.reads_index:
        raise ToolError("the experiment index is not available in a tuning run")
    runs_root = ctx.task.session.runs_root
    path = index_path(runs_root)
    try:
        if not path.is_file():
            rebuild(runs_root)
        db = sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True)
    except (OSError, sqlite3.Error) as e:
        raise ToolError(f"the experiment index cannot be opened: {e}") from e
    deadline = time.monotonic() + MAX_SECONDS
    try:
        db.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, MAX_VALUE_BYTES)
        db.set_authorizer(lambda action, *_: sqlite3.SQLITE_OK if action in ALLOWED_ACTIONS else sqlite3.SQLITE_DENY)
        db.set_progress_handler(lambda: int(time.monotonic() > deadline), 1000)
        cursor = db.execute(sql)  # refuses more than one statement
        columns = [d[0] for d in cursor.description or []]
        rows = cursor.fetchmany(MAX_ROWS + 1)
    except (sqlite3.Error, sqlite3.Warning) as e:
        if time.monotonic() > deadline:
            raise ToolError(f"the query was stopped after {MAX_SECONDS:g} seconds; narrow it") from e
        raise ToolError(f"query refused or failed: {e}. Only one SELECT statement over sessions, tasks and runs "
                        "is allowed.") from e  # fmt: skip
    finally:
        db.close()
    more = len(rows) > MAX_ROWS
    header = f"[{min(len(rows), MAX_ROWS)} rows" + (f"; more exist, only the first {MAX_ROWS} are shown: narrow "
                                                    "the query or aggregate]" if more else "]")  # fmt: skip
    lines = [header, " | ".join(columns), *(" | ".join(_cell(v) for v in row) for row in rows[:MAX_ROWS])]
    return "\n".join(lines)


def _cell(value: Any) -> str:
    if value is None:
        return "NULL"
    text = " ".join(str(value).split())
    return text if len(text) <= MAX_CELL_CHARS else text[: MAX_CELL_CHARS - 1] + "…"
