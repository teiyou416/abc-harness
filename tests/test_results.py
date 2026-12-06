"""Session folders, session.md and the runs index (execution/sessions.py, execution/results.py): one place for each
result, named so a person can find it (docs/project-spec.md, "What each task saves")."""

from __future__ import annotations

import json

from doubles.fake_runner import FakeRunner

from abc_harness.execution.results import rebuild, write_index
from abc_harness.execution.sessions import Entry, SessionFolder, slug, write_session_file
from abc_harness.execution.task import run_task
from abc_harness.interfaces import cli


def approve(plan):
    return "approve", ""


def test_slugs_read_as_lowercase_ascii_words():
    assert slug("Selfish mining (Eyal-Sirer, gamma=0) vs honest: 40%!") == "selfish-mining-eyal-sirer-gamma-0-vs-honest-40"
    assert slug("中文标题") == "task" and slug("中文", "chat") == "chat"
    assert len(slug("word " * 40)) <= 48


def test_a_session_keeps_its_tasks_numbered_and_takes_its_title_when_it_ends(write_plan, tmp_path):
    runs = tmp_path / "runs"
    session = SessionFolder(runs)
    started = session.dir
    first = run_task(write_plan(), FakeRunner(), approve, runs_root=runs, session=session)
    rejected = run_task(write_plan(), FakeRunner(), lambda plan: ("reject", ""), runs_root=runs, session=session)
    second = run_task(write_plan(), FakeRunner(), approve, runs_root=runs, session=session)
    assert first.folder == started / "01-small-test-plan" and second.folder == started / "02-small-test-plan"
    assert rejected.folder is None
    final = session.close()
    assert final == started.with_name(f"{started.name}-small-test-plan") and not started.exists()
    assert sorted(p.name for p in final.iterdir()) == ["01-small-test-plan", "02-small-test-plan", "session.md",
                                                       "trace.jsonl"]  # fmt: skip
    text = (final / "session.md").read_text()
    assert "3 requests, 2 kept tasks" in text and text.count("## ") == 3
    assert "[01-small-test-plan/report.md](01-small-test-plan/report.md)" in text
    assert "rejected (plan rejected by researcher); not kept" in text
    # One trace for the session: it opens with the session's own event, and every other event names its task.
    events = [json.loads(line) for line in (final / "trace.jsonl").read_text().splitlines()]
    assert events[0]["event"] == "session_started" and "task_id" not in events[0]
    assert {e["task_id"] for e in events[1:]} == {first.task_id, rejected.task_id, second.task_id}
    index = (runs / "README.md").read_text()
    assert f"| [{final.name}]({final.name}/session.md) | 3 | 2 |" in index
    assert f"[01-small-test-plan]({final.name}/01-small-test-plan/report.md)" in index


def test_the_index_lists_sessions_newest_first(write_plan, tmp_path):
    runs = tmp_path / "runs"
    older = SessionFolder(runs)
    run_task(write_plan(), FakeRunner(), approve, runs_root=runs, session=older)
    older_dir = older.close()
    newer_dir = runs / "2099-01-01-0000-later"
    newer_dir.mkdir()
    (newer_dir / "session.md").write_text("# Session\n\n## 1. hi\n")
    (newer_dir / "trace.jsonl").write_text("")
    cli.main(["results", "--runs-dir", str(runs)])
    index = (runs / "README.md").read_text()
    assert index.index(newer_dir.name) < index.index(older_dir.name) and "| 1 | 0 | - |" in index


def test_headings_inside_an_answer_do_not_add_requests_to_the_index(tmp_path):
    runs = tmp_path / "runs"
    folder = runs / "2026-01-01-0000-one-request"
    folder.mkdir(parents=True)
    answer = "## 1. Method\n\nStarted 09:00. 5 requests, 0 kept tasks.\n\n## 2. Result"
    entry = Entry("t1", "## 1. Question", answer, "not_executed", "answered", None)
    write_session_file(folder, [entry], None, None)
    write_index(runs)
    assert f"| [{folder.name}]({folder.name}/session.md) | 1 | 0 |" in (runs / "README.md").read_text()


def test_results_writes_session_md_for_a_session_a_crash_left_without_one(write_plan, tmp_path):
    runs = tmp_path / "runs"
    session = SessionFolder(runs)
    result = run_task(write_plan(), FakeRunner(), approve, runs_root=runs, session=session)
    (session.dir / "active.pid").unlink()  # the harness died before the session ended
    assert not (session.dir / "session.md").exists()
    assert rebuild(runs) == [session.dir]
    text = (session.dir / "session.md").read_text()
    assert "Written afterwards from the trace" in text and f"Task `{result.task_id}`" in text
    assert "completed (all planned simulation runs completed)" in text
    assert rebuild(runs) == []


def test_a_running_session_is_left_alone(tmp_path):
    runs = tmp_path / "runs"
    session = SessionFolder(runs)
    assert rebuild(runs) == [] and not (session.dir / "session.md").exists()
    assert "(running)" in (runs / "README.md").read_text()
