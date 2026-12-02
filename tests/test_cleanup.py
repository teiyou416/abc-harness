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
    plan_task_removal,
    plan_tuning_removal,
)
from abc_harness.execution.results import publish, results_root
from abc_harness.interfaces import cli
from abc_harness.interfaces.chat import run_chat


def make_task(root, task_id, status, ran=True, working_bytes=0, age_seconds=0.0):
    """A task directory: `status` None means it has no end record yet; `ran` that an approved plan started."""
    task = root / task_id
    (task / "workspace" / "snapshots").mkdir(parents=True)
    (task / "trace.jsonl").write_text("{}\n")
    if ran:
        (task / "raw").mkdir()
        (task / "raw" / "out.csv").write_text("evidence")
        (task / "plan.json").write_text(json.dumps({"title": "A plan", "question": "q"}))
    if working_bytes:
        for name in ("playground", "scratch"):
            (task / "workspace" / name).mkdir()
            (task / "workspace" / name / "Main.class").write_bytes(b"x" * working_bytes)
    manifest = {"task_id": task_id} if status is None else {"task_id": task_id, "status": status}
    (task / "manifest.json").write_text(json.dumps(manifest))
    if age_seconds:
        old = time.time() - age_seconds
        os.utime(task / "trace.jsonl", (old, old))
    return task


def test_cleanup_lists_working_files_and_unkept_tasks_and_keeps_evidence(tmp_path):
    runs = tmp_path / "runs"
    done = make_task(runs, "20261120-100000-aaaaaa", "completed", working_bytes=1000)
    clean_done = make_task(runs, "20261120-110000-bbbbbb", "completed")
    unrun = make_task(runs, "20261120-120000-cccccc", "not_executed", ran=False)
    rejected = make_task(runs, "20261120-130000-dddddd", "rejected", ran=False)
    running = make_task(runs, "20261122-110000-eeeeee", None, ran=False, working_bytes=500)
    crashed = make_task(runs, "20261101-100000-ffffff", None, ran=False, age_seconds=LEFTOVER_SECONDS + 60)
    crashed_after_runs = make_task(runs, "20261101-110000-gggggg", None, age_seconds=LEFTOVER_SECONDS + 60)
    ended_chat = ChatSession(runs)
    old_reply = make_task(ended_chat.dir / "replies", "20261101-120000-hhhhhh", "not_executed", ran=False)
    ended_chat.keep_replies = True
    ended_chat.close()  # kept at its end, so a later /clean lists it
    live_chat = ChatSession(runs)
    live_reply = make_task(live_chat.dir / "replies", "20261122-120000-iiiiii", "not_executed", ran=False)

    removals = plan_cleanup(runs)
    assert {(r.path, r.what) for r in removals} == {
        (done / "workspace", "working"), (unrun, "unrun"), (rejected, "unrun"), (crashed, "leftover"),
        (old_reply, "unrun")}  # fmt: skip
    assert next(r.size for r in removals if r.what == "working") == 2000

    assert apply_cleanup(removals) >= 2000
    assert not unrun.exists() and not rejected.exists() and not crashed.exists() and not old_reply.exists()
    assert not (done / "workspace" / "playground").exists() and not (done / "workspace" / "scratch").exists()
    for kept in (done, clean_done, crashed_after_runs):
        assert (kept / "raw" / "out.csv").exists() and (kept / "workspace" / "snapshots").exists()
    assert (running / "workspace" / "scratch" / "Main.class").exists()  # it may still be running
    assert live_reply.exists()  # a running chat's later requests read its replies
    assert plan_cleanup(runs) == []


def test_a_named_task_is_deleted_and_its_results_copy_marked(tmp_path, capsys):
    runs = tmp_path / "runs"
    task = make_task(runs, "20261120-100000-aaaaaa", "completed")
    publish(task, results_root(runs))
    assert cli.main(["clean", "--runs-dir", str(runs), "--task", task.name]) == 0
    assert "This deletes evidence" in capsys.readouterr().out and task.exists()  # only listed without --yes

    assert cli.main(["clean", "--runs-dir", str(runs), "--task", task.name, "--yes"]) == 0
    assert not task.exists()
    index = (results_root(runs) / "README.md").read_text()
    assert "(deleted: no evidence left)" in index
    assert any((results_root(runs) / p.name / "answer.md").parent.exists() for p in results_root(runs).iterdir())


