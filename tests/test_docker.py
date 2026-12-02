"""Integration tests against the real execution image. Run with `make test-docker`."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

import pytest
from doubles.metrics import metrics

from abc_harness.execution.runner import DockerRunner, running_containers
from abc_harness.execution.task import new_task_id, run_task
from abc_harness.simulators import PLAYGROUND_IMAGE, SIMULATORS

pytestmark = pytest.mark.docker
ROOT = Path(__file__).resolve().parents[1]
SECRET = "sk-ant-test-secret-that-must-not-leak"


IMAGE = SIMULATORS["simblock"].image_tag


@pytest.fixture(scope="module")
def runner() -> DockerRunner:
    runner = DockerRunner()
    try:
        runner.image_info(SIMULATORS["simblock"].image_tag)
        runner.image_info(SIMULATORS["blocksim"].image_tag)
    except (RuntimeError, FileNotFoundError):
        pytest.skip("execution images missing; run `uv run abc-harness image build`")
    return runner


def test_container_receives_no_host_environment(runner, tmp_path, monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", SECRET)
    outcome = runner.run(IMAGE, new_task_id(), "env", tmp_path, "env > env.txt", timeout_seconds=60)
    env = (tmp_path / "env.txt").read_text()
    assert outcome.exit_code == 0
    assert SECRET not in env
    assert "ANTHROPIC_API_KEY" not in env


def test_container_has_no_network_route(runner, tmp_path):
    outcome = runner.run(IMAGE, new_task_id(), "net", tmp_path, "cat /proc/net/route > routes.txt", timeout_seconds=60)
    routes = (tmp_path / "routes.txt").read_text().splitlines()
    assert outcome.exit_code == 0
    assert len(routes) == 1, routes  # header line only: no interface can reach anything


def test_timeout_removes_the_container(runner, tmp_path):
    task_id = new_task_id()
    outcome = runner.run(IMAGE, task_id, "sleep", tmp_path, "sleep 120", timeout_seconds=3)
    assert outcome.timed_out
    assert running_containers(task_id) == []


def rerun_kept_script(result, raw, tmp_path):
    """Run the task's kept metric script on the saved raw output with the host's Python, outside any container,
    after unpacking the run's folder from record/raw.tar.gz as the report says."""
    record = result.folder / "record"
    rel = raw.relative_to(record).as_posix()
    with tarfile.open(record / "raw.tar.gz") as tar:
        tar.extractall(tmp_path / "unpacked", members=[m for m in tar if m.name.startswith(rel + "/")], filter="data")
    raw = tmp_path / "unpacked" / rel
    script = record / result.runs[0].metric_script
    out = tmp_path / "recomputed"
    out.mkdir()
    code = script.read_text().replace('"/data"', repr(str(raw))).replace('"/out"', repr(str(out)))
    subprocess.run([sys.executable, "-I", "-c", code], check=True)
    return json.loads((out / "metrics.json").read_text())


def test_real_simblock_run_matches_independent_recalculation(runner, tmp_path):
    plan = tmp_path / "plan.toml"
    plan.write_text(
        """
title = "Docker integration"
question = "Does a tiny real SimBlock run complete?"
simulator = "simblock"
rationale = "Integration test."
seeds = [3]
metrics = [{ name = "t90_ms", definition = "mean over blocks of the ms until ceil(0.9 x NUM_OF_NODES) nodes received the block, from stdout.txt" }, { name = "orphan_rate", definition = "orphan blocks / all blocks in blockList.txt" }]
run_timeout_seconds = 120

[baseline]
NUM_OF_NODES = 50
END_BLOCK_HEIGHT = 5
INTERVAL = 60000

[[configurations]]
name = "tiny"
""",
        encoding="utf-8",
    )
    assert os.environ.get("ANTHROPIC_API_KEY") != SECRET
    result = run_task(plan, runner, lambda p: ("approve", ""), runs_root=tmp_path / "runs")
    assert result.status == "completed", result.stop_reason
    raw = result.folder / "record" / "raw" / "tiny__seed-3"
    assert rerun_kept_script(result, raw, tmp_path) == result.runs[0].metrics
    manifest = json.loads((result.folder / "record" / "manifest.json").read_text())
    assert manifest["simulator_revision"] == "8a1285aa37b832385b0be2ae6f804885a4a7031f"
    assert running_containers(result.task_id) == []


