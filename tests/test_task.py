"""Task orchestration with FakeRunner: approval gate, statuses, limits, artifacts."""

from __future__ import annotations

import json
import subprocess

import pytest
from doubles.fake_runner import FakeClock, FakeRunner

from abc_harness.execution import raw_archive
from abc_harness.execution import runner as runner_module
from abc_harness.execution.limits import Budget
from abc_harness.execution.runner import RunnerError
from abc_harness.execution.task import run_task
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
    # Nothing ran, so the task has no folder: its report and answer live in session.md only.
    assert result.folder is None and "Task without an executed plan" in result.report
    assert next(e for e in result.events if e["event"] == "plan_decision")["decision"] == "reject"
    assert all(r.status == "missing" for r in result.runs)
    assert not (tmp_path / "runs" / ".cache" / "tmp").exists() or not any((tmp_path / "runs" / ".cache" / "tmp").iterdir())
    session = result.trace_path.parent
    assert (session / "session.md").is_file() and [p.name for p in session.iterdir() if p.is_dir()] == []


def test_approving_runs_every_planned_run_and_writes_artifacts(write_plan, tmp_path):
    runner = FakeRunner()
    result = run_task(write_plan(), runner, approve, runs_root=tmp_path / "runs")
    d, rec = result.folder, result.folder / "record"
    assert result.status == "completed"
    assert runner.runs == ["base__seed-1", "base__seed-2", "fast__seed-1", "fast__seed-2"]
    assert runner.cleanups == [result.task_id]
    assert result.runs[0].metrics == {"t90_ms": 440.0, "orphan_rate": 0.25}
    assert "raw/fast__seed-2/stdout.txt" in raw_archive.members(rec) and not (rec / "raw").exists()
    assert "in [record/raw.tar.gz](record/raw.tar.gz)" in (d / "report.md").read_text()
    assert "tar -xzf record/raw.tar.gz -C record raw/<run_id>" in (d / "report.md").read_text()
    runs_diff = (rec / "code" / "runs.diff").read_text()
    assert "### fast__seed-2\n" in runs_diff and "+  public static Random random = new Random(2L);" in runs_diff
    manifest = json.loads((rec / "manifest.json").read_text())
    assert manifest["simulator_revision"] == "fixture-revision"
    assert manifest["test_double"] is True
    assert "test double" in (d / "report.md").read_text()
    assert result.events[-1]["event"] == "task_finished"
    # The task folder holds only what was kept; the working files went with the task.
    assert sorted(p.name for p in d.iterdir()) == ["record", "report.md"]
    assert sorted(p.name for p in rec.iterdir()) == ["approvals.jsonl", "code", "manifest.json", "plans",
                                                     "raw.tar.gz", "results.json"]
    # The session folder is named by its start time and, once it ends, the first approved plan's title.
    assert d.name.startswith("01-") and d.parent.name.endswith(d.name.removeprefix("01-"))
    assert (d.parent / "session.md").is_file() and (d.parent / "trace.jsonl").is_file()
    assert not any((tmp_path / "runs" / ".cache" / "tmp").iterdir())


def test_approval_covers_only_the_approved_version(write_plan, tmp_path):
    runner = FakeRunner()
    result = run_task(write_plan(interval=30000, name="v1.toml"), runner, approve, runs_root=tmp_path / "runs")
    v1 = load_plan(write_plan(interval=30000, name="v1.toml")).version
    v2 = load_plan(write_plan(interval=60000, name="v2.toml")).version
    require_approval(result.folder / "record", v1)
    with pytest.raises(NotApproved):
        require_approval(result.folder / "record", v2)
    with pytest.raises(NotApproved):
        require_approval(None, v1)  # a task without a folder has no approval


def test_failed_and_unparsable_runs_make_a_partial_task(write_plan, tmp_path):
    runner = FakeRunner(behaviours={"base__seed-1": "fail", "fast__seed-1": "garbage"})
    result = run_task(write_plan(), runner, approve, runs_root=tmp_path / "runs")
    statuses = {r.run_id: r.status for r in result.runs}
    assert result.status == "partial"
    assert statuses == {"base__seed-1": "failed", "base__seed-2": "completed", "fast__seed-1": "failed",
                        "fast__seed-2": "completed"}  # fmt: skip
    report = (result.folder / "report.md").read_text()
    assert "base__seed-1 (failed)" in report


