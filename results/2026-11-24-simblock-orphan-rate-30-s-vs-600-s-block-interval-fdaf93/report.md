# SimBlock orphan rate: 30 s vs 600 s block interval

- Task: `20261124-152109-fdaf93`
- Status: **completed** (all planned simulation runs completed)
- Plan version: `d5a420c394268b92a846a11f9ab72e5dc1c3cea7430db2256413e64e5372fd20`
- Simulator: simblock at `8a1285aa37b832385b0be2ae6f804885a4a7031f`
- Execution image: `sha256:de796d89f939969c4e398e4ca53741a921ed24173b4dbce2208e2a5043e1b41f` (built as `abc-harness-sim:simblock-8a1285a`)
- Active runtime: 61.5s; waiting for the researcher: 0.0s
- **Approved by tuning script, not by the researcher.**
- Researcher's request: In SimBlock, with 300 nodes and 100 blocks, is the orphan rate higher at a 30 s block interval than at 600 s?

Question: With 300 nodes and 100 blocks, is the orphan rate higher at a 30 s target block interval than at 600 s in SimBlock?

## Agent summary

The agent wrote this summary. Every number in it must match the Results table below,
which is computed from `results.json` and the raw output.

Yes. In SimBlock the orphan rate is clearly higher at a 30 s block interval than at 600 s.

Plan version d5a420c3… was approved and run. All 10 of 10 planned runs completed in each configuration, with seeds 1–10 and none failed. Settings were 300 nodes and 100 blocks, varying only INTERVAL.

| Interval | Mean orphan_rate | Standard deviation (n=10) |
|---|---|---|
| 30 s | 0.0429 | 0.0149 |
| 600 s | 0.00099 | 0.0031 |

At 30 s about 4.3% of blocks were orphaned. At 600 s the mean is about 0.1%, which is roughly one orphan in a single seed out of ten. The gap is much larger than the seed-to-seed spread. I did not make a figure, since the table says it as well.

**Limits:**
- With only 100 blocks, one orphan is about 1% of the rate, so the 600 s value is very coarse.
- The result applies only to SimBlock's default network, latency and block size (535 kB), none of which I varied, and to honest mining.
- I ran no significance test. The separation is large relative to the spread, but I only have 10 seeds per configuration.

**Paper used:** "Optimizing Peer Selection for Performance Enhancement of Bitcoin Peer-to-Peer Network" (Jamal & Kataoka). I cited it only for the expectation that shorter block intervals raise fork frequency. It set no parameter values.

## Planned versus completed runs

| Configuration | Planned | Completed | Not completed |
|---|---|---|---|
| interval_30s | 10 | 10 | - |
| interval_600s | 10 | 10 | - |

## Results

Each value is the mean over completed runs, with the sample standard deviation and the number of runs. Built-in metric definitions are in `src/abc_harness/simulators/simblock.py`.

| Configuration | orphan_rate |
|---|---|
| interval_30s | 0.0429 ± 0.0149 (n=10) |
| interval_600s | 0.0010 ± 0.0031 (n=10) |

## Citations

