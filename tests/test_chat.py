"""Chat sessions: one task per request, the harness-written memory of earlier tasks, and the REPL."""

from __future__ import annotations

import json
import re

import pytest
from doubles.fake_runner import FakeRunner
from doubles.scripted_model import (
    ScriptedModel,
    last_tool_result,
    run_last_proposed,
    text_turn,
    tool_turn,
    write_metrics,
)
from test_literature import blocksim_plan

from abc_harness.agent.session import ChatSession
from abc_harness.interfaces.common.events import Spend
from abc_harness.interfaces.terminal.chat import HELP, ModelControl, _echo, run_chat


class Inputs:
    """Answers prompts in order; raises what a test puts in the list (EOFError, KeyboardInterrupt)."""

    def __init__(self, *lines):
        self.lines = list(lines)
        self.prompts = []

    def __call__(self, prompt):
        self.prompts.append(prompt)
        item = self.lines.pop(0) if self.lines else EOFError()
        if isinstance(item, BaseException):
            raise item
        return item


def experiment(answer="The 60 s delay raised the stale rate."):
    return [tool_turn("propose_plan", blocksim_plan()), write_metrics("blocksim"), run_last_proposed, text_turn(answer)]


def chat(tmp_path, model, inputs, runner=None, show_answers=True, keep_replies=False):
    runner = runner or FakeRunner()
    out = []
    sessions = []

    def new_session():
        sessions.append(ChatSession(tmp_path / "runs", keep_replies=keep_replies))
        return sessions[-1]

    def review(plan):
        return inputs("Approve? "), ""

    def turn(session, text):
        return session.run_turn(text, model, runner, lambda q: inputs(f"Q: {q} "), review)

    status = run_chat(new_session, turn, inputs, out.append, show_answers=show_answers)
    return status, out, sessions


def first_message(model, call):
    return model.calls[call][0]["content"]


def earlier_task_id(messages):
    return re.search(r"### Task 1: `([^`]+)`", messages[0]["content"]).group(1)


def test_replies_leave_only_their_answer_unless_kept(tmp_path):
    seen = []

    def run(*lines, keep_replies=False):
        model = ScriptedModel([text_turn("A plain answer.")])
        _, out, (session,) = chat(tmp_path / str(len(seen)), model, Inputs(*lines), keep_replies=keep_replies)
        reply = session.turns[0]
        text = (session.dir / "session.md").read_text()
        seen.append((reply.folder is not None and reply.folder.is_dir(), "A plain answer." in text, out, session))

    run("What is selfish mining?", "/quit")
    run("/keep", "What is selfish mining?", "/quit")
    run("What is selfish mining?", "/quit", keep_replies=True)
    assert [s[:2] for s in seen] == [(False, True), (True, True), (True, True)]
    assert any("a reply's record is kept" in line for line in seen[1][2])
    # Without a kept task, the session folder holds only session.md and the trace, named by the first question.
    session = seen[0][3]
    assert sorted(p.name for p in session.dir.iterdir()) == ["session.md", "trace.jsonl"]
    assert session.dir.name.endswith("-what-is-selfish-mining")
    assert seen[2][3].turns[0].folder.parent.name == "replies"


