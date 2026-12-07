"""The agent loop (docs/architecture.md, "Data flow").

The model requests a tool, the harness checks and executes the request, and the
result returns to the model. Every model call passes the budget first. The
tools themselves live in `abc_harness.tools`; this module holds the loop,
context compression, and the dispatch from tool name to tool.
"""

from __future__ import annotations

import base64
import hashlib
import time
from collections.abc import Callable, Sequence
from importlib import resources
from pathlib import Path
from typing import Any

from abc_harness.agent.context import (
    HISTORY_FILE,
    INDEX_FILE,
    ContextLimits,
    History,
    cap_text,
    estimate_tokens,
    latest_tool_results,
    limits_note,
    new_window_message,
    render_transcript,
    task_state,
)
from abc_harness.agent.model import CONNECT_TIMEOUT_SECONDS, MAX_RETRIES, ModelClient, ModelDeadlineExceeded, ModelTurn
from abc_harness.agent.secrets import abc_home
from abc_harness.execution.limits import Budget, LimitReached
from abc_harness.execution.runner import Runner, RunnerError
from abc_harness.execution.sessions import SessionFolder
from abc_harness.execution.task import FAILED, NOT_EXECUTED, STOPPED, DecideFn, Task, TaskResult
from abc_harness.literature.figures import media_type
from abc_harness.literature.library import Library, Literature, library_pdfs, sync_index
from abc_harness.literature.pdf import PARSER_IMAGE
from abc_harness.tools import HANDLERS, TOOLS, EndTask, ToolContext, ToolError, ToolOutput
from abc_harness.tools.base import AskFn, PreviousTask
from abc_harness.tools.read_skill import SkillError, load_skills, record_skill, skills_prompt

PROMPT_FILES = ("SOUL.md", "rules.md", "compact.md")
# The trace keeps the first TRACE_RESULT_CHARS of a tool result, but the whole of what the model saw from these
# reading tools, so the judge can check an answer against what the agent read (agent/judge.py).
# Tools whose results the trace keeps whole and the judge sees as what the agent read; run_command is how the agent
# reads simulator source in its playground.
READING_TOOLS = ("describe_simulator", "read_paper", "read_file", "search_papers", "search_files", "view_figure",
                 "run_command", "query_experiments")
TRACE_RESULT_CHARS = 2000


# The researcher may replace these two with their own copy in prompts/ in ABC_HOME (the dashboard's Manage page edits
# it); the others are the harness's own.
EDITABLE_PROMPTS = ("SOUL.md", "rules.md")


def custom_prompt_dir() -> Path:
    return abc_home() / "prompts"


def builtin_prompt(name: str) -> str:
    return resources.files("abc_harness.agent").joinpath(f"prompts/{name}").read_text(encoding="utf-8")


def custom_prompts() -> dict[str, Path]:
    """The editable prompts the researcher has replaced, by name, with the file each comes from."""
    return {name: path for name in EDITABLE_PROMPTS if (path := custom_prompt_dir() / name).is_file()}


def _prompt(name: str) -> str:
    custom = custom_prompts().get(name)
    return custom.read_text(encoding="utf-8") if custom else builtin_prompt(name)


def system_prompt() -> str:
    """SOUL.md (identity and values) followed by rules.md (how this harness works)."""
    return f"{_prompt('SOUL.md').strip()}\n\n{_prompt('rules.md').strip()}\n"


def prompt_hashes() -> dict[str, str]:
    """SHA-256 of each prompt the task runs with, recorded in the manifest; `custom_prompts` names the ones that
    came from the researcher's own copy."""
    return {name: hashlib.sha256(_prompt(name).encode("utf-8")).hexdigest() for name in PROMPT_FILES}


