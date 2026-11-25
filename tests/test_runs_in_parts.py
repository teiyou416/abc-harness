"""Runs in parts (M7): run_plan selects configurations and seeds, nothing runs twice, plan_status shows what is
left, changed edited source is validated again before it runs, and a task may run up to MAX_PLANS plans."""

from __future__ import annotations

import json

from doubles.scripted_model import ScriptedModel, last_tool_result, text_turn, tool_turn, write_metrics
from test_agent import decisions, plan_input
from test_agent import run as run_simblock
from test_edits import STRATEGY, edit_plan
from test_edits import run as run_blocksim
from test_trace_check import check

from abc_harness.execution.task import MAX_PLANS


def version_of(messages, nth=-1):
    """The plan_version of the nth propose_plan result so far."""
    found = [json.loads(m["content"][0]["content"])["plan_version"] for m in messages
             if m["role"] == "user" and isinstance(m["content"], list)
             and str(m["content"][0].get("content", "")).startswith('{"plan_version"')]  # fmt: skip
    return found[nth]


def run_part(nth=-1, **selection):
    return lambda m: tool_turn("run_plan", {"plan_version": version_of(m, nth), **selection})


def said(model, call):
    return model.calls[call][-1]["content"][0]["content"]


def test_a_pilot_then_the_rest_runs_each_run_once(tmp_path):
    model = ScriptedModel([
        tool_turn("propose_plan", plan_input()), write_metrics(),
        run_part(seeds=[1]),
        lambda m: tool_turn("plan_status", {}),
        run_part(),
        text_turn("Done."),
    ])  # fmt: skip
    result, runner = run_simblock(model, decisions(("approve", "")), tmp_path)
    assert result.status == "completed", result.stop_reason
    assert runner.runs == ["slow__seed-1", "fast__seed-1", "slow__seed-2", "fast__seed-2"]
    pilot = json.loads(said(model, 3))
    assert pilot["task_status"] == "partial" and pilot["configurations"]["fast"]["not_run"] == ["fast__seed-2"]
    status = json.loads(said(model, 4))
    assert status["configurations"]["slow"]["completed_runs"] == 1 and status["plans_run"] == f"1 of {MAX_PLANS}"
    assert check(result.artifact_dir) == 0


def test_a_task_that_stops_after_a_pilot_is_partial_with_the_rest_missing(tmp_path):
    model = ScriptedModel([tool_turn("propose_plan", plan_input()), write_metrics(),
                           run_part(configurations=["fast"], seeds=[2]), text_turn("Enough.")])  # fmt: skip
    result, runner = run_simblock(model, decisions(("approve", "")), tmp_path)
    assert result.status == "partial" and runner.runs == ["fast__seed-2"]
    assert sorted(r.run_id for r in result.runs if r.status == "missing") == ["fast__seed-1", "slow__seed-1",
                                                                              "slow__seed-2"]  # fmt: skip
    assert check(result.artifact_dir) == 0


def test_a_selection_outside_the_plan_is_refused(tmp_path):
    model = ScriptedModel([
        tool_turn("propose_plan", plan_input()), write_metrics(),
        run_part(configurations=["medium"]), run_part(seeds=[9]),
        lambda m: text_turn("stop"),
    ])  # fmt: skip
    _, runner = run_simblock(model, decisions(("approve", "")), tmp_path)
    assert "has no configuration medium" in said(model, 3) and "has no seed 9" in said(model, 4)
    assert runner.runs == []


def test_changed_source_is_validated_again_before_it_runs(tmp_path):
    steps = [
        tool_turn("propose_plan", edit_plan()),
        tool_turn("write_file", {"path": STRATEGY, "content": "SELFISH = True\n"}),
        write_metrics("blocksim"),
        run_part(seeds=[1]),
        tool_turn("edit_file", {"path": STRATEGY, "old_text": "True", "new_text": "True  # tuned\n"}),
        run_part(),
        text_turn("Done."),
    ]
    result, runner, _ = run_blocksim(steps, tmp_path)
    assert result.status == "completed", result.stop_reason
    validations = [r for r in runner.runs if r.startswith("validation-")]
    assert len(validations) == 2 and runner.runs.index(validations[1]) > runner.runs.index("selfish__seed-1")
    sources = {r.run_id: r.source_sha256 for r in result.runs}
    assert sources["selfish__seed-1"] != sources["selfish__seed-2"] and sources["honest__seed-1"] is None
    d = result.artifact_dir
    assert len(list((d / "changes").glob("edits-*.diff"))) == 2
    assert check(d) == 0


def second_plan(**overrides):
    return {**plan_input(), "configurations": [{"name": "huge", "params": {"INTERVAL": 1000}}], **overrides}


def test_a_second_approved_plan_runs_in_the_same_task(tmp_path):
    model = ScriptedModel([
        tool_turn("propose_plan", plan_input()), write_metrics(), run_part(),
        tool_turn("propose_plan", second_plan()), run_part(),
        text_turn("Done."),
    ])  # fmt: skip
    result, runner = run_simblock(model, decisions(("approve", ""), ("approve", "")), tmp_path)
    assert result.status == "completed", result.stop_reason
    assert runner.runs[-2:] == ["huge__seed-1", "huge__seed-2"]
    d = result.artifact_dir
    manifest = json.loads((d / "manifest.json").read_text())
    assert len(manifest["executed_plans"]) == 2
    assert {r["plan_version"] for r in json.loads((d / "results.json").read_text())} == set(manifest["executed_plans"])
    assert "the last of 2 plans this task ran" in (d / "report.md").read_text()
    assert check(d) == 0


def test_a_later_plan_may_not_reuse_a_configuration_name(tmp_path):
    model = ScriptedModel([
        tool_turn("propose_plan", plan_input()), write_metrics(), run_part(),
        tool_turn("propose_plan", plan_input(seeds=(3, 4))), run_part(),
        lambda m: text_turn("stop"),
    ])  # fmt: skip
    _, runner = run_simblock(model, decisions(("approve", ""), ("approve", "")), tmp_path)
    assert "were used by an earlier plan of this task" in said(model, 5) and len(runner.runs) == 4


def test_a_task_runs_at_most_four_plans(tmp_path):
    steps = [tool_turn("propose_plan", plan_input()), write_metrics(), run_part()]
    for i in range(MAX_PLANS - 1):
        steps += [tool_turn("propose_plan", second_plan(configurations=[{"name": f"extra{i}"}])), run_part()]
    steps += [tool_turn("propose_plan", second_plan(configurations=[{"name": "one-too-many"}])),
              lambda m: text_turn(last_tool_result(m)["content"])]  # fmt: skip
    model = ScriptedModel(steps)
    result, _ = run_simblock(model, decisions(*[("approve", "")] * (MAX_PLANS + 1)), tmp_path)
    assert f"already ran {MAX_PLANS} plans" in said(model, len(steps) - 1)
    assert len(json.loads((result.artifact_dir / "manifest.json").read_text())["executed_plans"]) == MAX_PLANS