def test_real_blocksim_run_matches_independent_recalculation(runner, tmp_path):
    plan = tmp_path / "plan.toml"
    plan.write_text(
        """
title = "BlockSim integration"
question = "Does a tiny real BlockSim run complete?"
simulator = "blocksim"
rationale = "Integration test."
seeds = [4]
metrics = [{ name = "stale_rate", definition = "Stale Blocks / Total Blocks in SimOutput.csv" }, { name = "node0_block_share", definition = "main-chain blocks mined by node 0 / main-chain blocks, from Chain.csv" }]
run_timeout_seconds = 120

[baseline]
simTime = 20000
HASH_POWERS = [60, 40]
Bdelay = 30

[[configurations]]
name = "tiny"
""",
        encoding="utf-8",
    )
    result = run_task(plan, runner, lambda p: ("approve", ""), runs_root=tmp_path / "runs")
    assert result.status == "completed", result.stop_reason
    raw = result.folder / "record" / "raw" / "tiny__seed-4"
    assert rerun_kept_script(result, raw, tmp_path) == result.runs[0].metrics
    manifest = json.loads((result.folder / "record" / "manifest.json").read_text())
    assert manifest["simulator_revision"] == SIMULATORS["blocksim"].commit
    assert manifest["image"] == SIMULATORS["blocksim"].image_tag
    assert manifest["image_id"] == runner.image_info(SIMULATORS["blocksim"].image_tag)["image_id"]
    plan_file = result.folder / "record" / "plans" / f"{manifest['plan_version'][:12]}.json"
    assert "execution_image" not in json.loads(plan_file.read_text())
    assert running_containers(result.task_id) == []


@pytest.fixture(scope="module")
def playground_runner(runner) -> DockerRunner:
    try:
        runner.image_info(PLAYGROUND_IMAGE)
    except (RuntimeError, FileNotFoundError):
        pytest.skip("playground image missing; run `uv run abc-harness image build`")
    return runner


def _playground_host(runner, tmp_path):
    """A host copy and original source as a task's workspace holds them, exported from the BlockSim run image."""
    host, original = tmp_path / "playground", tmp_path / "original"
    (host / "src").mkdir(parents=True)
    (host / "analysis").mkdir()
    original.mkdir()
    image = runner.image_info(SIMULATORS["blocksim"].image_tag)["image_id"]
    runner.export(image, SIMULATORS["blocksim"].source_path_in_image, original / "blocksim")
    shutil.copytree(original / "blocksim", host / "src" / "blocksim")
    return host, original


def test_playground_source_is_writable_the_original_is_not_and_changes_come_back(playground_runner, tmp_path,
                                                                                 monkeypatch):  # fmt: skip
    monkeypatch.setenv("ANTHROPIC_API_KEY", SECRET)
    host, original = _playground_host(playground_runner, tmp_path)
    command = (
        "echo '# changed' >> /work/src/blocksim/Main.py && echo SOURCE-WRITABLE; "
        "echo x > /work/original/blocksim/Main.py && echo ORIGINAL-WRITABLE || echo ORIGINAL-READ-ONLY; "
        "echo 'print(1)' > /work/analysis/metrics.py && echo ANALYSIS-WRITABLE; "
        "echo test > /work/scratch/out.txt && echo SCRATCH-WRITABLE; "
        "javac -version 2>&1 | cut -d' ' -f1; python -c 'import pandas; print(pandas.__version__)'; "
        "/opt/analysis/bin/python -c 'import pandas; print(pandas.__version__)'; "
        "cat /proc/net/route | wc -l; env | grep -c ANTHROPIC || true; pwd"
    )
    outcome, back = playground_runner.playground(PLAYGROUND_IMAGE, new_task_id(), "sandbox-1", host, original,
                                                 tmp_path / "scratch", command, 120)  # fmt: skip
    lines = outcome.output.split()
    assert outcome.exit_code == 0, outcome.output
    assert {"SOURCE-WRITABLE", "ORIGINAL-READ-ONLY", "ANALYSIS-WRITABLE", "SCRATCH-WRITABLE"} <= set(lines)
    assert "ORIGINAL-WRITABLE" not in lines and (tmp_path / "scratch" / "out.txt").read_text() == "test\n"
    assert lines[-6:] == ["javac", "1.5.3", "3.1.1", "1", "0", "/work/scratch"]  # both toolchains; no route; no key
    assert sorted(back.files) == ["analysis/metrics.py", "src/blocksim/Main.py"] and back.error is None
    assert back.files["src/blocksim/Main.py"].endswith(b"# changed\n")
    assert not (original / "blocksim" / "Main.py").read_text().startswith("x")