class Agent:
    def __init__(
        self, task: Task, model: ModelClient, ask: AskFn, review: DecideFn, limits: ContextLimits | None = None
    ) -> None:
        self.task = task
        self.model = model
        self.tools = ToolContext(task, ask, review)
        self.limits = limits or ContextLimits()
        self.history = History(task.task_id)
        task.memory_files[HISTORY_FILE] = self.history.text
        task.memory_files[INDEX_FILE] = self.history.index_text
        self.question = ""
        self.skills_text = ""  # the researcher's skills, after the rules in the system prompt

    @property
    def tool_specs(self) -> list[dict[str, Any]]:
        """The tools sent to the model. read_skill only when the researcher has skills: offered with none, a
        model called it with the example name from its description. view_figure only to a model that sees
        images: offered to one that does not, it was called and refused (the tool still refuses if called).
        query_experiments not in a tuning run, whose numbers must not depend on the researcher's earlier
        experiments."""
        hidden = {"read_skill"} if not self.tools.skills else set()
        if not self.tools.sees_images:
            hidden.add("view_figure")
        if not self.task.session.reads_index:
            hidden.add("query_experiments")
        return [t for t in TOOLS if t["name"] not in hidden]

    # ----- the loop -----

    def run(self, question: str, preface: str = "") -> tuple[str, str]:
        """Run the loop. `preface` is harness text added after the question, e.g. the local library's papers."""
        self.question = question
        system = system_prompt() + (f"\n{self.skills_text}\n" if self.skills_text else "")
        first = "\n\n".join(p for p in (question, preface, limits_note(self.task.budget)) if p)
        messages: list[dict[str, Any]] = [{"role": "user", "content": first}]
        self.history.start_window("The task starts.")
        self.history.user_text(first)
        next_input = self._estimate(system, messages)
        while True:
            if next_input > self.limits.soft_limit:
                messages = self._compress(messages, next_input)
                next_input = self._estimate(system, messages)
            if next_input > self.limits.max_input_tokens:
                raise LimitReached("context", f"about {next_input} input tokens exceed {self.limits.max_input_tokens}")
            turn = self._call_model(system, messages, self.tool_specs, self.limits.max_output_tokens)
            actual_input = sum(turn.usage.get(k, 0) for k in ("input_tokens", "cache_read_input_tokens",
                                                               "cache_creation_input_tokens"))  # fmt: skip
            self.task.trace.event(
                "model_call",
                call=self.task.budget.llm_calls,
                window=self.history.window,
                model=turn.model,
                stop_reason=turn.stop_reason,
                usage=turn.usage,
                estimated_input_tokens=next_input,
                latency_seconds=turn.latency_seconds,
                request_id=turn.request_id,
                thinking=turn.thinking(),
                text=turn.text(),
                tool_uses=[{"name": t["name"], "input": t["input"]} for t in turn.tool_uses()],
            )
            messages.append({"role": "assistant", "content": turn.content})
            self.history.assistant(turn.content)
            # A turn that arrives after the limit, even a final answer, does not end the task normally.
            self.task.budget.check_time()
            if actual_input > self.limits.max_input_tokens:
                raise LimitReached("context", f"{actual_input} input tokens exceed {self.limits.max_input_tokens}")

            if turn.stop_reason == "refusal":
                raise EndTask(FAILED, "the model declined the request (refusal)")
            if turn.stop_reason == "max_tokens":
                raise EndTask(FAILED, "the model response hit max_tokens")
            if turn.stop_reason == "pause_turn":
                continue
            tool_uses = turn.tool_uses()
            if not tool_uses:
                self.task.summary = turn.text() or None
                if self.task.executions:
                    return self.task.status()
                return NOT_EXECUTED, "the agent ended without running a plan"

            results = [self._call_tool(tool_use) for tool_use in tool_uses]
            messages.append({"role": "user", "content": results})
            if actual_input:
                output = turn.usage.get("output_tokens") or estimate_tokens(turn.content)
                next_input = actual_input + output + estimate_tokens(results)
            else:
                next_input = self._estimate(system, messages)

    def _call_model(
        self, system: str, messages: list[dict[str, Any]], tools: list[dict[str, Any]], max_tokens: int
    ) -> ModelTurn:
        """Make one counted model call that may use at most the task's remaining active time."""
        budget = self.task.budget
        budget.check_time()
        budget.count_llm_call()

        def report_retry(reason: str, retry: int, delay: float) -> None:
            self.task.trace.event("model_retry", call=budget.llm_calls, reason=reason, retry=retry,
                                  max_retries=MAX_RETRIES, delay_seconds=delay)

        self.task.trace.event("model_call_started", call=budget.llm_calls, window=self.history.window,
                              connect_timeout_seconds=min(CONNECT_TIMEOUT_SECONDS, budget.remaining_seconds),
                              purpose="agent" if tools else "summary")  # fmt: skip
        try:
            return self.model.create(system, messages, tools, max_tokens=max_tokens,
                                     timeout_seconds=budget.remaining_seconds, on_retry=report_retry)  # fmt: skip
        except ModelDeadlineExceeded as e:
            raise LimitReached("time", f"{e} (call {budget.llm_calls})") from e

    def _estimate(self, system: str, messages: list[dict[str, Any]]) -> int:
        return estimate_tokens(system) + estimate_tokens(self.tool_specs) + estimate_tokens(messages)

    def _call_tool(self, tool_use: dict[str, Any]) -> dict[str, Any]:
        name, args = tool_use["name"], tool_use.get("input") or {}
        self.task.trace.event("tool_started", name=name)
        handler = HANDLERS.get(name)
        started = time.monotonic()
        try:
            if handler is None:
                raise ToolError(f"unknown tool {name!r}")
            output, is_error = handler(self.tools, args), False
        except ToolError as e:
            output, is_error = str(e), True
        images = output.images if isinstance(output, ToolOutput) else []
        full = output.text if isinstance(output, ToolOutput) else output
        record = full + "".join(f"\n[image shown to the model: task/{rel}]" for rel, _ in images)
        first, last = self.history.tool_result(tool_use["id"], name, record, is_error)
        where = f"task/history.md lines {first}-{last}"
        text = cap_text(full, self.limits.tool_result_max_tokens, where)
        kept = text if name in READING_TOOLS and not is_error else record[:TRACE_RESULT_CHARS]
        self.task.trace.event("tool_call", tool=name, input=args, is_error=is_error, result=kept,
                              result_chars=len(full), cut=text != full, images=[rel for rel, _ in images],
                              duration_seconds=round(time.monotonic() - started, 3))  # fmt: skip
        content: str | list[dict[str, Any]] = text
        if images:
            content = [{"type": "text", "text": text}] + [
                {"type": "image", "source": {"type": "base64", "media_type": media_type(data),
                                             "data": base64.b64encode(data).decode("ascii")}}
                for _, data in images
            ]  # fmt: skip
        return {"type": "tool_result", "tool_use_id": tool_use["id"], "content": content, "is_error": is_error}

    def _compress(self, messages: list[dict[str, Any]], estimated: int) -> list[dict[str, Any]]:
        """Summarize the window and start a new one (docs/development-plan.md, M2.5)."""
        budget = self.limits.hard_limit - self.limits.compact_max_tokens - estimate_tokens(_prompt("compact.md"))
        transcript = render_transcript(messages)
        if estimate_tokens(transcript) > budget:
            keep = budget * 3 - 200
            transcript = f"[the start of this window is cut; it is in task/history.md]\n\n{transcript[-keep:]}"
        turn = self._call_model(
            _prompt("compact.md"),
            [{"role": "user", "content": f"Summarize this context window.\n\n{transcript}"}],
            [],
            self.limits.compact_max_tokens,
        )
        if turn.stop_reason == "refusal":
            raise EndTask(FAILED, "the model declined to summarize the context window (refusal)")
        summary = turn.text() or "(the summary call returned no text; read task/history.md for earlier details)"
        old_window = self.history.window
        message = new_window_message(
            self.question, task_state(self.task, self.tools.clarifications, self.tools.library), summary, latest_tool_results(messages)
        )
        self.task.trace.event("compaction", call=self.task.budget.llm_calls, from_window=old_window, model=turn.model,
                              estimated_input_tokens=estimated, usage=turn.usage, summary=summary)  # fmt: skip
        self.task.budget.check_time()
        self.history.start_window(f"Started after window {old_window} reached the soft limit "
                                  f"(about {estimated} input tokens).")  # fmt: skip
        self.history.user_text(message, label="user (new window, written by the harness)")
        return [{"role": "user", "content": message}]


