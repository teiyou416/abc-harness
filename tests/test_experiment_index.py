"""The experiment index (execution/experiment_index.py), query_experiments, and the `sessions/` root: what earlier
sessions ran, rebuilt from the session folders, readable and never writable by the agent."""

from __future__ import annotations

import json
import shutil
import sqlite3

import pytest
from doubles.fake_runner import FakeRunner
from doubles.scripted_model import ScriptedModel, text_turn

from abc_harness.agent.loop import Agent, run_agent_task
from abc_harness.execution.experiment_index import index_path, rebuild
from abc_harness.execution.sessions import ASK, CHAT, RUN, TUNING, SessionFolder
from abc_harness.execution.task import Task, run_task
from abc_harness.interfaces import cli
from abc_harness.tools import HANDLERS, ToolContext, ToolError
from abc_harness.tools import query_experiments as tool


def approve(plan):
    return "approve", ""


def rows(runs, sql):
    db = sqlite3.connect(index_path(runs))
    try:
        return db.execute(sql).fetchall()
    finally:
        db.close()


def dump(runs):
    return {t: rows(runs, f"SELECT * FROM {t} ORDER BY 1, 2") for t in ("sessions", "tasks", "runs")}


@pytest.fixture
def runs(write_plan, tmp_path):
    """A runs folder with a closed chat session (a kept task with one failed run, a chat reply, a rejected
    plan), a crashed `run` session without session.md, a session from before kinds were recorded, and a
    tuning run."""
    root = tmp_path / "runs"
    chat = SessionFolder(root, kind=CHAT)
    run_task(write_plan(), FakeRunner(behaviours={"fast__seed-2": "fail"}), approve, runs_root=root, session=chat)
    run_agent_task("What is a stale block?", ScriptedModel([text_turn("A block off the main chain.")]), FakeRunner(),
                   lambda q: "", approve, runs_root=root, session=chat)  # fmt: skip
    run_task(write_plan(), FakeRunner(), lambda plan: ("reject", ""), runs_root=root, session=chat)
    chat.close()
    crashed = SessionFolder(root, kind=RUN)
    run_task(write_plan(interval=5000), FakeRunner(), approve, runs_root=root, session=crashed)
    (crashed.dir / "active.pid").unlink()  # the harness died before the session ended
    old = SessionFolder(root, kind=ASK)
    old.close()
    trace = old.dir / "trace.jsonl"
    trace.write_text("".join(line + "\n" for line in trace.read_text().splitlines() if "session_started" not in line))
    tuning = SessionFolder(root, path=root / "tuning" / "tune-1", index=False, kind=TUNING)
    run_task(write_plan(), FakeRunner(), approve, runs_root=root, session=tuning)
    tuning.close()
    (root / "tuning" / "session.md").write_text("# A stray file must not make the tuning folder a session\n")
    rebuild(root)
    return root


@pytest.fixture
def ctx(runs):
    task = Task(FakeRunner(), runs)
    return ToolContext(task, ask=lambda q: "", review=approve)


def query(ctx, sql):
    return HANDLERS["query_experiments"](ctx, {"sql": sql})


def test_the_index_lists_sessions_requests_and_runs_but_no_tuning_run(runs):
    sessions = rows(runs, "SELECT folder, kind, title, requests, kept_tasks, active FROM sessions ORDER BY kind")
    chat, crashed, old = (s[0] for s in sessions)
    assert [s[1:] for s in sessions] == [("chat", "Small test plan", 3, 1, 0), ("run", "Small test plan", 1, 1, 0),
                                         ("unknown", None, 0, 0, 0)]  # fmt: skip
    assert chat.endswith("-small-test-plan") and old.endswith("-chat")
    assert {chat, crashed, old} == {p.name for p in runs.iterdir() if (p / "trace.jsonl").is_file()}
    assert rows(runs, "SELECT count(*) FROM sessions WHERE started IS NULL") == [(0,)]

    tasks = rows(runs, f"SELECT kept, folder, question, title, simulator, status, approved_by FROM tasks "
                       f"WHERE session = '{chat}' ORDER BY started, kept DESC")  # fmt: skip
    question = "Does the harness run what was approved?"
    assert tasks == [
        (1, f"{chat}/01-small-test-plan", question, "Small test plan", "simblock", "partial", "researcher"),
        (0, None, "What is a stale block?", None, None, "not_executed", None),
        (0, None, question, None, None, "rejected", None),
    ]
    # The crashed session has no session.md; its task comes from the trace and the task folder.
    assert not (runs / crashed / "session.md").exists()
    assert rows(runs, f"SELECT folder, status FROM tasks WHERE session = '{crashed}'") == [
        (f"{crashed}/01-small-test-plan", "completed")]  # fmt: skip

    failed = rows(runs, "SELECT task_folder, configuration, seed, metrics FROM runs WHERE status = 'failed'")
    assert failed == [(f"{chat}/01-small-test-plan", "fast", 2, "{}")]
    done = rows(runs, "SELECT params->>'INTERVAL', metrics->>'orphan_rate' IS NOT NULL, length(plan_version) "
                      "FROM runs WHERE status = 'completed' AND configuration = 'fast' AND seed = 1 ORDER BY 1")  # fmt: skip
    assert done == [(5000, 1, 64), (30000, 1, 64)]
    assert rows(runs, "SELECT count(*) FROM runs") == [(8,)]  # the tuning run's four are left out
    everything = json.dumps(dump(runs))
    assert "tune-1" not in everything and "tuning" not in everything


