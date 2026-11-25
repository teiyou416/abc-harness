# SimBlock: block interval versus propagation and orphans

- Task: `20261119-014353-ebeb55`
- Status: **completed** (all planned simulation runs completed)
- Plan version: `c42864a45c17b21e9b31b639f6cd62decb03b1ca407c9cc248c09427618842fe`
- Simulator: simblock at `8a1285aa37b832385b0be2ae6f804885a4a7031f`
- Execution image: `abc-harness-sim:simblock-8a1285a` (`sha256:3a153098e01f41f70abbfca2a4f99c0ad720575fdfb336f2561d5809b1a51343`)
- Active runtime: 23.5s; waiting for the researcher: 0.0s

Question: With 300 nodes, how do the time for a block to reach 90% of nodes and the orphan rate change when the block interval shrinks from 600 s to 30 s?

## Planned versus completed runs

| Configuration | Planned | Completed | Not completed |
|---|---|---|---|
| interval-600s | 5 | 5 | - |
| interval-30s | 5 | 5 | - |

## Results

Each value is the mean over completed runs, with the sample standard deviation and the number of runs. Metric definitions are in `src/abc_harness/simulators/simblock.py`.

| Configuration | t90_ms | orphan_rate |
|---|---|---|
| interval-600s | 2197.5 ± 31.8 (n=5) | 0.0000 ± 0.0000 (n=5) |
| interval-30s | 2137.8 ± 83.0 (n=5) | 0.0403 ± 0.0077 (n=5) |

## Simulation runs

| Run | Status | t90_ms | orphan_rate | Raw output | Changes |
|---|---|---|---|---|---|
| interval-600s__seed-1 | completed | 2161.4 | 0.0000 | [stdout.txt](raw/interval-600s__seed-1/stdout.txt), [stderr.txt](raw/interval-600s__seed-1/stderr.txt), [blockList.txt](raw/interval-600s__seed-1/blockList.txt), [static.json](raw/interval-600s__seed-1/static.json) | [diff](changes/interval-600s__seed-1.diff) |
| interval-600s__seed-2 | completed | 2194.1 | 0.0000 | [stdout.txt](raw/interval-600s__seed-2/stdout.txt), [stderr.txt](raw/interval-600s__seed-2/stderr.txt), [blockList.txt](raw/interval-600s__seed-2/blockList.txt), [static.json](raw/interval-600s__seed-2/static.json) | [diff](changes/interval-600s__seed-2.diff) |
| interval-600s__seed-3 | completed | 2176.0 | 0.0000 | [stdout.txt](raw/interval-600s__seed-3/stdout.txt), [stderr.txt](raw/interval-600s__seed-3/stderr.txt), [blockList.txt](raw/interval-600s__seed-3/blockList.txt), [static.json](raw/interval-600s__seed-3/static.json) | [diff](changes/interval-600s__seed-3.diff) |
| interval-600s__seed-4 | completed | 2242.3 | 0.0000 | [stdout.txt](raw/interval-600s__seed-4/stdout.txt), [stderr.txt](raw/interval-600s__seed-4/stderr.txt), [blockList.txt](raw/interval-600s__seed-4/blockList.txt), [static.json](raw/interval-600s__seed-4/static.json) | [diff](changes/interval-600s__seed-4.diff) |
| interval-600s__seed-5 | completed | 2213.6 | 0.0000 | [stdout.txt](raw/interval-600s__seed-5/stdout.txt), [stderr.txt](raw/interval-600s__seed-5/stderr.txt), [blockList.txt](raw/interval-600s__seed-5/blockList.txt), [static.json](raw/interval-600s__seed-5/static.json) | [diff](changes/interval-600s__seed-5.diff) |
| interval-30s__seed-1 | completed | 2067.6 | 0.0385 | [stdout.txt](raw/interval-30s__seed-1/stdout.txt), [stderr.txt](raw/interval-30s__seed-1/stderr.txt), [blockList.txt](raw/interval-30s__seed-1/blockList.txt), [static.json](raw/interval-30s__seed-1/static.json) | [diff](changes/interval-30s__seed-1.diff) |
| interval-30s__seed-2 | completed | 2270.7 | 0.0476 | [stdout.txt](raw/interval-30s__seed-2/stdout.txt), [stderr.txt](raw/interval-30s__seed-2/stderr.txt), [blockList.txt](raw/interval-30s__seed-2/blockList.txt), [static.json](raw/interval-30s__seed-2/static.json) | [diff](changes/interval-30s__seed-2.diff) |
| interval-30s__seed-3 | completed | 2080.5 | 0.0291 | [stdout.txt](raw/interval-30s__seed-3/stdout.txt), [stderr.txt](raw/interval-30s__seed-3/stderr.txt), [blockList.txt](raw/interval-30s__seed-3/blockList.txt), [static.json](raw/interval-30s__seed-3/static.json) | [diff](changes/interval-30s__seed-3.diff) |
| interval-30s__seed-4 | completed | 2164.2 | 0.0388 | [stdout.txt](raw/interval-30s__seed-4/stdout.txt), [stderr.txt](raw/interval-30s__seed-4/stderr.txt), [blockList.txt](raw/interval-30s__seed-4/blockList.txt), [static.json](raw/interval-30s__seed-4/static.json) | [diff](changes/interval-30s__seed-4.diff) |
| interval-30s__seed-5 | completed | 2106.2 | 0.0476 | [stdout.txt](raw/interval-30s__seed-5/stdout.txt), [stderr.txt](raw/interval-30s__seed-5/stderr.txt), [blockList.txt](raw/interval-30s__seed-5/blockList.txt), [static.json](raw/interval-30s__seed-5/static.json) | [diff](changes/interval-30s__seed-5.diff) |

## Reproduce

Rerun the approved plan:

```bash
uv run abc-harness run examples/simblock-baseline.toml
```

Recalculate a run's metrics from its raw output without the harness:

```bash
python3 scripts/recompute_metric.py runs/20261119-014353-ebeb55/raw/<run_id> --nodes <NUM_OF_NODES>
```