def run_agent_task(
    question: str,
    model: ModelClient,
    runner: Runner,
    ask: AskFn,
    review: DecideFn,
    runs_root: Path = Path("runs"),
    budget: Budget | None = None,
    redact: Callable[[str], str] | None = None,
    limits: ContextLimits | None = None,
    literature: Literature | None = None,
    on_start: Callable[[Task], None] | None = None,
    on_event: Callable[[dict[str, Any]], None] | None = None,
    preface: str = "",
    previous_tasks: dict[str, PreviousTask] | None = None,
    session: SessionFolder | None = None,
    library_dir: Path | None = None,
    skills_dir: Path | None = None,
    pinned_skills: Sequence[str] = (),
    folder_name: str | None = None,
) -> TaskResult:
    """Run one agent task.

    PDFs under `library_dir`, the researcher's local library, are listed for the agent and parsed only when it
    reads one. In a chat session, `preface` is the harness's account of the earlier tasks, added to the first
    message, and `previous_tasks` are those tasks, which the agent may read. `session` is the session folder the
    task belongs to (a task without one gets its own); `folder_name` keeps the task, whatever happens, in that
    folder (a tuning task). Skills under
    `skills_dir` are listed in the system prompt for the agent to read; `pinned_skills` go in whole.
    """
    previous_tasks = previous_tasks or {}
    limits = limits or ContextLimits()
    task = Task(runner, runs_root, budget, redact=redact, on_event=on_event, session=session,
                folder_name=folder_name, mode="agent", question=question, model=model.name,
                effort=getattr(model, "effort", None),
                prompts=prompt_hashes(), custom_prompts={n: str(p) for n, p in custom_prompts().items()},
                context_limits=limits.__dict__,
                literature_services=literature.services if literature else [],
                session_id=session.session_id if session else None,
                previous_tasks=list(previous_tasks), local_library=str(library_dir) if library_dir else None)  # fmt: skip
    if on_start:
        on_start(task)
    status, stop_reason = FAILED, "unknown"
    agent: Agent | None = None
    try:  # from here on, any failure still ends in task.close(): the task gets a report and a reason
        agent = Agent(task, model, ask, review, limits)
        agent.tools.previous_tasks = dict(previous_tasks)
        agent.tools.sees_images = getattr(model, "sees_images", True)
        agent.tools.skills = load_skills(skills_dir)
        unknown = [name for name in pinned_skills if name not in agent.tools.skills]
        if unknown:
            raise SkillError(f"no skill named {', '.join(unknown)} in {skills_dir}")
        for name in pinned_skills:
            record_skill(task.manifest, agent.tools.skills[name], "pinned")
        agent.skills_text = skills_prompt(agent.tools.skills, list(pinned_skills))
        if agent.tools.skills:
            task.trace.event("skills_listed", available=sorted(agent.tools.skills), pinned=list(pinned_skills))
        try:
            runner.image_info(PARSER_IMAGE)
            convert = task.convert_pdf
        except RunnerError:
            convert = None  # without the parser image, PDFs cannot be read; arXiv HTML still can
        shelf = library_pdfs(library_dir) if library_dir else []
        if len(shelf) > LIBRARY_WARN_PAPERS:
            task.trace.event("library_large", library=str(library_dir), papers=len(shelf),
                             threshold=LIBRARY_WARN_PAPERS)  # fmt: skip
        if literature is not None or shelf:
            library = Library(None, literature, convert, library_dir=library_dir,
                              notify=lambda kind, fields: task.trace.event(kind, **fields),
                              memory=task.memory_files, temp_dir=task.temp / "papers")  # fmt: skip
            agent.tools.library = task.library = library
            task.on_keep.append(library.attach)
        parts = [_shelve_papers(agent.tools.library, shelf, library_dir, task) if shelf else "", preface]
        status, stop_reason = agent.run(question, "\n\n".join(p for p in parts if p))
    except EndTask as e:
        status, stop_reason = e.status, e.reason
        if task.executions and status != STOPPED:
            status, progress = task.status()
            stop_reason = f"{progress}; afterwards: {e.reason}"
    except LimitReached as e:
        task.trace.event("limit_reached", limit=e.limit, detail=str(e))
        status, stop_reason = STOPPED, str(e)
    except KeyboardInterrupt:
        status, stop_reason = FAILED, "interrupted by researcher"
        raise
    except Exception as e:  # noqa: BLE001 - the report must still be written
        status, stop_reason = FAILED, f"{type(e).__name__}: {e}"
        task.trace.event("error", error=stop_reason)
        if task.executions:
            status, progress = task.status()
            stop_reason = f"{progress}; {stop_reason}"
    finally:
        if agent:
            task.manifest["context_windows"] = agent.history.window
        result = task.close(status, stop_reason)
    return result


