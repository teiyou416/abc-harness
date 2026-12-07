"""Resuming a chat session (`chat --resume`, `/resume`): it continues in its own folder, and no earlier answer
is lost or changed."""

from __future__ import annotations

import json
import re

import pytest
from doubles.fake_runner import FakeRunner
from doubles.scripted_model import ScriptedModel, last_tool_result, text_turn, tool_turn
from test_chat import Inputs, experiment

from abc_harness.agent.session import ChatSession, resumable_sessions
from abc_harness.execution.experiment_index import session_rows
from abc_harness.execution.results import rebuild
from abc_harness.execution.sessions import ASK, CHAT, TUNING, ResumeError, SessionFolder, read_session_file
from abc_harness.execution.task import run_task
from abc_harness.interfaces import cli
from abc_harness.interfaces.terminal.chat import pick_session, run_chat

REPLY = "A block off the main chain.\n\n## 3. A heading inside an answer\n\nTask `not-a-task`. Outcome: none.\n\nNo question."


def approve(plan):
    return "approve", ""


def ask(session, model, question):
    return session.run_turn(question, model, FakeRunner(), lambda q: "", approve)


def events(folder):
    return [json.loads(line) for line in (folder / "trace.jsonl").read_text().splitlines()]


def kinds(root):
    return {row["folder"]: row["kind"] for row in session_rows(root)}


@pytest.fixture
def earlier(tmp_path):
    """An ended chat session with one kept task and one chat reply. Returns its folder."""
    session = ChatSession(tmp_path / "runs")
    ask(session, ScriptedModel(experiment()), "Does delay raise the stale rate?")
    ask(session, ScriptedModel([text_turn(REPLY)]), "What is a stale block?")
    return session.close()


def test_a_resumed_chat_session_continues_in_its_own_folder(earlier):
    root = earlier.parent
    before, trace_before = (earlier / "session.md").read_text(), (earlier / "trace.jsonl").read_text()
    session = ChatSession(root, resume=earlier.name)
    kept, reply = session.turns
    assert session.dir == earlier and session.resumed == 2
    assert (kept.folder, kept.is_reply) == (earlier / "01-delay-and-stale-rate", False)
    assert (reply.folder, reply.is_reply, reply.summary) == (None, True, REPLY)

    model = ScriptedModel([tool_turn("read_file", {"path": f"previous/{kept.task_id}/report.md", "limit": 3}),
                           tool_turn("read_file", {"path": f"previous/{reply.task_id}/report.md"}),
                           text_turn("It was the slow one.")])  # fmt: skip
    ask(session, model, "Which configuration was worse?")
    summary = model.calls[0][0]["content"]
    assert f"### Task 1: `{kept.task_id}` (completed" in summary
    assert "Plan run: Delay and stale rate (blocksim; configurations base, slow" in summary
    assert "- base: stale_rate 0.2000 ± 0.0000 (n=2)" in summary
    assert f"### Task 2: `{reply.task_id}` (not_executed" in summary
    assert "Researcher asked: What is a stale block?" in summary and f"Your final answer then: {REPLY}" in summary
    assert f"there are no files under `previous/{reply.task_id}/`" in summary
    assert "# Delay and stale rate" in last_tool_result(model.calls[1])["content"]
    assert last_tool_result(model.calls[2])["is_error"]
    second = ask(session, ScriptedModel(experiment("Again higher.")), "Run it once more.")
    assert second.folder == earlier / "02-delay-and-stale-rate"

    assert session.close() == earlier  # the folder keeps its name
    assert [t.folder for t in session.turns[:2]] == [earlier / "01-delay-and-stale-rate", None]
    text = (earlier / "session.md").read_text()
    lines, old = text.split("\n"), before.split("\n")
    assert lines[0] == old[0] and "\n".join(old[3:]) in text  # every earlier request, word for word
    assert re.fullmatch(r"Started [-\d]+ [:\d]+, ended [-\d]+ [:\d]+\. 4 requests, 2 kept tasks\. .*", lines[2])
    assert lines[2].split(",")[0] == old[2].split(",")[0]  # the session's first start
    assert [e.question for e in read_session_file(earlier)] == [
        "Does delay raise the stale rate?", "What is a stale block?", "Which configuration was worse?",
        "Run it once more."]  # fmt: skip
    assert "## 3. " in text.split(REPLY)[1] and text.index("\n## 3. ", text.index(REPLY)) < text.index("\n## 4. ")
    assert "**Answer**\n\nIt was the slow one." in text and "**Answer**\n\nAgain higher." in text

    trace = (earlier / "trace.jsonl").read_text()
    assert trace.startswith(trace_before)  # appended to
    names = [e["event"] for e in events(earlier)]
    assert names[0] == "session_started" and names.count("session_resumed") == 1
    assert names.count("task_started") == 4
    assert f"[{earlier.name}]({earlier.name}/session.md) | 4 | 2 |" in (root / "README.md").read_text()
    row = next(r for r in session_rows(root) if r["folder"] == earlier.name)
    assert (row["kind"], row["requests"], row["kept_tasks"], row["active"]) == ("chat", 4, 2, 0)

    again = ChatSession(root, resume=earlier.name)  # and it can be resumed once more
    assert [t.is_reply for t in again.turns] == [False, True, True, False]
    again.close()
    assert "4 requests, 2 kept tasks" in (earlier / "session.md").read_text()


