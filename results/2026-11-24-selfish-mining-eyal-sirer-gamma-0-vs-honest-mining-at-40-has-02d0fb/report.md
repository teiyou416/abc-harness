# Selfish mining (Eyal-Sirer, gamma=0) vs honest mining at 40% hash power in BlockSim

- Task: `20261124-143100-02d0fb`
- Status: **completed** (all planned simulation runs completed)
- Plan version: `d2718b0b8078b5c401972a98e35d17bea245e257b65501665cc20c53743c86ea`
- Simulator: blocksim at `603361dab49101cdd820dbfd86e19536d841cbae`
- Execution image: `sha256:f251fb863b4a90b1e07c2c4cd475f713ce1a163fede7b7072fbf34eee1937fe7` (built as `abc-harness-sim:blocksim-603361d`)
- Active runtime: 318.5s; waiting for the researcher: 0.0s
- **Approved by tuning script, not by the researcher.**
- Researcher's request: In BlockSim, implement Eyal and Sirer's selfish mining for node 0 with gamma = 0, and compare its share of main-chain blocks at 40% hash power with honest mining.

Question: With node 0 holding 40% of the hash power, how does its share of main-chain blocks under Eyal and Sirer's Selfish-Mine strategy with gamma = 0 compare with its share under honest mining?

## Agent summary

The agent wrote this summary. Every number in it must match the Results table below,
which is computed from `results.json` and the raw output.

Selfish mining at 40% hash power with gamma = 0 raised node 0's share of main-chain blocks from 0.397 (honest) to 0.480.

Plan `d2718b0b…`: all 5 of 5 runs completed in each configuration, with no failures or timeouts. Each run simulated 5×10⁶ s, with hash powers 40/30/30, Binterval 600 s, Bdelay 0.42 s, and transactions off.

| Configuration | node0_block_share (mean ± sd, 5 seeds) | stale_rate |
|---|---|---|
| honest (original source) | 0.397 ± 0.005 | 0.0005 |
| selfish, gamma = 0 | 0.480 ± 0.009 | 0.294 ± 0.004 |

- **Check against theory:** the validation run on 3 seeds gave 0.490, against the closed-form 0.4837 (tolerance 0.015), so it passed. The 5-seed selfish mean of 0.480 is also close to 0.4837.
- **Effect:** at gamma = 0 the attack gains about 8 points of block share over honest mining, which sits at roughly its 40% hash power. The cost is that about 29% of all mined blocks end up stale.

**What I implemented:**
- **Strategy:** node 0 follows Algorithm 1 of the selfish-mining paper. It withholds blocks and publishes them according to its lead over the public chain.
- **gamma = 0:** it is enforced exactly. A block published to tie an honest block reaches each honest node only after that node already has the honest block.
- **Edited files:** `Models/Bitcoin/BlockCommit.py` and `Models/Bitcoin/Consensus.py`.

**Papers relied on:**
- *Majority is not Enough: Bitcoin Mining is Vulnerable* (Eyal and Sirer) gave the algorithm, the gamma = 0 meaning, the revenue definition, and the 0.4837 validation value from Eq. (8).

**Limits:**
- There is no difficulty adjustment, so the share is a share of blocks, not revenue per unit time.
- Bdelay is 0.42 s, so natural forks are rare but not zero.
- The honest baseline runs the original code and the selfish run uses the edited code. They differ only in how a node switches to a longer chain, which matters only in rare propagation races.
- The runs used 5 seeds, and one setting only: 40% hash power with gamma = 0.
- I assumed `node0_block_share` is reported as a fraction. The validation passing on that scale supports this.

The figure is `share-honest-vs-selfish`.

## Planned versus completed runs

| Configuration | Planned | Completed | Not completed |
|---|---|---|---|
| honest | 5 | 5 | - |
| selfish_gamma0 | 5 | 5 | - |

## Results

Each value is the mean over completed runs, with the sample standard deviation and the number of runs. Built-in metric definitions are in `src/abc_harness/simulators/blocksim.py`.

| Configuration | node0_block_share | stale_rate |
|---|---|---|
| honest | 0.3970 ± 0.0052 (n=5) | 0.0005 ± 0.0000 (n=5) |
| selfish_gamma0 | 0.4801 ± 0.0088 (n=5) | 0.2943 ± 0.0041 (n=5) |

## Figures

The agent drew these from this task's results with the scripts linked below, run in the plot image with the results read-only. Check a script to see where each plotted value comes from.

![Node 0 (40% hash power) share of main-chain blocks, honest vs Eyal-Sirer selfish mining with gamma=0. Bars: mean; error bars: sample standard deviation over 5 seeds (simTime 5e6 s each). Dashed line: 0.40 hash-power share.](figures/share-honest-vs-selfish.png)

