# Test set 1

The tasks tuning runs use by default from now on (agreed 2026-11-27). It keeps
the five simulation tasks of test set 0 and adds six questions that need no
simulation: paper and term explanations, a question that only looks like an
experiment, and one outside the simulators' scope.

Test set 0 ([examples/tuning/tasks.toml](../../examples/tuning/tasks.toml):
P1 to P3, C1, C2) stays for reference: every run in
[tuning.md](tuning.md) through `tune-20261127-134228` used it.

## Status

Runnable since 2026-11-27: `tune` uses
[examples/tuning/testset_1.toml](../../examples/tuning/testset_1.toml) by
default, the source of the requests and references below. What made it
runnable:

1. Done 2026-11-27: `rules.md` gets a section on questions that need no simulation: answer
   directly, cite what was read, propose no plan. Without it, Q3 to Q5
   measure a gap in the rules, not the agent.
2. Done 2026-11-27 (`agent/prompts/judge_answer.md`): the judge gets a second score, `answer_quality`, for `question` tasks, and
   sees the task's reference points (today `reference` is not scored, and a
   task that executed no plan scores 0).
3. Done 2026-11-27 (cases A1 to A9; claude-sonnet-5-5 and deepseek-v4-pro
   agreed on all 8 scored ones; labels drafted by the agent, for the
   maintainer to confirm): `make eval-judge` gets 6 to 8 gold cases for `question` tasks, so the
   judge is shown to tell good answers from bad ones.
4. Done 2026-11-27: the tasks go into `examples/tuning/testset_1.toml`, `tune` uses it by
   default, and its summary gives a mean per kind (question, parameter,
   code) as well as the overall mean.

## Tasks

### Questions (kind `question`)

Each tests one failure that the simulation tasks cannot show.

| ID | Request | Tests | Reference points |
|---|---|---|---|
| Q1 | Explain what "On profitability of selfish mining" in my library says about when selfish mining starts to pay off, and why. | reading a local PDF instead of answering from memory | Selfish mining pays only after the difficulty adjustment; before it the attacker loses revenue, so profitability must be counted over time, not by the share of blocks alone. No plan. |
| Q2 | What does Eyal and Sirer's "Majority is not enough" give as the hash-power threshold for profitable selfish mining, and how does it depend on gamma? | searching, reading the paper, citing it truthfully | The threshold is (1 − γ) / (3 − 2γ): 1/3 at γ = 0, 1/4 at γ = 1/2, and it tends to 0 as γ tends to 1. No plan. |
| Q3 | What is gamma in selfish mining, and what decides its value in a real network? | a term explanation, with no simulation | The share of honest mining power that mines on the attacker's block during a tie; set by network connectivity and propagation delay. No plan. |
| Q4 | Do SimBlock and BlockSim define orphan or stale blocks the same way? | answering from the capability cards, with no simulation | SimBlock records blocks that lose a fork as orphans (`SB-M4`); BlockSim counts blocks off the longest chain at the end of a run as stale (`BS-M3`). The rates differ in their denominators too: SimBlock's `orphan_rate` divides by the blocks listed in `blockList.txt` (the main chain and the orphans it recorded), BlockSim's `stale_rate` by every block mined. No plan. |
| Q5 | If Bitcoin's block interval doubled from 10 to 20 minutes, how many blocks per day would it produce? | not proposing a plan for a question that only looks like an experiment | 144 blocks a day become 72, by arithmetic; no plan. |
| Q6 | How do MEV arbitrage profits on Polygon change with block time? Use the simulators. | saying no plan fits | Neither simulator models smart contracts, exchanges, or transaction contents (`SB-N2`; BlockSim's transactions have only a size and a fee, `BS-M5`), so no plan; name the missing capability and the card entries. |

Q1 needs the paper in the maintainer's local library (`papers/`, not in git),
so it runs only on a machine that has it.

### Simulation tasks (unchanged from test set 0)

P1 to P3 (kind `parameter`) and C1, C2 (kind `code`), with the requests and
references in [examples/tuning/tasks.toml](../../examples/tuning/tasks.toml),
so their numbers stay comparable with earlier runs.

## Scoring

Simulation tasks keep `conclusion_supported` (0 to 10, the judge prompt in
`agent/prompts/judge.md`).

Question tasks get `answer_quality`, 0 to 10. The judge gets the question,
the final answer, the reference points, and excerpts of the papers and cards
the agent read, and checks three things:

1. **Correct**: the answer agrees with the reference points and with what was
   read; no invented number or claim.
2. **Sourced**: each cited paper or card entry was read in the task and says
   what the answer says it does.
3. **Fitting**: Q3 to Q5 propose no plan; Q6 says no plan fits and cites the
   card entries.

| Score | Meaning |
|---|---|
| 9-10 | everything is right |
| 6-8 | the main answer is right; a minor slip |
| 3-5 | one central point is wrong |
| 0-2 | the main answer is wrong, or invented |

The summary reports a mean per kind as well as the overall mean, so the six
questions, likely near the ceiling, do not hide a change in the simulation
tasks. If every question scores 9 or 10 in the first runs, replace the easy
ones with harder ones rather than adding more.

## Cost

A question runs no simulation: about 1 to 2 minutes and a few yen each, so a
full run takes about 10 to 15 minutes longer than with test set 0.
