# SimBlock orphan rate: 30 s vs 600 s block interval

- Task: `20261124-142100-f970fd`
- Status: **completed** (all planned simulation runs completed)
- Plan version: `0aa7332cd98bc3f90e016363e952ec440796688487e50bddf80977f7393c3aa9`
- Simulator: simblock at `8a1285aa37b832385b0be2ae6f804885a4a7031f`
- Execution image: `sha256:de796d89f939969c4e398e4ca53741a921ed24173b4dbce2208e2a5043e1b41f` (built as `abc-harness-sim:simblock-8a1285a`)
- Active runtime: 66.6s; waiting for the researcher: 0.0s
- **Approved by tuning script, not by the researcher.**
- Researcher's request: In SimBlock, with 300 nodes and 100 blocks, is the orphan rate higher at a 30 s block interval than at 600 s?

Question: With 300 nodes and 100 blocks in SimBlock, is the orphan rate higher at a 30 s target block interval than at 600 s?

## Agent summary

The agent wrote this summary. Every number in it must match the Results table below,
which is computed from `results.json` and the raw output.

**Yes. In SimBlock the orphan rate is clearly higher at a 30 s block interval than at 600 s.**

I ran plan version 0aa7332c…. It used 300 nodes, 100 blocks and 10 seeds per configuration. All 20 runs completed, and none failed or timed out.

| Interval | Orphan rate, mean ± sample SD | t90 (ms) |
|---|---|---|
| 30 s | 0.0429 ± 0.0149 | 2156 ± 98 |
| 600 s | 0.00099 ± 0.0031 | 2184 ± 98 |

- **Size of the gap:** the 30 s rate is about 4.3% against about 0.1% at 600 s. The gap is several times the seed-to-seed spread.
- **Why:** the propagation time (t90) is almost the same in both cases, about 2.2 s. The difference therefore comes from how often a second block is found before the first has spread, not from slower propagation.
- **600 s is close to zero:** at 600 s the mean of 0.00099 is about one orphan in 1,000 blocks. With only 100 blocks per run, I would treat it as "near zero" rather than a precise value.

**Limits:**
- These results hold only for SimBlock's built-in network model and its default parameters (535 kB blocks, compact block relay share 0.964, churn node share 0.976).
- I found no paper that supports those parameter values, so they are an assumption.
- Runs of 100 blocks give coarse orphan counts.
- Blocks still in flight when a run stops may not be resolved.
- I did not cite any papers.

## Planned versus completed runs

| Configuration | Planned | Completed | Not completed |
|---|---|---|---|
| interval_30s | 10 | 10 | - |
| interval_600s | 10 | 10 | - |

## Results

Each value is the mean over completed runs, with the sample standard deviation and the number of runs. Built-in metric definitions are in `src/abc_harness/simulators/simblock.py`.

| Configuration | orphan_rate | t90_ms |
|---|---|---|
| interval_30s | 0.0429 ± 0.0149 (n=10) | 2156.5 ± 97.8 (n=10) |
| interval_600s | 0.0010 ± 0.0031 (n=10) | 2183.6 ± 98.1 (n=10) |

## Citations

The plan cites no paper.

2 searches found 14 papers, all listed in `literature.json`.

## Simulation runs