def test_named_deletions_refuse_what_is_not_an_ended_task(tmp_path):
    runs = tmp_path / "runs"
    running = make_task(runs, "20261122-110000-eeeeee", None)
    (runs / "sessions").mkdir()
    for name in ("nope", "sessions", "../x", running.name):
        with pytest.raises(CleanupError):
            plan_task_removal(runs, name)
    with pytest.raises(CleanupError):
        plan_tuning_removal(runs, "tune-missing")


def test_a_tuning_run_loses_its_tasks_and_keeps_its_summary(tmp_path, capsys):
    runs = tmp_path / "runs"
    run = runs / "tuning" / "tune-20261120-100000"
    task = make_task(run, "20261120-100000-aaaaaa", "completed")
    (run / "summary.md").write_text("scores")
    (run / "results.jsonl").write_text("{}\n")
    assert cli.main(["clean", "--runs-dir", str(runs), "--tuning", run.name, "--yes"]) == 0
    assert not task.exists() and (run / "summary.md").exists() and (run / "results.jsonl").exists()
    assert "tuning task" in capsys.readouterr().out


def test_clean_command_only_lists_without_yes(tmp_path, capsys):
    runs = tmp_path / "runs"
    task = make_task(runs, "20261120-100000-aaaaaa", "completed", working_bytes=1024)
    assert cli.main(["clean", "--runs-dir", str(runs)]) == 0
    out = capsys.readouterr().out
    assert "working files in 20261120-100000-aaaaaa/workspace (completed)" in out and "--yes" in out
    assert (task / "workspace" / "scratch").exists()

    assert cli.main(["clean", "--runs-dir", str(runs), "--yes"]) == 0
    assert "Removed 2.0 KB." in capsys.readouterr().out
    assert not (task / "workspace" / "scratch").exists()


def test_chat_clean_asks_first_and_says_where_the_space_is(tmp_path):
    runs = tmp_path / "runs"
    task = make_task(runs, "20261120-100000-aaaaaa", "completed", working_bytes=50)
    answers = iter(["/clean", "", "/clean abc", "/clean", "y", "/clean", "/quit"])
    out = []

    def turn(_session, _text):
        raise AssertionError("no request was sent")

    run_chat(lambda: ChatSession(runs), turn, lambda _p: next(answers), out.append)
    assert "Nothing was removed." in out and any(line.startswith("! /clean takes nothing") for line in out)
    assert "Removed 100 B." in out and not (task / "workspace" / "scratch").exists()
    assert any(line.startswith(f"Nothing to remove in {runs}: it holds 1 kept tasks") for line in out)


def test_sizes_are_shown_in_the_largest_fitting_unit():
    from abc_harness.execution.cleanup import human_size

    assert [human_size(n) for n in (512, 2048, 5 * 1024**2, 3 * 1024**3, 2048 * 1024**3)] == [
        "512 B", "2.0 KB", "5.0 MB", "3.0 GB", "2048.0 GB"]  # fmt: skip


def test_pack_raw_lists_then_packs_ended_kept_and_tuning_tasks(tmp_path, capsys):
    runs = tmp_path / "runs"
    kept = make_task(runs, "20261120-100000-aaaaaa", "completed")
    running = make_task(runs, "20261120-110000-bbbbbb", None)
    tuned = make_task(runs / "tuning" / "tune-20261120-100000", "20261120-100000-cccccc", "partial")
    assert cli.main(["clean", "--runs-dir", str(runs), "--pack-raw"]) == 0
    out = capsys.readouterr().out
    assert "raw output to pack in 20261120-100000-aaaaaa" in out and "--yes" in out
    assert "tune-20261120-100000/20261120-100000-cccccc" in out and "bbbbbb" not in out
    assert "Run again with --yes to pack them." in out
    assert (kept / "raw").is_dir()

    assert cli.main(["clean", "--runs-dir", str(runs), "--pack-raw", "--yes"]) == 0
    assert "Packed 2 tasks" in capsys.readouterr().out
    for task in (kept, tuned):
        assert (task / "raw.tar.gz").is_file() and not (task / "raw").exists()
    assert (running / "raw").is_dir()  # a task without an end record may still be running
    assert cli.main(["clean", "--runs-dir", str(runs), "--pack-raw"]) == 0
    assert "already packed" in capsys.readouterr().out
