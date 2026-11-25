"""Task orchestration with FakeRunner: approval gate, statuses, limits, artifacts."""

from __future__ import annotations

import json
import subprocess

import pytest
from doubles.fake_runner import FakeClock, FakeRunner

from abc_harness.execution import runner as runner_module
from abc_harness.execution.figures import PLOT_IMAGE
from abc_harness.execution.limits import Budget
from abc_harness.execution.runner import RunnerError
from abc_harness.execution.task import run_task
from abc_harness.execution.trace import read_trace
from abc_harness.interfaces import cli
from abc_harness.planning.approval import NotApproved, read_decisions, require_approval
from abc_harness.planning.plan import load_plan
from abc_harness.simulators import SIMULATORS


def approve(plan):
    return "approve", ""


def reject(plan):
    return "reject", "not convinced"


def test_rejecting_starts_nothing(write_plan, tmp_path):
    runner = FakeRunner()
    result = run_task(write_plan(), runner, reject, runs_root=tmp_path / "runs")
    assert result.status == "rejected"
    assert runner.runs == [] and runner.exports == []
    assert not (result.artifact_dir / "workspace").exists()
    assert read_decisions(result.artifact_dir)[0].decision == "reject"
    assert all(r.status == "missing" for r in result.runs)
    assert (result.artifact_dir / "report.md").exists()


def test_approving_runs_every_planned_run_and_writes_artifacts(write_plan, tmp_path):
    runner = FakeRunner()
    result = run_task(write_plan(), runner, approve, runs_root=tmp_path / "runs")
    d = result.artifact_dir
    assert result.status == "completed"
    assert runner.runs == ["base__seed-1", "base__seed-2", "fast__seed-1", "fast__seed-2"]
    assert runner.cleanups == [result.task_id]
    assert result.runs[0].metrics == {"t90_ms": 440.0, "orphan_rate": 0.25}
    assert (d / "raw" / "fast__seed-2" / "stdout.txt").exists()
    assert "+  public static Random random = new Random(2L);" in (d / "changes" / "fast__seed-2.diff").read_text()
    manifest = json.loads((d / "manifest.json").read_text())
    assert manifest["simulator_revision"] == "fixture-revision"
    assert manifest["test_double"] is True
    assert "test double" in (d / "report.md").read_text()
    assert read_trace(d / "trace.jsonl")[-1]["event"] == "task_finished"


def test_approval_covers_only_the_approved_version(write_plan, tmp_path):
    runner = FakeRunner()
    result = run_task(write_plan(interval=30000, name="v1.toml"), runner, approve, runs_root=tmp_path / "runs")
    v1 = load_plan(write_plan(interval=30000, name="v1.toml")).version
    v2 = load_plan(write_plan(interval=60000, name="v2.toml")).version
    require_approval(result.artifact_dir, v1)
    with pytest.raises(NotApproved):
        require_approval(result.artifact_dir, v2)


def test_failed_and_unparsable_runs_make_a_partial_task(write_plan, tmp_path):
    runner = FakeRunner(behaviours={"base__seed-1": "fail", "fast__seed-1": "garbage"})
    result = run_task(write_plan(), runner, approve, runs_root=tmp_path / "runs")
    statuses = {r.run_id: r.status for r in result.runs}
    assert result.status == "partial"
    assert statuses == {"base__seed-1": "failed", "base__seed-2": "completed", "fast__seed-1": "failed",
                        "fast__seed-2": "completed"}  # fmt: skip
    report = (result.artifact_dir / "report.md").read_text()
    assert "base__seed-1 (failed)" in report


def test_time_limit_stops_the_task_and_reports_missing_runs(write_plan, tmp_path):
    clock = FakeClock()
    runner = FakeRunner(clock=clock, seconds_per_run=4)
    budget = Budget(time_limit_seconds=10, clock=clock)
    result = run_task(write_plan(), runner, approve, runs_root=tmp_path / "runs", budget=budget)
    statuses = [r.status for r in result.runs]
    assert result.status == "stopped_by_limit"
    assert statuses == ["completed", "completed", "timeout", "missing"]
    assert result.task_id in runner.cleanups
    events = [e["event"] for e in read_trace(result.artifact_dir / "trace.jsonl")]
    assert "limit_reached" in events
    assert "fast__seed-2 (missing)" in (result.artifact_dir / "report.md").read_text()


@pytest.mark.parametrize("limited", [False, True])
def test_failed_cleanup_still_writes_results_and_report(write_plan, tmp_path, limited):
    clock = FakeClock()
    runner = FakeRunner(cleanup_error="Cannot connect to the Docker daemon", clock=clock, seconds_per_run=4)
    budget = Budget(time_limit_seconds=10 if limited else 1800, clock=clock)
    result = run_task(write_plan(), runner, approve, runs_root=tmp_path / "runs", budget=budget)
    d = result.artifact_dir
    assert result.status == ("stopped_by_limit" if limited else "completed")
    manifest = json.loads((d / "manifest.json").read_text())
    assert manifest["status"] == result.status
    assert "Cannot connect to the Docker daemon" in manifest["cleanup_error"]
    assert json.loads((d / "results.json").read_text())[0]["status"] == "completed"
    assert "Container cleanup failed" in (d / "report.md").read_text()
    events = [e["event"] for e in read_trace(d / "trace.jsonl")]
    assert "cleanup_failed" in events and events[-1] == "task_finished"