def test_each_request_is_a_task_and_the_next_one_remembers_it(tmp_path):
    model = ScriptedModel([*experiment(), tool_turn("read_file", {"path": "x"}), text_turn("Base was lower.")])
    inputs = Inputs("Does delay raise the stale rate?", "approve", "/dev on", "Which configuration was lower?", "/quit")
    status, out, (session,) = chat(tmp_path, model, inputs, keep_replies=True)
    assert status == 0
    assert [t.status for t in session.turns] == ["completed", "not_executed"]
    first, second = session.turns
    # A task that ran a plan gets a numbered folder in the session folder; a kept reply goes under replies/.
    assert first.folder == session.dir / "01-delay-and-stale-rate" and not first.is_reply
    assert second.folder == session.dir / "replies" / second.task_id and second.is_reply
    assert (second.folder / "report.md").exists() and (session.dir / "trace.jsonl").exists()
    assert session.dir.name.endswith("-delay-and-stale-rate")

    memory = first_message(model, 4)
    assert memory.startswith("Which configuration was lower?")
    assert f"### Task 1: `{first.task_id}` (completed" in memory
    assert "Researcher asked: Does delay raise the stale rate?" in memory
    assert "Plan run: Delay and stale rate (blocksim; configurations base, slow" in memory
    assert "- base: stale_rate 0.2000 ± 0.0000 (n=2)" in memory
    assert "Your final answer then: The 60 s delay raised the stale rate." in memory
    assert "find a paper again with search_papers" in memory
    assert "To read a paper an earlier task read, call read_paper with its id again" in memory

    manifest = json.loads((second.folder / "record" / "manifest.json").read_text())
    assert manifest["session_id"] == session.session_id and manifest["previous_tasks"] == [first.task_id]
    text = (session.dir / "session.md").read_text()
    assert text.index(f"Task `{first.task_id}`") < text.index(f"Task `{second.task_id}`")
    assert "[01-delay-and-stale-rate/report.md](01-delay-and-stale-rate/report.md)" in text
    assert "**Answer**\n\nBase was lower." in text
    index = (tmp_path / "runs" / "README.md").read_text()
    assert f"[{session.dir.name}]({session.dir.name}/session.md)" in index and "| 2 | 1 |" in index
    assert "The 60 s delay raised the stale rate." in [line.strip() for line in out]
    # Developer mode is off for the first task: only where its report is; /dev on adds the second's statistics.
    dev_on = out.index(next(line for line in out if line.startswith("Developer mode is on")))
    assert any(line.startswith("Report: ") and line.endswith("/01-delay-and-stale-rate/report.md") for line in out[:dev_on])
    assert not any("Run statistics" in line for line in out[:dev_on])
    assert any(f"── Run statistics of task {second.task_id}" in line for line in out[dev_on:])


def test_earlier_tasks_are_readable_under_previous_and_nothing_else_is(tmp_path):
    def read(path):
        return tool_turn("read_file", {"path": path, "limit": 3})

    model = ScriptedModel([
        text_turn("First answer."),
        lambda m: read(f"previous/{earlier_task_id(m)}/report.md"),
        read("previous/20200101-000000-abcdef/report.md"),
        lambda m: read(f"previous/{earlier_task_id(m)}/../../../.env"),
        text_turn("Done."),
    ])  # fmt: skip
    chat(tmp_path, model, Inputs("hello", "what did you say?", "/quit"))
    assert "# Task without an executed plan" in model.calls[2][-1]["content"][0]["content"]
    assert "earlier tasks of this chat session" in model.calls[3][-1]["content"][0]["content"]
    assert "is outside previous/" in model.calls[4][-1]["content"][0]["content"]


def test_only_the_latest_tasks_are_shown_in_full(tmp_path):
    session = ChatSession(tmp_path / "runs")
    model = ScriptedModel([text_turn(f"answer {i}") for i in range(7)])
    for i in range(7):
        session.run_turn(f"question {i}", model, FakeRunner(), lambda q: "", lambda p: ("approve", ""))
    memory = session.preface()
    assert "Older tasks:" in memory and "- Task 1 `" in memory and "question 0" in memory
    assert memory.count("### Task") == 5 and "### Task 7:" in memory


def test_slash_commands(tmp_path):
    model = ScriptedModel([text_turn("Hi.")])
    inputs = Inputs("/help", "/tasks", "/paper x.pdf", "/bogus", "hello", "/tasks", "/new", "/tasks", "/exit")
    status, out, sessions = chat(tmp_path, model, inputs)
    assert status == 0 and len(sessions) == 2
    joined = "\n".join(out)
    assert HELP in out and "No task yet in this chat session." in out and "/paper" not in HELP
    assert "unknown command /paper" in joined and "unknown command /bogus" in joined  # papers come from the library
    assert "1. " in joined and "reply (no run)  scripted-model  hello" in joined
    assert sessions[1].turns == []


