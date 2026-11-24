**Yes. In SimBlock the orphan rate is clearly higher at a 30 s block interval than at 600 s.**

I ran plan version 0aa7332c…. It used 300 nodes, 100 blocks and 10 seeds per configuration. All 20 runs completed, and none failed or timed out.

| Interval | Orphan rate, mean ± sample SD | t90 (ms) |
|---|---|---|
| 30 s | 0.0429 ± 0.0149 | 2156 ± 98 |
| 600 s | 0.00099 ± 0.0031 | 2184 ± 98 |

- **Size of the gap:** the 30 s rate is about 4.3% against about 0.1% at 600 s. The gap is several times the seed-to-seed spread.
- **Why:** the propagation time (t90) is almost the same in both cases, about 2.2 s. The difference therefore comes from how often a second block is found before the first has spread, not from slower propagation.
- **600 s is close to zero:** at 600 s the mean of 0.00099 is about one orphan in 1,000 blocks. With only 100 blocks per run, I would treat it as "near zero" rather than a precise value.

**Limits:**
- These results hold only for SimBlock's built-in network model and its default parameters (535 kB blocks, compact block relay share 0.964, churn node share 0.976).
- I found no paper that supports those parameter values, so they are an assumption.
- Runs of 100 blocks give coarse orphan counts.
- Blocks still in flight when a run stops may not be resolved.
- I did not cite any papers.