def test_docker_cleanup_raises_when_the_daemon_is_unreachable(monkeypatch):
    def fake_docker(*args, check=True, timeout=None):
        return subprocess.CompletedProcess(["docker", *args], 1, "", "Cannot connect to the Docker daemon")

    monkeypatch.setattr(runner_module, "_docker", fake_docker)
    with pytest.raises(RunnerError, match="could not list"):
        runner_module.DockerRunner().cleanup("some-task")


def test_time_spent_waiting_for_the_researcher_does_not_count(write_plan, tmp_path):
    clock = FakeClock()

    def slow_approve(plan):
        clock.advance(3600)
        return "approve", ""

    budget = Budget(time_limit_seconds=10, clock=clock)
    result = run_task(write_plan(), FakeRunner(clock=clock), slow_approve, runs_root=tmp_path / "runs", budget=budget)
    assert result.status == "completed"
    manifest = json.loads((result.artifact_dir / "manifest.json").read_text())
    assert manifest["waiting_seconds"] == 3600
    assert manifest["active_seconds"] == 4


def test_end_of_input_counts_as_rejection(write_plan):
    def closed(_prompt):
        raise EOFError

    decision, _ = cli.prompt_decision(load_plan(write_plan()), read=closed, write=lambda _s: None)
    assert decision == "reject"


def test_empty_answer_approves(write_plan):
    decision, _ = cli.prompt_decision(load_plan(write_plan()), read=lambda _p: "  ", write=lambda _s: None)
    assert decision == "approve"


def test_cli_rejection_starts_no_container(write_plan, tmp_path, monkeypatch, capsys):
    # Before approval the harness may only read the image ID it pins into the plan.
    def inspect_only(cmd, **kwargs):
        if cmd[:3] != ["docker", "image", "inspect"]:
            raise AssertionError(f"subprocess called before approval: {cmd}")
        return subprocess.CompletedProcess(cmd, 0, "sha256:" + "a" * 64 + "\n", "")

    monkeypatch.setattr(subprocess, "run", inspect_only)
    answers = iter(["reject", ""])
    monkeypatch.setattr("builtins.input", lambda _prompt: next(answers))
    code = cli.main(["run", str(write_plan()), "--runs-dir", str(tmp_path / "runs"), "--runner", "docker"])
    out = capsys.readouterr().out
    assert code == 0
    assert "No simulation was run." in out
    assert "Artifacts: " in out


def test_the_task_keeps_the_versions_file_of_each_image_it_ran(write_plan, tmp_path):
    runner = FakeRunner()
    result = run_task(write_plan(), runner, approve, runs_root=tmp_path / "runs")
    images = json.loads((result.artifact_dir / "manifest.json").read_text())["images"]
    assert images == {"simblock": {"image_id": runner.image_info(SIMULATORS["simblock"].image_tag)["image_id"],
                                   "versions": "images/simblock.txt"},
                      "plot": {"image_id": runner.image_info(PLOT_IMAGE)["image_id"],
                               "versions": "images/plot.txt"}}  # the metric script ran in the plot image  # fmt: skip
    assert "## python" in (result.artifact_dir / "images" / "simblock.txt").read_text()


def test_an_image_without_a_versions_file_is_noted_not_fatal(write_plan, tmp_path):
    class OldImages(FakeRunner):
        def export(self, image, image_path, dest):
            if image_path.endswith("versions.txt"):
                raise RunnerError("no such file")
            super().export(image, image_path, dest)

    result = run_task(write_plan(), OldImages(), approve, runs_root=tmp_path / "runs")
    assert result.status == "completed"
    assert json.loads((result.artifact_dir / "manifest.json").read_text())["images"]["simblock"]["versions"] is None


def test_a_plan_pins_no_image_and_the_manifest_records_the_one_used(write_plan, tmp_path):
    runner = FakeRunner()
    shown = []
    result = run_task(write_plan(), runner, lambda p: (shown.append(p.render()), ("approve", ""))[1],
                      runs_root=tmp_path / "runs")  # fmt: skip
    image_id = runner.image_info(SIMULATORS["simblock"].image_tag)["image_id"]
    assert result.status == "completed"
    assert "Execution image" not in shown[0]
    assert "execution_image" not in json.loads((result.artifact_dir / "plan.json").read_text())
    assert set(runner.images) == {image_id}
    assert json.loads((result.artifact_dir / "manifest.json").read_text())["image_id"] == image_id


