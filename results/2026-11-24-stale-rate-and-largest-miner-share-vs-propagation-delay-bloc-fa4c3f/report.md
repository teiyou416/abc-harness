# Stale rate and largest-miner share vs. propagation delay (BlockSim)

- Task: `20261124-152223-fa4c3f`
- Status: **completed** (all planned simulation runs completed)
- Plan version: `f1bd6f3d280c92a4aaec80bcaabb8297227a002a8273435f2d9cae8989e59bc0`
- Simulator: blocksim at `603361dab49101cdd820dbfd86e19536d841cbae`
- Execution image: `sha256:f251fb863b4a90b1e07c2c4cd475f713ce1a163fede7b7072fbf34eee1937fe7` (built as `abc-harness-sim:blocksim-603361d`)
- Active runtime: 48.9s; waiting for the researcher: 0.0s
- **Approved by tuning script, not by the researcher.**
- Researcher's request: Three miners hold 50%, 20% and 30% of the hash power. How do the stale rate and the largest miner's share of main-chain blocks change when the mean block propagation delay grows from 0.42 s to 60 s?

Question: With three miners holding 50%, 20% and 30% of the hash power, how do the stale rate and the 50% miner's share of main-chain blocks change as the mean block propagation delay grows from 0.42 s to 60 s?

## Agent summary

The agent wrote this summary. Every number in it must match the Results table below,
which is computed from `results.json` and the raw output.

The stale rate rises sharply with the mean propagation delay. The 50% miner's share barely moves, and the change is smaller than the seed noise. Plan version f1bd6f3d… ran with 6 delay settings × 5 seeds, so 30 of 30 runs completed. None failed, and the plan had no validation check. Figure: `stale-and-share-vs-delay`.

| Mean delay (s) | Stale rate (mean) | 50% miner's share (mean ± SD) |
|---|---|---|
| 0.42 | 0.00036 | 0.493 ± 0.014 |
| 1 | 0.0012 | 0.492 ± 0.013 |
| 5 | 0.0043 | 0.493 ± 0.015 |
| 10 | 0.0104 | 0.495 ± 0.015 |
| 30 | 0.0273 | 0.506 ± 0.005 |
| 60 | 0.0536 | 0.513 ± 0.019 |

- **Stale rate:** it grows roughly in proportion to the delay, from about 0.04% to about 5.4% of blocks. It is still only 5.4% at 60 s because blocks arrive every 600 s on average.
- **Largest miner's share:** it goes from 0.493 to 0.513 as the delay grows. The seed SD is 0.005–0.019, so I can't separate this from noise with 5 seeds. If it is real, the direction is plausible: the 50% miner hears its own blocks at once. I did not test that.

Limits:
- BlockSim has no network topology, so the delay is a per-block exponential delay, not a measured network propagation time.
- All miners are honest.
- The block interval was 600 s, and transactions were switched off.
- Each run covered about 1,667 blocks.
- The delay values were my own choice, and no paper supports them. I did not search the literature or cite any paper.

## Planned versus completed runs

| Configuration | Planned | Completed | Not completed |
|---|---|---|---|
| delay_0p42 | 5 | 5 | - |
| delay_1 | 5 | 5 | - |
| delay_5 | 5 | 5 | - |
| delay_10 | 5 | 5 | - |
| delay_30 | 5 | 5 | - |
| delay_60 | 5 | 5 | - |

## Results

Each value is the mean over completed runs, with the sample standard deviation and the number of runs. Built-in metric definitions are in `src/abc_harness/simulators/blocksim.py`.

| Configuration | stale_rate | node0_block_share |
|---|---|---|
| delay_0p42 | 0.0004 ± 0.0003 (n=5) | 0.4927 ± 0.0136 (n=5) |
| delay_1 | 0.0012 ± 0.0007 (n=5) | 0.4921 ± 0.0134 (n=5) |
| delay_5 | 0.0043 ± 0.0015 (n=5) | 0.4935 ± 0.0152 (n=5) |
| delay_10 | 0.0104 ± 0.0032 (n=5) | 0.4952 ± 0.0152 (n=5) |
| delay_30 | 0.0273 ± 0.0024 (n=5) | 0.5062 ± 0.0048 (n=5) |
| delay_60 | 0.0536 ± 0.0025 (n=5) | 0.5125 ± 0.0186 (n=5) |

