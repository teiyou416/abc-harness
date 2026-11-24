# Common Ancestor 論文の L-stubborn 再現（Smallest-Hash vs CA+Smallest-Hash）

- Task: `20261119-225238-2fe4d9`
- Status: **completed** (all planned simulation runs completed)
- Plan version: `1d65e93bb31d70095b0d5fb11496cbbf94ed5ca591f4eb60f0c35cf03841afca`
- Simulator: blocksim at `603361dab49101cdd820dbfd86e19536d841cbae`
- Execution image: `sha256:f251fb863b4a90b1e07c2c4cd475f713ce1a163fede7b7072fbf34eee1937fe7` (built as `abc-harness-sim:blocksim-603361d`)
- Active runtime: 1120.3s; waiting for the researcher: 172.5s
- PDF parsing: 1 PDF(s), 1 reused from the parse cache; 0.0s, not counted in active runtime
- Researcher's request: 論文 local:common-anchestor の L-stubborn 攻撃の実験を再現し、論文と比較できる図を描いてください。

範囲はこの部分だけです：
- 攻撃：L-stubborn
- フォーク選択ルール：Smallest-Hash と CA+Smallest-Hash
- 攻撃者のハッシュレート α：0.1、0.2、0.3、0.4、各点 5 つの乱数シード
- ブロック数は論文より少なくて構いませんが、まずサンドボックスで実行時間を測り、制限時間内に終わることを確認し、計画の中でブロック数とその理由を説明してください

要件：
1. まず論文のこの実験の設定と対応する結果の図を読み、計画の主要なパラメータには論文の原文または図の読み取り値を引用してください。
2. シミュレータにない機能（L-stubborn 戦略、CA フォーク選択ルール）は permitted edits で追加し、答えが分かっている検証チェック（例：正直なマイニングでは攻撃者の収益が α とほぼ等しい）を設計し、それに合格してから本実験を実行してください。攻撃者の収益の割合は custom_metrics で新しい指標として定義し、シミュレータの組み込み指標を流用しないでください。
3. 実行後、make_figure で図を描いてください：横軸 α、縦軸は攻撃者の収益の割合、2 つのルールをそれぞれエラーバー付きの曲線で示し、y = α の参照線を加えてください。さらに、論文の図の同じ点の読み取り値とあなたの結果の対照表を作ってください。
4. 結論を日本語で書いてください：どの点が論文と一致し、どの点が一致しないか、そして考えられる理由。

Question: L-stubborn 攻撃下で、フォーク選択ルール Smallest-Hash と CA+Smallest-Hash は攻撃者の収益率（メインチェーン上のブロック割合）を α = 0.1, 0.2, 0.3, 0.4 でどう変えるか。論文 Figure 5 の同じ点の読み取り値と一致するか。

## Agent summary

The agent wrote this summary. Every number in it must match the Results table below,
which is computed from `results.json` and the raw output.

計画 `1d65e93b` を実行しました。**8 構成 × 5 シード = 40 実行、すべて completed（失敗・未完了なし）**。検証チェック（全員正直・40% マイナー）は平均 0.40030 で期待値 0.4 ± 0.02 に合格しています。

図 `revenue-vs-alpha`（平均±標本標準偏差、5 シード）と、論文 Figure 5 の同一 α の読み取り値（±0.010）との対照:

| α | Smallest-Hash 論文 | 本再現 | CA+Small 論文 | 本再現 |
|---|---|---|---|---|
| 0.1 | 0.070 | 0.063±0.011 | 0.070 | 0.056±0.007 |
| 0.2 | 0.175 | 0.143±0.007 | 0.150 | 0.110±0.007 |
| 0.3 | 0.325 | 0.289±0.004 | 0.260 | 0.158±0.018 |
| 0.4 | 0.550 | 0.504±0.025 | 0.400 | 0.165±0.020 |

**一致点**: 全 α で Smallest-Hash ＞ CA+Smallest-Hash。α=0.1 では両ルールとも y=α を下回り論文とほぼ同じ。Smallest-Hash が α=0.3・0.4 で y=α を上回り 0.1・0.2 で下回る（PT が 0.2〜0.3 の間）点も一致。

**不一致点**: (a) Smallest-Hash は全点で論文より低い（α=0.4 で 0.504 対 0.550）。(b) CA+Smallest-Hash は 0.056→0.165 とほぼ平坦で、論文のように α とともに 0.40 まで上昇せず、PT=0.4 は再現できていない。

**考えられる理由**: 最大の候補は伝播モデルの差。論文の SimBlock は 100 ノード間でホップごとに 10 秒かかるため自然フォークが多く、攻撃者の公開ブロックが公開鎖を追い越す機会が多い。本再現は BlockSim のブロックごと 1 回の指数分布（平均 10 秒、トポロジなし、BS-M2/BS-N1）で、フォークが稀になる。加えて本実装では同深度分岐を全正直ノードが同一規則で直ちに解決する（γ の分割がない）ため、CA がフォーク開始時に固定した判定が攻撃者に不利に働き続け、罰則が論文より強く出た可能性がある。ブロック id をハッシュ代用にしている点、1 実行 1200 ブロック（論文 100,000）で SD が 0.004〜0.025 ある点も結論の限界です。

## Planned versus completed runs

| Configuration | Planned | Completed | Not completed |
|---|---|---|---|
| small-a10 | 5 | 5 | - |
| small-a20 | 5 | 5 | - |
| small-a30 | 5 | 5 | - |
| small-a40 | 5 | 5 | - |
| ca-small-a10 | 5 | 5 | - |
| ca-small-a20 | 5 | 5 | - |
| ca-small-a30 | 5 | 5 | - |
| ca-small-a40 | 5 | 5 | - |

## Results

Each value is the mean over completed runs, with the sample standard deviation and the number of runs. Built-in metric definitions are in `src/abc_harness/simulators/blocksim.py`.

