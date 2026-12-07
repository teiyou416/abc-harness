"""The chat session loop and what each of its tasks gets, apart from any terminal.

`ChatSetup` holds what the researcher sets for the following tasks of a chat (model and effort, auto mode,
developer mode, pinned skills, limits) and the chat's running cost, and builds each task from them. `SessionLoop` holds the open
chat session: it starts a new one, resumes an earlier one, and runs a request as a task, turning Ctrl-C (or the
SIGINT that stands for it) into a stopped task with its report. The terminal chat (`terminal.chat.run_chat`)
drives both; the dashboard (`web.page_chat`) drives them the same way with its own questions, approvals, and
output.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from abc_harness.agent.model import MODELS, ModelUnavailable, closest_effort, make_model
from abc_harness.agent.session import ChatSession, Turn
from abc_harness.execution.limits import Budget
from abc_harness.interfaces.common.events import Spend, folder_summary, task_end
from abc_harness.planning.approval import AutoApprove
from abc_harness.tools.read_skill import load_skills

AUTO_MODE = "auto mode"  # who approves when the researcher turned on --auto or /auto


@dataclass
class ModelControl:
    """How the chat shows and switches the model and its effort. `switch` and `set_effort` return why they
    refused, or None."""

    current: Callable[[], str]
    switch: Callable[[str], str | None]
    available: Callable[[], list[str]]
    effort: Callable[[], str] | None = None
    set_effort: Callable[[str], str | None] | None = None


@dataclass
class SkillControl:
    """The researcher's skills in this chat: `available()` reads skills/ again (name to description, or raises
    SkillError for a broken file), and `pinned` are the names the next request gets whole. The chat clears
    `pinned` after that request, so a skill the researcher wants again is pinned again."""

    available: Callable[[], dict[str, str]]
    pinned: list[str]


@dataclass
class ChatSetup:
    """What every task of a chat gets, whichever entry point drives it. `model` is the client the following
    tasks use (`switch` replaces it), `auto["on"]` is auto mode, `developer["on"]` is developer mode (the
    output a researcher does not need, such as each task's run statistics), `skills.pinned` the skills the next
    request gets whole, and `spend` the chat's running cost. `key(name)` looks up an API key for a model switch."""

    model: Any
    runner: Any
    key: Callable[[str], Any]
    literature: Any
    redact: Callable[[str], str]
    library_dir: Path | None
    skills_dir: Path
    time_limit_seconds: float
    llm_call_limit: int
    cloud_limit_usd: float
    auto: dict[str, bool] = field(default_factory=lambda: {"on": False})
    developer: dict[str, bool] = field(default_factory=lambda: {"on": False})
    spend: Spend = field(default_factory=Spend)

    def __post_init__(self) -> None:
        self.budget_in_use: Budget | None = None  # the budget of the task running now, or of the last one
        self.skills = SkillControl(lambda: {n: s.description for n, s in load_skills(self.skills_dir).items()}, [])
        self.models = ModelControl(lambda: self.model.name, self.switch, self.available,
                                   effort=lambda: self.model.effort,
                                   set_effort=lambda level: self.switch(self.model.name, level))  # fmt: skip

    def switch(self, name: str, effort: str | None = None) -> str | None:
        """Use `name` for the following tasks. Returns why not, or None."""
        try:
            # Switching models keeps the effort, or moves to the nearest level the new model accepts.
            self.model = make_model(name, effort or closest_effort(name, self.model.effort), self.key)
        except ModelUnavailable as e:
            return str(e)
        return None

    def available(self) -> list[str]:
        return [name if self.key(spec.provider.key_name) else f"{name} (needs {spec.provider.key_name} in .env)"
                for name, spec in MODELS.items()]  # fmt: skip

    def limits(self) -> tuple[float, int]:
        """The active runtime limit in seconds and the LLM call limit each following task gets."""
        return self.time_limit_seconds, self.llm_call_limit

    def budget(self) -> Budget:
        """A fresh budget for one task, kept in `budget_in_use` so an entry point can show what is left."""
        self.budget_in_use = Budget(time_limit_seconds=self.time_limit_seconds, llm_call_limit=self.llm_call_limit,
                                    cloud_limit_usd=self.cloud_limit_usd)  # fmt: skip
        return self.budget_in_use

    def run_turn(
        self, session: ChatSession, text: str, ask: Callable[[str], str], review: Callable[[Any], tuple[str, str]],
        on_event: Callable[[dict[str, Any]], None] | None = None, on_start: Callable[[Any], None] | None = None,
        show: Callable[[str], None] = print,
    ) -> Turn:
        """Run `text` as a new task of `session`. `ask` answers the agent's questions and `review` decides a
        plan, unless auto mode is on: then every plan is approved and `show` prints it. Every event counts
        toward `spend` before it reaches `on_event`."""

        def counted(event: dict[str, Any]) -> None:
            self.spend(event)
            if on_event:
                on_event(event)

        return session.run_turn(
            text, self.model, self.runner, ask,
            AutoApprove(AUTO_MODE, show=show) if self.auto["on"] else review,
            budget=self.budget, literature=self.literature, redact=self.redact, on_event=counted,
            on_start=on_start, library_dir=self.library_dir, skills_dir=self.skills_dir,
            pinned_skills=list(self.skills.pinned),
        )  # fmt: skip


class SessionLoop:
    """The open chat session and the requests it runs. `new_session()` starts a session and
    `new_session(<session folder>)` resumes one, raising ResumeError if it cannot; `first` is a session already
    resumed. `run_turn(session, text)` runs one request as a task. `developer["on"]` shows each task's run
    statistics after it. Call `close()` when the chat ends: it closes the open session, which writes session.md
    and names its folder."""

    def __init__(
        self, new_session: Callable[..., ChatSession], run_turn: Callable[[ChatSession, str], Turn],
        skills: SkillControl | None = None, first: ChatSession | None = None,
        developer: dict[str, bool] | None = None,
    ) -> None:
        self.new_session = new_session
        self.run_turn = run_turn
        self.skills = skills
        self.developer = developer if developer is not None else {"on": False}
        self.session = first or new_session()

    def new(self) -> ChatSession:
        """Close the open session and start a new one; the agent forgets the earlier tasks."""
        self.session.close()
        self.session = self.new_session()
        return self.session

    def resume(self, folder: str) -> ChatSession:
        """Continue the session in `folder`. Raises ResumeError, with the open session left open, if it cannot."""
        resumed = self.new_session(folder)  # checked before the open session is closed
        self.session.close()
        self.session = resumed
        return resumed

    def request(self, text: str, show_answer: bool = False) -> list[str]:
        """Run `text` as a new task and return the lines to show after it: its answer when `show_answer`, then
        where its report is (with its run statistics in developer mode). Ctrl-C (KeyboardInterrupt) stops the task, whose containers are
        removed and report written, and returns a line saying so."""
        try:
            turn = self.run_turn(self.session, text)
        except KeyboardInterrupt:
            self._unpin()  # a pinned skill applies to one request, stopped or not
            last = self.session.turns[-1] if self.session.turns else None
            where = f" Its report: {last.folder / 'report.md'}" if last and last.folder else ""
            return [f"\n! Stopped the task; its containers were removed.{where}"]
        self._unpin()  # a pinned skill applies to one request; pin it again for the next
        lines = [f"\n{turn.summary.strip()}"] if show_answer and turn.summary else []
        developer = self.developer["on"]
        if turn.result is not None:
            lines += task_end(turn.result.manifest, turn.result.events, [asdict(r) for r in turn.result.runs],
                              turn.result.folder, developer)  # fmt: skip
        elif turn.folder is not None:
            lines += folder_summary(turn.folder, developer)
        return lines

    def close(self) -> None:
        self.session.close()

    def _unpin(self) -> None:
        if self.skills is not None:
            self.skills.pinned.clear()