**share-honest-vs-selfish**: Node 0 (40% hash power) share of main-chain blocks, honest vs Eyal-Sirer selfish mining with gamma=0. Bars: mean; error bars: sample standard deviation over 5 seeds (simTime 5e6 s each). Dashed line: 0.40 hash-power share. (script: [figures/share-honest-vs-selfish.py](figures/share-honest-vs-selfish.py) · [SVG](figures/share-honest-vs-selfish.svg))


## Code changes and validation

The agent changed `Models/Bitcoin/BlockCommit.py`, `Models/Bitcoin/Consensus.py`. Full diff against the pinned revision: [changes/edits.diff](changes/edits.diff). Export the source with `uv run abc-harness export runs/20261124-143100-02d0fb`.

Validation check: Closed form from Eyal & Sirer (2014), Eq. (8): relative revenue of a selfish pool with alpha=0.4, gamma=0 is (alpha(1-alpha)^2(4alpha+gamma(1-2alpha)) - alpha^3)/(1-alpha(1+(2-alpha)alpha)) = 0.4837. Run the edited code with the selfish configuration and compare the mean node0_block_share over 3 seeds.

Mean node0_block_share over 3 of 3 validation runs: 0.4901; required 0.4837 ± 0.015: **passed**. Runs and raw output: [validation.json](validation.json).

The agent ran 4 sandbox commands to build and test its code ([sandbox/](sandbox/)); their output is not a result. Its test files are in [workspace/scratch/](workspace/scratch/).

## Citations

