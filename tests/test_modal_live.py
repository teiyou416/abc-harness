"""Integration tests against real Modal Sandboxes. Run with `make test-modal`; they cost a few cents.

They need MODAL_TOKEN_ID and MODAL_TOKEN_SECRET in .env. The comparisons with Docker also need the local images.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest
from doubles.metrics import metrics

from abc_harness.agent.secrets import Secrets
from abc_harness.execution.modal_runner import TASK_TAG, ModalRunner, ModalSdk
from abc_harness.execution.runner import DockerRunner
from abc_harness.execution.task import new_task_id, run_task
from abc_harness.execution.trace import read_trace
from abc_harness.simulators import PLAYGROUND_IMAGE, SIMULATORS

ROOT = Path(__file__).resolve().parents[1]

pytestmark = pytest.mark.modal
SECRET = "sk-ant-test-secret-that-must-not-leak"
IMAGE = SIMULATORS["simblock"].image_tag

SIMBLOCK_PLAN = """
title = "Modal integration"
question = "Does a tiny SimBlock run give the same output on Modal?"
simulator = "simblock"
rationale = "Integration test."
seeds = [3]
metrics = [{ name = "t90_ms", definition = "mean over blocks of the ms until ceil(0.9 x NUM_OF_NODES) nodes received the block, from stdout.txt" }, { name = "orphan_rate", definition = "orphan blocks / all blocks in blockList.txt" }]
run_timeout_seconds = 300

[baseline]
NUM_OF_NODES = 50
END_BLOCK_HEIGHT = 5
INTERVAL = 60000

[[configurations]]
name = "tiny"
"""

BLOCKSIM_PLAN = """
title = "Modal integration"
question = "Does a tiny BlockSim run give the same output on Modal?"
simulator = "blocksim"
rationale = "Integration test."
seeds = [4]
metrics = [{ name = "stale_rate", definition = "Stale Blocks / Total Blocks in SimOutput.csv" }, { name = "node0_block_share", definition = "main-chain blocks mined by node 0 / main-chain blocks, from Chain.csv" }]
run_timeout_seconds = 300

[baseline]
simTime = 20000
HASH_POWERS = [60, 40]
Bdelay = 30

