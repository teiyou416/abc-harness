# Effect of mean block propagation delay (0.42 s → 60 s) on stale rate and largest miner's share

- Task: `20261124-142225-75bba9`
- Status: **completed** (all planned simulation runs completed)
- Plan version: `3d36b65094f9a0e5fd114ff6fbc2680a1dc1d0d7eda637ab8eb095bb2081c2be`
- Simulator: blocksim at `603361dab49101cdd820dbfd86e19536d841cbae`
- Execution image: `sha256:f251fb863b4a90b1e07c2c4cd475f713ce1a163fede7b7072fbf34eee1937fe7` (built as `abc-harness-sim:blocksim-603361d`)
- Active runtime: 66.4s; waiting for the researcher: 0.0s
- **Approved by tuning script, not by the researcher.**
- Researcher's request: Three miners hold 50%, 20% and 30% of the hash power. How do the stale rate and the largest miner's share of main-chain blocks change when the mean block propagation delay grows from 0.42 s to 60 s?

Question: With three miners holding 50%, 20% and 30% of the hash power, how do the stale rate and the largest miner's (50%) share of main-chain blocks change when the mean block propagation delay grows from 0.42 s to 60 s?

## Agent summary

The agent wrote this summary. Every number in it must match the Results table below,
which is computed from `results.json` and the raw output.

**Result.** Raising the mean block propagation delay from 0.42 s to 60 s raises the stale rate from about 0.04% to about 5.4%. The 50% miner's share of main-chain blocks barely moves. The 50% miner is node 0.

Plan version 3d36b650…, with all 5 seeds completed in each of the 6 configurations (30 runs, none failed). Settings: BlockSim, 600 s blocks, 1,000,000 simulated seconds per run (about 1,667 blocks).

| Mean delay | Stale rate (mean ± sd) | 50% miner's share (mean ± sd) |
|---|---|---|
| 0.42 s | 0.00036 ± 0.00033 | 0.493 ± 0.014 |
| 1 s | 0.0012 ± 0.0007 | 0.492 ± 0.013 |
| 5 s | 0.0043 ± 0.0015 | 0.493 ± 0.015 |
| 15 s | 0.0164 ± 0.0023 | 0.494 ± 0.015 |
| 30 s | 0.0273 ± 0.0024 | 0.506 ± 0.005 |
| 60 s | 0.0536 ± 0.0025 | 0.513 ± 0.019 |

- **Stale rate:** it grows steadily with the delay, roughly in proportion to it (see `delay-effects`, left).
- **Largest miner's share:** it stays near its 50% hash power. The drift up to 0.513 at 60 s is smaller than the seed spread, so I can't call it a real advantage for the largest miner (`delay-effects`, right). A larger-miner advantage is plausible in theory, but this run is too noisy to confirm it. More seeds or longer runs would be needed.

**Limits.**
- Delay is exponential with the same mean for every block and miner, so there is no network topology.
- Mining is honest only.
- There is no difficulty adjustment.
- Five seeds is a thin basis for the share metric.
- The intermediate delays (1, 5, 15, 30 s) were my addition to show the shape of the change.
- No papers were cited. The parameter values are the question's endpoints and BlockSim's upstream defaults, which are assumptions.

## Planned versus completed runs

| Configuration | Planned | Completed | Not completed |
|---|---|---|---|
| delay_0p42 | 5 | 5 | - |
| delay_1 | 5 | 5 | - |
| delay_5 | 5 | 5 | - |
| delay_15 | 5 | 5 | - |
| delay_30 | 5 | 5 | - |
| delay_60 | 5 | 5 | - |

## Results

Each value is the mean over completed runs, with the sample standard deviation and the number of runs. Built-in metric definitions are in `src/abc_harness/simulators/blocksim.py`.

| Configuration | stale_rate | node0_block_share |
|---|---|---|
| delay_0p42 | 0.0004 ± 0.0003 (n=5) | 0.4927 ± 0.0136 (n=5) |
| delay_1 | 0.0012 ± 0.0007 (n=5) | 0.4921 ± 0.0134 (n=5) |
| delay_5 | 0.0043 ± 0.0015 (n=5) | 0.4935 ± 0.0152 (n=5) |
| delay_15 | 0.0164 ± 0.0023 (n=5) | 0.4940 ± 0.0148 (n=5) |
| delay_30 | 0.0273 ± 0.0024 (n=5) | 0.5062 ± 0.0048 (n=5) |
| delay_60 | 0.0536 ± 0.0025 (n=5) | 0.5125 ± 0.0186 (n=5) |