def test_ctrl_c_during_a_task_stops_it_and_the_chat_continues(tmp_path):
    def press_ctrl_c(run_id, workdir):
        if run_id == "slow__seed-1":
            raise KeyboardInterrupt

    runner = FakeRunner(inspect=press_ctrl_c)
    model = ScriptedModel([*experiment()[:3], text_turn("Still here.")])
    inputs = Inputs("Run it.", "approve", "Are you there?", "/quit")
    status, out, (session,) = chat(tmp_path, model, inputs, runner=runner)
    assert status == 0
    interrupted, after = session.turns
    assert interrupted.status == "failed" and "interrupted" in interrupted.stop_reason
    assert (interrupted.folder / "report.md").exists() and runner.cleanups == [interrupted.task_id]
    assert any("Stopped the task" in line for line in out)
    assert after.status == "not_executed" and f"`{interrupted.task_id}` (failed" in model.calls[-1][0]["content"]


@pytest.mark.parametrize("leave", [EOFError(), KeyboardInterrupt()])
def test_ctrl_d_or_ctrl_c_at_the_prompt_leaves(tmp_path, leave):
    status, out, _ = chat(tmp_path, ScriptedModel([]), Inputs("", leave))
    assert status == 0 and out[-1] == "Bye."


def test_plan_review_and_questions_use_the_chat_input(tmp_path):
    model = ScriptedModel([
        tool_turn("ask_researcher", {"question": "Which delay?"}),
        lambda messages: text_turn(f"You said {last_tool_result(messages)['content']}"),
    ])  # fmt: skip
    inputs = Inputs("Plan something.", "60 seconds", "/quit")
    _, out, _ = chat(tmp_path, model, inputs)
    assert "Q: Which delay? " in inputs.prompts
    assert any("60 seconds" in line for line in out)


def test_with_live_output_the_answer_is_printed_once(tmp_path):
    from abc_harness.interfaces.terminal.console import Console

    out = []
    model = ScriptedModel([tool_turn("describe_simulator", {"simulator": "blocksim"}, text="Checking."),
                           text_turn("BlockSim and SimBlock.")])  # fmt: skip

    def turn(session, text):
        return session.run_turn(text, model, FakeRunner(), lambda q: "", lambda p: ("approve", ""),
                                on_event=Console(out.append, color=False))  # fmt: skip

    run_chat(lambda: ChatSession(tmp_path / "runs"), turn, Inputs("Which simulators?", "/quit"), out.append)
    assert [line.strip() for line in out].count("BlockSim and SimBlock.") == 1
    assert all("Checking." not in line for line in out)  # text before a tool call stays in the trace


def test_model_command_shows_and_switches_the_model_for_following_tasks(tmp_path):
    current = {"name": "claude-opus-5-5"}

    def switch(name):
        if name == "deepseek-flash":
            return "deepseek-flash needs DEEPSEEK_API_KEY in .env"
        current["name"] = name
        return None

    listed = ["claude-opus-5-5", "deepseek-v4-pro", "deepseek-flash (needs DEEPSEEK_API_KEY in .env)"]
    models = ModelControl(lambda: current["name"], switch, lambda: listed)
    model = ScriptedModel([text_turn("Hi.")])
    used = []

    def turn(session, text):
        model.name = current["name"]
        used.append(model.name)
        return session.run_turn(text, model, FakeRunner(), lambda q: "", lambda p: ("approve", ""))

    out = []
    inputs = Inputs("/model", "/model deepseek-flash", "/model deepseek-v4-pro", "hello", "/tasks", "/quit")
    run_chat(lambda: ChatSession(tmp_path / "runs"), turn, inputs, out.append, models=models)
    joined = "\n".join(out)
    assert "Model: claude-opus-5-5\nModels:\n  claude-opus-5-5\n  deepseek-v4-pro\n  deepseek-flash (needs" in joined
    assert "! deepseek-flash needs DEEPSEEK_API_KEY in .env" in joined
    assert "The following tasks use deepseek-v4-pro. It cannot see images" in joined
    assert used == ["deepseek-v4-pro"] and "reply (no run)  deepseek-v4-pro  hello" in joined


