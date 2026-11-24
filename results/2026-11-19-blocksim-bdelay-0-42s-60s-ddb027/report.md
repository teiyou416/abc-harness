# BlockSim: Bdelay 0.42s→60s のステール率

- Task: `20261119-170953-ddb027`
- Status: **completed** (all planned simulation runs completed)
- Plan version: `bece1f7b71334a0e65df8db46d115da54c53a979854455ca369c75175df42508`
- Simulator: blocksim at `603361dab49101cdd820dbfd86e19536d841cbae`
- Execution image: `sha256:2971c7748ed36b748ca035892ef3be074a78d03fd937ca5f70a783b5dbdb85a1` (built as `abc-harness-sim:blocksim-603361d`)
- Active runtime: 36.8s; waiting for the researcher: 9.3s
- Researcher's request: BlockSimにおいて、ブロック伝播遅延が0.42秒から60秒に増加すると、ステールブロック（孤立ブロック）の割合はどのように変化しますか？

Question: BlockSimで平均ブロック伝播遅延 Bdelay を0.42秒から60秒に増やすと、stale_rate はどう変化するか

## Agent summary

The agent wrote this summary. Every number in it must match the Results table below,
which is computed from `results.json` and the raw output.

**結論:** BlockSimで平均伝播遅延を0.42秒から60秒に上げると、ステール率は平均約0.036%から約5.4%に増えました。約150倍です。測った範囲では、遅延にほぼ比例して増えています。

**実行内容:** プラン版 `bece1f7b…` を実行しました。4つの設定それぞれで5シードを回し、全20回が完了しました。失敗やタイムアウトはありません。共通の条件は、シミュレーション時間100万秒（約1,667ブロック）、ブロック間隔600秒、ハッシュパワー [50, 20, 30]、取引なしです。

| Bdelay | stale_rate 平均 | 標準偏差 |
|---|---|---|
| 0.42秒 | 0.000361 | 0.000330 |
| 10秒 | 0.01045 | 0.00323 |
| 30秒 | 0.02726 | 0.00238 |
| 60秒 | 0.05364 | 0.00250 |

**読み取れること:** 伝播遅延がブロック間隔に比べて長くなるほど、同じ高さで競合するブロックが見つかる機会が増え、フォークが増えます。0.42秒では、シード間のばらつき（標準偏差）が平均とほぼ同じ大きさです。ステールがごくまれにしか起きないためで、この値はおおよその大きさとして見てください。

**限界:**
- BlockSimにはネットワークトポロジーがありません（BS-N1）。遅延は、ブロックごとに1つの指数分布の値として与えられます（BS-M2）。地域や帯域の違いは反映されていません。
- 難易度調整はモデル化されておらず（BS-N4）、マイナーは3者のみで、全員が正直にマイニングします。
- 各設定5シードと少ないため、特に低遅延の推定は不確かです。
- 文献は引用していません。0.42秒はBlockSimの上流デフォルト値で、60秒はご質問の値です。

## Planned versus completed runs

| Configuration | Planned | Completed | Not completed |
|---|---|---|---|
| delay_0_42 | 5 | 5 | - |
| delay_10 | 5 | 5 | - |
| delay_30 | 5 | 5 | - |
| delay_60 | 5 | 5 | - |

## Results

Each value is the mean over completed runs, with the sample standard deviation and the number of runs. Metric definitions are in `src/abc_harness/simulators/blocksim.py`.