def test_only_an_ended_chat_session_can_be_resumed(earlier, write_plan):
    root = earlier.parent
    one_ask = SessionFolder(root, kind=ASK)
    run_task(write_plan(), FakeRunner(), approve, runs_root=root, session=one_ask)
    one_ask.close()
    tuning = SessionFolder(root, path=root / "tuning" / "tune-1", index=False, kind=TUNING)
    tuning.close()
    running = ChatSession(root)
    files = {p: p.read_bytes() for p in root.rglob("*") if p.is_file() and ".cache" not in p.parts}
    refused = {one_ask.dir.name: "not a chat session", running.dir.name: "open in a running harness",
               "tuning": "no session folder", "tuning/tune-1": "no session folder", ".cache": "no session folder",
               "2020-01-01-0000-gone": "no session folder", "..": "no session folder", "": "no session folder"}  # fmt: skip
    for name, why in refused.items():
        with pytest.raises(ResumeError, match=why):
            ChatSession(root, resume=name)
    assert {p: p.read_bytes() for p in files} == files  # a refused resume writes nothing
    assert [row["folder"] for row in resumable_sessions(root)] == [earlier.name]
    running.close()
    with pytest.raises(ResumeError, match="open in a running harness"):  # the guard under the index check
        first = SessionFolder(root, kind=CHAT, resume=earlier)
        SessionFolder(root, kind=CHAT, resume=earlier)
    first.close()


def test_a_session_from_before_kinds_were_recorded_resumes_as_a_chat_session(earlier):
    root, trace = earlier.parent, earlier / "trace.jsonl"
    trace.write_text("".join(line + "\n" for line in trace.read_text().splitlines() if "session_started" not in line))
    assert kinds(root) == {earlier.name: "unknown"}
    started = session_rows(root)[0]["started"]
    session = ChatSession(root, resume=earlier.name)
    ask(session, ScriptedModel([text_turn("Yes.")]), "Still there?")
    session.close()
    row = session_rows(root)[0]
    assert (row["kind"], row["started"], row["requests"]) == ("chat", started, 3)


def crash(session):
    """The harness dies: the session is never closed, and its process is gone."""
    (session.dir / "active.pid").unlink()


def cut_off(session, task_id, question):
    """A request that started and never ended, as the trace of a crashed harness shows it."""
    session.folder.trace(task_id).event("task_started", question=question, model="scripted")


def body(folder):
    """session.md below its third line: the request sections."""
    return (folder / "session.md").read_bytes().split(b"\n", 3)[3]


def test_a_resumed_session_that_crashes_keeps_its_new_requests(earlier):
    root, before = earlier.parent, body(earlier)
    session = ChatSession(root, resume=earlier.name)
    ask(session, ScriptedModel([text_turn("It was the slow one.")]), "Which configuration was worse?")
    second = ask(session, ScriptedModel(experiment("Again higher.")), "Run it once more.")
    crash(session)
    assert body(earlier).startswith(before)  # the earlier requests, byte for byte
    line = (earlier / "session.md").read_text().split("\n")[2]
    assert re.fullmatch(r"Started [-\d]+ [:\d]+\. 4 requests, 2 kept tasks\. .*", line)
    assert [(e.answer, e.folder) for e in read_session_file(earlier)][2:] == [
        ("It was the slow one.", None), ("Again higher.", second.folder)]  # fmt: skip
    written = (earlier / "session.md").read_bytes()
    assert rebuild(root) == [] and (earlier / "session.md").read_bytes() == written
    assert f"| [{earlier.name}]({earlier.name}/session.md) | 4 | 2 |" in (root / "README.md").read_text()
    row = next(r for r in session_rows(root) if r["folder"] == earlier.name)
    assert (row["requests"], row["kept_tasks"]) == (4, 2)
    again = ChatSession(root, resume=earlier.name)
    assert [t.summary for t in again.turns][2:] == ["It was the slow one.", "Again higher."]
    assert "Which configuration was worse?" in again.preface()


