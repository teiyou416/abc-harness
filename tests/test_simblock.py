from __future__ import annotations

import shutil
from pathlib import Path

import pytest
from doubles.fake_runner import _entrypoint

ENTRYPOINT = _entrypoint("simblock")  # docker/simblock/abc_run.py, the image's /opt/abc-harness/run
CONFIG_FILE, MAIN_FILE = ENTRYPOINT.CONFIG_FILE, ENTRYPOINT.MAIN_FILE

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests" / "fixtures" / "simblock"


@pytest.fixture
def source(tmp_path: Path) -> Path:
    dest = tmp_path / "src"
    shutil.copytree(FIXTURES / "source", dest)
    return dest


def test_apply_params_writes_constants_and_seed(source):
    changed = ENTRYPOINT.apply(
        source, {"NUM_OF_NODES": 10, "END_BLOCK_HEIGHT": 50, "INTERVAL": 30000, "CBR_USAGE_RATE": 0.5}, seed=7
    )
    config = (source / CONFIG_FILE).read_text()
    assert changed == [CONFIG_FILE, MAIN_FILE]
    assert "public static final int NUM_OF_NODES = 10; // 600;//800;//6000;" in config
    assert "public static final long INTERVAL = 30000L;" in config
    assert "public static final int END_BLOCK_HEIGHT = 50;" in config
    assert "public static final float CBR_USAGE_RATE = 0.5f;" in config
    # Commented-out duplicates stay untouched.
    assert "// public static final int END_BLOCK_HEIGHT = 100;" in config
    assert "// public static final int NUM_OF_NODES = 600;" in config
    assert "new Random(7L);" in (source / MAIN_FILE).read_text()


def test_apply_params_refuses_when_upstream_source_changed(source):
    config = source / CONFIG_FILE
    config.write_text(config.read_text().replace("public static final long INTERVAL", "public static long INTERVAL"))
    with pytest.raises(ValueError, match="exactly one INTERVAL"):
        ENTRYPOINT.apply(source, {"NUM_OF_NODES": 10, "END_BLOCK_HEIGHT": 3, "INTERVAL": 1}, seed=1)


@pytest.mark.parametrize("params", [
    {"NUM_OF_NODES": 10},
    {"NUM_OF_NODES": 10, "END_BLOCK_HEIGHT": 3, "HASH_POWERS": [1, 2]},
    {"NUM_OF_NODES": 1, "END_BLOCK_HEIGHT": 3},
    {"NUM_OF_NODES": 10.5, "END_BLOCK_HEIGHT": 3},
])  # fmt: skip
def test_invalid_params_are_refused_by_the_entrypoint(source, params):
    with pytest.raises(ValueError):
        ENTRYPOINT.apply(source, params, seed=1)
