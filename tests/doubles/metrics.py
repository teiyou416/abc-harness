"""Plan metrics for tests: the common metrics with the definitions the example metric scripts implement."""

from __future__ import annotations

from typing import Any

DEFINITIONS = {
    "t90_ms": "mean over blocks of the ms until ceil(0.9 x NUM_OF_NODES) nodes received the block, from stdout.txt",
    "orphan_rate": "orphan blocks / all blocks in blockList.txt",
    "stale_rate": "Stale Blocks / Total Blocks in SimOutput.csv",
    "node0_block_share": "main-chain blocks mined by node 0 / main-chain blocks, from Chain.csv",
}


def metrics(*names: str) -> list[dict[str, Any]]:
    """Plan metrics, each a name with its definition."""
    return [{"name": n, "definition": DEFINITIONS.get(n, f"the quantity {n}")} for n in names]


def toml_metrics(*names: str) -> str:
    """The same as a TOML `metrics = [...]` line."""
    items = ", ".join(f'{{name = "{m["name"]}", definition = "{m["definition"]}"}}' for m in metrics(*names))
    return f"metrics = [{items}]"


def mean_check(metric: str, expected: float, tolerance: float) -> str:
    """A validation check script: the mean of one metric over the validation runs is expected ± tolerance."""
    return f'''import json, statistics, sys
DATA = "/data"
values = [m["{metric}"] for m in json.load(open(DATA + "/metrics.json")).values()]
mean = statistics.fmean(values)
print(f"mean {metric} {{mean:.6g}}, required {expected} ± {tolerance}")
sys.exit(0 if abs(mean - {expected}) <= {tolerance} else 1)
'''
