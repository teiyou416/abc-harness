# Reproduce F/L/T1-stubborn revenue curves of the Common Ancestor paper (Figs. 4-6) in SimBlock

- Task: `20261120-102217-6a74bc`
- Status: **stopped_by_limit** (time limit reached: active runtime ran out during l-ca-a25__seed-1)
- Plan version: `c3909de0789b0448bbdb3f95a407b67871ffd5e72d59b569e3b123a8bd0ce58e`
- Simulator: simblock at `8a1285aa37b832385b0be2ae6f804885a4a7031f`
- Execution image: `sha256:de796d89f939969c4e398e4ca53741a921ed24173b4dbce2208e2a5043e1b41f` (built as `abc-harness-sim:simblock-8a1285a`)
- Active runtime: 1800.1s; waiting for the researcher: 1499.9s
- PDF parsing: 1 PDF(s), 1 reused from the parse cache; 0.0s, not counted in active runtime
- Researcher's request: 我想再现common_anchestor.pdf的第5页的figure4,5,6这三张图，分别对应的是F，L，T_1 stubbon三种不同的攻击。你可以使用simblock，通过修改simblock的代码来模拟和运行他的思想和算法，然后用类似的参数跑实验，最终生成对应的三张实验结果的图片来让我对比吗。

Question: Under Bitcoin-like settings with a 10 s honest-to-honest propagation delay and an attacker with zero delay, how does the attacker's main-chain revenue share vary with its hash-power share alpha in {0.05,0.10,...,0.40} for (a) F-stubborn, (b) L-stubborn and (c) T1-stubborn mining, under the tip-based Smallest-Hash rule, the First-Seen rule and CA+Smallest-Hash — and does adding the Common Ancestor (CA) property lower attacker revenue / raise the profit threshold as in the paper's Figures 4, 5 and 6?

## Planned versus completed runs

| Configuration | Planned | Completed | Not completed |
|---|---|---|---|
| f-small-a05 | 3 | 3 | - |
| f-small-a10 | 3 | 3 | - |
| f-small-a15 | 3 | 3 | - |
| f-small-a20 | 3 | 3 | - |
| f-small-a25 | 3 | 3 | - |
| f-small-a30 | 3 | 3 | - |
| f-small-a35 | 3 | 3 | - |
| f-small-a40 | 3 | 3 | - |
| f-first-a05 | 3 | 3 | - |
| f-first-a10 | 3 | 3 | - |
| f-first-a15 | 3 | 3 | - |
| f-first-a20 | 3 | 3 | - |
| f-first-a25 | 3 | 3 | - |
| f-first-a30 | 3 | 3 | - |
| f-first-a35 | 3 | 3 | - |
| f-first-a40 | 3 | 3 | - |
| f-ca-a05 | 3 | 3 | - |
| f-ca-a10 | 3 | 3 | - |
| f-ca-a15 | 3 | 3 | - |
| f-ca-a20 | 3 | 3 | - |
| f-ca-a25 | 3 | 3 | - |
| f-ca-a30 | 3 | 3 | - |
| f-ca-a35 | 3 | 3 | - |
| f-ca-a40 | 3 | 3 | - |
| l-small-a05 | 3 | 3 | - |
| l-small-a10 | 3 | 3 | - |
| l-small-a15 | 3 | 3 | - |
| l-small-a20 | 3 | 3 | - |
| l-small-a25 | 3 | 3 | - |
| l-small-a30 | 3 | 3 | - |
| l-small-a35 | 3 | 3 | - |
| l-small-a40 | 3 | 3 | - |
| l-first-a05 | 3 | 3 | - |
| l-first-a10 | 3 | 3 | - |
| l-first-a15 | 3 | 3 | - |
| l-first-a20 | 3 | 3 | - |
| l-first-a25 | 3 | 3 | - |
| l-first-a30 | 3 | 3 | - |
| l-first-a35 | 3 | 3 | - |
| l-first-a40 | 3 | 3 | - |
| l-ca-a05 | 3 | 3 | - |
| l-ca-a10 | 3 | 3 | - |
| l-ca-a15 | 3 | 3 | - |
| l-ca-a20 | 3 | 3 | - |
| l-ca-a25 | 3 | 0 | l-ca-a25__seed-1 (timeout), l-ca-a25__seed-2 (missing), l-ca-a25__seed-3 (missing) |
| l-ca-a30 | 3 | 0 | l-ca-a30__seed-1 (missing), l-ca-a30__seed-2 (missing), l-ca-a30__seed-3 (missing) |
| l-ca-a35 | 3 | 0 | l-ca-a35__seed-1 (missing), l-ca-a35__seed-2 (missing), l-ca-a35__seed-3 (missing) |
| l-ca-a40 | 3 | 0 | l-ca-a40__seed-1 (missing), l-ca-a40__seed-2 (missing), l-ca-a40__seed-3 (missing) |
| t1-small-a05 | 3 | 0 | t1-small-a05__seed-1 (missing), t1-small-a05__seed-2 (missing), t1-small-a05__seed-3 (missing) |
| t1-small-a10 | 3 | 0 | t1-small-a10__seed-1 (missing), t1-small-a10__seed-2 (missing), t1-small-a10__seed-3 (missing) |
| t1-small-a15 | 3 | 0 | t1-small-a15__seed-1 (missing), t1-small-a15__seed-2 (missing), t1-small-a15__seed-3 (missing) |
| t1-small-a20 | 3 | 0 | t1-small-a20__seed-1 (missing), t1-small-a20__seed-2 (missing), t1-small-a20__seed-3 (missing) |
| t1-small-a25 | 3 | 0 | t1-small-a25__seed-1 (missing), t1-small-a25__seed-2 (missing), t1-small-a25__seed-3 (missing) |
| t1-small-a30 | 3 | 0 | t1-small-a30__seed-1 (missing), t1-small-a30__seed-2 (missing), t1-small-a30__seed-3 (missing) |
| t1-small-a35 | 3 | 0 | t1-small-a35__seed-1 (missing), t1-small-a35__seed-2 (missing), t1-small-a35__seed-3 (missing) |
| t1-small-a40 | 3 | 0 | t1-small-a40__seed-1 (missing), t1-small-a40__seed-2 (missing), t1-small-a40__seed-3 (missing) |
| t1-first-a05 | 3 | 0 | t1-first-a05__seed-1 (missing), t1-first-a05__seed-2 (missing), t1-first-a05__seed-3 (missing) |
| t1-first-a10 | 3 | 0 | t1-first-a10__seed-1 (missing), t1-first-a10__seed-2 (missing), t1-first-a10__seed-3 (missing) |
| t1-first-a15 | 3 | 0 | t1-first-a15__seed-1 (missing), t1-first-a15__seed-2 (missing), t1-first-a15__seed-3 (missing) |
| t1-first-a20 | 3 | 0 | t1-first-a20__seed-1 (missing), t1-first-a20__seed-2 (missing), t1-first-a20__seed-3 (missing) |
| t1-first-a25 | 3 | 0 | t1-first-a25__seed-1 (missing), t1-first-a25__seed-2 (missing), t1-first-a25__seed-3 (missing) |
| t1-first-a30 | 3 | 0 | t1-first-a30__seed-1 (missing), t1-first-a30__seed-2 (missing), t1-first-a30__seed-3 (missing) |
| t1-first-a35 | 3 | 0 | t1-first-a35__seed-1 (missing), t1-first-a35__seed-2 (missing), t1-first-a35__seed-3 (missing) |
| t1-first-a40 | 3 | 0 | t1-first-a40__seed-1 (missing), t1-first-a40__seed-2 (missing), t1-first-a40__seed-3 (missing) |
| t1-ca-a05 | 3 | 0 | t1-ca-a05__seed-1 (missing), t1-ca-a05__seed-2 (missing), t1-ca-a05__seed-3 (missing) |
| t1-ca-a10 | 3 | 0 | t1-ca-a10__seed-1 (missing), t1-ca-a10__seed-2 (missing), t1-ca-a10__seed-3 (missing) |
| t1-ca-a15 | 3 | 0 | t1-ca-a15__seed-1 (missing), t1-ca-a15__seed-2 (missing), t1-ca-a15__seed-3 (missing) |
| t1-ca-a20 | 3 | 0 | t1-ca-a20__seed-1 (missing), t1-ca-a20__seed-2 (missing), t1-ca-a20__seed-3 (missing) |
| t1-ca-a25 | 3 | 0 | t1-ca-a25__seed-1 (missing), t1-ca-a25__seed-2 (missing), t1-ca-a25__seed-3 (missing) |
| t1-ca-a30 | 3 | 0 | t1-ca-a30__seed-1 (missing), t1-ca-a30__seed-2 (missing), t1-ca-a30__seed-3 (missing) |
| t1-ca-a35 | 3 | 0 | t1-ca-a35__seed-1 (missing), t1-ca-a35__seed-2 (missing), t1-ca-a35__seed-3 (missing) |
| t1-ca-a40 | 3 | 0 | t1-ca-a40__seed-1 (missing), t1-ca-a40__seed-2 (missing), t1-ca-a40__seed-3 (missing) |

## Results

Each value is the mean over completed runs, with the sample standard deviation and the number of runs. Built-in metric definitions are in `src/abc_harness/simulators/simblock.py`.