[[configurations]]
name = "tiny"
"""


@pytest.fixture(scope="module")
def sdk() -> ModalSdk:
    secrets = Secrets.load(Path(".env"), names=("MODAL_TOKEN_ID", "MODAL_TOKEN_SECRET"))
    if not (secrets.has("MODAL_TOKEN_ID") and secrets.has("MODAL_TOKEN_SECRET")):
        pytest.skip("MODAL_TOKEN_ID and MODAL_TOKEN_SECRET are not in .env")
    return ModalSdk(secrets.get("MODAL_TOKEN_ID"), secrets.get("MODAL_TOKEN_SECRET"))


@pytest.fixture(scope="module")
def runner(sdk) -> ModalRunner:
    from abc_harness.interfaces.cli import all_images

    return ModalRunner(sdk, {tag: (dockerfile, context) for tag, dockerfile, context in all_images().values()})


def _left(sdk: ModalSdk, task_id: str) -> list:
    return sdk.list_sandboxes({TASK_TAG: task_id})


def test_sandbox_gets_no_host_environment_and_no_network(runner, sdk, tmp_path, monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", SECRET)
    task_id = new_task_id()
    command = ("env > env.txt; (getent hosts example.com >/dev/null && echo dns-ok || echo dns-blocked) > net.txt; "
               "(timeout 5 bash -c 'exec 3<>/dev/tcp/1.1.1.1/80' && echo tcp-ok || echo tcp-blocked) >> net.txt")
    outcome = runner.run(IMAGE, task_id, "probe", tmp_path, command, timeout_seconds=60)
    assert outcome.exit_code == 0
    env = (tmp_path / "env.txt").read_text()
    assert SECRET not in env and "ANTHROPIC_API_KEY" not in env and "MODAL_TOKEN" not in env
    assert (tmp_path / "net.txt").read_text().split() == ["dns-blocked", "tcp-blocked"]
    assert _left(sdk, task_id) == []


def test_timeout_ends_the_sandbox(runner, sdk, tmp_path):
    task_id = new_task_id()
    outcome = runner.run(IMAGE, task_id, "sleep", tmp_path, "sleep 120", timeout_seconds=3)
    assert outcome.timed_out
    assert _left(sdk, task_id) == []


def test_cleanup_ends_a_sandbox_left_running(runner, sdk):
    task_id = new_task_id()
    sdk.create_sandbox(runner.image_info(IMAGE)["image_id"], 1, 1024, 120, {TASK_TAG: task_id})
    assert len(_left(sdk, task_id)) == 1
    runner.cleanup(task_id)
    assert _left(sdk, task_id) == []


@pytest.mark.parametrize("plan_text", [SIMBLOCK_PLAN, BLOCKSIM_PLAN], ids=["simblock", "blocksim"])
def test_the_same_plan_gives_the_same_raw_output_on_modal_and_docker(runner, sdk, tmp_path, plan_text):
    docker = DockerRunner()
    simulator = "blocksim" if "blocksim" in plan_text else "simblock"
    try:
        docker.image_info(SIMULATORS[simulator].image_tag)
    except Exception:  # noqa: BLE001
        pytest.skip("local Docker images missing; run `uv run abc-harness image build`")
    plan = tmp_path / "plan.toml"
    plan.write_text(plan_text, encoding="utf-8")
    results = {}
    for name, r in (("docker", docker), ("modal", runner)):
        result = run_task(plan, r, lambda p: ("approve", ""), runs_root=tmp_path / name)
        assert result.status == "completed", (name, result.stop_reason)
        results[name] = result
    assert _left(sdk, results["modal"].task_id) == []
    run_id = results["docker"].runs[0].run_id
    files = sorted(p.name for p in (results["docker"].artifact_dir / "raw" / run_id).iterdir())
    assert files
    for name in files:
        a, b = (results[k].artifact_dir / "raw" / run_id / name for k in ("docker", "modal"))
        if name.endswith(".xlsx"):  # a zip that stamps its build time; its sheets are compared as the CSVs
            continue
        if simulator == "simblock" and name == "stdout.txt":  # its last line is SimBlock's own wall-clock time
            a_text, b_text = a.read_text().rstrip("\n"), b.read_text().rstrip("\n")
            assert a_text.rsplit("\n", 1)[0] == b_text.rsplit("\n", 1)[0], name
        else:
            assert a.read_bytes() == b.read_bytes(), name
    assert results["docker"].runs[0].metrics == results["modal"].runs[0].metrics


def _playground_host(runner, tmp_path):
    """A host copy and original source as a task's workspace holds them, exported from the BlockSim run image."""
    host, original = tmp_path / "playground", tmp_path / "original"
    (host / "src").mkdir(parents=True)
    (host / "analysis").mkdir()
    original.mkdir()
    runner.export(runner.image_info(SIMULATORS["blocksim"].image_tag)["image_id"],
                  SIMULATORS["blocksim"].source_path_in_image, original / "blocksim")  # fmt: skip
    shutil.copytree(original / "blocksim", host / "src" / "blocksim")
    shutil.copyfile(ROOT / "examples" / "metrics" / "blocksim.py", host / "analysis" / "metrics.py")
    return host, original


def test_playground_source_is_writable_the_original_is_not_and_changes_come_back(runner, sdk, tmp_path,
                                                                                 monkeypatch):  # fmt: skip
    monkeypatch.setenv("ANTHROPIC_API_KEY", SECRET)
    host, original = _playground_host(runner, tmp_path)
    command = (
        "echo '# changed' >> /work/src/blocksim/Main.py && echo SOURCE-WRITABLE; "
        "echo x > /work/original/blocksim/Main.py && echo ORIGINAL-WRITABLE || echo ORIGINAL-READ-ONLY; "
        "echo test > /work/scratch/out.txt && echo SCRATCH-WRITABLE; "
        "env | grep -c -e ANTHROPIC -e MODAL_TOKEN || true; pwd"
    )
    task_id = new_task_id()
    outcome, back = runner.playground(PLAYGROUND_IMAGE, task_id, "sandbox-1", host, original, tmp_path / "scratch",
                                      command, 120)  # fmt: skip
    lines = outcome.output.split()
    assert outcome.exit_code == 0, outcome.output
    assert {"SOURCE-WRITABLE", "ORIGINAL-READ-ONLY", "SCRATCH-WRITABLE"} <= set(lines)
    assert "ORIGINAL-WRITABLE" not in lines and lines[-2:] == ["0", "/work/scratch"]  # no key
    assert back.changed == ["src/blocksim/Main.py"] and back.error is None
    assert len(_left(sdk, task_id)) == 1  # kept for the task's next command
    runner.close_playground(task_id)
    assert _left(sdk, task_id) == []


