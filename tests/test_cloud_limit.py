"""The cloud spend limit: a cloud runner's estimated spend is charged to the task and stops it at the limit."""

from __future__ import annotations

import json
from datetime import datetime

import pytest
from doubles.fake_modal import FakeModal
from doubles.fake_runner import FakeRunner

from abc_harness.execution.limits import Budget, LimitReached
from abc_harness.execution.modal_runner import ModalRunner, estimated_usd
from abc_harness.execution.task import run_task
from abc_harness.execution.trace import read_trace
from abc_harness.interfaces.console import cloud_usd_this_month, task_summary
from abc_harness.simulators import SIMULATORS


class SpendingRunner(FakeRunner):
    """A FakeRunner that spends `usd_per_run` on every simulation run, as a cloud runner would."""

    def __init__(self, usd_per_run: float, already_spent: float = 0.0, **kwargs) -> None:
        super().__init__(**kwargs)
        self.usd_per_run = usd_per_run
        self.spent_usd = already_spent
        self.name = "modal"

    def run(self, *args, **kwargs):
        self.spent_usd += self.usd_per_run
        return super().run(*args, **kwargs)


def approve(plan):
    return "approve", ""


def test_the_budget_stops_at_the_cloud_limit():
    budget = Budget(cloud_limit_usd=0.5)
    budget.cloud_usd = 0.49
    budget.check_cloud()
    budget.cloud_usd = 0.5
    with pytest.raises(LimitReached, match=r"cloud_spend limit reached: an estimated \$0.50 of \$0.50"):
        budget.check_cloud()


def test_a_task_stops_at_its_cloud_limit_and_keeps_its_finished_runs(write_plan, tmp_path):
    runner = SpendingRunner(usd_per_run=0.1)
    result = run_task(write_plan(), runner, approve, runs_root=tmp_path / "runs", budget=Budget(cloud_limit_usd=0.25))
    assert result.status == "stopped_by_limit" and "cloud_spend" in result.stop_reason
    assert [r.status for r in result.runs].count("completed") == 3 and len(runner.runs) == 3
    manifest = json.loads((result.artifact_dir / "manifest.json").read_text())
    assert manifest["cloud_usd"] == pytest.approx(0.3) and manifest["limits"]["cloud_limit_usd"] == 0.25
    events = read_trace(result.artifact_dir / "trace.jsonl")
    assert sum(e["event"] == "cloud_cost" for e in events) == 3
    assert any(e["event"] == "limit_reached" and e["limit"] == "cloud_spend" for e in events)
    assert result.task_id in runner.cleanups
    assert "estimated cloud spend $0.3000" in (result.artifact_dir / "report.md").read_text()
    assert any(line.startswith("Cloud: an estimated $0.3000 of $0.25") for line in task_summary(result.artifact_dir))


def test_a_shared_runner_charges_each_task_only_its_own_spend(write_plan, tmp_path):
    runner = SpendingRunner(usd_per_run=0.01, already_spent=5.0)
    result = run_task(write_plan(), runner, approve, runs_root=tmp_path / "runs", budget=Budget(cloud_limit_usd=1.0))
    assert result.status == "completed"
    assert json.loads((result.artifact_dir / "manifest.json").read_text())["cloud_usd"] == pytest.approx(0.04)


def test_docker_spends_nothing_and_says_nothing_about_the_cloud(write_plan, tmp_path):
    result = run_task(write_plan(), FakeRunner(), approve, runs_root=tmp_path / "runs")
    manifest = json.loads((result.artifact_dir / "manifest.json").read_text())
    assert manifest["cloud_usd"] == 0 and manifest["runner"] == "docker"
    assert "cloud spend" not in (result.artifact_dir / "report.md").read_text()
    assert not any(line.startswith("Cloud:") for line in task_summary(result.artifact_dir))


def test_the_modal_runner_charges_each_sandbox_lifetime(tmp_path):
    runner = ModalRunner(FakeModal(), {s.image_tag: s.docker_context for s in SIMULATORS.values()})
    (tmp_path / "run").mkdir()
    runner.run(SIMULATORS["simblock"].image_tag, "t", "r", tmp_path / "run", "x", 5)
    assert runner.spent_usd > 0
    assert estimated_usd(3600, 2.0, 4096) == pytest.approx(3600 * (2 * 0.0000394 + 4 * 0.0000067))


def test_the_month_sums_only_this_months_tasks(tmp_path):
    for name, created, usd in (("a", "2026-11-03T10:00:00+09:00", 0.5), ("b", "2026-11-20T10:00:00+09:00", 0.25),
                               ("c", "2026-10-30T10:00:00+09:00", 9.0)):  # fmt: skip
        (tmp_path / name).mkdir()
        (tmp_path / name / "manifest.json").write_text(json.dumps({"created_at": created, "cloud_usd": usd}))
    reply = tmp_path / "sessions" / "s1" / "replies" / "d"
    reply.mkdir(parents=True)
    (reply / "manifest.json").write_text(json.dumps({"created_at": "2026-11-21T10:00:00+09:00", "cloud_usd": 0.1}))
    assert cloud_usd_this_month(tmp_path, datetime(2026, 11, 25)) == pytest.approx(0.85)


class ParallelRunner(SpendingRunner):
    """Runs take a moment, so several overlap; records the most that ran at once."""

    def __init__(self, workers: int, **kwargs) -> None:
        super().__init__(**kwargs)
        self.parallel_runs = workers
        self.active = 0
        self.most = 0
        self._count = __import__("threading").Lock()

    def run(self, *args, **kwargs):
        import time

        with self._count:
            self.active += 1
            self.most = max(self.most, self.active)
        try:
            time.sleep(0.05)
            return super().run(*args, **kwargs)
        finally:
            with self._count:
                self.active -= 1


def test_parallel_runs_overlap_and_keep_the_plans_order(write_plan, tmp_path):
    runner = ParallelRunner(workers=4, usd_per_run=0.0)
    result = run_task(write_plan(), runner, approve, runs_root=tmp_path / "runs")
    assert result.status == "completed"
    assert runner.most > 1
    assert [r.run_id for r in result.runs] == ["base__seed-1", "base__seed-2", "fast__seed-1", "fast__seed-2"]
    results = json.loads((result.artifact_dir / "results.json").read_text())
    assert [r["run_id"] for r in results] == [r.run_id for r in result.runs]


def test_a_limit_during_parallel_runs_stops_the_rest_and_ends_the_sandboxes(write_plan, tmp_path):
    runner = ParallelRunner(workers=2, usd_per_run=0.3)
    result = run_task(write_plan(), runner, approve, runs_root=tmp_path / "runs", budget=Budget(cloud_limit_usd=0.5))
    assert result.status == "stopped_by_limit" and "cloud_spend" in result.stop_reason
    assert len(runner.runs) < 4
    assert result.task_id in runner.cleanups
