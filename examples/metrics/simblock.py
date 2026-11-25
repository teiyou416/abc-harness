"""Example metric script for SimBlock: t90_ms and orphan_rate.

A metric script reads one simulation run's raw output from /data (read-only) and
writes /out/metrics.json, an object of metric name to number. /data holds the
files the run kept (stdout.txt, stderr.txt, blockList.txt, static.json) and
params.json (the run's parameters and seed). Copy this file to
analysis/metrics.py and change it to compute the metrics your plan defines.

- t90_ms: for each block section in stdout, the propagation time in milliseconds
  at which ceil(0.9 * NUM_OF_NODES) nodes had received the block; the mean over
  all blocks that reached that many nodes.
- orphan_rate: the number of "Orphan" lines divided by the number of all lines
  in blockList.txt.
"""

import json
import math
import re
import statistics
from pathlib import Path

DATA, OUT = Path("/data"), Path("/out")
BLOCK_HEADER = re.compile(r"^\S+@[0-9a-f]+:(\d+)$")
PROPAGATION_LINE = re.compile(r"^(\d+),(\d+)$")


def propagation_times(stdout):
    """For each block section in stdout, the reception times in milliseconds."""
    sections, current = [], None
    for raw in stdout.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if BLOCK_HEADER.match(line):
            current = []
            sections.append(current)
        elif current is not None and (m := PROPAGATION_LINE.match(line)):
            current.append(int(m.group(2)))
        else:
            current = None
    return [s for s in sections if s]


def t90_ms(stdout, num_nodes):
    needed = math.ceil(0.9 * num_nodes)
    times = [sorted(t)[needed - 1] for t in propagation_times(stdout) if len(t) >= needed]
    if not times:
        raise SystemExit("no block reached 90% of nodes; t90_ms is undefined")
    return statistics.fmean(times)


def orphan_rate(block_list):
    lines = [line for line in block_list.read_text(encoding="utf-8").splitlines() if line.strip()]
    if not lines:
        raise SystemExit("blockList.txt is empty")
    return sum(1 for line in lines if line.startswith("Orphan")) / len(lines)


params = json.loads((DATA / "params.json").read_text(encoding="utf-8"))["params"]
metrics = {
    "t90_ms": t90_ms(DATA / "stdout.txt", params["NUM_OF_NODES"]),
    "orphan_rate": orphan_rate(DATA / "blockList.txt"),
}
(OUT / "metrics.json").write_text(json.dumps(metrics), encoding="utf-8")