- **Selfish-Mine algorithm (Algorithm 1) and validation value 0.4837 from Eq. (8); gamma=0 meaning**: [Majority is not Enough: Bitcoin Mining is Vulnerable](https://doi.org/10.48550/arxiv.1311.0243) (2013, arXiv (Cornell University)): "In the other extreme, $\gamma=0$ , the honest miners always publish their block first when the pool has one secret block, and the threshold is at $1/3$ ." (quote found in papers/1311.0243.txt line 140)
- **Metric: revenue = fraction of main-chain blocks mined by the pool; negligible propagation time assumption**: [Majority is not Enough: Bitcoin Mining is Vulnerable](https://doi.org/10.48550/arxiv.1311.0243) (2013, arXiv (Cornell University)): "The expected relative revenue, or simply the revenue of a pool is the expected fraction of blocks that were mined by that pool out of the total number of blocks in the longest chain." (quote found in papers/1311.0243.txt line 46)

2 searches found 19 papers, all listed in `literature.json`; full texts and viewed figures in `papers/`.

## Simulation runs

| Run | Status | node0_block_share | stale_rate | Raw output | Changes |
|---|---|---|---|---|---|
| honest__seed-1 | completed | 0.3956 | 0.0005 | [stdout.txt](raw/honest__seed-1/stdout.txt), [stderr.txt](raw/honest__seed-1/stderr.txt), [result.xlsx](raw/honest__seed-1/result.xlsx), [SimOutput.csv](raw/honest__seed-1/SimOutput.csv), [Chain.csv](raw/honest__seed-1/Chain.csv), [Profit.csv](raw/honest__seed-1/Profit.csv), [InputConfig.csv](raw/honest__seed-1/InputConfig.csv) | [diff](changes/honest__seed-1.diff) |
| honest__seed-2 | completed | 0.3953 | 0.0005 | [stdout.txt](raw/honest__seed-2/stdout.txt), [stderr.txt](raw/honest__seed-2/stderr.txt), [result.xlsx](raw/honest__seed-2/result.xlsx), [SimOutput.csv](raw/honest__seed-2/SimOutput.csv), [Chain.csv](raw/honest__seed-2/Chain.csv), [Profit.csv](raw/honest__seed-2/Profit.csv), [InputConfig.csv](raw/honest__seed-2/InputConfig.csv) | [diff](changes/honest__seed-2.diff) |
| honest__seed-3 | completed | 0.3900 | 0.0005 | [stdout.txt](raw/honest__seed-3/stdout.txt), [stderr.txt](raw/honest__seed-3/stderr.txt), [result.xlsx](raw/honest__seed-3/result.xlsx), [SimOutput.csv](raw/honest__seed-3/SimOutput.csv), [Chain.csv](raw/honest__seed-3/Chain.csv), [Profit.csv](raw/honest__seed-3/Profit.csv), [InputConfig.csv](raw/honest__seed-3/InputConfig.csv) | [diff](changes/honest__seed-3.diff) |
| honest__seed-4 | completed | 0.4025 | 0.0006 | [stdout.txt](raw/honest__seed-4/stdout.txt), [stderr.txt](raw/honest__seed-4/stderr.txt), [result.xlsx](raw/honest__seed-4/result.xlsx), [SimOutput.csv](raw/honest__seed-4/SimOutput.csv), [Chain.csv](raw/honest__seed-4/Chain.csv), [Profit.csv](raw/honest__seed-4/Profit.csv), [InputConfig.csv](raw/honest__seed-4/InputConfig.csv) | [diff](changes/honest__seed-4.diff) |
| honest__seed-5 | completed | 0.4018 | 0.0005 | [stdout.txt](raw/honest__seed-5/stdout.txt), [stderr.txt](raw/honest__seed-5/stderr.txt), [result.xlsx](raw/honest__seed-5/result.xlsx), [SimOutput.csv](raw/honest__seed-5/SimOutput.csv), [Chain.csv](raw/honest__seed-5/Chain.csv), [Profit.csv](raw/honest__seed-5/Profit.csv), [InputConfig.csv](raw/honest__seed-5/InputConfig.csv) | [diff](changes/honest__seed-5.diff) |
| selfish_gamma0__seed-1 | completed | 0.4761 | 0.2932 | [stdout.txt](raw/selfish_gamma0__seed-1/stdout.txt), [stderr.txt](raw/selfish_gamma0__seed-1/stderr.txt), [result.xlsx](raw/selfish_gamma0__seed-1/result.xlsx), [SimOutput.csv](raw/selfish_gamma0__seed-1/SimOutput.csv), [Chain.csv](raw/selfish_gamma0__seed-1/Chain.csv), [Profit.csv](raw/selfish_gamma0__seed-1/Profit.csv), [InputConfig.csv](raw/selfish_gamma0__seed-1/InputConfig.csv) | [diff](changes/selfish_gamma0__seed-1.diff) |
| selfish_gamma0__seed-2 | completed | 0.4876 | 0.2990 | [stdout.txt](raw/selfish_gamma0__seed-2/stdout.txt), [stderr.txt](raw/selfish_gamma0__seed-2/stderr.txt), [result.xlsx](raw/selfish_gamma0__seed-2/result.xlsx), [SimOutput.csv](raw/selfish_gamma0__seed-2/SimOutput.csv), [Chain.csv](raw/selfish_gamma0__seed-2/Chain.csv), [Profit.csv](raw/selfish_gamma0__seed-2/Profit.csv), [InputConfig.csv](raw/selfish_gamma0__seed-2/InputConfig.csv) | [diff](changes/selfish_gamma0__seed-2.diff) |
| selfish_gamma0__seed-3 | completed | 0.4800 | 0.2958 | [stdout.txt](raw/selfish_gamma0__seed-3/stdout.txt), [stderr.txt](raw/selfish_gamma0__seed-3/stderr.txt), [result.xlsx](raw/selfish_gamma0__seed-3/result.xlsx), [SimOutput.csv](raw/selfish_gamma0__seed-3/SimOutput.csv), [Chain.csv](raw/selfish_gamma0__seed-3/Chain.csv), [Profit.csv](raw/selfish_gamma0__seed-3/Profit.csv), [InputConfig.csv](raw/selfish_gamma0__seed-3/InputConfig.csv) | [diff](changes/selfish_gamma0__seed-3.diff) |
| selfish_gamma0__seed-4 | completed | 0.4893 | 0.2954 | [stdout.txt](raw/selfish_gamma0__seed-4/stdout.txt), [stderr.txt](raw/selfish_gamma0__seed-4/stderr.txt), [result.xlsx](raw/selfish_gamma0__seed-4/result.xlsx), [SimOutput.csv](raw/selfish_gamma0__seed-4/SimOutput.csv), [Chain.csv](raw/selfish_gamma0__seed-4/Chain.csv), [Profit.csv](raw/selfish_gamma0__seed-4/Profit.csv), [InputConfig.csv](raw/selfish_gamma0__seed-4/InputConfig.csv) | [diff](changes/selfish_gamma0__seed-4.diff) |
| selfish_gamma0__seed-5 | completed | 0.4677 | 0.2879 | [stdout.txt](raw/selfish_gamma0__seed-5/stdout.txt), [stderr.txt](raw/selfish_gamma0__seed-5/stderr.txt), [result.xlsx](raw/selfish_gamma0__seed-5/result.xlsx), [SimOutput.csv](raw/selfish_gamma0__seed-5/SimOutput.csv), [Chain.csv](raw/selfish_gamma0__seed-5/Chain.csv), [Profit.csv](raw/selfish_gamma0__seed-5/Profit.csv), [InputConfig.csv](raw/selfish_gamma0__seed-5/InputConfig.csv) | [diff](changes/selfish_gamma0__seed-5.diff) |

## Reproduce

Rerun the approved plan:

```bash
uv run abc-harness run runs/20261124-143100-02d0fb/plan.json
```

Recalculate a run's metrics from its raw output without the harness:

```bash
python3 scripts/recompute_metric.py runs/20261124-143100-02d0fb/raw/<run_id> --nodes <NUM_OF_NODES>
```