def test_playground_commands_reuse_one_sandbox_and_abc_try_measures_a_run(runner, sdk, tmp_path):
    import time

    task_id = new_task_id()
    host, original = _playground_host(runner, tmp_path)
    started = time.monotonic()
    first, _ = runner.playground(PLAYGROUND_IMAGE, task_id, "sandbox-1", host, original, tmp_path / "scratch",
                                 "echo built > built.txt", 60)  # fmt: skip
    first_seconds = time.monotonic() - started
    started = time.monotonic()
    second, back = runner.playground(PLAYGROUND_IMAGE, task_id, "sandbox-2", host, original, tmp_path / "scratch",
                                     """cat built.txt; abc-try blocksim '{"simTime": 3600, "HASH_POWERS": [40, 60]}' 3""",
                                     300)  # fmt: skip
    second_seconds = time.monotonic() - started
    assert first.exit_code == 0 and second.exit_code == 0, (first.output, second.output)
    assert second.output.startswith("built\n") and "entrypoint exit code: 0" in second.output
    assert "stale_rate" in json.loads(second.output.split("exit code 0) ---\n", 1)[1])
    assert back.changed == [] and len(_left(sdk, task_id)) == 1
    assert second_seconds < first_seconds + 60, (first_seconds, second_seconds)
    third, _ = runner.playground(PLAYGROUND_IMAGE, task_id, "sandbox-3", host, original, tmp_path / "scratch",
                                 """abc-try --original blocksim '{"simTime": 3600, "HASH_POWERS": [40, 60]}' 3; """
                                 "ls /work/scratch/try/blocksim-2", 300)  # the original is read-only on Modal  # fmt: skip
    assert third.exit_code == 0 and "ran the original source" in third.output, third.output
    assert third.output.split()[-2:] == ["out", "params.json"]  # the copy is gone, the raw output kept
    runner.cleanup(task_id)
    assert _left(sdk, task_id) == []


def test_playground_timeout_stops_the_command_and_the_playground_takes_the_next(runner, sdk, tmp_path):
    task_id = new_task_id()
    host, original = _playground_host(runner, tmp_path)
    outcome, _ = runner.playground(PLAYGROUND_IMAGE, task_id, "sandbox-1", host, original, tmp_path / "scratch",
                                   "echo started; sleep 120", 3)  # fmt: skip
    assert outcome.timed_out and "started" in outcome.output
    outcome, _ = runner.playground(PLAYGROUND_IMAGE, task_id, "sandbox-2", host, original, tmp_path / "scratch",
                                   "echo next", 30)  # fmt: skip
    assert outcome.exit_code == 0 and "next" in outcome.output
    outcome, _ = runner.playground(PLAYGROUND_IMAGE, task_id, "sandbox-3", host, original, tmp_path / "scratch",
                                   "grep x; echo read-nothing", 30)  # grep with no file reads stdin  # fmt: skip
    assert not outcome.timed_out and "read-nothing" in outcome.output and outcome.duration_seconds < 20
    runner.cleanup(task_id)
    assert _left(sdk, task_id) == []


def _task_with_results(runner, tmp_path):
    from types import SimpleNamespace

    from abc_harness.execution.task import RunRecord, Task

    task = Task(runner, tmp_path / "runs")
    plan = {"configurations": [{"name": "base"}, {"name": "slow", "params": {"delay": 60}}], "baseline": {"delay": 1},
            "metrics": metrics("stale_rate")}  # fmt: skip
    (task.artifact_dir / "plan.json").write_text(json.dumps(plan))
    records = [RunRecord(f"{c}__seed-{s}", c, s, {}, status="completed", metrics={"stale_rate": v})
               for c, s, v in [("base", 1, 0.01), ("base", 2, 0.012), ("slow", 1, 0.05), ("slow", 2, 0.058)]]  # fmt: skip
    task.executions = [SimpleNamespace(plan=SimpleNamespace(simulator="simblock"), records=records, validation_records=[], validation=None)]
    return task