LIBRARY_WARN_PAPERS = 100  # above this, the terminal suggests tidying the local library


def _shelve_papers(library: Library | None, pdfs: Sequence[Path], library_dir: Path | None, task: Task) -> str:
    """List the local library for the agent; nothing is parsed until it reads a paper."""
    assert library is not None and library_dir is not None
    lines = [(f"The researcher keeps these papers as PDFs in a local library ({library_dir}/). They are not parsed "
              "yet: open one with read_paper when you need it (the first parse takes 1 to 6 minutes, outside the "
              "time limit). A paper the researcher names in the request is the one they care about most: read it "
              "first. Before searching online, check this list; if a paper you need is here, read it instead of "
              "searching for it. Once read, it can be cited like papers found by search_papers.")]  # fmt: skip
    index = {entry["path"]: entry for entry in sync_index(library_dir).values()}
    for path in pdfs:
        relative = path.relative_to(library_dir).as_posix()
        label = f"{library_dir.name}/{relative}"
        paper = library.shelve(path, label, task.cached_pdf_output(path), index.get(relative))
        first = paper.abstract.split(". ")[0].strip()
        title = f" ({paper.title})" if paper.title != path.stem else ""
        arxiv = f" [arXiv {paper.arxiv_id}]" if paper.arxiv_id else ""
        lines.append(f"- `{paper.id}`: {label}{title}{arxiv}" + (f". {first[:200]}" if first else ""))
    return "\n".join(lines)


__all__ = ["TOOLS", "Agent", "run_agent_task"]
