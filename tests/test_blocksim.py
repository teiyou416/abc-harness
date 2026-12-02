from __future__ import annotations

import shutil
from pathlib import Path

import pytest
from doubles.fake_runner import FakeRunner, _entrypoint

from abc_harness.execution import raw_archive
from abc_harness.execution.task import run_task
from abc_harness.simulators import SIMULATORS

ENTRYPOINT = _entrypoint("blocksim")  # docker/blocksim/abc_run.py, the image's /opt/abc-harness/run
CONFIG_FILE, MAIN_FILE = ENTRYPOINT.CONFIG_FILE, ENTRYPOINT.MAIN_FILE
BLOCKSIM = SIMULATORS["blocksim"]

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests" / "fixtures" / "blocksim"
BASE = {"simTime": 86400, "HASH_POWERS": [50, 20, 30]}


@pytest.fixture
def source(tmp_path: Path) -> Path:
    dest = tmp_path / "src"
    shutil.copytree(FIXTURES / "source", dest)
    return dest


def test_apply_params_edits_only_the_bitcoin_block(source):
    params = {"simTime": 3600, "HASH_POWERS": [70, 30], "Bdelay": 60, "Ttechnique": "Light", "hasTrans": False}
    changed = ENTRYPOINT.apply(source, params, seed=9)
    config = (source / CONFIG_FILE).read_text()
    assert changed == [CONFIG_FILE, MAIN_FILE]
    assert "    model = 1\n" in config
    assert "        Bdelay = 60  # average block propogation delay" in config
    assert "        NODES = [Node(id=0, hashPower=70), Node(id=1, hashPower=30)]" in config
    assert "        Nn = 2  # the total number of nodes" in config
    assert "        simTime = 3600  # the simulation length" in config
    assert "        Ttechnique = 'Light'  # Full/Light" in config
    assert "        hasTrans = False  # True/False" in config
    bitcoin = config.split("if model == 1:")[1].split("if model == 2:")[0]
    assert "        Runs = 1  # Number of simulation runs" in bitcoin
    # The base and Ethereum blocks keep their upstream values.
    assert "        Binterval = 600  # base model value that must stay untouched" in config
    assert "        Runs = 2  # Number of simulation runs" in config.split("if model == 1:")[0]
    assert "        Binterval = 12.42  # Ethereum value that must stay untouched" in config
    main = (source / MAIN_FILE).read_text()
    assert "    _abc_random.seed(9)\n    _abc_numpy.random.seed(9)\n    main()" in main


def test_apply_params_refuses_when_upstream_source_changed(source):
    config = source / CONFIG_FILE
    config.write_text(config.read_text().replace("        Bdelay = 0.42", "        BlockDelay = 0.42"))
    with pytest.raises(ValueError, match="exactly one Bdelay"):
        ENTRYPOINT.apply(source, {**BASE, "Bdelay": 1}, seed=1)


@pytest.mark.parametrize(
    "params",
    [
        {"simTime": 86400},
        {**BASE, "NUM_OF_NODES": 10},
        {**BASE, "HASH_POWERS": [100]},
        {**BASE, "HASH_POWERS": [50, 0]},
        {**BASE, "HASH_POWERS": [50, True]},
        {**BASE, "hasTrans": 1},
        {**BASE, "Ttechnique": "Medium"},
        {**BASE, "Bdelay": -1},
        {**BASE, "Bdelay": 0},
        {**BASE, "Ttechnique": "Full"},
        {**BASE, "Tdelay": 5.1},
        {**BASE, "Tfee": 0},
        {**BASE, "simTime": "86400"},
    ],
)
def test_invalid_params_are_refused_by_the_entrypoint(params):
    with pytest.raises(ValueError):
        ENTRYPOINT.check(params)


def test_example_plan_runs_in_the_blocksim_image(tmp_path):
    runner = FakeRunner()
    result = run_task(ROOT / "examples" / "blocksim-baseline.toml", runner, lambda p: ("approve", ""),
                      runs_root=tmp_path / "runs")  # fmt: skip
    assert result.status == "completed"
    assert set(runner.images) == {runner.image_info(BLOCKSIM.image_tag)["image_id"]}
    assert len(runner.runs) == 10
    assert result.runs[0].metrics == {"stale_rate": 0.2, "node0_block_share": 0.625}
    assert "raw/delay-60s__seed-5/Chain.csv" in raw_archive.members(result.folder / "record")


def test_capability_card_lists_every_parameter():
    card = BLOCKSIM.describe()
    for name in ("simTime", "HASH_POWERS", "Bdelay", "Ttechnique"):
        assert f"| {name} |" in card
    assert "BS-N2" in card and "Revision: BlockSim 603361d" in card


def test_a_run_with_another_simulators_parameters_fails_with_the_reason(tmp_path, write_plan):
    plan = write_plan().read_text().replace('simulator = "simblock"', 'simulator = "blocksim"')
    (tmp_path / "wrong.toml").write_text(plan)
    result = run_task(tmp_path / "wrong.toml", FakeRunner(), lambda p: ("approve", ""), runs_root=tmp_path / "runs",
                      metric_script=ROOT / "examples" / "metrics" / "blocksim.py")  # fmt: skip
    assert result.status == "failed"
    assert all("params.json: BlockSim does not accept parameters: END_BLOCK_HEIGHT" in r.error for r in result.runs)