def test_a_figure_is_drawn_from_the_results_on_modal(runner, sdk, tmp_path):
    from abc_harness.execution.figures import draw
    from abc_harness.literature.figures import image_size

    script = """import abcplot
abcplot.use_style()
stats = abcplot.summary("stale_rate")
print(stats)
fig, ax = abcplot.figure()
names = list(stats)
ax.errorbar(range(len(names)), [stats[n].mean for n in names], yerr=[stats[n].sd for n in names], fmt="o")
ax.set_ylabel("Stale rate (fraction of blocks)")
abcplot.save(fig)
"""
    task = _task_with_results(runner, tmp_path)
    drawn = draw(task, "stale-rate", script, "Stale rate; mean ± sd over 2 seeds.")
    assert "'base': Stat(mean=0.011" in drawn.output
    assert "not a writable directory" not in drawn.output  # nobody uses the font cache built into the image
    width, _ = image_size(drawn.png_bytes)
    assert 600 <= width <= 700
    assert _left(sdk, task.task_id) == []


def test_figure_scripts_cannot_write_data_or_reach_the_network_on_modal(runner, tmp_path, monkeypatch):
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
    task = _task_with_results(runner, tmp_path)
    with pytest.raises(FigureError, match="wrote no /out/figure.png"):
        draw(task, "probe", script, "probe")
    assert (task.artifact_dir / "figures" / "probe.log").read_text().strip() == "sealed"


def test_a_pdf_is_parsed_offline_on_modal(runner, sdk, tmp_path, monkeypatch):
    from abc_harness.execution.task import Task
    from abc_harness.literature import Library

    monkeypatch.setenv("ANTHROPIC_API_KEY", SECRET)
    task = Task(runner, tmp_path / "runs")
    library = Library(task.artifact_dir, None, task.convert_pdf)
    pdf = Path(__file__).parent / "fixtures" / "pdf" / "handwritten.pdf"
    paper = library.shelve(pdf, "papers/handwritten.pdf")
    library.read(paper.id, time_left=900)
    assert paper.title == "A Tiny Paper About Selfish Mining"
    assert library.locate(paper.id, "Selfish mining lets a pool earn more than its fair share of the blocks.")
    assert task.pdf_parses[0]["revision"].startswith("mineru 4.2.3; models MinerU-4_models_onnx@")
    assert _left(sdk, task.task_id) == []
    log = (task.artifact_dir / "papers" / "local-handwritten" / "pdf" / "parser.log").read_text()
    assert SECRET not in log


def test_parallel_runs_on_modal_finish_in_plan_order(runner, sdk, tmp_path):
    plan = tmp_path / "plan.toml"
    plan.write_text(SIMBLOCK_PLAN.replace("seeds = [3]", "seeds = [1, 2, 3, 4]"), encoding="utf-8")
    result = run_task(plan, runner, lambda p: ("approve", ""), runs_root=tmp_path / "runs")
    assert result.status == "completed", result.stop_reason
    assert [r.run_id for r in result.runs] == [f"tiny__seed-{s}" for s in (1, 2, 3, 4)]
    starts = [e for e in read_trace(result.artifact_dir / "trace.jsonl") if e["event"] in ("run_started", "run_finished")]
    assert [e["event"] for e in starts][:2] == ["run_started", "run_started"]  # the second began before the first ended
    assert _left(sdk, result.task_id) == []


def test_a_large_directory_goes_up_and_comes_back_whole(runner, sdk, tmp_path):
    import hashlib
    import os

    (tmp_path / "big.bin").write_bytes(os.urandom(20 * 1024 * 1024))  # well past Modal's stdin buffer
    before = hashlib.sha256((tmp_path / "big.bin").read_bytes()).hexdigest()
    task_id = new_task_id()
    outcome = runner.run(IMAGE, task_id, "big", tmp_path, "sha256sum big.bin > sum.txt", timeout_seconds=120)
    assert outcome.exit_code == 0
    assert (tmp_path / "sum.txt").read_text().split()[0] == before
    assert hashlib.sha256((tmp_path / "big.bin").read_bytes()).hexdigest() == before
    assert _left(sdk, task_id) == []
