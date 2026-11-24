# SM1 自私挖矿：收益份额 vs 算力份额（SimBlock）

- Task: `20261124-111952-aba520`
- Status: **completed** (all planned simulation runs completed)
- Plan version: `c072e196bac79c636743a00c47939f3c608b4c0ef748adb47f299214f83ee461`
- Simulator: simblock at `8a1285aa37b832385b0be2ae6f804885a4a7031f`
- Execution image: `sha256:de796d89f939969c4e398e4ca53741a921ed24173b4dbce2208e2a5043e1b41f` (built as `abc-harness-sim:simblock-8a1285a`)
- Active runtime: 3237.7s; waiting for the researcher: 885.2s
- Researcher's request: 帮我使用simblock模拟自私挖矿，并且要做出图来让我直观感受攻击效果，图和代码我想要你都保存下来。

Question: 在 SimBlock 的比特币式网络中，实施经典 SM1 自私挖矿的攻击者，其主链区块份额（收益份额）随算力份额 α 如何变化？相对诚实挖矿的公平份额（=α），攻击在多大的 α 下开始获利、获利多少？

## Agent summary

The agent wrote this summary. Every number in it must match the Results table below,
which is computed from `results.json` and the raw output.

完成。计划 `c072e196…` 已执行：5 个配置 × 5 种子 = 25 次运行全部完成，另 5 次验证运行通过（α=1/3 均值 0.39184，闭式期望 0.384615，容差 0.03）。

**攻击效果**（攻击者=最后一个节点，α=1/N）：

| α | 主链份额±sd | 相对收益(份额/α) |
|---|---|---|
|0.10|0.0739±0.0028|0.739|
|0.20|0.1779±0.0052|0.890|
|0.25|0.2494±0.0042|0.998|
|1/3|0.3831±0.0059|1.149|
|0.50|0.9642±0.0173|1.928|

直观结论：算力低于约 1/4 时自私挖矿**反而少赚**（相对收益<1），超过约 1/4 才获利；模拟点几乎落在 γ=0.5 的 SM1 理论曲线上。孤块率随 α 从 8.6% 升到 42%，显示攻击浪费诚实算力。

**依据论文**：Grunspan–Pérez-Marco《On profitability of selfish mining》（SM1 规则、表观算力闭式式、无难度调整限制）；《Efficient MDP Analysis for Selfish-Mining》（收益度量与 γ 定义）。

**图与代码已保存**：
- 图：`task/figures/revenue-share-vs-alpha.{png,svg,py}`、`relative-revenue-vs-alpha.{png,svg,py}`
- 改动的模拟器代码：`task/workspace/edited/main/java/simblock/` 下 `node/Node.java`、`node/consensus/ProofOfWork.java`、`simulator/Main.java`

**限制**：SimBlock 无难度调整，份额是“表观算力”（调整后相对收益，非调整前绝对利润）；γ=0.5 为随机选链假设；α 与网络规模耦合；α=0.5 为边界点仅作定性展示；孤块率按 node0 视角统计。

## Planned versus completed runs

| Configuration | Planned | Completed | Not completed |
|---|---|---|---|
| sm1_alpha_010 | 5 | 5 | - |
| sm1_alpha_020 | 5 | 5 | - |
| sm1_alpha_025 | 5 | 5 | - |
| sm1_alpha_033 | 5 | 5 | - |
| sm1_alpha_050 | 5 | 5 | - |

## Results

Each value is the mean over completed runs, with the sample standard deviation and the number of runs. Built-in metric definitions are in `src/abc_harness/simulators/simblock.py`.