def test_effort_command_sets_the_effort_for_following_tasks_and_records_it(tmp_path):
    current = {"name": "claude-opus-5-5", "effort": "high"}

    def set_effort(level):
        current["effort"] = level

    models = ModelControl(lambda: current["name"], lambda _n: None, lambda: [current["name"]],
                          effort=lambda: current["effort"], set_effort=set_effort)  # fmt: skip
    model = ScriptedModel([text_turn("Hi.")])

    def turn(session, text):
        model.effort = current["effort"]
        return session.run_turn(text, model, FakeRunner(), lambda q: "", lambda p: ("approve", ""))

    out = []
    inputs = Inputs("/effort", "/effort extreme", "/effort LOW", "hello", "/tasks", "/quit")
    run_chat(lambda: ChatSession(tmp_path / "runs", keep_replies=True), turn, inputs, out.append, models=models)
    joined = "\n".join(out)
    assert "Effort: high\nLevels: low, medium, high, xhigh, max" in joined
    assert "! unknown effort 'extreme'" in joined
    assert "The following tasks use effort low." in joined
    assert f"{model.name} (low)  hello" in joined
    task_dir = next((tmp_path / "runs").glob("*/replies/*"))
    assert json.loads((task_dir / "record" / "manifest.json").read_text())["effort"] == "low"


def test_status_command_shows_settings_tasks_and_cost(tmp_path):
    models = ModelControl(lambda: "claude-opus-5-5", lambda _n: None, lambda: ["claude-opus-5-5"],
                          effort=lambda: "medium", set_effort=lambda _l: None)  # fmt: skip
    model = ScriptedModel([text_turn("Hi.")])

    out = []
    spend = Spend()

    def turn(session, text):
        return session.run_turn(text, model, FakeRunner(), lambda q: "", lambda p: ("approve", ""), on_event=spend)

    inputs = Inputs("/status", "hello", "/status", "/quit")
    run_chat(lambda: ChatSession(tmp_path / "runs"), turn, inputs, out.append, models=models,
             limits=lambda: (7200.0, 500), spend=spend)  # fmt: skip
    before, after = [line for line in out if line.startswith("Chat session ") and "\n" in line]
    assert "Model: claude-opus-5-5, effort medium (for the following tasks)" in before
    assert "Limits per task: 7200 s of active runtime, 500 LLM calls" in before
    assert "Tasks: none yet" in before and "Models this chat (since it started; /quit ends it): no model call yet" in before
    assert "Tasks that ran a plan: 0; replies: 1; /tasks lists both" in after
    assert "Models this chat" in after and "no model call yet" not in after
    assert "Modal this chat: an estimated JPY 0.0" in after


def test_the_chat_cost_adds_model_calls_summaries_and_modal():
    spend = Spend()
    assert spend.short() == "model JPY 0.0 · Modal JPY 0.0"
    usage = {"input_tokens": 1_000_000, "output_tokens": 0}
    spend({"event": "model_call", "model": "claude-opus-5-5", "usage": usage})
    spend({"event": "compaction", "model": "claude-opus-5-5", "usage": usage})
    spend({"event": "cloud_cost", "usd": 0.05, "total_usd": 0.05})
    spend({"event": "cloud_cost", "usd": 0.03, "total_usd": 0.08})
    spend({"event": "tool_call", "tool": "read_file"})
    from abc_harness.agent.model import price_for
    from abc_harness.execution.money import jpy, to_jpy
    once = price_for("claude-opus-5-5").cost(usage, None)
    models = jpy(to_jpy({"USD": 2 * once}))  # one total in yen, whatever each model is priced in
    assert spend.short() == f"model {models} · Modal JPY 12.7"  # $0.08 at 0.006281 USD per yen
    spend({"event": "model_call", "model": "no-such-model", "usage": usage})
    assert spend.short().startswith(f"model {models}+?")
    assert "calls to no-such-model are not included" in spend.lines()[0]


