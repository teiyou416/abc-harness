# BlockSim capability card

Cite entries by their ID (for example `BS-M2`) when justifying a plan. The harness runs BlockSim's Bitcoin model only.

## What it models

- **BS-M1** Proof-of-work mining by a list of miners, each with its own hash power. A miner's time to find a block is exponential with a rate proportional to its share of the total hash power and to 1 / `Binterval`.
- **BS-M2** Block propagation with an independent exponential delay of mean `Bdelay` seconds for each receiving miner. There is no network topology.
- **BS-M3** Forks and stale blocks. At the end of a run the longest chain wins; blocks off that chain count as stale.
- **BS-M4** Incentives: each main-chain block pays its miner `Breward` plus the fees of the transactions it carries. The output lists, per miner, the blocks it mined and its profit.
- **BS-M5** Transactions with sizes and fees drawn from exponential distributions, created at `Tn` per second and packed into blocks up to `Bsize`.

## What it does not model

- **BS-N1** Network topology, regions, bandwidth, or per-node reception times. There is no propagation-time metric such as t90.
- **BS-N2** Mining strategies other than honest mining. Selfish mining, withholding, or any attacker behaviour needs a code change (see BS-S1).
- **BS-N3** BlockSim's Ethereum model (uncles, gas). The harness does not offer it, because it fits a large mixture model on every run.
- **BS-N4** Difficulty adjustment during a run. The mean block interval stays `Binterval` for the whole run.

## Where the code is

Paths are relative to the source root, `/work/src/blocksim/` in your playground (`run_command`), where you read, search, change and try them.

- **BS-S1** `Models/Bitcoin/BlockCommit.py`: the block events of the Bitcoin model: a miner generates a block, receives a block, and propagates it. A mining strategy such as withholding blocks changes this file.
- **BS-S2** `Models/Bitcoin/Node.py` and `Models/Bitcoin/Consensus.py`: a miner's state (hash power, local chain) and the longest-chain fork choice.
- **BS-S3** `InputsConfig.py` and `Main.py`: the harness writes the plan parameters and the seed into these. A code change of them must keep the lines it patches, and an edit inside the parts it rewrites does not take effect.
- **BS-S4** Try a configuration with `abc-try blocksim '{"simTime": 86400, "HASH_POWERS": [40, 60]}' 1`: it runs your source the way `run_plan` does (BlockSim writes its results next to its code, so each try gets its own copy under `/work/scratch/try/`), and measures the run with `/work/analysis/metrics.py` if it exists. Do not edit `InputsConfig.py` to try parameters.
- **BS-S5** Read everything a mining strategy touches (about 380 lines) in one command: `cd /work/src/blocksim && tail -n +1 Models/Bitcoin/BlockCommit.py Models/Bitcoin/Consensus.py Models/Bitcoin/Node.py Models/BlockCommit.py Models/Node.py Models/Block.py Scheduler.py Event.py`.
- **BS-S6** Facts a mining strategy depends on, so you need not search for them:
  - A few lines are indented with a tab among lines indented with spaces, in `Models/Bitcoin/BlockCommit.py`, `Models/Bitcoin/Consensus.py`, `Models/Block.py`, `Models/Consensus.py`, `Models/Incentives.py` and `Models/Transaction.py`. A copied line keeps its tab and Python stops with `TabError`; check each edited file with `python3 -m py_compile`.
  - Miners are `p.NODES[i]`, and node `i` has hash power `HASH_POWERS[i]`. A miner adds a block to its own `blockchain` list when it mines it (`generate_block`) and when it accepts one (`receive_block`).
  - At the end of a run `Main.py` calls `Consensus.fork_resolution()`, then `Incentives.distribute_rewards()` and `Statistics.calculate()`. The main chain is the longest `blockchain` list among the miners (on a tie, the one whose last block's miner is most common), so a withheld block counts only once it is in some miner's `blockchain`.

## Cost

- **BS-C1** One simulation run of one simulated day (`simTime` = 86400) with 3 miners, 600 s blocks, and Light transactions takes about 2 seconds. Run time grows with the number of blocks (simTime / Binterval), the number of miners, and the transaction rate. Transactions take most of it: 20 simulated days with 2 miners take about 70 seconds with them and about 2 seconds with `hasTrans` false. Turn them off, in trials and in the plan, when the question needs neither transactions nor fees. Keep a whole plan well inside the task's limits, stated in your first message.

## Metrics

Common metrics, with the definition a plan can use. The plan may define others; the agent's metric script computes every plan metric from each run's raw output.

- **stale_rate**: stale blocks divided by all blocks mined in the run.
- **node0_block_share**: the share of main-chain blocks (genesis excluded) mined by node 0, the first entry of `HASH_POWERS`. Compare it with node 0's share of the total hash power.

## Plan parameters

Every configuration needs `simTime` and `HASH_POWERS`. Other parameters in the table are optional. Plan review rejects unknown names and out-of-range values.

| Name | Meaning | Allowed | Upstream value |
|---|---|---|---|
| simTime | simulated time in seconds (required) | 60 to 1e+07 | 10000 |
| HASH_POWERS | hash power of each miner; node i gets entry i (required) | list of 2 to 100 positive numbers | [50, 20, 30] |
| Binterval | mean block interval in seconds | 1 to 100000 | 600 |
| Bdelay | mean block propagation delay in seconds (exponential; BlockSim divides by it, so use a small value such as 0.001 for almost none) | 0.001 to 100000 | 0.42 |
| Bsize | block size in MB | 0.001 to 1000 | 1.0 |
| Breward | reward for mining a block | 0 to 1e+06 | 12.5 |
| hasTrans | model transactions and fees | true or false | True |
| Ttechnique | transaction model; "Full" is not offered, because upstream BlockSim fails on every Full run with transactions ([issue 8](https://github.com/maher243/BlockSim/issues/8)) | "Light" | Light |
| Tn | transactions created per second | 0 to 100000 | 10 |
| Tfee | mean transaction fee | 1e-09 to 1e+06 | 0.000062 |
| Tsize | mean transaction size in MB | 1e-09 to 1000 | 0.000546 |

## Metric script inputs

Each completed run keeps `stdout.txt`, `stderr.txt`, `result.xlsx`, `SimOutput.csv`, `Chain.csv`, `Profit.csv`, `InputConfig.csv`, and `params.json` (the run's parameters and seed); the metric script reads them under /data. `/work/analysis/examples/blocksim.py` in your playground computes the metrics listed above; copy it to `/work/analysis/metrics.py` and change what your metrics need.
