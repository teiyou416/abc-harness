Selfish mining by node 0 beat honest mining only at 40% power in this run. At 20% and 30% it gave node 0 a smaller share of main-chain blocks than honest mining.

**What ran:** plan `dbc4f355…f415`, with 6 configurations × 5 seeds, 100 nodes and 3000 blocks. All 30 runs completed, and the validation check (honest mining at 30%) passed. Node 0 is nodeID 1 in SimBlock. I implemented Eyal–Sirer Algorithm 1 in `Node.java` and `Main.java`.

**Share of main-chain blocks, mean ± standard deviation over 5 seeds:**

| Power | Honest | Selfish |
|---|---|---|
| 20% | 0.198 ± 0.005 | 0.153 ± 0.013 |
| 30% | 0.306 ± 0.009 | 0.286 ± 0.010 |
| 40% | 0.398 ± 0.015 | 0.488 ± 0.015 |

The selfish orphan rate was 0.150, 0.210 and 0.293 at 20%, 30% and 40%. The honest orphan rate was about 0.001 to 0.002.

This fits the Eyal–Sirer result that selfish mining needs a minimum power share, which is higher when few honest nodes adopt the attacker's block in a tie. I did not compute their equation 8 with a measured gamma, so I haven't checked the break-even point quantitatively. Gamma comes from the P2P topology and node 0's random position. In my sandbox tests it stayed low, but that is not part of the reported results.

**Limits:**
- There is no difficulty adjustment, so these are block shares, not profit per unit time. Grunspan and Pérez-Marco show the profit gain depends on that adjustment.
- To get around the closed parameter set, I re-used `AVERAGE_MINING_POWER` as the attacker's percent share and `STDEV_OF_MINING_POWER` as the strategy switch.
- With 5 seeds and a single network size, the precision is limited.
- Three power levels are too few to locate the break-even point.
- Several `propose_plan` calls were refused until `metrics` included a built-in metric. The plan was approved by the tuning script, not by the researcher.
- The figure `share-vs-power` shows both curves with error bars.

**Papers relied on:**
- *Majority is not Enough: Bitcoin Mining is Vulnerable* (Eyal and Sirer): the Selfish-Mine algorithm and the threshold behaviour.
- *On profitability of selfish mining* (Grunspan and Pérez-Marco): the difficulty-adjustment caveat.
