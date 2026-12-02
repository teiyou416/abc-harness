"""Context window management (docs/development-plan.md, M2.5).

The agent's input is the system prompt (SOUL.md + rules.md), the tools, and
the current window's messages. Before every model call the harness estimates
the next input. Past the soft limit it compresses: the model summarizes the
window, and a new window starts from the original question, a task-state block
the harness writes from its own records, that summary, and the latest tool
results. The task transcript keeps every message verbatim across windows; it is
held in memory and read back by the agent as `task/history.md`.

Numbers that matter (plan versions, decisions, measurements) never pass
through the summary; they come from the task-state block, which is generated
from the harness's records.
"""

from __future__ import annotations

import base64
import json
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from abc_harness.literature.figures import image_tokens

if TYPE_CHECKING:
    from abc_harness.execution.limits import Budget
    from abc_harness.execution.task import Task
    from abc_harness.literature.library import Library

# A deliberately pessimistic ratio: real text averages closer to 4 characters
# per token, so estimates err towards compressing early, never late.
CHARS_PER_TOKEN = 3


@dataclass(frozen=True)
class ContextLimits:
    # Raised from 106,496: at that size a BlockSim code task compressed four times, and after each compression
    # the agent reread history.md, filling the new window again. Every supported model has a context window of
    # about one million tokens; 272,000 also keeps a full input under GPT-6.2's long-context price step.
    soft_limit: int = 200_000
    # The hard limit leaves room for one full reply (thinking shares the output cap) above the soft limit.
    hard_limit: int = 272_000
    max_output_tokens: int = 65_536
    # The summary call's reply cap, thinking included; compact.md keeps the summary itself to 2,500 words.
    compact_max_tokens: int = 32_768
    tool_result_max_tokens: int = 8_192

    @property
    def max_input_tokens(self) -> int:
        """Input must leave room for a full reply inside the hard limit."""
        return self.hard_limit - self.max_output_tokens


def estimate_tokens(value: Any) -> int:
    """Text at CHARS_PER_TOKEN; an image block by its pixel size, not by the length of its base64 data."""
    if isinstance(value, str):
        return len(value) // CHARS_PER_TOKEN + 1
    images: list[int] = []

    def without_images(v: Any) -> Any:
        if isinstance(v, dict):
            if v.get("type") == "image" and isinstance(v.get("source"), dict):
                images.append(image_tokens(base64.b64decode(v["source"].get("data", ""))))
                return {"type": "image"}
            # A reasoning item's encrypted content (agent/openai_model.py) is not text the model reads as such.
            return {k: without_images(x) for k, x in v.items() if k != "encrypted_content"}
        if isinstance(v, list):
            return [without_images(x) for x in v]
        return v

    text = json.dumps(without_images(value), ensure_ascii=False, default=str)
    return len(text) // CHARS_PER_TOKEN + 1 + sum(images)


def content_text(content: Any) -> str:
    """The text of a message or tool result content, with images replaced by a placeholder."""
    if isinstance(content, str):
        return content
    parts = []
    for block in content or []:
        if block.get("type") == "text":
            parts.append(block.get("text", ""))
        elif block.get("type") == "image":
            parts.append("[image; viewed earlier, not repeated here]")
    return "\n".join(parts)


def cap_text(text: str, max_tokens: int, where: str) -> str:
    """Cut text to roughly max_tokens and say where the full text is."""
    max_chars = max_tokens * CHARS_PER_TOKEN
    if len(text) <= max_chars:
        return text
    note = f"\n[cut: showing the first {{shown}} of {len(text)} characters; the full text is in {where}]"
    shown = max_chars - len(note) - 10
    return text[:shown] + note.format(shown=shown)


INDEX_FILE = "history-index.md"
KEY_ARGS = ("path", "paper", "command", "plan_version", "query", "pattern", "simulator", "name", "skill", "question")


HISTORY_FILE = "history.md"


