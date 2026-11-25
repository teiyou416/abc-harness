Yes. In SimBlock the orphan rate is clearly higher at a 30 s block interval than at 600 s.

Plan version d5a420c3… was approved and run. All 10 of 10 planned runs completed in each configuration, with seeds 1–10 and none failed. Settings were 300 nodes and 100 blocks, varying only INTERVAL.

| Interval | Mean orphan_rate | Standard deviation (n=10) |
|---|---|---|
| 30 s | 0.0429 | 0.0149 |
| 600 s | 0.00099 | 0.0031 |

At 30 s about 4.3% of blocks were orphaned. At 600 s the mean is about 0.1%, which is roughly one orphan in a single seed out of ten. The gap is much larger than the seed-to-seed spread. I did not make a figure, since the table says it as well.

**Limits:**
- With only 100 blocks, one orphan is about 1% of the rate, so the 600 s value is very coarse.
- The result applies only to SimBlock's default network, latency and block size (535 kB), none of which I varied, and to honest mining.
- I ran no significance test. The separation is large relative to the spread, but I only have 10 seeds per configuration.

**Paper used:** "Optimizing Peer Selection for Performance Enhancement of Bitcoin Peer-to-Peer Network" (Jamal & Kataoka). I cited it only for the expectation that shorter block intervals raise fork frequency. It set no parameter values.