def test_switching_to_a_model_without_the_current_effort_moves_to_its_nearest_level(tmp_path):
    from abc_harness.agent.model import closest_effort

    assert closest_effort("qwen3.8-flash", "high") == "medium"  # medium and xhigh are as near; the lower wins
    assert closest_effort("qwen4-max", "medium") == "low" and closest_effort("qwen4-max", "max") == "xhigh"
    assert closest_effort("kimi-k3", "xhigh") == "high" and closest_effort("claude-opus-5-5", "max") == "max"

    current = {"name": "claude-opus-5-5", "effort": "high"}

    def switch(name):
        current["name"], current["effort"] = name, closest_effort(name, current["effort"])

    models = ModelControl(lambda: current["name"], switch, list, effort=lambda: current["effort"],
                          set_effort=lambda level: None)  # fmt: skip
    out = []
    run_chat(lambda: ChatSession(tmp_path / "runs"), lambda s, t: None, Inputs("/model qwen3.8-flash", "/quit"),
             out.append, models=models)  # fmt: skip
    assert "The following tasks use qwen3.8-flash. It cannot see images" in "\n".join(out)
    assert "It has no effort high, so the effort is now medium." in "\n".join(out)


def test_echo_pads_each_sent_line_to_the_terminal_width_counting_cjk_as_two(monkeypatch):
    monkeypatch.setattr("sys.stdout.isatty", lambda: True)
    monkeypatch.delenv("NO_COLOR", raising=False)
    lines = _echo("› 你好\n  ok", 10).split("\n")
    assert [re.sub(r"\033\[[0-9;]*m", "", line) for line in lines] == ["› 你好    ", "  ok      "]


def test_echo_leaves_the_line_plain_without_a_terminal(monkeypatch):
    monkeypatch.setattr("sys.stdout.isatty", lambda: False)
    assert _echo("› hi", 10) == "› hi"



def _models():
    return ModelControl(lambda: "claude-sonnet-5-5", lambda name: None,
                        lambda: ["claude-sonnet-5-5", "gpt-6.2-sol (needs OPENAI_API_KEY in .env)"],
                        effort=lambda: "high", set_effort=lambda level: None)  # fmt: skip


def test_slash_opens_the_menu_of_every_command_with_its_help_line():
    from abc_harness.interfaces.terminal.chat import COMMANDS, completions

    names = [c[0] for c in completions("/")]
    assert names == [c[0] for c in COMMANDS] and "/quit" in names
    assert completions("/mo") == [("/model", "show the model, or switch the following tasks to another one", 3)]
    for line in HELP.splitlines():
        if line.startswith("  /"):
            assert line.split()[0] in names


def test_model_and_effort_complete_their_argument():
    from abc_harness.interfaces.terminal.chat import completions

    assert completions("/model g", _models()) == [("gpt-6.2-sol", "needs OPENAI_API_KEY in .env", 1)]
    efforts = completions("/effort ", _models())
    assert ("high", "current", 0) in efforts and efforts[0][0] == "low"
    assert completions("/model claude-sonnet-5-5 x", _models()) == []


def test_answers_and_unknown_commands_get_no_menu():
    from abc_harness.interfaces.terminal.chat import completions

    assert completions("approve", _models()) == []
    assert completions("", _models()) == []
    assert completions("/tasks x", _models()) == []
    assert completions("/zzz") == []


def test_scroll_back_returns_the_screen_and_puts_the_cursor_at_the_top_of_a_bottom_box():
    from abc_harness.interfaces.terminal.chat import BOX_ROWS, _scroll_back

    assert _scroll_back(9, 30) == "\033[1;1H" + "\033M" * 9 + f"\033[{30 - BOX_ROWS + 1};1H"
    assert _scroll_back(40, 10).count("\033M") == 10 - BOX_ROWS  # never more than the screen could scroll


def test_auto_command_switches_auto_mode(tmp_path):
    auto = {"on": False}
    out = []
    run_chat(lambda: ChatSession(tmp_path / "runs"), lambda s, t: None,
             Inputs("/auto", "/auto on", "/status", "/auto maybe", "/auto off", "/quit"), out.append, auto=auto)  # fmt: skip
    assert out[1].startswith("Auto mode is off") and out[2].startswith("Auto mode is on")
    assert "Auto mode: on, plans are approved without asking you" in out[3]
    assert out[4] == "! /auto takes on or off" and out[5].startswith("Auto mode is off") and auto == {"on": False}


