"""Integration tests against real Modal Sandboxes. Run with `make test-modal`; they cost a few cents.

They need MODAL_TOKEN_ID and MODAL_TOKEN_SECRET in .env. The comparisons with Docker also need the local images.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from abc_harness.agent.secrets import Secrets
from abc_harness.execution.modal_runner import TASK_TAG, ModalRunner, ModalSdk
from abc_harness.execution.runner import DockerRunner
from abc_harness.execution.task import new_task_id, run_task
from abc_harness.simulators import SIMULATORS
from abc_harness.simulators.simblock import SimBlock

pytestmark = pytest.mark.modal
SECRET = "sk-ant-test-secret-that-must-not-leak"
IMAGE = SimBlock.image_tag

SIMBLOCK_PLAN = """
title = "Modal integration"
question = "Does a tiny SimBlock run give the same output on Modal?"
simulator = "simblock"
rationale = "Integration test."
seeds = [3]
metrics = ["t90_ms", "orphan_rate"]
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
metrics = ["stale_rate", "node0_block_share"]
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
    return ModalRunner(sdk, {sim.image_tag: sim.docker_context for sim in SIMULATORS.values()})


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