def test_a_request_a_crash_cut_off_is_added_once_as_unfinished(earlier):
    root = earlier.parent
    session = ChatSession(root, resume=earlier.name)
    ask(session, ScriptedModel([text_turn("It was the slow one.")]), "Which configuration was worse?")
    cut_off(session, "cut-1", "Is the delay effect linear?")
    before = (earlier / "session.md").read_bytes()
    assert rebuild(root) == [] and (earlier / "session.md").read_bytes() == before  # its process is alive
    crash(session)
    assert rebuild(root) == [earlier]
    text = (earlier / "session.md").read_text()
    assert body(earlier).startswith(before.split(b"\n", 3)[3])
    assert ". 4 requests, 1 kept tasks. " in text.split("\n")[2]
    last = read_session_file(earlier)[-1]
    assert (last.task_id, last.question, last.answer, last.status, last.folder) == (
        "cut-1", "Is the delay effect linear?", None, "unfinished", None)  # fmt: skip
    assert rebuild(root) == [] and (earlier / "session.md").read_text() == text  # not added twice
    assert f"| [{earlier.name}]({earlier.name}/session.md) | 4 | 1 |" in (root / "README.md").read_text()
    assert next(r for r in session_rows(root) if r["folder"] == earlier.name)["requests"] == 4

    again = ChatSession(root, resume=earlier.name)
    assert [t.task_id for t in again.turns].count("cut-1") == 1 and again.turns[-1].status == "unfinished"
    assert "`cut-1` (unfinished" in again.preface() and "Is the delay effect linear?" in again.preface()
    again.close()
    assert [e.task_id for e in read_session_file(earlier)].count("cut-1") == 1
    assert body(earlier) == text.encode().split(b"\n", 3)[3]


def test_a_new_session_that_crashes_keeps_its_answers_and_resumes_with_the_cut_off_request(tmp_path):
    root = tmp_path / "runs"
    crashed = ChatSession(root)
    ask(crashed, ScriptedModel(experiment()), "Does delay raise the stale rate?")
    ask(crashed, ScriptedModel([text_turn(REPLY)]), "What is a stale block?")
    cut_off(crashed, "cut-1", "And with twice the delay?")
    with pytest.raises(ResumeError, match="open in a running harness"):
        ChatSession(root, resume=crashed.dir.name)
    crash(crashed)
    assert [e.answer for e in read_session_file(crashed.dir)] == ["The 60 s delay raised the stale rate.", REPLY]
    before = body(crashed.dir)
    session = ChatSession(root, resume=crashed.dir.name)  # recovers the cut-off request first
    assert [(t.question, t.is_reply, t.summary, t.status) for t in session.turns] == [
        ("Does delay raise the stale rate?", False, "The 60 s delay raised the stale rate.", "completed"),
        ("What is a stale block?", True, REPLY, "not_executed"),
        ("And with twice the delay?", True, None, "unfinished")]  # fmt: skip
    ask(session, ScriptedModel([text_turn("Yes.")]), "Still there?")
    text = (session.close() / "session.md").read_text()
    assert ", ended " in text.split("\n")[2] and ". 4 requests, 1 kept tasks. " in text.split("\n")[2]
    assert body(session.dir).startswith(before)
    assert [e.answer for e in read_session_file(session.dir)][2:] == [None, "Yes."]


def test_a_finished_reply_missing_from_session_md_gets_its_answer_from_the_trace(tmp_path):
    root = tmp_path / "runs"
    crashed = ChatSession(root)
    ask(crashed, ScriptedModel([text_turn(REPLY)]), "What is a stale block?")
    crash(crashed)
    (crashed.dir / "session.md").unlink()  # a session from before session.md was written as it goes
    assert rebuild(root) == [crashed.dir]
    assert [(e.answer, e.status) for e in read_session_file(crashed.dir)] == [(REPLY, "not_executed")]


