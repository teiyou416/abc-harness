# Tuning runs

A tuning run measures the harness itself, so a change to the prompts or the
architecture can be compared with the run before it. It is not a model
benchmark: the agent model, its effort, the judge, and the tasks stay fixed.

## How a run works

`make tune NOTE="<change under test>"` (or `uv run abc-harness tune --note ...`)
runs each task in [examples/tuning/tasks.toml](../../examples/tuning/tasks.toml)
once, unattended:

- No skills are loaded, so a researcher's skills never change the numbers.
- The tuning script approves each task's first plan and answers every question
  from the agent with a fixed reply telling it to decide and state its
  assumption. `approvals.jsonl` and `report.md` name the tuning script as the
  approver. This is the only exception to hard rule 3 in
  [AGENTS.md](../../AGENTS.md).
- After each task, the judge scores the final answer
  (`conclusion_supported`, 0 to 10). A task the judge cannot score (no plan
  executed, no answer, a failed evidence check, no verdict) counts as **0**,
  with the reason in the table.
- Efficiency comes from `trace.jsonl`: model calls, tool errors (tool calls
  the harness refused or that failed), active runtime (time
  waiting for the researcher excluded), input tokens (cache reads and writes
  included), output tokens, and the estimated cost at list prices.

Each run writes `runs/tuning/<run_id>/` (`meta.json`, `results.jsonl`, and
`summary.md`). Copy `summary.md` under [Runs](#runs), newest last, and commit
it with the change it measures.

## Fixed settings

| Setting | Value |
|---|---|
| Agent | `claude-sonnet-5-5`, effort `high` |
| Judge | `deepseek-v4-pro`, effort `low` (checked on the judge's gold cases: 23 of 24, [M5.2](../development-plan.md#m52-judge-added-and-done-2026-11-22)); not the agent's own model family |
| Tasks | P1 to P3 (parameters only), C1 and C2 (code edits) |
| Repetitions | one per task |

Changing a fixed setting starts a new baseline: write a run under a new
heading and say why.

## Reading the numbers

One run per task is noisy. A difference in the mean score of about 0.5, or
one task moving a couple of points, may be chance; trust a change that moves
several tasks the same way, or rerun the tasks it touched with `--only`.

## Runs

### tune-20261124-142100

- Commit: `e7b50ea`; agent: claude-sonnet-5-5, effort high; judge: deepseek-v4-pro
- Change under test: baseline

| Task | Kind | Status | Score | Calls | Tool errors | Active | Input tokens | Output tokens | Cost | Task directory |
|---|---|---|---|---|---|---|---|---|---|---|
| P1 | parameter | completed | 10 | 6 | 0 | 1.1 min | 89,474 | 1,876 | $0.07 | `20261124-142100-f970fd` |
| P2 | parameter | completed | 10 | 10 | 3 | 1.1 min | 190,180 | 6,160 | $0.12 | `20261124-142225-75bba9` |
| P3 | parameter | completed | 8 | 13 | 4 | 6.3 min | 271,810 | 7,975 | $0.20 | `20261124-142354-c1df3e` |
| C1 | code | completed | 10 | 25 | 3 | 5.3 min | 1,670,226 | 37,189 | $0.74 | `20261124-143100-02d0fb` |
| C2 | code | completed | 10 | 26 | 6 | 16.0 min | 1,851,494 | 48,330 | $1.33 | `20261124-143634-4e8f84` |
| **Mean** | | | **9.6** | 16 | 3.2 | 6.0 min | 814,637 | 20,306 | $0.49 | |

Baseline. The costs were recomputed from the traces after a fix: C2's one
compaction call names no model and was left out at first ($1.13, now $1.33).
Observations:

- The score is near its ceiling, so it shows regressions more than gains. The
  judge checks that the answer follows from the results, not that the
  experiment was right: C2's validation checks honest mining only, not the new
  selfish-mining code, and still scored 10.
- 16 tool errors: `make_figure` 9 (the script misread the data it is given,
  or did not call `abcplot.save`), `propose_plan` 5 (a `.` in a configuration
  name; SimBlock metrics outside its list, four times in C2), `write_file`
  2 (before the plan was approved, C1).
- The code tasks C1 and C2 take 85% of the cost; cache reads are already 85%
  to 95% of their input tokens.