## Figures

The agent drew these from this task's results with the scripts linked below, run in the plot image with the results read-only. Check a script to see where each plotted value comes from.

![Left: stale rate vs mean block propagation delay. Right: 50% miner's share of main-chain blocks (dashed: 0.5 hash share). Mean ± sample standard deviation over 5 seeds per point; log x axis.](figures/delay-effects.png)

**delay-effects**: Left: stale rate vs mean block propagation delay. Right: 50% miner's share of main-chain blocks (dashed: 0.5 hash share). Mean ± sample standard deviation over 5 seeds per point; log x axis. (script: [figures/delay-effects.py](figures/delay-effects.py) · [SVG](figures/delay-effects.svg))


## Citations

The plan cites no paper.

1 searches found 10 papers, all listed in `literature.json`.

## Simulation runs

| Run | Status | stale_rate | node0_block_share | Raw output | Changes |
|---|---|---|---|---|---|
| delay_0p42__seed-1 | completed | 0.0006 | 0.4771 | [stdout.txt](raw/delay_0p42__seed-1/stdout.txt), [stderr.txt](raw/delay_0p42__seed-1/stderr.txt), [result.xlsx](raw/delay_0p42__seed-1/result.xlsx), [SimOutput.csv](raw/delay_0p42__seed-1/SimOutput.csv), [Chain.csv](raw/delay_0p42__seed-1/Chain.csv), [Profit.csv](raw/delay_0p42__seed-1/Profit.csv), [InputConfig.csv](raw/delay_0p42__seed-1/InputConfig.csv) | [diff](changes/delay_0p42__seed-1.diff) |
| delay_0p42__seed-2 | completed | 0.0006 | 0.4787 | [stdout.txt](raw/delay_0p42__seed-2/stdout.txt), [stderr.txt](raw/delay_0p42__seed-2/stderr.txt), [result.xlsx](raw/delay_0p42__seed-2/result.xlsx), [SimOutput.csv](raw/delay_0p42__seed-2/SimOutput.csv), [Chain.csv](raw/delay_0p42__seed-2/Chain.csv), [Profit.csv](raw/delay_0p42__seed-2/Profit.csv), [InputConfig.csv](raw/delay_0p42__seed-2/InputConfig.csv) | [diff](changes/delay_0p42__seed-2.diff) |
| delay_0p42__seed-3 | completed | 0.0000 | 0.5045 | [stdout.txt](raw/delay_0p42__seed-3/stdout.txt), [stderr.txt](raw/delay_0p42__seed-3/stderr.txt), [result.xlsx](raw/delay_0p42__seed-3/result.xlsx), [SimOutput.csv](raw/delay_0p42__seed-3/SimOutput.csv), [Chain.csv](raw/delay_0p42__seed-3/Chain.csv), [Profit.csv](raw/delay_0p42__seed-3/Profit.csv), [InputConfig.csv](raw/delay_0p42__seed-3/InputConfig.csv) | [diff](changes/delay_0p42__seed-3.diff) |
| delay_0p42__seed-4 | completed | 0.0000 | 0.5021 | [stdout.txt](raw/delay_0p42__seed-4/stdout.txt), [stderr.txt](raw/delay_0p42__seed-4/stderr.txt), [result.xlsx](raw/delay_0p42__seed-4/result.xlsx), [SimOutput.csv](raw/delay_0p42__seed-4/SimOutput.csv), [Chain.csv](raw/delay_0p42__seed-4/Chain.csv), [Profit.csv](raw/delay_0p42__seed-4/Profit.csv), [InputConfig.csv](raw/delay_0p42__seed-4/InputConfig.csv) | [diff](changes/delay_0p42__seed-4.diff) |
| delay_0p42__seed-5 | completed | 0.0006 | 0.5012 | [stdout.txt](raw/delay_0p42__seed-5/stdout.txt), [stderr.txt](raw/delay_0p42__seed-5/stderr.txt), [result.xlsx](raw/delay_0p42__seed-5/result.xlsx), [SimOutput.csv](raw/delay_0p42__seed-5/SimOutput.csv), [Chain.csv](raw/delay_0p42__seed-5/Chain.csv), [Profit.csv](raw/delay_0p42__seed-5/Profit.csv), [InputConfig.csv](raw/delay_0p42__seed-5/InputConfig.csv) | [diff](changes/delay_0p42__seed-5.diff) |
| delay_1__seed-1 | completed | 0.0012 | 0.4786 | [stdout.txt](raw/delay_1__seed-1/stdout.txt), [stderr.txt](raw/delay_1__seed-1/stderr.txt), [result.xlsx](raw/delay_1__seed-1/result.xlsx), [SimOutput.csv](raw/delay_1__seed-1/SimOutput.csv), [Chain.csv](raw/delay_1__seed-1/Chain.csv), [Profit.csv](raw/delay_1__seed-1/Profit.csv), [InputConfig.csv](raw/delay_1__seed-1/InputConfig.csv) | [diff](changes/delay_1__seed-1.diff) |
| delay_1__seed-2 | completed | 0.0018 | 0.4784 | [stdout.txt](raw/delay_1__seed-2/stdout.txt), [stderr.txt](raw/delay_1__seed-2/stderr.txt), [result.xlsx](raw/delay_1__seed-2/result.xlsx), [SimOutput.csv](raw/delay_1__seed-2/SimOutput.csv), [Chain.csv](raw/delay_1__seed-2/Chain.csv), [Profit.csv](raw/delay_1__seed-2/Profit.csv), [InputConfig.csv](raw/delay_1__seed-2/InputConfig.csv) | [diff](changes/delay_1__seed-2.diff) |
| delay_1__seed-3 | completed | 0.0000 | 0.5069 | [stdout.txt](raw/delay_1__seed-3/stdout.txt), [stderr.txt](raw/delay_1__seed-3/stderr.txt), [result.xlsx](raw/delay_1__seed-3/result.xlsx), [SimOutput.csv](raw/delay_1__seed-3/SimOutput.csv), [Chain.csv](raw/delay_1__seed-3/Chain.csv), [Profit.csv](raw/delay_1__seed-3/Profit.csv), [InputConfig.csv](raw/delay_1__seed-3/InputConfig.csv) | [diff](changes/delay_1__seed-3.diff) |
| delay_1__seed-4 | completed | 0.0012 | 0.5033 | [stdout.txt](raw/delay_1__seed-4/stdout.txt), [stderr.txt](raw/delay_1__seed-4/stderr.txt), [result.xlsx](raw/delay_1__seed-4/result.xlsx), [SimOutput.csv](raw/delay_1__seed-4/SimOutput.csv), [Chain.csv](raw/delay_1__seed-4/Chain.csv), [Profit.csv](raw/delay_1__seed-4/Profit.csv), [InputConfig.csv](raw/delay_1__seed-4/InputConfig.csv) | [diff](changes/delay_1__seed-4.diff) |
| delay_1__seed-5 | completed | 0.0018 | 0.4935 | [stdout.txt](raw/delay_1__seed-5/stdout.txt), [stderr.txt](raw/delay_1__seed-5/stderr.txt), [result.xlsx](raw/delay_1__seed-5/result.xlsx), [SimOutput.csv](raw/delay_1__seed-5/SimOutput.csv), [Chain.csv](raw/delay_1__seed-5/Chain.csv), [Profit.csv](raw/delay_1__seed-5/Profit.csv), [InputConfig.csv](raw/delay_1__seed-5/InputConfig.csv) | [diff](changes/delay_1__seed-5.diff) |
| delay_5__seed-1 | completed | 0.0031 | 0.4715 | [stdout.txt](raw/delay_5__seed-1/stdout.txt), [stderr.txt](raw/delay_5__seed-1/stderr.txt), [result.xlsx](raw/delay_5__seed-1/result.xlsx), [SimOutput.csv](raw/delay_5__seed-1/SimOutput.csv), [Chain.csv](raw/delay_5__seed-1/Chain.csv), [Profit.csv](raw/delay_5__seed-1/Profit.csv), [InputConfig.csv](raw/delay_5__seed-1/InputConfig.csv) | [diff](changes/delay_5__seed-1.diff) |
| delay_5__seed-2 | completed | 0.0066 | 0.4849 | [stdout.txt](raw/delay_5__seed-2/stdout.txt), [stderr.txt](raw/delay_5__seed-2/stderr.txt), [result.xlsx](raw/delay_5__seed-2/result.xlsx), [SimOutput.csv](raw/delay_5__seed-2/SimOutput.csv), [Chain.csv](raw/delay_5__seed-2/Chain.csv), [Profit.csv](raw/delay_5__seed-2/Profit.csv), [InputConfig.csv](raw/delay_5__seed-2/InputConfig.csv) | [diff](changes/delay_5__seed-2.diff) |
| delay_5__seed-3 | completed | 0.0030 | 0.5072 | [stdout.txt](raw/delay_5__seed-3/stdout.txt), [stderr.txt](raw/delay_5__seed-3/stderr.txt), [result.xlsx](raw/delay_5__seed-3/result.xlsx), [SimOutput.csv](raw/delay_5__seed-3/SimOutput.csv), [Chain.csv](raw/delay_5__seed-3/Chain.csv), [Profit.csv](raw/delay_5__seed-3/Profit.csv), [InputConfig.csv](raw/delay_5__seed-3/InputConfig.csv) | [diff](changes/delay_5__seed-3.diff) |
| delay_5__seed-4 | completed | 0.0048 | 0.5060 | [stdout.txt](raw/delay_5__seed-4/stdout.txt), [stderr.txt](raw/delay_5__seed-4/stderr.txt), [result.xlsx](raw/delay_5__seed-4/result.xlsx), [SimOutput.csv](raw/delay_5__seed-4/SimOutput.csv), [Chain.csv](raw/delay_5__seed-4/Chain.csv), [Profit.csv](raw/delay_5__seed-4/Profit.csv), [InputConfig.csv](raw/delay_5__seed-4/InputConfig.csv) | [diff](changes/delay_5__seed-4.diff) |
| delay_5__seed-5 | completed | 0.0041 | 0.4979 | [stdout.txt](raw/delay_5__seed-5/stdout.txt), [stderr.txt](raw/delay_5__seed-5/stderr.txt), [result.xlsx](raw/delay_5__seed-5/result.xlsx), [SimOutput.csv](raw/delay_5__seed-5/SimOutput.csv), [Chain.csv](raw/delay_5__seed-5/Chain.csv), [Profit.csv](raw/delay_5__seed-5/Profit.csv), [InputConfig.csv](raw/delay_5__seed-5/InputConfig.csv) | [diff](changes/delay_5__seed-5.diff) |
| delay_15__seed-1 | completed | 0.0159 | 0.4723 | [stdout.txt](raw/delay_15__seed-1/stdout.txt), [stderr.txt](raw/delay_15__seed-1/stderr.txt), [result.xlsx](raw/delay_15__seed-1/result.xlsx), [SimOutput.csv](raw/delay_15__seed-1/SimOutput.csv), [Chain.csv](raw/delay_15__seed-1/Chain.csv), [Profit.csv](raw/delay_15__seed-1/Profit.csv), [InputConfig.csv](raw/delay_15__seed-1/InputConfig.csv) | [diff](changes/delay_15__seed-1.diff) |
| delay_15__seed-2 | completed | 0.0162 | 0.4921 | [stdout.txt](raw/delay_15__seed-2/stdout.txt), [stderr.txt](raw/delay_15__seed-2/stderr.txt), [result.xlsx](raw/delay_15__seed-2/result.xlsx), [SimOutput.csv](raw/delay_15__seed-2/SimOutput.csv), [Chain.csv](raw/delay_15__seed-2/Chain.csv), [Profit.csv](raw/delay_15__seed-2/Profit.csv), [InputConfig.csv](raw/delay_15__seed-2/InputConfig.csv) | [diff](changes/delay_15__seed-2.diff) |
| delay_15__seed-3 | completed | 0.0165 | 0.5117 | [stdout.txt](raw/delay_15__seed-3/stdout.txt), [stderr.txt](raw/delay_15__seed-3/stderr.txt), [result.xlsx](raw/delay_15__seed-3/result.xlsx), [SimOutput.csv](raw/delay_15__seed-3/SimOutput.csv), [Chain.csv](raw/delay_15__seed-3/Chain.csv), [Profit.csv](raw/delay_15__seed-3/Profit.csv), [InputConfig.csv](raw/delay_15__seed-3/InputConfig.csv) | [diff](changes/delay_15__seed-3.diff) |
| delay_15__seed-4 | completed | 0.0134 | 0.5031 | [stdout.txt](raw/delay_15__seed-4/stdout.txt), [stderr.txt](raw/delay_15__seed-4/stderr.txt), [result.xlsx](raw/delay_15__seed-4/result.xlsx), [SimOutput.csv](raw/delay_15__seed-4/SimOutput.csv), [Chain.csv](raw/delay_15__seed-4/Chain.csv), [Profit.csv](raw/delay_15__seed-4/Profit.csv), [InputConfig.csv](raw/delay_15__seed-4/InputConfig.csv) | [diff](changes/delay_15__seed-4.diff) |
| delay_15__seed-5 | completed | 0.0199 | 0.4907 | [stdout.txt](raw/delay_15__seed-5/stdout.txt), [stderr.txt](raw/delay_15__seed-5/stderr.txt), [result.xlsx](raw/delay_15__seed-5/result.xlsx), [SimOutput.csv](raw/delay_15__seed-5/SimOutput.csv), [Chain.csv](raw/delay_15__seed-5/Chain.csv), [Profit.csv](raw/delay_15__seed-5/Profit.csv), [InputConfig.csv](raw/delay_15__seed-5/InputConfig.csv) | [diff](changes/delay_15__seed-5.diff) |
| delay_30__seed-1 | completed | 0.0274 | 0.5006 | [stdout.txt](raw/delay_30__seed-1/stdout.txt), [stderr.txt](raw/delay_30__seed-1/stderr.txt), [result.xlsx](raw/delay_30__seed-1/result.xlsx), [SimOutput.csv](raw/delay_30__seed-1/SimOutput.csv), [Chain.csv](raw/delay_30__seed-1/Chain.csv), [Profit.csv](raw/delay_30__seed-1/Profit.csv), [InputConfig.csv](raw/delay_30__seed-1/InputConfig.csv) | [diff](changes/delay_30__seed-1.diff) |
| delay_30__seed-2 | completed | 0.0254 | 0.5124 | [stdout.txt](raw/delay_30__seed-2/stdout.txt), [stderr.txt](raw/delay_30__seed-2/stderr.txt), [result.xlsx](raw/delay_30__seed-2/result.xlsx), [SimOutput.csv](raw/delay_30__seed-2/SimOutput.csv), [Chain.csv](raw/delay_30__seed-2/Chain.csv), [Profit.csv](raw/delay_30__seed-2/Profit.csv), [InputConfig.csv](raw/delay_30__seed-2/InputConfig.csv) | [diff](changes/delay_30__seed-2.diff) |
| delay_30__seed-3 | completed | 0.0311 | 0.5049 | [stdout.txt](raw/delay_30__seed-3/stdout.txt), [stderr.txt](raw/delay_30__seed-3/stderr.txt), [result.xlsx](raw/delay_30__seed-3/result.xlsx), [SimOutput.csv](raw/delay_30__seed-3/SimOutput.csv), [Chain.csv](raw/delay_30__seed-3/Chain.csv), [Profit.csv](raw/delay_30__seed-3/Profit.csv), [InputConfig.csv](raw/delay_30__seed-3/InputConfig.csv) | [diff](changes/delay_30__seed-3.diff) |
| delay_30__seed-4 | completed | 0.0252 | 0.5096 | [stdout.txt](raw/delay_30__seed-4/stdout.txt), [stderr.txt](raw/delay_30__seed-4/stderr.txt), [result.xlsx](raw/delay_30__seed-4/result.xlsx), [SimOutput.csv](raw/delay_30__seed-4/SimOutput.csv), [Chain.csv](raw/delay_30__seed-4/Chain.csv), [Profit.csv](raw/delay_30__seed-4/Profit.csv), [InputConfig.csv](raw/delay_30__seed-4/InputConfig.csv) | [diff](changes/delay_30__seed-4.diff) |
| delay_30__seed-5 | completed | 0.0272 | 0.5033 | [stdout.txt](raw/delay_30__seed-5/stdout.txt), [stderr.txt](raw/delay_30__seed-5/stderr.txt), [result.xlsx](raw/delay_30__seed-5/result.xlsx), [SimOutput.csv](raw/delay_30__seed-5/SimOutput.csv), [Chain.csv](raw/delay_30__seed-5/Chain.csv), [Profit.csv](raw/delay_30__seed-5/Profit.csv), [InputConfig.csv](raw/delay_30__seed-5/InputConfig.csv) | [diff](changes/delay_30__seed-5.diff) |
| delay_60__seed-1 | completed | 0.0539 | 0.4949 | [stdout.txt](raw/delay_60__seed-1/stdout.txt), [stderr.txt](raw/delay_60__seed-1/stderr.txt), [result.xlsx](raw/delay_60__seed-1/result.xlsx), [SimOutput.csv](raw/delay_60__seed-1/SimOutput.csv), [Chain.csv](raw/delay_60__seed-1/Chain.csv), [Profit.csv](raw/delay_60__seed-1/Profit.csv), [InputConfig.csv](raw/delay_60__seed-1/InputConfig.csv) | [diff](changes/delay_60__seed-1.diff) |
| delay_60__seed-2 | completed | 0.0541 | 0.5233 | [stdout.txt](raw/delay_60__seed-2/stdout.txt), [stderr.txt](raw/delay_60__seed-2/stderr.txt), [result.xlsx](raw/delay_60__seed-2/result.xlsx), [SimOutput.csv](raw/delay_60__seed-2/SimOutput.csv), [Chain.csv](raw/delay_60__seed-2/Chain.csv), [Profit.csv](raw/delay_60__seed-2/Profit.csv), [InputConfig.csv](raw/delay_60__seed-2/InputConfig.csv) | [diff](changes/delay_60__seed-2.diff) |
| delay_60__seed-3 | completed | 0.0548 | 0.5324 | [stdout.txt](raw/delay_60__seed-3/stdout.txt), [stderr.txt](raw/delay_60__seed-3/stderr.txt), [result.xlsx](raw/delay_60__seed-3/result.xlsx), [SimOutput.csv](raw/delay_60__seed-3/SimOutput.csv), [Chain.csv](raw/delay_60__seed-3/Chain.csv), [Profit.csv](raw/delay_60__seed-3/Profit.csv), [InputConfig.csv](raw/delay_60__seed-3/InputConfig.csv) | [diff](changes/delay_60__seed-3.diff) |
| delay_60__seed-4 | completed | 0.0494 | 0.4905 | [stdout.txt](raw/delay_60__seed-4/stdout.txt), [stderr.txt](raw/delay_60__seed-4/stderr.txt), [result.xlsx](raw/delay_60__seed-4/result.xlsx), [SimOutput.csv](raw/delay_60__seed-4/SimOutput.csv), [Chain.csv](raw/delay_60__seed-4/Chain.csv), [Profit.csv](raw/delay_60__seed-4/Profit.csv), [InputConfig.csv](raw/delay_60__seed-4/InputConfig.csv) | [diff](changes/delay_60__seed-4.diff) |
| delay_60__seed-5 | completed | 0.0560 | 0.5214 | [stdout.txt](raw/delay_60__seed-5/stdout.txt), [stderr.txt](raw/delay_60__seed-5/stderr.txt), [result.xlsx](raw/delay_60__seed-5/result.xlsx), [SimOutput.csv](raw/delay_60__seed-5/SimOutput.csv), [Chain.csv](raw/delay_60__seed-5/Chain.csv), [Profit.csv](raw/delay_60__seed-5/Profit.csv), [InputConfig.csv](raw/delay_60__seed-5/InputConfig.csv) | [diff](changes/delay_60__seed-5.diff) |

## Reproduce

Rerun the approved plan:

```bash
uv run abc-harness run runs/20261124-142225-75bba9/plan.json
```

Recalculate a run's metrics from its raw output without the harness:

```bash
python3 scripts/recompute_metric.py runs/20261124-142225-75bba9/raw/<run_id> --nodes <NUM_OF_NODES>
```