class History:
    """The task transcript, in memory: every message of every window, with full tool results, read back as
    `task/history.md`; and its index, `task/history-index.md`, one line per entry: its line range, window, and for a
    tool result the tool, one key argument, length and error. The agent reads the index to find an earlier
    passage, then only those lines. Neither is saved: the trace records the same calls."""

    def __init__(self, task_id: str) -> None:
        self.window = 0
        self.lines = 0
        self.calls: dict[str, tuple[str, Any]] = {}  # tool_use id -> (tool, input), until its result is written
        self._text: list[str] = []
        self._index: list[str] = [f"# Index of history.md (task {task_id}): line range, window, entry\n\n"]
        self._append(f"# Transcript of task {task_id}\n")

    def text(self) -> str:
        return "".join(self._text)

    def index_text(self) -> str:
        return "".join(self._index)

    def start_window(self, reason: str) -> None:
        self.window += 1
        self._append(f"\n## Window {self.window}\n\n_{reason}_\n", f"window {self.window} starts: {reason}")

    def user_text(self, text: str, label: str = "user") -> None:
        self._append(f"\n### {label}\n\n{text}\n", label)

    def assistant(self, content: list[dict[str, Any]]) -> None:
        parts = ["\n### assistant\n"]
        tools = []
        for block in content:
            if block.get("type") == "thinking" and block.get("thinking"):
                parts.append("\n> _thinking (summary):_ " + block["thinking"].strip().replace("\n", "\n> ") + "\n")
            elif block.get("type") == "text" and block.get("text"):
                parts.append(f"\n{block['text']}\n")
            elif block.get("type") == "tool_use":
                args = json.dumps(block.get("input"), ensure_ascii=False, indent=2)
                parts.append(f"\n**tool_use** `{block['name']}` (id `{block['id']}`)\n\n```json\n{args}\n```\n")
                self.calls[block["id"]] = (block["name"], block.get("input"))
                tools.append(block["name"])
        self._append("".join(parts), "assistant" + (f": calls {', '.join(tools)}" if tools else ""))

    def tool_result(self, tool_use_id: str, name: str, full_text: str, is_error: bool) -> tuple[int, int]:
        """Write a tool's full result; returns its line range in history.md."""
        label = "error" if is_error else "result"
        _, args = self.calls.pop(tool_use_id, (name, None))
        key = _key_argument(args)
        size = full_text.count("\n") + 1
        entry = f"{name}{f' {key}' if key else ''} ({'error, ' if is_error else ''}{size} lines)"
        return self._append(f"\n### tool {label}: `{name}` (id `{tool_use_id}`)\n\n```text\n{full_text}\n```\n", entry)

    def _append(self, text: str, entry: str | None = None) -> tuple[int, int]:
        """Append `text`; returns the line range of its content (after its leading blank lines)."""
        start = self.lines + 1 + len(text) - len(text.lstrip("\n"))
        self.lines += text.count("\n")
        self._text.append(text)
        if entry is not None:
            self._index.append(f"L{start}-L{self.lines}  w{self.window}  {entry}\n")
        return start, self.lines


def _key_argument(args: Any) -> str:
    """The one argument that says what a tool call was about, on one line, at most 80 characters."""
    if not isinstance(args, dict):
        return ""
    for name in KEY_ARGS:
        value = args.get(name)
        if isinstance(value, str) and value.strip():
            text = " ".join(value.split())
            return text if len(text) <= 80 else text[:79] + "…"
    return ""


def render_transcript(messages: list[dict[str, Any]]) -> str:
    """Plain-text form of a window for the summary call. Thinking blocks are left out."""
    lines = []
    for message in messages:
        content = message["content"]
        if isinstance(content, str):
            lines.append(f"[{message['role']}]\n{content}")
            continue
        for block in content:
            kind = block.get("type")
            if kind == "text" and block.get("text"):
                lines.append(f"[{message['role']}]\n{block['text']}")
            elif kind == "tool_use":
                lines.append(f"[tool call] {block['name']} {json.dumps(block.get('input'), ensure_ascii=False)}")
            elif kind == "tool_result":
                flag = " (error)" if block.get("is_error") else ""
                lines.append(f"[tool result{flag}]\n{content_text(block.get('content'))}")
    return "\n\n".join(lines)


def limits_note(budget: Budget) -> str:
    """The task's limits and how much of them is used, so the agent can size its plan. The limits themselves are
    set on the command line; this is the only place the agent learns them."""
    return ("## Limits of this task\n\n"
            f"- Active runtime: {budget.time_limit_seconds / 60:.0f} minutes, {budget.active_seconds / 60:.0f} used so far "
            "(waiting for the researcher and parsing PDFs do not count).\n"
            f"- Model calls: {budget.llm_call_limit}, {budget.llm_calls} used so far.\n\n"
            "Plan the work, including every simulation run, to finish well inside both.")  # fmt: skip