## Figures

The agent drew these from this task's results with the scripts linked below, run in the plot image with the results read-only. Check a script to see where each plotted value comes from.

![Stale rate (left) and 50% miner's share of main-chain blocks (right; dashed = 50% hash-power share) vs. mean propagation delay (log x). Mean ± sample SD over 5 seeds.](figures/stale-and-share-vs-delay.png)

**stale-and-share-vs-delay**: Stale rate (left) and 50% miner's share of main-chain blocks (right; dashed = 50% hash-power share) vs. mean propagation delay (log x). Mean ± sample SD over 5 seeds. (script: [figures/stale-and-share-vs-delay.py](figures/stale-and-share-vs-delay.py) · [SVG](figures/stale-and-share-vs-delay.svg))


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
| delay_10__seed-1 | completed | 0.0104 | 0.4706 | [stdout.txt](raw/delay_10__seed-1/stdout.txt), [stderr.txt](raw/delay_10__seed-1/stderr.txt), [result.xlsx](raw/delay_10__seed-1/result.xlsx), [SimOutput.csv](raw/delay_10__seed-1/SimOutput.csv), [Chain.csv](raw/delay_10__seed-1/Chain.csv), [Profit.csv](raw/delay_10__seed-1/Profit.csv), [InputConfig.csv](raw/delay_10__seed-1/InputConfig.csv) | [diff](changes/delay_10__seed-1.diff) |
| delay_10__seed-2 | completed | 0.0132 | 0.4909 | [stdout.txt](raw/delay_10__seed-2/stdout.txt), [stderr.txt](raw/delay_10__seed-2/stderr.txt), [result.xlsx](raw/delay_10__seed-2/result.xlsx), [SimOutput.csv](raw/delay_10__seed-2/SimOutput.csv), [Chain.csv](raw/delay_10__seed-2/Chain.csv), [Profit.csv](raw/delay_10__seed-2/Profit.csv), [InputConfig.csv](raw/delay_10__seed-2/InputConfig.csv) | [diff](changes/delay_10__seed-2.diff) |
| delay_10__seed-3 | completed | 0.0067 | 0.5018 | [stdout.txt](raw/delay_10__seed-3/stdout.txt), [stderr.txt](raw/delay_10__seed-3/stderr.txt), [result.xlsx](raw/delay_10__seed-3/result.xlsx), [SimOutput.csv](raw/delay_10__seed-3/SimOutput.csv), [Chain.csv](raw/delay_10__seed-3/Chain.csv), [Profit.csv](raw/delay_10__seed-3/Profit.csv), [InputConfig.csv](raw/delay_10__seed-3/InputConfig.csv) | [diff](changes/delay_10__seed-3.diff) |
| delay_10__seed-4 | completed | 0.0079 | 0.5076 | [stdout.txt](raw/delay_10__seed-4/stdout.txt), [stderr.txt](raw/delay_10__seed-4/stderr.txt), [result.xlsx](raw/delay_10__seed-4/result.xlsx), [SimOutput.csv](raw/delay_10__seed-4/SimOutput.csv), [Chain.csv](raw/delay_10__seed-4/Chain.csv), [Profit.csv](raw/delay_10__seed-4/Profit.csv), [InputConfig.csv](raw/delay_10__seed-4/InputConfig.csv) | [diff](changes/delay_10__seed-4.diff) |
| delay_10__seed-5 | completed | 0.0141 | 0.5051 | [stdout.txt](raw/delay_10__seed-5/stdout.txt), [stderr.txt](raw/delay_10__seed-5/stderr.txt), [result.xlsx](raw/delay_10__seed-5/result.xlsx), [SimOutput.csv](raw/delay_10__seed-5/SimOutput.csv), [Chain.csv](raw/delay_10__seed-5/Chain.csv), [Profit.csv](raw/delay_10__seed-5/Profit.csv), [InputConfig.csv](raw/delay_10__seed-5/InputConfig.csv) | [diff](changes/delay_10__seed-5.diff) |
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
uv run abc-harness run runs/20261124-152223-fa4c3f/plan.json
```

Recalculate a run's metrics from its raw output without the harness:

```bash
python3 scripts/recompute_metric.py runs/20261124-152223-fa4c3f/raw/<run_id> --nodes <NUM_OF_NODES>
```
