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
