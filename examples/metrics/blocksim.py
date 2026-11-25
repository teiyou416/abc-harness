"""Example metric script for BlockSim: stale_rate and node0_block_share.

A metric script reads one simulation run's raw output from /data (read-only) and
writes /out/metrics.json, an object of metric name to number. /data holds the
files the run kept (stdout.txt, stderr.txt, SimOutput.csv, Chain.csv,
Profit.csv, InputConfig.csv, result.xlsx) and params.json (the run's parameters
and seed). Copy this file to analysis/metrics.py and change it to compute the
metrics your plan defines.

- stale_rate: Stale Blocks divided by Total Blocks in SimOutput.csv.
- node0_block_share: the share of main-chain blocks (Block Depth > 0 in
  Chain.csv) mined by node 0.
"""

import csv
import json
from pathlib import Path

DATA, OUT = Path("/data"), Path("/out")


def rows(path):
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def stale_rate():
    sim = rows(DATA / "SimOutput.csv")
    if len(sim) != 1:
        raise SystemExit(f"SimOutput.csv should hold one run, found {len(sim)}")
    total = float(sim[0]["Total Blocks"])
    if total <= 0:
        raise SystemExit("the run produced no blocks")
    return float(sim[0]["Stale Blocks"]) / total


def node0_block_share():
    chain = [r for r in rows(DATA / "Chain.csv") if int(float(r["Block Depth"])) > 0]
    if not chain:
        raise SystemExit("the main chain holds no block beyond genesis")
    return sum(1 for r in chain if r["Miner ID"] and int(float(r["Miner ID"])) == 0) / len(chain)


metrics = {"stale_rate": stale_rate(), "node0_block_share": node0_block_share()}
(OUT / "metrics.json").write_text(json.dumps(metrics), encoding="utf-8")