def task_state(task: Task, clarifications: list[tuple[str, str]], library: Library | None = None) -> str:
    """The facts the next window must have exactly, written from the harness's own records."""
    lines = ["## Task state (written by the harness from its records; trust this over the summary)", ""]
    if task.plans:
        lines.append("Plan versions proposed:")
        for version, plan in task.plans.items():
            configs = ", ".join(c["name"] for c in plan.data["configurations"])
            lines.append(f"- `{version}`: {plan.data['title']} (configurations: {configs}; seeds: {plan.data['seeds']})")
    else:
        lines.append("No plan has been proposed yet.")
    decisions = task.decisions
    if decisions:
        lines += ["", "Researcher decisions, oldest first:"]
        lines += [f"- {d.decision} `{d.plan_version}`" + (f": {d.comment}" if d.comment else "") for d in decisions]
    if clarifications:
        lines += ["", "Clarification questions and the researcher's answers:"]
        lines += [f"- Q: {q}\n  A: {a}" for q, a in clarifications]
    if library is not None and library.papers:
        lines += ["", "Papers found by search_papers or listed from the local library (only these can be cited, once read or found):"]
        for paper in library.papers.values():
            text = f"; full text in task/{library.full_texts[paper.id]}" if paper.id in library.full_texts else ""
            lines.append(f"- `{paper.id}`: {paper.title} ({paper.year}){text}")
            for label, saved in library.viewed.get(paper.id, {}).items():
                lines.append(f"  - viewed {label} (task/{saved[0]}); view it again to read new values")
    skills = getattr(task, "manifest", {}).get("skills") or []
    if skills:
        lines += ["", ("The researcher's skills this task uses (pinned ones are in the system prompt; read the "
                       "others again with read_skill before relying on them):")]  # fmt: skip
        lines += [f"- `{s['name']}` ({s['how']})" for s in skills]
    if task.executed is not None:
        from abc_harness.tools.run_plan import run_summary

        status, reason = task.status()
        for execution in task.executions:
            summary = run_summary(task, execution.plan, status, reason)
            lines += ["", f"Executed plan `{execution.plan.version}` (runs not yet run are listed). Results:",
                      "```json", json.dumps(summary["configurations"], ensure_ascii=False, indent=2), "```"]  # fmt: skip
    else:
        lines += ["", "No plan has been executed yet."]
    from abc_harness.execution.figures import load_index

    drawn = load_index(task.folder) if task.folder is not None else {}
    if drawn:
        lines += ["", "Figures drawn with make_figure (redraw one by reusing its name):"]
        lines += [f"- `{name}`: task/{f['png']}, script task/{f['script']}" for name, f in drawn.items()]
    lines += ["", limits_note(task.budget)]
    return "\n".join(lines)


def latest_tool_results(messages: list[dict[str, Any]]) -> str:
    """The tool results the agent has not reacted to yet, as text for the new window."""
    if not messages or messages[-1]["role"] != "user" or isinstance(messages[-1]["content"], str):
        return ""
    calls = {}
    if len(messages) >= 2 and messages[-2]["role"] == "assistant":
        calls = {b["id"]: b for b in messages[-2]["content"] if b.get("type") == "tool_use"}
    parts = []
    for block in messages[-1]["content"]:
        if block.get("type") != "tool_result":
            continue
        call = calls.get(block["tool_use_id"], {})
        args = json.dumps(call.get("input"), ensure_ascii=False)
        flag = " (error)" if block.get("is_error") else ""
        parts.append(f"### `{call.get('name', '?')}` {args}{flag}\n\n{content_text(block.get('content'))}")
    return "\n\n".join(parts)


def new_window_message(question: str, state: str, summary: str, latest: str) -> str:
    sections = [
        (
            "This context window continues an earlier one that reached the context limit. "
            "The task-state block and the summary below are enough to continue. The task transcript, with every earlier message, is in "
            "`task/history.md`; do not reread it from the top. When you need one earlier passage verbatim, find its "
            "line range in `task/history-index.md` and read only those lines."
        ),
        f"## Original question\n\n{question}",
        state,
        f"## Summary of the earlier window (written by the model)\n\n{summary}",
    ]
    if latest:
        sections.append(f"## Latest tool results, which you have not acted on yet\n\n{latest}")
    sections.append("Continue the task from here.")
    return "\n\n".join(sections)
