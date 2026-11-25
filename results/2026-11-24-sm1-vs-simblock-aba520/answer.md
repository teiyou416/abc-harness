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