def test_a_run_whose_sandbox_is_lost_fails_alone_and_the_rest_run(write_plan, tmp_path):
    runner = FakeRunner(behaviours={"base__seed-2": "lost"})
    result = run_task(write_plan(), runner, approve, runs_root=tmp_path / "runs")
    statuses = {r.run_id: r.status for r in result.runs}
    assert result.status == "partial", result.stop_reason
    assert statuses == {"base__seed-1": "completed", "base__seed-2": "failed", "fast__seed-1": "completed",
                        "fast__seed-2": "completed"}  # fmt: skip
    lost = next(r for r in result.runs if r.run_id == "base__seed-2")
    assert lost.error.startswith("the run's sandbox stopped before the run finished") and "SandboxTimeoutError" in lost.error
    assert not (tmp_path / "runs" / ".cache" / "tmp" / result.task_id).exists()


def test_time_limit_stops_the_task_and_reports_missing_runs(write_plan, tmp_path):
    clock = FakeClock()
    runner = FakeRunner(clock=clock, seconds_per_run=4)
    budget = Budget(time_limit_seconds=10, clock=clock)
    result = run_task(write_plan(), runner, approve, runs_root=tmp_path / "runs", budget=budget)
    statuses = [r.status for r in result.runs]
    assert result.status == "stopped_by_limit"
    assert statuses == ["completed", "completed", "timeout", "missing"]
    assert result.task_id in runner.cleanups
    events = [e["event"] for e in result.events]
    assert "limit_reached" in events
    assert "fast__seed-2 (missing)" in (result.folder / "report.md").read_text()


@pytest.mark.parametrize("limited", [False, True])
def test_failed_cleanup_still_writes_results_and_report(write_plan, tmp_path, limited):
    clock = FakeClock()
    runner = FakeRunner(cleanup_error="Cannot connect to the Docker daemon", clock=clock, seconds_per_run=4)
    budget = Budget(time_limit_seconds=10 if limited else 1800, clock=clock)
    result = run_task(write_plan(), runner, approve, runs_root=tmp_path / "runs", budget=budget)
    d = result.folder
    assert result.status == ("stopped_by_limit" if limited else "completed")
    manifest = json.loads((d / "record" / "manifest.json").read_text())
    assert manifest["status"] == result.status
    assert "Cannot connect to the Docker daemon" in manifest["cleanup_error"]
    assert json.loads((d / "record" / "results.json").read_text())["runs"][0]["status"] == "completed"
    assert "Container cleanup failed" in (d / "report.md").read_text()
    events = [e["event"] for e in result.events]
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
    manifest = json.loads((result.folder / "record" / "manifest.json").read_text())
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
    code = cli.main(["run", str(write_plan()), "--runs-dir", str(tmp_path / "runs"), "--runner", "docker", "--dev"])
    out = capsys.readouterr().out
    assert code == 0
    # A rejected plan ran nothing, so the task is not kept: its session folder holds only session.md and the trace.
    assert "Not kept" in out
    sessions = [p for p in (tmp_path / "runs").iterdir() if p.is_dir() and not p.name.startswith(".")]
    assert len(sessions) == 1 and sorted(p.name for p in sessions[0].iterdir()) == ["session.md", "trace.jsonl"]
    assert (tmp_path / "runs" / "README.md").is_file()


def test_the_task_keeps_the_versions_file_of_each_image_it_ran(write_plan, tmp_path):
    runner = FakeRunner()
    result = run_task(write_plan(), runner, approve, runs_root=tmp_path / "runs")
    images = json.loads((result.folder / "record" / "manifest.json").read_text())["images"]
    # the metric script ran in the analysis environment of the same run image; the manifest keeps the versions file
    assert list(images) == ["simblock"]
    assert images["simblock"]["image_id"] == runner.image_info(SIMULATORS["simblock"].image_tag)["image_id"]
    assert "## python" in images["simblock"]["versions"]


