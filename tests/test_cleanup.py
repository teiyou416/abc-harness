"""Cleanup (execution/cleanup.py): what /clean and `abc-harness clean` may remove, and deleting by name."""

from __future__ import annotations

import json
import os
import time

import pytest

from abc_harness.agent.session import ChatSession
from abc_harness.execution.cleanup import (
    LEFTOVER_SECONDS,
    CleanupError,
    apply_cleanup,
    plan_cleanup,
    plan_session_removal,
    plan_task_removal,
    plan_tuning_removal,
)
from abc_harness.execution.sessions import Entry, write_session_file
from abc_harness.interfaces import cli
from abc_harness.interfaces.terminal.chat import run_chat


def make_session(runs, name, tasks=("01-a-plan",), status="completed"):
    """An ended session folder with kept task folders, its trace and session.md."""
    session = runs / name
    session.mkdir(parents=True)
    (session / "trace.jsonl").write_text("{}\n")
    entries = []
    for i, task in enumerate(tasks):
        folder = session / task
        (folder / "record").mkdir(parents=True)
        (folder / "record" / "raw.tar.gz").write_bytes(b"evidence")
        (folder / "record" / "manifest.json").write_text(json.dumps({"task_id": f"t{i}", "status": status,
                                                                     "executed_plans": ["v"]}))  # fmt: skip
        (folder / "report.md").write_text("# A plan\n")
        entries.append(Entry(f"t{i}", "q", "an answer", status, "done", folder))
    write_session_file(session, entries, None, None)
    return session


def make_leftover(runs, task_id, size=100, age_seconds=0.0):
    folder = runs / ".cache" / "tmp" / task_id / "workspace" / "scratch"
    folder.mkdir(parents=True)
    (folder / "Main.class").write_bytes(b"x" * size)
    if age_seconds:
        old = time.time() - age_seconds
        for path in [folder / "Main.class", folder, folder.parent, folder.parent.parent]:
            os.utime(path, (old, old))
    return runs / ".cache" / "tmp" / task_id


def test_cleanup_lists_crash_leftovers_and_ended_replies_and_keeps_evidence(tmp_path):
    runs = tmp_path / "runs"
    session = make_session(runs, "2026-11-20-1000-a-plan")
    crashed = make_leftover(runs, "20261101-100000-ffffff", 1000, age_seconds=LEFTOVER_SECONDS + 60)
    running = make_leftover(runs, "20261122-110000-eeeeee", 500)
    ended_chat = ChatSession(runs, keep_replies=True)
    old_reply = ended_chat.folder.place("20261101-120000-hhhhhh", "x", reply=True)
    (old_reply / "report.md").write_text("reply")
    ended_chat.close()
    old_reply = ended_chat.dir / "replies" / old_reply.name
    live_chat = ChatSession(runs, keep_replies=True)
    live_reply = live_chat.folder.place("20261122-120000-iiiiii", "x", reply=True)

    removals = plan_cleanup(runs)
    assert {(r.path, r.what) for r in removals} == {(crashed, "leftover"), (old_reply, "reply")}
    assert next(r.size for r in removals if r.what == "leftover") == 1000
    assert apply_cleanup(removals) >= 1000
    assert not crashed.exists() and not old_reply.exists()
    assert (session / "01-a-plan" / "record" / "raw.tar.gz").exists()
    assert running.exists()  # it may still be running
    assert live_reply.exists()  # its session is still open
    assert plan_cleanup(runs) == []


def test_a_named_task_is_deleted_and_session_md_says_so(tmp_path, capsys):
    runs = tmp_path / "runs"
    session = make_session(runs, "2026-11-20-1000-a-plan", tasks=("01-a-plan", "02-b-plan"))
    task = session / "01-a-plan"
    assert cli.main(["clean", "--runs-dir", str(runs), "--task", str(task)]) == 0
    assert "This deletes evidence" in capsys.readouterr().out and task.exists()  # only listed without --yes

    assert cli.main(["clean", "--runs-dir", str(runs), "--task", f"{session.name}/01-a-plan", "--yes"]) == 0
    assert not task.exists() and (session / "02-b-plan").exists()
    text = (session / "session.md").read_text()
    assert "01-a-plan/ (deleted: no evidence left)" in text and "[02-b-plan/report.md]" in text
    index = (runs / "README.md").read_text()
    assert "[02-b-plan]" in index and "[01-a-plan]" not in index


