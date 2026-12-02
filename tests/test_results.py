"""The results folder: readable copies of executed tasks beside runs/, never instead of them."""

from __future__ import annotations

import json
import shutil

from doubles.fake_runner import FakeRunner

from abc_harness.execution.results import folder_name, publish, publish_all, results_root, write_index
from abc_harness.execution.task import run_task
from abc_harness.interfaces import cli


def approve(plan):
    return "approve", ""


def test_folder_name_reads_as_date_title_and_id():
    name = folder_name("20261124-143100-02d0fb", "Selfish mining (Eyal-Sirer, gamma=0) vs honest: 40%!")
    assert name == "2026-11-24-selfish-mining-eyal-sirer-gamma-0-vs-honest-40-02d0fb"
    assert folder_name("20261124-143100-02d0fb", "中文标题") == "2026-11-24-task-02d0fb"


def test_an_executed_task_is_copied_with_its_index_and_the_source_stays(write_plan, tmp_path):
    runs = tmp_path / "runs"
    result = run_task(write_plan(), FakeRunner(), approve, runs_root=runs)
    folders = [p for p in results_root(runs).iterdir() if p.is_dir()]
    assert len(folders) == 1
    out = folders[0]
    assert out.name.endswith(result.task_id.rsplit("-", 1)[-1])
    assert {p.name for p in out.iterdir()} >= {"report.md", "results.json", "task.json", "code"}
    assert [p.name for p in (out / "code").iterdir()] == [json.loads((result.artifact_dir / "results.json")
                                                                     .read_text())[0]["metric_script"].split("/")[-1]]
    assert json.loads((out / "task.json").read_text())["source"] == str(result.artifact_dir.resolve())
    index = (results_root(runs) / "README.md").read_text()
    assert out.name in index and str(result.artifact_dir.resolve()) in index
    assert (result.artifact_dir / "report.md").exists() and (result.artifact_dir / "raw.tar.gz").exists()


def test_a_rejected_task_is_not_copied(write_plan, tmp_path):
    runs = tmp_path / "runs"
    run_task(write_plan(), FakeRunner(), lambda plan: ("reject", ""), runs_root=runs)
    assert not results_root(runs).exists()


def test_figures_are_copied_without_logs_and_republishing_replaces_the_folder(write_plan, tmp_path):
    runs = tmp_path / "runs"
    result = run_task(write_plan(), FakeRunner(), approve, runs_root=runs)
    figures = result.artifact_dir / "figures"
    figures.mkdir(exist_ok=True)
    for name in ("rate.png", "rate.svg", "rate.py", "rate.log", "index.json"):
        (figures / name).write_text("x")
    out = publish(result.artifact_dir, results_root(runs))
    assert sorted(p.name for p in (out / "figures").iterdir()) == ["rate.png", "rate.py", "rate.svg"]
    assert "| 1 |" in (results_root(runs) / "README.md").read_text()


def test_the_index_shows_the_latest_judge_score(write_plan, tmp_path):
    runs = tmp_path / "runs"
    result = run_task(write_plan(), FakeRunner(), approve, runs_root=runs)
    (result.artifact_dir / "judge.jsonl").write_text(json.dumps({"status": "scored", "score": 7}) + "\n")
    write_index(results_root(runs))
    assert "7/10" in (results_root(runs) / "README.md").read_text()


def test_the_results_command_rebuilds_the_folder_from_runs(write_plan, tmp_path, capsys):
    runs = tmp_path / "runs"
    run_task(write_plan(), FakeRunner(), approve, runs_root=runs)
    run_task(write_plan(), FakeRunner(), lambda plan: ("reject", ""), runs_root=runs)
    shutil.rmtree(results_root(runs))
    assert cli.main(["results", "--runs-dir", str(runs)]) == 0
    assert "Copied 1 executed tasks" in capsys.readouterr().out
    assert len(publish_all(runs)) == 1


def test_the_edits_go_to_code_and_a_rebuild_writes_the_index_once(write_plan, tmp_path, monkeypatch):
    from abc_harness.execution import results

    runs = tmp_path / "runs"
    first = run_task(write_plan(), FakeRunner(), approve, runs_root=runs).artifact_dir
    run_task(write_plan(), FakeRunner(), approve, runs_root=runs)
    (first / "changes").mkdir(exist_ok=True)
    (first / "changes" / "edits-abc123.diff").write_text("+ withhold blocks\n")
    calls = []
    monkeypatch.setattr(results, "write_index", lambda root: calls.append(root))
    folders = results.publish_all(runs)
    assert len(folders) == 2 and len(calls) == 1
    code = next(f for f in folders if f.name.endswith(first.name.rsplit("-", 1)[-1])) / "code"
    assert (code / "edits-abc123.diff").read_text() == "+ withhold blocks\n"
    assert not list(code.glob("validation*"))


def test_a_tuning_task_is_not_copied(tmp_path):
    from doubles.scripted_model import ScriptedModel, run_last_proposed, text_turn, tool_turn, write_metrics
    from test_literature import blocksim_plan

    from abc_harness.agent.loop import run_agent_task

    runs = tmp_path / "runs"
    steps = [tool_turn("propose_plan", blocksim_plan()), write_metrics("blocksim"), run_last_proposed, text_turn("Done.")]
    result = run_agent_task("q", ScriptedModel(steps), FakeRunner(), lambda q: "", approve, runs_root=runs,
                            publish_results=False)  # fmt: skip
    assert result.status == "completed" and (result.artifact_dir / "plan.json").exists()
    assert not results_root(runs).exists()