def test_rebuilding_the_image_keeps_the_plan_version(write_plan, tmp_path):
    runner = FakeRunner()
    first = run_task(write_plan(), runner, approve, runs_root=tmp_path / "runs")
    runner.rebuild(SIMULATORS["simblock"].image_tag)
    second = run_task(write_plan(), runner, approve, runs_root=tmp_path / "runs")
    v1, v2 = (read_decisions(r.artifact_dir)[0].plan_version for r in (first, second))
    assert v1 == v2


def test_a_rebuild_after_approval_does_not_change_what_runs(write_plan, tmp_path):
    runner = FakeRunner()
    approved_id = runner.image_info(SIMULATORS["simblock"].image_tag)["image_id"]

    def approve_then_rebuild(plan):
        runner.rebuild(SIMULATORS["simblock"].image_tag)
        return "approve", ""

    result = run_task(write_plan(), runner, approve_then_rebuild, runs_root=tmp_path / "runs")
    assert result.status == "completed"
    assert set(runner.images) == {approved_id}


def test_rerunning_a_saved_plan_keeps_its_version_and_uses_the_current_image(write_plan, tmp_path):
    runner = FakeRunner()
    first = run_task(write_plan(), runner, approve, runs_root=tmp_path / "runs")
    runner.rebuild(SIMULATORS["simblock"].image_tag)
    current_id = runner.image_info(SIMULATORS["simblock"].image_tag)["image_id"]
    again = run_task(first.artifact_dir / "plan.json", runner, approve, runs_root=tmp_path / "runs")
    assert read_decisions(again.artifact_dir)[0].plan_version == read_decisions(first.artifact_dir)[0].plan_version
    assert runner.images[-1] == current_id


def test_an_old_plan_that_pins_an_image_still_loads_and_runs_the_current_one(write_plan, tmp_path):
    runner = FakeRunner()
    old = tmp_path / "old-plan.json"
    old.write_text(json.dumps({**load_plan(write_plan()).data, "execution_image": "sha256:" + "a" * 64}))
    result = run_task(old, runner, approve, runs_root=tmp_path / "runs")
    assert result.status == "completed"
    assert set(runner.images) == {runner.image_info(SIMULATORS["simblock"].image_tag)["image_id"]}


def test_an_executed_task_is_checked_when_it_ends(write_plan, tmp_path):
    from abc_harness.interfaces.console import task_summary

    result = run_task(write_plan(), FakeRunner(), approve, runs_root=tmp_path / "runs")
    check = json.loads((result.artifact_dir / "trace_check.json").read_text())
    assert check["verdict"] == "PASS" and check["exit_code"] == 0
    assert "NOTE: measurements come from a test double." in check["lines"]
    summary = "\n".join(task_summary(result.artifact_dir))
    assert "Evidence check: PASS (" in summary and "measurements checked" in summary
    # The check reads the artifacts and changes none: running it again by hand gives the same verdict.
    from abc_harness.execution.trace_check import check_task
    assert check_task(result.artifact_dir) == (0, check["lines"])


def test_a_task_that_ran_nothing_is_not_checked(write_plan, tmp_path):
    result = run_task(write_plan(), FakeRunner(), reject, runs_root=tmp_path / "runs")
    assert not (result.artifact_dir / "trace_check.json").exists()


def test_the_summary_shows_what_a_failed_check_found(write_plan, tmp_path):
    from abc_harness.interfaces.console import task_summary

    result = run_task(write_plan(), FakeRunner(), approve, runs_root=tmp_path / "runs")
    check = {"verdict": "FAIL", "exit_code": 1, "lines": [
        "PASS: trace.jsonl and approvals.jsonl: 4 recorded starts checked",
        "FAIL: raw/base__seed-1/t90_ms: raw value 440.0 differs from results.json (441.0)"]}  # fmt: skip
    (result.artifact_dir / "trace_check.json").write_text(json.dumps(check))
    summary = task_summary(result.artifact_dir)
    assert "Evidence check: FAIL; details in trace_check.json" in summary
    assert "  FAIL: raw/base__seed-1/t90_ms: raw value 440.0 differs from results.json (441.0)" in summary


def test_image_versions_writes_each_image_and_keeps_the_intro(tmp_path):
    from abc_harness.interfaces.cli import write_image_versions

    out = tmp_path / "image-versions.md"
    out.write_text("# Image versions\n\nIntro for researchers.\n\nNot generated yet.\n")
    assert write_image_versions(out, FakeRunner()) == 0
    text = out.read_text()
    assert text.startswith("# Image versions\n\nIntro for researchers.\n\nGenerated by `abc-harness image versions`")
    assert "Not generated yet." not in text and "## simblock" in text and "## plot" in text and "fake==1.0" in text
    assert write_image_versions(out, FakeRunner()) == 0 and out.read_text().count("Intro for researchers.") == 1
