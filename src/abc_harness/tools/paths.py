"""The paths the agent may read, shared by read_file and search_files.

Roots: `examples/` (example plans); `task/`, this task; in a chat session `previous/<task_id>/`, an earlier
task of the same session; and `sessions/<session folder>/<task folder>/`, a kept task of any session, as the
experiment index names it (nothing else of a session: not `session.md`, the trace, `replies/`, tuning runs or
`.cache/`). Under `task/` the agent reads its task folder once the task is kept (`report.md`,
`figures/`, `record/`), and files the harness holds in memory and never saves: the transcript (`history.md`,
`history-index.md`), paper texts (`papers/`) and playground logs (`commands/`). An earlier task offers its
folder, if kept, and its transcript and report from memory. Simulator source is read in the playground
(tools/run_command.py). A path that resolves outside its root is refused.
"""

from __future__ import annotations

import posixpath
from dataclasses import dataclass, field
from pathlib import Path

from abc_harness.execution import record
from abc_harness.tools.base import PreviousTask, ToolContext, ToolError

REPO_ROOT = Path(__file__).resolve().parents[3]
ROOTS_HINT = ("path must start with examples/, task/, previous/<task_id>/, or sessions/<session folder>/<task folder>/ "
              "(a kept task of any session; query_experiments lists them); read simulator source in the playground "
              "with run_command")


@dataclass
class Location:
    """Where an agent path points: `rel` under the root `prefix`, on disk under `root` (None before a task is
    kept), and the root's files held in memory."""

    prefix: str
    rel: str
    root: Path | None
    memory: dict[str, str] = field(default_factory=dict)

    @property
    def target(self) -> Path | None:
        return (self.root / self.rel).resolve() if self.root is not None else None

    def agent_path(self, rel: str) -> str:
        return f"{self.prefix}/{rel}" if rel else self.prefix

    def memory_under(self, rel: str) -> list[str]:
        """The in-memory files under folder `rel` (all of them for the root), sorted."""
        return sorted(name for name in self.memory if not rel or name.startswith(rel.rstrip("/") + "/"))


def resolve(ctx: ToolContext, path: str) -> Location:
    head, _, rest = path.strip().rstrip("/").partition("/")
    if head == "examples":
        location = Location("examples", rest, (REPO_ROOT / "examples").resolve())
    elif head == "task":
        memory = {name: (text() if callable(text) else text) for name, text in ctx.task.memory_files.items()}
        location = Location("task", rest, ctx.task.folder.resolve() if ctx.task.folder else None, memory)
    elif head == "previous":
        task_id, _, rest = rest.partition("/")
        if task_id not in ctx.previous_tasks:
            known = ", ".join(ctx.previous_tasks) or "none in this chat session"
            raise ToolError(f"previous/ holds the earlier tasks of this chat session: {known}")
        earlier = ctx.previous_tasks[task_id]
        if isinstance(earlier, Path):
            earlier = PreviousTask(earlier)
        location = Location(f"previous/{task_id}", rest, earlier.folder.resolve() if earlier.folder else None,
                            dict(earlier.files))  # fmt: skip
    elif head == "sessions":
        if not ctx.task.session.reads_index:
            raise ToolError("sessions/ is not available in a tuning run")
        session, _, rest = rest.partition("/")
        task, _, rest = rest.partition("/")
        location = Location(f"sessions/{session}/{task}", rest, _kept_task(ctx.task.session.runs_root, session, task))
    else:
        raise ToolError(ROOTS_HINT)
    location.rel = "" if location.rel in ("", ".") else posixpath.normpath(location.rel)
    target = location.target
    if target is not None and location.root is not None and not target.is_relative_to(location.root):
        raise ToolError(f"{path} is outside {location.prefix}/")
    if location.rel.startswith(".."):
        raise ToolError(f"{path} is outside {location.prefix}/")
    return location


def _kept_task(runs_root: Path, session: str, task: str) -> Path:
    """The folder of a kept task, named by its session folder and task folder directly under the runs folder."""
    plain = all(name and not name.startswith(".") and "\\" not in name for name in (session, task))
    folder = (runs_root / session / task).resolve()
    if (not plain or session == "tuning" or folder.parent.parent != runs_root.resolve()
            or not record.is_task_folder(folder)):  # fmt: skip
        raise ToolError("sessions/ holds kept tasks only, as sessions/<session folder>/<task folder>/...; "
                        "query_experiments gives each one's path in tasks.folder")  # fmt: skip
    return folder


def agent_path(root: Path, prefix: str, file: Path) -> str:
    """The path the agent would pass to read_file for `file`."""
    return f"{prefix}/{file.relative_to(root).as_posix()}"
