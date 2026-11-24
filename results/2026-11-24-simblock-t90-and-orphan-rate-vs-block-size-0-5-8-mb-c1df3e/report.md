# SimBlock: t90 and orphan rate vs block size (0.5-8 MB)

- Task: `20261124-142354-c1df3e`
- Status: **completed** (all planned simulation runs completed)
- Plan version: `7fde81555b8430285e3af0873b98cc03fb9fa0dc5984c4d58095628785c6ed79`
- Simulator: simblock at `8a1285aa37b832385b0be2ae6f804885a4a7031f`
- Execution image: `sha256:de796d89f939969c4e398e4ca53741a921ed24173b4dbce2208e2a5043e1b41f` (built as `abc-harness-sim:simblock-8a1285a`)
- Active runtime: 377.1s; waiting for the researcher: 0.0s
- **Approved by tuning script, not by the researcher.**
- Researcher's request: In SimBlock, how do t90 and the orphan rate change as the block size grows from 0.5 MB to 8 MB? Use at least five sizes and draw a figure, and say which differences are larger than the spread across seeds.

Question: In SimBlock, how do t90 and the orphan rate change as block size grows from 0.5 MB to 8 MB, and which differences exceed the seed-to-seed spread?

## Agent summary

The agent wrote this summary. Every number in it must match the Results table below,
which is computed from `results.json` and the raw output.

**Run:** plan version 7fde8155…, with 10 configurations (5 block sizes × 2 relay settings) and 5/5 runs completed in each. None failed or timed out. The figure is `t90-orphan-vs-blocksize`.

**Setup:** 300 nodes, 400 blocks, 600 s interval. I ran the upstream compact-block relay (CBR 0.964) and a no-CBR series where every node relays full blocks. The CBR contrast is my addition. In the source, block size only matters on links that don't use compact blocks or when compact relay fails. No paper was cited, so the sizes and block count are my own choices.

**t90 (mean ± sd over 5 seeds)**

| Block size | CBR 0.964 | no CBR |
|---|---|---|
| 0.5 MB | 2189 ± 36 ms | 4456 ± 100 ms |
| 8 MB | 5240 ± 120 ms | 51347 ± 688 ms |

- t90 rises with block size at every step in both series. The seed sd is at most 1.3% of the mean (CBR) or 2.2% (no CBR), so every step is far larger than the spread.
- In the no-CBR series t90 roughly doubles with each doubling of size (4.5 s, 7.5 s, 13.8 s, 26.0 s, 51.3 s).

**Orphan rate**
- **No CBR:** it goes from 0.35% ± 0.38 at 0.5 MB to 4.39% ± 0.88 at 8 MB. The 2→4 MB and 4→8 MB steps are larger than the spread, as are the 8 MB and 4 MB means against 0.5 MB and 1 MB (3.05% ± 0.89 at 4 MB, 1.47% ± 0.86 at 2 MB). Differences between 0.5, 1 and 2 MB are about the size of one sd, so I can't separate them from noise.
- **CBR 0.964:** the means (0.15–0.55%) move up and down, with no clear trend. The sd is 0.18–0.41 points, so none of these differences exceeds the seed spread.

**Limits:**
- With 5 seeds, "larger than the spread" means a mean difference larger than the seed standard deviations. I ran no formal test.
- Orphans are rare at a 600 s interval, so the orphan estimates are noisy.
- Block size acts only through transmission delay. SimBlock has no transactions, and its network parameters were not varied.

## Planned versus completed runs

| Configuration | Planned | Completed | Not completed |
|---|---|---|---|
| cbr_s0p5 | 5 | 5 | - |
| cbr_s1 | 5 | 5 | - |
| cbr_s2 | 5 | 5 | - |
| cbr_s4 | 5 | 5 | - |
| cbr_s8 | 5 | 5 | - |
| nocbr_s0p5 | 5 | 5 | - |
| nocbr_s1 | 5 | 5 | - |
| nocbr_s2 | 5 | 5 | - |
| nocbr_s4 | 5 | 5 | - |
| nocbr_s8 | 5 | 5 | - |

## Results

Each value is the mean over completed runs, with the sample standard deviation and the number of runs. Built-in metric definitions are in `src/abc_harness/simulators/simblock.py`.