def test_the_live_chat_cost_and_the_task_statistics_price_the_same_trace_alike(tmp_path):
    from abc_harness.interfaces.common.events import estimated_cost

    usage = {"input_tokens": 40_000, "output_tokens": 8_000}
    events = [{"ts": "2026-11-27T10:00:00+00:00", "event": "model_call", "model": "claude-opus-5-5", "usage": usage},
              {"ts": "2026-11-27T10:01:00+00:00", "event": "compaction", "usage": usage},  # older traces: no model
              {"ts": "2026-11-27T10:02:00+00:00", "event": "model_call", "model": "claude-opus-5-5", "usage": usage}]
    trace = tmp_path / "trace.jsonl"
    trace.write_text("".join(json.dumps(e) + "\n" for e in events))
    spend = Spend()
    for e in events:
        spend(e)
    totals, priced, unknown = estimated_cost(events, "claude-opus-5-5")
    assert spend.models == pytest.approx(totals) and spend.priced == priced and spend.unpriced == unknown == set()
    assert "+?" not in spend.short()


def test_paper_menu_uses_index_titles_and_inserts_the_library_label(tmp_path):
    from abc_harness.interfaces.common.papers import paper_options
    from abc_harness.interfaces.terminal import chat

    folder = tmp_path / "papers"
    (folder / "FC").mkdir(parents=True)
    (folder / "FC" / "Draft Copy.pdf").touch()
    (folder / "Manual.PDF").touch()
    (folder / "index.json").write_text(json.dumps({
        "a" * 64: {"path": "FC/Draft Copy.pdf", "title": "Consensus Latency"},
        "b" * 64: {"path": "gone.pdf", "title": "Removed"},
    }))

    def papers():
        return paper_options(folder)

    assert len(chat.completions("Compare @", papers=papers)) == 2
    assert chat.completions("Compare @consensus lat", papers=papers) == [
        ("`papers/FC/Draft Copy.pdf`", "Consensus Latency", len("@consensus lat"))
    ]
    assert chat.completions("Contact a@manual", papers=papers) == []
    (folder / "index.json").write_text("{")
    assert chat.completions("See @manual", papers=papers) == [("`papers/Manual.PDF`", "Manual", 7)]


def test_paper_display_hides_directories_but_keeps_cursor_offsets():
    from abc_harness.interfaces.terminal.chat import _paper_line

    line = "See `papers/FC/Draft Copy.pdf` and `other/file.pdf`"
    shown, offsets = _paper_line(line, "papers")
    assert shown == "See `Draft Copy.pdf` and `other/file.pdf`"
    assert offsets[line.index("Draft")] == shown.index("Draft")
    assert offsets[-1] == len(shown)
    assert _paper_line(line, "papers", line.index("FC"))[0] == line


def test_paper_reader_shows_titles_and_sends_the_selected_path(tmp_path, monkeypatch, capsys):
    from prompt_toolkit import PromptSession
    from prompt_toolkit.document import Document

    from abc_harness.interfaces.terminal import chat

    folder = tmp_path / "papers"
    for name in ("FC", "AFT"):
        (folder / name).mkdir(parents=True)
        (folder / name / "Latency.pdf").touch()
    (folder / "Manual.pdf").touch()

    def select(self, message, **kwargs):
        choices = list(kwargs["completer"].get_completions(Document("Compare @"), None))
        assert sorted((c.display_text, c.display_meta_text) for c in choices) == [
            ("Latency", "AFT/Latency.pdf"), ("Latency", "FC/Latency.pdf"), ("Manual", ""),
        ]
        return "Compare " + next(c.text for c in choices if c.display_meta_text == "FC/Latency.pdf")

    monkeypatch.setattr(PromptSession, "prompt", select)
    read = chat.terminal_reader(tmp_path / "history", library_dir=folder)
    assert read(chat.PROMPT) == "Compare `papers/FC/Latency.pdf`"
    echoed = capsys.readouterr().out
    assert "Compare `Latency.pdf`" in echoed and "papers/FC" not in echoed