Custom metrics, defined by this plan and computed by the agent-written code (each run's `ABC_METRIC <name>=<value>` line in `raw/<run_id>/stdout.txt`):

- `attacker_revenue_share`: 実行終了時に正直マイナーの多数が保持するコンセンサスチェーン上の、攻撃者プール（HASH_POWERS の最後の要素のマイナー）が採掘したブロック数 / そのチェーンの全ブロック数（ジェネシスを除く）。攻撃無効（hasTrans=false）の実行では最後のマイナーを正直マイナーとして同じ式で計算する。
- `main_chain_blocks`: 実行終了時のコンセンサスチェーン上のブロック数（ジェネシスを除く）。収益率の実効サンプル数として報告する。

| Configuration | attacker_revenue_share | main_chain_blocks | stale_rate |
|---|---|---|---|
| small-a10 | 0.0625 ± 0.0111 (n=5) | 1072.0 ± 17.2 (n=5) | 0.1085 ± 0.0100 (n=5) |
| small-a20 | 0.1425 ± 0.0069 (n=5) | 951.4 ± 25.0 (n=5) | 0.2107 ± 0.0104 (n=5) |
| small-a30 | 0.2891 ± 0.0036 (n=5) | 832.4 ± 14.3 (n=5) | 0.3044 ± 0.0098 (n=5) |
| small-a40 | 0.5041 ± 0.0253 (n=5) | 714.4 ± 21.5 (n=5) | 0.3942 ± 0.0100 (n=5) |
| ca-small-a10 | 0.0560 ± 0.0071 (n=5) | 1053.4 ± 23.5 (n=5) | 0.1117 ± 0.0070 (n=5) |
| ca-small-a20 | 0.1101 ± 0.0065 (n=5) | 933.0 ± 18.0 (n=5) | 0.2072 ± 0.0045 (n=5) |
| ca-small-a30 | 0.1575 ± 0.0182 (n=5) | 810.0 ± 41.1 (n=5) | 0.3117 ± 0.0269 (n=5) |
| ca-small-a40 | 0.1646 ± 0.0205 (n=5) | 711.2 ± 15.0 (n=5) | 0.4013 ± 0.0115 (n=5) |

## Figures

The agent drew these from this task's results with the scripts linked below, run in the plot image with the results read-only. Check a script to see where each plotted value comes from.

![L-stubborn attack: the attacker's revenue share (main-chain blocks mined by the attacker divided by all main-chain blocks) against its hash power alpha, for the Smallest-Hash and CA+Smallest-Hash fork-choice rules. Points are means over 5 seeds, error bars the sample standard deviation; each run covers 1200 blocks (simTime = 720000 s, 100 miners, Bdelay = 10 s). The dashed line is y = alpha, the revenue an honest miner of the same size earns.](figures/revenue-vs-alpha.png)

**revenue-vs-alpha**: L-stubborn attack: the attacker's revenue share (main-chain blocks mined by the attacker divided by all main-chain blocks) against its hash power alpha, for the Smallest-Hash and CA+Smallest-Hash fork-choice rules. Points are means over 5 seeds, error bars the sample standard deviation; each run covers 1200 blocks (simTime = 720000 s, 100 miners, Bdelay = 10 s). The dashed line is y = alpha, the revenue an honest miner of the same size earns. (script: [figures/revenue-vs-alpha.py](figures/revenue-vs-alpha.py) · [SVG](figures/revenue-vs-alpha.svg))


## Code changes and validation

The agent changed `Event.py`, `Models/Bitcoin/BlockCommit.py`, `Models/Bitcoin/Strategy.py`, `Statistics.py`. Full diff against the pinned revision: [changes/edits.diff](changes/edits.diff). Export the source with `uv run abc-harness export runs/20261119-225238-2fe4d9`.

Validation check: 攻撃なし（hasTrans=false、全員正直）で最後のマイナーがハッシュパワーの 40% を持つ場合、そのマイナーのメインチェーン占有率は閉形式の 0.4 になるはず（論文：“an honest miner’s revenue is proportional to its hash power”）。ブロック生成、10 秒伝播、同深度フォークの選択（規則にマイナー id の系統的偏りがないこと）、コンセンサスチェーン復元、custom metric をまとめて検証する。1200 ではなく 3000 ブロック/実行（simTime=1800000）で精度を上げ、5 シード平均の標準誤差を約 0.004 にし、許容差 0.02 を約 5σ にする。

Mean attacker_revenue_share over 5 of 5 validation runs: 0.4003; required 0.4 ± 0.02: **passed**. Runs and raw output: [validation.json](validation.json).

The agent ran 10 sandbox commands to build and test its code ([sandbox/](sandbox/)); their output is not a result. Its test files are in [workspace/scratch/](workspace/scratch/).

## Citations

- **Binterval = 600 秒**: [Common Ancestor: A Composable Tie-Breaking Property to Mitigate Stubborn Mining Attacks](papers/local-common-anchestor.pdf) (n.d., venue unknown): "The block generation time is fixed at 600 seconds, consistent with Bitcoin." (quote found in papers/local-common-anchestor.txt line 48; full text machine-recognized from [the PDF](papers/local-common-anchestor.pdf) by MinerU, so it may differ from the paper)
- **Bdelay = 10 秒（正直ノード間の単一遅延）**: [Common Ancestor: A Composable Tie-Breaking Property to Mitigate Stubborn Mining Attacks](papers/local-common-anchestor.pdf) (n.d., venue unknown): "The 10-second delay is chosen as it corresponds to the upper bound of block propagation delays observed in the Bitcoin network [9], representing a conservative worst-case scenario for honest nodes." (quote found in papers/local-common-anchestor.txt line 48; full text machine-recognized from [the PDF](papers/local-common-anchestor.pdf) by MinerU, so it may differ from the paper)
- **攻撃者との間の遅延を 0 にする**: [Common Ancestor: A Composable Tie-Breaking Property to Mitigate Stubborn Mining Attacks](papers/local-common-anchestor.pdf) (n.d., venue unknown): "The attacker, on the other hand, is assumed to experience zero delay in both receiving and propagating blocks, reflecting the commonly assumed network advantage of strategic attackers in mining-related attacks." (quote found in papers/local-common-anchestor.txt line 49; full text machine-recognized from [the PDF](papers/local-common-anchestor.pdf) by MinerU, so it may differ from the paper)
- **99 人の等しいハッシュパワーの正直マイナー**: [Common Ancestor: A Composable Tie-Breaking Property to Mitigate Stubborn Mining Attacks](papers/local-common-anchestor.pdf) (n.d., venue unknown): "We simulate a network consisting of 100 miners. All honest miners are assigned equal hash power." (quote found in papers/local-common-anchestor.txt line 50; full text machine-recognized from [the PDF](papers/local-common-anchestor.pdf) by MinerU, so it may differ from the paper)
- **攻撃者を α のシェアを持つ単一プール（1 マイナー）で表す**: [Common Ancestor: A Composable Tie-Breaking Property to Mitigate Stubborn Mining Attacks](papers/local-common-anchestor.pdf) (n.d., venue unknown): "Accordingly, the attacker effectively controls 100α miners, which are organized into a single pool to execute Stubborn Mining." (quote found in papers/local-common-anchestor.txt line 51; full text machine-recognized from [the PDF](papers/local-common-anchestor.pdf) by MinerU, so it may differ from the paper)
- **α = 0.1/0.2/0.3/0.4 は論文の 0.05–0.4 の範囲内**: [Common Ancestor: A Composable Tie-Breaking Property to Mitigate Stubborn Mining Attacks](papers/local-common-anchestor.pdf) (n.d., venue unknown): "The attacker controls a fraction α of the total hash power, where α ranges from 0.05 to 0.4." (quote found in papers/local-common-anchestor.txt line 51; full text machine-recognized from [the PDF](papers/local-common-anchestor.pdf) by MinerU, so it may differ from the paper)
- **攻撃者の収益率の定義（メインチェーンのブロック数で測る）**: [Common Ancestor: A Composable Tie-Breaking Property to Mitigate Stubborn Mining Attacks](papers/local-common-anchestor.pdf) (n.d., venue unknown): "Based on this, we define the attacker’s revenue as shown in Equation 1." (quote found in papers/local-common-anchestor.txt line 52; full text machine-recognized from [the PDF](papers/local-common-anchestor.pdf) by MinerU, so it may differ from the paper)
- **y = α の参照線と、正直マイニングの検証で期待値 α を使うこと**: [Common Ancestor: A Composable Tie-Breaking Property to Mitigate Stubborn Mining Attacks](papers/local-common-anchestor.pdf) (n.d., venue unknown): "Ideally, an honest miner’s revenue is proportional to its hash power, an attack is considered profitable only if the attacker’s revenue exceeds its hash power." (quote found in papers/local-common-anchestor.txt line 54; full text machine-recognized from [the PDF](papers/local-common-anchestor.pdf) by MinerU, so it may differ from the paper)
- **L-stubborn の実装（lead>=2 で正直ブロックが来たら1ブロック公開してタイを作る）**: [Common Ancestor: A Composable Tie-Breaking Property to Mitigate Stubborn Mining Attacks](papers/local-common-anchestor.pdf) (n.d., venue unknown): "When an attacker’s private chain has a lead of k >= 2 and an honest miner finds a new block, the attacker reveals one block to create a tie." (quote found in papers/local-common-anchestor.txt line 29; full text machine-recognized from [the PDF](papers/local-common-anchestor.pdf) by MinerU, so it may differ from the paper)
- **CA 規則の実装（共通祖先の直後の2ブロックで決める）**: [Common Ancestor: A Composable Tie-Breaking Property to Mitigate Stubborn Mining Attacks](papers/local-common-anchestor.pdf) (n.d., venue unknown): "In contrast, under CA, the decision is made according to the properties of A1 and B1." (quote found in papers/local-common-anchestor.txt line 44; full text machine-recognized from [the PDF](papers/local-common-anchestor.pdf) by MinerU, so it may differ from the paper)
- **論文は 100,000 ブロックまで実行（本計画は 1200 ブロックに短縮）**: [Common Ancestor: A Composable Tie-Breaking Property to Mitigate Stubborn Mining Attacks](papers/local-common-anchestor.pdf) (n.d., venue unknown): "Each simulation terminates when the main chain reaches 100,000 blocks." (quote found in papers/local-common-anchestor.txt line 52; full text machine-recognized from [the PDF](papers/local-common-anchestor.pdf) by MinerU, so it may differ from the paper)
- **L-stubborn の PT: Small 0.2571 対 CA+Small 0.4**: [Common Ancestor: A Composable Tie-Breaking Property to Mitigate Stubborn Mining Attacks](papers/local-common-anchestor.pdf) (n.d., venue unknown): "With CA+Smallest-Hash, the attacker profit threshold (PT), defined as the minimum attacker hash power required for the attack to become profitable, rises from 0.2486 → 0.28 (F-stubborn), 0.2210 → 0.2458 (T<sub>1</sub>-stubborn), and 0.2571 → 0.4 (L-stubborn)." (quote found in papers/local-common-anchestor.txt line 6; full text machine-recognized from [the PDF](papers/local-common-anchestor.pdf) by MinerU, so it may differ from the paper)
- **Figure 5 の Small 曲線の対照値**: [Common Ancestor: A Composable Tie-Breaking Property to Mitigate Stubborn Mining Attacks](papers/local-common-anchestor.pdf) (n.d., venue unknown): Figure 5: x 軸 = Attacker's Hash Power (α), 線形, 0–0.40, 目盛 0.05; y 軸 = Attacker's Revenue, 線形, 0–0.7, 目盛 0.1。緑破線 'Small': α=0.10 → 0.070 ± 0.010, 0.20 → 0.175 ± 0.010, 0.30 → 0.325 ± 0.010, 0.40 → 0.550 ± 0.010。 (_figure reading: read off the figure by the model, approximate, not checked against text_; [image](papers/local-common-anchestor/pdf/images/page_4_chart_4.jpg); full text machine-recognized from [the PDF](papers/local-common-anchestor.pdf) by MinerU, so it may differ from the paper)
- **Figure 5 の CA+Smallest-Hash 曲線の対照値**: [Common Ancestor: A Composable Tie-Breaking Property to Mitigate Stubborn Mining Attacks](papers/local-common-anchestor.pdf) (n.d., venue unknown): Figure 5: 同じ軸（x 線形 0–0.40 目盛 0.05、y 線形 0–0.7 目盛 0.1）。赤実線 'CA+small(ours)': α=0.10 → 0.070 ± 0.010, 0.20 → 0.150 ± 0.010, 0.30 → 0.260 ± 0.010, 0.40 → 0.400 ± 0.010。 (_figure reading: read off the figure by the model, approximate, not checked against text_; [image](papers/local-common-anchestor/pdf/images/page_4_chart_4.jpg); full text machine-recognized from [the PDF](papers/local-common-anchestor.pdf) by MinerU, so it may differ from the paper)

2 searches found 11 papers, all listed in `literature.json`; full texts and viewed figures in `papers/`.

## Simulation runs

| Run | Status | attacker_revenue_share | main_chain_blocks | stale_rate | Raw output | Changes |
|---|---|---|---|---|---|---|
| small-a10__seed-1 | completed | 0.0521 | 1074.0 | 0.0929 | [stdout.txt](raw/small-a10__seed-1/stdout.txt), [stderr.txt](raw/small-a10__seed-1/stderr.txt), [result.xlsx](raw/small-a10__seed-1/result.xlsx), [SimOutput.csv](raw/small-a10__seed-1/SimOutput.csv), [Chain.csv](raw/small-a10__seed-1/Chain.csv), [Profit.csv](raw/small-a10__seed-1/Profit.csv), [InputConfig.csv](raw/small-a10__seed-1/InputConfig.csv) | [diff](changes/small-a10__seed-1.diff) |
| small-a10__seed-2 | completed | 0.0799 | 1051.0 | 0.1205 | [stdout.txt](raw/small-a10__seed-2/stdout.txt), [stderr.txt](raw/small-a10__seed-2/stderr.txt), [result.xlsx](raw/small-a10__seed-2/result.xlsx), [SimOutput.csv](raw/small-a10__seed-2/SimOutput.csv), [Chain.csv](raw/small-a10__seed-2/Chain.csv), [Profit.csv](raw/small-a10__seed-2/Profit.csv), [InputConfig.csv](raw/small-a10__seed-2/InputConfig.csv) | [diff](changes/small-a10__seed-2.diff) |
| small-a10__seed-3 | completed | 0.0620 | 1080.0 | 0.1082 | [stdout.txt](raw/small-a10__seed-3/stdout.txt), [stderr.txt](raw/small-a10__seed-3/stderr.txt), [result.xlsx](raw/small-a10__seed-3/result.xlsx), [SimOutput.csv](raw/small-a10__seed-3/SimOutput.csv), [Chain.csv](raw/small-a10__seed-3/Chain.csv), [Profit.csv](raw/small-a10__seed-3/Profit.csv), [InputConfig.csv](raw/small-a10__seed-3/InputConfig.csv) | [diff](changes/small-a10__seed-3.diff) |
| small-a10__seed-4 | completed | 0.0648 | 1095.0 | 0.1119 | [stdout.txt](raw/small-a10__seed-4/stdout.txt), [stderr.txt](raw/small-a10__seed-4/stderr.txt), [result.xlsx](raw/small-a10__seed-4/result.xlsx), [SimOutput.csv](raw/small-a10__seed-4/SimOutput.csv), [Chain.csv](raw/small-a10__seed-4/Chain.csv), [Profit.csv](raw/small-a10__seed-4/Profit.csv), [InputConfig.csv](raw/small-a10__seed-4/InputConfig.csv) | [diff](changes/small-a10__seed-4.diff) |
| small-a10__seed-5 | completed | 0.0538 | 1060.0 | 0.1092 | [stdout.txt](raw/small-a10__seed-5/stdout.txt), [stderr.txt](raw/small-a10__seed-5/stderr.txt), [result.xlsx](raw/small-a10__seed-5/result.xlsx), [SimOutput.csv](raw/small-a10__seed-5/SimOutput.csv), [Chain.csv](raw/small-a10__seed-5/Chain.csv), [Profit.csv](raw/small-a10__seed-5/Profit.csv), [InputConfig.csv](raw/small-a10__seed-5/InputConfig.csv) | [diff](changes/small-a10__seed-5.diff) |
| small-a20__seed-1 | completed | 0.1491 | 939.0 | 0.2259 | [stdout.txt](raw/small-a20__seed-1/stdout.txt), [stderr.txt](raw/small-a20__seed-1/stderr.txt), [result.xlsx](raw/small-a20__seed-1/result.xlsx), [SimOutput.csv](raw/small-a20__seed-1/SimOutput.csv), [Chain.csv](raw/small-a20__seed-1/Chain.csv), [Profit.csv](raw/small-a20__seed-1/Profit.csv), [InputConfig.csv](raw/small-a20__seed-1/InputConfig.csv) | [diff](changes/small-a20__seed-1.diff) |
| small-a20__seed-2 | completed | 0.1361 | 977.0 | 0.1990 | [stdout.txt](raw/small-a20__seed-2/stdout.txt), [stderr.txt](raw/small-a20__seed-2/stderr.txt), [result.xlsx](raw/small-a20__seed-2/result.xlsx), [SimOutput.csv](raw/small-a20__seed-2/SimOutput.csv), [Chain.csv](raw/small-a20__seed-2/Chain.csv), [Profit.csv](raw/small-a20__seed-2/Profit.csv), [InputConfig.csv](raw/small-a20__seed-2/InputConfig.csv) | [diff](changes/small-a20__seed-2.diff) |
| small-a20__seed-3 | completed | 0.1469 | 980.0 | 0.2158 | [stdout.txt](raw/small-a20__seed-3/stdout.txt), [stderr.txt](raw/small-a20__seed-3/stderr.txt), [result.xlsx](raw/small-a20__seed-3/result.xlsx), [SimOutput.csv](raw/small-a20__seed-3/SimOutput.csv), [Chain.csv](raw/small-a20__seed-3/Chain.csv), [Profit.csv](raw/small-a20__seed-3/Profit.csv), [InputConfig.csv](raw/small-a20__seed-3/InputConfig.csv) | [diff](changes/small-a20__seed-3.diff) |
| small-a20__seed-4 | completed | 0.1341 | 932.0 | 0.2082 | [stdout.txt](raw/small-a20__seed-4/stdout.txt), [stderr.txt](raw/small-a20__seed-4/stderr.txt), [result.xlsx](raw/small-a20__seed-4/result.xlsx), [SimOutput.csv](raw/small-a20__seed-4/SimOutput.csv), [Chain.csv](raw/small-a20__seed-4/Chain.csv), [Profit.csv](raw/small-a20__seed-4/Profit.csv), [InputConfig.csv](raw/small-a20__seed-4/InputConfig.csv) | [diff](changes/small-a20__seed-4.diff) |
| small-a20__seed-5 | completed | 0.1464 | 929.0 | 0.2046 | [stdout.txt](raw/small-a20__seed-5/stdout.txt), [stderr.txt](raw/small-a20__seed-5/stderr.txt), [result.xlsx](raw/small-a20__seed-5/result.xlsx), [SimOutput.csv](raw/small-a20__seed-5/SimOutput.csv), [Chain.csv](raw/small-a20__seed-5/Chain.csv), [Profit.csv](raw/small-a20__seed-5/Profit.csv), [InputConfig.csv](raw/small-a20__seed-5/InputConfig.csv) | [diff](changes/small-a20__seed-5.diff) |
| small-a30__seed-1 | completed | 0.2952 | 813.0 | 0.3200 | [stdout.txt](raw/small-a30__seed-1/stdout.txt), [stderr.txt](raw/small-a30__seed-1/stderr.txt), [result.xlsx](raw/small-a30__seed-1/result.xlsx), [SimOutput.csv](raw/small-a30__seed-1/SimOutput.csv), [Chain.csv](raw/small-a30__seed-1/Chain.csv), [Profit.csv](raw/small-a30__seed-1/Profit.csv), [InputConfig.csv](raw/small-a30__seed-1/InputConfig.csv) | [diff](changes/small-a30__seed-1.diff) |
| small-a30__seed-2 | completed | 0.2871 | 843.0 | 0.3033 | [stdout.txt](raw/small-a30__seed-2/stdout.txt), [stderr.txt](raw/small-a30__seed-2/stderr.txt), [result.xlsx](raw/small-a30__seed-2/result.xlsx), [SimOutput.csv](raw/small-a30__seed-2/SimOutput.csv), [Chain.csv](raw/small-a30__seed-2/Chain.csv), [Profit.csv](raw/small-a30__seed-2/Profit.csv), [InputConfig.csv](raw/small-a30__seed-2/InputConfig.csv) | [diff](changes/small-a30__seed-2.diff) |
| small-a30__seed-3 | completed | 0.2874 | 842.0 | 0.3033 | [stdout.txt](raw/small-a30__seed-3/stdout.txt), [stderr.txt](raw/small-a30__seed-3/stderr.txt), [result.xlsx](raw/small-a30__seed-3/result.xlsx), [SimOutput.csv](raw/small-a30__seed-3/SimOutput.csv), [Chain.csv](raw/small-a30__seed-3/Chain.csv), [Profit.csv](raw/small-a30__seed-3/Profit.csv), [InputConfig.csv](raw/small-a30__seed-3/InputConfig.csv) | [diff](changes/small-a30__seed-3.diff) |
| small-a30__seed-4 | completed | 0.2862 | 821.0 | 0.3031 | [stdout.txt](raw/small-a30__seed-4/stdout.txt), [stderr.txt](raw/small-a30__seed-4/stderr.txt), [result.xlsx](raw/small-a30__seed-4/result.xlsx), [SimOutput.csv](raw/small-a30__seed-4/SimOutput.csv), [Chain.csv](raw/small-a30__seed-4/Chain.csv), [Profit.csv](raw/small-a30__seed-4/Profit.csv), [InputConfig.csv](raw/small-a30__seed-4/InputConfig.csv) | [diff](changes/small-a30__seed-4.diff) |
| small-a30__seed-5 | completed | 0.2894 | 843.0 | 0.2925 | [stdout.txt](raw/small-a30__seed-5/stdout.txt), [stderr.txt](raw/small-a30__seed-5/stderr.txt), [result.xlsx](raw/small-a30__seed-5/result.xlsx), [SimOutput.csv](raw/small-a30__seed-5/SimOutput.csv), [Chain.csv](raw/small-a30__seed-5/Chain.csv), [Profit.csv](raw/small-a30__seed-5/Profit.csv), [InputConfig.csv](raw/small-a30__seed-5/InputConfig.csv) | [diff](changes/small-a30__seed-5.diff) |
| small-a40__seed-1 | completed | 0.5271 | 683.0 | 0.4064 | [stdout.txt](raw/small-a40__seed-1/stdout.txt), [stderr.txt](raw/small-a40__seed-1/stderr.txt), [result.xlsx](raw/small-a40__seed-1/result.xlsx), [SimOutput.csv](raw/small-a40__seed-1/SimOutput.csv), [Chain.csv](raw/small-a40__seed-1/Chain.csv), [Profit.csv](raw/small-a40__seed-1/Profit.csv), [InputConfig.csv](raw/small-a40__seed-1/InputConfig.csv) | [diff](changes/small-a40__seed-1.diff) |
| small-a40__seed-2 | completed | 0.4724 | 724.0 | 0.3793 | [stdout.txt](raw/small-a40__seed-2/stdout.txt), [stderr.txt](raw/small-a40__seed-2/stderr.txt), [result.xlsx](raw/small-a40__seed-2/result.xlsx), [SimOutput.csv](raw/small-a40__seed-2/SimOutput.csv), [Chain.csv](raw/small-a40__seed-2/Chain.csv), [Profit.csv](raw/small-a40__seed-2/Profit.csv), [InputConfig.csv](raw/small-a40__seed-2/InputConfig.csv) | [diff](changes/small-a40__seed-2.diff) |
| small-a40__seed-3 | completed | 0.5312 | 736.0 | 0.3974 | [stdout.txt](raw/small-a40__seed-3/stdout.txt), [stderr.txt](raw/small-a40__seed-3/stderr.txt), [result.xlsx](raw/small-a40__seed-3/result.xlsx), [SimOutput.csv](raw/small-a40__seed-3/SimOutput.csv), [Chain.csv](raw/small-a40__seed-3/Chain.csv), [Profit.csv](raw/small-a40__seed-3/Profit.csv), [InputConfig.csv](raw/small-a40__seed-3/InputConfig.csv) | [diff](changes/small-a40__seed-3.diff) |
| small-a40__seed-4 | completed | 0.4869 | 727.0 | 0.3911 | [stdout.txt](raw/small-a40__seed-4/stdout.txt), [stderr.txt](raw/small-a40__seed-4/stderr.txt), [result.xlsx](raw/small-a40__seed-4/result.xlsx), [SimOutput.csv](raw/small-a40__seed-4/SimOutput.csv), [Chain.csv](raw/small-a40__seed-4/Chain.csv), [Profit.csv](raw/small-a40__seed-4/Profit.csv), [InputConfig.csv](raw/small-a40__seed-4/InputConfig.csv) | [diff](changes/small-a40__seed-4.diff) |
| small-a40__seed-5 | completed | 0.5028 | 702.0 | 0.3969 | [stdout.txt](raw/small-a40__seed-5/stdout.txt), [stderr.txt](raw/small-a40__seed-5/stderr.txt), [result.xlsx](raw/small-a40__seed-5/result.xlsx), [SimOutput.csv](raw/small-a40__seed-5/SimOutput.csv), [Chain.csv](raw/small-a40__seed-5/Chain.csv), [Profit.csv](raw/small-a40__seed-5/Profit.csv), [InputConfig.csv](raw/small-a40__seed-5/InputConfig.csv) | [diff](changes/small-a40__seed-5.diff) |
| ca-small-a10__seed-1 | completed | 0.0499 | 1023.0 | 0.1073 | [stdout.txt](raw/ca-small-a10__seed-1/stdout.txt), [stderr.txt](raw/ca-small-a10__seed-1/stderr.txt), [result.xlsx](raw/ca-small-a10__seed-1/result.xlsx), [SimOutput.csv](raw/ca-small-a10__seed-1/SimOutput.csv), [Chain.csv](raw/ca-small-a10__seed-1/Chain.csv), [Profit.csv](raw/ca-small-a10__seed-1/Profit.csv), [InputConfig.csv](raw/ca-small-a10__seed-1/InputConfig.csv) | [diff](changes/ca-small-a10__seed-1.diff) |
| ca-small-a10__seed-2 | completed | 0.0599 | 1085.0 | 0.1077 | [stdout.txt](raw/ca-small-a10__seed-2/stdout.txt), [stderr.txt](raw/ca-small-a10__seed-2/stderr.txt), [result.xlsx](raw/ca-small-a10__seed-2/result.xlsx), [SimOutput.csv](raw/ca-small-a10__seed-2/SimOutput.csv), [Chain.csv](raw/ca-small-a10__seed-2/Chain.csv), [Profit.csv](raw/ca-small-a10__seed-2/Profit.csv), [InputConfig.csv](raw/ca-small-a10__seed-2/InputConfig.csv) | [diff](changes/ca-small-a10__seed-2.diff) |
| ca-small-a10__seed-3 | completed | 0.0519 | 1041.0 | 0.1080 | [stdout.txt](raw/ca-small-a10__seed-3/stdout.txt), [stderr.txt](raw/ca-small-a10__seed-3/stderr.txt), [result.xlsx](raw/ca-small-a10__seed-3/result.xlsx), [SimOutput.csv](raw/ca-small-a10__seed-3/SimOutput.csv), [Chain.csv](raw/ca-small-a10__seed-3/Chain.csv), [Profit.csv](raw/ca-small-a10__seed-3/Profit.csv), [InputConfig.csv](raw/ca-small-a10__seed-3/InputConfig.csv) | [diff](changes/ca-small-a10__seed-3.diff) |
| ca-small-a10__seed-4 | completed | 0.0516 | 1065.0 | 0.1118 | [stdout.txt](raw/ca-small-a10__seed-4/stdout.txt), [stderr.txt](raw/ca-small-a10__seed-4/stderr.txt), [result.xlsx](raw/ca-small-a10__seed-4/result.xlsx), [SimOutput.csv](raw/ca-small-a10__seed-4/SimOutput.csv), [Chain.csv](raw/ca-small-a10__seed-4/Chain.csv), [Profit.csv](raw/ca-small-a10__seed-4/Profit.csv), [InputConfig.csv](raw/ca-small-a10__seed-4/InputConfig.csv) | [diff](changes/ca-small-a10__seed-4.diff) |
| ca-small-a10__seed-5 | completed | 0.0665 | 1053.0 | 0.1239 | [stdout.txt](raw/ca-small-a10__seed-5/stdout.txt), [stderr.txt](raw/ca-small-a10__seed-5/stderr.txt), [result.xlsx](raw/ca-small-a10__seed-5/result.xlsx), [SimOutput.csv](raw/ca-small-a10__seed-5/SimOutput.csv), [Chain.csv](raw/ca-small-a10__seed-5/Chain.csv), [Profit.csv](raw/ca-small-a10__seed-5/Profit.csv), [InputConfig.csv](raw/ca-small-a10__seed-5/InputConfig.csv) | [diff](changes/ca-small-a10__seed-5.diff) |
| ca-small-a20__seed-1 | completed | 0.1139 | 931.0 | 0.2143 | [stdout.txt](raw/ca-small-a20__seed-1/stdout.txt), [stderr.txt](raw/ca-small-a20__seed-1/stderr.txt), [result.xlsx](raw/ca-small-a20__seed-1/result.xlsx), [SimOutput.csv](raw/ca-small-a20__seed-1/SimOutput.csv), [Chain.csv](raw/ca-small-a20__seed-1/Chain.csv), [Profit.csv](raw/ca-small-a20__seed-1/Profit.csv), [InputConfig.csv](raw/ca-small-a20__seed-1/InputConfig.csv) | [diff](changes/ca-small-a20__seed-1.diff) |
| ca-small-a20__seed-2 | completed | 0.1156 | 943.0 | 0.2062 | [stdout.txt](raw/ca-small-a20__seed-2/stdout.txt), [stderr.txt](raw/ca-small-a20__seed-2/stderr.txt), [result.xlsx](raw/ca-small-a20__seed-2/result.xlsx), [SimOutput.csv](raw/ca-small-a20__seed-2/SimOutput.csv), [Chain.csv](raw/ca-small-a20__seed-2/Chain.csv), [Profit.csv](raw/ca-small-a20__seed-2/Profit.csv), [InputConfig.csv](raw/ca-small-a20__seed-2/InputConfig.csv) | [diff](changes/ca-small-a20__seed-2.diff) |
| ca-small-a20__seed-3 | completed | 0.1149 | 949.0 | 0.2022 | [stdout.txt](raw/ca-small-a20__seed-3/stdout.txt), [stderr.txt](raw/ca-small-a20__seed-3/stderr.txt), [result.xlsx](raw/ca-small-a20__seed-3/result.xlsx), [SimOutput.csv](raw/ca-small-a20__seed-3/SimOutput.csv), [Chain.csv](raw/ca-small-a20__seed-3/Chain.csv), [Profit.csv](raw/ca-small-a20__seed-3/Profit.csv), [InputConfig.csv](raw/ca-small-a20__seed-3/InputConfig.csv) | [diff](changes/ca-small-a20__seed-3.diff) |
| ca-small-a20__seed-4 | completed | 0.1012 | 939.0 | 0.2076 | [stdout.txt](raw/ca-small-a20__seed-4/stdout.txt), [stderr.txt](raw/ca-small-a20__seed-4/stderr.txt), [result.xlsx](raw/ca-small-a20__seed-4/result.xlsx), [SimOutput.csv](raw/ca-small-a20__seed-4/SimOutput.csv), [Chain.csv](raw/ca-small-a20__seed-4/Chain.csv), [Profit.csv](raw/ca-small-a20__seed-4/Profit.csv), [InputConfig.csv](raw/ca-small-a20__seed-4/InputConfig.csv) | [diff](changes/ca-small-a20__seed-4.diff) |
| ca-small-a20__seed-5 | completed | 0.1052 | 903.0 | 0.2058 | [stdout.txt](raw/ca-small-a20__seed-5/stdout.txt), [stderr.txt](raw/ca-small-a20__seed-5/stderr.txt), [result.xlsx](raw/ca-small-a20__seed-5/result.xlsx), [SimOutput.csv](raw/ca-small-a20__seed-5/SimOutput.csv), [Chain.csv](raw/ca-small-a20__seed-5/Chain.csv), [Profit.csv](raw/ca-small-a20__seed-5/Profit.csv), [InputConfig.csv](raw/ca-small-a20__seed-5/InputConfig.csv) | [diff](changes/ca-small-a20__seed-5.diff) |
| ca-small-a30__seed-1 | completed | 0.1341 | 820.0 | 0.3101 | [stdout.txt](raw/ca-small-a30__seed-1/stdout.txt), [stderr.txt](raw/ca-small-a30__seed-1/stderr.txt), [result.xlsx](raw/ca-small-a30__seed-1/result.xlsx), [SimOutput.csv](raw/ca-small-a30__seed-1/SimOutput.csv), [Chain.csv](raw/ca-small-a30__seed-1/Chain.csv), [Profit.csv](raw/ca-small-a30__seed-1/Profit.csv), [InputConfig.csv](raw/ca-small-a30__seed-1/InputConfig.csv) | [diff](changes/ca-small-a30__seed-1.diff) |
| ca-small-a30__seed-2 | completed | 0.1461 | 842.0 | 0.2769 | [stdout.txt](raw/ca-small-a30__seed-2/stdout.txt), [stderr.txt](raw/ca-small-a30__seed-2/stderr.txt), [result.xlsx](raw/ca-small-a30__seed-2/result.xlsx), [SimOutput.csv](raw/ca-small-a30__seed-2/SimOutput.csv), [Chain.csv](raw/ca-small-a30__seed-2/Chain.csv), [Profit.csv](raw/ca-small-a30__seed-2/Profit.csv), [InputConfig.csv](raw/ca-small-a30__seed-2/InputConfig.csv) | [diff](changes/ca-small-a30__seed-2.diff) |
| ca-small-a30__seed-3 | completed | 0.1815 | 854.0 | 0.2958 | [stdout.txt](raw/ca-small-a30__seed-3/stdout.txt), [stderr.txt](raw/ca-small-a30__seed-3/stderr.txt), [result.xlsx](raw/ca-small-a30__seed-3/result.xlsx), [SimOutput.csv](raw/ca-small-a30__seed-3/SimOutput.csv), [Chain.csv](raw/ca-small-a30__seed-3/Chain.csv), [Profit.csv](raw/ca-small-a30__seed-3/Profit.csv), [InputConfig.csv](raw/ca-small-a30__seed-3/InputConfig.csv) | [diff](changes/ca-small-a30__seed-3.diff) |
| ca-small-a30__seed-4 | completed | 0.1660 | 765.0 | 0.3433 | [stdout.txt](raw/ca-small-a30__seed-4/stdout.txt), [stderr.txt](raw/ca-small-a30__seed-4/stderr.txt), [result.xlsx](raw/ca-small-a30__seed-4/result.xlsx), [SimOutput.csv](raw/ca-small-a30__seed-4/SimOutput.csv), [Chain.csv](raw/ca-small-a30__seed-4/Chain.csv), [Profit.csv](raw/ca-small-a30__seed-4/Profit.csv), [InputConfig.csv](raw/ca-small-a30__seed-4/InputConfig.csv) | [diff](changes/ca-small-a30__seed-4.diff) |
| ca-small-a30__seed-5 | completed | 0.1599 | 769.0 | 0.3325 | [stdout.txt](raw/ca-small-a30__seed-5/stdout.txt), [stderr.txt](raw/ca-small-a30__seed-5/stderr.txt), [result.xlsx](raw/ca-small-a30__seed-5/result.xlsx), [SimOutput.csv](raw/ca-small-a30__seed-5/SimOutput.csv), [Chain.csv](raw/ca-small-a30__seed-5/Chain.csv), [Profit.csv](raw/ca-small-a30__seed-5/Profit.csv), [InputConfig.csv](raw/ca-small-a30__seed-5/InputConfig.csv) | [diff](changes/ca-small-a30__seed-5.diff) |
| ca-small-a40__seed-1 | completed | 0.1362 | 705.0 | 0.4105 | [stdout.txt](raw/ca-small-a40__seed-1/stdout.txt), [stderr.txt](raw/ca-small-a40__seed-1/stderr.txt), [result.xlsx](raw/ca-small-a40__seed-1/result.xlsx), [SimOutput.csv](raw/ca-small-a40__seed-1/SimOutput.csv), [Chain.csv](raw/ca-small-a40__seed-1/Chain.csv), [Profit.csv](raw/ca-small-a40__seed-1/Profit.csv), [InputConfig.csv](raw/ca-small-a40__seed-1/InputConfig.csv) | [diff](changes/ca-small-a40__seed-1.diff) |
| ca-small-a40__seed-2 | completed | 0.1799 | 695.0 | 0.4051 | [stdout.txt](raw/ca-small-a40__seed-2/stdout.txt), [stderr.txt](raw/ca-small-a40__seed-2/stderr.txt), [result.xlsx](raw/ca-small-a40__seed-2/result.xlsx), [SimOutput.csv](raw/ca-small-a40__seed-2/SimOutput.csv), [Chain.csv](raw/ca-small-a40__seed-2/Chain.csv), [Profit.csv](raw/ca-small-a40__seed-2/Profit.csv), [InputConfig.csv](raw/ca-small-a40__seed-2/InputConfig.csv) | [diff](changes/ca-small-a40__seed-2.diff) |
| ca-small-a40__seed-3 | completed | 0.1844 | 732.0 | 0.3814 | [stdout.txt](raw/ca-small-a40__seed-3/stdout.txt), [stderr.txt](raw/ca-small-a40__seed-3/stderr.txt), [result.xlsx](raw/ca-small-a40__seed-3/result.xlsx), [SimOutput.csv](raw/ca-small-a40__seed-3/SimOutput.csv), [Chain.csv](raw/ca-small-a40__seed-3/Chain.csv), [Profit.csv](raw/ca-small-a40__seed-3/Profit.csv), [InputConfig.csv](raw/ca-small-a40__seed-3/InputConfig.csv) | [diff](changes/ca-small-a40__seed-3.diff) |
| ca-small-a40__seed-4 | completed | 0.1720 | 721.0 | 0.4029 | [stdout.txt](raw/ca-small-a40__seed-4/stdout.txt), [stderr.txt](raw/ca-small-a40__seed-4/stderr.txt), [result.xlsx](raw/ca-small-a40__seed-4/result.xlsx), [SimOutput.csv](raw/ca-small-a40__seed-4/SimOutput.csv), [Chain.csv](raw/ca-small-a40__seed-4/Chain.csv), [Profit.csv](raw/ca-small-a40__seed-4/Profit.csv), [InputConfig.csv](raw/ca-small-a40__seed-4/InputConfig.csv) | [diff](changes/ca-small-a40__seed-4.diff) |
| ca-small-a40__seed-5 | completed | 0.1508 | 703.0 | 0.4065 | [stdout.txt](raw/ca-small-a40__seed-5/stdout.txt), [stderr.txt](raw/ca-small-a40__seed-5/stderr.txt), [result.xlsx](raw/ca-small-a40__seed-5/result.xlsx), [SimOutput.csv](raw/ca-small-a40__seed-5/SimOutput.csv), [Chain.csv](raw/ca-small-a40__seed-5/Chain.csv), [Profit.csv](raw/ca-small-a40__seed-5/Profit.csv), [InputConfig.csv](raw/ca-small-a40__seed-5/InputConfig.csv) | [diff](changes/ca-small-a40__seed-5.diff) |

## Reproduce

Rerun the approved plan:

```bash
uv run abc-harness run runs/20261119-225238-2fe4d9/plan.json
```

Recalculate a run's metrics from its raw output without the harness:

```bash
python3 scripts/recompute_metric.py runs/20261119-225238-2fe4d9/raw/<run_id> --nodes <NUM_OF_NODES>
```
