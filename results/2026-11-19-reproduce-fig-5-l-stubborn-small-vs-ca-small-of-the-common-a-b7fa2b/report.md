# Reproduce Fig.5 (L-stubborn, Small vs CA+Small) of the Common Ancestor paper in SimBlock, 100,000 blocks

- Task: `20261119-215322-b7fa2b`
- Status: **failed** (validation check failed: only 0 of 3 validation runs completed; no configuration was run)
- Plan version: `e75be975a3e7655144c1f74a977f09afcc53f6ea44fa18905b6ddea7f2c4f6e2`
- Simulator: simblock at `8a1285aa37b832385b0be2ae6f804885a4a7031f`
- Execution image: `sha256:de796d89f939969c4e398e4ca53741a921ed24173b4dbce2208e2a5043e1b41f` (built as `abc-harness-sim:simblock-8a1285a`)
- Active runtime: 703.9s; waiting for the researcher: 286.7s
- PDF parsing: 1 PDF(s), 1 reused from the parse cache; 0.0s, not counted in active runtime
- Researcher's request: 请复现论文 local:common-anchestor 中 L-stubborn 攻击的实验，并画图和论文对比。

范围只做这一部分：
- 攻击：L-stubborn
- 分叉规则：Smallest-Hash 和 CA+Smallest-Hash
- 攻击者算力 α：0.1、0.2、0.3、0.4，每个点 5 个随机种子
- 区块数可以比论文少，但请先在沙箱里测运行时间，保证能在时限内跑完，并在计划里说明区块数和理由

要求：
1. 先读论文里这个实验的设置和对应的结果图，计划中的关键参数要引用论文原文或读图结果。
2. 模拟器缺少的功能（L-stubborn 策略、CA 分叉规则）用 permitted edits 加进去，并设计一个有已知答案的验证检查（例如诚实挖矿时攻击者收益约等于 α），通过后再跑正式实验。
3. 跑完后用 make_figure 画图：横轴 α，纵轴攻击者收益占比，两种规则各一条带误差棒的曲线，加 y = α 参考线。另外把论文图上同样几个点的读数和你的结果列成对照表。
4. 用中文写结论：哪些点和论文一致、哪些不一致，以及可能的原因。

Question: With an L-stubborn attacker holding hash-power share alpha in {0.1,0.2,0.3,0.4} against 10 s honest propagation delay and a zero-delay attacker, how does the attacker's main-chain revenue share differ between the Smallest-Hash tie-break and CA+Smallest-Hash, and does it match Figure 5 of the paper (profitable above y=alpha under Small, roughly at/below y=alpha under CA+Small)?

## Agent summary

The agent wrote this summary. Every number in it must match the Results table below,
which is computed from `results.json` and the raw output.

本次任务没有产出任何正式结果。`run_plan` 对计划 `e75be975a3e7655144c1f74a977f09afcc53f6ea44fa18905b6ddea7f2c4f6e2` 返回失败,原因是验证检查失败(3 次验证运行完成 0 次)。8 个配置(每个 5 个种子)一次都没有跑,没有图,也没有与论文的对照表。

**失败原因:**
- 3 次验证运行的进程都正常退出(退出码 0),每次约 0.6 秒。
- harness 的解析器报错:`output did not parse: no block reached 90% of nodes; t90_ms is undefined`。
- 我的简化网络模型绕开了 SimBlock 的区块传播记录,而 harness 解析 `orphan_rate` 时需要这份记录来算 t90。
- 这是我的设计疏漏:提交计划前没有用 harness 的解析器检查这个依赖。"任务只能运行一个计划"的规则让我无法修复后重跑。

**验证运行自己打印的数字:**
- 以下数字来自 3 次验证运行的 stdout(`task/raw/validation__seed-*/stdout.txt`),不是 harness 的正式指标,只能当线索:
  - seed 1:攻击者收益占比 0.3003730410345138
  - seed 2:0.3013731510466151
  - seed 3:0.298242806708738
- 这是诚实挖矿、α=0.3、100,000 区块的情形,目标值是 0.30。
- 也就是说模型逻辑看起来没问题,是 harness 的解析卡住了。
- 我在沙箱里还试跑过 L-stubborn(单种子、100,000 区块)。这些也不是正式结果,所以我不报具体数字,也不据此下"哪些点与论文一致"的结论。

**论文依据:**
《Common Ancestor: A Composable Tie-Breaking Property to Mitigate Stubborn Mining Attacks》依据了以下几项:
- 10 秒诚实传播延迟、攻击者零延迟
- 100 个矿工、600 秒区块间隔
- 100,000 区块的终止条件
- L-stubborn 的定义
- 图 5 的读数

**如果要继续:**
需要重新开一个任务,并在代码里补上 harness 解析所需的区块传播记录,让 t90 有定义。完整的 8 个配置约 30 秒就能跑完,时间不是问题。

## Planned versus completed runs

