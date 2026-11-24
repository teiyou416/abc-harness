# SimBlock self-mining attack: attacker revenue share vs hash power α

- Task: `20261121-233655-dc17ae`
- Status: **completed** (all planned simulation runs completed)
- Plan version: `08808fc0dca41acc1a8bbd7415441f50fae9176ac52225b9af13b5e8868772ca`
- Simulator: simblock at `8a1285aa37b832385b0be2ae6f804885a4a7031f`
- Execution image: `sha256:de796d89f939969c4e398e4ca53741a921ed24173b4dbce2208e2a5043e1b41f` (built as `abc-harness-sim:simblock-8a1285a`)
- Active runtime: 1055.5s; waiting for the researcher: 75.8s
- PDF parsing: 1 PDF(s), 1 reused from the parse cache; 0.0s, not counted in active runtime
- Researcher's request: 我想模拟self-mining这个攻击，使用simblock进行模拟，你完成的代码和模拟的结果，还有基于模拟结果生成的图片都保存下来。

Question: In a 100-node SimBlock Bitcoin-like network, a single self-mining (block-withholding) attacker varies α from 0.10 to 0.40. How does its share of main-chain blocks compare with α, i.e. for which α is the attack profitable, and what happens to the orphan rate and to block propagation time (t90)?

## Agent summary

The agent wrote this summary. Every number in it must match the Results table below,
which is computed from `results.json` and the raw output.

计划 `08808fc0…72ca` 已执行完毕：6 组 α × 5 个种子 = 30 次运行全部完成，无失败/超时；验证检查通过（均値 0.4807 vs 已知解 0.48866，容差 0.05）。

**结果**（attacker 主链区块占比，均值 ± 样本标准差，5 种子）：

| α（实际哈希占比） | 收益占比 | 孤块率 | t90 |
|---|---|---|---|
| 0.1000 | 0.0288 ± 0.0089 | 9.3% | 21.4 s |
| 0.2000 | 0.1073 ± 0.0216 | 17.4% | 48.7 s |
| 0.2500 | 0.1719 ± 0.0102 | 21.0% | 71.9 s |
| 0.3000 | 0.2437 ± 0.0241 | 23.5% | 85.6 s |
| 0.3333 | 0.3278 ± 0.0123 | 27.5% | 105.1 s |
| 0.4000 | 0.4807 ± 0.0273 | 33.5% | 126.1 s |

只有 α=0.40 时收益超过哈希占比（0.481 > 0.400），α≈1/3 处基本持平，更低 α 明显亏损——与 γ=0 下只有 α 超过 1/3 才获利的结论一致。α=0.40 与 1/3 两点分别落在 MDP 论文 γ=0 最优收益 0.48866 与 0.33705 附近。孤块率随 α 单调上升（9%→34%），t90 也从 21 s 涨到 126 s。

**依据的论文**：*Simulating a Blockchain Network with SimBlock*（仿真器能力）；*Efficient MDP Analysis for Selfish-Mining in Blockchains*（γ=0 参攷值与验证）；本地 *Common Ancestor* 论文（SimBlock 设置、α 与收益占比定义）。

**局限**：SimBlock 平局不切换分叉（等价 γ=0）；攻击者是单个节点而非矿池；无区块奖励/手续费，只能用主链区块占比代替收益；默认区域延迟（攻击者无传播优势）；每轮 1500 个区块、5 个种子。

**保存位置**：代码 `task/workspace/edited/main/java/simblock/`（`Node.java`、`task/SelfishMiningTask.java`、`simulator/Main.java`）；原始结果 `task/raw/<run_id>/`；图片 `task/figures/revenue-vs-alpha.png/.svg` 与 `orphan-rate-vs-alpha.png/.svg`（另附绘图脚本）。

## Planned versus completed runs