| Configuration | t90_ms | orphan_rate |
|---|---|---|
| cbr_s0p5 | 2189.4 ± 36.0 (n=5) | 0.0035 ± 0.0022 (n=5) |
| cbr_s1 | 2322.1 ± 18.7 (n=5) | 0.0025 ± 0.0018 (n=5) |
| cbr_s2 | 2638.2 ± 42.7 (n=5) | 0.0015 ± 0.0022 (n=5) |
| cbr_s4 | 3516.2 ± 72.3 (n=5) | 0.0040 ± 0.0033 (n=5) |
| cbr_s8 | 5240.3 ± 119.7 (n=5) | 0.0055 ± 0.0041 (n=5) |
| nocbr_s0p5 | 4456.5 ± 99.8 (n=5) | 0.0035 ± 0.0038 (n=5) |
| nocbr_s1 | 7548.7 ± 112.4 (n=5) | 0.0060 ± 0.0033 (n=5) |
| nocbr_s2 | 13751.8 ± 138.5 (n=5) | 0.0147 ± 0.0086 (n=5) |
| nocbr_s4 | 26010.6 ± 205.5 (n=5) | 0.0305 ± 0.0089 (n=5) |
| nocbr_s8 | 51347.1 ± 687.8 (n=5) | 0.0439 ± 0.0088 (n=5) |

## Figures

The agent drew these from this task's results with the scripts linked below, run in the plot image with the results read-only. Check a script to see where each plotted value comes from.

![t90 (left) and orphan rate (right) versus block size, for upstream compact-block relay (CBR_USAGE_RATE=0.964) and full-block relay (CBR_USAGE_RATE=0). Mean ± sample standard deviation over 5 seeds; 300 nodes, 400 blocks, 600 s interval.](figures/t90-orphan-vs-blocksize.png)

**t90-orphan-vs-blocksize**: t90 (left) and orphan rate (right) versus block size, for upstream compact-block relay (CBR_USAGE_RATE=0.964) and full-block relay (CBR_USAGE_RATE=0). Mean ± sample standard deviation over 5 seeds; 300 nodes, 400 blocks, 600 s interval. (script: [figures/t90-orphan-vs-blocksize.py](figures/t90-orphan-vs-blocksize.py) · [SVG](figures/t90-orphan-vs-blocksize.svg))


## Citations

The plan cites no paper.

1 searches found 10 papers, all listed in `literature.json`.

## Simulation runs

