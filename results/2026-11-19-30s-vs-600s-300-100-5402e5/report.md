# ブロック間隔 30s vs 600s のオーファン率比較 (300ノード, 100ブロック)

- Task: `20261119-122555-5402e5`
- Status: **completed** (all planned simulation runs completed)
- Plan version: `c340fb5e9cac500d5972a0ba41c1daa7126da0c82cc25130386df433f94cf57c`
- Simulator: simblock at `8a1285aa37b832385b0be2ae6f804885a4a7031f`
- Execution image: `abc-harness-sim:simblock-8a1285a` (`sha256:3a153098e01f41f70abbfca2a4f99c0ad720575fdfb336f2561d5809b1a51343`)
- Active runtime: 70.0s; waiting for the researcher: 0.0s
- Researcher's request: SimBlock で 300 ノード、100 ブロックのとき、ブロック間隔 30 秒は 600 秒よりオーファン率が高くなりますか？ 中文回答也可以。

Question: SimBlock で 300 ノード、100 ブロックのとき、ブロック間隔 30 秒は 600 秒よりオーファン率が高くなるか？

## Agent summary

The agent wrote this summary. Every number in it must match the Results table below,
which is computed from `results.json` and the raw output.

はい、30 秒間隔のほうがオーファン率ははっきり高くなりました。

**実行したもの**
- プラン `c340fb5e…f57c` は承認済みです。
- 条件は 300 ノード、100 ブロックで、ブロック間隔だけを変えました。それ以外のパラメータは SimBlock 標準のままです。
- 各条件 10 seed で、計 20 run がすべて完了しました。失敗、タイムアウト、欠損はありません。

**結果（平均 ± 標準偏差、n=10）**

| 構成 | orphan_rate | t90_ms |
|---|---|---|
| 600 秒間隔 | 0.00099 ± 0.0031 | 2183.6 ± 98.1 |
| 30 秒間隔 | 0.0429 ± 0.0149 | 2156.5 ± 97.8 |

**読み取れること**
- 30 秒間隔のオーファン率は、600 秒間隔より 1 桁以上高い値でした。
- 90% のノードにブロックが届くまでの時間（t90）は、どちらも約 2.2 秒でほぼ同じです。伝わる速さは変わらないので、間隔が短いほど、前のブロックが届く前に次のブロックが掘られて競合が起きやすくなると考えられます。これは SimBlock のフォークのモデル（SB-M4）と合っています。

**注意点**
- 1 run が 100 ブロックだけなので、オーファンの件数はもともと少ないです。特に 600 秒間隔の値は標準偏差が平均より大きく、推定精度は低めです。
- 有意差の検定はしていません。
- 想定しているのは正直なマイニングだけです（SB-N1）。ネットワークのつながり方、帯域、遅延は SimBlock の設定に固定されていて（SB-N3）、ブロックサイズも 535 KB の標準値のままです。ブロックサイズやノード数が変われば、差の大きさも変わる可能性があります。

如需中文版本，请告诉我。

## Planned versus completed runs

| Configuration | Planned | Completed | Not completed |
|---|---|---|---|
| interval_600s | 10 | 10 | - |
| interval_30s | 10 | 10 | - |

## Results

Each value is the mean over completed runs, with the sample standard deviation and the number of runs. Metric definitions are in `src/abc_harness/simulators/simblock.py`.

| Configuration | orphan_rate | t90_ms |
|---|---|---|
| interval_600s | 0.0010 ± 0.0031 (n=10) | 2183.6 ± 98.1 (n=10) |
| interval_30s | 0.0429 ± 0.0149 (n=10) | 2156.5 ± 97.8 (n=10) |

## Simulation runs