| Configuration | stale_rate |
|---|---|
| delay_0_42 | 0.0004 ± 0.0003 (n=5) |
| delay_10 | 0.0104 ± 0.0032 (n=5) |
| delay_30 | 0.0273 ± 0.0024 (n=5) |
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
| delay_30__seed-1 | completed | 0.0274 | [stdout.txt](raw/delay_30__seed-1/stdout.txt), [stderr.txt](raw/delay_30__seed-1/stderr.txt), [result.xlsx](raw/delay_30__seed-1/result.xlsx), [SimOutput.csv](raw/delay_30__seed-1/SimOutput.csv), [Chain.csv](raw/delay_30__seed-1/Chain.csv), [Profit.csv](raw/delay_30__seed-1/Profit.csv), [InputConfig.csv](raw/delay_30__seed-1/InputConfig.csv) | [diff](changes/delay_30__seed-1.diff) |
| delay_30__seed-2 | completed | 0.0254 | [stdout.txt](raw/delay_30__seed-2/stdout.txt), [stderr.txt](raw/delay_30__seed-2/stderr.txt), [result.xlsx](raw/delay_30__seed-2/result.xlsx), [SimOutput.csv](raw/delay_30__seed-2/SimOutput.csv), [Chain.csv](raw/delay_30__seed-2/Chain.csv), [Profit.csv](raw/delay_30__seed-2/Profit.csv), [InputConfig.csv](raw/delay_30__seed-2/InputConfig.csv) | [diff](changes/delay_30__seed-2.diff) |
| delay_30__seed-3 | completed | 0.0311 | [stdout.txt](raw/delay_30__seed-3/stdout.txt), [stderr.txt](raw/delay_30__seed-3/stderr.txt), [result.xlsx](raw/delay_30__seed-3/result.xlsx), [SimOutput.csv](raw/delay_30__seed-3/SimOutput.csv), [Chain.csv](raw/delay_30__seed-3/Chain.csv), [Profit.csv](raw/delay_30__seed-3/Profit.csv), [InputConfig.csv](raw/delay_30__seed-3/InputConfig.csv) | [diff](changes/delay_30__seed-3.diff) |
| delay_30__seed-4 | completed | 0.0252 | [stdout.txt](raw/delay_30__seed-4/stdout.txt), [stderr.txt](raw/delay_30__seed-4/stderr.txt), [result.xlsx](raw/delay_30__seed-4/result.xlsx), [SimOutput.csv](raw/delay_30__seed-4/SimOutput.csv), [Chain.csv](raw/delay_30__seed-4/Chain.csv), [Profit.csv](raw/delay_30__seed-4/Profit.csv), [InputConfig.csv](raw/delay_30__seed-4/InputConfig.csv) | [diff](changes/delay_30__seed-4.diff) |
| delay_30__seed-5 | completed | 0.0272 | [stdout.txt](raw/delay_30__seed-5/stdout.txt), [stderr.txt](raw/delay_30__seed-5/stderr.txt), [result.xlsx](raw/delay_30__seed-5/result.xlsx), [SimOutput.csv](raw/delay_30__seed-5/SimOutput.csv), [Chain.csv](raw/delay_30__seed-5/Chain.csv), [Profit.csv](raw/delay_30__seed-5/Profit.csv), [InputConfig.csv](raw/delay_30__seed-5/InputConfig.csv) | [diff](changes/delay_30__seed-5.diff) |
| delay_60__seed-1 | completed | 0.0539 | [stdout.txt](raw/delay_60__seed-1/stdout.txt), [stderr.txt](raw/delay_60__seed-1/stderr.txt), [result.xlsx](raw/delay_60__seed-1/result.xlsx), [SimOutput.csv](raw/delay_60__seed-1/SimOutput.csv), [Chain.csv](raw/delay_60__seed-1/Chain.csv), [Profit.csv](raw/delay_60__seed-1/Profit.csv), [InputConfig.csv](raw/delay_60__seed-1/InputConfig.csv) | [diff](changes/delay_60__seed-1.diff) |
| delay_60__seed-2 | completed | 0.0541 | [stdout.txt](raw/delay_60__seed-2/stdout.txt), [stderr.txt](raw/delay_60__seed-2/stderr.txt), [result.xlsx](raw/delay_60__seed-2/result.xlsx), [SimOutput.csv](raw/delay_60__seed-2/SimOutput.csv), [Chain.csv](raw/delay_60__seed-2/Chain.csv), [Profit.csv](raw/delay_60__seed-2/Profit.csv), [InputConfig.csv](raw/delay_60__seed-2/InputConfig.csv) | [diff](changes/delay_60__seed-2.diff) |
| delay_60__seed-3 | completed | 0.0548 | [stdout.txt](raw/delay_60__seed-3/stdout.txt), [stderr.txt](raw/delay_60__seed-3/stderr.txt), [result.xlsx](raw/delay_60__seed-3/result.xlsx), [SimOutput.csv](raw/delay_60__seed-3/SimOutput.csv), [Chain.csv](raw/delay_60__seed-3/Chain.csv), [Profit.csv](raw/delay_60__seed-3/Profit.csv), [InputConfig.csv](raw/delay_60__seed-3/InputConfig.csv) | [diff](changes/delay_60__seed-3.diff) |
| delay_60__seed-4 | completed | 0.0494 | [stdout.txt](raw/delay_60__seed-4/stdout.txt), [stderr.txt](raw/delay_60__seed-4/stderr.txt), [result.xlsx](raw/delay_60__seed-4/result.xlsx), [SimOutput.csv](raw/delay_60__seed-4/SimOutput.csv), [Chain.csv](raw/delay_60__seed-4/Chain.csv), [Profit.csv](raw/delay_60__seed-4/Profit.csv), [InputConfig.csv](raw/delay_60__seed-4/InputConfig.csv) | [diff](changes/delay_60__seed-4.diff) |
| delay_60__seed-5 | completed | 0.0560 | [stdout.txt](raw/delay_60__seed-5/stdout.txt), [stderr.txt](raw/delay_60__seed-5/stderr.txt), [result.xlsx](raw/delay_60__seed-5/result.xlsx), [SimOutput.csv](raw/delay_60__seed-5/SimOutput.csv), [Chain.csv](raw/delay_60__seed-5/Chain.csv), [Profit.csv](raw/delay_60__seed-5/Profit.csv), [InputConfig.csv](raw/delay_60__seed-5/InputConfig.csv) | [diff](changes/delay_60__seed-5.diff) |

## Reproduce

Rerun the approved plan:

```bash
uv run abc-harness run runs/20261119-170953-ddb027/plan.json
```

Recalculate a run's metrics from its raw output without the harness:

```bash
python3 scripts/recompute_metric.py runs/20261119-170953-ddb027/raw/<run_id> --nodes <NUM_OF_NODES>
```