Custom metrics, defined by this plan and computed by the agent-written code (each run's `ABC_METRIC <name>=<value>` line in `raw/<run_id>/stdout.txt`):

- `attacker_revenue_share`: Number of blocks mined by the attacker node (nodeID = NUM_OF_NODES, the last node) on the highest-total-difficulty chain held by any node at the end of the run, genesis excluded and the attacker's still-private blocks included as if published at the end, divided by the total number of non-genesis blocks on that chain.
- `attacker_hash_share`: Attacker node's mining power divided by the sum of all nodes' mining power; equals 1/NUM_OF_NODES exactly because STDEV_OF_MINING_POWER = 0.
- `attacker_relative_revenue`: attacker_revenue_share divided by attacker_hash_share; 1.0 means the attacker earns exactly its fair share, values above 1.0 mean the attack earns more than honest mining.

| Configuration | attacker_revenue_share | attacker_hash_share | attacker_relative_revenue | orphan_rate | t90_ms |
|---|---|---|---|---|---|
| sm1_alpha_010 | 0.0739 ± 0.0028 (n=5) | 0.1000 ± 0.0000 (n=5) | 0.7388 ± 0.0283 (n=5) | 0.0864 ± 0.0031 (n=5) | 53575.6 ± 2692.2 (n=5) |
| sm1_alpha_020 | 0.1779 ± 0.0052 (n=5) | 0.2000 ± 0.0000 (n=5) | 0.8897 ± 0.0258 (n=5) | 0.1486 ± 0.0022 (n=5) | 106879.5 ± 3154.2 (n=5) |
| sm1_alpha_025 | 0.2494 ± 0.0042 (n=5) | 0.2500 ± 0.0000 (n=5) | 0.9975 ± 0.0168 (n=5) | 0.1799 ± 0.0022 (n=5) | 140749.2 ± 2727.8 (n=5) |
| sm1_alpha_033 | 0.3831 ± 0.0059 (n=5) | 0.3333 ± 0.0000 (n=5) | 1.1 ± 0.0176 (n=5) | 0.2348 ± 0.0026 (n=5) | 227024.3 ± 14133.6 (n=5) |
| sm1_alpha_050 | 0.9642 ± 0.0173 (n=5) | 0.5000 ± 0.0000 (n=5) | 1.9 ± 0.0347 (n=5) | 0.4234 ± 0.0464 (n=5) | 599829.1 ± 57547.4 (n=5) |

## Figures

The agent drew these from this task's results with the scripts linked below, run in the plot image with the results read-only. Check a script to see where each plotted value comes from.

![SM1 自私挖矿攻击者（SimBlock 最后一个节点）在主链上的区块份额随其算力份额 α 的变化。点为 5 个种子的均值，误差棒为样本标准差；虚线 y=α 是诚实挖矿的公平份额，实线为 Grunspan–Pérez-Marco 闭式表观算力 q'(α, γ=0.5)。α<0.25 时攻击者份额低于公平份额（攻击亏本），α=1/3 时约 0.383>1/3（攻击获利），α=0.5 为理论边界点（私链几乎从不公开，收敛慢、方差大，仅作定性展示）。](figures/revenue-share-vs-alpha.png)

**revenue-share-vs-alpha**: SM1 自私挖矿攻击者（SimBlock 最后一个节点）在主链上的区块份额随其算力份额 α 的变化。点为 5 个种子的均值，误差棒为样本标准差；虚线 y=α 是诚实挖矿的公平份额，实线为 Grunspan–Pérez-Marco 闭式表观算力 q'(α, γ=0.5)。α<0.25 时攻击者份额低于公平份额（攻击亏本），α=1/3 时约 0.383>1/3（攻击获利），α=0.5 为理论边界点（私链几乎从不公开，收敛慢、方差大，仅作定性展示）。 (script: [figures/revenue-share-vs-alpha.py](figures/revenue-share-vs-alpha.py) · [SVG](figures/revenue-share-vs-alpha.svg))

![SM1 攻击的相对收益 = 攻击者主链区块份额 ÷ 其算力份额 α（=1 表示与诚实挖矿打平）。点为 5 个种子均值，误差棒为样本标准差；水平虚线为打平线 y=1。α=0.1、0.2 时相对收益<1（攻击反而少赚，约 0.74、0.89），α=0.25 附近≈1（盈亏平衡），α=1/3 时≈1.15（多赚约 15%），α=0.5 边界点≈1.93（私链几乎不公开，仅作定性展示）。直观显示：算力低于约 1/4 时自私挖矿得不偿失，超过约 1/4 才开始获利。](figures/relative-revenue-vs-alpha.png)

**relative-revenue-vs-alpha**: SM1 攻击的相对收益 = 攻击者主链区块份额 ÷ 其算力份额 α（=1 表示与诚实挖矿打平）。点为 5 个种子均值，误差棒为样本标准差；水平虚线为打平线 y=1。α=0.1、0.2 时相对收益<1（攻击反而少赚，约 0.74、0.89），α=0.25 附近≈1（盈亏平衡），α=1/3 时≈1.15（多赚约 15%），α=0.5 边界点≈1.93（私链几乎不公开，仅作定性展示）。直观显示：算力低于约 1/4 时自私挖矿得不偿失，超过约 1/4 才开始获利。 (script: [figures/relative-revenue-vs-alpha.py](figures/relative-revenue-vs-alpha.py) · [SVG](figures/relative-revenue-vs-alpha.svg))


## Code changes and validation

The agent changed `main/java/simblock/node/Node.java`, `main/java/simblock/node/consensus/ProofOfWork.java`, `main/java/simblock/simulator/Main.java`. Full diff against the pinned revision: [changes/edits.diff](changes/edits.diff). Export the source with `uv run abc-harness export runs/20261124-111952-aba520`.

Validation check: α=1/3（N=3，STDEV=0）、γ=0.5（随机选链编辑）时，SM1 攻击者的表观算力有闭式解：Grunspan–Pérez-Marco《On profitability of selfish mining》Prop 4.9 给出 q'=[q(1-q)^2(4q+γ(1-2q))-q^3]/[1-q(1+q(2-q))]，代入 q=1/3、γ=0.5 得 q'=5/13≈0.384615。检查 5 个种子的 attacker_revenue_share 均值是否落在 ±0.03 内（10000 块下种子噪声约 0.005–0.01；诚实份额 1/3≈0.3333 在此容差之外，可区分实现错误）。

Mean attacker_revenue_share over 5 of 5 validation runs: 0.3918; required 0.384615 ± 0.03: **passed**. Runs and raw output: [validation.json](validation.json).

The agent ran 12 sandbox commands to build and test its code ([sandbox/](sandbox/)); their output is not a result. Its test files are in [workspace/scratch/](workspace/scratch/).

## Citations

- **SM1 策略实现：领先 1 块时发布私块竞赛、领先 2 块时发布全部私链（论文 §2 规则 1–2）**: [On profitability of selfish mining](https://doi.org/10.48550/arxiv.1805.08281) (2018, arXiv (Cornell University)): "If the advance of the selfish miner is $1$ block and the honest miners discover a block then the selfish miner broadcasts immediately the block he has mined secretly." (quote found in papers/1805.08281.txt line 26)
- **attacker_revenue_share 指标定义（表观算力 q'）及验证期望值 q'(α=1/3, γ=0.5)=5/13≈0.384615（Prop 4.9 公式 q'=[q(1-q)^2(4q+γ(1-2q))-q^3]/[1-q(1+q(2-q))]）**: [On profitability of selfish mining](https://doi.org/10.48550/arxiv.1805.08281) (2018, arXiv (Cornell University)): "We compute the proportion $q^{\prime}$ of blocks mined by the selfish miner in the official blockchain. This represents the apparent hashrate of the selfish miner." (quote found in papers/1805.08281.txt line 205)
- **限制声明：SimBlock 无难度调整，份额指标对应难度调整后的相对收益，而非调整前的绝对收益**: [On profitability of selfish mining](https://doi.org/10.48550/arxiv.1805.08281) (2018, arXiv (Cornell University)): "We discover a remarkable property of the bitcoin network: no strategy is more profitable than the honest strategy before a difficulty adjustment." (quote found in abstract)
- **收益度量取攻击者主链区块数 / 主链总区块数**: [Efficient MDP Analysis for Selfish-Mining in Blockchains](papers/local-efficient-mdp-analysis-for-selfish-minin.pdf) (n.d., venue unknown): "We assume the objective function is the ratio between the number of blocks of the rational miner and the total number of blocks of the entire network." (quote found in papers/2007.05614.txt line 207)
- **γ 的定义；用等高度随机选链把 γ 固定为 0.5 的建模假设（该论文实验亦取 γ=0.5）**: [Efficient MDP Analysis for Selfish-Mining in Blockchains](papers/local-efficient-mdp-analysis-for-selfish-minin.pdf) (n.d., venue unknown): "In case of a tie between the rational miner’s chain and some other chain, we assume the rational miner’s block is received first by a fraction $\gamma\in[0,1]$ of the network." (quote found in papers/2007.05614.txt line 208)

3 searches found 16 papers, all listed in `literature.json`; full texts and viewed figures in `papers/`.

## Simulation runs

| Run | Status | attacker_revenue_share | attacker_hash_share | attacker_relative_revenue | orphan_rate | t90_ms | Raw output | Changes |
|---|---|---|---|---|---|---|---|---|
| sm1_alpha_010__seed-1 | completed | 0.0730 | 0.1000 | 0.7300 | 0.0838 | 53027.1 | [stdout.txt](raw/sm1_alpha_010__seed-1/stdout.txt), [stderr.txt](raw/sm1_alpha_010__seed-1/stderr.txt), [blockList.txt](raw/sm1_alpha_010__seed-1/blockList.txt), [static.json](raw/sm1_alpha_010__seed-1/static.json) | [diff](changes/sm1_alpha_010__seed-1.diff) |
| sm1_alpha_010__seed-2 | completed | 0.0779 | 0.1000 | 0.7790 | 0.0876 | 54172.5 | [stdout.txt](raw/sm1_alpha_010__seed-2/stdout.txt), [stderr.txt](raw/sm1_alpha_010__seed-2/stderr.txt), [blockList.txt](raw/sm1_alpha_010__seed-2/blockList.txt), [static.json](raw/sm1_alpha_010__seed-2/static.json) | [diff](changes/sm1_alpha_010__seed-2.diff) |
| sm1_alpha_010__seed-3 | completed | 0.0718 | 0.1000 | 0.7180 | 0.0873 | 54157.7 | [stdout.txt](raw/sm1_alpha_010__seed-3/stdout.txt), [stderr.txt](raw/sm1_alpha_010__seed-3/stderr.txt), [blockList.txt](raw/sm1_alpha_010__seed-3/blockList.txt), [static.json](raw/sm1_alpha_010__seed-3/static.json) | [diff](changes/sm1_alpha_010__seed-3.diff) |
| sm1_alpha_010__seed-4 | completed | 0.0711 | 0.1000 | 0.7110 | 0.0827 | 49532.2 | [stdout.txt](raw/sm1_alpha_010__seed-4/stdout.txt), [stderr.txt](raw/sm1_alpha_010__seed-4/stderr.txt), [blockList.txt](raw/sm1_alpha_010__seed-4/blockList.txt), [static.json](raw/sm1_alpha_010__seed-4/static.json) | [diff](changes/sm1_alpha_010__seed-4.diff) |
| sm1_alpha_010__seed-5 | completed | 0.0756 | 0.1000 | 0.7560 | 0.0904 | 56988.3 | [stdout.txt](raw/sm1_alpha_010__seed-5/stdout.txt), [stderr.txt](raw/sm1_alpha_010__seed-5/stderr.txt), [blockList.txt](raw/sm1_alpha_010__seed-5/blockList.txt), [static.json](raw/sm1_alpha_010__seed-5/static.json) | [diff](changes/sm1_alpha_010__seed-5.diff) |
| sm1_alpha_020__seed-1 | completed | 0.1820 | 0.2000 | 0.9100 | 0.1503 | 108283.1 | [stdout.txt](raw/sm1_alpha_020__seed-1/stdout.txt), [stderr.txt](raw/sm1_alpha_020__seed-1/stderr.txt), [blockList.txt](raw/sm1_alpha_020__seed-1/blockList.txt), [static.json](raw/sm1_alpha_020__seed-1/static.json) | [diff](changes/sm1_alpha_020__seed-1.diff) |
| sm1_alpha_020__seed-2 | completed | 0.1759 | 0.2000 | 0.8795 | 0.1468 | 103056.0 | [stdout.txt](raw/sm1_alpha_020__seed-2/stdout.txt), [stderr.txt](raw/sm1_alpha_020__seed-2/stderr.txt), [blockList.txt](raw/sm1_alpha_020__seed-2/blockList.txt), [static.json](raw/sm1_alpha_020__seed-2/static.json) | [diff](changes/sm1_alpha_020__seed-2.diff) |
| sm1_alpha_020__seed-3 | completed | 0.1713 | 0.2000 | 0.8565 | 0.1481 | 105377.9 | [stdout.txt](raw/sm1_alpha_020__seed-3/stdout.txt), [stderr.txt](raw/sm1_alpha_020__seed-3/stderr.txt), [blockList.txt](raw/sm1_alpha_020__seed-3/blockList.txt), [static.json](raw/sm1_alpha_020__seed-3/static.json) | [diff](changes/sm1_alpha_020__seed-3.diff) |
| sm1_alpha_020__seed-4 | completed | 0.1763 | 0.2000 | 0.8815 | 0.1464 | 106265.2 | [stdout.txt](raw/sm1_alpha_020__seed-4/stdout.txt), [stderr.txt](raw/sm1_alpha_020__seed-4/stderr.txt), [blockList.txt](raw/sm1_alpha_020__seed-4/blockList.txt), [static.json](raw/sm1_alpha_020__seed-4/static.json) | [diff](changes/sm1_alpha_020__seed-4.diff) |
| sm1_alpha_020__seed-5 | completed | 0.1842 | 0.2000 | 0.9210 | 0.1515 | 111415.4 | [stdout.txt](raw/sm1_alpha_020__seed-5/stdout.txt), [stderr.txt](raw/sm1_alpha_020__seed-5/stderr.txt), [blockList.txt](raw/sm1_alpha_020__seed-5/blockList.txt), [static.json](raw/sm1_alpha_020__seed-5/static.json) | [diff](changes/sm1_alpha_020__seed-5.diff) |
| sm1_alpha_025__seed-1 | completed | 0.2526 | 0.2500 | 1.0 | 0.1803 | 143049.0 | [stdout.txt](raw/sm1_alpha_025__seed-1/stdout.txt), [stderr.txt](raw/sm1_alpha_025__seed-1/stderr.txt), [blockList.txt](raw/sm1_alpha_025__seed-1/blockList.txt), [static.json](raw/sm1_alpha_025__seed-1/static.json) | [diff](changes/sm1_alpha_025__seed-1.diff) |
| sm1_alpha_025__seed-2 | completed | 0.2503 | 0.2500 | 1.0 | 0.1835 | 143612.0 | [stdout.txt](raw/sm1_alpha_025__seed-2/stdout.txt), [stderr.txt](raw/sm1_alpha_025__seed-2/stderr.txt), [blockList.txt](raw/sm1_alpha_025__seed-2/blockList.txt), [static.json](raw/sm1_alpha_025__seed-2/static.json) | [diff](changes/sm1_alpha_025__seed-2.diff) |
| sm1_alpha_025__seed-3 | completed | 0.2451 | 0.2500 | 0.9804 | 0.1781 | 137200.8 | [stdout.txt](raw/sm1_alpha_025__seed-3/stdout.txt), [stderr.txt](raw/sm1_alpha_025__seed-3/stderr.txt), [blockList.txt](raw/sm1_alpha_025__seed-3/blockList.txt), [static.json](raw/sm1_alpha_025__seed-3/static.json) | [diff](changes/sm1_alpha_025__seed-3.diff) |
| sm1_alpha_025__seed-4 | completed | 0.2540 | 0.2500 | 1.0 | 0.1793 | 141033.7 | [stdout.txt](raw/sm1_alpha_025__seed-4/stdout.txt), [stderr.txt](raw/sm1_alpha_025__seed-4/stderr.txt), [blockList.txt](raw/sm1_alpha_025__seed-4/blockList.txt), [static.json](raw/sm1_alpha_025__seed-4/static.json) | [diff](changes/sm1_alpha_025__seed-4.diff) |
| sm1_alpha_025__seed-5 | completed | 0.2449 | 0.2500 | 0.9796 | 0.1782 | 138850.3 | [stdout.txt](raw/sm1_alpha_025__seed-5/stdout.txt), [stderr.txt](raw/sm1_alpha_025__seed-5/stderr.txt), [blockList.txt](raw/sm1_alpha_025__seed-5/blockList.txt), [static.json](raw/sm1_alpha_025__seed-5/static.json) | [diff](changes/sm1_alpha_025__seed-5.diff) |
| sm1_alpha_033__seed-1 | completed | 0.3746 | 0.3333 | 1.1 | 0.2322 | 217981.5 | [stdout.txt](raw/sm1_alpha_033__seed-1/stdout.txt), [stderr.txt](raw/sm1_alpha_033__seed-1/stderr.txt), [blockList.txt](raw/sm1_alpha_033__seed-1/blockList.txt), [static.json](raw/sm1_alpha_033__seed-1/static.json) | [diff](changes/sm1_alpha_033__seed-1.diff) |
| sm1_alpha_033__seed-2 | completed | 0.3824 | 0.3333 | 1.1 | 0.2332 | 220481.7 | [stdout.txt](raw/sm1_alpha_033__seed-2/stdout.txt), [stderr.txt](raw/sm1_alpha_033__seed-2/stderr.txt), [blockList.txt](raw/sm1_alpha_033__seed-2/blockList.txt), [static.json](raw/sm1_alpha_033__seed-2/static.json) | [diff](changes/sm1_alpha_033__seed-2.diff) |
| sm1_alpha_033__seed-3 | completed | 0.3900 | 0.3333 | 1.2 | 0.2388 | 251062.2 | [stdout.txt](raw/sm1_alpha_033__seed-3/stdout.txt), [stderr.txt](raw/sm1_alpha_033__seed-3/stderr.txt), [blockList.txt](raw/sm1_alpha_033__seed-3/blockList.txt), [static.json](raw/sm1_alpha_033__seed-3/static.json) | [diff](changes/sm1_alpha_033__seed-3.diff) |
| sm1_alpha_033__seed-4 | completed | 0.3817 | 0.3333 | 1.1 | 0.2339 | 228316.7 | [stdout.txt](raw/sm1_alpha_033__seed-4/stdout.txt), [stderr.txt](raw/sm1_alpha_033__seed-4/stderr.txt), [blockList.txt](raw/sm1_alpha_033__seed-4/blockList.txt), [static.json](raw/sm1_alpha_033__seed-4/static.json) | [diff](changes/sm1_alpha_033__seed-4.diff) |
| sm1_alpha_033__seed-5 | completed | 0.3870 | 0.3333 | 1.2 | 0.2358 | 217279.5 | [stdout.txt](raw/sm1_alpha_033__seed-5/stdout.txt), [stderr.txt](raw/sm1_alpha_033__seed-5/stderr.txt), [blockList.txt](raw/sm1_alpha_033__seed-5/blockList.txt), [static.json](raw/sm1_alpha_033__seed-5/static.json) | [diff](changes/sm1_alpha_033__seed-5.diff) |
| sm1_alpha_050__seed-1 | completed | 0.9865 | 0.5000 | 2.0 | 0.4039 | 635291.1 | [stdout.txt](raw/sm1_alpha_050__seed-1/stdout.txt), [stderr.txt](raw/sm1_alpha_050__seed-1/stderr.txt), [blockList.txt](raw/sm1_alpha_050__seed-1/blockList.txt), [static.json](raw/sm1_alpha_050__seed-1/static.json) | [diff](changes/sm1_alpha_050__seed-1.diff) |
| sm1_alpha_050__seed-2 | completed | 0.9656 | 0.5000 | 1.9 | 0.4838 | 658917.0 | [stdout.txt](raw/sm1_alpha_050__seed-2/stdout.txt), [stderr.txt](raw/sm1_alpha_050__seed-2/stderr.txt), [blockList.txt](raw/sm1_alpha_050__seed-2/blockList.txt), [static.json](raw/sm1_alpha_050__seed-2/static.json) | [diff](changes/sm1_alpha_050__seed-2.diff) |
| sm1_alpha_050__seed-3 | completed | 0.9645 | 0.5000 | 1.9 | 0.4140 | 623068.7 | [stdout.txt](raw/sm1_alpha_050__seed-3/stdout.txt), [stderr.txt](raw/sm1_alpha_050__seed-3/stderr.txt), [blockList.txt](raw/sm1_alpha_050__seed-3/blockList.txt), [static.json](raw/sm1_alpha_050__seed-3/static.json) | [diff](changes/sm1_alpha_050__seed-3.diff) |
| sm1_alpha_050__seed-4 | completed | 0.9667 | 0.5000 | 1.9 | 0.4525 | 563524.3 | [stdout.txt](raw/sm1_alpha_050__seed-4/stdout.txt), [stderr.txt](raw/sm1_alpha_050__seed-4/stderr.txt), [blockList.txt](raw/sm1_alpha_050__seed-4/blockList.txt), [static.json](raw/sm1_alpha_050__seed-4/static.json) | [diff](changes/sm1_alpha_050__seed-4.diff) |
| sm1_alpha_050__seed-5 | completed | 0.9378 | 0.5000 | 1.9 | 0.3630 | 518344.4 | [stdout.txt](raw/sm1_alpha_050__seed-5/stdout.txt), [stderr.txt](raw/sm1_alpha_050__seed-5/stderr.txt), [blockList.txt](raw/sm1_alpha_050__seed-5/blockList.txt), [static.json](raw/sm1_alpha_050__seed-5/static.json) | [diff](changes/sm1_alpha_050__seed-5.diff) |

## Reproduce

Rerun the approved plan:

```bash
uv run abc-harness run runs/20261124-111952-aba520/plan.json
```

Recalculate a run's metrics from its raw output without the harness:

```bash
python3 scripts/recompute_metric.py runs/20261124-111952-aba520/raw/<run_id> --nodes <NUM_OF_NODES>
```
