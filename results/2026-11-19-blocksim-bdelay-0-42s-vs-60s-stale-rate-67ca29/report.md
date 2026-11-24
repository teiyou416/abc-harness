# BlockSim: Bdelay 0.42s vs 60s 对 stale rate 的影响

- Task: `20261119-170344-67ca29`
- Status: **completed** (all planned simulation runs completed)
- Plan version: `b880ba47c276b06017ae67f9b9ece9beabb6f7f984f8de0efe32a44aa2deb475`
- Simulator: blocksim at `603361dab49101cdd820dbfd86e19536d841cbae`
- Execution image: `sha256:2971c7748ed36b748ca035892ef3be074a78d03fd937ca5f70a783b5dbdb85a1` (built as `abc-harness-sim:blocksim-603361d`)
- Active runtime: 32.6s; waiting for the researcher: 11.9s
- Researcher's request: 在 BlockSim 中，区块传播延迟从 0.42 秒增加到 60 秒，stale block 比例会怎么变化？

Question: 在 BlockSim 中，区块传播平均延迟从 0.42 s 增加到 60 s，stale block 比例如何变化？

## Agent summary

The agent wrote this summary. Every number in it must match the Results table below,
which is computed from `results.json` and the raw output.

**结论：** 在 BlockSim 中，平均传播延迟从 0.42 s 增加到 60 s 后，stale block 比例从约 0.036% 升到约 5.4%，增加了两个数量级以上。

**运行情况：** 计划版本为 b880ba47…，三个配置各完成 5/5 次运行，没有失败或超时。

| Bdelay | stale_rate 均值 | 标准差 |
|---|---|---|
| 0.42 s | 0.000361 | 0.000330 |
| 10 s | 0.01045 | 0.00323 |
| 60 s | 0.05364 | 0.00250 |

**结果说明：**
- 延迟越大，stale 比例越高，三个点单调上升。
- 0.42 s 时 stale 区块极少，标准差和均值几乎一样大，所以这个值的相对误差很大，只能说明"接近零"这个量级。
- 60 s 时 5 个 seed 之间的差异小，结果比较稳定。

**设置：** 3 个诚实矿工（算力 50/20/30），平均出块间隔 600 s，每次模拟 1e6 秒（约 1667 个区块），关闭交易建模。传播延迟是均值为 Bdelay 的指数分布。

**局限：**
- BlockSim 没有网络拓扑和带宽，每个区块只有一个随机延迟（BS-M2、BS-N1）。所以这里的数值反映的是这个模型本身，不代表真实网络。
- 没有难度调整（BS-N4），只模拟了诚实挖矿。
- 每个配置只跑了 5 个 seed。
- 本计划没有引用文献。0.42 s 取自 BlockSim 的上游默认值，10 s 这个中间点是我为了看趋势自己加的。

## Planned versus completed runs

| Configuration | Planned | Completed | Not completed |
|---|---|---|---|
| delay_0_42 | 5 | 5 | - |
| delay_10 | 5 | 5 | - |
| delay_60 | 5 | 5 | - |

## Results

Each value is the mean over completed runs, with the sample standard deviation and the number of runs. Metric definitions are in `src/abc_harness/simulators/blocksim.py`.

| Configuration | stale_rate |
|---|---|
| delay_0_42 | 0.0004 ± 0.0003 (n=5) |
| delay_10 | 0.0104 ± 0.0032 (n=5) |
| delay_60 | 0.0536 ± 0.0025 (n=5) |

## Simulation runs

