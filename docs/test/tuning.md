# Tuning runs

A tuning run measures the harness itself, so a change to the prompts or the
architecture can be compared with the run before it. It is not a model
benchmark: the agent model, its effort, the judge, and the tasks stay fixed.

## How a run works

`make tune NOTE="<change under test>"` (or `uv run abc-harness tune --note ...`)
runs each task in [examples/tuning/tasks.toml](../../examples/tuning/tasks.toml)
once, unattended:

- The tuning script approves each task's first plan and answers every question
  from the agent with a fixed reply telling it to decide and state its
  assumption. `approvals.jsonl` and `report.md` name the tuning script as the
  approver. This is the only exception to hard rule 3 in
  [AGENTS.md](../../AGENTS.md).
- After each task, the judge scores the final answer
  (`conclusion_supported`, 0 to 10). A task the judge cannot score (no plan
  executed, no answer, a failed evidence check, no verdict) counts as **0**,
  with the reason in the table.
- Efficiency comes from `trace.jsonl`: model calls, active runtime (time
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

No run yet.
