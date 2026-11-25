# BlockSim: propagation delay versus stale blocks and the largest miner's share

- Task: `20261119-125059-1335f5`
- Status: **completed** (all planned simulation runs completed)
- Plan version: `30d452909ca72e82bec8e7161b620f8d1c711d30585c9eb1bd46fede639ba66f`
- Simulator: blocksim at `603361dab49101cdd820dbfd86e19536d841cbae`
- Execution image: `abc-harness-sim:blocksim-603361d` (`sha256:2971c7748ed36b748ca035892ef3be074a78d03fd937ca5f70a783b5dbdb85a1`)
- Active runtime: 17.7s; waiting for the researcher: 0.0s

Question: With three miners holding 50%, 20% and 30% of the hash power, how do the stale rate and the largest miner's share of main-chain blocks change when the mean block propagation delay grows from 0.42 s to 60 s?

## Planned versus completed runs

| Configuration | Planned | Completed | Not completed |
|---|---|---|---|
| delay-0p42s | 5 | 5 | - |
| delay-60s | 5 | 5 | - |

## Results

Each value is the mean over completed runs, with the sample standard deviation and the number of runs. Metric definitions are in `src/abc_harness/simulators/blocksim.py`.

| Configuration | stale_rate | node0_block_share |
|---|---|---|
| delay-0p42s | 0.0029 ± 0.0040 (n=5) | 0.5179 ± 0.0261 (n=5) |
| delay-60s | 0.0597 ± 0.0213 (n=5) | 0.4915 ± 0.0474 (n=5) |

## Simulation runs