| Configuration | Planned | Completed | Not completed |
|---|---|---|---|
| Small_a010 | 5 | 0 | Small_a010__seed-1 (missing), Small_a010__seed-2 (missing), Small_a010__seed-3 (missing), Small_a010__seed-4 (missing), Small_a010__seed-5 (missing) |
| Small_a020 | 5 | 0 | Small_a020__seed-1 (missing), Small_a020__seed-2 (missing), Small_a020__seed-3 (missing), Small_a020__seed-4 (missing), Small_a020__seed-5 (missing) |
| Small_a030 | 5 | 0 | Small_a030__seed-1 (missing), Small_a030__seed-2 (missing), Small_a030__seed-3 (missing), Small_a030__seed-4 (missing), Small_a030__seed-5 (missing) |
| Small_a040 | 5 | 0 | Small_a040__seed-1 (missing), Small_a040__seed-2 (missing), Small_a040__seed-3 (missing), Small_a040__seed-4 (missing), Small_a040__seed-5 (missing) |
| CASmall_a010 | 5 | 0 | CASmall_a010__seed-1 (missing), CASmall_a010__seed-2 (missing), CASmall_a010__seed-3 (missing), CASmall_a010__seed-4 (missing), CASmall_a010__seed-5 (missing) |
| CASmall_a020 | 5 | 0 | CASmall_a020__seed-1 (missing), CASmall_a020__seed-2 (missing), CASmall_a020__seed-3 (missing), CASmall_a020__seed-4 (missing), CASmall_a020__seed-5 (missing) |
| CASmall_a030 | 5 | 0 | CASmall_a030__seed-1 (missing), CASmall_a030__seed-2 (missing), CASmall_a030__seed-3 (missing), CASmall_a030__seed-4 (missing), CASmall_a030__seed-5 (missing) |
| CASmall_a040 | 5 | 0 | CASmall_a040__seed-1 (missing), CASmall_a040__seed-2 (missing), CASmall_a040__seed-3 (missing), CASmall_a040__seed-4 (missing), CASmall_a040__seed-5 (missing) |

## Results

Each value is the mean over completed runs, with the sample standard deviation and the number of runs. Metric definitions are in `src/abc_harness/simulators/simblock.py`.

| Configuration | orphan_rate |
|---|---|
| Small_a010 | no data |
| Small_a020 | no data |
| Small_a030 | no data |
| Small_a040 | no data |
| CASmall_a010 | no data |
| CASmall_a020 | no data |
| CASmall_a030 | no data |
| CASmall_a040 | no data |

## Code changes and validation

The agent changed `main/java/simblock/block/Block.java`, `main/java/simblock/node/ForkChoice.java`, `main/java/simblock/node/StubbornAttacker.java`, `main/java/simblock/simulator/Main.java`, `main/java/simblock/task/DeliverBlockTask.java`. Full diff against the pinned revision: [changes/edits.diff](changes/edits.diff). Export the source with `uv run abc-harness export runs/20261119-215322-b7fa2b`.

