"""The chat session loop driven without a terminal, as the dashboard will drive it."""

from __future__ import annotations

import pytest
from doubles.fake_runner import FakeRunner
from doubles.scripted_model import ScriptedModel, run_last_proposed, text_turn, tool_turn, write_metrics
from test_literature import blocksim_plan

from abc_harness.agent.session import ChatSession
from abc_harness.execution.sessions import ResumeError
from abc_harness.interfaces.common.session_loop import AUTO_MODE, ChatSetup, SessionLoop
from abc_harness.planning.approval import read_decisions


def experiment(answer="The 60 s delay raised the stale rate."):
    return [tool_turn("propose_plan", blocksim_plan()), write_metrics("blocksim"), run_last_proposed, text_turn(answer)]


def setup_for(tmp_path, model, runner=None, auto=False):
    return ChatSetup(model, runner or FakeRunner(), key=lambda _name: None, literature=None, redact=lambda s: s,
                     library_dir=None, skills_dir=tmp_path / "skills", time_limit_seconds=600, llm_call_limit=50,
                     cloud_limit_usd=3.0, auto={"on": auto})  # fmt: skip


def test_a_caller_without_a_terminal_runs_a_request_through_review(tmp_path):
    setup = setup_for(tmp_path, ScriptedModel(experiment()))
    reviewed, events = [], []

    def turn(session, text):
        return setup.run_turn(session, text, ask=lambda q: "", on_event=events.append,
                              review=lambda plan: reviewed.append(plan) or ("approve", ""))  # fmt: skip

    loop = SessionLoop(lambda resume=None: ChatSession(tmp_path / "runs", resume=resume), turn, setup.skills)
    (tmp_path / "skills" / "tone").mkdir(parents=True)
    (tmp_path / "skills" / "tone" / "SKILL.md").write_text("---\nname: tone\ndescription: Use always\n---\nBe brief.\n")
    setup.skills.pinned.append("tone")
    lines = loop.request("Run it.", show_answer=True)
    (done,) = loop.session.turns
    assert done.status == "completed" and len(reviewed) == 1
    assert read_decisions(done.folder / "record")[-1].decided_by == "researcher"
    assert lines[0] == "\nThe 60 s delay raised the stale rate." and any(str(done.folder) in line for line in lines)
    assert setup.skills.pinned == []  # a pinned skill applies to one request
    assert events and setup.spend.priced | setup.spend.unpriced  # the caller saw every event, and the chat's cost counted them
    loop.close()


def test_auto_mode_approves_without_calling_the_callers_review(tmp_path):
    setup = setup_for(tmp_path, ScriptedModel(experiment()), auto=True)
    shown = []

    def turn(session, text):
        return setup.run_turn(session, text, ask=lambda q: "", review=lambda plan: pytest.fail("review was called"),
                              show=shown.append)  # fmt: skip

    loop = SessionLoop(lambda resume=None: ChatSession(tmp_path / "runs", resume=resume), turn)
    loop.request("Run it.")
    (done,) = loop.session.turns
    assert read_decisions(done.folder / "record")[-1].decided_by == AUTO_MODE and shown
    loop.close()


def test_a_stopped_task_returns_its_report_and_the_loop_goes_on(tmp_path):
    def press_ctrl_c(run_id, workdir):
        if run_id == "slow__seed-1":
            raise KeyboardInterrupt

    runner = FakeRunner(inspect=press_ctrl_c)
    setup = setup_for(tmp_path, ScriptedModel([*experiment()[:3], text_turn("Still here.")]), runner)
    loop = SessionLoop(lambda resume=None: ChatSession(tmp_path / "runs", resume=resume),
                       lambda s, t: setup.run_turn(s, t, ask=lambda q: "", review=lambda plan: ("approve", "")))  # fmt: skip
    (stopped,) = loop.request("Run it.")
    report = loop.session.turns[0].folder / "report.md"
    assert stopped == f"\n! Stopped the task; its containers were removed. Its report: {report}" and report.exists()
    loop.request("Are you there?")
    assert loop.session.turns[1].status == "not_executed"
    loop.close()


def test_new_and_resume_switch_the_open_session(tmp_path):
    runs = tmp_path / "runs"
    loop = SessionLoop(lambda resume=None: ChatSession(runs, resume=resume), lambda s, t: None)
    first = loop.session
    with pytest.raises(ResumeError):
        loop.resume("no-such-folder")
    assert loop.session is first and not first.folder.closed  # a refused resume leaves the open session open
    second = loop.new()
    assert loop.session is second and first.folder.closed and not second.folder.closed
    loop.close()