| Run | Status | stale_rate | node0_block_share | Raw output | Changes |
|---|---|---|---|---|---|
| delay-0p42s__seed-1 | completed | 0.0000 | 0.5423 | [stdout.txt](raw/delay-0p42s__seed-1/stdout.txt), [stderr.txt](raw/delay-0p42s__seed-1/stderr.txt), [result.xlsx](raw/delay-0p42s__seed-1/result.xlsx), [SimOutput.csv](raw/delay-0p42s__seed-1/SimOutput.csv), [Chain.csv](raw/delay-0p42s__seed-1/Chain.csv), [Profit.csv](raw/delay-0p42s__seed-1/Profit.csv), [InputConfig.csv](raw/delay-0p42s__seed-1/InputConfig.csv) | [diff](changes/delay-0p42s__seed-1.diff) |
| delay-0p42s__seed-2 | completed | 0.0073 | 0.5074 | [stdout.txt](raw/delay-0p42s__seed-2/stdout.txt), [stderr.txt](raw/delay-0p42s__seed-2/stderr.txt), [result.xlsx](raw/delay-0p42s__seed-2/result.xlsx), [SimOutput.csv](raw/delay-0p42s__seed-2/SimOutput.csv), [Chain.csv](raw/delay-0p42s__seed-2/Chain.csv), [Profit.csv](raw/delay-0p42s__seed-2/Profit.csv), [InputConfig.csv](raw/delay-0p42s__seed-2/InputConfig.csv) | [diff](changes/delay-0p42s__seed-2.diff) |
| delay-0p42s__seed-3 | completed | 0.0000 | 0.5437 | [stdout.txt](raw/delay-0p42s__seed-3/stdout.txt), [stderr.txt](raw/delay-0p42s__seed-3/stderr.txt), [result.xlsx](raw/delay-0p42s__seed-3/result.xlsx), [SimOutput.csv](raw/delay-0p42s__seed-3/SimOutput.csv), [Chain.csv](raw/delay-0p42s__seed-3/Chain.csv), [Profit.csv](raw/delay-0p42s__seed-3/Profit.csv), [InputConfig.csv](raw/delay-0p42s__seed-3/InputConfig.csv) | [diff](changes/delay-0p42s__seed-3.diff) |
| delay-0p42s__seed-4 | completed | 0.0000 | 0.4812 | [stdout.txt](raw/delay-0p42s__seed-4/stdout.txt), [stderr.txt](raw/delay-0p42s__seed-4/stderr.txt), [result.xlsx](raw/delay-0p42s__seed-4/result.xlsx), [SimOutput.csv](raw/delay-0p42s__seed-4/SimOutput.csv), [Chain.csv](raw/delay-0p42s__seed-4/Chain.csv), [Profit.csv](raw/delay-0p42s__seed-4/Profit.csv), [InputConfig.csv](raw/delay-0p42s__seed-4/InputConfig.csv) | [diff](changes/delay-0p42s__seed-4.diff) |
| delay-0p42s__seed-5 | completed | 0.0074 | 0.5149 | [stdout.txt](raw/delay-0p42s__seed-5/stdout.txt), [stderr.txt](raw/delay-0p42s__seed-5/stderr.txt), [result.xlsx](raw/delay-0p42s__seed-5/result.xlsx), [SimOutput.csv](raw/delay-0p42s__seed-5/SimOutput.csv), [Chain.csv](raw/delay-0p42s__seed-5/Chain.csv), [Profit.csv](raw/delay-0p42s__seed-5/Profit.csv), [InputConfig.csv](raw/delay-0p42s__seed-5/InputConfig.csv) | [diff](changes/delay-0p42s__seed-5.diff) |
| delay-60s__seed-1 | completed | 0.0617 | 0.5395 | [stdout.txt](raw/delay-60s__seed-1/stdout.txt), [stderr.txt](raw/delay-60s__seed-1/stderr.txt), [result.xlsx](raw/delay-60s__seed-1/result.xlsx), [SimOutput.csv](raw/delay-60s__seed-1/SimOutput.csv), [Chain.csv](raw/delay-60s__seed-1/Chain.csv), [Profit.csv](raw/delay-60s__seed-1/Profit.csv), [InputConfig.csv](raw/delay-60s__seed-1/InputConfig.csv) | [diff](changes/delay-60s__seed-1.diff) |
| delay-60s__seed-2 | completed | 0.0741 | 0.4480 | [stdout.txt](raw/delay-60s__seed-2/stdout.txt), [stderr.txt](raw/delay-60s__seed-2/stderr.txt), [result.xlsx](raw/delay-60s__seed-2/result.xlsx), [SimOutput.csv](raw/delay-60s__seed-2/SimOutput.csv), [Chain.csv](raw/delay-60s__seed-2/Chain.csv), [Profit.csv](raw/delay-60s__seed-2/Profit.csv), [InputConfig.csv](raw/delay-60s__seed-2/InputConfig.csv) | [diff](changes/delay-60s__seed-2.diff) |
| delay-60s__seed-3 | completed | 0.0845 | 0.4385 | [stdout.txt](raw/delay-60s__seed-3/stdout.txt), [stderr.txt](raw/delay-60s__seed-3/stderr.txt), [result.xlsx](raw/delay-60s__seed-3/result.xlsx), [SimOutput.csv](raw/delay-60s__seed-3/SimOutput.csv), [Chain.csv](raw/delay-60s__seed-3/Chain.csv), [Profit.csv](raw/delay-60s__seed-3/Profit.csv), [InputConfig.csv](raw/delay-60s__seed-3/InputConfig.csv) | [diff](changes/delay-60s__seed-3.diff) |
| delay-60s__seed-4 | completed | 0.0476 | 0.5357 | [stdout.txt](raw/delay-60s__seed-4/stdout.txt), [stderr.txt](raw/delay-60s__seed-4/stderr.txt), [result.xlsx](raw/delay-60s__seed-4/result.xlsx), [SimOutput.csv](raw/delay-60s__seed-4/SimOutput.csv), [Chain.csv](raw/delay-60s__seed-4/Chain.csv), [Profit.csv](raw/delay-60s__seed-4/Profit.csv), [InputConfig.csv](raw/delay-60s__seed-4/InputConfig.csv) | [diff](changes/delay-60s__seed-4.diff) |
| delay-60s__seed-5 | completed | 0.0305 | 0.4961 | [stdout.txt](raw/delay-60s__seed-5/stdout.txt), [stderr.txt](raw/delay-60s__seed-5/stderr.txt), [result.xlsx](raw/delay-60s__seed-5/result.xlsx), [SimOutput.csv](raw/delay-60s__seed-5/SimOutput.csv), [Chain.csv](raw/delay-60s__seed-5/Chain.csv), [Profit.csv](raw/delay-60s__seed-5/Profit.csv), [InputConfig.csv](raw/delay-60s__seed-5/InputConfig.csv) | [diff](changes/delay-60s__seed-5.diff) |

## Reproduce

Rerun the approved plan:

```bash
uv run abc-harness run examples/blocksim-baseline.toml
```

Recalculate a run's metrics from its raw output without the harness:

```bash
python3 scripts/recompute_metric.py runs/20261119-125059-1335f5/raw/<run_id> --nodes <NUM_OF_NODES>
```
