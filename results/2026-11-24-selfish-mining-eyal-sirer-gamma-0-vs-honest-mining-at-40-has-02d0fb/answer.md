Selfish mining at 40% hash power with gamma = 0 raised node 0's share of main-chain blocks from 0.397 (honest) to 0.480.

Plan `d2718b0b…`: all 5 of 5 runs completed in each configuration, with no failures or timeouts. Each run simulated 5×10⁶ s, with hash powers 40/30/30, Binterval 600 s, Bdelay 0.42 s, and transactions off.

| Configuration | node0_block_share (mean ± sd, 5 seeds) | stale_rate |
|---|---|---|
| honest (original source) | 0.397 ± 0.005 | 0.0005 |
| selfish, gamma = 0 | 0.480 ± 0.009 | 0.294 ± 0.004 |

- **Check against theory:** the validation run on 3 seeds gave 0.490, against the closed-form 0.4837 (tolerance 0.015), so it passed. The 5-seed selfish mean of 0.480 is also close to 0.4837.
- **Effect:** at gamma = 0 the attack gains about 8 points of block share over honest mining, which sits at roughly its 40% hash power. The cost is that about 29% of all mined blocks end up stale.

**What I implemented:**
- **Strategy:** node 0 follows Algorithm 1 of the selfish-mining paper. It withholds blocks and publishes them according to its lead over the public chain.
- **gamma = 0:** it is enforced exactly. A block published to tie an honest block reaches each honest node only after that node already has the honest block.
- **Edited files:** `Models/Bitcoin/BlockCommit.py` and `Models/Bitcoin/Consensus.py`.

**Papers relied on:**
- *Majority is not Enough: Bitcoin Mining is Vulnerable* (Eyal and Sirer) gave the algorithm, the gamma = 0 meaning, the revenue definition, and the 0.4837 validation value from Eq. (8).

**Limits:**
- There is no difficulty adjustment, so the share is a share of blocks, not revenue per unit time.
- Bdelay is 0.42 s, so natural forks are rare but not zero.
- The honest baseline runs the original code and the selfish run uses the edited code. They differ only in how a node switches to a longer chain, which matters only in rare propagation races.
- The runs used 5 seeds, and one setting only: 40% hash power with gamma = 0.
- I assumed `node0_block_share` is reported as a fraction. The validation passing on that scale supports this.

The figure is `share-honest-vs-selfish`.