def test_the_index_is_disposable_and_follows_the_files(runs):
    before = dump(runs)
    index_path(runs).unlink()
    cli.main(["results", "--runs-dir", str(runs)])
    assert dump(runs) == before
    kept = next(p for p in runs.glob("*-small-test-plan/01-small-test-plan"))
    shutil.rmtree(kept)
    rebuild(runs)
    after = dump(runs)
    # Compared by column: at minute 01 the session folder's own name ends in "01-small-test-plan".
    assert kept.parent.name in json.dumps(after["sessions"])
    assert all(task[3] is None for task in after["tasks"] if task[0] == kept.parent.name)
    assert not [run for run in after["runs"] if run[0].startswith(kept.parent.name + "/")]
    assert len(after["runs"]) == 4 and len(after["tasks"]) == len(before["tasks"])  # the request stays, not kept
    assert not list(index_path(runs).parent.glob("*.tmp"))


def test_a_session_folder_that_cannot_be_read_is_left_out(runs):
    broken = next(runs.glob("*-small-test-plan"))
    (broken / "01-small-test-plan" / "record" / "approvals.jsonl").write_text("not json\n")
    rebuild(runs)
    assert rows(runs, "SELECT count(*) FROM sessions") == [(2,)]
    assert broken.name not in json.dumps(dump(runs))


def test_a_session_rebuilds_the_index_when_it_starts_and_when_a_kept_task_ends(write_plan, tmp_path):
    root = tmp_path / "runs"
    session = SessionFolder(root, kind=ASK)
    assert rows(root, "SELECT kind, active, requests FROM sessions") == [("ask", 1, 0)]
    run_task(write_plan(), FakeRunner(), approve, runs_root=root, session=session)
    assert rows(root, "SELECT folder FROM tasks") == [(f"{session.dir.name}/01-small-test-plan",)]
    final = session.close()
    assert rows(root, "SELECT folder, active FROM sessions") == [(final.name, 0)]  # the folder's final name
    # A task outside any session, and a tuning run, do not touch the index.
    index_path(root).unlink()
    SessionFolder(root, path=root / "tuning" / "t", index=False, kind=TUNING).close()
    assert not index_path(root).exists()


def test_query_experiments_answers_a_select_over_the_json_columns(ctx):
    result = query(ctx, "SELECT t.folder, r.configuration, r.seed, r.metrics->>'t90_ms' AS t90 FROM runs r "
                        "JOIN tasks t ON t.folder = r.task_folder WHERE r.params->>'INTERVAL' = 5000")  # fmt: skip
    lines = result.splitlines()
    assert lines[0] == "[2 rows]" and lines[1] == "folder | configuration | seed | t90"
    folder, configuration, seed, t90 = lines[2].split(" | ")
    assert folder.endswith("/01-small-test-plan") and (configuration, seed) == ("fast", "1") and float(t90) > 0
    # The path the index gives is the one read_file takes.
    report = HANDLERS["read_file"](ctx, {"path": f"sessions/{folder}/report.md", "limit": 5})
    assert "Small test plan" in report
    assert query(ctx, "SELECT title FROM tasks WHERE kept = 0").splitlines()[2:] == ["NULL", "NULL"]


def test_query_experiments_rebuilds_a_missing_index(ctx, runs):
    index_path(runs).unlink()
    assert query(ctx, "SELECT count(*) FROM runs").splitlines() == ["[1 rows]", "count(*)", "8"]