def test_a_session_without_requests_resumes_and_numbers_from_one(tmp_path):
    empty = ChatSession(tmp_path / "runs").close()
    session = ChatSession(tmp_path / "runs", resume=empty.name)
    assert session.turns == [] and session.preface() == ""
    ask(session, ScriptedModel([text_turn("Yes.")]), "Anyone there?")
    session.close()
    assert "1 requests, 0 kept tasks." in (empty / "session.md").read_text()
    assert [e.answer for e in read_session_file(empty)] == ["Yes."]


def test_a_session_file_without_its_counts_is_not_continued(earlier):
    (earlier / "session.md").write_text("# Notes the researcher wrote over the file\n")
    with pytest.raises(ResumeError, match="request count"):
        ChatSession(earlier.parent, resume=earlier.name)
    assert (earlier / "session.md").read_text() == "# Notes the researcher wrote over the file\n"
    assert not (earlier / "active.pid").exists()


def chat(root, inputs, first=None):
    out, sessions = [], []

    def new_session(resume=None):
        sessions.append(ChatSession(root, resume=resume))
        return sessions[-1]

    def turn(session, text):
        return ask(session, ScriptedModel([text_turn("Yes.")]), text)

    status = run_chat(new_session, turn, inputs, out.append, first=first)
    return status, out, sessions


def test_resume_command_lists_the_chat_sessions_and_continues_the_one_picked(earlier):
    root = earlier.parent
    inputs = Inputs("/resume nope", "/resume", "7", "/resume", "", "/resume", "1", "Still there?", "/quit")
    status, out, (new, resumed) = chat(root, inputs)
    assert status == 0
    assert "! no session folder named 'nope'" in out[1] and "! '7' is not a number from 1 to 1" in "\n".join(out)
    listed = [line for line in out if "Delay and stale rate  (1 kept tasks, 2 requests)" in line]
    assert len(listed) == 3 and listed[0].startswith("  1. 20")  # the empty session it runs in is not offered
    assert "Resume which session?" in inputs.prompts[2]
    assert f"Resumed the chat session in {earlier}: 2 earlier requests" in "\n".join(out)
    assert new.folder.closed and not new.turns  # ended, as /new ends it, once the other one was open
    assert resumed.dir == earlier and [t.question for t in resumed.turns][2:] == ["Still there?"]
    assert "3 requests, 1 kept tasks" in (earlier / "session.md").read_text()

    status, out, sessions = chat(root, Inputs("/tasks", "/quit"), first=ChatSession(root, resume=earlier.name))
    assert sessions == [] and out[0].startswith("Resumed the chat session")  # `chat --resume` starts no new session
    assert "What is a stale block?" in "\n".join(out)


def test_chat_resume_option_takes_a_folder_or_asks_which(earlier):
    parse = cli.build_parser().parse_args
    assert parse(["chat"]).resume is None and parse(["chat", "--resume"]).resume == ""
    assert parse(["chat", "--resume", earlier.name]).resume == earlier.name
    out = []
    assert pick_session(earlier.parent, Inputs("1"), out.append) == earlier.name
    assert pick_session(earlier.parent, Inputs(KeyboardInterrupt()), out.append) is None
    assert pick_session(earlier.parent / "none", Inputs(), out.append) is None and out[-1].startswith("No earlier chat")
    picks = []

    def choose(title, rows):
        picks.append((title, rows))
        return 0 if len(picks) == 1 else None  # the first row, then Esc

    out = []
    assert pick_session(earlier.parent, Inputs(), out.append, choose) == earlier.name
    assert pick_session(earlier.parent, Inputs(), out.append, choose) is None
    assert out == [] and "Delay and stale rate  (1 kept tasks, 2 requests)" in picks[0][1][0]  # nothing is listed


@pytest.mark.parametrize(
    ("keys", "expected"),
    [("\r", 0), ("\x1b[B\x1b[B\x1b[A\r", 1), ("\x1b[A\r", 0), ("\x1b[B\x1b[B\x1b[B\x1b[B\r", 2),
     ("\x1b[B\x1b", None), ("\x03", None)],
)  # fmt: skip
def test_the_picker_moves_with_the_arrow_keys_picks_with_enter_and_leaves_with_esc(keys, expected):
    from prompt_toolkit.input.defaults import create_pipe_input
    from prompt_toolkit.output import DummyOutput

    from abc_harness.interfaces.terminal.chat import choose_row

    with create_pipe_input() as keyboard:
        keyboard.send_text(keys)
        assert choose_row("Which?", ["a", "b", "c"], input=keyboard, output=DummyOutput()) == expected