- **Hypothesis that shorter block intervals increase forking (orphan rate); not used as a parameter value**: [Optimizing Peer Selection for Performance Enhancement of Bitcoin Peer-to-Peer Network](https://openalex.org/W2954177384) (2019, Research Archive of Indian Institute of Technology Hyderabad (Indian Institute of Technology Hyderabad)): "Decreasing the block interval time or increasing the block size may increase the probability of inconsistency, leading to frequent blockchain fork in the Bitcoin network." (quote found in abstract)

1 searches found 14 papers, all listed in `literature.json`.

## Simulation runs

| Run | Status | orphan_rate | Raw output | Changes |
|---|---|---|---|---|
| interval_30s__seed-1 | completed | 0.0385 | [stdout.txt](raw/interval_30s__seed-1/stdout.txt), [stderr.txt](raw/interval_30s__seed-1/stderr.txt), [blockList.txt](raw/interval_30s__seed-1/blockList.txt), [static.json](raw/interval_30s__seed-1/static.json) | [diff](changes/interval_30s__seed-1.diff) |
| interval_30s__seed-2 | completed | 0.0476 | [stdout.txt](raw/interval_30s__seed-2/stdout.txt), [stderr.txt](raw/interval_30s__seed-2/stderr.txt), [blockList.txt](raw/interval_30s__seed-2/blockList.txt), [static.json](raw/interval_30s__seed-2/static.json) | [diff](changes/interval_30s__seed-2.diff) |
| interval_30s__seed-3 | completed | 0.0291 | [stdout.txt](raw/interval_30s__seed-3/stdout.txt), [stderr.txt](raw/interval_30s__seed-3/stderr.txt), [blockList.txt](raw/interval_30s__seed-3/blockList.txt), [static.json](raw/interval_30s__seed-3/static.json) | [diff](changes/interval_30s__seed-3.diff) |
| interval_30s__seed-4 | completed | 0.0388 | [stdout.txt](raw/interval_30s__seed-4/stdout.txt), [stderr.txt](raw/interval_30s__seed-4/stderr.txt), [blockList.txt](raw/interval_30s__seed-4/blockList.txt), [static.json](raw/interval_30s__seed-4/static.json) | [diff](changes/interval_30s__seed-4.diff) |
| interval_30s__seed-5 | completed | 0.0476 | [stdout.txt](raw/interval_30s__seed-5/stdout.txt), [stderr.txt](raw/interval_30s__seed-5/stderr.txt), [blockList.txt](raw/interval_30s__seed-5/blockList.txt), [static.json](raw/interval_30s__seed-5/static.json) | [diff](changes/interval_30s__seed-5.diff) |
| interval_30s__seed-6 | completed | 0.0196 | [stdout.txt](raw/interval_30s__seed-6/stdout.txt), [stderr.txt](raw/interval_30s__seed-6/stderr.txt), [blockList.txt](raw/interval_30s__seed-6/blockList.txt), [static.json](raw/interval_30s__seed-6/static.json) | [diff](changes/interval_30s__seed-6.diff) |
| interval_30s__seed-7 | completed | 0.0741 | [stdout.txt](raw/interval_30s__seed-7/stdout.txt), [stderr.txt](raw/interval_30s__seed-7/stderr.txt), [blockList.txt](raw/interval_30s__seed-7/blockList.txt), [static.json](raw/interval_30s__seed-7/static.json) | [diff](changes/interval_30s__seed-7.diff) |
| interval_30s__seed-8 | completed | 0.0388 | [stdout.txt](raw/interval_30s__seed-8/stdout.txt), [stderr.txt](raw/interval_30s__seed-8/stderr.txt), [blockList.txt](raw/interval_30s__seed-8/blockList.txt), [static.json](raw/interval_30s__seed-8/static.json) | [diff](changes/interval_30s__seed-8.diff) |
| interval_30s__seed-9 | completed | 0.0566 | [stdout.txt](raw/interval_30s__seed-9/stdout.txt), [stderr.txt](raw/interval_30s__seed-9/stderr.txt), [blockList.txt](raw/interval_30s__seed-9/blockList.txt), [static.json](raw/interval_30s__seed-9/static.json) | [diff](changes/interval_30s__seed-9.diff) |
| interval_30s__seed-10 | completed | 0.0385 | [stdout.txt](raw/interval_30s__seed-10/stdout.txt), [stderr.txt](raw/interval_30s__seed-10/stderr.txt), [blockList.txt](raw/interval_30s__seed-10/blockList.txt), [static.json](raw/interval_30s__seed-10/static.json) | [diff](changes/interval_30s__seed-10.diff) |
| interval_600s__seed-1 | completed | 0.0000 | [stdout.txt](raw/interval_600s__seed-1/stdout.txt), [stderr.txt](raw/interval_600s__seed-1/stderr.txt), [blockList.txt](raw/interval_600s__seed-1/blockList.txt), [static.json](raw/interval_600s__seed-1/static.json) | [diff](changes/interval_600s__seed-1.diff) |
| interval_600s__seed-2 | completed | 0.0000 | [stdout.txt](raw/interval_600s__seed-2/stdout.txt), [stderr.txt](raw/interval_600s__seed-2/stderr.txt), [blockList.txt](raw/interval_600s__seed-2/blockList.txt), [static.json](raw/interval_600s__seed-2/static.json) | [diff](changes/interval_600s__seed-2.diff) |
| interval_600s__seed-3 | completed | 0.0000 | [stdout.txt](raw/interval_600s__seed-3/stdout.txt), [stderr.txt](raw/interval_600s__seed-3/stderr.txt), [blockList.txt](raw/interval_600s__seed-3/blockList.txt), [static.json](raw/interval_600s__seed-3/static.json) | [diff](changes/interval_600s__seed-3.diff) |
| interval_600s__seed-4 | completed | 0.0000 | [stdout.txt](raw/interval_600s__seed-4/stdout.txt), [stderr.txt](raw/interval_600s__seed-4/stderr.txt), [blockList.txt](raw/interval_600s__seed-4/blockList.txt), [static.json](raw/interval_600s__seed-4/static.json) | [diff](changes/interval_600s__seed-4.diff) |
| interval_600s__seed-5 | completed | 0.0000 | [stdout.txt](raw/interval_600s__seed-5/stdout.txt), [stderr.txt](raw/interval_600s__seed-5/stderr.txt), [blockList.txt](raw/interval_600s__seed-5/blockList.txt), [static.json](raw/interval_600s__seed-5/static.json) | [diff](changes/interval_600s__seed-5.diff) |
| interval_600s__seed-6 | completed | 0.0099 | [stdout.txt](raw/interval_600s__seed-6/stdout.txt), [stderr.txt](raw/interval_600s__seed-6/stderr.txt), [blockList.txt](raw/interval_600s__seed-6/blockList.txt), [static.json](raw/interval_600s__seed-6/static.json) | [diff](changes/interval_600s__seed-6.diff) |
| interval_600s__seed-7 | completed | 0.0000 | [stdout.txt](raw/interval_600s__seed-7/stdout.txt), [stderr.txt](raw/interval_600s__seed-7/stderr.txt), [blockList.txt](raw/interval_600s__seed-7/blockList.txt), [static.json](raw/interval_600s__seed-7/static.json) | [diff](changes/interval_600s__seed-7.diff) |
| interval_600s__seed-8 | completed | 0.0000 | [stdout.txt](raw/interval_600s__seed-8/stdout.txt), [stderr.txt](raw/interval_600s__seed-8/stderr.txt), [blockList.txt](raw/interval_600s__seed-8/blockList.txt), [static.json](raw/interval_600s__seed-8/static.json) | [diff](changes/interval_600s__seed-8.diff) |
| interval_600s__seed-9 | completed | 0.0000 | [stdout.txt](raw/interval_600s__seed-9/stdout.txt), [stderr.txt](raw/interval_600s__seed-9/stderr.txt), [blockList.txt](raw/interval_600s__seed-9/blockList.txt), [static.json](raw/interval_600s__seed-9/static.json) | [diff](changes/interval_600s__seed-9.diff) |
| interval_600s__seed-10 | completed | 0.0000 | [stdout.txt](raw/interval_600s__seed-10/stdout.txt), [stderr.txt](raw/interval_600s__seed-10/stderr.txt), [blockList.txt](raw/interval_600s__seed-10/blockList.txt), [static.json](raw/interval_600s__seed-10/static.json) | [diff](changes/interval_600s__seed-10.diff) |

## Reproduce

Rerun the approved plan:

```bash
uv run abc-harness run runs/20261124-152109-fdaf93/plan.json
```

Recalculate a run's metrics from its raw output without the harness:

```bash
python3 scripts/recompute_metric.py runs/20261124-152109-fdaf93/raw/<run_id> --nodes <NUM_OF_NODES>
```
