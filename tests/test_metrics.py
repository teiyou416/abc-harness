"""Metric scripts: the agent's analysis/metrics.py computes every plan metric from each run's raw output, the
harness keeps each script version and names it in every value, and a fixed script measures again without
running any simulation twice."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from doubles.fake_runner import FakeRunner
from doubles.metrics import mean_check, metrics
from doubles.scripted_model import (
    EXAMPLE_METRICS,
    last_tool_result,
    run_last_proposed,
    text_turn,
    tool_turn,
    write_metrics,
)
from test_edits import STRATEGY, coding_steps, edit_plan, filled, run

from abc_harness.execution import raw_archive
from abc_harness.planning.plan import PlanError, load_plan, validate_plan
from abc_harness.tools.run_plan import run_summary

FIXTURES = Path(__file__).resolve().parent / "fixtures"
SHARE = {"name": "pool_share", "definition": "the pool's main-chain blocks / main-chain blocks, from stdout"}

# A metric script for the selfish-mining plans below: stale_rate from BlockSim's output, pool_share from the line
# the edited source prints, and null for pool_share on the original source, which cannot print it.
POOL_SCRIPT = '''\
import csv, json
from pathlib import Path
DATA, OUT = Path("/data"), Path("/out")
sim = list(csv.DictReader((DATA / "SimOutput.csv").open()))[0]
lines = [l for l in (DATA / "stdout.txt").read_text().splitlines() if l.startswith("ABC_METRIC pool_share=")]
share = float(lines[-1].split("=")[1]) if lines else None
out = {"stale_rate": float(sim["Stale Blocks"]) / float(sim["Total Blocks"]), "pool_share": share}
(OUT / "metrics.json").write_text(json.dumps(out))
'''


def pool_plan(**overrides):
    plan = edit_plan(metrics=[*metrics("stale_rate"), SHARE],
                     validation={"description": "honest pool earns its hash share", "params": {}, "seeds": [7],
                                 "script": mean_check("pool_share", 0.30, 0.01)})  # fmt: skip
    plan.update(overrides)
    return plan


def prints_share(run_id, workdir):
    """What the edited source prints; the original source prints nothing of it."""
    if not (workdir / "src" / STRATEGY).exists():
        return ""
    return "ABC_METRIC pool_share=0.25\nsome log line\nABC_METRIC pool_share=0.301\n"


def coding_with(script, plan=None):
    """The coding flow of test_edits with this metric script in place of the BlockSim example."""
    steps = coding_steps(plan or pool_plan())
    steps[2] = write_metrics(script=script)
    return steps


def measure(example: str, run_dir: Path, params: dict, tmp_path: Path) -> dict:
    """Run an example script on fixture output as the analysis environment would: /data and /out pointed at folders."""
    data, out = tmp_path / "data", tmp_path / "out"
    shutil.copytree(run_dir, data)
    out.mkdir()
    (data / "params.json").write_text(json.dumps({"params": params, "seed": 1}))
    code = (EXAMPLE_METRICS / example).read_text().replace('"/data"', repr(str(data))).replace('"/out"', repr(str(out)))
    subprocess.run([sys.executable, "-I", "-c", code], check=True)
    return json.loads((out / "metrics.json").read_text())


# ----- the example scripts -----


def test_the_simblock_example_computes_t90_and_the_orphan_rate(tmp_path):
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    shutil.copyfile(FIXTURES / "simblock" / "stdout.txt", run_dir / "stdout.txt")
    shutil.copyfile(FIXTURES / "simblock" / "blockList.txt", run_dir / "blockList.txt")
    # 10 nodes, so a block needs 9 receptions: block 0 reaches its 9th node at 80 ms and block 1 at 800 ms;
    # block 2 reached only 5 nodes and is skipped. blockList.txt has 1 orphan among 4 lines.
    assert measure("simblock.py", run_dir, {"NUM_OF_NODES": 10}, tmp_path) == {"t90_ms": 440.0, "orphan_rate": 0.25}


def test_the_blocksim_example_computes_the_stale_rate_and_node_0_share(tmp_path):
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    for name in ("SimOutput.csv", "Chain.csv"):
        shutil.copyfile(FIXTURES / "blocksim" / "output" / name, run_dir / name)
    # 10 blocks, 2 stale; 8 main-chain blocks after genesis, 5 by node 0.
    values = measure("blocksim.py", run_dir, {"HASH_POWERS": [50, 20, 30]}, tmp_path)
    assert values == {"stale_rate": 0.2, "node0_block_share": 0.625}


# ----- metrics in a plan -----


@pytest.mark.parametrize(("change", "message"), [
    ({"metrics": ["stale_rate"]}, "exactly a name and a definition"),
    ({"metrics": [{"name": "stale_rate"}]}, "exactly a name and a definition"),
    ({"metrics": [{**SHARE, "name": "Pool Share"}]}, "lowercase letters"),
    ({"metrics": [SHARE, SHARE]}, "unique"),
    ({"metrics": []}, "must not be empty"),
])  # fmt: skip
def test_metric_declarations_are_checked(change, message):
    with pytest.raises(PlanError, match=message):
        validate_plan(filled(pool_plan(**change)))


def test_the_review_shows_each_metric_with_its_definition():
    text = validate_plan(filled(pool_plan())).render()
    assert "Metrics (the agent's metric script computes each from every run's raw output):" in text
    assert f"  pool_share: {SHARE['definition']}" in text


def test_a_plan_json_from_before_metric_scripts_loads_for_reading_only(tmp_path):
    old = {**edit_plan(), "metrics": ["stale_rate", "pool_share"], "custom_metrics": [SHARE]}
    (tmp_path / "plan.json").write_text(json.dumps(old))
    plan = load_plan(tmp_path / "plan.json")
    assert plan.legacy and plan.metrics == ["stale_rate", "pool_share"]
    assert plan.metric_definitions["pool_share"] == SHARE["definition"]


# ----- end to end -----


def test_run_plan_waits_for_the_metric_script_and_runs_nothing_before_it(tmp_path):
    data = edit_plan(configurations=[{"name": "base"}])
    del data["code_change"], data["validation"]
    steps = [tool_turn("propose_plan", data), run_last_proposed, lambda m: text_turn(last_tool_result(m)["content"])]
    result, runner, model = run(steps, tmp_path)
    assert "write /work/analysis/metrics.py in the playground first" in model.calls[2][-1]["content"][0]["content"]
    assert runner.runs == [] and result.status == "not_executed"


def test_values_name_the_kept_script_that_computed_them(tmp_path):
    result, _, _ = run(coding_with(POOL_SCRIPT), tmp_path, runner=FakeRunner(stdout_extra=prints_share))
    assert result.status == "completed", result.stop_reason
    d = result.folder / "record"
    validation = json.loads((d / "results.json").read_text())["validations"][-1]
    assert validation["passed"] and "mean pool_share 0.301," in validation["output"]
    assert (d / validation["check_script"]).read_text() == pool_plan()["validation"]["script"]
    rows = json.loads((d / "results.json").read_text())["runs"]
    scripts = {r["metric_script"] for r in rows}
    assert len(scripts) == 1 and (d / scripts.pop()).read_text() == POOL_SCRIPT
    by_config = {}
    for r in rows:
        by_config.setdefault(r["configuration"], []).append(r["metrics"])
    assert all(m == {"stale_rate": 0.2, "pool_share": 0.301} for m in by_config["selfish"])
    assert all(m == {"stale_rate": 0.2} for m in by_config["honest"])  # null: does not apply to the original
    packed = raw_archive.members(d)
    assert all(f"raw/{r['run_id']}/params.json" in packed for r in rows) and not (d / "raw").exists()
    report = (result.folder / "report.md").read_text()
    assert f"- `pool_share`: {SHARE['definition']}" in report
    assert "| honest | 0.2000 ± 0.0000 (n=2) | no data |" in report


def test_a_baseline_without_a_metric_does_not_break_the_summary(tmp_path):
    """The run summary once indexed every metric on every completed run and raised KeyError."""
    _, _, model = run(coding_with(POOL_SCRIPT), tmp_path, runner=FakeRunner(stdout_extra=prints_share))
    summary = json.loads(model.calls[-1][-1]["content"][0]["content"])
    assert summary["configurations"]["honest"]["metrics"]["pool_share"] == {"mean": None, "stdev": None, "n": 0}


def test_a_broken_script_fails_runs_and_a_fixed_one_measures_again_without_rerunning(tmp_path):
    broken = POOL_SCRIPT.replace('"pool_share": share', '"pool_shar": share')
    steps = coding_with(broken)
    steps[-1] = tool_turn("run_command", {"command": "sed -i.bak 's/\"pool_shar\"/\"pool_share\"/' "
                                                     "/work/analysis/metrics.py && rm /work/analysis/metrics.py.bak"})
    steps += [run_last_proposed, text_turn("Done.")]
    result, runner, model = run(steps, tmp_path, runner=FakeRunner(stdout_extra=prints_share))
    first = json.loads(model.calls[-3][-1]["content"][0]["content"])
    assert first["task_status"] == "failed" and "lacks pool_share" in first["task_status_reason"]
    assert result.status == "completed", result.stop_reason
    assert len(runner.runs) == len(set(runner.runs)) == 5  # nothing ran twice
    rows = json.loads((result.folder / "record" / "results.json").read_text())["runs"]
    assert len({r["metric_script"] for r in rows}) == 1
    assert len(list((result.folder / "record" / "code").glob("metrics-*.py"))) == 2  # both versions are kept


def test_edited_code_that_forgets_the_line_fails_validation_with_the_reason(tmp_path):
    strict = POOL_SCRIPT.replace("if lines else None", "")
    result, _, _ = run(coding_with(strict), tmp_path, runner=FakeRunner())
    assert result.status == "failed" and "only 0 of 1 validation runs completed" in result.stop_reason
    validation = json.loads((result.folder / "record" / "results.json").read_text())["validations"][-1]
    assert validation["runs"][0]["error"].startswith("metric script:")
    assert STRATEGY in next((result.folder / "record" / "code").glob("snapshot-*.diff")).read_text()


def test_run_summary_tolerates_records_without_a_metric():
    from types import SimpleNamespace

    from abc_harness.execution.task import RunRecord

    plan = validate_plan(filled(pool_plan()))
    done = RunRecord("honest__seed-1", "honest", 1, {}, status="completed", metrics={"stale_rate": 0.1})
    execution = SimpleNamespace(plan=plan, records=[done], validation=None)
    summary = run_summary(SimpleNamespace(executions=[execution], manifest={}), plan, "ok", "")
    assert summary["configurations"]["honest"]["metrics"]["pool_share"]["n"] == 0


def test_run_summary_says_in_words_that_a_plan_has_no_validation_check():
    from types import SimpleNamespace

    plan = validate_plan({k: v for k, v in filled(pool_plan()).items() if k != "validation"})
    execution = SimpleNamespace(plan=plan, records=[], validation=None)
    summary = run_summary(SimpleNamespace(executions=[execution], manifest={}), plan, "ok", "")
    assert "no validation check" in summary["validation"] and "not validated" in summary["validation"]


def test_one_statistics_rule_for_the_report_table_and_the_agents_run_summary():
    import statistics

    from abc_harness.execution.report import metric_rows, metric_stats
    from abc_harness.execution.task import RunRecord

    def run(seed, status, **metrics):
        return RunRecord(f"a__seed-{seed}", "a", seed, {}, status=status, metrics=metrics)

    records = [run(1, "completed", t90_ms=400.0, share=0.4), run(2, "completed", t90_ms=440.0),  # share null here
               run(3, "failed", t90_ms=9999.0), run(4, "missing")]
    assert metric_stats(records, "t90_ms") == (420.0, statistics.stdev([400.0, 440.0]), 2)  # failed runs left out
    assert metric_stats(records, "share") == (0.4, None, 1)  # one value: no deviation
    assert metric_stats(records, "orphan_rate") == (None, None, 0)
    assert metric_rows(records, ["t90_ms", "share", "orphan_rate"]) == [
        ("a", [f"420.0 ± {statistics.stdev([400.0, 440.0]):.1f} (n=2)", "0.4000 (n=1)", "no data"])]