Validation check: Known answer: with honest mining every miner earns revenue proportional to its hash power, so a pool with alpha=0.3 (mode 1: Smallest-Hash, pool behaves honestly, same 10 s delay as everyone) should have main-chain revenue share about 0.30 (paper Eq.1 and 'Ideally, an honest miner's revenue is proportional to its hash power'). The metric orphan_rate here is the redefined attacker revenue share.

Mean orphan_rate over 0 of 3 validation runs: no data; required 0.3 ± 0.005: **failed; no configuration was run**. Runs and raw output: [validation.json](validation.json).

The agent ran 5 sandbox commands to build and test its code ([sandbox/](sandbox/)); their output is not a result. Its test files are in [workspace/scratch/](workspace/scratch/).

## Citations

- **Network setting: 10 s honest delay, zero-delay attacker**: [Common Ancestor: A Composable Tie-Breaking Property to Mitigate Stubborn Mining Attacks](papers/local-common-anchestor.pdf) (n.d., venue unknown): "To evaluate the impact of the CA property under network conditions that are favorable to the attacker,we assume a single network delay setting of 10 seconds between honest nodes, while the attacker is assumed to have negligible block propagation and reception delay." (quote found in papers/local-common-anchestor.txt line 48; full text machine-recognized from [the PDF](papers/local-common-anchestor.pdf) by MinerU, so it may differ from the paper)
- **100 miners with equal honest hash power; attacker pool of 100*alpha miners**: [Common Ancestor: A Composable Tie-Breaking Property to Mitigate Stubborn Mining Attacks](papers/local-common-anchestor.pdf) (n.d., venue unknown): "We simulate a network consisting of 100 miners." (quote found in papers/local-common-anchestor.txt line 50; full text machine-recognized from [the PDF](papers/local-common-anchestor.pdf) by MinerU, so it may differ from the paper)
- **INTERVAL = 600000 ms**: [Common Ancestor: A Composable Tie-Breaking Property to Mitigate Stubborn Mining Attacks](papers/local-common-anchestor.pdf) (n.d., venue unknown): "The block generation time is fixed at 600 seconds, consistent with Bitcoin." (quote found in papers/local-common-anchestor.txt line 48; full text machine-recognized from [the PDF](papers/local-common-anchestor.pdf) by MinerU, so it may differ from the paper)
- **END_BLOCK_HEIGHT = 100000 (same as the paper)**: [Common Ancestor: A Composable Tie-Breaking Property to Mitigate Stubborn Mining Attacks](papers/local-common-anchestor.pdf) (n.d., venue unknown): "Each simulation terminates when the main chain reaches 100,000 blocks." (quote found in papers/local-common-anchestor.txt line 52; full text machine-recognized from [the PDF](papers/local-common-anchestor.pdf) by MinerU, so it may differ from the paper)
- **L-stubborn definition (release one block to create a tie when lead >= 2)**: [Common Ancestor: A Composable Tie-Breaking Property to Mitigate Stubborn Mining Attacks](papers/local-common-anchestor.pdf) (n.d., venue unknown): "This action creates a fork, forcing a fraction of the honest network to waste hash power on a chain that the attacker intends to obsolete." (quote found in papers/local-common-anchestor.txt line 29; full text machine-recognized from [the PDF](papers/local-common-anchestor.pdf) by MinerU, so it may differ from the paper)
- **Reference curves of Figure 5 for comparison (Small, CA+small)**: [Common Ancestor: A Composable Tie-Breaking Property to Mitigate Stubborn Mining Attacks](papers/local-common-anchestor.pdf) (n.d., venue unknown): Figure 5: Linear axes: x = attacker hash power alpha (0 to 0.45, gridlines every 0.05), y = attacker's revenue (0 to 0.7, gridlines every 0.1). CA+small (red) at alpha 0.4: 0.397 ± 0.01; at 0.3: 0.257 ± 0.01; at 0.2: 0.15 ± 0.01; at 0.1: 0.065 ± 0.01. Small (green) at alpha 0.4: 0.55 ± 0.01; at 0.3: 0.325 ± 0.01; at 0.2: 0.175 ± 0.01; at 0.1: 0.07 ± 0.01. (_figure reading: read off the figure by the model, approximate, not checked against text_; [image](papers/local-common-anchestor/pdf/images/page_4_chart_4.jpg); full text machine-recognized from [the PDF](papers/local-common-anchestor.pdf) by MinerU, so it may differ from the paper)

0 searches found 1 papers, all listed in `literature.json`; full texts and viewed figures in `papers/`.

## Simulation runs

| Run | Status | orphan_rate | Raw output | Changes |
|---|---|---|---|---|
| Small_a010__seed-1 | missing | - | - | - |
| Small_a010__seed-2 | missing | - | - | - |
| Small_a010__seed-3 | missing | - | - | - |
| Small_a010__seed-4 | missing | - | - | - |
| Small_a010__seed-5 | missing | - | - | - |
| Small_a020__seed-1 | missing | - | - | - |
| Small_a020__seed-2 | missing | - | - | - |
| Small_a020__seed-3 | missing | - | - | - |
| Small_a020__seed-4 | missing | - | - | - |
| Small_a020__seed-5 | missing | - | - | - |
| Small_a030__seed-1 | missing | - | - | - |
| Small_a030__seed-2 | missing | - | - | - |
| Small_a030__seed-3 | missing | - | - | - |
| Small_a030__seed-4 | missing | - | - | - |
| Small_a030__seed-5 | missing | - | - | - |
| Small_a040__seed-1 | missing | - | - | - |
| Small_a040__seed-2 | missing | - | - | - |
| Small_a040__seed-3 | missing | - | - | - |
| Small_a040__seed-4 | missing | - | - | - |
| Small_a040__seed-5 | missing | - | - | - |
| CASmall_a010__seed-1 | missing | - | - | - |
| CASmall_a010__seed-2 | missing | - | - | - |
| CASmall_a010__seed-3 | missing | - | - | - |
| CASmall_a010__seed-4 | missing | - | - | - |
| CASmall_a010__seed-5 | missing | - | - | - |
| CASmall_a020__seed-1 | missing | - | - | - |
| CASmall_a020__seed-2 | missing | - | - | - |
| CASmall_a020__seed-3 | missing | - | - | - |
| CASmall_a020__seed-4 | missing | - | - | - |
| CASmall_a020__seed-5 | missing | - | - | - |
| CASmall_a030__seed-1 | missing | - | - | - |
| CASmall_a030__seed-2 | missing | - | - | - |
| CASmall_a030__seed-3 | missing | - | - | - |
| CASmall_a030__seed-4 | missing | - | - | - |
| CASmall_a030__seed-5 | missing | - | - | - |
| CASmall_a040__seed-1 | missing | - | - | - |
| CASmall_a040__seed-2 | missing | - | - | - |
| CASmall_a040__seed-3 | missing | - | - | - |
| CASmall_a040__seed-4 | missing | - | - | - |
| CASmall_a040__seed-5 | missing | - | - | - |

## Reproduce

Rerun the approved plan:

```bash
uv run abc-harness run runs/20261119-215322-b7fa2b/plan.json
```

Recalculate a run's metrics from its raw output without the harness:

```bash
python3 scripts/recompute_metric.py runs/20261119-215322-b7fa2b/raw/<run_id> --nodes <NUM_OF_NODES>
```
