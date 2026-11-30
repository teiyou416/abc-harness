from __future__ import annotations

from pathlib import Path

import pytest

SMALL_PLAN = """\
title = "Small test plan"
question = "Does the harness run what was approved?"
simulator = "simblock"
rationale = "Test fixture."
seeds = [1, 2]
metrics = [{{ name = "t90_ms", definition = "mean over blocks of the ms until ceil(0.9 x NUM_OF_NODES) nodes received the block, from stdout.txt" }}, {{ name = "orphan_rate", definition = "orphan blocks / all blocks in blockList.txt" }}]
run_timeout_seconds = 5

[baseline]
NUM_OF_NODES = 10
END_BLOCK_HEIGHT = 3

[[configurations]]
name = "base"

[[configurations]]
name = "fast"
params = {{ INTERVAL = {interval} }}
"""


@pytest.fixture
def write_plan(tmp_path: Path):
    """Write the small test plan, optionally with a different INTERVAL, and return its path."""

    def _write(interval: int = 30000, name: str = "plan.toml") -> Path:
        path = tmp_path / name
        path.write_text(SMALL_PLAN.format(interval=interval), encoding="utf-8")
        return path

    return _write


@pytest.fixture(autouse=True)
def isolated_abc_home(tmp_path_factory, monkeypatch):
    """No test reads or writes the researcher's real ~/.abc (its .env holds real keys)."""
    monkeypatch.setenv("ABC_HOME", str(tmp_path_factory.mktemp("abc_home")))
