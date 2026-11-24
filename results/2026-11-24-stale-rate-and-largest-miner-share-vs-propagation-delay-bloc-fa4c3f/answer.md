The stale rate rises sharply with the mean propagation delay. The 50% miner's share barely moves, and the change is smaller than the seed noise. Plan version f1bd6f3d… ran with 6 delay settings × 5 seeds, so 30 of 30 runs completed. None failed, and the plan had no validation check. Figure: `stale-and-share-vs-delay`.

| Mean delay (s) | Stale rate (mean) | 50% miner's share (mean ± SD) |
|---|---|---|
| 0.42 | 0.00036 | 0.493 ± 0.014 |
| 1 | 0.0012 | 0.492 ± 0.013 |
| 5 | 0.0043 | 0.493 ± 0.015 |
| 10 | 0.0104 | 0.495 ± 0.015 |
| 30 | 0.0273 | 0.506 ± 0.005 |
| 60 | 0.0536 | 0.513 ± 0.019 |

- **Stale rate:** it grows roughly in proportion to the delay, from about 0.04% to about 5.4% of blocks. It is still only 5.4% at 60 s because blocks arrive every 600 s on average.
- **Largest miner's share:** it goes from 0.493 to 0.513 as the delay grows. The seed SD is 0.005–0.019, so I can't separate this from noise with 5 seeds. If it is real, the direction is plausible: the 50% miner hears its own blocks at once. I did not test that.

Limits:
- BlockSim has no network topology, so the delay is a per-block exponential delay, not a measured network propagation time.
- All miners are honest.
- The block interval was 600 s, and transactions were switched off.
- Each run covered about 1,667 blocks.
- The delay values were my own choice, and no paper supports them. I did not search the literature or cite any paper.