@pytest.mark.parametrize("sql", [
    "INSERT INTO runs (run_id) VALUES ('x')",
    "DELETE FROM runs",
    "UPDATE tasks SET status = 'completed'",
    "DROP TABLE runs",
    "CREATE TABLE notes (text TEXT)",
    "ATTACH DATABASE '/tmp/other.sqlite' AS other",
    "PRAGMA table_info(runs)",
    "PRAGMA query_only = 0",
    "SELECT * FROM pragma_table_info('runs')",
    "SELECT 1; SELECT 2",
    "SELECT 1; DELETE FROM runs",
    "WITH RECURSIVE n(x) AS (SELECT 1 UNION ALL SELECT x + 1 FROM n) SELECT count(*) FROM n",
    "SELECT load_extension('x')",
    "SELECT length(zeroblob(50000000))",
    "SELECT nothing FROM nowhere",
    "",
])  # fmt: skip
def test_query_experiments_refuses_everything_but_one_select(ctx, runs, sql):
    before = dump(runs)
    size = index_path(runs).stat().st_size
    with pytest.raises(ToolError):
        query(ctx, sql)
    assert dump(runs) == before and index_path(runs).stat().st_size == size
    assert sorted(p.name for p in index_path(runs).parent.iterdir() if p.is_file()) == ["index.sqlite"]


def test_query_experiments_caps_rows_and_time(ctx, monkeypatch):
    monkeypatch.setattr(tool, "MAX_ROWS", 3)
    lines = query(ctx, "SELECT run_id FROM runs").splitlines()
    assert len(lines) == 2 + 3 and "more exist, only the first 3 are shown" in lines[0]
    monkeypatch.setattr(tool, "MAX_SECONDS", 0.05)
    with pytest.raises(ToolError, match="stopped after 0.05 seconds"):
        query(ctx, "SELECT count(*) FROM runs a, runs b, runs c, runs d, runs e, runs f, runs g, runs h, runs i")


def test_sessions_reads_a_kept_task_of_another_session_and_nothing_else(ctx, runs):
    session = next(runs.glob("*-small-test-plan"))
    kept = f"sessions/{session.name}/01-small-test-plan"
    assert "record/" in HANDLERS["read_file"](ctx, {"path": kept})
    assert '"runs"' in HANDLERS["read_file"](ctx, {"path": f"{kept}/record/results.json"})
    found = HANDLERS["search_files"](ctx, {"path": kept, "pattern": "Small test plan", "glob": "report.md"})
    assert f"{kept}/report.md:" in found
    (session / "replies" / "r1" / "record").mkdir(parents=True)
    (session / "replies" / "r1" / "record" / "manifest.json").write_text("{}")
    for other in (".cache", "tuning"):  # even a folder there that looks like a kept task
        (runs / other / "c" / "record").mkdir(parents=True)
        (runs / other / "c" / "record" / "manifest.json").write_text("{}")
    for path in (
        f"{kept}/../session.md", f"{kept}/../../README.md", f"{kept}/record/../../trace.jsonl",
        f"sessions/{session.name}/session.md", f"sessions/{session.name}/trace.jsonl", f"sessions/{session.name}",
        f"sessions/{session.name}/replies", f"sessions/{session.name}/replies/r1/record/manifest.json",
        f"sessions/{session.name}/../{session.name}/01-small-test-plan/report.md",
        f"sessions/../runs/{session.name}/01-small-test-plan", "sessions/tuning/tune-1/plan/report.md",
        "sessions/tuning/tune-1", "sessions/tuning/c/record/manifest.json",
        "sessions/.cache/c/record/manifest.json", "sessions/.cache/tmp", "sessions",
        "sessions/", f"sessions/{session.name}/",
    ):  # fmt: skip
        for name in ("read_file", "search_files"):
            with pytest.raises(ToolError):
                HANDLERS[name](ctx, {"path": path})


def test_a_tuning_run_cannot_read_the_index_or_another_session(runs):
    """Its numbers must not depend on what the researcher ran before."""
    tuning = SessionFolder(runs, path=runs / "tuning" / "tune-2", index=False, kind=TUNING)
    task = Task(FakeRunner(), runs, session=tuning)
    ctx = ToolContext(task, ask=lambda q: "", review=approve)
    session = next(runs.glob("*-small-test-plan"))
    with pytest.raises(ToolError, match="tuning run"):
        query(ctx, "SELECT count(*) FROM runs")
    with pytest.raises(ToolError, match="tuning run"):
        HANDLERS["read_file"](ctx, {"path": f"sessions/{session.name}/01-small-test-plan/report.md"})
    hidden = Agent(task, ScriptedModel([]), ask=lambda q: "", review=approve)
    offered = Agent(Task(FakeRunner(), runs), ScriptedModel([]), ask=lambda q: "", review=approve)
    assert "query_experiments" not in {t["name"] for t in hidden.tool_specs}
    assert "query_experiments" in {t["name"] for t in offered.tool_specs}