Custom metrics, defined by this plan and computed by the agent-written code (each run's `ABC_METRIC <name>=<value>` line in `raw/<run_id>/stdout.txt`):

- `attacker_revenue`: Main-chain blocks whose minter is the attacker pool node, divided by all main-chain blocks, genesis excluded. The main chain is the chain ending at the block with the greatest total difficulty among all blocks known to any node at the end of the run (ties broken by the smaller stand-in block hash).
- `honest_t90_ms`: For each block mined by an honest node, the time in milliseconds from its creation until ceil(0.9 * number of honest nodes) honest nodes hold it; the mean over all such blocks. Diagnostic that the modelled honest propagation delay is what we intended.
- `main_chain_blocks`: Number of main-chain blocks excluding genesis at the end of the run; a run that ends early shows a value well below END_BLOCK_HEIGHT.

| Configuration | orphan_rate | attacker_revenue | honest_t90_ms | main_chain_blocks |
|---|---|---|---|---|
| f-small-a05 | 0.0642 ± 0.0039 (n=3) | 0.0346 ± 0.0040 (n=3) | 10000.0 ± 0.0000 (n=3) | 800.0 ± 0.0000 (n=3) |
| f-small-a10 | 0.1043 ± 0.0090 (n=3) | 0.0754 ± 0.0153 (n=3) | 10000.0 ± 0.0000 (n=3) | 800.0 ± 0.0000 (n=3) |
| f-small-a15 | 0.1407 ± 0.0155 (n=3) | 0.1217 ± 0.0113 (n=3) | 10000.0 ± 0.0000 (n=3) | 800.0 ± 0.0000 (n=3) |
| f-small-a20 | 0.1823 ± 0.0087 (n=3) | 0.1779 ± 0.0113 (n=3) | 10000.0 ± 0.0000 (n=3) | 800.0 ± 0.0000 (n=3) |
| f-small-a25 | 0.2254 ± 0.0127 (n=3) | 0.2725 ± 0.0255 (n=3) | 10000.0 ± 0.0000 (n=3) | 800.0 ± 0.0000 (n=3) |
| f-small-a30 | 0.2410 ± 0.0073 (n=3) | 0.3175 ± 0.0234 (n=3) | 10000.0 ± 0.0000 (n=3) | 800.0 ± 0.0000 (n=3) |
| f-small-a35 | 0.2795 ± 0.0029 (n=3) | 0.4263 ± 0.0066 (n=3) | 10000.0 ± 0.0000 (n=3) | 800.0 ± 0.0000 (n=3) |
| f-small-a40 | 0.3277 ± 0.0190 (n=3) | 0.5421 ± 0.0400 (n=3) | 10000.0 ± 0.0000 (n=3) | 800.0 ± 0.0000 (n=3) |
| f-first-a05 | 0.0642 ± 0.0066 (n=3) | 0.0583 ± 0.0092 (n=3) | 10000.0 ± 0.0000 (n=3) | 800.0 ± 0.0000 (n=3) |
| f-first-a10 | 0.0973 ± 0.0076 (n=3) | 0.1067 ± 0.0109 (n=3) | 10000.0 ± 0.0000 (n=3) | 800.0 ± 0.0000 (n=3) |
| f-first-a15 | 0.1493 ± 0.0066 (n=3) | 0.1921 ± 0.0188 (n=3) | 10000.0 ± 0.0000 (n=3) | 800.0 ± 0.0000 (n=3) |
| f-first-a20 | 0.1828 ± 0.0127 (n=3) | 0.2467 ± 0.0210 (n=3) | 10000.0 ± 0.0000 (n=3) | 800.0 ± 0.0000 (n=3) |
| f-first-a25 | 0.2174 ± 0.0105 (n=3) | 0.3333 ± 0.0195 (n=3) | 10000.0 ± 0.0000 (n=3) | 800.0 ± 0.0000 (n=3) |
| f-first-a30 | 0.2486 ± 0.0055 (n=3) | 0.4075 ± 0.0078 (n=3) | 10000.0 ± 0.0000 (n=3) | 800.0 ± 0.0000 (n=3) |
| f-first-a35 | 0.2737 ± 0.0080 (n=3) | 0.4650 ± 0.0286 (n=3) | 10000.0 ± 0.0000 (n=3) | 800.0 ± 0.0000 (n=3) |
| f-first-a40 | 0.3427 ± 0.0201 (n=3) | 0.6275 ± 0.0406 (n=3) | 10000.0 ± 0.0000 (n=3) | 800.0 ± 0.0000 (n=3) |
| f-ca-a05 | 0.0668 ± 0.0053 (n=3) | 0.0362 ± 0.0033 (n=3) | 10000.0 ± 0.0000 (n=3) | 800.0 ± 0.0000 (n=3) |
| f-ca-a10 | 0.1122 ± 0.0113 (n=3) | 0.0775 ± 0.0076 (n=3) | 10000.0 ± 0.0000 (n=3) | 800.0 ± 0.0000 (n=3) |
| f-ca-a15 | 0.1400 ± 0.0170 (n=3) | 0.1058 ± 0.0219 (n=3) | 10000.0 ± 0.0000 (n=3) | 800.0 ± 0.0000 (n=3) |
| f-ca-a20 | 0.1823 ± 0.0105 (n=3) | 0.1792 ± 0.0364 (n=3) | 10000.0 ± 0.0000 (n=3) | 800.0 ± 0.0000 (n=3) |
| f-ca-a25 | 0.2161 ± 0.0283 (n=3) | 0.2325 ± 0.0541 (n=3) | 10000.0 ± 0.0000 (n=3) | 800.0 ± 0.0000 (n=3) |
| f-ca-a30 | 0.2431 ± 0.0068 (n=3) | 0.3062 ± 0.0070 (n=3) | 10000.0 ± 0.0000 (n=3) | 800.0 ± 0.0000 (n=3) |
| f-ca-a35 | 0.2785 ± 0.0118 (n=3) | 0.3942 ± 0.0383 (n=3) | 10000.0 ± 0.0000 (n=3) | 800.0 ± 0.0000 (n=3) |
| f-ca-a40 | 0.3409 ± 0.0042 (n=3) | 0.5529 ± 0.0062 (n=3) | 10000.0 ± 0.0000 (n=3) | 800.0 ± 0.0000 (n=3) |
| l-small-a05 | 0.0650 ± 0.0060 (n=3) | 0.0337 ± 0.0043 (n=3) | 10000.0 ± 0.0000 (n=3) | 800.0 ± 0.0000 (n=3) |
| l-small-a10 | 0.1043 ± 0.0061 (n=3) | 0.0683 ± 0.0019 (n=3) | 10000.0 ± 0.0000 (n=3) | 800.0 ± 0.0000 (n=3) |
| l-small-a15 | 0.1464 ± 0.0192 (n=3) | 0.1050 ± 0.0147 (n=3) | 10000.0 ± 0.0000 (n=3) | 800.0 ± 0.0000 (n=3) |
| l-small-a20 | 0.1893 ± 0.0033 (n=3) | 0.1700 ± 0.0132 (n=3) | 10000.0 ± 0.0000 (n=3) | 800.0 ± 0.0000 (n=3) |
| l-small-a25 | 0.2470 ± 0.0158 (n=3) | 0.2829 ± 0.0355 (n=3) | 10000.0 ± 0.0000 (n=3) | 800.0 ± 0.0000 (n=3) |
| l-small-a30 | 0.2561 ± 0.0143 (n=3) | 0.2896 ± 0.0397 (n=3) | 10000.0 ± 0.0000 (n=3) | 800.0 ± 0.0000 (n=3) |
| l-small-a35 | 0.3103 ± 0.0036 (n=3) | 0.4525 ± 0.0227 (n=3) | 10000.0 ± 0.0000 (n=3) | 800.0 ± 0.0000 (n=3) |
| l-small-a40 | 0.3463 ± 0.0053 (n=3) | 0.5612 ± 0.0260 (n=3) | 10000.0 ± 0.0000 (n=3) | 800.0 ± 0.0000 (n=3) |
| l-first-a05 | 0.0576 ± 0.0019 (n=3) | 0.0517 ± 0.0007 (n=3) | 10000.0 ± 0.0000 (n=3) | 800.0 ± 0.0000 (n=3) |
| l-first-a10 | 0.1066 ± 0.0121 (n=3) | 0.1171 ± 0.0134 (n=3) | 10000.0 ± 0.0000 (n=3) | 800.0 ± 0.0000 (n=3) |
| l-first-a15 | 0.1420 ± 0.0085 (n=3) | 0.1800 ± 0.0250 (n=3) | 10000.0 ± 0.0000 (n=3) | 800.0 ± 0.0000 (n=3) |
| l-first-a20 | 0.1772 ± 0.0215 (n=3) | 0.2563 ± 0.0368 (n=3) | 10000.0 ± 0.0000 (n=3) | 800.0 ± 0.0000 (n=3) |
| l-first-a25 | 0.2100 ± 0.0201 (n=3) | 0.3337 ± 0.0480 (n=3) | 10000.0 ± 0.0000 (n=3) | 800.0 ± 0.0000 (n=3) |
| l-first-a30 | 0.2392 ± 0.0201 (n=3) | 0.3967 ± 0.0558 (n=3) | 10000.0 ± 0.0000 (n=3) | 800.0 ± 0.0000 (n=3) |
| l-first-a35 | 0.2733 ± 0.0072 (n=3) | 0.5050 ± 0.0234 (n=3) | 10000.0 ± 0.0000 (n=3) | 800.0 ± 0.0000 (n=3) |
| l-first-a40 | 0.2860 ± 0.0100 (n=3) | 0.5592 ± 0.0301 (n=3) | 10000.0 ± 0.0000 (n=3) | 800.0 ± 0.0000 (n=3) |
| l-ca-a05 | 0.0668 ± 0.0060 (n=3) | 0.0337 ± 0.0043 (n=3) | 10000.0 ± 0.0000 (n=3) | 800.0 ± 0.0000 (n=3) |
| l-ca-a10 | 0.1040 ± 0.0027 (n=3) | 0.0612 ± 0.0115 (n=3) | 10000.0 ± 0.0000 (n=3) | 800.0 ± 0.0000 (n=3) |
| l-ca-a15 | 0.1471 ± 0.0144 (n=3) | 0.1021 ± 0.0083 (n=3) | 10000.0 ± 0.0000 (n=3) | 800.0 ± 0.0000 (n=3) |
| l-ca-a20 | 0.1870 ± 0.0061 (n=3) | 0.1517 ± 0.0095 (n=3) | 10000.0 ± 0.0000 (n=3) | 800.0 ± 0.0000 (n=3) |
| l-ca-a25 | no data | no data | no data | no data |
| l-ca-a30 | no data | no data | no data | no data |
| l-ca-a35 | no data | no data | no data | no data |
| l-ca-a40 | no data | no data | no data | no data |
| t1-small-a05 | no data | no data | no data | no data |
| t1-small-a10 | no data | no data | no data | no data |
| t1-small-a15 | no data | no data | no data | no data |
| t1-small-a20 | no data | no data | no data | no data |
| t1-small-a25 | no data | no data | no data | no data |
| t1-small-a30 | no data | no data | no data | no data |
| t1-small-a35 | no data | no data | no data | no data |
| t1-small-a40 | no data | no data | no data | no data |
| t1-first-a05 | no data | no data | no data | no data |
| t1-first-a10 | no data | no data | no data | no data |
| t1-first-a15 | no data | no data | no data | no data |
| t1-first-a20 | no data | no data | no data | no data |
| t1-first-a25 | no data | no data | no data | no data |
| t1-first-a30 | no data | no data | no data | no data |
| t1-first-a35 | no data | no data | no data | no data |
| t1-first-a40 | no data | no data | no data | no data |
| t1-ca-a05 | no data | no data | no data | no data |
| t1-ca-a10 | no data | no data | no data | no data |
| t1-ca-a15 | no data | no data | no data | no data |
| t1-ca-a20 | no data | no data | no data | no data |
| t1-ca-a25 | no data | no data | no data | no data |
| t1-ca-a30 | no data | no data | no data | no data |
| t1-ca-a35 | no data | no data | no data | no data |
| t1-ca-a40 | no data | no data | no data | no data |

## Code changes and validation

The agent changed `main/java/simblock/block/Block.java`, `main/java/simblock/node/Node.java`, `main/java/simblock/node/consensus/ProofOfWork.java`, `main/java/simblock/node/strategy/StubbornAttacker.java`, `main/java/simblock/settings/Scenario.java`, `main/java/simblock/simulator/Main.java`, `main/java/simblock/task/AbstractMessageTask.java`, `main/java/simblock/task/BlockMessageTask.java`. Full diff against the pinned revision: [changes/edits.diff](changes/edits.diff). Export the source with `uv run abc-harness export runs/20261120-102217-6a74bc`.

Validation check: Known answer from the paper: with no attack, a miner's revenue equals its hash-power share ('an attack is considered profitable only if the attacker's revenue exceeds its hash power'; the plots' y=x honest-mining line). Running the edited simulator with the attack disabled (scenario code 0.01) and an attacker pool holding alpha = 250000/(1000000+250000) = 0.20 must give attacker_revenue = 0.20. Tolerance 0.03 is about four standard errors for 800 blocks over 3 seeds, so seed noise alone will not exceed it.

Mean attacker_revenue over 3 of 3 validation runs: 0.2071; required 0.2 ± 0.03: **passed**. Runs and raw output: [validation.json](validation.json).

The agent ran 15 sandbox commands to build and test its code ([sandbox/](sandbox/)); their output is not a result. Its test files are in [workspace/scratch/](workspace/scratch/).

## Citations

- **INTERVAL = 600000 ms (600 s block interval)**: [Common Ancestor: A Composable Tie-Breaking Property to Mitigate Stubborn Mining Attacks](papers/local-common-anchestor.pdf) (n.d., venue unknown): "The block generation time is fixed at 600 seconds, consistent with Bitcoin." (quote found in papers/local-common-anchestor.txt line 48; full text machine-recognized from [the PDF](papers/local-common-anchestor.pdf) by MinerU, so it may differ from the paper)
- **Network model: uniform 10 s between honest nodes, attacker with zero propagation and reception delay**: [Common Ancestor: A Composable Tie-Breaking Property to Mitigate Stubborn Mining Attacks](papers/local-common-anchestor.pdf) (n.d., venue unknown): "we assume a single network delay setting of 10 seconds between honest nodes, while the attacker is assumed to have negligible block propagation and reception delay." (quote found in papers/local-common-anchestor.txt line 48; full text machine-recognized from [the PDF](papers/local-common-anchestor.pdf) by MinerU, so it may differ from the paper)
- **NUM_OF_NODES = 101 (100 honest miners plus one attacker pool) and equal honest hash power**: [Common Ancestor: A Composable Tie-Breaking Property to Mitigate Stubborn Mining Attacks](papers/local-common-anchestor.pdf) (n.d., venue unknown): "We simulate a network consisting of 100 miners. All honest miners are assigned equal hash power." (quote found in papers/local-common-anchestor.txt line 50; full text machine-recognized from [the PDF](papers/local-common-anchestor.pdf) by MinerU, so it may differ from the paper)
- **alpha grid 0.05 to 0.40 in steps of 0.05**: [Common Ancestor: A Composable Tie-Breaking Property to Mitigate Stubborn Mining Attacks](papers/local-common-anchestor.pdf) (n.d., venue unknown): "The attacker controls a fraction α of the total hash power, where α ranges from 0.05 to 0.4." (quote found in papers/local-common-anchestor.txt line 51; full text machine-recognized from [the PDF](papers/local-common-anchestor.pdf) by MinerU, so it may differ from the paper)
- **Metric attacker_revenue (main-chain block share), and the deviation of stopping at 800 instead of 100,000 blocks**: [Common Ancestor: A Composable Tie-Breaking Property to Mitigate Stubborn Mining Attacks](papers/local-common-anchestor.pdf) (n.d., venue unknown): "Let $M _ { i }$ denote the number of blocks mined on the main chain by miner i." (quote found in papers/local-common-anchestor.txt line 52; full text machine-recognized from [the PDF](papers/local-common-anchestor.pdf) by MinerU, so it may differ from the paper)
- **Termination condition (paper uses 100,000 main-chain blocks; we stop at 800 for run-time reasons)**: [Common Ancestor: A Composable Tie-Breaking Property to Mitigate Stubborn Mining Attacks](papers/local-common-anchestor.pdf) (n.d., venue unknown): "Each simulation terminates when the main chain reaches 100,000 blocks." (quote found in papers/local-common-anchestor.txt line 52; full text machine-recognized from [the PDF](papers/local-common-anchestor.pdf) by MinerU, so it may differ from the paper)
- **Validation expected value: honest revenue equals hash-power share (y = x line)**: [Common Ancestor: A Composable Tie-Breaking Property to Mitigate Stubborn Mining Attacks](papers/local-common-anchestor.pdf) (n.d., venue unknown): "an attack is considered profitable only if the attacker’s revenue exceeds its hash power." (quote found in papers/local-common-anchestor.txt line 54; full text machine-recognized from [the PDF](papers/local-common-anchestor.pdf) by MinerU, so it may differ from the paper)
- **F-stubborn rule implemented in the state machine**: [Common Ancestor: A Composable Tie-Breaking Property to Mitigate Stubborn Mining Attacks](papers/local-common-anchestor.pdf) (n.d., venue unknown): "**Equal Fork-Stubborn (F-stubborn):** In the event of a tie (state = 0’), if the attacker finds the next block, they conceal it and continue mining privately." (quote found in papers/local-common-anchestor.txt line 30; full text machine-recognized from [the PDF](papers/local-common-anchestor.pdf) by MinerU, so it may differ from the paper)
- **L-stubborn rule implemented in the state machine**: [Common Ancestor: A Composable Tie-Breaking Property to Mitigate Stubborn Mining Attacks](papers/local-common-anchestor.pdf) (n.d., venue unknown): "**Lead-Stubborn (L-stubborn):** When an attacker’s private chain has a lead of k >= 2 and an honest miner finds a new block, the attacker reveals one block to create a tie." (quote found in papers/local-common-anchestor.txt line 29; full text machine-recognized from [the PDF](papers/local-common-anchestor.pdf) by MinerU, so it may differ from the paper)
- **T1-stubborn rule (j = 1) implemented in the state machine**: [Common Ancestor: A Composable Tie-Breaking Property to Mitigate Stubborn Mining Attacks](papers/local-common-anchestor.pdf) (n.d., venue unknown): "This strategy in- volves the attacker continuing to mine their private chain even after he has fallen behind the public chain." (quote found in papers/local-common-anchestor.txt line 31; full text machine-recognized from [the PDF](papers/local-common-anchestor.pdf) by MinerU, so it may differ from the paper)
- **CA tie-breaking compares the blocks attached to the common ancestor (Algorithm 1)**: [Common Ancestor: A Composable Tie-Breaking Property to Mitigate Stubborn Mining Attacks](papers/local-common-anchestor.pdf) (n.d., venue unknown): "The winner is then determined based on deterministic properties of the blocks connected to the common ancestor." (quote found in papers/local-common-anchestor.txt line 41; full text machine-recognized from [the PDF](papers/local-common-anchestor.pdf) by MinerU, so it may differ from the paper)
- **The three fork-choice rules plotted in Figures 4-6 (Smallest-Hash, First-Seen, CA+Smallest-Hash)**: [Common Ancestor: A Composable Tie-Breaking Property to Mitigate Stubborn Mining Attacks](papers/local-common-anchestor.pdf) (n.d., venue unknown): "For the choice of tie-breaking rules, we select the Smallest Hash rule and the First-seen rule." (quote found in papers/local-common-anchestor.txt line 58; full text machine-recognized from [the PDF](papers/local-common-anchestor.pdf) by MinerU, so it may differ from the paper)

1 searches found 2 papers, all listed in `literature.json`; full texts and viewed figures in `papers/`.

## Simulation runs

| Run | Status | orphan_rate | attacker_revenue | honest_t90_ms | main_chain_blocks | Raw output | Changes |
|---|---|---|---|---|---|---|---|
| f-small-a05__seed-1 | completed | 0.0686 | 0.0362 | 10000.0 | 800.0 | [stdout.txt](raw/f-small-a05__seed-1/stdout.txt), [stderr.txt](raw/f-small-a05__seed-1/stderr.txt), [blockList.txt](raw/f-small-a05__seed-1/blockList.txt), [static.json](raw/f-small-a05__seed-1/static.json) | [diff](changes/f-small-a05__seed-1.diff) |
| f-small-a05__seed-2 | completed | 0.0632 | 0.0375 | 10000.0 | 800.0 | [stdout.txt](raw/f-small-a05__seed-2/stdout.txt), [stderr.txt](raw/f-small-a05__seed-2/stderr.txt), [blockList.txt](raw/f-small-a05__seed-2/blockList.txt), [static.json](raw/f-small-a05__seed-2/static.json) | [diff](changes/f-small-a05__seed-2.diff) |
| f-small-a05__seed-3 | completed | 0.0610 | 0.0300 | 10000.0 | 800.0 | [stdout.txt](raw/f-small-a05__seed-3/stdout.txt), [stderr.txt](raw/f-small-a05__seed-3/stderr.txt), [blockList.txt](raw/f-small-a05__seed-3/blockList.txt), [static.json](raw/f-small-a05__seed-3/static.json) | [diff](changes/f-small-a05__seed-3.diff) |
| f-small-a10__seed-1 | completed | 0.1130 | 0.0788 | 10000.0 | 800.0 | [stdout.txt](raw/f-small-a10__seed-1/stdout.txt), [stderr.txt](raw/f-small-a10__seed-1/stderr.txt), [blockList.txt](raw/f-small-a10__seed-1/blockList.txt), [static.json](raw/f-small-a10__seed-1/static.json) | [diff](changes/f-small-a10__seed-1.diff) |
| f-small-a10__seed-2 | completed | 0.1050 | 0.0887 | 10000.0 | 800.0 | [stdout.txt](raw/f-small-a10__seed-2/stdout.txt), [stderr.txt](raw/f-small-a10__seed-2/stderr.txt), [blockList.txt](raw/f-small-a10__seed-2/blockList.txt), [static.json](raw/f-small-a10__seed-2/static.json) | [diff](changes/f-small-a10__seed-2.diff) |
| f-small-a10__seed-3 | completed | 0.0949 | 0.0587 | 10000.0 | 800.0 | [stdout.txt](raw/f-small-a10__seed-3/stdout.txt), [stderr.txt](raw/f-small-a10__seed-3/stderr.txt), [blockList.txt](raw/f-small-a10__seed-3/blockList.txt), [static.json](raw/f-small-a10__seed-3/static.json) | [diff](changes/f-small-a10__seed-3.diff) |
| f-small-a15__seed-1 | completed | 0.1586 | 0.1200 | 10000.0 | 800.0 | [stdout.txt](raw/f-small-a15__seed-1/stdout.txt), [stderr.txt](raw/f-small-a15__seed-1/stderr.txt), [blockList.txt](raw/f-small-a15__seed-1/blockList.txt), [static.json](raw/f-small-a15__seed-1/static.json) | [diff](changes/f-small-a15__seed-1.diff) |
| f-small-a15__seed-2 | completed | 0.1322 | 0.1113 | 10000.0 | 800.0 | [stdout.txt](raw/f-small-a15__seed-2/stdout.txt), [stderr.txt](raw/f-small-a15__seed-2/stderr.txt), [blockList.txt](raw/f-small-a15__seed-2/blockList.txt), [static.json](raw/f-small-a15__seed-2/static.json) | [diff](changes/f-small-a15__seed-2.diff) |
| f-small-a15__seed-3 | completed | 0.1312 | 0.1338 | 10000.0 | 800.0 | [stdout.txt](raw/f-small-a15__seed-3/stdout.txt), [stderr.txt](raw/f-small-a15__seed-3/stderr.txt), [blockList.txt](raw/f-small-a15__seed-3/blockList.txt), [static.json](raw/f-small-a15__seed-3/static.json) | [diff](changes/f-small-a15__seed-3.diff) |
| f-small-a20__seed-1 | completed | 0.1893 | 0.1900 | 10000.0 | 800.0 | [stdout.txt](raw/f-small-a20__seed-1/stdout.txt), [stderr.txt](raw/f-small-a20__seed-1/stderr.txt), [blockList.txt](raw/f-small-a20__seed-1/blockList.txt), [static.json](raw/f-small-a20__seed-1/static.json) | [diff](changes/f-small-a20__seed-1.diff) |
| f-small-a20__seed-2 | completed | 0.1851 | 0.1762 | 10000.0 | 800.0 | [stdout.txt](raw/f-small-a20__seed-2/stdout.txt), [stderr.txt](raw/f-small-a20__seed-2/stderr.txt), [blockList.txt](raw/f-small-a20__seed-2/blockList.txt), [static.json](raw/f-small-a20__seed-2/static.json) | [diff](changes/f-small-a20__seed-2.diff) |
| f-small-a20__seed-3 | completed | 0.1725 | 0.1675 | 10000.0 | 800.0 | [stdout.txt](raw/f-small-a20__seed-3/stdout.txt), [stderr.txt](raw/f-small-a20__seed-3/stderr.txt), [blockList.txt](raw/f-small-a20__seed-3/blockList.txt), [static.json](raw/f-small-a20__seed-3/static.json) | [diff](changes/f-small-a20__seed-3.diff) |
| f-small-a25__seed-1 | completed | 0.2386 | 0.3013 | 10000.0 | 800.0 | [stdout.txt](raw/f-small-a25__seed-1/stdout.txt), [stderr.txt](raw/f-small-a25__seed-1/stderr.txt), [blockList.txt](raw/f-small-a25__seed-1/blockList.txt), [static.json](raw/f-small-a25__seed-1/static.json) | [diff](changes/f-small-a25__seed-1.diff) |
| f-small-a25__seed-2 | completed | 0.2246 | 0.2637 | 10000.0 | 800.0 | [stdout.txt](raw/f-small-a25__seed-2/stdout.txt), [stderr.txt](raw/f-small-a25__seed-2/stderr.txt), [blockList.txt](raw/f-small-a25__seed-2/blockList.txt), [static.json](raw/f-small-a25__seed-2/static.json) | [diff](changes/f-small-a25__seed-2.diff) |
| f-small-a25__seed-3 | completed | 0.2132 | 0.2525 | 10000.0 | 800.0 | [stdout.txt](raw/f-small-a25__seed-3/stdout.txt), [stderr.txt](raw/f-small-a25__seed-3/stderr.txt), [blockList.txt](raw/f-small-a25__seed-3/blockList.txt), [static.json](raw/f-small-a25__seed-3/static.json) | [diff](changes/f-small-a25__seed-3.diff) |
| f-small-a30__seed-1 | completed | 0.2379 | 0.2963 | 10000.0 | 800.0 | [stdout.txt](raw/f-small-a30__seed-1/stdout.txt), [stderr.txt](raw/f-small-a30__seed-1/stderr.txt), [blockList.txt](raw/f-small-a30__seed-1/blockList.txt), [static.json](raw/f-small-a30__seed-1/static.json) | [diff](changes/f-small-a30__seed-1.diff) |
| f-small-a30__seed-2 | completed | 0.2493 | 0.3425 | 10000.0 | 800.0 | [stdout.txt](raw/f-small-a30__seed-2/stdout.txt), [stderr.txt](raw/f-small-a30__seed-2/stderr.txt), [blockList.txt](raw/f-small-a30__seed-2/blockList.txt), [static.json](raw/f-small-a30__seed-2/static.json) | [diff](changes/f-small-a30__seed-2.diff) |
| f-small-a30__seed-3 | completed | 0.2357 | 0.3137 | 10000.0 | 800.0 | [stdout.txt](raw/f-small-a30__seed-3/stdout.txt), [stderr.txt](raw/f-small-a30__seed-3/stderr.txt), [blockList.txt](raw/f-small-a30__seed-3/blockList.txt), [static.json](raw/f-small-a30__seed-3/static.json) | [diff](changes/f-small-a30__seed-3.diff) |
| f-small-a35__seed-1 | completed | 0.2797 | 0.4238 | 10000.0 | 800.0 | [stdout.txt](raw/f-small-a35__seed-1/stdout.txt), [stderr.txt](raw/f-small-a35__seed-1/stderr.txt), [blockList.txt](raw/f-small-a35__seed-1/blockList.txt), [static.json](raw/f-small-a35__seed-1/static.json) | [diff](changes/f-small-a35__seed-1.diff) |
| f-small-a35__seed-2 | completed | 0.2823 | 0.4338 | 10000.0 | 800.0 | [stdout.txt](raw/f-small-a35__seed-2/stdout.txt), [stderr.txt](raw/f-small-a35__seed-2/stderr.txt), [blockList.txt](raw/f-small-a35__seed-2/blockList.txt), [static.json](raw/f-small-a35__seed-2/static.json) | [diff](changes/f-small-a35__seed-2.diff) |
| f-small-a35__seed-3 | completed | 0.2764 | 0.4213 | 10000.0 | 800.0 | [stdout.txt](raw/f-small-a35__seed-3/stdout.txt), [stderr.txt](raw/f-small-a35__seed-3/stderr.txt), [blockList.txt](raw/f-small-a35__seed-3/blockList.txt), [static.json](raw/f-small-a35__seed-3/static.json) | [diff](changes/f-small-a35__seed-3.diff) |
| f-small-a40__seed-1 | completed | 0.3314 | 0.5537 | 10000.0 | 800.0 | [stdout.txt](raw/f-small-a40__seed-1/stdout.txt), [stderr.txt](raw/f-small-a40__seed-1/stderr.txt), [blockList.txt](raw/f-small-a40__seed-1/blockList.txt), [static.json](raw/f-small-a40__seed-1/static.json) | [diff](changes/f-small-a40__seed-1.diff) |
| f-small-a40__seed-2 | completed | 0.3445 | 0.5750 | 10000.0 | 800.0 | [stdout.txt](raw/f-small-a40__seed-2/stdout.txt), [stderr.txt](raw/f-small-a40__seed-2/stderr.txt), [blockList.txt](raw/f-small-a40__seed-2/blockList.txt), [static.json](raw/f-small-a40__seed-2/static.json) | [diff](changes/f-small-a40__seed-2.diff) |
| f-small-a40__seed-3 | completed | 0.3071 | 0.4975 | 10000.0 | 800.0 | [stdout.txt](raw/f-small-a40__seed-3/stdout.txt), [stderr.txt](raw/f-small-a40__seed-3/stderr.txt), [blockList.txt](raw/f-small-a40__seed-3/blockList.txt), [static.json](raw/f-small-a40__seed-3/static.json) | [diff](changes/f-small-a40__seed-3.diff) |
| f-first-a05__seed-1 | completed | 0.0708 | 0.0688 | 10000.0 | 800.0 | [stdout.txt](raw/f-first-a05__seed-1/stdout.txt), [stderr.txt](raw/f-first-a05__seed-1/stderr.txt), [blockList.txt](raw/f-first-a05__seed-1/blockList.txt), [static.json](raw/f-first-a05__seed-1/static.json) | [diff](changes/f-first-a05__seed-1.diff) |
| f-first-a05__seed-2 | completed | 0.0576 | 0.0512 | 10000.0 | 800.0 | [stdout.txt](raw/f-first-a05__seed-2/stdout.txt), [stderr.txt](raw/f-first-a05__seed-2/stderr.txt), [blockList.txt](raw/f-first-a05__seed-2/blockList.txt), [static.json](raw/f-first-a05__seed-2/static.json) | [diff](changes/f-first-a05__seed-2.diff) |
| f-first-a05__seed-3 | completed | 0.0643 | 0.0550 | 10000.0 | 800.0 | [stdout.txt](raw/f-first-a05__seed-3/stdout.txt), [stderr.txt](raw/f-first-a05__seed-3/stderr.txt), [blockList.txt](raw/f-first-a05__seed-3/blockList.txt), [static.json](raw/f-first-a05__seed-3/static.json) | [diff](changes/f-first-a05__seed-3.diff) |
| f-first-a10__seed-1 | completed | 0.1060 | 0.1187 | 10000.0 | 800.0 | [stdout.txt](raw/f-first-a10__seed-1/stdout.txt), [stderr.txt](raw/f-first-a10__seed-1/stderr.txt), [blockList.txt](raw/f-first-a10__seed-1/blockList.txt), [static.json](raw/f-first-a10__seed-1/static.json) | [diff](changes/f-first-a10__seed-1.diff) |
| f-first-a10__seed-2 | completed | 0.0929 | 0.1037 | 10000.0 | 800.0 | [stdout.txt](raw/f-first-a10__seed-2/stdout.txt), [stderr.txt](raw/f-first-a10__seed-2/stderr.txt), [blockList.txt](raw/f-first-a10__seed-2/blockList.txt), [static.json](raw/f-first-a10__seed-2/static.json) | [diff](changes/f-first-a10__seed-2.diff) |
| f-first-a10__seed-3 | completed | 0.0929 | 0.0975 | 10000.0 | 800.0 | [stdout.txt](raw/f-first-a10__seed-3/stdout.txt), [stderr.txt](raw/f-first-a10__seed-3/stderr.txt), [blockList.txt](raw/f-first-a10__seed-3/blockList.txt), [static.json](raw/f-first-a10__seed-3/static.json) | [diff](changes/f-first-a10__seed-3.diff) |
| f-first-a15__seed-1 | completed | 0.1568 | 0.2112 | 10000.0 | 800.0 | [stdout.txt](raw/f-first-a15__seed-1/stdout.txt), [stderr.txt](raw/f-first-a15__seed-1/stderr.txt), [blockList.txt](raw/f-first-a15__seed-1/blockList.txt), [static.json](raw/f-first-a15__seed-1/static.json) | [diff](changes/f-first-a15__seed-1.diff) |
| f-first-a15__seed-2 | completed | 0.1470 | 0.1913 | 10000.0 | 800.0 | [stdout.txt](raw/f-first-a15__seed-2/stdout.txt), [stderr.txt](raw/f-first-a15__seed-2/stderr.txt), [blockList.txt](raw/f-first-a15__seed-2/blockList.txt), [static.json](raw/f-first-a15__seed-2/static.json) | [diff](changes/f-first-a15__seed-2.diff) |
| f-first-a15__seed-3 | completed | 0.1442 | 0.1737 | 10000.0 | 800.0 | [stdout.txt](raw/f-first-a15__seed-3/stdout.txt), [stderr.txt](raw/f-first-a15__seed-3/stderr.txt), [blockList.txt](raw/f-first-a15__seed-3/blockList.txt), [static.json](raw/f-first-a15__seed-3/static.json) | [diff](changes/f-first-a15__seed-3.diff) |
| f-first-a20__seed-1 | completed | 0.1909 | 0.2512 | 10000.0 | 800.0 | [stdout.txt](raw/f-first-a20__seed-1/stdout.txt), [stderr.txt](raw/f-first-a20__seed-1/stderr.txt), [blockList.txt](raw/f-first-a20__seed-1/blockList.txt), [static.json](raw/f-first-a20__seed-1/static.json) | [diff](changes/f-first-a20__seed-1.diff) |
| f-first-a20__seed-2 | completed | 0.1893 | 0.2650 | 10000.0 | 800.0 | [stdout.txt](raw/f-first-a20__seed-2/stdout.txt), [stderr.txt](raw/f-first-a20__seed-2/stderr.txt), [blockList.txt](raw/f-first-a20__seed-2/blockList.txt), [static.json](raw/f-first-a20__seed-2/static.json) | [diff](changes/f-first-a20__seed-2.diff) |
| f-first-a20__seed-3 | completed | 0.1682 | 0.2238 | 10000.0 | 800.0 | [stdout.txt](raw/f-first-a20__seed-3/stdout.txt), [stderr.txt](raw/f-first-a20__seed-3/stderr.txt), [blockList.txt](raw/f-first-a20__seed-3/blockList.txt), [static.json](raw/f-first-a20__seed-3/static.json) | [diff](changes/f-first-a20__seed-3.diff) |
| f-first-a25__seed-1 | completed | 0.2223 | 0.3312 | 10000.0 | 800.0 | [stdout.txt](raw/f-first-a25__seed-1/stdout.txt), [stderr.txt](raw/f-first-a25__seed-1/stderr.txt), [blockList.txt](raw/f-first-a25__seed-1/blockList.txt), [static.json](raw/f-first-a25__seed-1/static.json) | [diff](changes/f-first-a25__seed-1.diff) |
| f-first-a25__seed-2 | completed | 0.2246 | 0.3538 | 10000.0 | 800.0 | [stdout.txt](raw/f-first-a25__seed-2/stdout.txt), [stderr.txt](raw/f-first-a25__seed-2/stderr.txt), [blockList.txt](raw/f-first-a25__seed-2/blockList.txt), [static.json](raw/f-first-a25__seed-2/static.json) | [diff](changes/f-first-a25__seed-2.diff) |
| f-first-a25__seed-3 | completed | 0.2054 | 0.3150 | 10000.0 | 800.0 | [stdout.txt](raw/f-first-a25__seed-3/stdout.txt), [stderr.txt](raw/f-first-a25__seed-3/stderr.txt), [blockList.txt](raw/f-first-a25__seed-3/blockList.txt), [static.json](raw/f-first-a25__seed-3/static.json) | [diff](changes/f-first-a25__seed-3.diff) |
| f-first-a30__seed-1 | completed | 0.2458 | 0.4050 | 10000.0 | 800.0 | [stdout.txt](raw/f-first-a30__seed-1/stdout.txt), [stderr.txt](raw/f-first-a30__seed-1/stderr.txt), [blockList.txt](raw/f-first-a30__seed-1/blockList.txt), [static.json](raw/f-first-a30__seed-1/static.json) | [diff](changes/f-first-a30__seed-1.diff) |
| f-first-a30__seed-2 | completed | 0.2549 | 0.4163 | 10000.0 | 800.0 | [stdout.txt](raw/f-first-a30__seed-2/stdout.txt), [stderr.txt](raw/f-first-a30__seed-2/stderr.txt), [blockList.txt](raw/f-first-a30__seed-2/blockList.txt), [static.json](raw/f-first-a30__seed-2/static.json) | [diff](changes/f-first-a30__seed-2.diff) |
| f-first-a30__seed-3 | completed | 0.2451 | 0.4012 | 10000.0 | 800.0 | [stdout.txt](raw/f-first-a30__seed-3/stdout.txt), [stderr.txt](raw/f-first-a30__seed-3/stderr.txt), [blockList.txt](raw/f-first-a30__seed-3/blockList.txt), [static.json](raw/f-first-a30__seed-3/static.json) | [diff](changes/f-first-a30__seed-3.diff) |
| f-first-a35__seed-1 | completed | 0.2725 | 0.4587 | 10000.0 | 800.0 | [stdout.txt](raw/f-first-a35__seed-1/stdout.txt), [stderr.txt](raw/f-first-a35__seed-1/stderr.txt), [blockList.txt](raw/f-first-a35__seed-1/blockList.txt), [static.json](raw/f-first-a35__seed-1/static.json) | [diff](changes/f-first-a35__seed-1.diff) |
| f-first-a35__seed-2 | completed | 0.2823 | 0.4963 | 10000.0 | 800.0 | [stdout.txt](raw/f-first-a35__seed-2/stdout.txt), [stderr.txt](raw/f-first-a35__seed-2/stderr.txt), [blockList.txt](raw/f-first-a35__seed-2/blockList.txt), [static.json](raw/f-first-a35__seed-2/static.json) | [diff](changes/f-first-a35__seed-2.diff) |
| f-first-a35__seed-3 | completed | 0.2665 | 0.4400 | 10000.0 | 800.0 | [stdout.txt](raw/f-first-a35__seed-3/stdout.txt), [stderr.txt](raw/f-first-a35__seed-3/stderr.txt), [blockList.txt](raw/f-first-a35__seed-3/blockList.txt), [static.json](raw/f-first-a35__seed-3/static.json) | [diff](changes/f-first-a35__seed-3.diff) |
| f-first-a40__seed-1 | completed | 0.3498 | 0.6438 | 10000.0 | 800.0 | [stdout.txt](raw/f-first-a40__seed-1/stdout.txt), [stderr.txt](raw/f-first-a40__seed-1/stderr.txt), [blockList.txt](raw/f-first-a40__seed-1/blockList.txt), [static.json](raw/f-first-a40__seed-1/static.json) | [diff](changes/f-first-a40__seed-1.diff) |
| f-first-a40__seed-2 | completed | 0.3582 | 0.6575 | 10000.0 | 800.0 | [stdout.txt](raw/f-first-a40__seed-2/stdout.txt), [stderr.txt](raw/f-first-a40__seed-2/stderr.txt), [blockList.txt](raw/f-first-a40__seed-2/blockList.txt), [static.json](raw/f-first-a40__seed-2/static.json) | [diff](changes/f-first-a40__seed-2.diff) |
| f-first-a40__seed-3 | completed | 0.3200 | 0.5813 | 10000.0 | 800.0 | [stdout.txt](raw/f-first-a40__seed-3/stdout.txt), [stderr.txt](raw/f-first-a40__seed-3/stderr.txt), [blockList.txt](raw/f-first-a40__seed-3/blockList.txt), [static.json](raw/f-first-a40__seed-3/static.json) | [diff](changes/f-first-a40__seed-3.diff) |
| f-ca-a05__seed-1 | completed | 0.0643 | 0.0325 | 10000.0 | 800.0 | [stdout.txt](raw/f-ca-a05__seed-1/stdout.txt), [stderr.txt](raw/f-ca-a05__seed-1/stderr.txt), [blockList.txt](raw/f-ca-a05__seed-1/blockList.txt), [static.json](raw/f-ca-a05__seed-1/static.json) | [diff](changes/f-ca-a05__seed-1.diff) |
| f-ca-a05__seed-2 | completed | 0.0632 | 0.0375 | 10000.0 | 800.0 | [stdout.txt](raw/f-ca-a05__seed-2/stdout.txt), [stderr.txt](raw/f-ca-a05__seed-2/stderr.txt), [blockList.txt](raw/f-ca-a05__seed-2/blockList.txt), [static.json](raw/f-ca-a05__seed-2/static.json) | [diff](changes/f-ca-a05__seed-2.diff) |
| f-ca-a05__seed-3 | completed | 0.0729 | 0.0387 | 10000.0 | 800.0 | [stdout.txt](raw/f-ca-a05__seed-3/stdout.txt), [stderr.txt](raw/f-ca-a05__seed-3/stderr.txt), [blockList.txt](raw/f-ca-a05__seed-3/blockList.txt), [static.json](raw/f-ca-a05__seed-3/static.json) | [diff](changes/f-ca-a05__seed-3.diff) |
| f-ca-a10__seed-1 | completed | 0.1120 | 0.0737 | 10000.0 | 800.0 | [stdout.txt](raw/f-ca-a10__seed-1/stdout.txt), [stderr.txt](raw/f-ca-a10__seed-1/stderr.txt), [blockList.txt](raw/f-ca-a10__seed-1/blockList.txt), [static.json](raw/f-ca-a10__seed-1/static.json) | [diff](changes/f-ca-a10__seed-1.diff) |
| f-ca-a10__seed-2 | completed | 0.1236 | 0.0862 | 10000.0 | 800.0 | [stdout.txt](raw/f-ca-a10__seed-2/stdout.txt), [stderr.txt](raw/f-ca-a10__seed-2/stderr.txt), [blockList.txt](raw/f-ca-a10__seed-2/blockList.txt), [static.json](raw/f-ca-a10__seed-2/static.json) | [diff](changes/f-ca-a10__seed-2.diff) |
| f-ca-a10__seed-3 | completed | 0.1010 | 0.0725 | 10000.0 | 800.0 | [stdout.txt](raw/f-ca-a10__seed-3/stdout.txt), [stderr.txt](raw/f-ca-a10__seed-3/stderr.txt), [blockList.txt](raw/f-ca-a10__seed-3/blockList.txt), [static.json](raw/f-ca-a10__seed-3/static.json) | [diff](changes/f-ca-a10__seed-3.diff) |
| f-ca-a15__seed-1 | completed | 0.1595 | 0.1275 | 10000.0 | 800.0 | [stdout.txt](raw/f-ca-a15__seed-1/stdout.txt), [stderr.txt](raw/f-ca-a15__seed-1/stderr.txt), [blockList.txt](raw/f-ca-a15__seed-1/blockList.txt), [static.json](raw/f-ca-a15__seed-1/static.json) | [diff](changes/f-ca-a15__seed-1.diff) |
| f-ca-a15__seed-2 | completed | 0.1322 | 0.1062 | 10000.0 | 800.0 | [stdout.txt](raw/f-ca-a15__seed-2/stdout.txt), [stderr.txt](raw/f-ca-a15__seed-2/stderr.txt), [blockList.txt](raw/f-ca-a15__seed-2/blockList.txt), [static.json](raw/f-ca-a15__seed-2/static.json) | [diff](changes/f-ca-a15__seed-2.diff) |
| f-ca-a15__seed-3 | completed | 0.1284 | 0.0838 | 10000.0 | 800.0 | [stdout.txt](raw/f-ca-a15__seed-3/stdout.txt), [stderr.txt](raw/f-ca-a15__seed-3/stderr.txt), [blockList.txt](raw/f-ca-a15__seed-3/blockList.txt), [static.json](raw/f-ca-a15__seed-3/static.json) | [diff](changes/f-ca-a15__seed-3.diff) |
| f-ca-a20__seed-1 | completed | 0.1934 | 0.2137 | 10000.0 | 800.0 | [stdout.txt](raw/f-ca-a20__seed-1/stdout.txt), [stderr.txt](raw/f-ca-a20__seed-1/stderr.txt), [blockList.txt](raw/f-ca-a20__seed-1/blockList.txt), [static.json](raw/f-ca-a20__seed-1/static.json) | [diff](changes/f-ca-a20__seed-1.diff) |
| f-ca-a20__seed-2 | completed | 0.1810 | 0.1825 | 10000.0 | 800.0 | [stdout.txt](raw/f-ca-a20__seed-2/stdout.txt), [stderr.txt](raw/f-ca-a20__seed-2/stderr.txt), [blockList.txt](raw/f-ca-a20__seed-2/blockList.txt), [static.json](raw/f-ca-a20__seed-2/static.json) | [diff](changes/f-ca-a20__seed-2.diff) |
| f-ca-a20__seed-3 | completed | 0.1725 | 0.1412 | 10000.0 | 800.0 | [stdout.txt](raw/f-ca-a20__seed-3/stdout.txt), [stderr.txt](raw/f-ca-a20__seed-3/stderr.txt), [blockList.txt](raw/f-ca-a20__seed-3/blockList.txt), [static.json](raw/f-ca-a20__seed-3/static.json) | [diff](changes/f-ca-a20__seed-3.diff) |
| f-ca-a25__seed-1 | completed | 0.2313 | 0.2250 | 10000.0 | 800.0 | [stdout.txt](raw/f-ca-a25__seed-1/stdout.txt), [stderr.txt](raw/f-ca-a25__seed-1/stderr.txt), [blockList.txt](raw/f-ca-a25__seed-1/blockList.txt), [static.json](raw/f-ca-a25__seed-1/static.json) | [diff](changes/f-ca-a25__seed-1.diff) |
| f-ca-a25__seed-2 | completed | 0.2335 | 0.2900 | 10000.0 | 800.0 | [stdout.txt](raw/f-ca-a25__seed-2/stdout.txt), [stderr.txt](raw/f-ca-a25__seed-2/stderr.txt), [blockList.txt](raw/f-ca-a25__seed-2/blockList.txt), [static.json](raw/f-ca-a25__seed-2/static.json) | [diff](changes/f-ca-a25__seed-2.diff) |
| f-ca-a25__seed-3 | completed | 0.1835 | 0.1825 | 10000.0 | 800.0 | [stdout.txt](raw/f-ca-a25__seed-3/stdout.txt), [stderr.txt](raw/f-ca-a25__seed-3/stderr.txt), [blockList.txt](raw/f-ca-a25__seed-3/blockList.txt), [static.json](raw/f-ca-a25__seed-3/static.json) | [diff](changes/f-ca-a25__seed-3.diff) |
| f-ca-a30__seed-1 | completed | 0.2500 | 0.3075 | 10000.0 | 800.0 | [stdout.txt](raw/f-ca-a30__seed-1/stdout.txt), [stderr.txt](raw/f-ca-a30__seed-1/stderr.txt), [blockList.txt](raw/f-ca-a30__seed-1/blockList.txt), [static.json](raw/f-ca-a30__seed-1/static.json) | [diff](changes/f-ca-a30__seed-1.diff) |
| f-ca-a30__seed-2 | completed | 0.2429 | 0.3125 | 10000.0 | 800.0 | [stdout.txt](raw/f-ca-a30__seed-2/stdout.txt), [stderr.txt](raw/f-ca-a30__seed-2/stderr.txt), [blockList.txt](raw/f-ca-a30__seed-2/blockList.txt), [static.json](raw/f-ca-a30__seed-2/static.json) | [diff](changes/f-ca-a30__seed-2.diff) |
| f-ca-a30__seed-3 | completed | 0.2364 | 0.2988 | 10000.0 | 800.0 | [stdout.txt](raw/f-ca-a30__seed-3/stdout.txt), [stderr.txt](raw/f-ca-a30__seed-3/stderr.txt), [blockList.txt](raw/f-ca-a30__seed-3/blockList.txt), [static.json](raw/f-ca-a30__seed-3/static.json) | [diff](changes/f-ca-a30__seed-3.diff) |
| f-ca-a35__seed-1 | completed | 0.2918 | 0.4375 | 10000.0 | 800.0 | [stdout.txt](raw/f-ca-a35__seed-1/stdout.txt), [stderr.txt](raw/f-ca-a35__seed-1/stderr.txt), [blockList.txt](raw/f-ca-a35__seed-1/blockList.txt), [static.json](raw/f-ca-a35__seed-1/static.json) | [diff](changes/f-ca-a35__seed-1.diff) |
| f-ca-a35__seed-2 | completed | 0.2692 | 0.3800 | 10000.0 | 800.0 | [stdout.txt](raw/f-ca-a35__seed-2/stdout.txt), [stderr.txt](raw/f-ca-a35__seed-2/stderr.txt), [blockList.txt](raw/f-ca-a35__seed-2/blockList.txt), [static.json](raw/f-ca-a35__seed-2/static.json) | [diff](changes/f-ca-a35__seed-2.diff) |
| f-ca-a35__seed-3 | completed | 0.2745 | 0.3650 | 10000.0 | 800.0 | [stdout.txt](raw/f-ca-a35__seed-3/stdout.txt), [stderr.txt](raw/f-ca-a35__seed-3/stderr.txt), [blockList.txt](raw/f-ca-a35__seed-3/blockList.txt), [static.json](raw/f-ca-a35__seed-3/static.json) | [diff](changes/f-ca-a35__seed-3.diff) |
| f-ca-a40__seed-1 | completed | 0.3375 | 0.5600 | 10000.0 | 800.0 | [stdout.txt](raw/f-ca-a40__seed-1/stdout.txt), [stderr.txt](raw/f-ca-a40__seed-1/stderr.txt), [blockList.txt](raw/f-ca-a40__seed-1/blockList.txt), [static.json](raw/f-ca-a40__seed-1/static.json) | [diff](changes/f-ca-a40__seed-1.diff) |
| f-ca-a40__seed-2 | completed | 0.3456 | 0.5500 | 10000.0 | 800.0 | [stdout.txt](raw/f-ca-a40__seed-2/stdout.txt), [stderr.txt](raw/f-ca-a40__seed-2/stderr.txt), [blockList.txt](raw/f-ca-a40__seed-2/blockList.txt), [static.json](raw/f-ca-a40__seed-2/static.json) | [diff](changes/f-ca-a40__seed-2.diff) |
| f-ca-a40__seed-3 | completed | 0.3397 | 0.5487 | 10000.0 | 800.0 | [stdout.txt](raw/f-ca-a40__seed-3/stdout.txt), [stderr.txt](raw/f-ca-a40__seed-3/stderr.txt), [blockList.txt](raw/f-ca-a40__seed-3/blockList.txt), [static.json](raw/f-ca-a40__seed-3/static.json) | [diff](changes/f-ca-a40__seed-3.diff) |
| l-small-a05__seed-1 | completed | 0.0610 | 0.0288 | 10000.0 | 800.0 | [stdout.txt](raw/l-small-a05__seed-1/stdout.txt), [stderr.txt](raw/l-small-a05__seed-1/stderr.txt), [blockList.txt](raw/l-small-a05__seed-1/blockList.txt), [static.json](raw/l-small-a05__seed-1/static.json) | [diff](changes/l-small-a05__seed-1.diff) |
| l-small-a05__seed-2 | completed | 0.0621 | 0.0362 | 10000.0 | 800.0 | [stdout.txt](raw/l-small-a05__seed-2/stdout.txt), [stderr.txt](raw/l-small-a05__seed-2/stderr.txt), [blockList.txt](raw/l-small-a05__seed-2/blockList.txt), [static.json](raw/l-small-a05__seed-2/static.json) | [diff](changes/l-small-a05__seed-2.diff) |
| l-small-a05__seed-3 | completed | 0.0718 | 0.0362 | 10000.0 | 800.0 | [stdout.txt](raw/l-small-a05__seed-3/stdout.txt), [stderr.txt](raw/l-small-a05__seed-3/stderr.txt), [blockList.txt](raw/l-small-a05__seed-3/blockList.txt), [static.json](raw/l-small-a05__seed-3/static.json) | [diff](changes/l-small-a05__seed-3.diff) |
| l-small-a10__seed-1 | completed | 0.1110 | 0.0700 | 10000.0 | 800.0 | [stdout.txt](raw/l-small-a10__seed-1/stdout.txt), [stderr.txt](raw/l-small-a10__seed-1/stderr.txt), [blockList.txt](raw/l-small-a10__seed-1/blockList.txt), [static.json](raw/l-small-a10__seed-1/static.json) | [diff](changes/l-small-a10__seed-1.diff) |
| l-small-a10__seed-2 | completed | 0.1030 | 0.0688 | 10000.0 | 800.0 | [stdout.txt](raw/l-small-a10__seed-2/stdout.txt), [stderr.txt](raw/l-small-a10__seed-2/stderr.txt), [blockList.txt](raw/l-small-a10__seed-2/blockList.txt), [static.json](raw/l-small-a10__seed-2/static.json) | [diff](changes/l-small-a10__seed-2.diff) |
| l-small-a10__seed-3 | completed | 0.0990 | 0.0663 | 10000.0 | 800.0 | [stdout.txt](raw/l-small-a10__seed-3/stdout.txt), [stderr.txt](raw/l-small-a10__seed-3/stderr.txt), [blockList.txt](raw/l-small-a10__seed-3/blockList.txt), [static.json](raw/l-small-a10__seed-3/static.json) | [diff](changes/l-small-a10__seed-3.diff) |
| l-small-a15__seed-1 | completed | 0.1682 | 0.1212 | 10000.0 | 800.0 | [stdout.txt](raw/l-small-a15__seed-1/stdout.txt), [stderr.txt](raw/l-small-a15__seed-1/stderr.txt), [blockList.txt](raw/l-small-a15__seed-1/blockList.txt), [static.json](raw/l-small-a15__seed-1/static.json) | [diff](changes/l-small-a15__seed-1.diff) |
| l-small-a15__seed-2 | completed | 0.1322 | 0.0925 | 10000.0 | 800.0 | [stdout.txt](raw/l-small-a15__seed-2/stdout.txt), [stderr.txt](raw/l-small-a15__seed-2/stderr.txt), [blockList.txt](raw/l-small-a15__seed-2/blockList.txt), [static.json](raw/l-small-a15__seed-2/static.json) | [diff](changes/l-small-a15__seed-2.diff) |
| l-small-a15__seed-3 | completed | 0.1387 | 0.1013 | 10000.0 | 800.0 | [stdout.txt](raw/l-small-a15__seed-3/stdout.txt), [stderr.txt](raw/l-small-a15__seed-3/stderr.txt), [blockList.txt](raw/l-small-a15__seed-3/blockList.txt), [static.json](raw/l-small-a15__seed-3/static.json) | [diff](changes/l-small-a15__seed-3.diff) |
| l-small-a20__seed-1 | completed | 0.1893 | 0.1750 | 10000.0 | 800.0 | [stdout.txt](raw/l-small-a20__seed-1/stdout.txt), [stderr.txt](raw/l-small-a20__seed-1/stderr.txt), [blockList.txt](raw/l-small-a20__seed-1/blockList.txt), [static.json](raw/l-small-a20__seed-1/static.json) | [diff](changes/l-small-a20__seed-1.diff) |
| l-small-a20__seed-2 | completed | 0.1925 | 0.1800 | 10000.0 | 800.0 | [stdout.txt](raw/l-small-a20__seed-2/stdout.txt), [stderr.txt](raw/l-small-a20__seed-2/stderr.txt), [blockList.txt](raw/l-small-a20__seed-2/blockList.txt), [static.json](raw/l-small-a20__seed-2/static.json) | [diff](changes/l-small-a20__seed-2.diff) |
| l-small-a20__seed-3 | completed | 0.1860 | 0.1550 | 10000.0 | 800.0 | [stdout.txt](raw/l-small-a20__seed-3/stdout.txt), [stderr.txt](raw/l-small-a20__seed-3/stderr.txt), [blockList.txt](raw/l-small-a20__seed-3/blockList.txt), [static.json](raw/l-small-a20__seed-3/static.json) | [diff](changes/l-small-a20__seed-3.diff) |
| l-small-a25__seed-1 | completed | 0.2393 | 0.2650 | 10000.0 | 800.0 | [stdout.txt](raw/l-small-a25__seed-1/stdout.txt), [stderr.txt](raw/l-small-a25__seed-1/stderr.txt), [blockList.txt](raw/l-small-a25__seed-1/blockList.txt), [static.json](raw/l-small-a25__seed-1/static.json) | [diff](changes/l-small-a25__seed-1.diff) |
| l-small-a25__seed-2 | completed | 0.2651 | 0.3237 | 10000.0 | 800.0 | [stdout.txt](raw/l-small-a25__seed-2/stdout.txt), [stderr.txt](raw/l-small-a25__seed-2/stderr.txt), [blockList.txt](raw/l-small-a25__seed-2/blockList.txt), [static.json](raw/l-small-a25__seed-2/static.json) | [diff](changes/l-small-a25__seed-2.diff) |
| l-small-a25__seed-3 | completed | 0.2364 | 0.2600 | 10000.0 | 800.0 | [stdout.txt](raw/l-small-a25__seed-3/stdout.txt), [stderr.txt](raw/l-small-a25__seed-3/stderr.txt), [blockList.txt](raw/l-small-a25__seed-3/blockList.txt), [static.json](raw/l-small-a25__seed-3/static.json) | [diff](changes/l-small-a25__seed-3.diff) |
| l-small-a30__seed-1 | completed | 0.2493 | 0.2725 | 10000.0 | 800.0 | [stdout.txt](raw/l-small-a30__seed-1/stdout.txt), [stderr.txt](raw/l-small-a30__seed-1/stderr.txt), [blockList.txt](raw/l-small-a30__seed-1/blockList.txt), [static.json](raw/l-small-a30__seed-1/static.json) | [diff](changes/l-small-a30__seed-1.diff) |
| l-small-a30__seed-2 | completed | 0.2725 | 0.3350 | 10000.0 | 800.0 | [stdout.txt](raw/l-small-a30__seed-2/stdout.txt), [stderr.txt](raw/l-small-a30__seed-2/stderr.txt), [blockList.txt](raw/l-small-a30__seed-2/blockList.txt), [static.json](raw/l-small-a30__seed-2/static.json) | [diff](changes/l-small-a30__seed-2.diff) |
| l-small-a30__seed-3 | completed | 0.2465 | 0.2612 | 10000.0 | 800.0 | [stdout.txt](raw/l-small-a30__seed-3/stdout.txt), [stderr.txt](raw/l-small-a30__seed-3/stderr.txt), [blockList.txt](raw/l-small-a30__seed-3/blockList.txt), [static.json](raw/l-small-a30__seed-3/static.json) | [diff](changes/l-small-a30__seed-3.diff) |
| l-small-a35__seed-1 | completed | 0.3095 | 0.4788 | 10000.0 | 800.0 | [stdout.txt](raw/l-small-a35__seed-1/stdout.txt), [stderr.txt](raw/l-small-a35__seed-1/stderr.txt), [blockList.txt](raw/l-small-a35__seed-1/blockList.txt), [static.json](raw/l-small-a35__seed-1/static.json) | [diff](changes/l-small-a35__seed-1.diff) |
| l-small-a35__seed-2 | completed | 0.3071 | 0.4387 | 10000.0 | 800.0 | [stdout.txt](raw/l-small-a35__seed-2/stdout.txt), [stderr.txt](raw/l-small-a35__seed-2/stderr.txt), [blockList.txt](raw/l-small-a35__seed-2/blockList.txt), [static.json](raw/l-small-a35__seed-2/static.json) | [diff](changes/l-small-a35__seed-2.diff) |
| l-small-a35__seed-3 | completed | 0.3142 | 0.4400 | 10000.0 | 800.0 | [stdout.txt](raw/l-small-a35__seed-3/stdout.txt), [stderr.txt](raw/l-small-a35__seed-3/stderr.txt), [blockList.txt](raw/l-small-a35__seed-3/blockList.txt), [static.json](raw/l-small-a35__seed-3/static.json) | [diff](changes/l-small-a35__seed-3.diff) |
| l-small-a40__seed-1 | completed | 0.3514 | 0.5775 | 10000.0 | 800.0 | [stdout.txt](raw/l-small-a40__seed-1/stdout.txt), [stderr.txt](raw/l-small-a40__seed-1/stderr.txt), [blockList.txt](raw/l-small-a40__seed-1/blockList.txt), [static.json](raw/l-small-a40__seed-1/static.json) | [diff](changes/l-small-a40__seed-1.diff) |
| l-small-a40__seed-2 | completed | 0.3467 | 0.5750 | 10000.0 | 800.0 | [stdout.txt](raw/l-small-a40__seed-2/stdout.txt), [stderr.txt](raw/l-small-a40__seed-2/stderr.txt), [blockList.txt](raw/l-small-a40__seed-2/blockList.txt), [static.json](raw/l-small-a40__seed-2/static.json) | [diff](changes/l-small-a40__seed-2.diff) |
| l-small-a40__seed-3 | completed | 0.3407 | 0.5312 | 10000.0 | 800.0 | [stdout.txt](raw/l-small-a40__seed-3/stdout.txt), [stderr.txt](raw/l-small-a40__seed-3/stderr.txt), [blockList.txt](raw/l-small-a40__seed-3/blockList.txt), [static.json](raw/l-small-a40__seed-3/static.json) | [diff](changes/l-small-a40__seed-3.diff) |
| l-first-a05__seed-1 | completed | 0.0599 | 0.0512 | 10000.0 | 800.0 | [stdout.txt](raw/l-first-a05__seed-1/stdout.txt), [stderr.txt](raw/l-first-a05__seed-1/stderr.txt), [blockList.txt](raw/l-first-a05__seed-1/blockList.txt), [static.json](raw/l-first-a05__seed-1/static.json) | [diff](changes/l-first-a05__seed-1.diff) |
| l-first-a05__seed-2 | completed | 0.0565 | 0.0512 | 10000.0 | 800.0 | [stdout.txt](raw/l-first-a05__seed-2/stdout.txt), [stderr.txt](raw/l-first-a05__seed-2/stderr.txt), [blockList.txt](raw/l-first-a05__seed-2/blockList.txt), [static.json](raw/l-first-a05__seed-2/static.json) | [diff](changes/l-first-a05__seed-2.diff) |
| l-first-a05__seed-3 | completed | 0.0565 | 0.0525 | 10000.0 | 800.0 | [stdout.txt](raw/l-first-a05__seed-3/stdout.txt), [stderr.txt](raw/l-first-a05__seed-3/stderr.txt), [blockList.txt](raw/l-first-a05__seed-3/blockList.txt), [static.json](raw/l-first-a05__seed-3/static.json) | [diff](changes/l-first-a05__seed-3.diff) |
| l-first-a10__seed-1 | completed | 0.1159 | 0.1288 | 10000.0 | 800.0 | [stdout.txt](raw/l-first-a10__seed-1/stdout.txt), [stderr.txt](raw/l-first-a10__seed-1/stderr.txt), [blockList.txt](raw/l-first-a10__seed-1/blockList.txt), [static.json](raw/l-first-a10__seed-1/static.json) | [diff](changes/l-first-a10__seed-1.diff) |
| l-first-a10__seed-2 | completed | 0.1110 | 0.1200 | 10000.0 | 800.0 | [stdout.txt](raw/l-first-a10__seed-2/stdout.txt), [stderr.txt](raw/l-first-a10__seed-2/stderr.txt), [blockList.txt](raw/l-first-a10__seed-2/blockList.txt), [static.json](raw/l-first-a10__seed-2/static.json) | [diff](changes/l-first-a10__seed-2.diff) |
| l-first-a10__seed-3 | completed | 0.0929 | 0.1025 | 10000.0 | 800.0 | [stdout.txt](raw/l-first-a10__seed-3/stdout.txt), [stderr.txt](raw/l-first-a10__seed-3/stderr.txt), [blockList.txt](raw/l-first-a10__seed-3/blockList.txt), [static.json](raw/l-first-a10__seed-3/static.json) | [diff](changes/l-first-a10__seed-3.diff) |
| l-first-a15__seed-1 | completed | 0.1470 | 0.1963 | 10000.0 | 800.0 | [stdout.txt](raw/l-first-a15__seed-1/stdout.txt), [stderr.txt](raw/l-first-a15__seed-1/stderr.txt), [blockList.txt](raw/l-first-a15__seed-1/blockList.txt), [static.json](raw/l-first-a15__seed-1/static.json) | [diff](changes/l-first-a15__seed-1.diff) |
| l-first-a15__seed-2 | completed | 0.1470 | 0.1925 | 10000.0 | 800.0 | [stdout.txt](raw/l-first-a15__seed-2/stdout.txt), [stderr.txt](raw/l-first-a15__seed-2/stderr.txt), [blockList.txt](raw/l-first-a15__seed-2/blockList.txt), [static.json](raw/l-first-a15__seed-2/static.json) | [diff](changes/l-first-a15__seed-2.diff) |
| l-first-a15__seed-3 | completed | 0.1322 | 0.1512 | 10000.0 | 800.0 | [stdout.txt](raw/l-first-a15__seed-3/stdout.txt), [stderr.txt](raw/l-first-a15__seed-3/stderr.txt), [blockList.txt](raw/l-first-a15__seed-3/blockList.txt), [static.json](raw/l-first-a15__seed-3/static.json) | [diff](changes/l-first-a15__seed-3.diff) |
| l-first-a20__seed-1 | completed | 0.2014 | 0.2963 | 10000.0 | 800.0 | [stdout.txt](raw/l-first-a20__seed-1/stdout.txt), [stderr.txt](raw/l-first-a20__seed-1/stderr.txt), [blockList.txt](raw/l-first-a20__seed-1/blockList.txt), [static.json](raw/l-first-a20__seed-1/static.json) | [diff](changes/l-first-a20__seed-1.diff) |
| l-first-a20__seed-2 | completed | 0.1604 | 0.2238 | 10000.0 | 800.0 | [stdout.txt](raw/l-first-a20__seed-2/stdout.txt), [stderr.txt](raw/l-first-a20__seed-2/stderr.txt), [blockList.txt](raw/l-first-a20__seed-2/blockList.txt), [static.json](raw/l-first-a20__seed-2/static.json) | [diff](changes/l-first-a20__seed-2.diff) |
| l-first-a20__seed-3 | completed | 0.1699 | 0.2487 | 10000.0 | 800.0 | [stdout.txt](raw/l-first-a20__seed-3/stdout.txt), [stderr.txt](raw/l-first-a20__seed-3/stderr.txt), [blockList.txt](raw/l-first-a20__seed-3/blockList.txt), [static.json](raw/l-first-a20__seed-3/static.json) | [diff](changes/l-first-a20__seed-3.diff) |
| l-first-a25__seed-1 | completed | 0.2208 | 0.3488 | 10000.0 | 800.0 | [stdout.txt](raw/l-first-a25__seed-1/stdout.txt), [stderr.txt](raw/l-first-a25__seed-1/stderr.txt), [blockList.txt](raw/l-first-a25__seed-1/blockList.txt), [static.json](raw/l-first-a25__seed-1/static.json) | [diff](changes/l-first-a25__seed-1.diff) |
| l-first-a25__seed-2 | completed | 0.2223 | 0.3725 | 10000.0 | 800.0 | [stdout.txt](raw/l-first-a25__seed-2/stdout.txt), [stderr.txt](raw/l-first-a25__seed-2/stderr.txt), [blockList.txt](raw/l-first-a25__seed-2/blockList.txt), [static.json](raw/l-first-a25__seed-2/static.json) | [diff](changes/l-first-a25__seed-2.diff) |
| l-first-a25__seed-3 | completed | 0.1868 | 0.2800 | 10000.0 | 800.0 | [stdout.txt](raw/l-first-a25__seed-3/stdout.txt), [stderr.txt](raw/l-first-a25__seed-3/stderr.txt), [blockList.txt](raw/l-first-a25__seed-3/blockList.txt), [static.json](raw/l-first-a25__seed-3/static.json) | [diff](changes/l-first-a25__seed-3.diff) |
| l-first-a30__seed-1 | completed | 0.2422 | 0.4075 | 10000.0 | 800.0 | [stdout.txt](raw/l-first-a30__seed-1/stdout.txt), [stderr.txt](raw/l-first-a30__seed-1/stderr.txt), [blockList.txt](raw/l-first-a30__seed-1/blockList.txt), [static.json](raw/l-first-a30__seed-1/static.json) | [diff](changes/l-first-a30__seed-1.diff) |
| l-first-a30__seed-2 | completed | 0.2576 | 0.4462 | 10000.0 | 800.0 | [stdout.txt](raw/l-first-a30__seed-2/stdout.txt), [stderr.txt](raw/l-first-a30__seed-2/stderr.txt), [blockList.txt](raw/l-first-a30__seed-2/blockList.txt), [static.json](raw/l-first-a30__seed-2/static.json) | [diff](changes/l-first-a30__seed-2.diff) |
| l-first-a30__seed-3 | completed | 0.2178 | 0.3362 | 10000.0 | 800.0 | [stdout.txt](raw/l-first-a30__seed-3/stdout.txt), [stderr.txt](raw/l-first-a30__seed-3/stderr.txt), [blockList.txt](raw/l-first-a30__seed-3/blockList.txt), [static.json](raw/l-first-a30__seed-3/static.json) | [diff](changes/l-first-a30__seed-3.diff) |
| l-first-a35__seed-1 | completed | 0.2816 | 0.5312 | 10000.0 | 800.0 | [stdout.txt](raw/l-first-a35__seed-1/stdout.txt), [stderr.txt](raw/l-first-a35__seed-1/stderr.txt), [blockList.txt](raw/l-first-a35__seed-1/blockList.txt), [static.json](raw/l-first-a35__seed-1/static.json) | [diff](changes/l-first-a35__seed-1.diff) |
| l-first-a35__seed-2 | completed | 0.2692 | 0.4975 | 10000.0 | 800.0 | [stdout.txt](raw/l-first-a35__seed-2/stdout.txt), [stderr.txt](raw/l-first-a35__seed-2/stderr.txt), [blockList.txt](raw/l-first-a35__seed-2/blockList.txt), [static.json](raw/l-first-a35__seed-2/static.json) | [diff](changes/l-first-a35__seed-2.diff) |
| l-first-a35__seed-3 | completed | 0.2692 | 0.4863 | 10000.0 | 800.0 | [stdout.txt](raw/l-first-a35__seed-3/stdout.txt), [stderr.txt](raw/l-first-a35__seed-3/stderr.txt), [blockList.txt](raw/l-first-a35__seed-3/blockList.txt), [static.json](raw/l-first-a35__seed-3/static.json) | [diff](changes/l-first-a35__seed-3.diff) |
| l-first-a40__seed-1 | completed | 0.2968 | 0.5938 | 10000.0 | 800.0 | [stdout.txt](raw/l-first-a40__seed-1/stdout.txt), [stderr.txt](raw/l-first-a40__seed-1/stderr.txt), [blockList.txt](raw/l-first-a40__seed-1/blockList.txt), [static.json](raw/l-first-a40__seed-1/static.json) | [diff](changes/l-first-a40__seed-1.diff) |
| l-first-a40__seed-2 | completed | 0.2771 | 0.5450 | 10000.0 | 800.0 | [stdout.txt](raw/l-first-a40__seed-2/stdout.txt), [stderr.txt](raw/l-first-a40__seed-2/stderr.txt), [blockList.txt](raw/l-first-a40__seed-2/blockList.txt), [static.json](raw/l-first-a40__seed-2/static.json) | [diff](changes/l-first-a40__seed-2.diff) |
| l-first-a40__seed-3 | completed | 0.2842 | 0.5387 | 10000.0 | 800.0 | [stdout.txt](raw/l-first-a40__seed-3/stdout.txt), [stderr.txt](raw/l-first-a40__seed-3/stderr.txt), [blockList.txt](raw/l-first-a40__seed-3/blockList.txt), [static.json](raw/l-first-a40__seed-3/static.json) | [diff](changes/l-first-a40__seed-3.diff) |
| l-ca-a05__seed-1 | completed | 0.0610 | 0.0288 | 10000.0 | 800.0 | [stdout.txt](raw/l-ca-a05__seed-1/stdout.txt), [stderr.txt](raw/l-ca-a05__seed-1/stderr.txt), [blockList.txt](raw/l-ca-a05__seed-1/blockList.txt), [static.json](raw/l-ca-a05__seed-1/static.json) | [diff](changes/l-ca-a05__seed-1.diff) |
| l-ca-a05__seed-2 | completed | 0.0664 | 0.0362 | 10000.0 | 800.0 | [stdout.txt](raw/l-ca-a05__seed-2/stdout.txt), [stderr.txt](raw/l-ca-a05__seed-2/stderr.txt), [blockList.txt](raw/l-ca-a05__seed-2/blockList.txt), [static.json](raw/l-ca-a05__seed-2/static.json) | [diff](changes/l-ca-a05__seed-2.diff) |
| l-ca-a05__seed-3 | completed | 0.0729 | 0.0362 | 10000.0 | 800.0 | [stdout.txt](raw/l-ca-a05__seed-3/stdout.txt), [stderr.txt](raw/l-ca-a05__seed-3/stderr.txt), [blockList.txt](raw/l-ca-a05__seed-3/blockList.txt), [static.json](raw/l-ca-a05__seed-3/static.json) | [diff](changes/l-ca-a05__seed-3.diff) |
| l-ca-a10__seed-1 | completed | 0.1060 | 0.0587 | 10000.0 | 800.0 | [stdout.txt](raw/l-ca-a10__seed-1/stdout.txt), [stderr.txt](raw/l-ca-a10__seed-1/stderr.txt), [blockList.txt](raw/l-ca-a10__seed-1/blockList.txt), [static.json](raw/l-ca-a10__seed-1/static.json) | [diff](changes/l-ca-a10__seed-1.diff) |
| l-ca-a10__seed-2 | completed | 0.1050 | 0.0737 | 10000.0 | 800.0 | [stdout.txt](raw/l-ca-a10__seed-2/stdout.txt), [stderr.txt](raw/l-ca-a10__seed-2/stderr.txt), [blockList.txt](raw/l-ca-a10__seed-2/blockList.txt), [static.json](raw/l-ca-a10__seed-2/static.json) | [diff](changes/l-ca-a10__seed-2.diff) |
| l-ca-a10__seed-3 | completed | 0.1010 | 0.0512 | 10000.0 | 800.0 | [stdout.txt](raw/l-ca-a10__seed-3/stdout.txt), [stderr.txt](raw/l-ca-a10__seed-3/stderr.txt), [blockList.txt](raw/l-ca-a10__seed-3/blockList.txt), [static.json](raw/l-ca-a10__seed-3/static.json) | [diff](changes/l-ca-a10__seed-3.diff) |
| l-ca-a15__seed-1 | completed | 0.1595 | 0.1075 | 10000.0 | 800.0 | [stdout.txt](raw/l-ca-a15__seed-1/stdout.txt), [stderr.txt](raw/l-ca-a15__seed-1/stderr.txt), [blockList.txt](raw/l-ca-a15__seed-1/blockList.txt), [static.json](raw/l-ca-a15__seed-1/static.json) | [diff](changes/l-ca-a15__seed-1.diff) |
| l-ca-a15__seed-2 | completed | 0.1312 | 0.0925 | 10000.0 | 800.0 | [stdout.txt](raw/l-ca-a15__seed-2/stdout.txt), [stderr.txt](raw/l-ca-a15__seed-2/stderr.txt), [blockList.txt](raw/l-ca-a15__seed-2/blockList.txt), [static.json](raw/l-ca-a15__seed-2/static.json) | [diff](changes/l-ca-a15__seed-2.diff) |
| l-ca-a15__seed-3 | completed | 0.1506 | 0.1062 | 10000.0 | 800.0 | [stdout.txt](raw/l-ca-a15__seed-3/stdout.txt), [stderr.txt](raw/l-ca-a15__seed-3/stderr.txt), [blockList.txt](raw/l-ca-a15__seed-3/blockList.txt), [static.json](raw/l-ca-a15__seed-3/static.json) | [diff](changes/l-ca-a15__seed-3.diff) |
| l-ca-a20__seed-1 | completed | 0.1893 | 0.1412 | 10000.0 | 800.0 | [stdout.txt](raw/l-ca-a20__seed-1/stdout.txt), [stderr.txt](raw/l-ca-a20__seed-1/stderr.txt), [blockList.txt](raw/l-ca-a20__seed-1/blockList.txt), [static.json](raw/l-ca-a20__seed-1/static.json) | [diff](changes/l-ca-a20__seed-1.diff) |
| l-ca-a20__seed-2 | completed | 0.1801 | 0.1600 | 10000.0 | 800.0 | [stdout.txt](raw/l-ca-a20__seed-2/stdout.txt), [stderr.txt](raw/l-ca-a20__seed-2/stderr.txt), [blockList.txt](raw/l-ca-a20__seed-2/blockList.txt), [static.json](raw/l-ca-a20__seed-2/static.json) | [diff](changes/l-ca-a20__seed-2.diff) |
| l-ca-a20__seed-3 | completed | 0.1917 | 0.1537 | 10000.0 | 800.0 | [stdout.txt](raw/l-ca-a20__seed-3/stdout.txt), [stderr.txt](raw/l-ca-a20__seed-3/stderr.txt), [blockList.txt](raw/l-ca-a20__seed-3/blockList.txt), [static.json](raw/l-ca-a20__seed-3/static.json) | [diff](changes/l-ca-a20__seed-3.diff) |
| l-ca-a25__seed-1 | timeout: exceeded 2s | - | - | - | - | [stdout.txt](raw/l-ca-a25__seed-1/stdout.txt), [stderr.txt](raw/l-ca-a25__seed-1/stderr.txt), [static.json](raw/l-ca-a25__seed-1/static.json) | [diff](changes/l-ca-a25__seed-1.diff) |
| l-ca-a25__seed-2 | missing | - | - | - | - | - | - |
| l-ca-a25__seed-3 | missing | - | - | - | - | - | - |
| l-ca-a30__seed-1 | missing | - | - | - | - | - | - |
| l-ca-a30__seed-2 | missing | - | - | - | - | - | - |
| l-ca-a30__seed-3 | missing | - | - | - | - | - | - |
| l-ca-a35__seed-1 | missing | - | - | - | - | - | - |
| l-ca-a35__seed-2 | missing | - | - | - | - | - | - |
| l-ca-a35__seed-3 | missing | - | - | - | - | - | - |
| l-ca-a40__seed-1 | missing | - | - | - | - | - | - |
| l-ca-a40__seed-2 | missing | - | - | - | - | - | - |
| l-ca-a40__seed-3 | missing | - | - | - | - | - | - |
| t1-small-a05__seed-1 | missing | - | - | - | - | - | - |
| t1-small-a05__seed-2 | missing | - | - | - | - | - | - |
| t1-small-a05__seed-3 | missing | - | - | - | - | - | - |
| t1-small-a10__seed-1 | missing | - | - | - | - | - | - |
| t1-small-a10__seed-2 | missing | - | - | - | - | - | - |
| t1-small-a10__seed-3 | missing | - | - | - | - | - | - |
| t1-small-a15__seed-1 | missing | - | - | - | - | - | - |
| t1-small-a15__seed-2 | missing | - | - | - | - | - | - |
| t1-small-a15__seed-3 | missing | - | - | - | - | - | - |
| t1-small-a20__seed-1 | missing | - | - | - | - | - | - |
| t1-small-a20__seed-2 | missing | - | - | - | - | - | - |
| t1-small-a20__seed-3 | missing | - | - | - | - | - | - |
| t1-small-a25__seed-1 | missing | - | - | - | - | - | - |
| t1-small-a25__seed-2 | missing | - | - | - | - | - | - |
| t1-small-a25__seed-3 | missing | - | - | - | - | - | - |
| t1-small-a30__seed-1 | missing | - | - | - | - | - | - |
| t1-small-a30__seed-2 | missing | - | - | - | - | - | - |
| t1-small-a30__seed-3 | missing | - | - | - | - | - | - |
| t1-small-a35__seed-1 | missing | - | - | - | - | - | - |
| t1-small-a35__seed-2 | missing | - | - | - | - | - | - |
| t1-small-a35__seed-3 | missing | - | - | - | - | - | - |
| t1-small-a40__seed-1 | missing | - | - | - | - | - | - |
| t1-small-a40__seed-2 | missing | - | - | - | - | - | - |
| t1-small-a40__seed-3 | missing | - | - | - | - | - | - |
| t1-first-a05__seed-1 | missing | - | - | - | - | - | - |
| t1-first-a05__seed-2 | missing | - | - | - | - | - | - |
| t1-first-a05__seed-3 | missing | - | - | - | - | - | - |
| t1-first-a10__seed-1 | missing | - | - | - | - | - | - |
| t1-first-a10__seed-2 | missing | - | - | - | - | - | - |
| t1-first-a10__seed-3 | missing | - | - | - | - | - | - |
| t1-first-a15__seed-1 | missing | - | - | - | - | - | - |
| t1-first-a15__seed-2 | missing | - | - | - | - | - | - |
| t1-first-a15__seed-3 | missing | - | - | - | - | - | - |
| t1-first-a20__seed-1 | missing | - | - | - | - | - | - |
| t1-first-a20__seed-2 | missing | - | - | - | - | - | - |
| t1-first-a20__seed-3 | missing | - | - | - | - | - | - |
| t1-first-a25__seed-1 | missing | - | - | - | - | - | - |
| t1-first-a25__seed-2 | missing | - | - | - | - | - | - |
| t1-first-a25__seed-3 | missing | - | - | - | - | - | - |
| t1-first-a30__seed-1 | missing | - | - | - | - | - | - |
| t1-first-a30__seed-2 | missing | - | - | - | - | - | - |
| t1-first-a30__seed-3 | missing | - | - | - | - | - | - |
| t1-first-a35__seed-1 | missing | - | - | - | - | - | - |
| t1-first-a35__seed-2 | missing | - | - | - | - | - | - |
| t1-first-a35__seed-3 | missing | - | - | - | - | - | - |
| t1-first-a40__seed-1 | missing | - | - | - | - | - | - |
| t1-first-a40__seed-2 | missing | - | - | - | - | - | - |
| t1-first-a40__seed-3 | missing | - | - | - | - | - | - |
| t1-ca-a05__seed-1 | missing | - | - | - | - | - | - |
| t1-ca-a05__seed-2 | missing | - | - | - | - | - | - |
| t1-ca-a05__seed-3 | missing | - | - | - | - | - | - |
| t1-ca-a10__seed-1 | missing | - | - | - | - | - | - |
| t1-ca-a10__seed-2 | missing | - | - | - | - | - | - |
| t1-ca-a10__seed-3 | missing | - | - | - | - | - | - |
| t1-ca-a15__seed-1 | missing | - | - | - | - | - | - |
| t1-ca-a15__seed-2 | missing | - | - | - | - | - | - |
| t1-ca-a15__seed-3 | missing | - | - | - | - | - | - |
| t1-ca-a20__seed-1 | missing | - | - | - | - | - | - |
| t1-ca-a20__seed-2 | missing | - | - | - | - | - | - |
| t1-ca-a20__seed-3 | missing | - | - | - | - | - | - |
| t1-ca-a25__seed-1 | missing | - | - | - | - | - | - |
| t1-ca-a25__seed-2 | missing | - | - | - | - | - | - |
| t1-ca-a25__seed-3 | missing | - | - | - | - | - | - |
| t1-ca-a30__seed-1 | missing | - | - | - | - | - | - |
| t1-ca-a30__seed-2 | missing | - | - | - | - | - | - |
| t1-ca-a30__seed-3 | missing | - | - | - | - | - | - |
| t1-ca-a35__seed-1 | missing | - | - | - | - | - | - |
| t1-ca-a35__seed-2 | missing | - | - | - | - | - | - |
| t1-ca-a35__seed-3 | missing | - | - | - | - | - | - |
| t1-ca-a40__seed-1 | missing | - | - | - | - | - | - |
| t1-ca-a40__seed-2 | missing | - | - | - | - | - | - |
| t1-ca-a40__seed-3 | missing | - | - | - | - | - | - |

## Reproduce

Rerun the approved plan:

```bash
uv run abc-harness run runs/20261120-102217-6a74bc/plan.json
```

Recalculate a run's metrics from its raw output without the harness:

```bash
python3 scripts/recompute_metric.py runs/20261120-102217-6a74bc/raw/<run_id> --nodes <NUM_OF_NODES>
```