| Run | Status | orphan_rate | t90_ms | Raw output | Changes |
|---|---|---|---|---|---|
| interval_600s__seed-1 | completed | 0.0000 | 2161.4 | [stdout.txt](raw/interval_600s__seed-1/stdout.txt), [stderr.txt](raw/interval_600s__seed-1/stderr.txt), [blockList.txt](raw/interval_600s__seed-1/blockList.txt), [static.json](raw/interval_600s__seed-1/static.json) | [diff](changes/interval_600s__seed-1.diff) |
| interval_600s__seed-2 | completed | 0.0000 | 2194.1 | [stdout.txt](raw/interval_600s__seed-2/stdout.txt), [stderr.txt](raw/interval_600s__seed-2/stderr.txt), [blockList.txt](raw/interval_600s__seed-2/blockList.txt), [static.json](raw/interval_600s__seed-2/static.json) | [diff](changes/interval_600s__seed-2.diff) |
| interval_600s__seed-3 | completed | 0.0000 | 2176.0 | [stdout.txt](raw/interval_600s__seed-3/stdout.txt), [stderr.txt](raw/interval_600s__seed-3/stderr.txt), [blockList.txt](raw/interval_600s__seed-3/blockList.txt), [static.json](raw/interval_600s__seed-3/static.json) | [diff](changes/interval_600s__seed-3.diff) |
| interval_600s__seed-4 | completed | 0.0000 | 2242.3 | [stdout.txt](raw/interval_600s__seed-4/stdout.txt), [stderr.txt](raw/interval_600s__seed-4/stderr.txt), [blockList.txt](raw/interval_600s__seed-4/blockList.txt), [static.json](raw/interval_600s__seed-4/static.json) | [diff](changes/interval_600s__seed-4.diff) |
| interval_600s__seed-5 | completed | 0.0000 | 2213.6 | [stdout.txt](raw/interval_600s__seed-5/stdout.txt), [stderr.txt](raw/interval_600s__seed-5/stderr.txt), [blockList.txt](raw/interval_600s__seed-5/blockList.txt), [static.json](raw/interval_600s__seed-5/static.json) | [diff](changes/interval_600s__seed-5.diff) |
| interval_600s__seed-6 | completed | 0.0099 | 2067.9 | [stdout.txt](raw/interval_600s__seed-6/stdout.txt), [stderr.txt](raw/interval_600s__seed-6/stderr.txt), [blockList.txt](raw/interval_600s__seed-6/blockList.txt), [static.json](raw/interval_600s__seed-6/static.json) | [diff](changes/interval_600s__seed-6.diff) |
| interval_600s__seed-7 | completed | 0.0000 | 2125.5 | [stdout.txt](raw/interval_600s__seed-7/stdout.txt), [stderr.txt](raw/interval_600s__seed-7/stderr.txt), [blockList.txt](raw/interval_600s__seed-7/blockList.txt), [static.json](raw/interval_600s__seed-7/static.json) | [diff](changes/interval_600s__seed-7.diff) |
| interval_600s__seed-8 | completed | 0.0000 | 2373.0 | [stdout.txt](raw/interval_600s__seed-8/stdout.txt), [stderr.txt](raw/interval_600s__seed-8/stderr.txt), [blockList.txt](raw/interval_600s__seed-8/blockList.txt), [static.json](raw/interval_600s__seed-8/static.json) | [diff](changes/interval_600s__seed-8.diff) |
| interval_600s__seed-9 | completed | 0.0000 | 2253.9 | [stdout.txt](raw/interval_600s__seed-9/stdout.txt), [stderr.txt](raw/interval_600s__seed-9/stderr.txt), [blockList.txt](raw/interval_600s__seed-9/blockList.txt), [static.json](raw/interval_600s__seed-9/static.json) | [diff](changes/interval_600s__seed-9.diff) |
| interval_600s__seed-10 | completed | 0.0000 | 2028.6 | [stdout.txt](raw/interval_600s__seed-10/stdout.txt), [stderr.txt](raw/interval_600s__seed-10/stderr.txt), [blockList.txt](raw/interval_600s__seed-10/blockList.txt), [static.json](raw/interval_600s__seed-10/static.json) | [diff](changes/interval_600s__seed-10.diff) |
| interval_30s__seed-1 | completed | 0.0385 | 2067.6 | [stdout.txt](raw/interval_30s__seed-1/stdout.txt), [stderr.txt](raw/interval_30s__seed-1/stderr.txt), [blockList.txt](raw/interval_30s__seed-1/blockList.txt), [static.json](raw/interval_30s__seed-1/static.json) | [diff](changes/interval_30s__seed-1.diff) |
| interval_30s__seed-2 | completed | 0.0476 | 2270.7 | [stdout.txt](raw/interval_30s__seed-2/stdout.txt), [stderr.txt](raw/interval_30s__seed-2/stderr.txt), [blockList.txt](raw/interval_30s__seed-2/blockList.txt), [static.json](raw/interval_30s__seed-2/static.json) | [diff](changes/interval_30s__seed-2.diff) |
| interval_30s__seed-3 | completed | 0.0291 | 2080.5 | [stdout.txt](raw/interval_30s__seed-3/stdout.txt), [stderr.txt](raw/interval_30s__seed-3/stderr.txt), [blockList.txt](raw/interval_30s__seed-3/blockList.txt), [static.json](raw/interval_30s__seed-3/static.json) | [diff](changes/interval_30s__seed-3.diff) |
| interval_30s__seed-4 | completed | 0.0388 | 2164.2 | [stdout.txt](raw/interval_30s__seed-4/stdout.txt), [stderr.txt](raw/interval_30s__seed-4/stderr.txt), [blockList.txt](raw/interval_30s__seed-4/blockList.txt), [static.json](raw/interval_30s__seed-4/static.json) | [diff](changes/interval_30s__seed-4.diff) |
| interval_30s__seed-5 | completed | 0.0476 | 2106.2 | [stdout.txt](raw/interval_30s__seed-5/stdout.txt), [stderr.txt](raw/interval_30s__seed-5/stderr.txt), [blockList.txt](raw/interval_30s__seed-5/blockList.txt), [static.json](raw/interval_30s__seed-5/static.json) | [diff](changes/interval_30s__seed-5.diff) |
| interval_30s__seed-6 | completed | 0.0196 | 2066.8 | [stdout.txt](raw/interval_30s__seed-6/stdout.txt), [stderr.txt](raw/interval_30s__seed-6/stderr.txt), [blockList.txt](raw/interval_30s__seed-6/blockList.txt), [static.json](raw/interval_30s__seed-6/static.json) | [diff](changes/interval_30s__seed-6.diff) |
| interval_30s__seed-7 | completed | 0.0741 | 2263.6 | [stdout.txt](raw/interval_30s__seed-7/stdout.txt), [stderr.txt](raw/interval_30s__seed-7/stderr.txt), [blockList.txt](raw/interval_30s__seed-7/blockList.txt), [static.json](raw/interval_30s__seed-7/static.json) | [diff](changes/interval_30s__seed-7.diff) |
| interval_30s__seed-8 | completed | 0.0388 | 2323.0 | [stdout.txt](raw/interval_30s__seed-8/stdout.txt), [stderr.txt](raw/interval_30s__seed-8/stderr.txt), [blockList.txt](raw/interval_30s__seed-8/blockList.txt), [static.json](raw/interval_30s__seed-8/static.json) | [diff](changes/interval_30s__seed-8.diff) |
| interval_30s__seed-9 | completed | 0.0566 | 2163.2 | [stdout.txt](raw/interval_30s__seed-9/stdout.txt), [stderr.txt](raw/interval_30s__seed-9/stderr.txt), [blockList.txt](raw/interval_30s__seed-9/blockList.txt), [static.json](raw/interval_30s__seed-9/static.json) | [diff](changes/interval_30s__seed-9.diff) |
| interval_30s__seed-10 | completed | 0.0385 | 2059.1 | [stdout.txt](raw/interval_30s__seed-10/stdout.txt), [stderr.txt](raw/interval_30s__seed-10/stderr.txt), [blockList.txt](raw/interval_30s__seed-10/blockList.txt), [static.json](raw/interval_30s__seed-10/static.json) | [diff](changes/interval_30s__seed-10.diff) |

## Reproduce

Rerun the approved plan:

```bash
uv run abc-harness run runs/20261119-122555-5402e5/plan.json
```

Recalculate a run's metrics from its raw output without the harness:

```bash
python3 scripts/recompute_metric.py runs/20261119-122555-5402e5/raw/<run_id> --nodes <NUM_OF_NODES>
```