| Run | Status | stale_rate | Raw output | Changes |
|---|---|---|---|---|
| delay_0_42__seed-1 | completed | 0.0006 | [stdout.txt](raw/delay_0_42__seed-1/stdout.txt), [stderr.txt](raw/delay_0_42__seed-1/stderr.txt), [result.xlsx](raw/delay_0_42__seed-1/result.xlsx), [SimOutput.csv](raw/delay_0_42__seed-1/SimOutput.csv), [Chain.csv](raw/delay_0_42__seed-1/Chain.csv), [Profit.csv](raw/delay_0_42__seed-1/Profit.csv), [InputConfig.csv](raw/delay_0_42__seed-1/InputConfig.csv) | [diff](changes/delay_0_42__seed-1.diff) |
| delay_0_42__seed-2 | completed | 0.0006 | [stdout.txt](raw/delay_0_42__seed-2/stdout.txt), [stderr.txt](raw/delay_0_42__seed-2/stderr.txt), [result.xlsx](raw/delay_0_42__seed-2/result.xlsx), [SimOutput.csv](raw/delay_0_42__seed-2/SimOutput.csv), [Chain.csv](raw/delay_0_42__seed-2/Chain.csv), [Profit.csv](raw/delay_0_42__seed-2/Profit.csv), [InputConfig.csv](raw/delay_0_42__seed-2/InputConfig.csv) | [diff](changes/delay_0_42__seed-2.diff) |
| delay_0_42__seed-3 | completed | 0.0000 | [stdout.txt](raw/delay_0_42__seed-3/stdout.txt), [stderr.txt](raw/delay_0_42__seed-3/stderr.txt), [result.xlsx](raw/delay_0_42__seed-3/result.xlsx), [SimOutput.csv](raw/delay_0_42__seed-3/SimOutput.csv), [Chain.csv](raw/delay_0_42__seed-3/Chain.csv), [Profit.csv](raw/delay_0_42__seed-3/Profit.csv), [InputConfig.csv](raw/delay_0_42__seed-3/InputConfig.csv) | [diff](changes/delay_0_42__seed-3.diff) |
| delay_0_42__seed-4 | completed | 0.0000 | [stdout.txt](raw/delay_0_42__seed-4/stdout.txt), [stderr.txt](raw/delay_0_42__seed-4/stderr.txt), [result.xlsx](raw/delay_0_42__seed-4/result.xlsx), [SimOutput.csv](raw/delay_0_42__seed-4/SimOutput.csv), [Chain.csv](raw/delay_0_42__seed-4/Chain.csv), [Profit.csv](raw/delay_0_42__seed-4/Profit.csv), [InputConfig.csv](raw/delay_0_42__seed-4/InputConfig.csv) | [diff](changes/delay_0_42__seed-4.diff) |
| delay_0_42__seed-5 | completed | 0.0006 | [stdout.txt](raw/delay_0_42__seed-5/stdout.txt), [stderr.txt](raw/delay_0_42__seed-5/stderr.txt), [result.xlsx](raw/delay_0_42__seed-5/result.xlsx), [SimOutput.csv](raw/delay_0_42__seed-5/SimOutput.csv), [Chain.csv](raw/delay_0_42__seed-5/Chain.csv), [Profit.csv](raw/delay_0_42__seed-5/Profit.csv), [InputConfig.csv](raw/delay_0_42__seed-5/InputConfig.csv) | [diff](changes/delay_0_42__seed-5.diff) |
| delay_10__seed-1 | completed | 0.0104 | [stdout.txt](raw/delay_10__seed-1/stdout.txt), [stderr.txt](raw/delay_10__seed-1/stderr.txt), [result.xlsx](raw/delay_10__seed-1/result.xlsx), [SimOutput.csv](raw/delay_10__seed-1/SimOutput.csv), [Chain.csv](raw/delay_10__seed-1/Chain.csv), [Profit.csv](raw/delay_10__seed-1/Profit.csv), [InputConfig.csv](raw/delay_10__seed-1/InputConfig.csv) | [diff](changes/delay_10__seed-1.diff) |
| delay_10__seed-2 | completed | 0.0132 | [stdout.txt](raw/delay_10__seed-2/stdout.txt), [stderr.txt](raw/delay_10__seed-2/stderr.txt), [result.xlsx](raw/delay_10__seed-2/result.xlsx), [SimOutput.csv](raw/delay_10__seed-2/SimOutput.csv), [Chain.csv](raw/delay_10__seed-2/Chain.csv), [Profit.csv](raw/delay_10__seed-2/Profit.csv), [InputConfig.csv](raw/delay_10__seed-2/InputConfig.csv) | [diff](changes/delay_10__seed-2.diff) |
| delay_10__seed-3 | completed | 0.0067 | [stdout.txt](raw/delay_10__seed-3/stdout.txt), [stderr.txt](raw/delay_10__seed-3/stderr.txt), [result.xlsx](raw/delay_10__seed-3/result.xlsx), [SimOutput.csv](raw/delay_10__seed-3/SimOutput.csv), [Chain.csv](raw/delay_10__seed-3/Chain.csv), [Profit.csv](raw/delay_10__seed-3/Profit.csv), [InputConfig.csv](raw/delay_10__seed-3/InputConfig.csv) | [diff](changes/delay_10__seed-3.diff) |
| delay_10__seed-4 | completed | 0.0079 | [stdout.txt](raw/delay_10__seed-4/stdout.txt), [stderr.txt](raw/delay_10__seed-4/stderr.txt), [result.xlsx](raw/delay_10__seed-4/result.xlsx), [SimOutput.csv](raw/delay_10__seed-4/SimOutput.csv), [Chain.csv](raw/delay_10__seed-4/Chain.csv), [Profit.csv](raw/delay_10__seed-4/Profit.csv), [InputConfig.csv](raw/delay_10__seed-4/InputConfig.csv) | [diff](changes/delay_10__seed-4.diff) |
| delay_10__seed-5 | completed | 0.0141 | [stdout.txt](raw/delay_10__seed-5/stdout.txt), [stderr.txt](raw/delay_10__seed-5/stderr.txt), [result.xlsx](raw/delay_10__seed-5/result.xlsx), [SimOutput.csv](raw/delay_10__seed-5/SimOutput.csv), [Chain.csv](raw/delay_10__seed-5/Chain.csv), [Profit.csv](raw/delay_10__seed-5/Profit.csv), [InputConfig.csv](raw/delay_10__seed-5/InputConfig.csv) | [diff](changes/delay_10__seed-5.diff) |
| delay_60__seed-1 | completed | 0.0539 | [stdout.txt](raw/delay_60__seed-1/stdout.txt), [stderr.txt](raw/delay_60__seed-1/stderr.txt), [result.xlsx](raw/delay_60__seed-1/result.xlsx), [SimOutput.csv](raw/delay_60__seed-1/SimOutput.csv), [Chain.csv](raw/delay_60__seed-1/Chain.csv), [Profit.csv](raw/delay_60__seed-1/Profit.csv), [InputConfig.csv](raw/delay_60__seed-1/InputConfig.csv) | [diff](changes/delay_60__seed-1.diff) |
| delay_60__seed-2 | completed | 0.0541 | [stdout.txt](raw/delay_60__seed-2/stdout.txt), [stderr.txt](raw/delay_60__seed-2/stderr.txt), [result.xlsx](raw/delay_60__seed-2/result.xlsx), [SimOutput.csv](raw/delay_60__seed-2/SimOutput.csv), [Chain.csv](raw/delay_60__seed-2/Chain.csv), [Profit.csv](raw/delay_60__seed-2/Profit.csv), [InputConfig.csv](raw/delay_60__seed-2/InputConfig.csv) | [diff](changes/delay_60__seed-2.diff) |
| delay_60__seed-3 | completed | 0.0548 | [stdout.txt](raw/delay_60__seed-3/stdout.txt), [stderr.txt](raw/delay_60__seed-3/stderr.txt), [result.xlsx](raw/delay_60__seed-3/result.xlsx), [SimOutput.csv](raw/delay_60__seed-3/SimOutput.csv), [Chain.csv](raw/delay_60__seed-3/Chain.csv), [Profit.csv](raw/delay_60__seed-3/Profit.csv), [InputConfig.csv](raw/delay_60__seed-3/InputConfig.csv) | [diff](changes/delay_60__seed-3.diff) |
| delay_60__seed-4 | completed | 0.0494 | [stdout.txt](raw/delay_60__seed-4/stdout.txt), [stderr.txt](raw/delay_60__seed-4/stderr.txt), [result.xlsx](raw/delay_60__seed-4/result.xlsx), [SimOutput.csv](raw/delay_60__seed-4/SimOutput.csv), [Chain.csv](raw/delay_60__seed-4/Chain.csv), [Profit.csv](raw/delay_60__seed-4/Profit.csv), [InputConfig.csv](raw/delay_60__seed-4/InputConfig.csv) | [diff](changes/delay_60__seed-4.diff) |
| delay_60__seed-5 | completed | 0.0560 | [stdout.txt](raw/delay_60__seed-5/stdout.txt), [stderr.txt](raw/delay_60__seed-5/stderr.txt), [result.xlsx](raw/delay_60__seed-5/result.xlsx), [SimOutput.csv](raw/delay_60__seed-5/SimOutput.csv), [Chain.csv](raw/delay_60__seed-5/Chain.csv), [Profit.csv](raw/delay_60__seed-5/Profit.csv), [InputConfig.csv](raw/delay_60__seed-5/InputConfig.csv) | [diff](changes/delay_60__seed-5.diff) |

## Reproduce

Rerun the approved plan:

```bash
uv run abc-harness run runs/20261119-170344-67ca29/plan.json
```

Recalculate a run's metrics from its raw output without the harness:

```bash
python3 scripts/recompute_metric.py runs/20261119-170344-67ca29/raw/<run_id> --nodes <NUM_OF_NODES>
```
