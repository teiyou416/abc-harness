"""Where a kept task's files are, and reading them back (docs/project-spec.md, "What each task saves").

    <session folder>/
      session.md, trace.jsonl          the session's requests and events
      <NN>-<plan title>/               a task folder
        report.md                      for reading
        figures/
        record/                        the evidence the report links to
          plans/  approvals.jsonl  results.json  raw/ or raw.tar.gz  code/  manifest.json  literature.json

Every reader of a finished task goes through here: reports, the session summary, the judge, the terminal's
statistics, cleanup, export, and the runs index.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from abc_harness.execution.trace import TRACE_FILE, read_trace

RECORD = "record"
REPORT = "report.md"
FIGURES = "figures"
MANIFEST = "manifest.json"
RESULTS = "results.json"
CODE = "code"
RUNS_DIFF = "code/runs.diff"


def record_of(folder: Path) -> Path:
    return folder / RECORD


def is_task_folder(path: Path) -> bool:
    return (path / RECORD / MANIFEST).is_file()


def read_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def write_json(path: Path, data: Any) -> None:
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False, default=str) + "\n", encoding="utf-8")


def manifest(folder: Path) -> dict[str, Any]:
    return read_json(folder / RECORD / MANIFEST) or {}


def results(folder: Path) -> dict[str, Any]:
    """`results.json`: {"runs": [...], "validations": [...]}, every run of every plan the task ran and the
    validation verdict of each plan that had one."""
    data = read_json(folder / RECORD / RESULTS)
    return data if isinstance(data, dict) else {"runs": [], "validations": []}


def runs(folder: Path) -> list[dict[str, Any]]:
    return list(results(folder).get("runs") or [])


def latest_validation(folder: Path) -> dict[str, Any] | None:
    validations = results(folder).get("validations") or []
    return validations[-1] if validations else None


def executed_plan_data(folder: Path) -> list[dict[str, Any]]:
    """The plans the task ran, in order, as their JSON."""
    versions = manifest(folder).get("executed_plans") or []
    plans = [read_json(folder / RECORD / "plans" / f"{v[:12]}.json") for v in versions]
    return [p for p in plans if isinstance(p, dict)]


def ran_a_plan(folder: Path) -> bool:
    """Whether a task folder holds a task that started an approved plan's runs."""
    return bool(manifest(folder).get("executed_plans"))


def session_of(folder: Path) -> Path | None:
    """The session folder a task folder belongs to: the nearest parent holding the session's trace (a reply's
    folder sits one level deeper, under replies/)."""
    for parent in list(folder.parents)[:3]:
        if (parent / TRACE_FILE).is_file():
            return parent
    return None


def task_events(folder: Path) -> list[dict[str, Any]]:
    """The task's events from its session's trace."""
    session = session_of(folder)
    task_id = manifest(folder).get("task_id")
    if session is None or not task_id:
        return []
    return read_trace(session / TRACE_FILE, task_id)


def task_folders(root: Path) -> list[Path]:
    """Every task folder in the session folders under `root` (runs/ or a tuning run), replies left out."""
    if not root.is_dir():
        return []
    found = []
    for session in sorted(p for p in root.iterdir() if p.is_dir() and not p.name.startswith(".")):
        if is_task_folder(session):  # a tuning run's tasks sit directly in the run folder
            found.append(session)
            continue
        found += sorted(p for p in session.iterdir() if p.is_dir() and is_task_folder(p))
    return found
