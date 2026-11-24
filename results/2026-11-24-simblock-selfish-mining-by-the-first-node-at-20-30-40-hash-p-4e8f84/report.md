# SimBlock: selfish mining by the first node at 20/30/40% hash power vs honest mining

- Task: `20261124-143634-4e8f84`
- Status: **completed** (all planned simulation runs completed)
- Plan version: `dbc4f355cc0657eee23cc91bdf9714a962598b68cab9bcd7a814ffd4c893f415`
- Simulator: simblock at `8a1285aa37b832385b0be2ae6f804885a4a7031f`
- Execution image: `sha256:de796d89f939969c4e398e4ca53741a921ed24173b4dbce2208e2a5043e1b41f` (built as `abc-harness-sim:simblock-8a1285a`)
- Active runtime: 958.1s; waiting for the researcher: 0.0s
- **Approved by tuning script, not by the researcher.**
- Researcher's request: In SimBlock, implement selfish mining for node 0 and measure its share of main-chain blocks at 20%, 30% and 40% of the total mining power, next to honest mining.

Question: In SimBlock, if the first simulated node (the one the user calls node 0; SimBlock numbers its nodes from 1, so this is list index 0 / nodeID 1) holds 20%, 30% or 40% of the total mining power and follows the Eyal-Sirer Selfish-Mine strategy, what share of the main-chain blocks does it get, compared with the same node mining honestly with the same power?

## Agent summary

The agent wrote this summary. Every number in it must match the Results table below,
which is computed from `results.json` and the raw output.

Selfish mining by node 0 beat honest mining only at 40% power in this run. At 20% and 30% it gave node 0 a smaller share of main-chain blocks than honest mining.

**What ran:** plan `dbc4f355…f415`, with 6 configurations × 5 seeds, 100 nodes and 3000 blocks. All 30 runs completed, and the validation check (honest mining at 30%) passed. Node 0 is nodeID 1 in SimBlock. I implemented Eyal–Sirer Algorithm 1 in `Node.java` and `Main.java`.

**Share of main-chain blocks, mean ± standard deviation over 5 seeds:**

| Power | Honest | Selfish |
|---|---|---|
| 20% | 0.198 ± 0.005 | 0.153 ± 0.013 |
| 30% | 0.306 ± 0.009 | 0.286 ± 0.010 |
| 40% | 0.398 ± 0.015 | 0.488 ± 0.015 |

The selfish orphan rate was 0.150, 0.210 and 0.293 at 20%, 30% and 40%. The honest orphan rate was about 0.001 to 0.002.

This fits the Eyal–Sirer result that selfish mining needs a minimum power share, which is higher when few honest nodes adopt the attacker's block in a tie. I did not compute their equation 8 with a measured gamma, so I haven't checked the break-even point quantitatively. Gamma comes from the P2P topology and node 0's random position. In my sandbox tests it stayed low, but that is not part of the reported results.

**Limits:**
- There is no difficulty adjustment, so these are block shares, not profit per unit time. Grunspan and Pérez-Marco show the profit gain depends on that adjustment.
- To get around the closed parameter set, I re-used `AVERAGE_MINING_POWER` as the attacker's percent share and `STDEV_OF_MINING_POWER` as the strategy switch.
- With 5 seeds and a single network size, the precision is limited.
- Three power levels are too few to locate the break-even point.
- Several `propose_plan` calls were refused until `metrics` included a built-in metric. The plan was approved by the tuning script, not by the researcher.
- The figure `share-vs-power` shows both curves with error bars.

**Papers relied on:**
- *Majority is not Enough: Bitcoin Mining is Vulnerable* (Eyal and Sirer): the Selfish-Mine algorithm and the threshold behaviour.
- *On profitability of selfish mining* (Grunspan and Pérez-Marco): the difficulty-adjustment caveat.

## Planned versus completed runs