def test_a_second_task_takes_image_exports_from_the_cache(write_plan, tmp_path):
    runner = FakeRunner()
    first = run_task(write_plan(), runner, approve, runs_root=tmp_path / "runs")
    exported = list(runner.exports)
    runner.exports.clear()
    second = run_task(write_plan(), runner, approve, runs_root=tmp_path / "runs")
    assert exported and runner.exports == []
    assert second.status == "completed"
    assert second.manifest["simulator_revision"] == first.manifest["simulator_revision"]
    assert second.manifest["images"] == first.manifest["images"]


def test_the_first_sandbox_command_of_a_later_task_exports_nothing(tmp_path):
    from abc_harness.execution.task import Task

    runner = FakeRunner()
    first = Task(runner, tmp_path / "runs")
    first.playground("true", 60)
    assert {p for p in runner.exports if not p.endswith("versions.txt")} == {
        s.source_path_in_image for s in SIMULATORS.values()}
    runner.exports.clear()
    second = Task(runner, tmp_path / "runs")
    second.playground("true", 60)
    assert runner.exports == []
    for name in SIMULATORS:
        original = second.workspace.originals_dir / name
        assert sorted(p.relative_to(original) for p in original.rglob("*")) == sorted(
            p.relative_to(first.workspace.originals_dir / name) for p in (first.workspace.originals_dir / name).rglob("*"))


def test_an_image_without_a_versions_file_is_noted_not_fatal(write_plan, tmp_path):
    class OldImages(FakeRunner):
        def export(self, image, image_path, dest):
            if image_path.endswith("versions.txt"):
                raise RunnerError("no such file")
            super().export(image, image_path, dest)

    result = run_task(write_plan(), OldImages(), approve, runs_root=tmp_path / "runs")
    assert result.status == "completed"
    assert json.loads((result.folder / "record" / "manifest.json").read_text())["images"]["simblock"]["versions"] is None


def test_a_plan_pins_no_image_and_the_manifest_records_the_one_used(write_plan, tmp_path):
    runner = FakeRunner()
    shown = []
    result = run_task(write_plan(), runner, lambda p: (shown.append(p.render()), ("approve", ""))[1],
                      runs_root=tmp_path / "runs")  # fmt: skip
    image_id = runner.image_info(SIMULATORS["simblock"].image_tag)["image_id"]
    assert result.status == "completed"
    assert "Execution image" not in shown[0]
    plan_file = result.folder / "record" / "plans" / f"{result.manifest['plan_version'][:12]}.json"
    assert "execution_image" not in json.loads(plan_file.read_text())
    assert set(runner.images) == {image_id}
    assert json.loads((result.folder / "record" / "manifest.json").read_text())["image_id"] == image_id


def test_rebuilding_the_image_keeps_the_plan_version(write_plan, tmp_path):
    runner = FakeRunner()
    first = run_task(write_plan(), runner, approve, runs_root=tmp_path / "runs")
    runner.rebuild(SIMULATORS["simblock"].image_tag)
    second = run_task(write_plan(), runner, approve, runs_root=tmp_path / "runs")
    v1, v2 = (read_decisions(r.folder / "record")[0].plan_version for r in (first, second))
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
    saved = first.folder / "record" / "plans" / f"{first.manifest['plan_version'][:12]}.json"
    again = run_task(saved, runner, approve, runs_root=tmp_path / "runs")
    assert read_decisions(again.folder / "record")[0].plan_version == read_decisions(first.folder / "record")[0].plan_version
    assert runner.images[-1] == current_id


def test_image_versions_writes_each_image_and_keeps_the_intro(tmp_path):
    from abc_harness.interfaces.cli import write_image_versions

    out = tmp_path / "image-versions.md"
    out.write_text("# Image versions\n\nIntro for researchers.\n\nNot generated yet.\n")
    assert write_image_versions(out, FakeRunner()) == 0
    text = out.read_text()
    assert text.startswith("# Image versions\n\nIntro for researchers.\n\nGenerated by `abc-harness image versions`")
    assert "Not generated yet." not in text and "## simblock" in text and "## playground" in text and "fake==1.0" in text
    assert write_image_versions(out, FakeRunner()) == 0 and out.read_text().count("Intro for researchers.") == 1
