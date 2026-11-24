# SimBlock: block interval versus propagation and orphans

- Task: `20261119-014353-054fd7`
- Status: **rejected** (plan rejected by researcher)
- Plan version: `c42864a45c17b21e9b31b639f6cd62decb03b1ca407c9cc248c09427618842fe`
- Simulator: simblock at `not prepared`
- Execution image: `not used` (`-`)
- Active runtime: 0.0s; waiting for the researcher: 0.0s

Question: With 300 nodes, how do the time for a block to reach 90% of nodes and the orphan rate change when the block interval shrinks from 600 s to 30 s?

## Planned versus completed runs

| Configuration | Planned | Completed | Not completed |
|---|---|---|---|
| interval-600s | 5 | 0 | interval-600s__seed-1 (missing), interval-600s__seed-2 (missing), interval-600s__seed-3 (missing), interval-600s__seed-4 (missing), interval-600s__seed-5 (missing) |
| interval-30s | 5 | 0 | interval-30s__seed-1 (missing), interval-30s__seed-2 (missing), interval-30s__seed-3 (missing), interval-30s__seed-4 (missing), interval-30s__seed-5 (missing) |

## Results

Each value is the mean over completed runs, with the sample standard deviation and the number of runs. Metric definitions are in `src/abc_harness/simulators/simblock.py`.

| Configuration | t90_ms | orphan_rate |
|---|---|---|
| interval-600s | no data | no data |
| interval-30s | no data | no data |

## Simulation runs

| Run | Status | t90_ms | orphan_rate | Raw output | Changes |
|---|---|---|---|---|---|
| interval-600s__seed-1 | missing | - | - | - | - |
| interval-600s__seed-2 | missing | - | - | - | - |
| interval-600s__seed-3 | missing | - | - | - | - |
| interval-600s__seed-4 | missing | - | - | - | - |
| interval-600s__seed-5 | missing | - | - | - | - |
| interval-30s__seed-1 | missing | - | - | - | - |
| interval-30s__seed-2 | missing | - | - | - | - |
| interval-30s__seed-3 | missing | - | - | - | - |
| interval-30s__seed-4 | missing | - | - | - | - |
| interval-30s__seed-5 | missing | - | - | - | - |

## Reproduce

Rerun the approved plan:

```bash
uv run abc-harness run examples/simblock-baseline.toml
```

Recalculate a run's metrics from its raw output without the harness:

```bash
python3 scripts/recompute_metric.py runs/20261119-014353-054fd7/raw/<run_id> --nodes <NUM_OF_NODES>
```
