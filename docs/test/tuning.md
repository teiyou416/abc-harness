# Tuning runs

A tuning run measures the harness itself, so a change to the prompts or the
architecture can be compared with the run before it. It is not a model
benchmark: the agent model, its effort, the judge, and the tasks stay fixed.

## How a run works

`make tune NOTE="<change under test>"` (or `uv run abc-harness tune --note ...`)
runs each task in [examples/tuning/tasks.toml](../../examples/tuning/tasks.toml)
once, unattended:

- No skills are loaded, so a researcher's skills never change the numbers.
- The tuning script approves every plan a task proposes and answers every question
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

### tune-20261124-233100

- Commit: `5138dfc`; agent: claude-sonnet-5-5, effort high; judge: deepseek-v4-pro
- Change under test: Modal runner (M5.4) + make_figure abcplot API docs; first run on Modal

| Task | Kind | Status | Score | Calls | Tool errors | Active | Input tokens | Output tokens | Cost | Task directory |
|---|---|---|---|---|---|---|---|---|---|---|
| P1 | parameter | completed | 10 | 6 | 0 | 1.5 min | 99,311 | 2,423 | $0.08 | `20261124-233100-c32cf8` |
| P2 | parameter | completed | 8 | 7 | 1 | 2.8 min | 120,483 | 4,304 | $0.08 | `20261124-233313-a8e99c` |
| P3 | parameter | completed | 0 (this task has no final answer from the agent to judge) | 7 | 1 | 9.9 min | 126,947 | 4,680 | $0.15 | `20261124-233645-a760d4` |
| C1 | code | failed | 0 (this task executed no plan, so there are no results to judge its answer against) | 18 | 2 | 6.8 min | 1,054,328 | 31,326 | $0.63 | `20261124-234638-a6c629` |
| C2 | code | failed | 0 (this task executed no plan, so there are no results to judge its answer against) | 34 | 7 | 9.2 min | 1,846,752 | 65,586 | $1.32 | `20261124-235324-e5a20e` |
| **Mean** | | | **3.6** | 14 | 2.2 | 6.0 min | 649,564 | 21,664 | $0.45 | |

**Not a valid measurement.** The first run on the Modal runner hit a runner bug:
one large write to a sandbox's stdin raised `BufferError`, so C1 and C2 failed
at their first sandbox command and P3 failed at its figure, after all 50 of
its runs had completed on Modal. The scores measure the bug, not the agent.
Fixed in `fix/modal-upload-chunks` (chunked writes, a 20 MB round-trip test).
Unrelated to Modal and also seen before: a `.` in a configuration name, `time`
used in `sh`, and edit paths given with the `task/workspace/edited/` prefix.

### tune-20261125-001238

- Commit: `43db4c5`; agent: claude-sonnet-5-5, effort high; judge: deepseek-v4-pro
- Change under test: Modal runner (M5.4, chunked uploads) + make_figure abcplot API docs + read_skill hidden without skills

| Task | Kind | Status | Score | Calls | Tool errors | Active | Input tokens | Output tokens | Cost | Task directory |
|---|---|---|---|---|---|---|---|---|---|---|
| P1 | parameter | completed | 10 | 7 | 0 | 1.5 min | 121,099 | 2,591 | $0.09 | `20261125-001238-b13953` |
| P2 | parameter | completed | 10 | 7 | 1 | 3.0 min | 113,530 | 4,126 | $0.08 | `20261125-001442-359bff` |
| P3 | parameter | completed | 9 | 8 | 0 | 12.3 min | 148,492 | 4,320 | $0.15 | `20261125-001756-6a74f1` |
| C1 | code | completed | 9 | 25 | 2 | 15.4 min | 1,553,547 | 38,554 | $0.96 | `20261125-003105-ec1374` |
| C2 | code | failed | 0 (this task executed no plan, so there are no results to judge its answer against) | 22 | 2 | 24.9 min | 1,467,040 | 37,733 | $0.97 | `20261125-004801-dce625` |
| **Mean** | | | **7.6** | 14 | 1.0 | 11.4 min | 680,742 | 17,465 | $0.45 | |

The second run on Modal, after the upload fix. P1, P2, P3, and C1 passed with
fewer tool errors than the Docker baseline (0.75 against 3.2 per task) at about
the same cost. C2 failed on a runner limit, not the agent: it kept seven
SimBlock `output.json` files (1.3 GB) in scratch/, and on Modal scratch/ is
uploaded and downloaded on every command, so the next command outlived its
timeout plus the 5-minute grace and Modal ended the sandbox, which failed the
task. Fixed in `fix/modal-scratch-transfer`: the sandbox lifetime adds time per
byte uploaded, a lost sandbox is a tool error, and `run_command` asks the agent
to delete large outputs. C2 was rerun alone below.

### tune-20261125-011454

- Commit: `9084af2`; agent: claude-sonnet-5-5, effort high; judge: deepseek-v4-pro
- Change under test: Modal: scratch transfer time in sandbox lifetime; lost sandbox is a tool error

| Task | Kind | Status | Score | Calls | Tool errors | Active | Input tokens | Output tokens | Cost | Task directory |
|---|---|---|---|---|---|---|---|---|---|---|
| C2 | code | completed | 10 | 40 | 8 | 15.9 min | 2,356,384 | 55,754 | $1.28 | `20261125-011454-62001e` |
| **Mean** | | | **10.0** | 40 | 8.0 | 15.9 min | 2,356,384 | 55,754 | $1.28 | |

C2 alone after the fix: score 10, and the agent kept scratch/ at 468 KB. None of
its 8 tool errors involve the runner: four plans named a SimBlock metric that
does not exist, one left a custom metric out of `metrics`, two edits used the
`task/workspace/edited/` prefix, and one read `task/plan.json`, which does not
exist. Across the two Modal runs (C2 from the rerun) the mean score is 9.6,
the same as the Docker baseline, at $0.51 per task against $0.49; the code
tasks take longer on Modal (C1 15.4 min, C2 15.9 min) because each sandbox
command starts a sandbox and moves scratch/.