def test_abc_try_runs_a_configuration_and_measures_it_like_run_plan(playground_runner, tmp_path):
    host, original = _playground_host(playground_runner, tmp_path)
    shutil.copyfile(ROOT / "examples" / "metrics" / "blocksim.py", host / "analysis" / "metrics.py")
    command = """abc-try blocksim '{"simTime": 3600, "HASH_POWERS": [40, 60]}' 3"""
    outcome, back = playground_runner.playground(PLAYGROUND_IMAGE, new_task_id(), "sandbox-1", host, original,
                                                 tmp_path / "scratch", command, 300)  # fmt: skip
    assert outcome.exit_code == 0, outcome.output
    assert "entrypoint exit code: 0" in outcome.output and "Chain.csv" in outcome.output
    metrics = json.loads(outcome.output.split("exit code 0) ---\n", 1)[1])
    assert "stale_rate" in metrics
    assert back.changed == []  # the try ran on its own copy under scratch/
    run = tmp_path / "scratch" / "try" / "blocksim-1"
    assert sorted(p.name for p in run.iterdir()) == ["out", "params.json"]  # the copy is gone, the raw output kept


def test_abc_try_runs_the_original_source_on_a_read_only_original(playground_runner, tmp_path):
    host, original = _playground_host(playground_runner, tmp_path)
    for path in [original, *original.rglob("*")]:
        path.chmod(path.stat().st_mode & ~0o222)  # as Modal leaves /work/original
    (host / "src" / "blocksim" / "Main.py").write_text("raise SystemExit('the edited source ran')\n")
    command = """abc-try --original blocksim '{"simTime": 3600, "HASH_POWERS": [40, 60]}' 3"""
    try:
        outcome, _ = playground_runner.playground(PLAYGROUND_IMAGE, new_task_id(), "sandbox-1", host, original,
                                                  tmp_path / "scratch", command, 300)  # fmt: skip
    finally:
        for path in [original, *original.rglob("*")]:
            path.chmod(path.stat().st_mode | 0o200)
    assert outcome.exit_code == 0, outcome.output
    assert "ran the original source" in outcome.output and "entrypoint exit code: 0" in outcome.output


def test_playground_timeout_removes_the_container(playground_runner, tmp_path):
    task_id = new_task_id()
    host, original = _playground_host(playground_runner, tmp_path)
    outcome, _ = playground_runner.playground(PLAYGROUND_IMAGE, task_id, "sandbox-1", host, original,
                                              tmp_path / "scratch", "echo started; sleep 120", 3)  # fmt: skip
    assert outcome.timed_out
    assert running_containers(task_id) == []


@pytest.fixture(scope="module")
def pdf_runner() -> DockerRunner:
    from abc_harness.literature.pdf import PARSER_IMAGE

    runner = DockerRunner()
    try:
        runner.image_info(PARSER_IMAGE)
    except (RuntimeError, FileNotFoundError):
        pytest.skip("PDF parser image missing; run `uv run abc-harness image build --only pdf-parser`")
    return runner


def test_real_pdf_parser_reads_a_pdf_offline_and_is_cached(pdf_runner, tmp_path, monkeypatch):
    from abc_harness.execution.task import Task
    from abc_harness.literature import Library

    monkeypatch.setenv("ANTHROPIC_API_KEY", SECRET)
    task = Task(pdf_runner, tmp_path / "runs")
    library = Library(None, None, task.convert_pdf, temp_dir=task.temp / "papers")
    pdf = ROOT / "tests" / "fixtures" / "pdf" / "handwritten.pdf"
    paper = library.shelve(pdf, "papers/handwritten.pdf")
    library.read(paper.id, time_left=900)
    assert paper.title == "A Tiny Paper About Selfish Mining"
    assert library.locate(paper.id, "Selfish mining lets a pool earn more than its fair share of the blocks.")
    assert task.pdf_parses[0]["revision"].startswith("mineru 4.2.3; models MinerU-4_models_onnx@")
    assert running_containers(task.task_id) == []
    log = (library.parse_dirs["papers/local-handwritten/pdf"] / "parser.log").read_text()  # in the parse cache
    assert SECRET not in log
    again = Task(pdf_runner, tmp_path / "runs")
    second = Library(None, None, again.convert_pdf, temp_dir=again.temp / "papers")
    second.read(second.shelve(pdf, "papers/handwritten.pdf").id, time_left=900)
    assert again.pdf_parses[0]["cached"] is True