| Run | Status | t90_ms | orphan_rate | Raw output | Changes |
|---|---|---|---|---|---|
| cbr_s0p5__seed-1 | completed | 2189.2 | 0.0050 | [stdout.txt](raw/cbr_s0p5__seed-1/stdout.txt), [stderr.txt](raw/cbr_s0p5__seed-1/stderr.txt), [blockList.txt](raw/cbr_s0p5__seed-1/blockList.txt), [static.json](raw/cbr_s0p5__seed-1/static.json) | [diff](changes/cbr_s0p5__seed-1.diff) |
| cbr_s0p5__seed-2 | completed | 2170.5 | 0.0050 | [stdout.txt](raw/cbr_s0p5__seed-2/stdout.txt), [stderr.txt](raw/cbr_s0p5__seed-2/stderr.txt), [blockList.txt](raw/cbr_s0p5__seed-2/blockList.txt), [static.json](raw/cbr_s0p5__seed-2/static.json) | [diff](changes/cbr_s0p5__seed-2.diff) |
| cbr_s0p5__seed-3 | completed | 2195.1 | 0.0000 | [stdout.txt](raw/cbr_s0p5__seed-3/stdout.txt), [stderr.txt](raw/cbr_s0p5__seed-3/stderr.txt), [blockList.txt](raw/cbr_s0p5__seed-3/blockList.txt), [static.json](raw/cbr_s0p5__seed-3/static.json) | [diff](changes/cbr_s0p5__seed-3.diff) |
| cbr_s0p5__seed-4 | completed | 2244.5 | 0.0050 | [stdout.txt](raw/cbr_s0p5__seed-4/stdout.txt), [stderr.txt](raw/cbr_s0p5__seed-4/stderr.txt), [blockList.txt](raw/cbr_s0p5__seed-4/blockList.txt), [static.json](raw/cbr_s0p5__seed-4/static.json) | [diff](changes/cbr_s0p5__seed-4.diff) |
| cbr_s0p5__seed-5 | completed | 2147.7 | 0.0025 | [stdout.txt](raw/cbr_s0p5__seed-5/stdout.txt), [stderr.txt](raw/cbr_s0p5__seed-5/stderr.txt), [blockList.txt](raw/cbr_s0p5__seed-5/blockList.txt), [static.json](raw/cbr_s0p5__seed-5/static.json) | [diff](changes/cbr_s0p5__seed-5.diff) |
| cbr_s1__seed-1 | completed | 2328.7 | 0.0025 | [stdout.txt](raw/cbr_s1__seed-1/stdout.txt), [stderr.txt](raw/cbr_s1__seed-1/stderr.txt), [blockList.txt](raw/cbr_s1__seed-1/blockList.txt), [static.json](raw/cbr_s1__seed-1/static.json) | [diff](changes/cbr_s1__seed-1.diff) |
| cbr_s1__seed-2 | completed | 2332.6 | 0.0000 | [stdout.txt](raw/cbr_s1__seed-2/stdout.txt), [stderr.txt](raw/cbr_s1__seed-2/stderr.txt), [blockList.txt](raw/cbr_s1__seed-2/blockList.txt), [static.json](raw/cbr_s1__seed-2/static.json) | [diff](changes/cbr_s1__seed-2.diff) |
| cbr_s1__seed-3 | completed | 2307.3 | 0.0025 | [stdout.txt](raw/cbr_s1__seed-3/stdout.txt), [stderr.txt](raw/cbr_s1__seed-3/stderr.txt), [blockList.txt](raw/cbr_s1__seed-3/blockList.txt), [static.json](raw/cbr_s1__seed-3/static.json) | [diff](changes/cbr_s1__seed-3.diff) |
| cbr_s1__seed-4 | completed | 2298.3 | 0.0025 | [stdout.txt](raw/cbr_s1__seed-4/stdout.txt), [stderr.txt](raw/cbr_s1__seed-4/stderr.txt), [blockList.txt](raw/cbr_s1__seed-4/blockList.txt), [static.json](raw/cbr_s1__seed-4/static.json) | [diff](changes/cbr_s1__seed-4.diff) |
| cbr_s1__seed-5 | completed | 2343.6 | 0.0050 | [stdout.txt](raw/cbr_s1__seed-5/stdout.txt), [stderr.txt](raw/cbr_s1__seed-5/stderr.txt), [blockList.txt](raw/cbr_s1__seed-5/blockList.txt), [static.json](raw/cbr_s1__seed-5/static.json) | [diff](changes/cbr_s1__seed-5.diff) |
| cbr_s2__seed-1 | completed | 2619.2 | 0.0000 | [stdout.txt](raw/cbr_s2__seed-1/stdout.txt), [stderr.txt](raw/cbr_s2__seed-1/stderr.txt), [blockList.txt](raw/cbr_s2__seed-1/blockList.txt), [static.json](raw/cbr_s2__seed-1/static.json) | [diff](changes/cbr_s2__seed-1.diff) |
| cbr_s2__seed-2 | completed | 2599.0 | 0.0025 | [stdout.txt](raw/cbr_s2__seed-2/stdout.txt), [stderr.txt](raw/cbr_s2__seed-2/stderr.txt), [blockList.txt](raw/cbr_s2__seed-2/blockList.txt), [static.json](raw/cbr_s2__seed-2/static.json) | [diff](changes/cbr_s2__seed-2.diff) |
| cbr_s2__seed-3 | completed | 2637.7 | 0.0050 | [stdout.txt](raw/cbr_s2__seed-3/stdout.txt), [stderr.txt](raw/cbr_s2__seed-3/stderr.txt), [blockList.txt](raw/cbr_s2__seed-3/blockList.txt), [static.json](raw/cbr_s2__seed-3/static.json) | [diff](changes/cbr_s2__seed-3.diff) |
| cbr_s2__seed-4 | completed | 2710.3 | 0.0000 | [stdout.txt](raw/cbr_s2__seed-4/stdout.txt), [stderr.txt](raw/cbr_s2__seed-4/stderr.txt), [blockList.txt](raw/cbr_s2__seed-4/blockList.txt), [static.json](raw/cbr_s2__seed-4/static.json) | [diff](changes/cbr_s2__seed-4.diff) |
| cbr_s2__seed-5 | completed | 2624.7 | 0.0000 | [stdout.txt](raw/cbr_s2__seed-5/stdout.txt), [stderr.txt](raw/cbr_s2__seed-5/stderr.txt), [blockList.txt](raw/cbr_s2__seed-5/blockList.txt), [static.json](raw/cbr_s2__seed-5/static.json) | [diff](changes/cbr_s2__seed-5.diff) |
| cbr_s4__seed-1 | completed | 3441.2 | 0.0074 | [stdout.txt](raw/cbr_s4__seed-1/stdout.txt), [stderr.txt](raw/cbr_s4__seed-1/stderr.txt), [blockList.txt](raw/cbr_s4__seed-1/blockList.txt), [static.json](raw/cbr_s4__seed-1/static.json) | [diff](changes/cbr_s4__seed-1.diff) |
| cbr_s4__seed-2 | completed | 3448.6 | 0.0025 | [stdout.txt](raw/cbr_s4__seed-2/stdout.txt), [stderr.txt](raw/cbr_s4__seed-2/stderr.txt), [blockList.txt](raw/cbr_s4__seed-2/blockList.txt), [static.json](raw/cbr_s4__seed-2/static.json) | [diff](changes/cbr_s4__seed-2.diff) |
| cbr_s4__seed-3 | completed | 3513.1 | 0.0075 | [stdout.txt](raw/cbr_s4__seed-3/stdout.txt), [stderr.txt](raw/cbr_s4__seed-3/stderr.txt), [blockList.txt](raw/cbr_s4__seed-3/blockList.txt), [static.json](raw/cbr_s4__seed-3/static.json) | [diff](changes/cbr_s4__seed-3.diff) |
| cbr_s4__seed-4 | completed | 3585.2 | 0.0025 | [stdout.txt](raw/cbr_s4__seed-4/stdout.txt), [stderr.txt](raw/cbr_s4__seed-4/stderr.txt), [blockList.txt](raw/cbr_s4__seed-4/blockList.txt), [static.json](raw/cbr_s4__seed-4/static.json) | [diff](changes/cbr_s4__seed-4.diff) |
| cbr_s4__seed-5 | completed | 3593.1 | 0.0000 | [stdout.txt](raw/cbr_s4__seed-5/stdout.txt), [stderr.txt](raw/cbr_s4__seed-5/stderr.txt), [blockList.txt](raw/cbr_s4__seed-5/blockList.txt), [static.json](raw/cbr_s4__seed-5/static.json) | [diff](changes/cbr_s4__seed-5.diff) |
| cbr_s8__seed-1 | completed | 5131.4 | 0.0000 | [stdout.txt](raw/cbr_s8__seed-1/stdout.txt), [stderr.txt](raw/cbr_s8__seed-1/stderr.txt), [blockList.txt](raw/cbr_s8__seed-1/blockList.txt), [static.json](raw/cbr_s8__seed-1/static.json) | [diff](changes/cbr_s8__seed-1.diff) |
| cbr_s8__seed-2 | completed | 5249.6 | 0.0099 | [stdout.txt](raw/cbr_s8__seed-2/stdout.txt), [stderr.txt](raw/cbr_s8__seed-2/stderr.txt), [blockList.txt](raw/cbr_s8__seed-2/blockList.txt), [static.json](raw/cbr_s8__seed-2/static.json) | [diff](changes/cbr_s8__seed-2.diff) |
| cbr_s8__seed-3 | completed | 5106.2 | 0.0025 | [stdout.txt](raw/cbr_s8__seed-3/stdout.txt), [stderr.txt](raw/cbr_s8__seed-3/stderr.txt), [blockList.txt](raw/cbr_s8__seed-3/blockList.txt), [static.json](raw/cbr_s8__seed-3/static.json) | [diff](changes/cbr_s8__seed-3.diff) |
| cbr_s8__seed-4 | completed | 5363.8 | 0.0074 | [stdout.txt](raw/cbr_s8__seed-4/stdout.txt), [stderr.txt](raw/cbr_s8__seed-4/stderr.txt), [blockList.txt](raw/cbr_s8__seed-4/blockList.txt), [static.json](raw/cbr_s8__seed-4/static.json) | [diff](changes/cbr_s8__seed-4.diff) |
| cbr_s8__seed-5 | completed | 5350.5 | 0.0074 | [stdout.txt](raw/cbr_s8__seed-5/stdout.txt), [stderr.txt](raw/cbr_s8__seed-5/stderr.txt), [blockList.txt](raw/cbr_s8__seed-5/blockList.txt), [static.json](raw/cbr_s8__seed-5/static.json) | [diff](changes/cbr_s8__seed-5.diff) |
| nocbr_s0p5__seed-1 | completed | 4328.0 | 0.0025 | [stdout.txt](raw/nocbr_s0p5__seed-1/stdout.txt), [stderr.txt](raw/nocbr_s0p5__seed-1/stderr.txt), [blockList.txt](raw/nocbr_s0p5__seed-1/blockList.txt), [static.json](raw/nocbr_s0p5__seed-1/static.json) | [diff](changes/nocbr_s0p5__seed-1.diff) |
| nocbr_s0p5__seed-2 | completed | 4552.6 | 0.0025 | [stdout.txt](raw/nocbr_s0p5__seed-2/stdout.txt), [stderr.txt](raw/nocbr_s0p5__seed-2/stderr.txt), [blockList.txt](raw/nocbr_s0p5__seed-2/blockList.txt), [static.json](raw/nocbr_s0p5__seed-2/static.json) | [diff](changes/nocbr_s0p5__seed-2.diff) |
| nocbr_s0p5__seed-3 | completed | 4451.9 | 0.0000 | [stdout.txt](raw/nocbr_s0p5__seed-3/stdout.txt), [stderr.txt](raw/nocbr_s0p5__seed-3/stderr.txt), [blockList.txt](raw/nocbr_s0p5__seed-3/blockList.txt), [static.json](raw/nocbr_s0p5__seed-3/static.json) | [diff](changes/nocbr_s0p5__seed-3.diff) |
| nocbr_s0p5__seed-4 | completed | 4556.8 | 0.0025 | [stdout.txt](raw/nocbr_s0p5__seed-4/stdout.txt), [stderr.txt](raw/nocbr_s0p5__seed-4/stderr.txt), [blockList.txt](raw/nocbr_s0p5__seed-4/blockList.txt), [static.json](raw/nocbr_s0p5__seed-4/static.json) | [diff](changes/nocbr_s0p5__seed-4.diff) |
| nocbr_s0p5__seed-5 | completed | 4393.0 | 0.0099 | [stdout.txt](raw/nocbr_s0p5__seed-5/stdout.txt), [stderr.txt](raw/nocbr_s0p5__seed-5/stderr.txt), [blockList.txt](raw/nocbr_s0p5__seed-5/blockList.txt), [static.json](raw/nocbr_s0p5__seed-5/static.json) | [diff](changes/nocbr_s0p5__seed-5.diff) |
| nocbr_s1__seed-1 | completed | 7510.6 | 0.0099 | [stdout.txt](raw/nocbr_s1__seed-1/stdout.txt), [stderr.txt](raw/nocbr_s1__seed-1/stderr.txt), [blockList.txt](raw/nocbr_s1__seed-1/blockList.txt), [static.json](raw/nocbr_s1__seed-1/static.json) | [diff](changes/nocbr_s1__seed-1.diff) |
| nocbr_s1__seed-2 | completed | 7743.0 | 0.0074 | [stdout.txt](raw/nocbr_s1__seed-2/stdout.txt), [stderr.txt](raw/nocbr_s1__seed-2/stderr.txt), [blockList.txt](raw/nocbr_s1__seed-2/blockList.txt), [static.json](raw/nocbr_s1__seed-2/static.json) | [diff](changes/nocbr_s1__seed-2.diff) |
| nocbr_s1__seed-3 | completed | 7490.0 | 0.0025 | [stdout.txt](raw/nocbr_s1__seed-3/stdout.txt), [stderr.txt](raw/nocbr_s1__seed-3/stderr.txt), [blockList.txt](raw/nocbr_s1__seed-3/blockList.txt), [static.json](raw/nocbr_s1__seed-3/static.json) | [diff](changes/nocbr_s1__seed-3.diff) |
| nocbr_s1__seed-4 | completed | 7539.4 | 0.0074 | [stdout.txt](raw/nocbr_s1__seed-4/stdout.txt), [stderr.txt](raw/nocbr_s1__seed-4/stderr.txt), [blockList.txt](raw/nocbr_s1__seed-4/blockList.txt), [static.json](raw/nocbr_s1__seed-4/static.json) | [diff](changes/nocbr_s1__seed-4.diff) |
| nocbr_s1__seed-5 | completed | 7460.5 | 0.0025 | [stdout.txt](raw/nocbr_s1__seed-5/stdout.txt), [stderr.txt](raw/nocbr_s1__seed-5/stderr.txt), [blockList.txt](raw/nocbr_s1__seed-5/blockList.txt), [static.json](raw/nocbr_s1__seed-5/static.json) | [diff](changes/nocbr_s1__seed-5.diff) |
| nocbr_s2__seed-1 | completed | 13736.2 | 0.0074 | [stdout.txt](raw/nocbr_s2__seed-1/stdout.txt), [stderr.txt](raw/nocbr_s2__seed-1/stderr.txt), [blockList.txt](raw/nocbr_s2__seed-1/blockList.txt), [static.json](raw/nocbr_s2__seed-1/static.json) | [diff](changes/nocbr_s2__seed-1.diff) |
| nocbr_s2__seed-2 | completed | 13975.6 | 0.0244 | [stdout.txt](raw/nocbr_s2__seed-2/stdout.txt), [stderr.txt](raw/nocbr_s2__seed-2/stderr.txt), [blockList.txt](raw/nocbr_s2__seed-2/blockList.txt), [static.json](raw/nocbr_s2__seed-2/static.json) | [diff](changes/nocbr_s2__seed-2.diff) |
| nocbr_s2__seed-3 | completed | 13600.8 | 0.0220 | [stdout.txt](raw/nocbr_s2__seed-3/stdout.txt), [stderr.txt](raw/nocbr_s2__seed-3/stderr.txt), [blockList.txt](raw/nocbr_s2__seed-3/blockList.txt), [static.json](raw/nocbr_s2__seed-3/static.json) | [diff](changes/nocbr_s2__seed-3.diff) |
| nocbr_s2__seed-4 | completed | 13755.1 | 0.0148 | [stdout.txt](raw/nocbr_s2__seed-4/stdout.txt), [stderr.txt](raw/nocbr_s2__seed-4/stderr.txt), [blockList.txt](raw/nocbr_s2__seed-4/blockList.txt), [static.json](raw/nocbr_s2__seed-4/static.json) | [diff](changes/nocbr_s2__seed-4.diff) |
| nocbr_s2__seed-5 | completed | 13691.6 | 0.0050 | [stdout.txt](raw/nocbr_s2__seed-5/stdout.txt), [stderr.txt](raw/nocbr_s2__seed-5/stderr.txt), [blockList.txt](raw/nocbr_s2__seed-5/blockList.txt), [static.json](raw/nocbr_s2__seed-5/static.json) | [diff](changes/nocbr_s2__seed-5.diff) |
| nocbr_s4__seed-1 | completed | 25786.5 | 0.0220 | [stdout.txt](raw/nocbr_s4__seed-1/stdout.txt), [stderr.txt](raw/nocbr_s4__seed-1/stderr.txt), [blockList.txt](raw/nocbr_s4__seed-1/blockList.txt), [static.json](raw/nocbr_s4__seed-1/static.json) | [diff](changes/nocbr_s4__seed-1.diff) |
| nocbr_s4__seed-2 | completed | 26101.7 | 0.0385 | [stdout.txt](raw/nocbr_s4__seed-2/stdout.txt), [stderr.txt](raw/nocbr_s4__seed-2/stderr.txt), [blockList.txt](raw/nocbr_s4__seed-2/blockList.txt), [static.json](raw/nocbr_s4__seed-2/static.json) | [diff](changes/nocbr_s4__seed-2.diff) |
| nocbr_s4__seed-3 | completed | 25845.3 | 0.0291 | [stdout.txt](raw/nocbr_s4__seed-3/stdout.txt), [stderr.txt](raw/nocbr_s4__seed-3/stderr.txt), [blockList.txt](raw/nocbr_s4__seed-3/blockList.txt), [static.json](raw/nocbr_s4__seed-3/static.json) | [diff](changes/nocbr_s4__seed-3.diff) |
| nocbr_s4__seed-4 | completed | 26298.6 | 0.0220 | [stdout.txt](raw/nocbr_s4__seed-4/stdout.txt), [stderr.txt](raw/nocbr_s4__seed-4/stderr.txt), [blockList.txt](raw/nocbr_s4__seed-4/blockList.txt), [static.json](raw/nocbr_s4__seed-4/static.json) | [diff](changes/nocbr_s4__seed-4.diff) |
| nocbr_s4__seed-5 | completed | 26021.0 | 0.0408 | [stdout.txt](raw/nocbr_s4__seed-5/stdout.txt), [stderr.txt](raw/nocbr_s4__seed-5/stderr.txt), [blockList.txt](raw/nocbr_s4__seed-5/blockList.txt), [static.json](raw/nocbr_s4__seed-5/static.json) | [diff](changes/nocbr_s4__seed-5.diff) |
| nocbr_s8__seed-1 | completed | 50780.8 | 0.0361 | [stdout.txt](raw/nocbr_s8__seed-1/stdout.txt), [stderr.txt](raw/nocbr_s8__seed-1/stderr.txt), [blockList.txt](raw/nocbr_s8__seed-1/blockList.txt), [static.json](raw/nocbr_s8__seed-1/static.json) | [diff](changes/nocbr_s8__seed-1.diff) |
| nocbr_s8__seed-2 | completed | 52248.1 | 0.0361 | [stdout.txt](raw/nocbr_s8__seed-2/stdout.txt), [stderr.txt](raw/nocbr_s8__seed-2/stderr.txt), [blockList.txt](raw/nocbr_s8__seed-2/blockList.txt), [static.json](raw/nocbr_s8__seed-2/static.json) | [diff](changes/nocbr_s8__seed-2.diff) |
| nocbr_s8__seed-3 | completed | 50856.9 | 0.0408 | [stdout.txt](raw/nocbr_s8__seed-3/stdout.txt), [stderr.txt](raw/nocbr_s8__seed-3/stderr.txt), [blockList.txt](raw/nocbr_s8__seed-3/blockList.txt), [static.json](raw/nocbr_s8__seed-3/static.json) | [diff](changes/nocbr_s8__seed-3.diff) |
| nocbr_s8__seed-4 | completed | 51928.6 | 0.0544 | [stdout.txt](raw/nocbr_s8__seed-4/stdout.txt), [stderr.txt](raw/nocbr_s8__seed-4/stderr.txt), [blockList.txt](raw/nocbr_s8__seed-4/blockList.txt), [static.json](raw/nocbr_s8__seed-4/static.json) | [diff](changes/nocbr_s8__seed-4.diff) |
| nocbr_s8__seed-5 | completed | 50921.1 | 0.0523 | [stdout.txt](raw/nocbr_s8__seed-5/stdout.txt), [stderr.txt](raw/nocbr_s8__seed-5/stderr.txt), [blockList.txt](raw/nocbr_s8__seed-5/blockList.txt), [static.json](raw/nocbr_s8__seed-5/static.json) | [diff](changes/nocbr_s8__seed-5.diff) |

## Reproduce

Rerun the approved plan:

```bash
uv run abc-harness run runs/20261124-142354-c1df3e/plan.json
```

Recalculate a run's metrics from its raw output without the harness:

```bash
python3 scripts/recompute_metric.py runs/20261124-142354-c1df3e/raw/<run_id> --nodes <NUM_OF_NODES>
```
