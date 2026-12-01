# SimBlock capability card

Cite entries by their ID (for example `SB-M2`) when justifying a plan.

## What it models

- **SB-M1** A Bitcoin-like peer-to-peer network. Each node sits in one of six regions (North America, Europe, South America, Asia Pacific, Japan, Australia) with region-specific bandwidth and latency.
- **SB-M2** Block propagation between nodes, including compact block relay for a configurable share of nodes, and churn nodes, which fail compact block relay more often (they never go offline).
- **SB-M3** Proof-of-work block production. Each node's mining power is drawn from a normal distribution; the difficulty follows the target block interval.
- **SB-M4** Forks that arise naturally when two blocks are found before the first one has propagated. Blocks that lose a fork are recorded as orphans.

## What it does not model

- **SB-N1** Mining strategies other than honest mining. Selfish mining, withholding, or any attacker behaviour needs a code change (see SB-S1).
- **SB-N2** Individual transactions, fees, or block rewards. Blocks have a size in bytes, not contents.
- **SB-N3** Changes to the network topology model, region bandwidths, or latencies. Those live in `NetworkConfiguration.java` and are not plan parameters.
- **SB-N4** Consensus protocols other than proof of work in the harness. Upstream has a sample proof-of-stake class, but plans cannot select it.

## Where the code is

Paths are relative to the source root, `/work/src/simblock/` in your playground (`run_command`), where you read, search, change and try them.

- **SB-S1** `main/java/simblock/node/Node.java`: a node's behaviour, including what it does when it mines or receives a block. A mining strategy such as withholding blocks changes this file.
- **SB-S2** `main/java/simblock/task/MiningTask.java` and `main/java/simblock/node/consensus/ProofOfWork.java`: when a node finds a block, and the proof-of-work difficulty.
- **SB-S3** `main/java/simblock/simulator/Main.java` and `main/java/simblock/settings/SimulationConfiguration.java`: the harness writes the seed and the plan parameters into these. A code change of them must keep the lines it patches, and an edit inside the parts it rewrites does not take effect. Edited code can print a value the raw output lacks (for example a line `ABC_METRIC attacker_share=0.31` in stdout) for the metric script to read.
- **SB-S4** Check that it compiles with `javac -nowarn -encoding UTF-8 -d /work/scratch/classes $(find /work/src/simblock/main/java -name '*.java')`. Try a configuration with `abc-try simblock '{"NUM_OF_NODES": 300, "END_BLOCK_HEIGHT": 100}' 1`: it compiles and runs your source the way `run_plan` does, in its own copy under `/work/scratch/try/`, and measures the run with `/work/analysis/metrics.py` if it exists. Do not edit the parameter files to try parameters.
- **SB-S5** Read everything a mining strategy touches (about 920 lines) in two commands: `cd /work/src/simblock/main/java/simblock && tail -n +1 task/MiningTask.java task/AbstractMintingTask.java node/consensus/ProofOfWork.java block/ProofOfWorkBlock.java block/Block.java`, and `cat -n /work/src/simblock/main/java/simblock/node/Node.java`. Send both in one response.
- **SB-S6** Facts a mining strategy depends on, so you need not search for them:
  - Node IDs run from 1 to `NUM_OF_NODES`; there is no node 0. Each node's mining power comes from `Main.genMiningPower()` (normal with `AVERAGE_MINING_POWER` and `STDEV_OF_MINING_POWER`, at least 1), called in `Main.constructNetworkWithAllNodes`. No parameter gives one node a set share; a code change there does.
  - A node's own mined block reaches it through `MiningTask.run()`, which calls `Node.receiveBlock`, the same method that handles a block from the network.
  - Fork choice (`ProofOfWork.isReceivedBlockValid`): a node switches only to a block with strictly more total difficulty. On a tie it keeps its block and records the other as an orphan, so in a tie each honest node follows the block it heard first.
  - `Node.addToChain` cancels the node's pending mining task (`Timer.removeTask`), and `Node.minting()` starts the next one on the current block. `Timer.runTask` removes a task once it runs.
  - `Main.java` writes `blockList.txt` at the end: the chain back from node 1's current block (`getBlock()`) is `OnChain`, and the union of all nodes' orphans is `Orphan`. A strategy that changes node 1's current block changes what counts as the main chain.

## Cost

- **SB-C1** One simulation run with 300 nodes and 100 blocks takes about 2 seconds in the execution image, including compilation. Run time grows with nodes times blocks. Keep a whole plan well inside the task's limits, stated in your first message, and set `run_timeout_seconds` to a few times the expected run time.

## Metrics

Common metrics, with the definition a plan can use. The plan may define others; the agent's metric script computes every plan metric from each run's raw output.

- **t90_ms**: for each block, the time in milliseconds until ceil(0.9 x NUM_OF_NODES) nodes have received it; the mean over all blocks that reached that many nodes.
- **orphan_rate**: orphan blocks divided by all blocks listed in `blockList.txt`.

## Plan parameters

Every configuration needs `NUM_OF_NODES` and `END_BLOCK_HEIGHT`. Other parameters in the table are optional. Plan review rejects unknown names and out-of-range values.

| Name | Meaning | Type | Allowed range | Upstream value |
|---|---|---|---|---|
| NUM_OF_NODES | number of nodes in the network | int | 2 to 10000 | 300 |
| END_BLOCK_HEIGHT | block height at which the simulation stops (required; upstream debug value) | int | 1 to 100000 | 3 |
| INTERVAL | target block interval in milliseconds | long | 1 to 1e+12 | 600000 |
| BLOCK_SIZE | block size in bytes | long | 1 to 1e+10 | 535000 |
| AVERAGE_MINING_POWER | mean mining power (hash rate) per node | long | 1 to 1e+15 | 400000 |
| STDEV_OF_MINING_POWER | standard deviation of mining power per node | long | 0 to 1e+15 | 100000 |
| CBR_USAGE_RATE | share of nodes that use compact block relay | float | 0 to 1 | 0.964 |
| CHURN_NODE_RATE | share of nodes that are churn nodes | float | 0 to 1 | 0.976 |

## Metric script inputs

Each completed run keeps `stdout.txt`, `stderr.txt`, `blockList.txt`, `static.json`, and `params.json` (the run's parameters and seed); the metric script reads them under /data. `/work/analysis/examples/simblock.py` in your playground computes the metrics listed above; copy it to `/work/analysis/metrics.py` and change what your metrics need.