def test_pdf_parser_timeout_removes_the_container(pdf_runner, tmp_path):
    from abc_harness.literature.pdf import PARSER_IMAGE

    task_id = new_task_id()
    image = pdf_runner.image_info(PARSER_IMAGE)["image_id"]
    out = tmp_path / "out"
    out.mkdir()
    outcome = pdf_runner.convert_pdf(image, task_id, "pdf-1", ROOT / "tests" / "fixtures" / "pdf" / "handwritten.pdf",
                                     out, timeout_seconds=1)  # fmt: skip
    assert outcome.timed_out
    assert running_containers(task_id) == []


@pytest.fixture(scope="module")
def plot_runner(runner) -> DockerRunner:
    """Figures run in the analysis environment of the run image (SimBlock's here)."""
    return runner


def _task_with_results(runner, tmp_path):
    from types import SimpleNamespace

    from abc_harness.execution.task import RunRecord, Task

    task = Task(runner, tmp_path / "runs")
    task._keep("figures")  # a task folder, as after an approval
    plan = {"configurations": [{"name": "base"}, {"name": "slow", "params": {"delay": 60}}], "baseline": {"delay": 1},
            "metrics": metrics("stale_rate")}  # fmt: skip
    records = [RunRecord(f"{c}__seed-{s}", c, s, {}, status="completed", metrics={"stale_rate": v})
               for c, s, v in [("base", 1, 0.01), ("base", 2, 0.012), ("slow", 1, 0.05), ("slow", 2, 0.058)]]  # fmt: skip
    task.executions = [SimpleNamespace(plan=SimpleNamespace(simulator="simblock", data=plan), records=records,
                                       validation_records=[], validation=None)]  # fmt: skip
    return task


def test_real_analysis_environment_draws_from_the_results(plot_runner, tmp_path):
    from abc_harness.execution.figures import draw
    from abc_harness.literature.figures import image_size

    script = """import abcplot
abcplot.use_style()
stats = abcplot.summary("stale_rate")
print(stats)
mean, sd, n = stats["base"]
print("same", stats["base"]["mean"] == stats["base"].mean == mean, stats["base"]["stdev"] == sd)
wide, axes = abcplot.figure(ncols=2, figsize=(6.5, 3.0))  # figsize as plt.subplots takes it
print("wide", [float(x) for x in wide.get_size_inches()], len(axes))
fig, ax = abcplot.figure()
names = list(stats)
ax.errorbar(range(len(names)), [stats[n][0] for n in names], yerr=[stats[n][1] for n in names], fmt="o")
ax.set_xticks(range(len(names)), names)
ax.set_ylabel("Stale rate (fraction of blocks)")
abcplot.save(fig)
"""
    task = _task_with_results(plot_runner, tmp_path)
    drawn = draw(task, "stale-rate", script, "Stale rate; mean ± sd over 2 seeds.")
    assert "'base': Stat(mean=0.011" in drawn.output and "'slow': Stat(mean=0.054" in drawn.output
    assert "n=2)" in drawn.output and "same True True" in drawn.output and "wide [6.5, 3.0] 2" in drawn.output
    width, _ = image_size(drawn.png_bytes)
    assert 600 <= width <= 700  # 3.25 in at 200 dpi, tight bounding box
    assert (task.folder / "figures" / "stale-rate.svg").read_text().startswith("<?xml")
    assert running_containers(task.task_id) == []


def test_plot_scripts_cannot_write_data_or_reach_the_network(plot_runner, tmp_path, monkeypatch):
    from abc_harness.execution.figures import FigureError, draw

    monkeypatch.setenv("ANTHROPIC_API_KEY", SECRET)
    script = """import os, socket
assert "ANTHROPIC_API_KEY" not in os.environ
try:
    open("/data/results.json", "w")
    raise SystemExit("data was writable")
except OSError:
    pass
try:
    socket.create_connection(("1.1.1.1", 53), timeout=2)
    raise SystemExit("network reachable")
except OSError:
    pass
print("sealed")
"""
    task = _task_with_results(plot_runner, tmp_path)
    with pytest.raises(FigureError, match="wrote no /out/figure.png"):
        draw(task, "probe", script, "probe")
    assert (task.folder / "figures" / "probe.log").read_text().strip() == "sealed"
