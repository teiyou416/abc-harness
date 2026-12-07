"""Tuning runs: the script's approval is recorded as its own, and unscored tasks count as 0."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from doubles.fake_runner import FakeRunner

from abc_harness.execution.task import run_task
from abc_harness.interfaces.terminal.tuning import (
    DECIDED_BY,
    load_tasks,
    run_tuning,
    select_tasks,
    summary_markdown,
    tuning_approver,
)
from abc_harness.planning.approval import read_decisions


def test_the_script_approval_names_the_tuning_script_in_the_record_trace_and_report(write_plan, tmp_path):
    result = run_task(write_plan(), FakeRunner(), tuning_approver(), runs_root=tmp_path / "runs")
    assert result.status == "completed"
    assert read_decisions(result.folder / "record")[-1].decided_by == DECIDED_BY
    decisions = [e for e in result.events if e["event"] == "plan_decision"]
    assert decisions[-1]["decided_by"] == DECIDED_BY
    assert f"Approved by {DECIDED_BY}, not by the researcher" in (result.folder / "report.md").read_text()


def test_a_researcher_approval_adds_no_approver_line(write_plan, tmp_path):
    result = run_task(write_plan(), FakeRunner(), lambda plan: ("approve", ""), runs_root=tmp_path / "runs")
    assert read_decisions(result.folder / "record")[-1].decided_by == "researcher"
    assert "Approved by" not in (result.folder / "report.md").read_text()


def _task_dir(root, name, calls):
    """A tuning task's folder in its run's session folder, which holds the run's trace."""
    task_dir = root / name
    (task_dir / "record").mkdir(parents=True)
    (task_dir / "record" / "manifest.json").write_text(json.dumps({"task_id": name}))
    events = [{"event": "model_call", "model": "claude-sonnet-5-5",
               "usage": {"input_tokens": 100, "cache_read_input_tokens": 900, "output_tokens": 50}}] * calls
    events.append({"event": "compaction", "usage": {"input_tokens": 10, "output_tokens": 5}})
    events.append({"event": "tool_call", "tool": "make_figure", "is_error": True})
    events.append({"event": "task_finished", "status": "completed", "stop_reason": "done", "active_seconds": 120.0})
    with (root / "trace.jsonl").open("a") as f:
        f.write("".join(json.dumps({**e, "task_id": name}) + "\n" for e in events))
    return task_dir


def test_run_tuning_scores_an_unjudged_task_as_zero_and_keeps_every_row(tmp_path):
    tasks = [{"id": "P1", "kind": "parameter", "request": "a"}, {"id": "C1", "kind": "code", "request": "b"}]
    dirs = {"a": _task_dir(tmp_path, "t1", 2), "b": _task_dir(tmp_path, "t2", 3)}
    judgments = {"t1": ({"status": "scored", "score": 8}, ""), "t2": (None, "this task executed no plan")}
    out = tmp_path / "tuning" / "run"
    rows = run_tuning(tasks, lambda t: dirs[t["request"]], lambda _t, d: judgments[d.name], out,
                      {"run_id": "run", "model": "claude-sonnet-5-5"},
                      write=lambda line: None)  # fmt: skip
    assert [(r["score"], r["scored"]) for r in rows] == [(8, True), (0, False)]
    assert rows[1]["score_note"] == "this task executed no plan"
    assert rows[0]["model_calls"] == 3 and rows[0]["input_tokens"] == 2010 and rows[0]["output_tokens"] == 105
    assert rows[0]["cost_jpy"] > 0 and rows[0]["cost_unpriced"] == []
    assert len((out / "results.jsonl").read_text().splitlines()) == 2
    summary = (out / "summary.md").read_text()
    assert rows[0]["tool_errors"] == 1
    assert "| **Mean** | | | **4.0** | 4 | 1.0 |" in summary and "0 (this task executed no plan)" in summary
    assert "Mean score by kind: parameter 8.0 (1) · code 0.0 (1)" in summary


def test_a_question_task_gets_its_task_and_needs_a_reference(tmp_path):
    tasks = [{"id": "Q1", "kind": "question", "request": "a", "reference": "points"}]
    seen = []
    run_tuning(tasks, lambda _r: _task_dir(tmp_path, "t1", 1),
               lambda t, d: seen.append(t["reference"]) or ({"status": "scored", "score": 9}, ""),
               tmp_path / "out", {"run_id": "run"}, write=lambda line: None)  # fmt: skip
    assert seen == ["points"]
    assert "scored on answer_quality" in (tmp_path / "out" / "summary.md").read_text()
    bad = tmp_path / "tasks.toml"
    bad.write_text('[[tasks]]\nid = "Q1"\nkind = "question"\nrequest = "a"\n')
    with pytest.raises(ValueError, match="reference"):
        load_tasks(bad)


def test_summary_of_no_rows_has_no_mean():
    assert "Mean" not in summary_markdown([], {"run_id": "x"})


def test_the_tuning_tasks_file_loads():
    tasks = load_tasks(Path("examples/tuning/testset_1.toml"))
    assert [t["id"] for t in tasks] == ["Q1", "Q2", "Q3", "Q4", "Q5", "Q6", "P1", "P2", "P3", "C1", "C2"]
    assert {t["kind"] for t in tasks} == {"question", "parameter", "code"}
    old = {t["id"]: t for t in load_tasks(Path("examples/tuning/tasks.toml"))}  # test set 0, for reference
    assert all(old[t["id"]] == t for t in tasks if t["id"] in old)  # its five tasks are unchanged


def test_a_cny_priced_model_costs_yen_in_the_tuning_summary_not_zero(tmp_path):
    tasks = [{"id": "a", "request": "q"}]
    task_dir = _task_dir(tmp_path, "t1", 2)
    lines = (tmp_path / "trace.jsonl").read_text().splitlines()
    (tmp_path / "trace.jsonl").write_text("\n".join(line.replace("claude-sonnet-5-5", "deepseek-v4-pro")
                                                    for line in lines) + "\n")
    rows = run_tuning(tasks, lambda _r: task_dir, lambda _t, d: ({"status": "scored", "score": 7}, ""),
                      tmp_path / "out", {"run_id": "run", "model": "deepseek-v4-pro"}, write=lambda line: None)
    assert rows[0]["cost_jpy"] > 0 and "Cost (JPY)" in (tmp_path / "out" / "summary.md").read_text()


def test_only_takes_task_ids_and_mode_takes_whole_kinds_in_file_order():
    tasks = load_tasks(Path("examples/tuning/testset_1.toml"))
    ids = lambda only=None, mode=None: [t["id"] for t in select_tasks(tasks, only, mode)]
    assert ids(mode=["easy"]) == ["Q1", "Q2", "Q3", "Q4", "Q5", "Q6"]
    assert ids(mode=["medium"]) == ["P1", "P2", "P3"] and ids(mode=["HARD"]) == ["C1", "C2"]
    assert ids(["C2", "p1"], ["easy"]) == ["Q1", "Q2", "Q3", "Q4", "Q5", "Q6", "P1", "C2"]
    assert len(ids()) == 11 and ids(mode=["all"]) == ids() == ids(["C1"], ["all"])  # every task
    with pytest.raises(ValueError, match="no tuning task X9 .*use --mode"):
        select_tasks(tasks, ["X9"])
    with pytest.raises(ValueError, match="no tuning task code"):
        select_tasks(tasks, ["code"])  # kinds go through --mode
    with pytest.raises(ValueError, match="no mode extreme"):
        select_tasks(tasks, None, ["extreme"])
