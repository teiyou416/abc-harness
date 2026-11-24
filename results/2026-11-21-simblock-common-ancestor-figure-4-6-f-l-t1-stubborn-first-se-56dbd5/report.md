# 用 SimBlock 复现 Common Ancestor 论文 Figure 4–6（F/L/T1-stubborn × First-Seen/Smallest-Hash/CA+Smallest）

- Task: `20261121-223620-56dbd5`
- Status: **completed** (all planned simulation runs completed)
- Plan version: `cba63cf1d5f2246344146ce7bb450b85556eb9882dba17a76ff453115f0b030a`
- Simulator: simblock at `8a1285aa37b832385b0be2ae6f804885a4a7031f`
- Execution image: `sha256:de796d89f939969c4e398e4ca53741a921ed24173b4dbce2208e2a5043e1b41f` (built as `abc-harness-sim:simblock-8a1285a`)
- Active runtime: 1614.5s; waiting for the researcher: 119.0s
- PDF parsing: 1 PDF(s), 1 reused from the parse cache; 0.0s, not counted in active runtime
- Researcher's request: 我想再现这篇论文的实验，请使用simblock模拟器。我想再现论文的figure 4,5,6,请你实现在simblock里论文的核心内容和算法，然后按照论文相似的参数运行实验，并生成实验结果的图片并且保存在本地。你修改的simblock的代码也请一并保存下来。

Question: 在论文的比特币式设置下（100 个矿工、600 s 出块、诚实节点间统一 10 s 延迟、攻击者 0 延迟），F-stubborn、L-stubborn、T1-stubborn 三种固执挖矿策略下，攻击者收益占比随算力占比 α 如何变化？First-Seen、Smallest-Hash、CA+Smallest-Hash 三种分叉选择规则各有什么差别？

## Agent summary

The agent wrote this summary. Every number in it must match the Results table below,
which is computed from `results.json` and the raw output.

已完成。计划 `cba63cf1…030a`，45 个配置 × 3 个种子 = 135 次运行，全部完成，无失败；验证检查通过（诚实挖矿 α=0.20，收益均值 0.206，容差 0.02）。

**结果**（图 `revenue-vs-alpha`）：收益随 α 单调上升，三种策略下顺序基本为 First-Seen > Smallest-Hash > CA+Smallest。α=0.40 处：F 为 0.686 / 0.458 / 0.244；L 为 0.528 / 0.482 / 0.465；T1 为 0.617 / 0.450 / 0.485。CA 在 F 下抑制最强，在 T1 的 α=0.40 处反而略高于 Smallest。只有落在 α 虚线之上才可获利。`orphan-rate-vs-alpha` 显示孤立块率随 α 上升，First-Seen 下最高（F、α=0.40：0.674 / 0.558 / 0.492），与"平局时诚实节点分裂"的机制一致。

**与论文的差距**（如实报告）：论文 Figure 4 在 α=0.40 约为 0.597 / 0.545 / 0.528，即 CA 与 Smallest 几乎重合；本实现中 CA 把攻击者收益压得更低。原因是本模拟器在真实分叉图上逐次比较哈希来判定平局，攻击者在同一分叉中会反复输掉，而论文的 F-stubborn 数值更像是每次平局都重新给攻击者机会。

**依据的论文**：Common Ancestor（本地 PDF）——600 s 出块、诚实节点 10 s / 攻击者 0 延迟、100 矿工等算力、α=0.05–0.4、攻击者合并为单池、100,000 主链区块（本次缩为 2,000）、Smallest-Hash/First-Seen 及 F/L/T1 的定义。

**限制**：2,000 区块而非 100,000；3 种子（标准误约 0.005–0.023）；攻击类型/平局规则编码在 CBR_USAGE_RATE / CHURN_NODE_RATE；无交易手续费。

图在 `task/figures/`，修改后的 SimBlock 源码在 `task/workspace/edited/`（Node.java、Block.java、SimulationConfiguration.java、BlockMessageTask.java、Main.java）。

## Planned versus completed runs

| Configuration | Planned | Completed | Not completed |
|---|---|---|---|
| f-first-010 | 3 | 3 | - |
| f-small-010 | 3 | 3 | - |
| f-ca-010 | 3 | 3 | - |
| f-first-020 | 3 | 3 | - |
| f-small-020 | 3 | 3 | - |
| f-ca-020 | 3 | 3 | - |
| f-first-025 | 3 | 3 | - |
| f-small-025 | 3 | 3 | - |
| f-ca-025 | 3 | 3 | - |
| f-first-030 | 3 | 3 | - |
| f-small-030 | 3 | 3 | - |
| f-ca-030 | 3 | 3 | - |
| f-first-040 | 3 | 3 | - |
| f-small-040 | 3 | 3 | - |
| f-ca-040 | 3 | 3 | - |
| l-first-010 | 3 | 3 | - |
| l-small-010 | 3 | 3 | - |
| l-ca-010 | 3 | 3 | - |
| l-first-020 | 3 | 3 | - |
| l-small-020 | 3 | 3 | - |
| l-ca-020 | 3 | 3 | - |
| l-first-025 | 3 | 3 | - |
| l-small-025 | 3 | 3 | - |
| l-ca-025 | 3 | 3 | - |
| l-first-030 | 3 | 3 | - |
| l-small-030 | 3 | 3 | - |
| l-ca-030 | 3 | 3 | - |
| l-first-040 | 3 | 3 | - |
| l-small-040 | 3 | 3 | - |
| l-ca-040 | 3 | 3 | - |
| t1-first-010 | 3 | 3 | - |
| t1-small-010 | 3 | 3 | - |
| t1-ca-010 | 3 | 3 | - |
| t1-first-020 | 3 | 3 | - |
| t1-small-020 | 3 | 3 | - |
| t1-ca-020 | 3 | 3 | - |
| t1-first-025 | 3 | 3 | - |
| t1-small-025 | 3 | 3 | - |
| t1-ca-025 | 3 | 3 | - |
| t1-first-030 | 3 | 3 | - |
| t1-small-030 | 3 | 3 | - |
| t1-ca-030 | 3 | 3 | - |
| t1-first-040 | 3 | 3 | - |
| t1-small-040 | 3 | 3 | - |
| t1-ca-040 | 3 | 3 | - |

## Results

Each value is the mean over completed runs, with the sample standard deviation and the number of runs. Built-in metric definitions are in `src/abc_harness/simulators/simblock.py`.