@pytest.mark.parametrize(("navigate", "paper"), [("", "A"), ("\x1b[B\x1b[B", "B")])
def test_enter_confirms_paper_before_sending_question(tmp_path, monkeypatch, navigate, paper):
    import prompt_toolkit
    from prompt_toolkit.input.defaults import create_pipe_input
    from prompt_toolkit.output import DummyOutput

    from abc_harness.interfaces.terminal import chat

    folder = tmp_path / "papers"
    folder.mkdir()
    for name in ("A.pdf", "B.pdf"):
        (folder / name).touch()

    session_type = prompt_toolkit.PromptSession
    with create_pipe_input() as keyboard:
        def session_with_keyboard(**kwargs):
            kwargs.update(input=keyboard, output=DummyOutput())
            session = session_type(**kwargs)

            def choose_when_menu_opens(app):
                state = session.default_buffer.complete_state
                if state and len(state.completions) == 2:
                    app.after_render -= choose_when_menu_opens
                    keyboard.send_text(navigate + "\rExplain this paper\r")

            session.app.after_render += choose_when_menu_opens
            return session

        monkeypatch.setattr(prompt_toolkit, "PromptSession", session_with_keyboard)
        keyboard.send_text("@")
        read = chat.terminal_reader(tmp_path / "history", library_dir=folder)
        assert read(chat.PROMPT) == f"`papers/{paper}.pdf` Explain this paper"


@pytest.mark.parametrize(("keys", "times", "expected"), [
    ("draft\x03question\r", [1.0], "question"),
    ("\x03\x03question\r", [1.0, 2.2], "question"),
    ("\x03draft\x03question\r", [1.0, 1.1], "question"),
    ("draft\x03\x03\r", [1.0, 1.1], None),
])
def test_chat_ctrl_c_clears_and_only_a_quick_repeat_exits(tmp_path, monkeypatch, keys, times, expected):
    import prompt_toolkit
    from prompt_toolkit.input.defaults import create_pipe_input
    from prompt_toolkit.output import DummyOutput

    from abc_harness.interfaces.terminal import chat

    clock = iter(times)
    monkeypatch.setattr(chat, "monotonic", lambda: next(clock))
    session_type = prompt_toolkit.PromptSession
    with create_pipe_input() as keyboard:
        def session_with_keyboard(**kwargs):
            kwargs.update(input=keyboard, output=DummyOutput())
            return session_type(**kwargs)

        monkeypatch.setattr(prompt_toolkit, "PromptSession", session_with_keyboard)
        keyboard.send_text(keys)
        read = chat.terminal_reader(tmp_path / "history")
        try:
            result = read(chat.PROMPT)
        except KeyboardInterrupt:
            result = None
        assert result == expected


def test_ctrl_c_shows_exit_hint_until_typing_resumes(tmp_path, monkeypatch):
    import prompt_toolkit
    from prompt_toolkit.input.defaults import create_pipe_input
    from prompt_toolkit.output import DummyOutput

    from abc_harness.interfaces.terminal import chat

    session_type = prompt_toolkit.PromptSession
    hints = []
    with create_pipe_input() as keyboard:
        def session_with_keyboard(**kwargs):
            session = session_type(**(kwargs | {"input": keyboard, "output": DummyOutput()}))

            def next_key(app):
                if len(hints) < 3:
                    toolbar = "".join(text for _, text in session.bottom_toolbar())
                    hints.append("Press Ctrl+C again to exit." in toolbar)
                    keyboard.send_text(["\x03", "x", "\r"][len(hints) - 1])

            session.app.after_render += next_key
            return session

        monkeypatch.setattr(prompt_toolkit, "PromptSession", session_with_keyboard)
        read = chat.terminal_reader(tmp_path / "history")
        assert read(chat.PROMPT) == "x"
    assert hints == [False, True, False]