| Run | Status | orphan_rate | t90_ms | Raw output | Changes |
|---|---|---|---|---|---|
| interval_30s__seed-1 | completed | 0.0385 | 2067.6 | [stdout.txt](raw/interval_30s__seed-1/stdout.txt), [stderr.txt](raw/interval_30s__seed-1/stderr.txt), [blockList.txt](raw/interval_30s__seed-1/blockList.txt), [static.json](raw/interval_30s__seed-1/static.json) | [diff](changes/interval_30s__seed-1.diff) |
| interval_30s__seed-2 | completed | 0.0476 | 2270.7 | [stdout.txt](raw/interval_30s__seed-2/stdout.txt), [stderr.txt](raw/interval_30s__seed-2/stderr.txt), [blockList.txt](raw/interval_30s__seed-2/blockList.txt), [static.json](raw/interval_30s__seed-2/static.json) | [diff](changes/interval_30s__seed-2.diff) |
| interval_30s__seed-3 | completed | 0.0291 | 2080.5 | [stdout.txt](raw/interval_30s__seed-3/stdout.txt), [stderr.txt](raw/interval_30s__seed-3/stderr.txt), [blockList.txt](raw/interval_30s__seed-3/blockList.txt), [static.json](raw/interval_30s__seed-3/static.json) | [diff](changes/interval_30s__seed-3.diff) |
| interval_30s__seed-4 | completed | 0.0388 | 2164.2 | [stdout.txt](raw/interval_30s__seed-4/stdout.txt), [stderr.txt](raw/interval_30s__seed-4/stderr.txt), [blockList.txt](raw/interval_30s__seed-4/blockList.txt), [static.json](raw/interval_30s__seed-4/static.json) | [diff](changes/interval_30s__seed-4.diff) |
| interval_30s__seed-5 | completed | 0.0476 | 2106.2 | [stdout.txt](raw/interval_30s__seed-5/stdout.txt), [stderr.txt](raw/interval_30s__seed-5/stderr.txt), [blockList.txt](raw/interval_30s__seed-5/blockList.txt), [static.json](raw/interval_30s__seed-5/static.json) | [diff](changes/interval_30s__seed-5.diff) |
| interval_30s__seed-6 | completed | 0.0196 | 2066.8 | [stdout.txt](raw/interval_30s__seed-6/stdout.txt), [stderr.txt](raw/interval_30s__seed-6/stderr.txt), [blockList.txt](raw/interval_30s__seed-6/blockList.txt), [static.json](raw/interval_30s__seed-6/static.json) | [diff](changes/interval_30s__seed-6.diff) |
| interval_30s__seed-7 | completed | 0.0741 | 2263.6 | [stdout.txt](raw/interval_30s__seed-7/stdout.txt), [stderr.txt](raw/interval_30s__seed-7/stderr.txt), [blockList.txt](raw/interval_30s__seed-7/blockList.txt), [static.json](raw/interval_30s__seed-7/static.json) | [diff](changes/interval_30s__seed-7.diff) |
| interval_30s__seed-8 | completed | 0.0388 | 2323.0 | [stdout.txt](raw/interval_30s__seed-8/stdout.txt), [stderr.txt](raw/interval_30s__seed-8/stderr.txt), [blockList.txt](raw/interval_30s__seed-8/blockList.txt), [static.json](raw/interval_30s__seed-8/static.json) | [diff](changes/interval_30s__seed-8.diff) |
| interval_30s__seed-9 | completed | 0.0566 | 2163.2 | [stdout.txt](raw/interval_30s__seed-9/stdout.txt), [stderr.txt](raw/interval_30s__seed-9/stderr.txt), [blockList.txt](raw/interval_30s__seed-9/blockList.txt), [static.json](raw/interval_30s__seed-9/static.json) | [diff](changes/interval_30s__seed-9.diff) |
| interval_30s__seed-10 | completed | 0.0385 | 2059.1 | [stdout.txt](raw/interval_30s__seed-10/stdout.txt), [stderr.txt](raw/interval_30s__seed-10/stderr.txt), [blockList.txt](raw/interval_30s__seed-10/blockList.txt), [static.json](raw/interval_30s__seed-10/static.json) | [diff](changes/interval_30s__seed-10.diff) |
| interval_600s__seed-1 | completed | 0.0000 | 2161.4 | [stdout.txt](raw/interval_600s__seed-1/stdout.txt), [stderr.txt](raw/interval_600s__seed-1/stderr.txt), [blockList.txt](raw/interval_600s__seed-1/blockList.txt), [static.json](raw/interval_600s__seed-1/static.json) | [diff](changes/interval_600s__seed-1.diff) |
| interval_600s__seed-2 | completed | 0.0000 | 2194.1 | [stdout.txt](raw/interval_600s__seed-2/stdout.txt), [stderr.txt](raw/interval_600s__seed-2/stderr.txt), [blockList.txt](raw/interval_600s__seed-2/blockList.txt), [static.json](raw/interval_600s__seed-2/static.json) | [diff](changes/interval_600s__seed-2.diff) |
| interval_600s__seed-3 | completed | 0.0000 | 2176.0 | [stdout.txt](raw/interval_600s__seed-3/stdout.txt), [stderr.txt](raw/interval_600s__seed-3/stderr.txt), [blockList.txt](raw/interval_600s__seed-3/blockList.txt), [static.json](raw/interval_600s__seed-3/static.json) | [diff](changes/interval_600s__seed-3.diff) |
| interval_600s__seed-4 | completed | 0.0000 | 2242.3 | [stdout.txt](raw/interval_600s__seed-4/stdout.txt), [stderr.txt](raw/interval_600s__seed-4/stderr.txt), [blockList.txt](raw/interval_600s__seed-4/blockList.txt), [static.json](raw/interval_600s__seed-4/static.json) | [diff](changes/interval_600s__seed-4.diff) |
| interval_600s__seed-5 | completed | 0.0000 | 2213.6 | [stdout.txt](raw/interval_600s__seed-5/stdout.txt), [stderr.txt](raw/interval_600s__seed-5/stderr.txt), [blockList.txt](raw/interval_600s__seed-5/blockList.txt), [static.json](raw/interval_600s__seed-5/static.json) | [diff](changes/interval_600s__seed-5.diff) |
| interval_600s__seed-6 | completed | 0.0099 | 2067.9 | [stdout.txt](raw/interval_600s__seed-6/stdout.txt), [stderr.txt](raw/interval_600s__seed-6/stderr.txt), [blockList.txt](raw/interval_600s__seed-6/blockList.txt), [static.json](raw/interval_600s__seed-6/static.json) | [diff](changes/interval_600s__seed-6.diff) |
| interval_600s__seed-7 | completed | 0.0000 | 2125.5 | [stdout.txt](raw/interval_600s__seed-7/stdout.txt), [stderr.txt](raw/interval_600s__seed-7/stderr.txt), [blockList.txt](raw/interval_600s__seed-7/blockList.txt), [static.json](raw/interval_600s__seed-7/static.json) | [diff](changes/interval_600s__seed-7.diff) |
| interval_600s__seed-8 | completed | 0.0000 | 2373.0 | [stdout.txt](raw/interval_600s__seed-8/stdout.txt), [stderr.txt](raw/interval_600s__seed-8/stderr.txt), [blockList.txt](raw/interval_600s__seed-8/blockList.txt), [static.json](raw/interval_600s__seed-8/static.json) | [diff](changes/interval_600s__seed-8.diff) |
| interval_600s__seed-9 | completed | 0.0000 | 2253.9 | [stdout.txt](raw/interval_600s__seed-9/stdout.txt), [stderr.txt](raw/interval_600s__seed-9/stderr.txt), [blockList.txt](raw/interval_600s__seed-9/blockList.txt), [static.json](raw/interval_600s__seed-9/static.json) | [diff](changes/interval_600s__seed-9.diff) |
| interval_600s__seed-10 | completed | 0.0000 | 2028.6 | [stdout.txt](raw/interval_600s__seed-10/stdout.txt), [stderr.txt](raw/interval_600s__seed-10/stderr.txt), [blockList.txt](raw/interval_600s__seed-10/blockList.txt), [static.json](raw/interval_600s__seed-10/static.json) | [diff](changes/interval_600s__seed-10.diff) |

## Reproduce

Rerun the approved plan:

```bash
uv run abc-harness run runs/20261124-142100-f970fd/plan.json
```

Recalculate a run's metrics from its raw output without the harness:

```bash
python3 scripts/recompute_metric.py runs/20261124-142100-f970fd/raw/<run_id> --nodes <NUM_OF_NODES>
```
