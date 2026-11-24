**Result.** Raising the mean block propagation delay from 0.42 s to 60 s raises the stale rate from about 0.04% to about 5.4%. The 50% miner's share of main-chain blocks barely moves. The 50% miner is node 0.

Plan version 3d36b650…, with all 5 seeds completed in each of the 6 configurations (30 runs, none failed). Settings: BlockSim, 600 s blocks, 1,000,000 simulated seconds per run (about 1,667 blocks).

| Mean delay | Stale rate (mean ± sd) | 50% miner's share (mean ± sd) |
|---|---|---|
| 0.42 s | 0.00036 ± 0.00033 | 0.493 ± 0.014 |
| 1 s | 0.0012 ± 0.0007 | 0.492 ± 0.013 |
| 5 s | 0.0043 ± 0.0015 | 0.493 ± 0.015 |
| 15 s | 0.0164 ± 0.0023 | 0.494 ± 0.015 |
| 30 s | 0.0273 ± 0.0024 | 0.506 ± 0.005 |
| 60 s | 0.0536 ± 0.0025 | 0.513 ± 0.019 |

- **Stale rate:** it grows steadily with the delay, roughly in proportion to it (see `delay-effects`, left).
- **Largest miner's share:** it stays near its 50% hash power. The drift up to 0.513 at 60 s is smaller than the seed spread, so I can't call it a real advantage for the largest miner (`delay-effects`, right). A larger-miner advantage is plausible in theory, but this run is too noisy to confirm it. More seeds or longer runs would be needed.

**Limits.**
- Delay is exponential with the same mean for every block and miner, so there is no network topology.
- Mining is honest only.
- There is no difficulty adjustment.
- Five seeds is a thin basis for the share metric.
- The intermediate delays (1, 5, 15, 30 s) were my addition to show the shape of the change.
- No papers were cited. The parameter values are the question's endpoints and BlockSim's upstream defaults, which are assumptions.