| Configuration | Planned | Completed | Not completed |
|---|---|---|---|
| honest-20 | 5 | 5 | - |
| selfish-20 | 5 | 5 | - |
| honest-30 | 5 | 5 | - |
| selfish-30 | 5 | 5 | - |
| honest-40 | 5 | 5 | - |
| selfish-40 | 5 | 5 | - |

## Results

Each value is the mean over completed runs, with the sample standard deviation and the number of runs. Built-in metric definitions are in `src/abc_harness/simulators/simblock.py`.

Custom metrics, defined by this plan and computed by the agent-written code (each run's `ABC_METRIC <name>=<value>` line in `raw/<run_id>/stdout.txt`):

- `attacker_main_chain_share`: Blocks mined by the first simulated node (index 0, nodeID 1) on the final main chain of honest node index 1, divided by all main-chain blocks (genesis excluded).

| Configuration | orphan_rate | attacker_main_chain_share |
|---|---|---|
| honest-20 | 0.0013 ± 0.0006 (n=5) | 0.1983 ± 0.0050 (n=5) |
| selfish-20 | 0.1495 ± 0.0065 (n=5) | 0.1527 ± 0.0128 (n=5) |
| honest-30 | 0.0016 ± 0.0010 (n=5) | 0.3061 ± 0.0094 (n=5) |
| selfish-30 | 0.2095 ± 0.0039 (n=5) | 0.2860 ± 0.0096 (n=5) |
| honest-40 | 0.0014 ± 0.0009 (n=5) | 0.3981 ± 0.0145 (n=5) |
| selfish-40 | 0.2931 ± 0.0058 (n=5) | 0.4881 ± 0.0145 (n=5) |

## Figures

The agent drew these from this task's results with the scripts linked below, run in the plot image with the results read-only. Check a script to see where each plotted value comes from.

![Share of main-chain blocks of node 0 versus its mining power share, honest vs selfish mining (SimBlock, 100 nodes, 3000 blocks). Mean ± sample standard deviation over 5 seeds per point; dashed line is y = alpha.](figures/share-vs-power.png)

**share-vs-power**: Share of main-chain blocks of node 0 versus its mining power share, honest vs selfish mining (SimBlock, 100 nodes, 3000 blocks). Mean ± sample standard deviation over 5 seeds per point; dashed line is y = alpha. (script: [figures/share-vs-power.py](figures/share-vs-power.py) · [SVG](figures/share-vs-power.svg))


## Code changes and validation

The agent changed `main/java/simblock/node/Node.java`, `main/java/simblock/simulator/Main.java`. Full diff against the pinned revision: [changes/edits.diff](changes/edits.diff). Export the source with `uv run abc-harness export runs/20261124-143634-4e8f84`.

Validation check: Honest mining with node 0 holding 30% of the mining power: its share of main-chain blocks should equal its power share, 0.30.

Mean attacker_main_chain_share over 3 of 3 validation runs: 0.3054; required 0.3 ± 0.03: **passed**. Runs and raw output: [validation.json](validation.json).

The agent ran 2 sandbox commands to build and test its code ([sandbox/](sandbox/)); their output is not a result. Its test files are in [workspace/scratch/](workspace/scratch/).

## Citations

The plan cites no paper.

1 searches found 14 papers, all listed in `literature.json`; full texts and viewed figures in `papers/`.

## Simulation runs

| Run | Status | orphan_rate | attacker_main_chain_share | Raw output | Changes |
|---|---|---|---|---|---|
| honest-20__seed-1 | completed | 0.0003 | 0.2010 | [stdout.txt](raw/honest-20__seed-1/stdout.txt), [stderr.txt](raw/honest-20__seed-1/stderr.txt), [blockList.txt](raw/honest-20__seed-1/blockList.txt), [static.json](raw/honest-20__seed-1/static.json) | [diff](changes/honest-20__seed-1.diff) |
| honest-20__seed-2 | completed | 0.0017 | 0.1947 | [stdout.txt](raw/honest-20__seed-2/stdout.txt), [stderr.txt](raw/honest-20__seed-2/stderr.txt), [blockList.txt](raw/honest-20__seed-2/blockList.txt), [static.json](raw/honest-20__seed-2/static.json) | [diff](changes/honest-20__seed-2.diff) |
| honest-20__seed-3 | completed | 0.0010 | 0.1927 | [stdout.txt](raw/honest-20__seed-3/stdout.txt), [stderr.txt](raw/honest-20__seed-3/stderr.txt), [blockList.txt](raw/honest-20__seed-3/blockList.txt), [static.json](raw/honest-20__seed-3/static.json) | [diff](changes/honest-20__seed-3.diff) |
| honest-20__seed-4 | completed | 0.0013 | 0.1980 | [stdout.txt](raw/honest-20__seed-4/stdout.txt), [stderr.txt](raw/honest-20__seed-4/stderr.txt), [blockList.txt](raw/honest-20__seed-4/blockList.txt), [static.json](raw/honest-20__seed-4/static.json) | [diff](changes/honest-20__seed-4.diff) |
| honest-20__seed-5 | completed | 0.0020 | 0.2053 | [stdout.txt](raw/honest-20__seed-5/stdout.txt), [stderr.txt](raw/honest-20__seed-5/stderr.txt), [blockList.txt](raw/honest-20__seed-5/blockList.txt), [static.json](raw/honest-20__seed-5/static.json) | [diff](changes/honest-20__seed-5.diff) |
| selfish-20__seed-1 | completed | 0.1443 | 0.1353 | [stdout.txt](raw/selfish-20__seed-1/stdout.txt), [stderr.txt](raw/selfish-20__seed-1/stderr.txt), [blockList.txt](raw/selfish-20__seed-1/blockList.txt), [static.json](raw/selfish-20__seed-1/static.json) | [diff](changes/selfish-20__seed-1.diff) |
| selfish-20__seed-2 | completed | 0.1604 | 0.1700 | [stdout.txt](raw/selfish-20__seed-2/stdout.txt), [stderr.txt](raw/selfish-20__seed-2/stderr.txt), [blockList.txt](raw/selfish-20__seed-2/blockList.txt), [static.json](raw/selfish-20__seed-2/static.json) | [diff](changes/selfish-20__seed-2.diff) |
| selfish-20__seed-3 | completed | 0.1509 | 0.1570 | [stdout.txt](raw/selfish-20__seed-3/stdout.txt), [stderr.txt](raw/selfish-20__seed-3/stderr.txt), [blockList.txt](raw/selfish-20__seed-3/blockList.txt), [static.json](raw/selfish-20__seed-3/static.json) | [diff](changes/selfish-20__seed-3.diff) |
| selfish-20__seed-4 | completed | 0.1455 | 0.1543 | [stdout.txt](raw/selfish-20__seed-4/stdout.txt), [stderr.txt](raw/selfish-20__seed-4/stderr.txt), [blockList.txt](raw/selfish-20__seed-4/blockList.txt), [static.json](raw/selfish-20__seed-4/static.json) | [diff](changes/selfish-20__seed-4.diff) |
| selfish-20__seed-5 | completed | 0.1465 | 0.1467 | [stdout.txt](raw/selfish-20__seed-5/stdout.txt), [stderr.txt](raw/selfish-20__seed-5/stderr.txt), [blockList.txt](raw/selfish-20__seed-5/blockList.txt), [static.json](raw/selfish-20__seed-5/static.json) | [diff](changes/selfish-20__seed-5.diff) |
| honest-30__seed-1 | completed | 0.0013 | 0.3127 | [stdout.txt](raw/honest-30__seed-1/stdout.txt), [stderr.txt](raw/honest-30__seed-1/stderr.txt), [blockList.txt](raw/honest-30__seed-1/blockList.txt), [static.json](raw/honest-30__seed-1/static.json) | [diff](changes/honest-30__seed-1.diff) |
| honest-30__seed-2 | completed | 0.0013 | 0.3003 | [stdout.txt](raw/honest-30__seed-2/stdout.txt), [stderr.txt](raw/honest-30__seed-2/stderr.txt), [blockList.txt](raw/honest-30__seed-2/blockList.txt), [static.json](raw/honest-30__seed-2/static.json) | [diff](changes/honest-30__seed-2.diff) |
| honest-30__seed-3 | completed | 0.0033 | 0.3033 | [stdout.txt](raw/honest-30__seed-3/stdout.txt), [stderr.txt](raw/honest-30__seed-3/stderr.txt), [blockList.txt](raw/honest-30__seed-3/blockList.txt), [static.json](raw/honest-30__seed-3/static.json) | [diff](changes/honest-30__seed-3.diff) |
| honest-30__seed-4 | completed | 0.0007 | 0.2957 | [stdout.txt](raw/honest-30__seed-4/stdout.txt), [stderr.txt](raw/honest-30__seed-4/stderr.txt), [blockList.txt](raw/honest-30__seed-4/blockList.txt), [static.json](raw/honest-30__seed-4/static.json) | [diff](changes/honest-30__seed-4.diff) |
| honest-30__seed-5 | completed | 0.0013 | 0.3187 | [stdout.txt](raw/honest-30__seed-5/stdout.txt), [stderr.txt](raw/honest-30__seed-5/stderr.txt), [blockList.txt](raw/honest-30__seed-5/blockList.txt), [static.json](raw/honest-30__seed-5/static.json) | [diff](changes/honest-30__seed-5.diff) |
| selfish-30__seed-1 | completed | 0.2122 | 0.2907 | [stdout.txt](raw/selfish-30__seed-1/stdout.txt), [stderr.txt](raw/selfish-30__seed-1/stderr.txt), [blockList.txt](raw/selfish-30__seed-1/blockList.txt), [static.json](raw/selfish-30__seed-1/static.json) | [diff](changes/selfish-30__seed-1.diff) |
| selfish-30__seed-2 | completed | 0.2068 | 0.2773 | [stdout.txt](raw/selfish-30__seed-2/stdout.txt), [stderr.txt](raw/selfish-30__seed-2/stderr.txt), [blockList.txt](raw/selfish-30__seed-2/blockList.txt), [static.json](raw/selfish-30__seed-2/static.json) | [diff](changes/selfish-30__seed-2.diff) |
| selfish-30__seed-3 | completed | 0.2149 | 0.3008 | [stdout.txt](raw/selfish-30__seed-3/stdout.txt), [stderr.txt](raw/selfish-30__seed-3/stderr.txt), [blockList.txt](raw/selfish-30__seed-3/blockList.txt), [static.json](raw/selfish-30__seed-3/static.json) | [diff](changes/selfish-30__seed-3.diff) |
| selfish-30__seed-4 | completed | 0.2072 | 0.2810 | [stdout.txt](raw/selfish-30__seed-4/stdout.txt), [stderr.txt](raw/selfish-30__seed-4/stderr.txt), [blockList.txt](raw/selfish-30__seed-4/blockList.txt), [static.json](raw/selfish-30__seed-4/static.json) | [diff](changes/selfish-30__seed-4.diff) |
| selfish-30__seed-5 | completed | 0.2064 | 0.2804 | [stdout.txt](raw/selfish-30__seed-5/stdout.txt), [stderr.txt](raw/selfish-30__seed-5/stderr.txt), [blockList.txt](raw/selfish-30__seed-5/blockList.txt), [static.json](raw/selfish-30__seed-5/static.json) | [diff](changes/selfish-30__seed-5.diff) |
| honest-40__seed-1 | completed | 0.0027 | 0.4053 | [stdout.txt](raw/honest-40__seed-1/stdout.txt), [stderr.txt](raw/honest-40__seed-1/stderr.txt), [blockList.txt](raw/honest-40__seed-1/blockList.txt), [static.json](raw/honest-40__seed-1/static.json) | [diff](changes/honest-40__seed-1.diff) |
| honest-40__seed-2 | completed | 0.0007 | 0.4197 | [stdout.txt](raw/honest-40__seed-2/stdout.txt), [stderr.txt](raw/honest-40__seed-2/stderr.txt), [blockList.txt](raw/honest-40__seed-2/blockList.txt), [static.json](raw/honest-40__seed-2/static.json) | [diff](changes/honest-40__seed-2.diff) |
| honest-40__seed-3 | completed | 0.0003 | 0.3837 | [stdout.txt](raw/honest-40__seed-3/stdout.txt), [stderr.txt](raw/honest-40__seed-3/stderr.txt), [blockList.txt](raw/honest-40__seed-3/blockList.txt), [static.json](raw/honest-40__seed-3/static.json) | [diff](changes/honest-40__seed-3.diff) |
| honest-40__seed-4 | completed | 0.0017 | 0.3940 | [stdout.txt](raw/honest-40__seed-4/stdout.txt), [stderr.txt](raw/honest-40__seed-4/stderr.txt), [blockList.txt](raw/honest-40__seed-4/blockList.txt), [static.json](raw/honest-40__seed-4/static.json) | [diff](changes/honest-40__seed-4.diff) |
| honest-40__seed-5 | completed | 0.0017 | 0.3880 | [stdout.txt](raw/honest-40__seed-5/stdout.txt), [stderr.txt](raw/honest-40__seed-5/stderr.txt), [blockList.txt](raw/honest-40__seed-5/blockList.txt), [static.json](raw/honest-40__seed-5/static.json) | [diff](changes/honest-40__seed-5.diff) |
| selfish-40__seed-1 | completed | 0.3007 | 0.5090 | [stdout.txt](raw/selfish-40__seed-1/stdout.txt), [stderr.txt](raw/selfish-40__seed-1/stderr.txt), [blockList.txt](raw/selfish-40__seed-1/blockList.txt), [static.json](raw/selfish-40__seed-1/static.json) | [diff](changes/selfish-40__seed-1.diff) |
| selfish-40__seed-2 | completed | 0.2948 | 0.4960 | [stdout.txt](raw/selfish-40__seed-2/stdout.txt), [stderr.txt](raw/selfish-40__seed-2/stderr.txt), [blockList.txt](raw/selfish-40__seed-2/blockList.txt), [static.json](raw/selfish-40__seed-2/static.json) | [diff](changes/selfish-40__seed-2.diff) |
| selfish-40__seed-3 | completed | 0.2859 | 0.4720 | [stdout.txt](raw/selfish-40__seed-3/stdout.txt), [stderr.txt](raw/selfish-40__seed-3/stderr.txt), [blockList.txt](raw/selfish-40__seed-3/blockList.txt), [static.json](raw/selfish-40__seed-3/static.json) | [diff](changes/selfish-40__seed-3.diff) |
| selfish-40__seed-4 | completed | 0.2954 | 0.4823 | [stdout.txt](raw/selfish-40__seed-4/stdout.txt), [stderr.txt](raw/selfish-40__seed-4/stderr.txt), [blockList.txt](raw/selfish-40__seed-4/blockList.txt), [static.json](raw/selfish-40__seed-4/static.json) | [diff](changes/selfish-40__seed-4.diff) |
| selfish-40__seed-5 | completed | 0.2889 | 0.4810 | [stdout.txt](raw/selfish-40__seed-5/stdout.txt), [stderr.txt](raw/selfish-40__seed-5/stderr.txt), [blockList.txt](raw/selfish-40__seed-5/blockList.txt), [static.json](raw/selfish-40__seed-5/static.json) | [diff](changes/selfish-40__seed-5.diff) |

## Reproduce

Rerun the approved plan:

```bash
uv run abc-harness run runs/20261124-143634-4e8f84/plan.json
```

Recalculate a run's metrics from its raw output without the harness:

```bash
python3 scripts/recompute_metric.py runs/20261124-143634-4e8f84/raw/<run_id> --nodes <NUM_OF_NODES>
```