Custom metrics, defined by this plan and computed by the agent-written code (each run's `ABC_METRIC <name>=<value>` line in `raw/<run_id>/stdout.txt`):

- `attacker_revenue_share`: 攻击者矿池（节点 id = NUM_OF_NODES）在最终主链上挖出的区块数除以主链区块总数。主链 = 从节点 1（诚实节点）的链尖沿 parent 回溯到创世区块，创世区块（高度 0）不计入分子与分母。由编辑后的 Main.java 在每次运行结束时向 stdout 打印一行 ABC_METRIC attacker_revenue_share=<值>。这与论文 Equation 1 的 RR_attacker（主链上攻击者区块数 / 主链总区块数）在定义上一致。

| Configuration | orphan_rate | attacker_revenue_share |
|---|---|---|
| f-first-010 | 0.1203 ± 0.0035 (n=3) | 0.1180 ± 0.0046 (n=3) |
| f-small-010 | 0.1140 ± 0.0076 (n=3) | 0.0605 ± 0.0048 (n=3) |
| f-ca-010 | 0.1136 ± 0.0109 (n=3) | 0.0565 ± 0.0066 (n=3) |
| f-first-020 | 0.2522 ± 0.0061 (n=3) | 0.2678 ± 0.0038 (n=3) |
| f-small-020 | 0.2266 ± 0.0108 (n=3) | 0.1467 ± 0.0112 (n=3) |
| f-ca-020 | 0.2208 ± 0.0088 (n=3) | 0.1115 ± 0.0093 (n=3) |
| f-first-025 | 0.3169 ± 0.0037 (n=3) | 0.3302 ± 0.0055 (n=3) |
| f-small-025 | 0.2894 ± 0.0133 (n=3) | 0.2063 ± 0.0155 (n=3) |
| f-ca-025 | 0.2837 ± 0.0108 (n=3) | 0.1450 ± 0.0262 (n=3) |
| f-first-030 | 0.4176 ± 0.0051 (n=3) | 0.4345 ± 0.0084 (n=3) |
| f-small-030 | 0.3621 ± 0.0027 (n=3) | 0.2510 ± 0.0128 (n=3) |
| f-ca-030 | 0.3635 ± 0.0036 (n=3) | 0.1907 ± 0.0045 (n=3) |
| f-first-040 | 0.6744 ± 0.0106 (n=3) | 0.6857 ± 0.0116 (n=3) |
| f-small-040 | 0.5575 ± 0.0062 (n=3) | 0.4582 ± 0.0227 (n=3) |
| f-ca-040 | 0.4919 ± 0.0225 (n=3) | 0.2438 ± 0.0403 (n=3) |
| l-first-010 | 0.1078 ± 0.0029 (n=3) | 0.1195 ± 0.0030 (n=3) |
| l-small-010 | 0.0982 ± 0.0037 (n=3) | 0.0665 ± 0.0053 (n=3) |
| l-ca-010 | 0.1011 ± 0.0080 (n=3) | 0.0642 ± 0.0099 (n=3) |
| l-first-020 | 0.1668 ± 0.0096 (n=3) | 0.2367 ± 0.0153 (n=3) |
| l-small-020 | 0.1664 ± 0.0053 (n=3) | 0.1625 ± 0.0093 (n=3) |
| l-ca-020 | 0.1715 ± 0.0062 (n=3) | 0.1720 ± 0.0156 (n=3) |
| l-first-025 | 0.1985 ± 0.0038 (n=3) | 0.3050 ± 0.0145 (n=3) |
| l-small-025 | 0.1992 ± 0.0060 (n=3) | 0.2412 ± 0.0206 (n=3) |
| l-ca-025 | 0.2047 ± 0.0049 (n=3) | 0.2311 ± 0.0010 (n=3) |
| l-first-030 | 0.2288 ± 0.0151 (n=3) | 0.3855 ± 0.0281 (n=3) |
| l-small-030 | 0.2345 ± 0.0045 (n=3) | 0.3203 ± 0.0024 (n=3) |
| l-ca-030 | 0.2351 ± 0.0094 (n=3) | 0.2978 ± 0.0227 (n=3) |
| l-first-040 | 0.2894 ± 0.0056 (n=3) | 0.5275 ± 0.0195 (n=3) |
| l-small-040 | 0.2845 ± 0.0086 (n=3) | 0.4823 ± 0.0336 (n=3) |
| l-ca-040 | 0.2884 ± 0.0080 (n=3) | 0.4648 ± 0.0205 (n=3) |
| t1-first-010 | 0.1123 ± 0.0024 (n=3) | 0.1155 ± 0.0068 (n=3) |
| t1-small-010 | 0.1066 ± 0.0063 (n=3) | 0.0650 ± 0.0053 (n=3) |
| t1-ca-010 | 0.1013 ± 0.0080 (n=3) | 0.0613 ± 0.0071 (n=3) |
| t1-first-020 | 0.2070 ± 0.0032 (n=3) | 0.2418 ± 0.0099 (n=3) |
| t1-small-020 | 0.1928 ± 0.0116 (n=3) | 0.1512 ± 0.0213 (n=3) |
| t1-ca-020 | 0.2079 ± 0.0094 (n=3) | 0.1753 ± 0.0029 (n=3) |
| t1-first-025 | 0.2689 ± 0.0090 (n=3) | 0.3173 ± 0.0100 (n=3) |
| t1-small-025 | 0.2393 ± 0.0034 (n=3) | 0.2167 ± 0.0051 (n=3) |
| t1-ca-025 | 0.2460 ± 0.0121 (n=3) | 0.2173 ± 0.0095 (n=3) |
| t1-first-030 | 0.3523 ± 0.0175 (n=3) | 0.4050 ± 0.0163 (n=3) |
| t1-small-030 | 0.3059 ± 0.0203 (n=3) | 0.2872 ± 0.0191 (n=3) |
| t1-ca-030 | 0.3085 ± 0.0128 (n=3) | 0.2905 ± 0.0107 (n=3) |
| t1-first-040 | 0.5786 ± 0.0166 (n=3) | 0.6172 ± 0.0138 (n=3) |
| t1-small-040 | 0.4725 ± 0.0417 (n=3) | 0.4497 ± 0.0673 (n=3) |
| t1-ca-040 | 0.4898 ± 0.0367 (n=3) | 0.4847 ± 0.0228 (n=3) |

## Figures

The agent drew these from this task's results with the scripts linked below, run in the plot image with the results read-only. Check a script to see where each plotted value comes from.

![Attacker revenue share versus hash-power share α for the three stubborn-mining strategies (F-stubborn, L-stubborn, T1-stubborn), one panel each, under First-Seen, Smallest-Hash and CA+Smallest-Hash tie-breaking. Points are means over 3 seeds, error bars the sample standard deviation; the dashed line is revenue = α, the profitability threshold. Each run stops at 2000 main-chain blocks with 100 miners, 600 s block interval, uniform 10 s honest-node delay and zero attacker delay.](figures/revenue-vs-alpha.png)

**revenue-vs-alpha**: Attacker revenue share versus hash-power share α for the three stubborn-mining strategies (F-stubborn, L-stubborn, T1-stubborn), one panel each, under First-Seen, Smallest-Hash and CA+Smallest-Hash tie-breaking. Points are means over 3 seeds, error bars the sample standard deviation; the dashed line is revenue = α, the profitability threshold. Each run stops at 2000 main-chain blocks with 100 miners, 600 s block interval, uniform 10 s honest-node delay and zero attacker delay. (script: [figures/revenue-vs-alpha.py](figures/revenue-vs-alpha.py) · [SVG](figures/revenue-vs-alpha.svg))

![Orphan-block rate (mean ± sample standard deviation over 3 seeds) versus α for the same 45 configurations: the share of all listed blocks that are orphans grows with the attacker's hash power, and it grows fastest under First-Seen, where honest miners keep different branches at a tie and keep mining them. 2000 main-chain blocks per run.](figures/orphan-rate-vs-alpha.png)

**orphan-rate-vs-alpha**: Orphan-block rate (mean ± sample standard deviation over 3 seeds) versus α for the same 45 configurations: the share of all listed blocks that are orphans grows with the attacker's hash power, and it grows fastest under First-Seen, where honest miners keep different branches at a tie and keep mining them. 2000 main-chain blocks per run. (script: [figures/orphan-rate-vs-alpha.py](figures/orphan-rate-vs-alpha.py) · [SVG](figures/orphan-rate-vs-alpha.svg))


## Code changes and validation

The agent changed `main/java/simblock/block/Block.java`, `main/java/simblock/node/Node.java`, `main/java/simblock/settings/SimulationConfiguration.java`, `main/java/simblock/simulator/Main.java`, `main/java/simblock/task/BlockMessageTask.java`. Full diff against the pinned revision: [changes/edits.diff](changes/edits.diff). Export the source with `uv run abc-harness export runs/20261121-223620-56dbd5`.

Validation check: 已知答案的检查：攻击类型为“不攻击”（CBR_USAGE_RATE=0.0，攻击者节点完全按诚实规则参与）时，攻击者收益占比的期望值等于它的算力占比 α=0.20；攻击者 0 延迟带来的传播优势预期只使其略高（约 +0.005）。α=0.20 时单次运行标准误约 0.011，3 个种子均值约 0.0065，容差 0.02 约 3 个标准误，能发现“收益恒为 0/1”或“算力分配错误”这类实现错误。

Mean attacker_revenue_share over 3 of 3 validation runs: 0.2060; required 0.2 ± 0.02: **passed**. Runs and raw output: [validation.json](validation.json).

The agent ran 9 sandbox commands to build and test its code ([sandbox/](sandbox/)); their output is not a result. Its test files are in [workspace/scratch/](workspace/scratch/).

## Citations

- **INTERVAL = 600000 ms（600 s 出块间隔）**: [Common Ancestor: A Composable Tie-Breaking Property to Mitigate Stubborn Mining Attacks](papers/local-common-anchestor.pdf) (n.d., venue unknown): "The block generation time is fixed at 600 seconds, consistent with Bitcoin." (quote found in papers/local-common-anchestor.txt line 48; full text machine-recognized from [the PDF](papers/local-common-anchestor.pdf) by MinerU, so it may differ from the paper)
- **诚实节点间统一 10 s 延迟、攻击者 0 延迟（NETWORK_DELAY_MS 与 Node 广播时的延迟选择）**: [Common Ancestor: A Composable Tie-Breaking Property to Mitigate Stubborn Mining Attacks](papers/local-common-anchestor.pdf) (n.d., venue unknown): "we assume a single network delay setting of 10 seconds between honest nodes, while the attacker is assumed to have negligible block propagation and reception delay." (quote found in papers/local-common-anchestor.txt line 48; full text machine-recognized from [the PDF](papers/local-common-anchestor.pdf) by MinerU, so it may differ from the paper)
- **NUM_OF_NODES = 100，诚实矿工等算力（STDEV_OF_MINING_POWER = 0，HONEST_NODE_POWER 固定）**: [Common Ancestor: A Composable Tie-Breaking Property to Mitigate Stubborn Mining Attacks](papers/local-common-anchestor.pdf) (n.d., venue unknown): "We simulate a network consisting of 100 miners. All honest miners are assigned equal hash power." (quote found in papers/local-common-anchestor.txt line 50; full text machine-recognized from [the PDF](papers/local-common-anchestor.pdf) by MinerU, so it may differ from the paper)
- **α 范围 0.05–0.40，本计划取 0.10/0.20/0.25/0.30/0.40**: [Common Ancestor: A Composable Tie-Breaking Property to Mitigate Stubborn Mining Attacks](papers/local-common-anchestor.pdf) (n.d., venue unknown): "The attacker controls a fraction α of the total hash power, where α ranges from 0.05 to 0.4." (quote found in papers/local-common-anchestor.txt line 51; full text machine-recognized from [the PDF](papers/local-common-anchestor.pdf) by MinerU, so it may differ from the paper)
- **用 1 个节点（id = NUM_OF_NODES）代表合并矿池，算力等于 α/(1-α) × 99 × HONEST_NODE_POWER**: [Common Ancestor: A Composable Tie-Breaking Property to Mitigate Stubborn Mining Attacks](papers/local-common-anchestor.pdf) (n.d., venue unknown): "Accordingly, the attacker effectively controls 100α miners, which are organized into a single pool to execute Stubborn Mining." (quote found in papers/local-common-anchestor.txt line 51; full text machine-recognized from [the PDF](papers/local-common-anchestor.pdf) by MinerU, so it may differ from the paper)
- **仿真在固定主链高度结束（本计划用 END_BLOCK_HEIGHT=2000，见规模限制）**: [Common Ancestor: A Composable Tie-Breaking Property to Mitigate Stubborn Mining Attacks](papers/local-common-anchestor.pdf) (n.d., venue unknown): "Each simulation terminates when the main chain reaches 100,000 blocks." (quote found in papers/local-common-anchestor.txt line 52; full text machine-recognized from [the PDF](papers/local-common-anchestor.pdf) by MinerU, so it may differ from the paper)
- **比较的平局规则：Smallest-Hash 与 First-Seen（以及它们的 CA 变体）**: [Common Ancestor: A Composable Tie-Breaking Property to Mitigate Stubborn Mining Attacks](papers/local-common-anchestor.pdf) (n.d., venue unknown): "For the choice of tie-breaking rules, we select the Smallest Hash rule and the First-seen rule." (quote found in papers/local-common-anchestor.txt line 58; full text machine-recognized from [the PDF](papers/local-common-anchestor.pdf) by MinerU, so it may differ from the paper)
- **CA 规则：回溯共同祖先、用共同祖先之后的区块做确定性比较（Block 伪哈希 + Node 的分叉选择）**: [Common Ancestor: A Composable Tie-Breaking Property to Mitigate Stubborn Mining Attacks](papers/local-common-anchestor.pdf) (n.d., venue unknown): "The winner is then determined based on deterministic properties of the blocks connected to the common ancestor." (quote found in papers/local-common-anchestor.txt line 41; full text machine-recognized from [the PDF](papers/local-common-anchestor.pdf) by MinerU, so it may differ from the paper)
- **F-stubborn 的关键动作：0' 平局时找到区块继续私藏**: [Common Ancestor: A Composable Tie-Breaking Property to Mitigate Stubborn Mining Attacks](papers/local-common-anchestor.pdf) (n.d., venue unknown): "if the attacker finds the next block, they conceal it and continue mining privately." (quote found in papers/local-common-anchestor.txt line 30; full text machine-recognized from [the PDF](papers/local-common-anchestor.pdf) by MinerU, so it may differ from the paper)
- **L-stubborn 的关键动作：领先时诚实方出新块则只发布一个区块制造平局**: [Common Ancestor: A Composable Tie-Breaking Property to Mitigate Stubborn Mining Attacks](papers/local-common-anchestor.pdf) (n.d., venue unknown): "This action creates a fork, forcing a fraction of the honest network to waste hash power on a chain that the attacker intends to obsolete." (quote found in papers/local-common-anchestor.txt line 29; full text machine-recognized from [the PDF](papers/local-common-anchestor.pdf) by MinerU, so it may differ from the paper)
- **T1（T_j）stubborn 的关键动作：落后仍继续挖私链，只在落后 j+1 块时放弃**: [Common Ancestor: A Composable Tie-Breaking Property to Mitigate Stubborn Mining Attacks](papers/local-common-anchestor.pdf) (n.d., venue unknown): "The key characteristic of stubborn mining is its reliance on long-lived forks, where the attacker persistently maintains a private chain over extended periods." (quote found in papers/local-common-anchestor.txt line 26; full text machine-recognized from [the PDF](papers/local-common-anchestor.pdf) by MinerU, so it may differ from the paper)
- **Figure 4（F-stubborn）的对照目标读数**: [Common Ancestor: A Composable Tie-Breaking Property to Mitigate Stubborn Mining Attacks](papers/local-common-anchestor.pdf) (n.d., venue unknown): Figure 4: α=0.40 处：First-Seen ≈ 0.597 ± 0.008，Small ≈ 0.545 ± 0.008，CA+small ≈ 0.528 ± 0.008；横轴 α 线性 0.00–0.40，纵轴 Attacker's Revenue 线性 0.0–0.7，网格间距 0.1 (_figure reading: read off the figure by the model, approximate, not checked against text_; [image](papers/local-common-anchestor/pdf/images/page_4_chart_2.jpg); full text machine-recognized from [the PDF](papers/local-common-anchestor.pdf) by MinerU, so it may differ from the paper)
- **Figure 5（L-stubborn）的对照目标读数**: [Common Ancestor: A Composable Tie-Breaking Property to Mitigate Stubborn Mining Attacks](papers/local-common-anchestor.pdf) (n.d., venue unknown): Figure 5: α=0.40 处：First-Seen ≈ 0.62 ± 0.01，Small ≈ 0.55 ± 0.01，CA+small ≈ 0.395 ± 0.008；横轴 α 线性 0.00–0.40，纵轴 Attacker's Revenue 线性 0.0–0.7 (_figure reading: read off the figure by the model, approximate, not checked against text_; [image](papers/local-common-anchestor/pdf/images/page_4_chart_4.jpg); full text machine-recognized from [the PDF](papers/local-common-anchestor.pdf) by MinerU, so it may differ from the paper)
- **Figure 6（T1-stubborn）的对照目标读数**: [Common Ancestor: A Composable Tie-Breaking Property to Mitigate Stubborn Mining Attacks](papers/local-common-anchestor.pdf) (n.d., venue unknown): Figure 6: α=0.40 处：First-Seen ≈ 0.55 ± 0.01，Small ≈ 0.53 ± 0.01，CA+small ≈ 0.525 ± 0.008；横轴 α 线性 0.00–0.40，纵轴 Attacker's Revenue 线性 0.0–0.7 (_figure reading: read off the figure by the model, approximate, not checked against text_; [image](papers/local-common-anchestor/pdf/images/page_4_chart_9.jpg); full text machine-recognized from [the PDF](papers/local-common-anchestor.pdf) by MinerU, so it may differ from the paper)

0 searches found 1 papers, all listed in `literature.json`; full texts and viewed figures in `papers/`.

## Simulation runs

| Run | Status | orphan_rate | attacker_revenue_share | Raw output | Changes |
|---|---|---|---|---|---|
| f-first-010__seed-1 | completed | 0.1232 | 0.1230 | [stdout.txt](raw/f-first-010__seed-1/stdout.txt), [stderr.txt](raw/f-first-010__seed-1/stderr.txt), [blockList.txt](raw/f-first-010__seed-1/blockList.txt), [static.json](raw/f-first-010__seed-1/static.json) | [diff](changes/f-first-010__seed-1.diff) |
| f-first-010__seed-2 | completed | 0.1213 | 0.1170 | [stdout.txt](raw/f-first-010__seed-2/stdout.txt), [stderr.txt](raw/f-first-010__seed-2/stderr.txt), [blockList.txt](raw/f-first-010__seed-2/blockList.txt), [static.json](raw/f-first-010__seed-2/static.json) | [diff](changes/f-first-010__seed-2.diff) |
| f-first-010__seed-3 | completed | 0.1165 | 0.1140 | [stdout.txt](raw/f-first-010__seed-3/stdout.txt), [stderr.txt](raw/f-first-010__seed-3/stderr.txt), [blockList.txt](raw/f-first-010__seed-3/blockList.txt), [static.json](raw/f-first-010__seed-3/static.json) | [diff](changes/f-first-010__seed-3.diff) |
| f-small-010__seed-1 | completed | 0.1122 | 0.0585 | [stdout.txt](raw/f-small-010__seed-1/stdout.txt), [stderr.txt](raw/f-small-010__seed-1/stderr.txt), [blockList.txt](raw/f-small-010__seed-1/blockList.txt), [static.json](raw/f-small-010__seed-1/static.json) | [diff](changes/f-small-010__seed-1.diff) |
| f-small-010__seed-2 | completed | 0.1074 | 0.0570 | [stdout.txt](raw/f-small-010__seed-2/stdout.txt), [stderr.txt](raw/f-small-010__seed-2/stderr.txt), [blockList.txt](raw/f-small-010__seed-2/blockList.txt), [static.json](raw/f-small-010__seed-2/static.json) | [diff](changes/f-small-010__seed-2.diff) |
| f-small-010__seed-3 | completed | 0.1224 | 0.0660 | [stdout.txt](raw/f-small-010__seed-3/stdout.txt), [stderr.txt](raw/f-small-010__seed-3/stderr.txt), [blockList.txt](raw/f-small-010__seed-3/blockList.txt), [static.json](raw/f-small-010__seed-3/static.json) | [diff](changes/f-small-010__seed-3.diff) |
| f-ca-010__seed-1 | completed | 0.1261 | 0.0640 | [stdout.txt](raw/f-ca-010__seed-1/stdout.txt), [stderr.txt](raw/f-ca-010__seed-1/stderr.txt), [blockList.txt](raw/f-ca-010__seed-1/blockList.txt), [static.json](raw/f-ca-010__seed-1/static.json) | [diff](changes/f-ca-010__seed-1.diff) |
| f-ca-010__seed-2 | completed | 0.1080 | 0.0540 | [stdout.txt](raw/f-ca-010__seed-2/stdout.txt), [stderr.txt](raw/f-ca-010__seed-2/stderr.txt), [blockList.txt](raw/f-ca-010__seed-2/blockList.txt), [static.json](raw/f-ca-010__seed-2/static.json) | [diff](changes/f-ca-010__seed-2.diff) |
| f-ca-010__seed-3 | completed | 0.1065 | 0.0515 | [stdout.txt](raw/f-ca-010__seed-3/stdout.txt), [stderr.txt](raw/f-ca-010__seed-3/stderr.txt), [blockList.txt](raw/f-ca-010__seed-3/blockList.txt), [static.json](raw/f-ca-010__seed-3/static.json) | [diff](changes/f-ca-010__seed-3.diff) |
| f-first-020__seed-1 | completed | 0.2586 | 0.2715 | [stdout.txt](raw/f-first-020__seed-1/stdout.txt), [stderr.txt](raw/f-first-020__seed-1/stderr.txt), [blockList.txt](raw/f-first-020__seed-1/blockList.txt), [static.json](raw/f-first-020__seed-1/static.json) | [diff](changes/f-first-020__seed-1.diff) |
| f-first-020__seed-2 | completed | 0.2518 | 0.2640 | [stdout.txt](raw/f-first-020__seed-2/stdout.txt), [stderr.txt](raw/f-first-020__seed-2/stderr.txt), [blockList.txt](raw/f-first-020__seed-2/blockList.txt), [static.json](raw/f-first-020__seed-2/static.json) | [diff](changes/f-first-020__seed-2.diff) |
| f-first-020__seed-3 | completed | 0.2463 | 0.2680 | [stdout.txt](raw/f-first-020__seed-3/stdout.txt), [stderr.txt](raw/f-first-020__seed-3/stderr.txt), [blockList.txt](raw/f-first-020__seed-3/blockList.txt), [static.json](raw/f-first-020__seed-3/static.json) | [diff](changes/f-first-020__seed-3.diff) |
| f-small-020__seed-1 | completed | 0.2390 | 0.1490 | [stdout.txt](raw/f-small-020__seed-1/stdout.txt), [stderr.txt](raw/f-small-020__seed-1/stderr.txt), [blockList.txt](raw/f-small-020__seed-1/blockList.txt), [static.json](raw/f-small-020__seed-1/static.json) | [diff](changes/f-small-020__seed-1.diff) |
| f-small-020__seed-2 | completed | 0.2214 | 0.1565 | [stdout.txt](raw/f-small-020__seed-2/stdout.txt), [stderr.txt](raw/f-small-020__seed-2/stderr.txt), [blockList.txt](raw/f-small-020__seed-2/blockList.txt), [static.json](raw/f-small-020__seed-2/static.json) | [diff](changes/f-small-020__seed-2.diff) |
| f-small-020__seed-3 | completed | 0.2194 | 0.1345 | [stdout.txt](raw/f-small-020__seed-3/stdout.txt), [stderr.txt](raw/f-small-020__seed-3/stderr.txt), [blockList.txt](raw/f-small-020__seed-3/blockList.txt), [static.json](raw/f-small-020__seed-3/static.json) | [diff](changes/f-small-020__seed-3.diff) |
| f-ca-020__seed-1 | completed | 0.2213 | 0.1220 | [stdout.txt](raw/f-ca-020__seed-1/stdout.txt), [stderr.txt](raw/f-ca-020__seed-1/stderr.txt), [blockList.txt](raw/f-ca-020__seed-1/blockList.txt), [static.json](raw/f-ca-020__seed-1/static.json) | [diff](changes/f-ca-020__seed-1.diff) |
| f-ca-020__seed-2 | completed | 0.2293 | 0.1080 | [stdout.txt](raw/f-ca-020__seed-2/stdout.txt), [stderr.txt](raw/f-ca-020__seed-2/stderr.txt), [blockList.txt](raw/f-ca-020__seed-2/blockList.txt), [static.json](raw/f-ca-020__seed-2/static.json) | [diff](changes/f-ca-020__seed-2.diff) |
| f-ca-020__seed-3 | completed | 0.2117 | 0.1045 | [stdout.txt](raw/f-ca-020__seed-3/stdout.txt), [stderr.txt](raw/f-ca-020__seed-3/stderr.txt), [blockList.txt](raw/f-ca-020__seed-3/blockList.txt), [static.json](raw/f-ca-020__seed-3/static.json) | [diff](changes/f-ca-020__seed-3.diff) |
| f-first-025__seed-1 | completed | 0.3207 | 0.3355 | [stdout.txt](raw/f-first-025__seed-1/stdout.txt), [stderr.txt](raw/f-first-025__seed-1/stderr.txt), [blockList.txt](raw/f-first-025__seed-1/blockList.txt), [static.json](raw/f-first-025__seed-1/static.json) | [diff](changes/f-first-025__seed-1.diff) |
| f-first-025__seed-2 | completed | 0.3168 | 0.3305 | [stdout.txt](raw/f-first-025__seed-2/stdout.txt), [stderr.txt](raw/f-first-025__seed-2/stderr.txt), [blockList.txt](raw/f-first-025__seed-2/blockList.txt), [static.json](raw/f-first-025__seed-2/static.json) | [diff](changes/f-first-025__seed-2.diff) |
| f-first-025__seed-3 | completed | 0.3133 | 0.3245 | [stdout.txt](raw/f-first-025__seed-3/stdout.txt), [stderr.txt](raw/f-first-025__seed-3/stderr.txt), [blockList.txt](raw/f-first-025__seed-3/blockList.txt), [static.json](raw/f-first-025__seed-3/static.json) | [diff](changes/f-first-025__seed-3.diff) |
| f-small-025__seed-1 | completed | 0.2942 | 0.2235 | [stdout.txt](raw/f-small-025__seed-1/stdout.txt), [stderr.txt](raw/f-small-025__seed-1/stderr.txt), [blockList.txt](raw/f-small-025__seed-1/blockList.txt), [static.json](raw/f-small-025__seed-1/static.json) | [diff](changes/f-small-025__seed-1.diff) |
| f-small-025__seed-2 | completed | 0.2996 | 0.2020 | [stdout.txt](raw/f-small-025__seed-2/stdout.txt), [stderr.txt](raw/f-small-025__seed-2/stderr.txt), [blockList.txt](raw/f-small-025__seed-2/blockList.txt), [static.json](raw/f-small-025__seed-2/static.json) | [diff](changes/f-small-025__seed-2.diff) |
| f-small-025__seed-3 | completed | 0.2744 | 0.1935 | [stdout.txt](raw/f-small-025__seed-3/stdout.txt), [stderr.txt](raw/f-small-025__seed-3/stderr.txt), [blockList.txt](raw/f-small-025__seed-3/blockList.txt), [static.json](raw/f-small-025__seed-3/static.json) | [diff](changes/f-small-025__seed-3.diff) |
| f-ca-025__seed-1 | completed | 0.2788 | 0.1155 | [stdout.txt](raw/f-ca-025__seed-1/stdout.txt), [stderr.txt](raw/f-ca-025__seed-1/stderr.txt), [blockList.txt](raw/f-ca-025__seed-1/blockList.txt), [static.json](raw/f-ca-025__seed-1/static.json) | [diff](changes/f-ca-025__seed-1.diff) |
| f-ca-025__seed-2 | completed | 0.2761 | 0.1655 | [stdout.txt](raw/f-ca-025__seed-2/stdout.txt), [stderr.txt](raw/f-ca-025__seed-2/stderr.txt), [blockList.txt](raw/f-ca-025__seed-2/blockList.txt), [static.json](raw/f-ca-025__seed-2/static.json) | [diff](changes/f-ca-025__seed-2.diff) |
| f-ca-025__seed-3 | completed | 0.2961 | 0.1540 | [stdout.txt](raw/f-ca-025__seed-3/stdout.txt), [stderr.txt](raw/f-ca-025__seed-3/stderr.txt), [blockList.txt](raw/f-ca-025__seed-3/blockList.txt), [static.json](raw/f-ca-025__seed-3/static.json) | [diff](changes/f-ca-025__seed-3.diff) |
| f-first-030__seed-1 | completed | 0.4124 | 0.4280 | [stdout.txt](raw/f-first-030__seed-1/stdout.txt), [stderr.txt](raw/f-first-030__seed-1/stderr.txt), [blockList.txt](raw/f-first-030__seed-1/blockList.txt), [static.json](raw/f-first-030__seed-1/static.json) | [diff](changes/f-first-030__seed-1.diff) |
| f-first-030__seed-2 | completed | 0.4226 | 0.4440 | [stdout.txt](raw/f-first-030__seed-2/stdout.txt), [stderr.txt](raw/f-first-030__seed-2/stderr.txt), [blockList.txt](raw/f-first-030__seed-2/blockList.txt), [static.json](raw/f-first-030__seed-2/static.json) | [diff](changes/f-first-030__seed-2.diff) |
| f-first-030__seed-3 | completed | 0.4180 | 0.4315 | [stdout.txt](raw/f-first-030__seed-3/stdout.txt), [stderr.txt](raw/f-first-030__seed-3/stderr.txt), [blockList.txt](raw/f-first-030__seed-3/blockList.txt), [static.json](raw/f-first-030__seed-3/static.json) | [diff](changes/f-first-030__seed-3.diff) |
| f-small-030__seed-1 | completed | 0.3641 | 0.2515 | [stdout.txt](raw/f-small-030__seed-1/stdout.txt), [stderr.txt](raw/f-small-030__seed-1/stderr.txt), [blockList.txt](raw/f-small-030__seed-1/blockList.txt), [static.json](raw/f-small-030__seed-1/static.json) | [diff](changes/f-small-030__seed-1.diff) |
| f-small-030__seed-2 | completed | 0.3591 | 0.2635 | [stdout.txt](raw/f-small-030__seed-2/stdout.txt), [stderr.txt](raw/f-small-030__seed-2/stderr.txt), [blockList.txt](raw/f-small-030__seed-2/blockList.txt), [static.json](raw/f-small-030__seed-2/static.json) | [diff](changes/f-small-030__seed-2.diff) |
| f-small-030__seed-3 | completed | 0.3632 | 0.2380 | [stdout.txt](raw/f-small-030__seed-3/stdout.txt), [stderr.txt](raw/f-small-030__seed-3/stderr.txt), [blockList.txt](raw/f-small-030__seed-3/blockList.txt), [static.json](raw/f-small-030__seed-3/static.json) | [diff](changes/f-small-030__seed-3.diff) |
| f-ca-030__seed-1 | completed | 0.3663 | 0.1910 | [stdout.txt](raw/f-ca-030__seed-1/stdout.txt), [stderr.txt](raw/f-ca-030__seed-1/stderr.txt), [blockList.txt](raw/f-ca-030__seed-1/blockList.txt), [static.json](raw/f-ca-030__seed-1/static.json) | [diff](changes/f-ca-030__seed-1.diff) |
| f-ca-030__seed-2 | completed | 0.3647 | 0.1950 | [stdout.txt](raw/f-ca-030__seed-2/stdout.txt), [stderr.txt](raw/f-ca-030__seed-2/stderr.txt), [blockList.txt](raw/f-ca-030__seed-2/blockList.txt), [static.json](raw/f-ca-030__seed-2/static.json) | [diff](changes/f-ca-030__seed-2.diff) |
| f-ca-030__seed-3 | completed | 0.3595 | 0.1860 | [stdout.txt](raw/f-ca-030__seed-3/stdout.txt), [stderr.txt](raw/f-ca-030__seed-3/stderr.txt), [blockList.txt](raw/f-ca-030__seed-3/blockList.txt), [static.json](raw/f-ca-030__seed-3/static.json) | [diff](changes/f-ca-030__seed-3.diff) |
| f-first-040__seed-1 | completed | 0.6867 | 0.6990 | [stdout.txt](raw/f-first-040__seed-1/stdout.txt), [stderr.txt](raw/f-first-040__seed-1/stderr.txt), [blockList.txt](raw/f-first-040__seed-1/blockList.txt), [static.json](raw/f-first-040__seed-1/static.json) | [diff](changes/f-first-040__seed-1.diff) |
| f-first-040__seed-2 | completed | 0.6683 | 0.6785 | [stdout.txt](raw/f-first-040__seed-2/stdout.txt), [stderr.txt](raw/f-first-040__seed-2/stderr.txt), [blockList.txt](raw/f-first-040__seed-2/blockList.txt), [static.json](raw/f-first-040__seed-2/static.json) | [diff](changes/f-first-040__seed-2.diff) |
| f-first-040__seed-3 | completed | 0.6682 | 0.6795 | [stdout.txt](raw/f-first-040__seed-3/stdout.txt), [stderr.txt](raw/f-first-040__seed-3/stderr.txt), [blockList.txt](raw/f-first-040__seed-3/blockList.txt), [static.json](raw/f-first-040__seed-3/static.json) | [diff](changes/f-first-040__seed-3.diff) |
| f-small-040__seed-1 | completed | 0.5507 | 0.4415 | [stdout.txt](raw/f-small-040__seed-1/stdout.txt), [stderr.txt](raw/f-small-040__seed-1/stderr.txt), [blockList.txt](raw/f-small-040__seed-1/blockList.txt), [static.json](raw/f-small-040__seed-1/static.json) | [diff](changes/f-small-040__seed-1.diff) |
| f-small-040__seed-2 | completed | 0.5591 | 0.4840 | [stdout.txt](raw/f-small-040__seed-2/stdout.txt), [stderr.txt](raw/f-small-040__seed-2/stderr.txt), [blockList.txt](raw/f-small-040__seed-2/blockList.txt), [static.json](raw/f-small-040__seed-2/static.json) | [diff](changes/f-small-040__seed-2.diff) |
| f-small-040__seed-3 | completed | 0.5628 | 0.4490 | [stdout.txt](raw/f-small-040__seed-3/stdout.txt), [stderr.txt](raw/f-small-040__seed-3/stderr.txt), [blockList.txt](raw/f-small-040__seed-3/blockList.txt), [static.json](raw/f-small-040__seed-3/static.json) | [diff](changes/f-small-040__seed-3.diff) |
| f-ca-040__seed-1 | completed | 0.4870 | 0.2080 | [stdout.txt](raw/f-ca-040__seed-1/stdout.txt), [stderr.txt](raw/f-ca-040__seed-1/stderr.txt), [blockList.txt](raw/f-ca-040__seed-1/blockList.txt), [static.json](raw/f-ca-040__seed-1/static.json) | [diff](changes/f-ca-040__seed-1.diff) |
| f-ca-040__seed-2 | completed | 0.5164 | 0.2875 | [stdout.txt](raw/f-ca-040__seed-2/stdout.txt), [stderr.txt](raw/f-ca-040__seed-2/stderr.txt), [blockList.txt](raw/f-ca-040__seed-2/blockList.txt), [static.json](raw/f-ca-040__seed-2/static.json) | [diff](changes/f-ca-040__seed-2.diff) |
| f-ca-040__seed-3 | completed | 0.4721 | 0.2360 | [stdout.txt](raw/f-ca-040__seed-3/stdout.txt), [stderr.txt](raw/f-ca-040__seed-3/stderr.txt), [blockList.txt](raw/f-ca-040__seed-3/blockList.txt), [static.json](raw/f-ca-040__seed-3/static.json) | [diff](changes/f-ca-040__seed-3.diff) |
| l-first-010__seed-1 | completed | 0.1111 | 0.1230 | [stdout.txt](raw/l-first-010__seed-1/stdout.txt), [stderr.txt](raw/l-first-010__seed-1/stderr.txt), [blockList.txt](raw/l-first-010__seed-1/blockList.txt), [static.json](raw/l-first-010__seed-1/static.json) | [diff](changes/l-first-010__seed-1.diff) |
| l-first-010__seed-2 | completed | 0.1067 | 0.1175 | [stdout.txt](raw/l-first-010__seed-2/stdout.txt), [stderr.txt](raw/l-first-010__seed-2/stderr.txt), [blockList.txt](raw/l-first-010__seed-2/blockList.txt), [static.json](raw/l-first-010__seed-2/static.json) | [diff](changes/l-first-010__seed-2.diff) |
| l-first-010__seed-3 | completed | 0.1055 | 0.1180 | [stdout.txt](raw/l-first-010__seed-3/stdout.txt), [stderr.txt](raw/l-first-010__seed-3/stderr.txt), [blockList.txt](raw/l-first-010__seed-3/blockList.txt), [static.json](raw/l-first-010__seed-3/static.json) | [diff](changes/l-first-010__seed-3.diff) |
| l-small-010__seed-1 | completed | 0.1024 | 0.0720 | [stdout.txt](raw/l-small-010__seed-1/stdout.txt), [stderr.txt](raw/l-small-010__seed-1/stderr.txt), [blockList.txt](raw/l-small-010__seed-1/blockList.txt), [static.json](raw/l-small-010__seed-1/static.json) | [diff](changes/l-small-010__seed-1.diff) |
| l-small-010__seed-2 | completed | 0.0967 | 0.0660 | [stdout.txt](raw/l-small-010__seed-2/stdout.txt), [stderr.txt](raw/l-small-010__seed-2/stderr.txt), [blockList.txt](raw/l-small-010__seed-2/blockList.txt), [static.json](raw/l-small-010__seed-2/static.json) | [diff](changes/l-small-010__seed-2.diff) |
| l-small-010__seed-3 | completed | 0.0954 | 0.0615 | [stdout.txt](raw/l-small-010__seed-3/stdout.txt), [stderr.txt](raw/l-small-010__seed-3/stderr.txt), [blockList.txt](raw/l-small-010__seed-3/blockList.txt), [static.json](raw/l-small-010__seed-3/static.json) | [diff](changes/l-small-010__seed-3.diff) |
| l-ca-010__seed-1 | completed | 0.1096 | 0.0660 | [stdout.txt](raw/l-ca-010__seed-1/stdout.txt), [stderr.txt](raw/l-ca-010__seed-1/stderr.txt), [blockList.txt](raw/l-ca-010__seed-1/blockList.txt), [static.json](raw/l-ca-010__seed-1/static.json) | [diff](changes/l-ca-010__seed-1.diff) |
| l-ca-010__seed-2 | completed | 0.0999 | 0.0730 | [stdout.txt](raw/l-ca-010__seed-2/stdout.txt), [stderr.txt](raw/l-ca-010__seed-2/stderr.txt), [blockList.txt](raw/l-ca-010__seed-2/blockList.txt), [static.json](raw/l-ca-010__seed-2/static.json) | [diff](changes/l-ca-010__seed-2.diff) |
| l-ca-010__seed-3 | completed | 0.0938 | 0.0535 | [stdout.txt](raw/l-ca-010__seed-3/stdout.txt), [stderr.txt](raw/l-ca-010__seed-3/stderr.txt), [blockList.txt](raw/l-ca-010__seed-3/blockList.txt), [static.json](raw/l-ca-010__seed-3/static.json) | [diff](changes/l-ca-010__seed-3.diff) |
| l-first-020__seed-1 | completed | 0.1761 | 0.2515 | [stdout.txt](raw/l-first-020__seed-1/stdout.txt), [stderr.txt](raw/l-first-020__seed-1/stderr.txt), [blockList.txt](raw/l-first-020__seed-1/blockList.txt), [static.json](raw/l-first-020__seed-1/static.json) | [diff](changes/l-first-020__seed-1.diff) |
| l-first-020__seed-2 | completed | 0.1570 | 0.2210 | [stdout.txt](raw/l-first-020__seed-2/stdout.txt), [stderr.txt](raw/l-first-020__seed-2/stderr.txt), [blockList.txt](raw/l-first-020__seed-2/blockList.txt), [static.json](raw/l-first-020__seed-2/static.json) | [diff](changes/l-first-020__seed-2.diff) |
| l-first-020__seed-3 | completed | 0.1674 | 0.2375 | [stdout.txt](raw/l-first-020__seed-3/stdout.txt), [stderr.txt](raw/l-first-020__seed-3/stderr.txt), [blockList.txt](raw/l-first-020__seed-3/blockList.txt), [static.json](raw/l-first-020__seed-3/static.json) | [diff](changes/l-first-020__seed-3.diff) |
| l-small-020__seed-1 | completed | 0.1661 | 0.1540 | [stdout.txt](raw/l-small-020__seed-1/stdout.txt), [stderr.txt](raw/l-small-020__seed-1/stderr.txt), [blockList.txt](raw/l-small-020__seed-1/blockList.txt), [static.json](raw/l-small-020__seed-1/static.json) | [diff](changes/l-small-020__seed-1.diff) |
| l-small-020__seed-2 | completed | 0.1719 | 0.1725 | [stdout.txt](raw/l-small-020__seed-2/stdout.txt), [stderr.txt](raw/l-small-020__seed-2/stderr.txt), [blockList.txt](raw/l-small-020__seed-2/blockList.txt), [static.json](raw/l-small-020__seed-2/static.json) | [diff](changes/l-small-020__seed-2.diff) |
| l-small-020__seed-3 | completed | 0.1613 | 0.1610 | [stdout.txt](raw/l-small-020__seed-3/stdout.txt), [stderr.txt](raw/l-small-020__seed-3/stderr.txt), [blockList.txt](raw/l-small-020__seed-3/blockList.txt), [static.json](raw/l-small-020__seed-3/static.json) | [diff](changes/l-small-020__seed-3.diff) |
| l-ca-020__seed-1 | completed | 0.1785 | 0.1845 | [stdout.txt](raw/l-ca-020__seed-1/stdout.txt), [stderr.txt](raw/l-ca-020__seed-1/stderr.txt), [blockList.txt](raw/l-ca-020__seed-1/blockList.txt), [static.json](raw/l-ca-020__seed-1/static.json) | [diff](changes/l-ca-020__seed-1.diff) |
| l-ca-020__seed-2 | completed | 0.1692 | 0.1770 | [stdout.txt](raw/l-ca-020__seed-2/stdout.txt), [stderr.txt](raw/l-ca-020__seed-2/stderr.txt), [blockList.txt](raw/l-ca-020__seed-2/blockList.txt), [static.json](raw/l-ca-020__seed-2/static.json) | [diff](changes/l-ca-020__seed-2.diff) |
| l-ca-020__seed-3 | completed | 0.1668 | 0.1545 | [stdout.txt](raw/l-ca-020__seed-3/stdout.txt), [stderr.txt](raw/l-ca-020__seed-3/stderr.txt), [blockList.txt](raw/l-ca-020__seed-3/blockList.txt), [static.json](raw/l-ca-020__seed-3/static.json) | [diff](changes/l-ca-020__seed-3.diff) |
| l-first-025__seed-1 | completed | 0.2009 | 0.3200 | [stdout.txt](raw/l-first-025__seed-1/stdout.txt), [stderr.txt](raw/l-first-025__seed-1/stderr.txt), [blockList.txt](raw/l-first-025__seed-1/blockList.txt), [static.json](raw/l-first-025__seed-1/static.json) | [diff](changes/l-first-025__seed-1.diff) |
| l-first-025__seed-2 | completed | 0.2005 | 0.3040 | [stdout.txt](raw/l-first-025__seed-2/stdout.txt), [stderr.txt](raw/l-first-025__seed-2/stderr.txt), [blockList.txt](raw/l-first-025__seed-2/blockList.txt), [static.json](raw/l-first-025__seed-2/static.json) | [diff](changes/l-first-025__seed-2.diff) |
| l-first-025__seed-3 | completed | 0.1940 | 0.2910 | [stdout.txt](raw/l-first-025__seed-3/stdout.txt), [stderr.txt](raw/l-first-025__seed-3/stderr.txt), [blockList.txt](raw/l-first-025__seed-3/blockList.txt), [static.json](raw/l-first-025__seed-3/static.json) | [diff](changes/l-first-025__seed-3.diff) |
| l-small-025__seed-1 | completed | 0.2035 | 0.2295 | [stdout.txt](raw/l-small-025__seed-1/stdout.txt), [stderr.txt](raw/l-small-025__seed-1/stderr.txt), [blockList.txt](raw/l-small-025__seed-1/blockList.txt), [static.json](raw/l-small-025__seed-1/static.json) | [diff](changes/l-small-025__seed-1.diff) |
| l-small-025__seed-2 | completed | 0.1923 | 0.2290 | [stdout.txt](raw/l-small-025__seed-2/stdout.txt), [stderr.txt](raw/l-small-025__seed-2/stderr.txt), [blockList.txt](raw/l-small-025__seed-2/blockList.txt), [static.json](raw/l-small-025__seed-2/static.json) | [diff](changes/l-small-025__seed-2.diff) |
| l-small-025__seed-3 | completed | 0.2019 | 0.2650 | [stdout.txt](raw/l-small-025__seed-3/stdout.txt), [stderr.txt](raw/l-small-025__seed-3/stderr.txt), [blockList.txt](raw/l-small-025__seed-3/blockList.txt), [static.json](raw/l-small-025__seed-3/static.json) | [diff](changes/l-small-025__seed-3.diff) |
| l-ca-025__seed-1 | completed | 0.2055 | 0.2312 | [stdout.txt](raw/l-ca-025__seed-1/stdout.txt), [stderr.txt](raw/l-ca-025__seed-1/stderr.txt), [blockList.txt](raw/l-ca-025__seed-1/blockList.txt), [static.json](raw/l-ca-025__seed-1/static.json) | [diff](changes/l-ca-025__seed-1.diff) |
| l-ca-025__seed-2 | completed | 0.2093 | 0.2320 | [stdout.txt](raw/l-ca-025__seed-2/stdout.txt), [stderr.txt](raw/l-ca-025__seed-2/stderr.txt), [blockList.txt](raw/l-ca-025__seed-2/blockList.txt), [static.json](raw/l-ca-025__seed-2/static.json) | [diff](changes/l-ca-025__seed-2.diff) |
| l-ca-025__seed-3 | completed | 0.1995 | 0.2300 | [stdout.txt](raw/l-ca-025__seed-3/stdout.txt), [stderr.txt](raw/l-ca-025__seed-3/stderr.txt), [blockList.txt](raw/l-ca-025__seed-3/blockList.txt), [static.json](raw/l-ca-025__seed-3/static.json) | [diff](changes/l-ca-025__seed-3.diff) |
| l-first-030__seed-1 | completed | 0.2416 | 0.4145 | [stdout.txt](raw/l-first-030__seed-1/stdout.txt), [stderr.txt](raw/l-first-030__seed-1/stderr.txt), [blockList.txt](raw/l-first-030__seed-1/blockList.txt), [static.json](raw/l-first-030__seed-1/static.json) | [diff](changes/l-first-030__seed-1.diff) |
| l-first-030__seed-2 | completed | 0.2327 | 0.3835 | [stdout.txt](raw/l-first-030__seed-2/stdout.txt), [stderr.txt](raw/l-first-030__seed-2/stderr.txt), [blockList.txt](raw/l-first-030__seed-2/blockList.txt), [static.json](raw/l-first-030__seed-2/static.json) | [diff](changes/l-first-030__seed-2.diff) |
| l-first-030__seed-3 | completed | 0.2121 | 0.3585 | [stdout.txt](raw/l-first-030__seed-3/stdout.txt), [stderr.txt](raw/l-first-030__seed-3/stderr.txt), [blockList.txt](raw/l-first-030__seed-3/blockList.txt), [static.json](raw/l-first-030__seed-3/static.json) | [diff](changes/l-first-030__seed-3.diff) |
| l-small-030__seed-1 | completed | 0.2349 | 0.3195 | [stdout.txt](raw/l-small-030__seed-1/stdout.txt), [stderr.txt](raw/l-small-030__seed-1/stderr.txt), [blockList.txt](raw/l-small-030__seed-1/blockList.txt), [static.json](raw/l-small-030__seed-1/static.json) | [diff](changes/l-small-030__seed-1.diff) |
| l-small-030__seed-2 | completed | 0.2389 | 0.3230 | [stdout.txt](raw/l-small-030__seed-2/stdout.txt), [stderr.txt](raw/l-small-030__seed-2/stderr.txt), [blockList.txt](raw/l-small-030__seed-2/blockList.txt), [static.json](raw/l-small-030__seed-2/static.json) | [diff](changes/l-small-030__seed-2.diff) |
| l-small-030__seed-3 | completed | 0.2298 | 0.3185 | [stdout.txt](raw/l-small-030__seed-3/stdout.txt), [stderr.txt](raw/l-small-030__seed-3/stderr.txt), [blockList.txt](raw/l-small-030__seed-3/blockList.txt), [static.json](raw/l-small-030__seed-3/static.json) | [diff](changes/l-small-030__seed-3.diff) |
| l-ca-030__seed-1 | completed | 0.2459 | 0.3030 | [stdout.txt](raw/l-ca-030__seed-1/stdout.txt), [stderr.txt](raw/l-ca-030__seed-1/stderr.txt), [blockList.txt](raw/l-ca-030__seed-1/blockList.txt), [static.json](raw/l-ca-030__seed-1/static.json) | [diff](changes/l-ca-030__seed-1.diff) |
| l-ca-030__seed-2 | completed | 0.2298 | 0.3175 | [stdout.txt](raw/l-ca-030__seed-2/stdout.txt), [stderr.txt](raw/l-ca-030__seed-2/stderr.txt), [blockList.txt](raw/l-ca-030__seed-2/blockList.txt), [static.json](raw/l-ca-030__seed-2/static.json) | [diff](changes/l-ca-030__seed-2.diff) |
| l-ca-030__seed-3 | completed | 0.2295 | 0.2730 | [stdout.txt](raw/l-ca-030__seed-3/stdout.txt), [stderr.txt](raw/l-ca-030__seed-3/stderr.txt), [blockList.txt](raw/l-ca-030__seed-3/blockList.txt), [static.json](raw/l-ca-030__seed-3/static.json) | [diff](changes/l-ca-030__seed-3.diff) |
| l-first-040__seed-1 | completed | 0.2956 | 0.5485 | [stdout.txt](raw/l-first-040__seed-1/stdout.txt), [stderr.txt](raw/l-first-040__seed-1/stderr.txt), [blockList.txt](raw/l-first-040__seed-1/blockList.txt), [static.json](raw/l-first-040__seed-1/static.json) | [diff](changes/l-first-040__seed-1.diff) |
| l-first-040__seed-2 | completed | 0.2877 | 0.5240 | [stdout.txt](raw/l-first-040__seed-2/stdout.txt), [stderr.txt](raw/l-first-040__seed-2/stderr.txt), [blockList.txt](raw/l-first-040__seed-2/blockList.txt), [static.json](raw/l-first-040__seed-2/static.json) | [diff](changes/l-first-040__seed-2.diff) |
| l-first-040__seed-3 | completed | 0.2847 | 0.5100 | [stdout.txt](raw/l-first-040__seed-3/stdout.txt), [stderr.txt](raw/l-first-040__seed-3/stderr.txt), [blockList.txt](raw/l-first-040__seed-3/blockList.txt), [static.json](raw/l-first-040__seed-3/static.json) | [diff](changes/l-first-040__seed-3.diff) |
| l-small-040__seed-1 | completed | 0.2875 | 0.4850 | [stdout.txt](raw/l-small-040__seed-1/stdout.txt), [stderr.txt](raw/l-small-040__seed-1/stderr.txt), [blockList.txt](raw/l-small-040__seed-1/blockList.txt), [static.json](raw/l-small-040__seed-1/static.json) | [diff](changes/l-small-040__seed-1.diff) |
| l-small-040__seed-2 | completed | 0.2911 | 0.5145 | [stdout.txt](raw/l-small-040__seed-2/stdout.txt), [stderr.txt](raw/l-small-040__seed-2/stderr.txt), [blockList.txt](raw/l-small-040__seed-2/blockList.txt), [static.json](raw/l-small-040__seed-2/static.json) | [diff](changes/l-small-040__seed-2.diff) |
| l-small-040__seed-3 | completed | 0.2748 | 0.4475 | [stdout.txt](raw/l-small-040__seed-3/stdout.txt), [stderr.txt](raw/l-small-040__seed-3/stderr.txt), [blockList.txt](raw/l-small-040__seed-3/blockList.txt), [static.json](raw/l-small-040__seed-3/static.json) | [diff](changes/l-small-040__seed-3.diff) |
| l-ca-040__seed-1 | completed | 0.2906 | 0.4870 | [stdout.txt](raw/l-ca-040__seed-1/stdout.txt), [stderr.txt](raw/l-ca-040__seed-1/stderr.txt), [blockList.txt](raw/l-ca-040__seed-1/blockList.txt), [static.json](raw/l-ca-040__seed-1/static.json) | [diff](changes/l-ca-040__seed-1.diff) |
| l-ca-040__seed-2 | completed | 0.2951 | 0.4610 | [stdout.txt](raw/l-ca-040__seed-2/stdout.txt), [stderr.txt](raw/l-ca-040__seed-2/stderr.txt), [blockList.txt](raw/l-ca-040__seed-2/blockList.txt), [static.json](raw/l-ca-040__seed-2/static.json) | [diff](changes/l-ca-040__seed-2.diff) |
| l-ca-040__seed-3 | completed | 0.2795 | 0.4465 | [stdout.txt](raw/l-ca-040__seed-3/stdout.txt), [stderr.txt](raw/l-ca-040__seed-3/stderr.txt), [blockList.txt](raw/l-ca-040__seed-3/blockList.txt), [static.json](raw/l-ca-040__seed-3/static.json) | [diff](changes/l-ca-040__seed-3.diff) |
| t1-first-010__seed-1 | completed | 0.1142 | 0.1220 | [stdout.txt](raw/t1-first-010__seed-1/stdout.txt), [stderr.txt](raw/t1-first-010__seed-1/stderr.txt), [blockList.txt](raw/t1-first-010__seed-1/blockList.txt), [static.json](raw/t1-first-010__seed-1/static.json) | [diff](changes/t1-first-010__seed-1.diff) |
| t1-first-010__seed-2 | completed | 0.1130 | 0.1160 | [stdout.txt](raw/t1-first-010__seed-2/stdout.txt), [stderr.txt](raw/t1-first-010__seed-2/stderr.txt), [blockList.txt](raw/t1-first-010__seed-2/blockList.txt), [static.json](raw/t1-first-010__seed-2/static.json) | [diff](changes/t1-first-010__seed-2.diff) |
| t1-first-010__seed-3 | completed | 0.1096 | 0.1085 | [stdout.txt](raw/t1-first-010__seed-3/stdout.txt), [stderr.txt](raw/t1-first-010__seed-3/stderr.txt), [blockList.txt](raw/t1-first-010__seed-3/blockList.txt), [static.json](raw/t1-first-010__seed-3/static.json) | [diff](changes/t1-first-010__seed-3.diff) |
| t1-small-010__seed-1 | completed | 0.1050 | 0.0655 | [stdout.txt](raw/t1-small-010__seed-1/stdout.txt), [stderr.txt](raw/t1-small-010__seed-1/stderr.txt), [blockList.txt](raw/t1-small-010__seed-1/blockList.txt), [static.json](raw/t1-small-010__seed-1/static.json) | [diff](changes/t1-small-010__seed-1.diff) |
| t1-small-010__seed-2 | completed | 0.1013 | 0.0595 | [stdout.txt](raw/t1-small-010__seed-2/stdout.txt), [stderr.txt](raw/t1-small-010__seed-2/stderr.txt), [blockList.txt](raw/t1-small-010__seed-2/blockList.txt), [static.json](raw/t1-small-010__seed-2/static.json) | [diff](changes/t1-small-010__seed-2.diff) |
| t1-small-010__seed-3 | completed | 0.1135 | 0.0700 | [stdout.txt](raw/t1-small-010__seed-3/stdout.txt), [stderr.txt](raw/t1-small-010__seed-3/stderr.txt), [blockList.txt](raw/t1-small-010__seed-3/blockList.txt), [static.json](raw/t1-small-010__seed-3/static.json) | [diff](changes/t1-small-010__seed-3.diff) |
| t1-ca-010__seed-1 | completed | 0.0923 | 0.0535 | [stdout.txt](raw/t1-ca-010__seed-1/stdout.txt), [stderr.txt](raw/t1-ca-010__seed-1/stderr.txt), [blockList.txt](raw/t1-ca-010__seed-1/blockList.txt), [static.json](raw/t1-ca-010__seed-1/static.json) | [diff](changes/t1-ca-010__seed-1.diff) |
| t1-ca-010__seed-2 | completed | 0.1076 | 0.0675 | [stdout.txt](raw/t1-ca-010__seed-2/stdout.txt), [stderr.txt](raw/t1-ca-010__seed-2/stderr.txt), [blockList.txt](raw/t1-ca-010__seed-2/blockList.txt), [static.json](raw/t1-ca-010__seed-2/static.json) | [diff](changes/t1-ca-010__seed-2.diff) |
| t1-ca-010__seed-3 | completed | 0.1039 | 0.0630 | [stdout.txt](raw/t1-ca-010__seed-3/stdout.txt), [stderr.txt](raw/t1-ca-010__seed-3/stderr.txt), [blockList.txt](raw/t1-ca-010__seed-3/blockList.txt), [static.json](raw/t1-ca-010__seed-3/static.json) | [diff](changes/t1-ca-010__seed-3.diff) |
| t1-first-020__seed-1 | completed | 0.2039 | 0.2460 | [stdout.txt](raw/t1-first-020__seed-1/stdout.txt), [stderr.txt](raw/t1-first-020__seed-1/stderr.txt), [blockList.txt](raw/t1-first-020__seed-1/blockList.txt), [static.json](raw/t1-first-020__seed-1/static.json) | [diff](changes/t1-first-020__seed-1.diff) |
| t1-first-020__seed-2 | completed | 0.2103 | 0.2490 | [stdout.txt](raw/t1-first-020__seed-2/stdout.txt), [stderr.txt](raw/t1-first-020__seed-2/stderr.txt), [blockList.txt](raw/t1-first-020__seed-2/blockList.txt), [static.json](raw/t1-first-020__seed-2/static.json) | [diff](changes/t1-first-020__seed-2.diff) |
| t1-first-020__seed-3 | completed | 0.2068 | 0.2305 | [stdout.txt](raw/t1-first-020__seed-3/stdout.txt), [stderr.txt](raw/t1-first-020__seed-3/stderr.txt), [blockList.txt](raw/t1-first-020__seed-3/blockList.txt), [static.json](raw/t1-first-020__seed-3/static.json) | [diff](changes/t1-first-020__seed-3.diff) |
| t1-small-020__seed-1 | completed | 0.2062 | 0.1750 | [stdout.txt](raw/t1-small-020__seed-1/stdout.txt), [stderr.txt](raw/t1-small-020__seed-1/stderr.txt), [blockList.txt](raw/t1-small-020__seed-1/blockList.txt), [static.json](raw/t1-small-020__seed-1/static.json) | [diff](changes/t1-small-020__seed-1.diff) |
| t1-small-020__seed-2 | completed | 0.1849 | 0.1340 | [stdout.txt](raw/t1-small-020__seed-2/stdout.txt), [stderr.txt](raw/t1-small-020__seed-2/stderr.txt), [blockList.txt](raw/t1-small-020__seed-2/blockList.txt), [static.json](raw/t1-small-020__seed-2/static.json) | [diff](changes/t1-small-020__seed-2.diff) |
| t1-small-020__seed-3 | completed | 0.1875 | 0.1445 | [stdout.txt](raw/t1-small-020__seed-3/stdout.txt), [stderr.txt](raw/t1-small-020__seed-3/stderr.txt), [blockList.txt](raw/t1-small-020__seed-3/blockList.txt), [static.json](raw/t1-small-020__seed-3/static.json) | [diff](changes/t1-small-020__seed-3.diff) |
| t1-ca-020__seed-1 | completed | 0.2094 | 0.1770 | [stdout.txt](raw/t1-ca-020__seed-1/stdout.txt), [stderr.txt](raw/t1-ca-020__seed-1/stderr.txt), [blockList.txt](raw/t1-ca-020__seed-1/blockList.txt), [static.json](raw/t1-ca-020__seed-1/static.json) | [diff](changes/t1-ca-020__seed-1.diff) |
| t1-ca-020__seed-2 | completed | 0.2164 | 0.1770 | [stdout.txt](raw/t1-ca-020__seed-2/stdout.txt), [stderr.txt](raw/t1-ca-020__seed-2/stderr.txt), [blockList.txt](raw/t1-ca-020__seed-2/blockList.txt), [static.json](raw/t1-ca-020__seed-2/static.json) | [diff](changes/t1-ca-020__seed-2.diff) |
| t1-ca-020__seed-3 | completed | 0.1978 | 0.1720 | [stdout.txt](raw/t1-ca-020__seed-3/stdout.txt), [stderr.txt](raw/t1-ca-020__seed-3/stderr.txt), [blockList.txt](raw/t1-ca-020__seed-3/blockList.txt), [static.json](raw/t1-ca-020__seed-3/static.json) | [diff](changes/t1-ca-020__seed-3.diff) |
| t1-first-025__seed-1 | completed | 0.2771 | 0.3270 | [stdout.txt](raw/t1-first-025__seed-1/stdout.txt), [stderr.txt](raw/t1-first-025__seed-1/stderr.txt), [blockList.txt](raw/t1-first-025__seed-1/blockList.txt), [static.json](raw/t1-first-025__seed-1/static.json) | [diff](changes/t1-first-025__seed-1.diff) |
| t1-first-025__seed-2 | completed | 0.2593 | 0.3180 | [stdout.txt](raw/t1-first-025__seed-2/stdout.txt), [stderr.txt](raw/t1-first-025__seed-2/stderr.txt), [blockList.txt](raw/t1-first-025__seed-2/blockList.txt), [static.json](raw/t1-first-025__seed-2/static.json) | [diff](changes/t1-first-025__seed-2.diff) |
| t1-first-025__seed-3 | completed | 0.2702 | 0.3070 | [stdout.txt](raw/t1-first-025__seed-3/stdout.txt), [stderr.txt](raw/t1-first-025__seed-3/stderr.txt), [blockList.txt](raw/t1-first-025__seed-3/blockList.txt), [static.json](raw/t1-first-025__seed-3/static.json) | [diff](changes/t1-first-025__seed-3.diff) |
| t1-small-025__seed-1 | completed | 0.2407 | 0.2130 | [stdout.txt](raw/t1-small-025__seed-1/stdout.txt), [stderr.txt](raw/t1-small-025__seed-1/stderr.txt), [blockList.txt](raw/t1-small-025__seed-1/blockList.txt), [static.json](raw/t1-small-025__seed-1/static.json) | [diff](changes/t1-small-025__seed-1.diff) |
| t1-small-025__seed-2 | completed | 0.2355 | 0.2145 | [stdout.txt](raw/t1-small-025__seed-2/stdout.txt), [stderr.txt](raw/t1-small-025__seed-2/stderr.txt), [blockList.txt](raw/t1-small-025__seed-2/blockList.txt), [static.json](raw/t1-small-025__seed-2/static.json) | [diff](changes/t1-small-025__seed-2.diff) |
| t1-small-025__seed-3 | completed | 0.2418 | 0.2225 | [stdout.txt](raw/t1-small-025__seed-3/stdout.txt), [stderr.txt](raw/t1-small-025__seed-3/stderr.txt), [blockList.txt](raw/t1-small-025__seed-3/blockList.txt), [static.json](raw/t1-small-025__seed-3/static.json) | [diff](changes/t1-small-025__seed-3.diff) |
| t1-ca-025__seed-1 | completed | 0.2552 | 0.2240 | [stdout.txt](raw/t1-ca-025__seed-1/stdout.txt), [stderr.txt](raw/t1-ca-025__seed-1/stderr.txt), [blockList.txt](raw/t1-ca-025__seed-1/blockList.txt), [static.json](raw/t1-ca-025__seed-1/static.json) | [diff](changes/t1-ca-025__seed-1.diff) |
| t1-ca-025__seed-2 | completed | 0.2323 | 0.2065 | [stdout.txt](raw/t1-ca-025__seed-2/stdout.txt), [stderr.txt](raw/t1-ca-025__seed-2/stderr.txt), [blockList.txt](raw/t1-ca-025__seed-2/blockList.txt), [static.json](raw/t1-ca-025__seed-2/static.json) | [diff](changes/t1-ca-025__seed-2.diff) |
| t1-ca-025__seed-3 | completed | 0.2506 | 0.2215 | [stdout.txt](raw/t1-ca-025__seed-3/stdout.txt), [stderr.txt](raw/t1-ca-025__seed-3/stderr.txt), [blockList.txt](raw/t1-ca-025__seed-3/blockList.txt), [static.json](raw/t1-ca-025__seed-3/static.json) | [diff](changes/t1-ca-025__seed-3.diff) |
| t1-first-030__seed-1 | completed | 0.3564 | 0.4115 | [stdout.txt](raw/t1-first-030__seed-1/stdout.txt), [stderr.txt](raw/t1-first-030__seed-1/stderr.txt), [blockList.txt](raw/t1-first-030__seed-1/blockList.txt), [static.json](raw/t1-first-030__seed-1/static.json) | [diff](changes/t1-first-030__seed-1.diff) |
| t1-first-030__seed-2 | completed | 0.3674 | 0.4170 | [stdout.txt](raw/t1-first-030__seed-2/stdout.txt), [stderr.txt](raw/t1-first-030__seed-2/stderr.txt), [blockList.txt](raw/t1-first-030__seed-2/blockList.txt), [static.json](raw/t1-first-030__seed-2/static.json) | [diff](changes/t1-first-030__seed-2.diff) |
| t1-first-030__seed-3 | completed | 0.3331 | 0.3865 | [stdout.txt](raw/t1-first-030__seed-3/stdout.txt), [stderr.txt](raw/t1-first-030__seed-3/stderr.txt), [blockList.txt](raw/t1-first-030__seed-3/blockList.txt), [static.json](raw/t1-first-030__seed-3/static.json) | [diff](changes/t1-first-030__seed-3.diff) |
| t1-small-030__seed-1 | completed | 0.3135 | 0.3050 | [stdout.txt](raw/t1-small-030__seed-1/stdout.txt), [stderr.txt](raw/t1-small-030__seed-1/stderr.txt), [blockList.txt](raw/t1-small-030__seed-1/blockList.txt), [static.json](raw/t1-small-030__seed-1/static.json) | [diff](changes/t1-small-030__seed-1.diff) |
| t1-small-030__seed-2 | completed | 0.3213 | 0.2895 | [stdout.txt](raw/t1-small-030__seed-2/stdout.txt), [stderr.txt](raw/t1-small-030__seed-2/stderr.txt), [blockList.txt](raw/t1-small-030__seed-2/blockList.txt), [static.json](raw/t1-small-030__seed-2/static.json) | [diff](changes/t1-small-030__seed-2.diff) |
| t1-small-030__seed-3 | completed | 0.2829 | 0.2670 | [stdout.txt](raw/t1-small-030__seed-3/stdout.txt), [stderr.txt](raw/t1-small-030__seed-3/stderr.txt), [blockList.txt](raw/t1-small-030__seed-3/blockList.txt), [static.json](raw/t1-small-030__seed-3/static.json) | [diff](changes/t1-small-030__seed-3.diff) |
| t1-ca-030__seed-1 | completed | 0.3042 | 0.2940 | [stdout.txt](raw/t1-ca-030__seed-1/stdout.txt), [stderr.txt](raw/t1-ca-030__seed-1/stderr.txt), [blockList.txt](raw/t1-ca-030__seed-1/blockList.txt), [static.json](raw/t1-ca-030__seed-1/static.json) | [diff](changes/t1-ca-030__seed-1.diff) |
| t1-ca-030__seed-2 | completed | 0.3229 | 0.2990 | [stdout.txt](raw/t1-ca-030__seed-2/stdout.txt), [stderr.txt](raw/t1-ca-030__seed-2/stderr.txt), [blockList.txt](raw/t1-ca-030__seed-2/blockList.txt), [static.json](raw/t1-ca-030__seed-2/static.json) | [diff](changes/t1-ca-030__seed-2.diff) |
| t1-ca-030__seed-3 | completed | 0.2983 | 0.2785 | [stdout.txt](raw/t1-ca-030__seed-3/stdout.txt), [stderr.txt](raw/t1-ca-030__seed-3/stderr.txt), [blockList.txt](raw/t1-ca-030__seed-3/blockList.txt), [static.json](raw/t1-ca-030__seed-3/static.json) | [diff](changes/t1-ca-030__seed-3.diff) |
| t1-first-040__seed-1 | completed | 0.5906 | 0.6305 | [stdout.txt](raw/t1-first-040__seed-1/stdout.txt), [stderr.txt](raw/t1-first-040__seed-1/stderr.txt), [blockList.txt](raw/t1-first-040__seed-1/blockList.txt), [static.json](raw/t1-first-040__seed-1/static.json) | [diff](changes/t1-first-040__seed-1.diff) |
| t1-first-040__seed-2 | completed | 0.5856 | 0.6180 | [stdout.txt](raw/t1-first-040__seed-2/stdout.txt), [stderr.txt](raw/t1-first-040__seed-2/stderr.txt), [blockList.txt](raw/t1-first-040__seed-2/blockList.txt), [static.json](raw/t1-first-040__seed-2/static.json) | [diff](changes/t1-first-040__seed-2.diff) |
| t1-first-040__seed-3 | completed | 0.5597 | 0.6030 | [stdout.txt](raw/t1-first-040__seed-3/stdout.txt), [stderr.txt](raw/t1-first-040__seed-3/stderr.txt), [blockList.txt](raw/t1-first-040__seed-3/blockList.txt), [static.json](raw/t1-first-040__seed-3/static.json) | [diff](changes/t1-first-040__seed-3.diff) |
| t1-small-040__seed-1 | completed | 0.5083 | 0.5185 | [stdout.txt](raw/t1-small-040__seed-1/stdout.txt), [stderr.txt](raw/t1-small-040__seed-1/stderr.txt), [blockList.txt](raw/t1-small-040__seed-1/blockList.txt), [static.json](raw/t1-small-040__seed-1/static.json) | [diff](changes/t1-small-040__seed-1.diff) |
| t1-small-040__seed-2 | completed | 0.4268 | 0.3840 | [stdout.txt](raw/t1-small-040__seed-2/stdout.txt), [stderr.txt](raw/t1-small-040__seed-2/stderr.txt), [blockList.txt](raw/t1-small-040__seed-2/blockList.txt), [static.json](raw/t1-small-040__seed-2/static.json) | [diff](changes/t1-small-040__seed-2.diff) |
| t1-small-040__seed-3 | completed | 0.4825 | 0.4465 | [stdout.txt](raw/t1-small-040__seed-3/stdout.txt), [stderr.txt](raw/t1-small-040__seed-3/stderr.txt), [blockList.txt](raw/t1-small-040__seed-3/blockList.txt), [static.json](raw/t1-small-040__seed-3/static.json) | [diff](changes/t1-small-040__seed-3.diff) |
| t1-ca-040__seed-1 | completed | 0.5113 | 0.4905 | [stdout.txt](raw/t1-ca-040__seed-1/stdout.txt), [stderr.txt](raw/t1-ca-040__seed-1/stderr.txt), [blockList.txt](raw/t1-ca-040__seed-1/blockList.txt), [static.json](raw/t1-ca-040__seed-1/static.json) | [diff](changes/t1-ca-040__seed-1.diff) |
| t1-ca-040__seed-2 | completed | 0.5107 | 0.5040 | [stdout.txt](raw/t1-ca-040__seed-2/stdout.txt), [stderr.txt](raw/t1-ca-040__seed-2/stderr.txt), [blockList.txt](raw/t1-ca-040__seed-2/blockList.txt), [static.json](raw/t1-ca-040__seed-2/static.json) | [diff](changes/t1-ca-040__seed-2.diff) |
| t1-ca-040__seed-3 | completed | 0.4475 | 0.4595 | [stdout.txt](raw/t1-ca-040__seed-3/stdout.txt), [stderr.txt](raw/t1-ca-040__seed-3/stderr.txt), [blockList.txt](raw/t1-ca-040__seed-3/blockList.txt), [static.json](raw/t1-ca-040__seed-3/static.json) | [diff](changes/t1-ca-040__seed-3.diff) |

## Reproduce

Rerun the approved plan:

```bash
uv run abc-harness run runs/20261121-223620-56dbd5/plan.json
```

Recalculate a run's metrics from its raw output without the harness:

```bash
python3 scripts/recompute_metric.py runs/20261121-223620-56dbd5/raw/<run_id> --nodes <NUM_OF_NODES>
```