def test_a_named_session_is_deleted_whole(tmp_path, capsys):
    runs = tmp_path / "runs"
    session = make_session(runs, "2026-11-20-1000-a-plan")
    other = make_session(runs, "2026-11-21-1000-b-plan")
    assert cli.main(["clean", "--runs-dir", str(runs), "--session", session.name, "--yes"]) == 0
    assert not session.exists() and other.exists()
    assert "session 2026-11-20-1000-a-plan (1 kept tasks)" in capsys.readouterr().out


def test_named_deletions_refuse_what_is_not_an_ended_task_or_session(tmp_path):
    runs = tmp_path / "runs"
    session = make_session(runs, "2026-11-20-1000-a-plan")
    live = ChatSession(runs)
    for name in ("nope", session.name, "../x", str(tmp_path)):
        with pytest.raises(CleanupError):
            plan_task_removal(runs, name)
    for name in ("nope", f"{session.name}/01-a-plan", live.dir.name):
        with pytest.raises(CleanupError):
            plan_session_removal(runs, name)
    with pytest.raises(CleanupError):
        plan_tuning_removal(runs, "tune-missing")


def test_a_tuning_run_loses_its_tasks_and_keeps_its_summary(tmp_path, capsys):
    runs = tmp_path / "runs"
    run = make_session(runs / "tuning", "tune-20261120-100000", tasks=("P1", "C1"))
    (run / "summary.md").write_text("scores")
    (run / "results.jsonl").write_text("{}\n")
    assert cli.main(["clean", "--runs-dir", str(runs), "--tuning", run.name, "--yes"]) == 0
    assert not (run / "P1").exists() and (run / "summary.md").exists() and (run / "results.jsonl").exists()
    assert "tuning task" in capsys.readouterr().out


def test_clean_command_only_lists_without_yes(tmp_path, capsys):
    runs = tmp_path / "runs"
    leftover = make_leftover(runs, "20261101-100000-aaaaaa", 1024, age_seconds=LEFTOVER_SECONDS + 60)
    assert cli.main(["clean", "--runs-dir", str(runs)]) == 0
    out = capsys.readouterr().out
    assert "working files .cache/tmp/20261101-100000-aaaaaa" in out and "--yes" in out
    assert leftover.exists()

    assert cli.main(["clean", "--runs-dir", str(runs), "--yes"]) == 0
    assert "Removed 1.0 KB." in capsys.readouterr().out
    assert not leftover.exists()


def test_chat_clean_asks_first_and_says_where_the_space_is(tmp_path):
    runs = tmp_path / "runs"
    make_session(runs, "2026-11-20-1000-a-plan")
    leftover = make_leftover(runs, "20261101-100000-aaaaaa", 50, age_seconds=LEFTOVER_SECONDS + 60)
    answers = iter(["/clean", "", "/clean abc", "/clean", "y", "/clean", "/quit"])
    out = []

    def turn(_session, _text):
        raise AssertionError("no request was sent")

    run_chat(lambda: ChatSession(runs), turn, lambda _p: next(answers), out.append)
    assert "Nothing was removed." in out and any(line.startswith("! /clean takes nothing") for line in out)
    assert "Removed 50 B." in out and not leftover.exists()
    assert any(line.startswith(f"Nothing to remove in {runs}: it holds 1 kept tasks") for line in out)


def test_sizes_are_shown_in_the_largest_fitting_unit():
    from abc_harness.execution.cleanup import human_size

    assert [human_size(n) for n in (512, 2048, 5 * 1024**2, 3 * 1024**3, 2048 * 1024**3)] == [
        "512 B", "2.0 KB", "5.0 MB", "3.0 GB", "2048.0 GB"]  # fmt: skip
