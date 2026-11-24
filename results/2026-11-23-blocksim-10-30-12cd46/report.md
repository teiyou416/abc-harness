# BlockSim 10 秒与 30 秒出块间隔孤块率对比

- Task: `20261123-172035-12cd46`
- Status: **completed** (all planned simulation runs completed)
- Plan version: `6dca409eaec24e5bde1cee6837d0925e79757b183806a7b8b2d05bdc5b3f1525`
- Simulator: blocksim at `603361dab49101cdd820dbfd86e19536d841cbae`
- Execution image: `sha256:f251fb863b4a90b1e07c2c4cd475f713ce1a163fede7b7072fbf34eee1937fe7` (built as `abc-harness-sim:blocksim-603361d`)
- Active runtime: 160.4s; waiting for the researcher: 159.0s
- Researcher's request: BlockSim 里 10 秒和 30 秒出块间隔的孤块率对比，每组 2 个种子"，批准计划，等任务跑完。然后依次确认：
   - 终端最后会显示证据检查是 PASS，以及有多少个数字找到了来源；
   - 任务目录里有 answer.md 和 trace_check.json；
   - 输入 /status，能看到花费和任务数；输入 /judge，能给出评分。

   跑完把任务目录告诉我，我来核对产物。

Question: 在 BlockSim 的相同网络传播与算力设置下，10 秒和 30 秒平均出块间隔的孤块率分别是多少？

## Agent summary

The agent wrote this summary. Every number in it must match the Results table below,
which is computed from `results.json` and the raw output.

模拟已完成，任务目录是 **`task/`**。

- 计划版本：`6dca409eaec24e5bde1cee6837d0925e79757b183806a7b8b2d05bdc5b3f1525`
- 两组各完成 **3/3** 次运行，无失败或超时。
- **10 秒组**孤块率：均值 `0.024540768869070032`，样本标准差 `0.0015537248331471876`
- **30 秒组**孤块率：均值 `0.008683987102916088`，样本标准差 `0.0012883166104414871`

因此，在这些设置下，10 秒组的平均孤块率高于 30 秒组。结果仅基于每组 3 个种子、模拟一天，以及 BlockSim 的单一随机传播延迟模型；未依赖文献。

当前检查时，目录中**尚未出现** `answer.md` 和 `trace_check.json`，原始输出位于 `task/raw/`。我无法通过现有工具执行 `/status` 或 `/judge`，也不能提前确认终端证据检查是否为 PASS、已溯源数字数量、花费或评分。

## Planned versus completed runs

| Configuration | Planned | Completed | Not completed |
|---|---|---|---|
| interval_10s | 3 | 3 | - |
| interval_30s | 3 | 3 | - |

## Results

Each value is the mean over completed runs, with the sample standard deviation and the number of runs. Built-in metric definitions are in `src/abc_harness/simulators/blocksim.py`.

| Configuration | stale_rate |
|---|---|
| interval_10s | 0.0245 ± 0.0016 (n=3) |
| interval_30s | 0.0087 ± 0.0013 (n=3) |

## Simulation runs

| Run | Status | stale_rate | Raw output | Changes |
|---|---|---|---|---|
| interval_10s__seed-1 | completed | 0.0262 | [stdout.txt](raw/interval_10s__seed-1/stdout.txt), [stderr.txt](raw/interval_10s__seed-1/stderr.txt), [result.xlsx](raw/interval_10s__seed-1/result.xlsx), [SimOutput.csv](raw/interval_10s__seed-1/SimOutput.csv), [Chain.csv](raw/interval_10s__seed-1/Chain.csv), [Profit.csv](raw/interval_10s__seed-1/Profit.csv), [InputConfig.csv](raw/interval_10s__seed-1/InputConfig.csv) | [diff](changes/interval_10s__seed-1.diff) |
| interval_10s__seed-2 | completed | 0.0243 | [stdout.txt](raw/interval_10s__seed-2/stdout.txt), [stderr.txt](raw/interval_10s__seed-2/stderr.txt), [result.xlsx](raw/interval_10s__seed-2/result.xlsx), [SimOutput.csv](raw/interval_10s__seed-2/SimOutput.csv), [Chain.csv](raw/interval_10s__seed-2/Chain.csv), [Profit.csv](raw/interval_10s__seed-2/Profit.csv), [InputConfig.csv](raw/interval_10s__seed-2/InputConfig.csv) | [diff](changes/interval_10s__seed-2.diff) |
| interval_10s__seed-3 | completed | 0.0231 | [stdout.txt](raw/interval_10s__seed-3/stdout.txt), [stderr.txt](raw/interval_10s__seed-3/stderr.txt), [result.xlsx](raw/interval_10s__seed-3/result.xlsx), [SimOutput.csv](raw/interval_10s__seed-3/SimOutput.csv), [Chain.csv](raw/interval_10s__seed-3/Chain.csv), [Profit.csv](raw/interval_10s__seed-3/Profit.csv), [InputConfig.csv](raw/interval_10s__seed-3/InputConfig.csv) | [diff](changes/interval_10s__seed-3.diff) |
| interval_30s__seed-1 | completed | 0.0099 | [stdout.txt](raw/interval_30s__seed-1/stdout.txt), [stderr.txt](raw/interval_30s__seed-1/stderr.txt), [result.xlsx](raw/interval_30s__seed-1/result.xlsx), [SimOutput.csv](raw/interval_30s__seed-1/SimOutput.csv), [Chain.csv](raw/interval_30s__seed-1/Chain.csv), [Profit.csv](raw/interval_30s__seed-1/Profit.csv), [InputConfig.csv](raw/interval_30s__seed-1/InputConfig.csv) | [diff](changes/interval_30s__seed-1.diff) |
| interval_30s__seed-2 | completed | 0.0089 | [stdout.txt](raw/interval_30s__seed-2/stdout.txt), [stderr.txt](raw/interval_30s__seed-2/stderr.txt), [result.xlsx](raw/interval_30s__seed-2/result.xlsx), [SimOutput.csv](raw/interval_30s__seed-2/SimOutput.csv), [Chain.csv](raw/interval_30s__seed-2/Chain.csv), [Profit.csv](raw/interval_30s__seed-2/Profit.csv), [InputConfig.csv](raw/interval_30s__seed-2/InputConfig.csv) | [diff](changes/interval_30s__seed-2.diff) |
| interval_30s__seed-3 | completed | 0.0073 | [stdout.txt](raw/interval_30s__seed-3/stdout.txt), [stderr.txt](raw/interval_30s__seed-3/stderr.txt), [result.xlsx](raw/interval_30s__seed-3/result.xlsx), [SimOutput.csv](raw/interval_30s__seed-3/SimOutput.csv), [Chain.csv](raw/interval_30s__seed-3/Chain.csv), [Profit.csv](raw/interval_30s__seed-3/Profit.csv), [InputConfig.csv](raw/interval_30s__seed-3/InputConfig.csv) | [diff](changes/interval_30s__seed-3.diff) |

## Reproduce

Rerun the approved plan:

```bash
uv run abc-harness run runs/20261123-172035-12cd46/plan.json
```

Recalculate a run's metrics from its raw output without the harness:

```bash
python3 scripts/recompute_metric.py runs/20261123-172035-12cd46/raw/<run_id> --nodes <NUM_OF_NODES>
```
