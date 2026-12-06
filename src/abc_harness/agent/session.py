"""A chat session: every researcher request in it runs as its own task.

Each request gets a task of its own (approval, report, limits), so the rules
for one task do not change. What carries over is written by the harness from
the earlier tasks' records, as in the task-state block: the question, the plan,
the results table, the figures, and the agent's final answer. The earlier tasks
are readable at `previous/<task_id>/`: a kept task's folder, and the transcript
and report each task held in memory.

The session's folder (execution/sessions.py) holds its kept tasks, its trace,
and, once it ends, `session.md` with every request and its answer. A task that
started no approved run leaves only that: its answer in `session.md` and its
events in the trace, unless the researcher keeps the session's replies
(`--keep-replies` or `/keep`), which keeps each one's record under `replies/`
(docs/project-spec.md, "What each task saves").
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from abc_harness.agent.loop import run_agent_task
from abc_harness.agent.model import ModelClient
from abc_harness.execution import record
from abc_harness.execution.figures import load_index
from abc_harness.execution.limits import Budget
from abc_harness.execution.report import metric_rows
from abc_harness.execution.runner import Runner
from abc_harness.execution.sessions import CHAT, SessionFolder
from abc_harness.execution.task import DecideFn, RunRecord, Task, TaskResult
from abc_harness.literature.library import Literature
from abc_harness.planning.plan import Plan
from abc_harness.tools.base import AskFn, PreviousTask

FULL_TASKS = 5  # the latest tasks shown in full; older ones get one line
MAX_ANSWER_CHARS = 1500


@dataclass
class Turn:
    question: str
    task_id: str
    folder: Path | None  # the task folder, if the task was kept
    status: str
    stop_reason: str
    summary: str | None
    model: str = ""
    effort: str | None = None
    executed: bool = False
    memory: dict[str, str] = field(default_factory=dict)  # history.md, history-index.md, report.md
    result: TaskResult | None = None

    @property
    def is_reply(self) -> bool:
        """A chat reply: the task started no approved run, so it is not kept."""
        return not self.executed


class ChatSession:
    def __init__(self, runs_root: Path, keep_replies: bool = False) -> None:
        self.runs_root = runs_root
        self.folder = SessionFolder(runs_root, keep_replies=keep_replies, kind=CHAT)
        self.session_id = self.folder.session_id
        self.turns: list[Turn] = []

    @property
    def dir(self) -> Path:
        return self.folder.dir

    @property
    def keep_replies(self) -> bool:
        return self.folder.keep_replies

    @keep_replies.setter
    def keep_replies(self, value: bool) -> None:
        self.folder.keep_replies = value

    def close(self) -> Path:
        """End the chat session: write session.md and name its folder. Safe to call twice."""
        final = self.folder.close()
        for turn, entry in zip(self.turns, self.folder.entries, strict=False):
            turn.folder = entry.folder if turn.folder is not None else None
        return final

    def run_turn(
        self,
        question: str,
        model: ModelClient,
        runner: Runner,
        ask: AskFn,
        review: DecideFn,
        budget: Callable[[], Budget] = Budget,
        literature: Literature | None = None,
        redact: Callable[[str], str] | None = None,
        on_event: Callable[[dict[str, Any]], None] | None = None,
        on_start: Callable[[Task], None] | None = None,
        library_dir: Path | None = None,
        skills_dir: Path | None = None,
        pinned_skills: Sequence[str] = (),
    ) -> Turn:
        """Run one request as a new task. A KeyboardInterrupt is recorded as an interrupted turn and re-raised."""
        started: list[Task] = []
        effort = getattr(model, "effort", None)

        def start(task: Task) -> None:
            started.append(task)
            if on_start:
                on_start(task)

        try:
            result = run_agent_task(
                question, model, runner, ask, review, runs_root=self.runs_root, budget=budget(), redact=redact,
                literature=literature, on_start=start, on_event=on_event,
                preface=self.preface(), previous_tasks=self.previous_tasks(), session=self.folder,
                library_dir=library_dir, skills_dir=skills_dir, pinned_skills=pinned_skills,
            )  # fmt: skip
        except KeyboardInterrupt:
            if started:
                task = started[0]
                self.turns.append(Turn(question, task.task_id, task.folder, str(task.manifest.get("status", "failed")),
                                       str(task.manifest.get("stop_reason", "interrupted by researcher")), None,
                                       model.name, effort, task.executed is not None))  # fmt: skip
            raise
        turn = Turn(question, result.task_id, result.folder, result.status, result.stop_reason, result.summary,
                    model.name, effort, result.executed, {**result.memory, record.REPORT: result.report}, result)  # fmt: skip
        self.turns.append(turn)
        return turn

    def previous_tasks(self) -> dict[str, PreviousTask]:
        return {t.task_id: PreviousTask(t.folder, t.memory) for t in self.turns}

    def preface(self) -> str:
        """The earlier tasks, written from their records, for the first message of the next task."""
        if not self.turns:
            return ""
        lines = [
            "## Earlier in this chat session (written by the harness from its records)",
            "",
            ("Each earlier request ran as its own task. Their files are read-only under `previous/<task_id>/`, "
            "for example `previous/<task_id>/report.md` or `previous/<task_id>/history.md`; read them with read_file "
            "when you need a detail. "
            "This request is a new task: propose a new plan if it needs a simulation, and find a paper again "
            "with search_papers, or open it from the local library, before you cite it here. To read a paper an "
            "earlier task read, call read_paper with its id again; this task's `task/papers/` starts empty, and "
            "a paper's text under `previous/` cannot be cited."),
        ]
        older = self.turns[:-FULL_TASKS]
        if older:
            lines += ["", "Older tasks:"]
            lines += [f"- Task {i} `{t.task_id}` ({t.status}): {_one_line(t.question)}"
                      for i, t in enumerate(older, start=1)]  # fmt: skip
        for i, turn in enumerate(self.turns[len(older):], start=len(older) + 1):
            lines += ["", *_describe(i, turn)]
        return "\n".join(lines)


def _describe(number: int, turn: Turn) -> list[str]:
    lines = [f"### Task {number}: `{turn.task_id}` ({turn.status}: {turn.stop_reason})",
             f"Researcher asked: {turn.question.strip()}"]  # fmt: skip
    plans = record.executed_plan_data(turn.folder) if turn.folder is not None and turn.executed else []
    plan = plans[-1] if plans else None
    if plan:
        configs = ", ".join(c["name"] for c in plan.get("configurations", []))
        lines.append(f"Plan run: {plan.get('title')} ({plan.get('simulator')}; configurations {configs}; "
                     f"seeds {plan.get('seeds')})")  # fmt: skip
        records = [RunRecord(**r) for r in record.runs(turn.folder)] if turn.folder else []
        if records:
            metrics = Plan(plan).metrics
            lines.append("Results (mean ± sample standard deviation over completed runs, n runs):")
            for name, cells in metric_rows(records, metrics):
                lines.append(f"- {name}: " + "; ".join(f"{m} {c}" for m, c in zip(metrics, cells, strict=True)))
        validation = record.latest_validation(turn.folder) if turn.folder else None
        if validation:
            detail = ((validation.get("output") or "").splitlines() or [""])[-1]
            lines.append(f"Validation check {'passed' if validation['passed'] else 'failed'}: {detail}")
    else:
        lines.append("No plan was run.")
    figures = load_index(turn.folder) if turn.folder is not None else {}
    if figures:
        lines.append("Figures: " + "; ".join(f"`{n}` ({f['caption']})" for n, f in figures.items()))
    if turn.summary:
        answer = turn.summary.strip()
        if len(answer) > MAX_ANSWER_CHARS:
            answer = answer[:MAX_ANSWER_CHARS] + f" [cut; the full answer is in previous/{turn.task_id}/report.md]"
        lines.append(f"Your final answer then: {answer}")
    return lines


def _one_line(text: str, limit: int = 160) -> str:
    text = " ".join(text.split())
    return text if len(text) <= limit else text[: limit - 1] + "…"