| Configuration | Planned | Completed | Not completed |
|---|---|---|---|
| alpha-010 | 5 | 5 | - |
| alpha-020 | 5 | 5 | - |
| alpha-025 | 5 | 5 | - |
| alpha-030 | 5 | 5 | - |
| alpha-033 | 5 | 5 | - |
| alpha-040 | 5 | 5 | - |

## Results

Each value is the mean over completed runs, with the sample standard deviation and the number of runs. Built-in metric definitions are in `src/abc_harness/simulators/simblock.py`.

Custom metrics, defined by this plan and computed by the agent-written code (each run's `ABC_METRIC <name>=<value>` line in `raw/<run_id>/stdout.txt`):

- `attacker_revenue_share`: blocks on the final main chain (the chain of node id 1 at the end of the run, genesis excluded) whose minter is the attacker node (id = NUM_OF_NODES), divided by the number of blocks on that chain
- `attacker_hash_share`: the attacker node's mining power divided by the sum of mining power over all nodes at simulation start

| Configuration | attacker_revenue_share | attacker_hash_share | orphan_rate | t90_ms |
|---|---|---|---|---|
| alpha-010 | 0.0288 ± 0.0089 (n=5) | 0.1000 ± 0.0000 (n=5) | 0.0931 ± 0.0092 (n=5) | 21411.5 ± 7520.5 (n=5) |
| alpha-020 | 0.1073 ± 0.0216 (n=5) | 0.2000 ± 0.0000 (n=5) | 0.1741 ± 0.0073 (n=5) | 48678.0 ± 18097.1 (n=5) |
| alpha-025 | 0.1719 ± 0.0102 (n=5) | 0.2500 ± 0.0000 (n=5) | 0.2101 ± 0.0087 (n=5) | 71915.5 ± 17128.7 (n=5) |
| alpha-030 | 0.2437 ± 0.0241 (n=5) | 0.3000 ± 0.0000 (n=5) | 0.2353 ± 0.0053 (n=5) | 85579.4 ± 18288.7 (n=5) |
| alpha-033 | 0.3278 ± 0.0123 (n=5) | 0.3333 ± 0.0000 (n=5) | 0.2752 ± 0.0067 (n=5) | 105062.8 ± 16838.4 (n=5) |
| alpha-040 | 0.4807 ± 0.0273 (n=5) | 0.4000 ± 0.0000 (n=5) | 0.3349 ± 0.0214 (n=5) | 126094.3 ± 27437.8 (n=5) |

## Figures

The agent drew these from this task's results with the scripts linked below, run in the plot image with the results read-only. Check a script to see where each plotted value comes from.

![Attacker share of main-chain blocks against the attacker's hash share α, SimBlock self-mining (γ = 0), 100 nodes and 1500 blocks per run; points are means over 5 seeds and error bars the sample standard deviation. Dashed line: honest reference where revenue equals α.](figures/revenue-vs-alpha.png)

**revenue-vs-alpha**: Attacker share of main-chain blocks against the attacker's hash share α, SimBlock self-mining (γ = 0), 100 nodes and 1500 blocks per run; points are means over 5 seeds and error bars the sample standard deviation. Dashed line: honest reference where revenue equals α. (script: [figures/revenue-vs-alpha.py](figures/revenue-vs-alpha.py) · [SVG](figures/revenue-vs-alpha.svg))

![Orphan (stale) block rate against the attacker's hash share α in the same SimBlock self-mining runs (100 nodes, 1500 blocks); points are means over 5 seeds and error bars the sample standard deviation.](figures/orphan-rate-vs-alpha.png)

**orphan-rate-vs-alpha**: Orphan (stale) block rate against the attacker's hash share α in the same SimBlock self-mining runs (100 nodes, 1500 blocks); points are means over 5 seeds and error bars the sample standard deviation. (script: [figures/orphan-rate-vs-alpha.py](figures/orphan-rate-vs-alpha.py) · [SVG](figures/orphan-rate-vs-alpha.svg))


## Code changes and validation

The agent changed `main/java/simblock/node/Node.java`, `main/java/simblock/simulator/Main.java`, `main/java/simblock/task/SelfishMiningTask.java`. Full diff against the pinned revision: [changes/edits.diff](changes/edits.diff). Export the source with `uv run abc-harness export runs/20261121-233655-dc17ae`.

Validation check: Known-answer check on the withholding strategy itself, at γ = 0: for α = 0.4 the optimal withholding policy earns a revenue ratio of 0.48866 (Table 1 of arXiv:2007.05614, γ = 0 row α = 0.4). Honest mining would give 0.40, which is 0.089 away, so the check fails both if the attacker never withholds and if it withholds wrongly; 5 seeds of 1500 blocks give a standard error near 0.005, well inside the tolerance.

Mean attacker_revenue_share over 5 of 5 validation runs: 0.4807; required 0.48866 ± 0.05: **passed**. Runs and raw output: [validation.json](validation.json).

The agent ran 15 sandbox commands to build and test its code ([sandbox/](sandbox/)); their output is not a result. Its test files are in [workspace/scratch/](workspace/scratch/).

## Citations

- **Simulator choice: SimBlock simulates the P2P network of a public blockchain with configurable blockchain and network parameters.**: [Simulating a Blockchain Network with SimBlock](https://doi.org/10.1109/bloc.2019.8751431) (2019, IEEE International Conference on Blockchain and Cryptocurrency (ICBC)): "It simulates the peer-to-peer network of a public blockchain, e.g., Bitcoin, which consists of thousands of nodes, as well as parameters related to a blockchain and its network are flexibly configurable." (quote found in abstract)
- **The withholding strategy the code implements (self-mining / selfish mining): hold mined blocks back and release them to create forks.**: [Common Ancestor: A Composable Tie-Breaking Property to Mitigate Stubborn Mining Attacks](papers/local-common-anchestor.pdf) (n.d., venue unknown): "For example, attackers can take advantage of the protocol’s incentives through strategies like selfish mining [2], in which blocks are deliberately withheld and released at specific times to create forks." (quote found in papers/local-common-anchestor.txt line 10; full text machine-recognized from [the PDF](papers/local-common-anchestor.pdf) by MinerU, so it may differ from the paper)
- **INTERVAL = 600000 ms (600 s block interval).**: [Common Ancestor: A Composable Tie-Breaking Property to Mitigate Stubborn Mining Attacks](papers/local-common-anchestor.pdf) (n.d., venue unknown): "The block generation time is fixed at 600 seconds, consistent with Bitcoin." (quote found in papers/local-common-anchestor.txt line 48; full text machine-recognized from [the PDF](papers/local-common-anchestor.pdf) by MinerU, so it may differ from the paper)
- **NUM_OF_NODES = 100 and STDEV_OF_MINING_POWER = 0 (equal honest hash power).**: [Common Ancestor: A Composable Tie-Breaking Property to Mitigate Stubborn Mining Attacks](papers/local-common-anchestor.pdf) (n.d., venue unknown): "We simulate a network consisting of 100 miners. All honest miners are assigned equal hash power." (quote found in papers/local-common-anchestor.txt line 50; full text machine-recognized from [the PDF](papers/local-common-anchestor.pdf) by MinerU, so it may differ from the paper)
- **Choice of α values: the profitability range 0.05 to 0.4 used for the attack.**: [Common Ancestor: A Composable Tie-Breaking Property to Mitigate Stubborn Mining Attacks](papers/local-common-anchestor.pdf) (n.d., venue unknown): "The attacker controls a fraction α of the total hash power, where α ranges from 0.05 to 0.4." (quote found in papers/local-common-anchestor.txt line 51; full text machine-recognized from [the PDF](papers/local-common-anchestor.pdf) by MinerU, so it may differ from the paper)
- **The y = α profitability reference: the attack is profitable when the attacker's revenue share exceeds its hash share.**: [Common Ancestor: A Composable Tie-Breaking Property to Mitigate Stubborn Mining Attacks](papers/local-common-anchestor.pdf) (n.d., venue unknown): "Ideally, an honest miner’s revenue is proportional to its hash power, an attack is considered profitable only if the attacker’s revenue exceeds its hash power." (quote found in papers/local-common-anchestor.txt line 54; full text machine-recognized from [the PDF](papers/local-common-anchestor.pdf) by MinerU, so it may differ from the paper)
- **Definition of the metric attacker_revenue_share: attacker's main-chain blocks over all main-chain blocks.**: [Efficient MDP Analysis for Selfish-Mining in Blockchains](https://doi.org/10.1145/3419614.3423264) (2020, ACM Conference on Advances in Financial Technologies (AFT)): "We assume the objective function is the ratio between the number of blocks of the rational miner and the total number of blocks of the entire network." (quote found in papers/2007.05614.txt line 207)
- **Validation expected value 0.48866 for α = 0.4 with γ = 0 (row α = 0.4 of this table).**: [Efficient MDP Analysis for Selfish-Mining in Blockchains](https://doi.org/10.1145/3419614.3423264) (2020, ACM Conference on Advances in Financial Technologies (AFT)): "Table 1. Comparison between PTO with policy iteration and OSM (Sapirshtein et al., 2016) for Bitcoin when limiting the maximum fork length to 95 and using $\gamma=0$ ." (quote found in papers/2007.05614.txt line 252)

6 searches found 11 papers, all listed in `literature.json`; full texts and viewed figures in `papers/`.

## Simulation runs

| Run | Status | attacker_revenue_share | attacker_hash_share | orphan_rate | t90_ms | Raw output | Changes |
|---|---|---|---|---|---|---|---|
| alpha-010__seed-1 | completed | 0.0433 | 0.1000 | 0.1029 | 17615.3 | [stdout.txt](raw/alpha-010__seed-1/stdout.txt), [stderr.txt](raw/alpha-010__seed-1/stderr.txt), [blockList.txt](raw/alpha-010__seed-1/blockList.txt), [static.json](raw/alpha-010__seed-1/static.json) | [diff](changes/alpha-010__seed-1.diff) |
| alpha-010__seed-2 | completed | 0.0280 | 0.1000 | 0.0842 | 25412.5 | [stdout.txt](raw/alpha-010__seed-2/stdout.txt), [stderr.txt](raw/alpha-010__seed-2/stderr.txt), [blockList.txt](raw/alpha-010__seed-2/blockList.txt), [static.json](raw/alpha-010__seed-2/static.json) | [diff](changes/alpha-010__seed-2.diff) |
| alpha-010__seed-3 | completed | 0.0287 | 0.1000 | 0.1023 | 26648.3 | [stdout.txt](raw/alpha-010__seed-3/stdout.txt), [stderr.txt](raw/alpha-010__seed-3/stderr.txt), [blockList.txt](raw/alpha-010__seed-3/blockList.txt), [static.json](raw/alpha-010__seed-3/static.json) | [diff](changes/alpha-010__seed-3.diff) |
| alpha-010__seed-4 | completed | 0.0247 | 0.1000 | 0.0920 | 27453.7 | [stdout.txt](raw/alpha-010__seed-4/stdout.txt), [stderr.txt](raw/alpha-010__seed-4/stderr.txt), [blockList.txt](raw/alpha-010__seed-4/blockList.txt), [static.json](raw/alpha-010__seed-4/static.json) | [diff](changes/alpha-010__seed-4.diff) |
| alpha-010__seed-5 | completed | 0.0193 | 0.1000 | 0.0842 | 9927.7 | [stdout.txt](raw/alpha-010__seed-5/stdout.txt), [stderr.txt](raw/alpha-010__seed-5/stderr.txt), [blockList.txt](raw/alpha-010__seed-5/blockList.txt), [static.json](raw/alpha-010__seed-5/static.json) | [diff](changes/alpha-010__seed-5.diff) |
| alpha-020__seed-1 | completed | 0.1127 | 0.2000 | 0.1849 | 35976.1 | [stdout.txt](raw/alpha-020__seed-1/stdout.txt), [stderr.txt](raw/alpha-020__seed-1/stderr.txt), [blockList.txt](raw/alpha-020__seed-1/blockList.txt), [static.json](raw/alpha-020__seed-1/static.json) | [diff](changes/alpha-020__seed-1.diff) |
| alpha-020__seed-2 | completed | 0.1260 | 0.2000 | 0.1745 | 72846.7 | [stdout.txt](raw/alpha-020__seed-2/stdout.txt), [stderr.txt](raw/alpha-020__seed-2/stderr.txt), [blockList.txt](raw/alpha-020__seed-2/blockList.txt), [static.json](raw/alpha-020__seed-2/static.json) | [diff](changes/alpha-020__seed-2.diff) |
| alpha-020__seed-3 | completed | 0.0833 | 0.2000 | 0.1644 | 37661.1 | [stdout.txt](raw/alpha-020__seed-3/stdout.txt), [stderr.txt](raw/alpha-020__seed-3/stderr.txt), [blockList.txt](raw/alpha-020__seed-3/blockList.txt), [static.json](raw/alpha-020__seed-3/static.json) | [diff](changes/alpha-020__seed-3.diff) |
| alpha-020__seed-4 | completed | 0.1287 | 0.2000 | 0.1732 | 63337.5 | [stdout.txt](raw/alpha-020__seed-4/stdout.txt), [stderr.txt](raw/alpha-020__seed-4/stderr.txt), [blockList.txt](raw/alpha-020__seed-4/blockList.txt), [static.json](raw/alpha-020__seed-4/static.json) | [diff](changes/alpha-020__seed-4.diff) |
| alpha-020__seed-5 | completed | 0.0860 | 0.2000 | 0.1736 | 33568.8 | [stdout.txt](raw/alpha-020__seed-5/stdout.txt), [stderr.txt](raw/alpha-020__seed-5/stderr.txt), [blockList.txt](raw/alpha-020__seed-5/blockList.txt), [static.json](raw/alpha-020__seed-5/static.json) | [diff](changes/alpha-020__seed-5.diff) |
| alpha-025__seed-1 | completed | 0.1600 | 0.2500 | 0.2097 | 51376.7 | [stdout.txt](raw/alpha-025__seed-1/stdout.txt), [stderr.txt](raw/alpha-025__seed-1/stderr.txt), [blockList.txt](raw/alpha-025__seed-1/blockList.txt), [static.json](raw/alpha-025__seed-1/static.json) | [diff](changes/alpha-025__seed-1.diff) |
| alpha-025__seed-2 | completed | 0.1694 | 0.2500 | 0.2010 | 87638.3 | [stdout.txt](raw/alpha-025__seed-2/stdout.txt), [stderr.txt](raw/alpha-025__seed-2/stderr.txt), [blockList.txt](raw/alpha-025__seed-2/blockList.txt), [static.json](raw/alpha-025__seed-2/static.json) | [diff](changes/alpha-025__seed-2.diff) |
| alpha-025__seed-3 | completed | 0.1713 | 0.2500 | 0.2035 | 75045.5 | [stdout.txt](raw/alpha-025__seed-3/stdout.txt), [stderr.txt](raw/alpha-025__seed-3/stderr.txt), [blockList.txt](raw/alpha-025__seed-3/blockList.txt), [static.json](raw/alpha-025__seed-3/static.json) | [diff](changes/alpha-025__seed-3.diff) |
| alpha-025__seed-4 | completed | 0.1881 | 0.2500 | 0.2136 | 88463.6 | [stdout.txt](raw/alpha-025__seed-4/stdout.txt), [stderr.txt](raw/alpha-025__seed-4/stderr.txt), [blockList.txt](raw/alpha-025__seed-4/blockList.txt), [static.json](raw/alpha-025__seed-4/static.json) | [diff](changes/alpha-025__seed-4.diff) |
| alpha-025__seed-5 | completed | 0.1707 | 0.2500 | 0.2229 | 57053.4 | [stdout.txt](raw/alpha-025__seed-5/stdout.txt), [stderr.txt](raw/alpha-025__seed-5/stderr.txt), [blockList.txt](raw/alpha-025__seed-5/blockList.txt), [static.json](raw/alpha-025__seed-5/static.json) | [diff](changes/alpha-025__seed-5.diff) |
| alpha-030__seed-1 | completed | 0.2380 | 0.3000 | 0.2338 | 69225.8 | [stdout.txt](raw/alpha-030__seed-1/stdout.txt), [stderr.txt](raw/alpha-030__seed-1/stderr.txt), [blockList.txt](raw/alpha-030__seed-1/blockList.txt), [static.json](raw/alpha-030__seed-1/static.json) | [diff](changes/alpha-030__seed-1.diff) |
| alpha-030__seed-2 | completed | 0.2527 | 0.3000 | 0.2400 | 89290.3 | [stdout.txt](raw/alpha-030__seed-2/stdout.txt), [stderr.txt](raw/alpha-030__seed-2/stderr.txt), [blockList.txt](raw/alpha-030__seed-2/blockList.txt), [static.json](raw/alpha-030__seed-2/static.json) | [diff](changes/alpha-030__seed-2.diff) |
| alpha-030__seed-3 | completed | 0.2513 | 0.3000 | 0.2413 | 87783.9 | [stdout.txt](raw/alpha-030__seed-3/stdout.txt), [stderr.txt](raw/alpha-030__seed-3/stderr.txt), [blockList.txt](raw/alpha-030__seed-3/blockList.txt), [static.json](raw/alpha-030__seed-3/static.json) | [diff](changes/alpha-030__seed-3.diff) |
| alpha-030__seed-4 | completed | 0.2707 | 0.3000 | 0.2331 | 113129.4 | [stdout.txt](raw/alpha-030__seed-4/stdout.txt), [stderr.txt](raw/alpha-030__seed-4/stderr.txt), [blockList.txt](raw/alpha-030__seed-4/blockList.txt), [static.json](raw/alpha-030__seed-4/static.json) | [diff](changes/alpha-030__seed-4.diff) |
| alpha-030__seed-5 | completed | 0.2060 | 0.3000 | 0.2285 | 68467.3 | [stdout.txt](raw/alpha-030__seed-5/stdout.txt), [stderr.txt](raw/alpha-030__seed-5/stderr.txt), [blockList.txt](raw/alpha-030__seed-5/blockList.txt), [static.json](raw/alpha-030__seed-5/static.json) | [diff](changes/alpha-030__seed-5.diff) |
| alpha-033__seed-1 | completed | 0.3202 | 0.3333 | 0.2748 | 88402.8 | [stdout.txt](raw/alpha-033__seed-1/stdout.txt), [stderr.txt](raw/alpha-033__seed-1/stderr.txt), [blockList.txt](raw/alpha-033__seed-1/blockList.txt), [static.json](raw/alpha-033__seed-1/static.json) | [diff](changes/alpha-033__seed-1.diff) |
| alpha-033__seed-2 | completed | 0.3360 | 0.3333 | 0.2865 | 111159.0 | [stdout.txt](raw/alpha-033__seed-2/stdout.txt), [stderr.txt](raw/alpha-033__seed-2/stderr.txt), [blockList.txt](raw/alpha-033__seed-2/blockList.txt), [static.json](raw/alpha-033__seed-2/static.json) | [diff](changes/alpha-033__seed-2.diff) |
| alpha-033__seed-3 | completed | 0.3440 | 0.3333 | 0.2708 | 111246.2 | [stdout.txt](raw/alpha-033__seed-3/stdout.txt), [stderr.txt](raw/alpha-033__seed-3/stderr.txt), [blockList.txt](raw/alpha-033__seed-3/blockList.txt), [static.json](raw/alpha-033__seed-3/static.json) | [diff](changes/alpha-033__seed-3.diff) |
| alpha-033__seed-4 | completed | 0.3133 | 0.3333 | 0.2744 | 126894.6 | [stdout.txt](raw/alpha-033__seed-4/stdout.txt), [stderr.txt](raw/alpha-033__seed-4/stderr.txt), [blockList.txt](raw/alpha-033__seed-4/blockList.txt), [static.json](raw/alpha-033__seed-4/static.json) | [diff](changes/alpha-033__seed-4.diff) |
| alpha-033__seed-5 | completed | 0.3253 | 0.3333 | 0.2696 | 87611.6 | [stdout.txt](raw/alpha-033__seed-5/stdout.txt), [stderr.txt](raw/alpha-033__seed-5/stderr.txt), [blockList.txt](raw/alpha-033__seed-5/blockList.txt), [static.json](raw/alpha-033__seed-5/static.json) | [diff](changes/alpha-033__seed-5.diff) |
| alpha-040__seed-1 | completed | 0.4953 | 0.4000 | 0.3683 | 83433.8 | [stdout.txt](raw/alpha-040__seed-1/stdout.txt), [stderr.txt](raw/alpha-040__seed-1/stderr.txt), [blockList.txt](raw/alpha-040__seed-1/blockList.txt), [static.json](raw/alpha-040__seed-1/static.json) | [diff](changes/alpha-040__seed-1.diff) |
| alpha-040__seed-2 | completed | 0.4420 | 0.4000 | 0.3091 | 138852.7 | [stdout.txt](raw/alpha-040__seed-2/stdout.txt), [stderr.txt](raw/alpha-040__seed-2/stderr.txt), [blockList.txt](raw/alpha-040__seed-2/blockList.txt), [static.json](raw/alpha-040__seed-2/static.json) | [diff](changes/alpha-040__seed-2.diff) |
| alpha-040__seed-3 | completed | 0.5083 | 0.4000 | 0.3339 | 149816.0 | [stdout.txt](raw/alpha-040__seed-3/stdout.txt), [stderr.txt](raw/alpha-040__seed-3/stderr.txt), [blockList.txt](raw/alpha-040__seed-3/blockList.txt), [static.json](raw/alpha-040__seed-3/static.json) | [diff](changes/alpha-040__seed-3.diff) |
| alpha-040__seed-4 | completed | 0.4947 | 0.4000 | 0.3347 | 144131.4 | [stdout.txt](raw/alpha-040__seed-4/stdout.txt), [stderr.txt](raw/alpha-040__seed-4/stderr.txt), [blockList.txt](raw/alpha-040__seed-4/blockList.txt), [static.json](raw/alpha-040__seed-4/static.json) | [diff](changes/alpha-040__seed-4.diff) |
| alpha-040__seed-5 | completed | 0.4633 | 0.4000 | 0.3285 | 114237.6 | [stdout.txt](raw/alpha-040__seed-5/stdout.txt), [stderr.txt](raw/alpha-040__seed-5/stderr.txt), [blockList.txt](raw/alpha-040__seed-5/blockList.txt), [static.json](raw/alpha-040__seed-5/static.json) | [diff](changes/alpha-040__seed-5.diff) |

## Reproduce

Rerun the approved plan:

```bash
uv run abc-harness run runs/20261121-233655-dc17ae/plan.json
```

Recalculate a run's metrics from its raw output without the harness:

```bash
python3 scripts/recompute_metric.py runs/20261121-233655-dc17ae/raw/<run_id> --nodes <NUM_OF_NODES>
```
