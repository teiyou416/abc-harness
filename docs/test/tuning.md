# Tuning runs

A tuning run measures the harness itself, so a change to the prompts or the
architecture can be compared with the run before it. It is not a model
benchmark: the agent model, its effort, the judge, and the tasks stay fixed.

## How a run works

`make tune NOTE="<change under test>"` (or `uv run abc-harness tune --note ...`)
runs each task in [examples/tuning/testset_1.toml](../../examples/tuning/testset_1.toml)
once, unattended:

- No skills are loaded, so a researcher's skills never change the numbers.
- The experiment index is not offered (`query_experiments` and `sessions/`),
  so the researcher's earlier experiments never change the numbers either.
- The tuning script approves every plan a task proposes and answers every question
  from the agent with a fixed reply telling it to decide and state its
  assumption. `approvals.jsonl` and `report.md` name the tuning script as the
  approver. It and auto mode are the two exceptions to hard rule 3 in
  [AGENTS.md](../../AGENTS.md), and both use the same `AutoApprove`.
- After each task, the judge scores the final answer
  (`conclusion_supported`, 0 to 10; a `question` task of test set 1 gets
  `answer_quality` instead, against its reference points). A task the judge
  cannot score (for example, a simulation task with no executed plan, or any task with no answer or verdict) counts as **0**,
  with the reason in the table. With more than one kind of task, the summary
  adds the mean score per kind.
- Efficiency comes from `trace.jsonl`: model calls, tool errors (tool calls
  the harness refused or that failed), active runtime (time
  waiting for the researcher excluded), input tokens (cache reads and writes
  included), output tokens, and the estimated cost at list prices. Since
  2026-11-27 the cost is in yen (`cost_jpy`), summed over USD- and CNY-priced
  models at the fixed rates in `execution/money.py`; earlier runs below show
  dollars, and left out CNY-priced calls.

Each run writes `runs/tuning/<run_id>/` (`meta.json`, `results.jsonl`,
`summary.md`, and one directory per task, kept out of `results/`;
`abc-harness clean --tuning <run_id>` deletes the task directories and keeps the rest). Copy `summary.md` under [Runs](#runs), newest last, and commit
it with the change it measures.

## Test sets

Runs through `tune-20261127-134228` used test set 0
([examples/tuning/tasks.toml](../../examples/tuning/tasks.toml): P1 to P3,
C1, C2), kept for reference only. Later runs use
[test set 1](testset_1.md), which adds six questions that need no simulation;
its first run starts a new baseline. On 2026-11-29 Q4's reference was corrected
(the two rates have different denominators, as the cards and the source say), and
the judge began to see what the agent read in its playground; Q4 scores from
before that do not compare with later ones.

## Fixed settings

| Setting | Value |
|---|---|
| Agent | `claude-sonnet-5-5`, effort `high`; `deepseek-flash`, effort `high`, from `tune-20261127-004948` (a new baseline) |
| Judge | `deepseek-v4-pro`, effort `low` (checked on the judge's gold cases: 23 of 24, [M5.2](../development-plan.md#m52-judge-added-and-done-2026-11-22); on 2026-11-27, 30 of 33, all 8 scored questions included) |
| Tasks | test set 1: Q1 to Q6 (questions), P1 to P3 (parameters only), C1 and C2 (code edits); test set 0, without the questions, through `tune-20261127-134228` |
| Repetitions | one per task |

`tune` uses `deepseek-flash` at high effort unless `--model` or `--effort` says
otherwise; `.env` does not change it, so runs stay comparable. The earlier
series ran with `--model claude-sonnet-5-5`. The judge may share the
agent’s provider. Changing a fixed setting starts a new baseline: write a run under a new
heading and say why.

## Reading the numbers

One run per task is noisy. A difference in the mean score of about 0.5, or
one task moving a couple of points, may be chance; trust a change that moves
several tasks the same way, or rerun the tasks it touched: `--only` takes task IDs (`--only Q2 C1`), and `--mode` whole kinds (`easy` the
questions, `medium` the parameter experiments, `hard` the code experiments, `all` every task; `--mode easy hard`
for two). Given both, both run; given neither, every task runs.

## Runs

### At a glance

The first table covers runs with claude-sonnet-5-5 at effort high and the
judge deepseek-v4-pro, so the rows compare. Means are over the tasks each run
ran, so a run of C1 and C2 alone is not comparable with a full run; compare
those in the second table. Costs are in yen at the fixed rates in
`execution/money.py` (the runs themselves recorded dollars; every agent call
was USD-priced, so nothing is left out).

| Run | Commit | Change under test | Tasks | Mean score | Calls | Tool errors | Active | Cost (JPY) |
|---|---|---|---|---|---|---|---|---|
| `tune-20261124-142100` | `e7b50ea` | baseline | P1 P2 P3 C1 C2 | 9.6 | 16 | 3.2 | 6.0 min | 78 |
| `tune-20261124-152109` | `e0ee8c4` | make_figure: document abcplot API | P1 P2 P3 C1 C2 | 8.8 | 16 | 1.4 | 9.7 min | 77 |
| `tune-20261124-233100` | `5138dfc` | Modal runner (M5.4) + make_figure abcplot API docs; first run on Modal | P1 P2 P3 C1 C2 | 3.6 | 14 | 2.2 | 6.0 min | 72 |
| `tune-20261125-001238` | `43db4c5` | Modal runner (M5.4, chunked uploads) + make_figure abcplot API docs + read_skill hidden without skills | P1 P2 P3 C1 C2 | 7.6 | 14 | 1.0 | 11.4 min | 72 |
| `tune-20261125-011454` | `9084af2` | Modal: scratch transfer time in sandbox lifetime; lost sandbox is a tool error | C2 | 10.0 | 40 | 8.0 | 15.9 min | 203 |
| `tune-20261125-135447` | `09bb079` | M7 step 1: metric scripts | P1 P2 P3 C1 C2 | 9.6 | 15 | 0.6 | 11.7 min | 69 |
| `tune-20261125-145750` | `8a5cb81` | M7 step 2: simulators as data, image entrypoints | P1 P2 P3 C1 C2 | 8.6 | 13 | 0.2 | 14.2 min | 59 |
| `tune-20261125-161158` | `8a5cb81` | M7 step 2 rerun of code tasks (noise check) | C1 C2 | 9.0 | 22 | 0.5 | 19.1 min | 144 |
| `tune-20261125-174625` | `b9ec89b` | M7 steps 3-4 + M7.1 | C1 C2 | 10.0 | 24 | 1.0 | 19.9 min | 153 |
| `tune-20261125-190126` | `f31b49b` | try codex lightweight harness | C1 C2 | 9.5 | 26 | 0.5 | 22.7 min | 178 |
| `tune-20261126-232120` | `af47ba5` | 2 prompt changed | C1 C2 | 9.0 | 23 | 0.0 | 32.0 min | 165 |

New baseline with `deepseek-flash` as the agent (effort high, same judge),
so these rows do not compare with the claude-sonnet-5-5 rows above:

| Run | Commit | Change under test | Tasks | Mean score | Calls | Tool errors | Active | Cost (JPY) |
|---|---|---|---|---|---|---|---|---|
| `tune-20261127-004948` | `e019851` | new baseline: deepseek-flash agent | P1 P2 P3 C1 C2 | 8.2 | 31 | 1.2 | 14.3 min | 8.7 |
| `tune-20261127-134228` | `23cec1b` | Modal: one kept sandbox per task for sandbox commands | C1 C2 | 10.0 | 108 | 5.0 | 48.6 min | 42.8 |

C1 and C2, the code tasks, in every run that had them:

| Run | C1 score | C1 active | C1 cost (JPY) | C2 score | C2 active | C2 cost (JPY) |
|---|---|---|---|---|---|---|
| `tune-20261124-142100` | 10 | 5.3 min | 118 | 10 | 16.0 min | 212 |
| `tune-20261124-152109` | 10 | 6.0 min | 110 | 7 | 16.5 min | 226 |
| `tune-20261124-233100` | 0 (failed) | 6.8 min | 100 | 0 (failed) | 9.2 min | 211 |
| `tune-20261125-001238` | 9 | 15.4 min | 152 | 0 (failed) | 24.9 min | 155 |
| `tune-20261125-011454` | - | - | - | 10 | 15.9 min | 203 |
| `tune-20261125-135447` | 9 | 11.7 min | 109 | 9 | 26.6 min | 176 |
| `tune-20261125-145750` | 8 | 17.4 min | 93 | 6 | 38.7 min | 155 |
| `tune-20261125-161158` | 10 | 11.1 min | 87 | 8 | 27.1 min | 200 |
| `tune-20261125-174625` | 10 (failed) | 10.6 min | 102 | 10 | 29.1 min | 204 |
| `tune-20261125-190126` | 10 (partial) | 20.7 min | 175 | 9 | 24.6 min | 180 |
| `tune-20261126-232120` | 10 (partial) | 11.0 min | 115 | 8 (partial) | 53.0 min | 215 |
| `tune-20261127-004948` (deepseek-flash) | 10 | 27.2 min | 22.2 | 7 | 19.8 min | 14.4 |
| `tune-20261127-134228` (deepseek-flash) | 10 (partial) | 45.9 min | 37.3 | 10 | 51.3 min | 48.3 |

What the runs show so far:

- **Score** holds at 9 to 10 once the runner works; the dips are bugs that runs
  exposed (the first Modal run, 3.6; C2's lost sandbox, 0) and a code task's
  run-to-run spread of about 2 points (C2 scored 6 and 8 on the same commit).
- **Tool errors** fell from 3.2 per task at the baseline to 0 to 1 since M7.
- **Code tasks got slower**: C2 took 16 min on Docker at the baseline and 25 to
  53 min on Modal since. Each sandbox start, validation runs repeated after
  every code change, and a second plan after a failed validation add up; in
  `tune-20261126-232120` C2 ran two plans for 53 min.
- **Cost** per code task stays near JPY 100 to 220.
- **deepseek-flash** (`tune-20261127-004948`, the first run with the optional
  validation check, figures without raw output, and costs in yen): every task
  completed and every validation passed the first time; C2 took 19.8 min on
  one plan against 53 min on two before. The agent costs about a tenth as
  much, but needs more calls and output tokens, so model time is a larger
  share of a code task (56% of C1).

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

### tune-20261124-152109

- Commit: `e0ee8c4`; agent: claude-sonnet-5-5, effort high; judge: deepseek-v4-pro
- Change under test: make_figure: document abcplot API

| Task | Kind | Status | Score | Calls | Tool errors | Active | Input tokens | Output tokens | Cost | Task directory |
|---|---|---|---|---|---|---|---|---|---|---|
| P1 | parameter | completed | 10 | 5 | 0 | 1.0 min | 77,819 | 2,116 | $0.07 | `20261124-152109-fdaf93` |
| P2 | parameter | completed | 9 | 6 | 1 | 0.8 min | 96,095 | 3,869 | $0.07 | `20261124-152223-fa4c3f` |
| P3 | parameter | completed | 8 | 7 | 0 | 24.1 min | 135,962 | 4,268 | $0.15 | `20261124-152418-dc7345` |
| C1 | code | completed | 10 | 22 | 1 | 6.0 min | 1,354,550 | 36,632 | $0.69 | `20261124-154902-3bd4ae` |
| C2 | code | completed | 7 | 40 | 5 | 16.5 min | 2,155,993 | 60,515 | $1.42 | `20261124-155518-657a62` |
| **Mean** | | | **8.8** | 16 | 1.4 | 9.7 min | 764,084 | 21,480 | $0.48 | |

Documented the `abcplot` API in `make_figure`. Fewer tool errors than the
baseline (1.4 against 3.2); C2 scored 7 with 5 tool errors and P3 took 24 min.
This run was not written up when it ran; it is added from its saved summary.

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

### tune-20261125-135447

- Commit: `09bb079`; agent: claude-sonnet-5-5, effort high; judge: deepseek-v4-pro
- Change under test: M7 step 1: metric scripts

| Task | Kind | Status | Score | Calls | Tool errors | Active | Input tokens | Output tokens | Cost | Task directory |
|---|---|---|---|---|---|---|---|---|---|---|
| P1 | parameter | completed | 10 | 7 | 0 | 2.8 min | 121,400 | 3,332 | $0.10 | `20261125-135447-62963f` |
| P2 | parameter | completed | 10 | 8 | 0 | 6.3 min | 139,654 | 3,633 | $0.12 | `20261125-135816-1fed4c` |
| P3 | parameter | completed | 10 | 8 | 0 | 11.1 min | 156,361 | 4,810 | $0.15 | `20261125-140512-1ddf1a` |
| C1 | code | completed | 9 | 23 | 1 | 11.7 min | 1,341,801 | 36,145 | $0.68 | `20261125-141749-b60448` |
| C2 | code | completed | 9 | 29 | 2 | 26.6 min | 1,767,989 | 46,321 | $1.10 | `20261125-142953-cfeae7` |
| **Mean** | | | **9.6** | 15 | 0.6 | 11.7 min | 705,441 | 18,848 | $0.43 | |

M7 step 1. Same mean as the baseline with fewer tool errors (0.6 against 1.0
on Modal) and lower cost; every agent wrote its own metric script.

### tune-20261125-145750

- Commit: `8a5cb81`; agent: claude-sonnet-5-5, effort high; judge: deepseek-v4-pro
- Change under test: M7 step 2: simulators as data, image entrypoints

| Task | Kind | Status | Score | Calls | Tool errors | Active | Input tokens | Output tokens | Cost | Task directory |
|---|---|---|---|---|---|---|---|---|---|---|
| P1 | parameter | completed | 10 | 6 | 0 | 2.6 min | 96,807 | 2,172 | $0.05 | `20261125-145750-caedcd` |
| P2 | parameter | completed | 10 | 9 | 0 | 4.6 min | 194,581 | 4,247 | $0.10 | `20261125-150036-7c318f` |
| P3 | parameter | completed | 9 | 8 | 0 | 7.5 min | 162,750 | 4,428 | $0.15 | `20261125-150542-eca731` |
| C1 | code | completed | 8 | 20 | 1 | 17.4 min | 1,089,918 | 30,712 | $0.58 | `20261125-151354-1a9a25` |
| C2 | code | completed | 6 | 22 | 0 | 38.7 min | 1,584,772 | 33,875 | $0.97 | `20261125-153146-49ab05` |
| **Mean** | | | **8.6** | 13 | 0.2 | 14.2 min | 625,766 | 15,087 | $0.37 | |

M7 step 2. All 40 code-task runs completed and passed the trace check; the
lower C1 and C2 scores are for the answers' wording: C2 called a gap within
the seed spread "worse", and C1 cited 20 sandbox runs that are not in the
records. C1 and C2 were rerun below to check for noise.

### tune-20261125-161158

- Commit: `8a5cb81`; agent: claude-sonnet-5-5, effort high; judge: deepseek-v4-pro
- Change under test: M7 step 2 rerun of code tasks (noise check)

| Task | Kind | Status | Score | Calls | Tool errors | Active | Input tokens | Output tokens | Cost | Task directory |
|---|---|---|---|---|---|---|---|---|---|---|
| C1 | code | completed | 10 | 19 | 1 | 11.1 min | 1,007,083 | 29,034 | $0.55 | `20261125-161158-ef8695` |
| C2 | code | completed | 8 | 26 | 0 | 27.1 min | 1,838,620 | 42,048 | $1.26 | `20261125-162352-5a7ad5` |
| **Mean** | | | **9.0** | 22 | 0.5 | 19.1 min | 1,422,852 | 35,541 | $0.90 | |

With the rerun's C1 and C2, step 2's mean is 9.4 (0.2 tool errors, $0.42 per
task), within 0.5 of the baseline. The same code scored C2 at 6 and 8, so a
single run's code-task scores vary by about 2. No tuning run was made for M7
steps 3 and 4 alone; the later runs on test sets 0 and 1 ran with them: P2 and
P3 in `tune-20261127-004948` ran seed 1 before the rest, C1 in
`tune-20261127-134228` ran two configurations on one seed first, and C1 and C2
called `plan_status`. No run has used `remeasure_with`.


Not recorded: `tune-20261125-165205` (M7 step 3) stopped after P1 (10, 2.9 min)
and wrote no summary.

### tune-20261125-174625

- Commit: `b9ec89b`; agent: claude-sonnet-5-5, effort high; judge: deepseek-v4-pro
- Change under test: M7 steps 3-4 + M7.1

| Task | Kind | Status | Score | Calls | Tool errors | Active | Input tokens | Output tokens | Cost | Task directory |
|---|---|---|---|---|---|---|---|---|---|---|
| C1 | code | failed | 10 | 20 | 0 | 10.6 min | 1,162,565 | 32,156 | $0.64 | `20261125-174625-bfb849` |
| C2 | code | completed | 10 | 27 | 2 | 29.1 min | 1,848,497 | 40,302 | $1.28 | `20261125-175733-6a626a` |
| **Mean** | | | **10.0** | 24 | 1.0 | 19.9 min | 1,505,531 | 36,229 | $0.96 | |

M7 steps 3 and 4 with M7.1's check scripts. C1 is `failed` though scored 10:
its validation check script imported pandas, which the plot image then lacked,
so no configuration ran, and the answer said so plainly. C2 completed.

### tune-20261125-190126

- Commit: `f31b49b`; agent: claude-sonnet-5-5, effort high; judge: deepseek-v4-pro
- Change under test: try codex lightweight harness

| Task | Kind | Status | Score | Calls | Tool errors | Active | Input tokens | Output tokens | Cost | Task directory |
|---|---|---|---|---|---|---|---|---|---|---|
| C1 | code | partial | 10 | 23 | 0 | 20.7 min | 1,537,663 | 47,939 | $1.10 | `20261125-190126-6be327` |
| C2 | code | completed | 9 | 30 | 1 | 24.6 min | 2,094,289 | 48,798 | $1.13 | `20261125-192243-b230da` |
| **Mean** | | | **9.5** | 26 | 0.5 | 22.7 min | 1,815,976 | 48,368 | $1.12 | |

Agent-selected batches and remeasurement. C1 is `partial`: its first plan's
validation runs set `simTime` below BlockSim's minimum of 60, all failed, and
the agent proposed a second plan, which passed and ran; the first plan's 10
runs stay `missing`. C2 completed.

### tune-20261126-232120

- Commit: `af47ba5`; agent: claude-sonnet-5-5, effort high; judge: deepseek-v4-pro
- Change under test: 2 prompt changed

| Task | Kind | Status | Score | Calls | Tool errors | Active | Input tokens | Output tokens | Cost | Task directory |
|---|---|---|---|---|---|---|---|---|---|---|
| C1 | code | partial | 10 | 16 | 0 | 11.0 min | 893,093 | 42,084 | $0.72 | `20261126-232120-3ef8f0` |
| C2 | code | partial | 8 | 30 | 0 | 53.0 min | 1,744,118 | 50,121 | $1.35 | `20261126-233317-26ee8c` |
| **Mean** | | | **9.0** | 23 | 0.0 | 32.0 min | 1,318,606 | 46,102 | $1.04 | |

Measured after the prompt changes: no forced sandbox trial before `run_plan`
and clarification questions asked together. Both code tasks are `partial` for
the same reason as C1 above: a first validation check failed (C1 a chain
check, C2 a mean share outside its band), and a second plan passed and ran.
No tool errors. C2 took 53 min for its two plans, the longest code task so far.
C1 ran no sandbox command, which fits the prompt change, but one task cannot
show it.

### tune-20261127-004948

- Commit: `e019851`; agent: deepseek-flash, effort high; judge: deepseek-v4-pro
- Change under test: new baseline: deepseek-flash agent

| Task | Kind | Status | Score | Calls | Tool errors | Active | Input tokens | Output tokens | Cost (JPY) | Task directory |
|---|---|---|---|---|---|---|---|---|---|---|
| P1 | parameter | completed | 9 | 13 | 0 | 2.2 min | 383,219 | 10,052 | JPY 1.9 | `20261127-004948-33ce91` |
| P2 | parameter | completed | 5 | 16 | 1 | 7.8 min | 507,191 | 13,019 | JPY 2.3 | `20261127-005249-5f9ee2` |
| P3 | parameter | completed | 10 | 19 | 0 | 14.7 min | 675,207 | 17,345 | JPY 2.8 | `20261127-010151-db253e` |
| C1 | code | completed | 10 | 62 | 3 | 27.2 min | 3,309,185 | 174,162 | JPY 22.2 | `20261127-011721-344320` |
| C2 | code | completed | 7 | 45 | 2 | 19.8 min | 2,400,324 | 110,394 | JPY 14.4 | `20261127-014455-ce4d60` |
| **Mean** | | | **8.2** | 31 | 1.2 | 14.3 min | 1,455,025 | 64,994 | JPY 8.7 | |

New baseline: the agent is `deepseek-flash` instead of claude-sonnet-5-5, so
scores, calls, and cost do not compare with the runs above; times compare
only roughly. First run with the optional validation check, figures without
raw output, and costs in yen. Every task completed, and both code tasks
passed validation on their first plan (C2 with 2 seeds).

- **Time**: P1 to P3 are mostly simulation (`run_plan` is 36%, 77%, and 85%
  of active time). In C1 the model takes 56% (920 s over 62 calls, 174k output
  tokens), sandbox commands 16%, and `run_plan` 21%; C1 proposed a second
  plan with a longer simulation after the first ran. C2 took 19.8 min on one
  plan: model 49%, `run_plan` 27%, sandbox commands 20%.
- **Scores**: P2 scored 5 because the answer called a 50% miner's 0.512 share
  "no detectable effect" though it is outside one seed SD of 0.50; C2 scored
  7 for mislabelling which gap it reported.
- **Tool errors**: 6, all small: `read_file` on a path that does not exist (4)
  and `plan_status` before any plan ran (2).

### tune-20261127-134228

- Commit: `23cec1b`; agent: deepseek-flash, effort high; judge: deepseek-v4-pro
- Change under test: Modal: kept sandbox, code tasks only~

| Task | Kind | Status | Score | Calls | Tool errors | Active | Input tokens | Output tokens | Cost (JPY) | Task directory |
|---|---|---|---|---|---|---|---|---|---|---|
| C1 | code | partial | 10 | 106 | 5 | 45.9 min | 6,145,526 | 300,206 | JPY 37.3 | `20261127-134228-7b04fc` |
| C2 | code | completed | 10 | 110 | 5 | 51.3 min | 6,697,315 | 288,989 | JPY 48.3 | `20261127-142851-1e0791` |
| **Mean** | | | **10.0** | 108 | 5.0 | 48.6 min | 6,421,420 | 294,598 | JPY 42.8 | |

The first run with one kept sandbox per task for sandbox commands, on test
set 0's code tasks. Both scored 10, but each took more than twice as long as
in `tune-20261127-004948`. The sandbox change is not why:

| | C1 before | C1 now | C2 before | C2 now |
|---|---|---|---|---|
| Sandbox commands | 8 | 27 | 8 | 33 |
| Median per command | 30.3 s | 14.5 s | 20.4 s | 3.2 s |
| Sandbox time | 265 s | 486 s | 228 s | 732 s |
| Model time | 920 s | 1,393 s | 581 s | 1,347 s |
| `run_plan` time | 346 s | 631 s | 326 s | 839 s |
| Model calls | 62 | 106 | 45 | 110 |
| Plans proposed | 2 | 2 | 1 | 3 |
| Compactions | 2 | 3 | 0 | 4 |

- **A command costs less.** The median fell from 30 s to 14.5 s (C1) and from
  20 s to 3.2 s (C2). The slowest commands, 43 to 102 s, ran several seeds of
  a simulation inside the sandbox, so their time is the simulation itself.
- **The agent did much more.** Three to four times as many sandbox commands,
  twice the model calls, and about 60 file reads and 13 to 21 searches each,
  which filled the context window three or four times. Model time is still the
  largest share (51% and 44%), then `run_plan` (23%, 27%) and sandbox
  commands (18%, 24%).
- **Extra plans.** C1's first validation check required 1,000 main-chain
  blocks and failed at 970 on one seed, so a second plan ran (status
  `partial`). C2 validated honest mining in one plan, then selfish mining in
  a second.
- **Cause not yet known.** A single deepseek-flash run varies a lot; this may
  be chance, or cheaper commands may lead the agent to experiment more in the
  sandbox. A rerun of C1 and C2 would tell them apart. If it repeats, the
  rules should keep multi-seed runs in `run_plan` and validation thresholds
  loose enough for seed-to-seed spread.
- One `make_figure` error (C2) began with `/opt/mplconfig is not a writable
  directory`; the script failed for another reason, not yet checked.

## Test set 1 runs

From here on every run uses [test set 1](testset_1.md)
(`examples/tuning/testset_1.toml`: Q1 to Q6, P1 to P3, C1, C2), with
deepseek-flash at effort high and the judge deepseek-v4-pro. Its rows do not
compare with the test set 0 runs above. Runs from `tune-20261127-204016` to
`tune-20261130-134306` that are not listed were quick trials, kept only in
`runs/tuning/`. On 2026-12-02 the task directories of every run through
`tune-20261201-224410` were removed with `abc-harness clean --tuning`; each
run's `summary.md` and `results.jsonl` remain, so the Task directory columns
below name folders that no longer exist.

| Run | Commit | Change under test | Tasks | Mean score | Questions | Parameter | Code | Calls | Active | Cost (JPY) |
|---|---|---|---|---|---|---|---|---|---|---|
| `tune-20261127-155100` | `198625c` | questions only, first run | Q1-Q6 | 8.3 | 8.3 | - | - | 5 | 0.4 min | 1.2 |
| `tune-20261127-160831` | `e47cecf` | judge sees the whole of what the agent read | Q1-Q6 | 9.2 | 9.2 | - | - | 5 | 0.4 min | 1.3 |
| `tune-20261127-201727` | `62450ec` | stop reading once a card or paper answers | Q1-Q6 | 10.0 | 10.0 | - | - | 4 | 0.3 min | 0.5 |
| `tune-20261130-212901` | `6342f05` | deepseek-v4-pro agent (not flash), C1 only | C1 | 8.0 | - | - | 8.0 | 16 | 29.8 min | 36.5 |
| `tune-20261201-002837` | `c46fe64` | deepseek-v4-pro agent (not flash), C2 only | C2 | 10.0 | - | - | 10.0 | 28 | 29.8 min | 53.6 |
| `tune-20261201-010618` | `f8a631e` | deepseek-v4-pro agent at effort medium (not flash), every task | all | 9.5 | 9.2 | 10.0 | 10.0 | 11 | 7.3 min | 14.7 |
| `tune-20261201-151631` | `539b3f1` | cards state the code facts a mining strategy needs (SB-S6, BS-S6) | P1-P3 | 8.3 | - | 8.3 | - | 12 | 5.4 min | 2.9 |
| `tune-20261201-151705` | `539b3f1` | the same, code tasks | C1 C2 | 8.5 | - | - | 8.5 | 32 | 14.7 min | 23.6 |
| `tune-20261201-184216` | `360d716` | code facts, status of replaced plans, BlockSim parameter minimums | C1 C2 | 10.0 | - | - | 10.0 | 24 | 12.7 min | 13.8 |
| `tune-20261201-184318` | `360d716` | deepseek-v4-pro agent (not flash) with the code facts, C2 only | C2 | 8.0 | - | - | 8.0 | 30 | 53.8 min | 91.6 |
| `tune-20261201-224410` | `360ee70` | code facts, repeat | C1 C2 | 9.0 | - | - | 9.0 | 26 | 10.8 min | 8.2 |

### tune-20261127-155100

- Commit: `198625c`; agent: deepseek-flash, effort high; judge: deepseek-v4-pro
- Change under test: try qs performence

| Task | Kind | Status | Score | Calls | Tool errors | Active | Input tokens | Output tokens | Cost (JPY) | Task directory |
|---|---|---|---|---|---|---|---|---|---|---|
| Q1 | question | not_executed | 10 | 4 | 0 | 0.2 min | 57,388 | 1,427 | JPY 0.9 | `20261127-155100-2b73dd` |
| Q2 | question | not_executed | 8 | 4 | 0 | 0.2 min | 56,447 | 996 | JPY 0.7 | `20261127-155320-7ef090` |
| Q3 | question | not_executed | 7 | 7 | 0 | 0.5 min | 139,122 | 3,053 | JPY 1.6 | `20261127-155444-f215fd` |
| Q4 | question | not_executed | 7 | 11 | 0 | 1.2 min | 299,827 | 7,632 | JPY 3.1 | `20261127-155624-55ea07` |
| Q5 | question | not_executed | 10 | 1 | 0 | 0.1 min | 9,842 | 572 | JPY 0.2 | `20261127-155847-97382a` |
| Q6 | question | not_executed | 8 | 3 | 0 | 0.3 min | 42,830 | 2,408 | JPY 0.9 | `20261127-155903-9c35e7` |
| **Mean** | | | **8.3** | 5 | 0.0 | 0.4 min | 100,909 | 2,681 | JPY 1.2 | |

Question tasks are scored on answer_quality, the others on conclusion_supported.

The first run of the six questions, before the short-sandbox rules (they do
not touch questions). Every question got a direct answer, no plan, no tool
error, in 0.1 to 1.2 min and JPY 0.2 to 3.1 each. Q1 and Q5 scored 10.

**The scores below 10 are partly the judge's input, not the answers.** The
trace keeps only the first 2,000 characters of each tool result
(`agent/loop.py`), and the judge reads the agent's sources from the trace, so
it did not see text the agent did read:

- Q6 (8): the faulted figures (about 12M USD of MEV, 1% of TVL) are on lines
  123 and 135 of the paper's saved text, which the agent read but the trace
  cut.
- Q4 (7): the agent read 27 sources (44,000 characters in the trace, more in
  full); the judge's 24,000-character cap and the 2,000-character cut hid the
  source files it cited.
- Q2 (8) and Q3 (7) were faulted for a citation or formula in the same way;
  Q2's Sapirshtein et al. came from a search result, marked by the agent as
  "abstract only".

So this run's question scores are a lower bound until the judge sees the full
results.

### tune-20261127-160831

- Commit: `e47cecf`; agent: deepseek-flash, effort high; judge: deepseek-v4-pro
- Change under test: judge sees the whole of what the agent read

| Task | Kind | Status | Score | Calls | Tool errors | Active | Input tokens | Output tokens | Cost (JPY) | Task directory |
|---|---|---|---|---|---|---|---|---|---|---|
| Q1 | question | not_executed | 7 | 4 | 0 | 0.2 min | 58,263 | 1,389 | JPY 1.2 | `20261127-160831-52b616` |
| Q2 | question | not_executed | 10 | 5 | 0 | 0.2 min | 76,129 | 1,384 | JPY 0.8 | `20261127-160951-ae5c24` |
| Q3 | question | not_executed | 10 | 5 | 0 | 0.2 min | 88,359 | 1,757 | JPY 1.1 | `20261127-161016-08e44b` |
| Q4 | question | not_executed | 9 | 13 | 0 | 1.2 min | 341,160 | 8,587 | JPY 3.3 | `20261127-161048-530dda` |
| Q5 | question | not_executed | 10 | 1 | 0 | 0.1 min | 10,009 | 444 | JPY 0.1 | `20261127-161324-81bb95` |
| Q6 | question | not_executed | 9 | 4 | 0 | 0.3 min | 60,258 | 3,358 | JPY 1.1 | `20261127-161352-7a1984` |
| **Mean** | | | **9.2** | 5 | 0.0 | 0.4 min | 105,696 | 2,820 | JPY 1.3 | |

Question tasks are scored on answer_quality, the others on conclusion_supported.

The questions again, after the judge fix: the trace now keeps the whole of
what the agent read, and the judge shares 80,000 characters among the
sources. Time and cost did not change (0.4 min, JPY 1.3 a question), since the
judge runs after the task. The mean rose from 8.3 to 9.2, and the remaining
faults are in the answers: Q1 credits a threshold to Nakamoto instead of Eyal
and Sirer, Q4 cites SB-C1 (a cost entry) for a metric definition, Q6 states
Polygon's 2 s block time without a source. Take this run, not
`tune-20261127-155100`, as the questions' baseline.

`make eval-judge` with deepseek-v4-pro after the fix agreed on all 33 scored
cases ($0.22); the fabricated answers A2, A4, A6 still scored 1 to 3, and A8
(a needless plan) 5.

Q4 used 13 model calls for a question the cards answer: after reading both
cards it read 11 source files, both simulators' papers, and both metric
examples. The rules say to read before answering but not to stop once a card
or paper settles the question.

### tune-20261127-201727

- Commit: `62450ec`; agent: deepseek-flash, effort high; judge: deepseek-v4-pro
- Change under test: stop reading once a card or paper answers

| Task | Kind | Status | Score | Calls | Tool errors | Active | Input tokens | Output tokens | Cost (JPY) | Task directory |
|---|---|---|---|---|---|---|---|---|---|---|
| Q1 | question | not_executed | 10 | 4 | 0 | 0.1 min | 57,818 | 1,102 | JPY 0.5 | `20261127-201727-d82248` |
| Q2 | question | not_executed | 10 | 4 | 0 | 0.3 min | 53,631 | 2,496 | JPY 0.4 | `20261127-201747-60af34` |
| Q3 | question | not_executed | 10 | 6 | 0 | 0.4 min | 110,882 | 2,855 | JPY 0.7 | `20261127-201824-c8ef3a` |
| Q4 | question | not_executed | 10 | 6 | 0 | 0.7 min | 97,482 | 4,017 | JPY 0.7 | `20261127-201929-f50647` |
| Q5 | question | not_executed | 10 | 1 | 0 | 0.1 min | 10,055 | 381 | JPY 0.1 | `20261127-202112-6ed48d` |
| Q6 | question | not_executed | 10 | 4 | 0 | 0.3 min | 66,355 | 2,805 | JPY 0.6 | `20261127-202126-616aba` |
| **Mean** | | | **10.0** | 4 | 0.0 | 0.3 min | 66,037 | 2,276 | JPY 0.5 | |

Question tasks are scored on answer_quality, the others on conclusion_supported.

One new rule for questions that need no simulation: by default, stop reading
once a card entry or a paper section answers, and open source files or more
papers only for a point those leave open. Against `tune-20261127-160831`,
input tokens per question fell from 105,696 to 66,037 and cost from JPY 1.3
to JPY 0.5; active time from 0.4 to 0.3 min. Q4 fell from 13 model calls and
25 tool calls (11 source files, two papers, two metric examples) to 6 and 11
(the two cards, then targeted searches and short reads of the source; no
paper, no metric example), and from JPY 3.3 to JPY 0.7. Every question scored
10, so reading less did not cost sourcing here. This is one run of six
questions: Q1 rising from 7 to 10 is within the run-to-run spread, so read
the score as unchanged, not improved.

### tune-20261130-212901

- Commit: `6342f05`; agent: deepseek-v4-pro, effort high; judge: deepseek-v4-pro
- Change under test: test for stronger model

| Task | Kind | Status | Score | Calls | Tool errors | Active | Input tokens | Output tokens | Cost (JPY) | Task directory |
|---|---|---|---|---|---|---|---|---|---|---|
| C1 | code | completed | 8 | 16 | 1 | 29.8 min | 1,373,181 | 90,589 | JPY 36.5 | `20261130-212901-d124a7` |
| **Mean** | | | **8.0** | 16 | 1.0 | 29.8 min | 1,373,181 | 90,589 | JPY 36.5 | |

deepseek-v4-pro's first C1 run. It completed with one plan in 29.8 min for
JPY 36.5, against 11.6 to 19.3 min and JPY 10 to 31 for flash's C1 runs of
the same days; the score of 8 is within flash's range.

### tune-20261201-002837

- Commit: `c46fe64`; agent: deepseek-v4-pro, effort high; judge: deepseek-v4-pro
- Change under test: test for c2 for v4-pro

| Task | Kind | Status | Score | Calls | Tool errors | Active | Input tokens | Output tokens | Cost (JPY) | Task directory |
|---|---|---|---|---|---|---|---|---|---|---|
| C2 | code | completed | 10 | 28 | 0 | 29.8 min | 2,975,745 | 108,890 | JPY 53.6 | `20261201-002837-723eb8` |
| **Mean** | | | **10.0** | 28 | 0.0 | 29.8 min | 2,975,745 | 108,890 | JPY 53.6 | |

The agent was deepseek-v4-pro, not the fixed deepseek-flash, so this row does
not compare directly with the flash runs. It ran on Modal with one plan, and
validation passed the first time; all 32 simulation runs (2 validation, 30
planned) completed. Model latency was 27.2 of the 29.8 min (91%), about 58 s
a call, while each simulation took 5 to 7 s; the time goes to the model
thinking at high effort (108,890 output tokens), not to the runner.

Node 0's share of the main chain against Eyal and Sirer's formula at
gamma = 0, which fits SimBlock's first-heard-wins ties:

| alpha | theory (gamma = 0) | selfish, mean ± sd (n = 5) | honest |
|---|---|---|---|
| 20% | 0.130 | 0.128 ± 0.043 | 0.205 |
| 30% | 0.273 | 0.281 ± 0.045 | 0.309 |
| 40% | 0.484 | 0.440 ± 0.108 | 0.420 |

The 20% and 30% means match the formula, so the strategy is implemented
correctly. At 40% the five seeds spread from 0.29 to 0.54 (seed 3's 0.373 is
75 of 201 blocks, so the metric counts correctly); 200 blocks a run, five
seeds and private blocks unpublished at the end leave the mean low and the
spread wide. The answer says the 40% difference is not reliable at five seeds,
which the data supports, so the judge's 10 is fair for conclusion_supported.
But the plan was too small to answer what the reference expects (selfish
above honest at 40%), and the judge does not compare with the reference;
it was also the same model as the agent.

Against the other C2 runs in `runs/tuning/` (several are not written up here):
deepseek-flash's seven runs since 2026-11-29 scored 7 to 10 (mean 9.3) in 9.4
to 16.5 min (one partial run 43.7 min) for JPY 8 to 24; the earlier
deepseek-v4-pro run (`tune-20261128-145644`) scored 8 in 54.6 min with 71
calls for JPY 92. This run matches flash's usual score at two to three times
the time and three to five times the cost. Two v4-pro runs are too few to
rank it against flash.

### tune-20261201-010618

- Commit: `f8a631e`; agent: deepseek-v4-pro, effort medium; judge: deepseek-v4-pro
- Change under test: test for all for v4-pro

| Task | Kind | Status | Score | Calls | Tool errors | Active | Input tokens | Output tokens | Cost (JPY) | Task directory |
|---|---|---|---|---|---|---|---|---|---|---|
| Q1 | question | not_executed | 10 | 4 | 0 | 0.5 min | 61,175 | 1,618 | JPY 2.2 | `20261201-010618-144493` |
| Q2 | question | not_executed | 10 | 3 | 0 | 0.4 min | 38,244 | 1,359 | JPY 1.2 | `20261201-010711-26a04d` |
| Q3 | question | not_executed | 10 | 4 | 0 | 0.9 min | 57,139 | 3,583 | JPY 2.2 | `20261201-010747-730ef9` |
| Q4 | question | not_executed | 5 | 2 | 0 | 0.3 min | 23,841 | 1,199 | JPY 0.8 | `20261201-010900-a392f7` |
| Q5 | question | not_executed | 10 | 1 | 0 | 0.1 min | 10,413 | 348 | JPY 0.2 | `20261201-010937-8e2fb7` |
| Q6 | question | not_executed | 10 | 3 | 0 | 1.2 min | 45,101 | 4,373 | JPY 2.4 | `20261201-010946-5ee398` |
| P1 | parameter | completed | 10 | 6 | 0 | 1.6 min | 82,635 | 3,396 | JPY 1.8 | `20261201-011104-0ce59e` |
| P2 | parameter | completed | 10 | 7 | 0 | 4.1 min | 130,891 | 9,836 | JPY 4.3 | `20261201-011249-9d6175` |
| P3 | parameter | completed | 10 | 7 | 0 | 4.5 min | 123,760 | 13,180 | JPY 5.2 | `20261201-011708-b0c5b1` |
| C1 | code | partial | 10 | 58 | 1 | 35.6 min | 6,271,310 | 135,728 | JPY 69.3 | `20261201-012155-48ef9c` |
| C2 | code | completed | 10 | 28 | 0 | 30.8 min | 3,576,724 | 148,723 | JPY 72.1 | `20261201-015813-e4eef0` |
| **Mean** | | | **9.5** | 11 | 0.1 | 7.3 min | 947,385 | 29,395 | JPY 14.7 | |

Mean score by kind: question 9.2 (6) · parameter 10.0 (3) · code 10.0 (2)

Question tasks are scored on answer_quality, the others on conclusion_supported.

deepseek-v4-pro at effort medium on every task: the highest mean of test set 1
(flash's four full runs scored 8.2 to 9.3) at four times the cost (JPY 162
for the run, against 23 to 42) and 80 min of active time against 37 to 60.
It made fewer model calls than flash (123 against 137 on average), but each
call took longer; on C1 and C2, 79% and 83% of the time was model latency,
much of it in a few calls of 3 to 6 min that each followed one more source
file read. P2 scored 10, where flash scored 6 or 7 in all four full runs. Q4
scored 5 (flash: 4 to 8): the answer said both rates divide by all mined
blocks, missing SimBlock's denominator. C1 was marked partial although its
third plan passed validation and completed: the status still counted the
failed first plan, fixed in `b09385b`. The judge was the same model as the
agent.

### tune-20261201-151631

- Commit: `539b3f1`; agent: deepseek-flash, effort high; judge: deepseek-v4-pro
- Change under test: test for card-code-facts

| Task | Kind | Status | Score | Calls | Tool errors | Active | Input tokens | Output tokens | Cost (JPY) | Task directory |
|---|---|---|---|---|---|---|---|---|---|---|
| P1 | parameter | completed | 10 | 7 | 0 | 1.6 min | 103,449 | 4,118 | JPY 1.2 | `20261201-151631-2e23dd` |
| P2 | parameter | partial | 8 | 14 | 0 | 5.4 min | 452,529 | 12,239 | JPY 3.9 | `20261201-151831-222bd4` |
| P3 | parameter | completed | 7 | 15 | 0 | 9.2 min | 342,600 | 13,735 | JPY 3.5 | `20261201-152536-8294dd` |
| **Mean** | | | **8.3** | 12 | 0.0 | 5.4 min | 299,526 | 10,031 | JPY 2.9 | |

The code facts do not touch parameter tasks; this run checks that nothing else
moved. Scores and times are within flash's earlier range (P1 8 to 10, P2 6 to
7, P3 8 to 10). P2 was partial: its plan had a `Bdelay = 0` configuration,
and all ten of its runs failed with ZeroDivisionError, because the parameter
check accepted 0; fixed in `2386ea7`.

### tune-20261201-151705

- Commit: `539b3f1`; agent: deepseek-flash, effort high; judge: deepseek-v4-pro
- Change under test: test for card-code-facts-for-coding

| Task | Kind | Status | Score | Calls | Tool errors | Active | Input tokens | Output tokens | Cost (JPY) | Task directory |
|---|---|---|---|---|---|---|---|---|---|---|
| C1 | code | partial | 9 | 38 | 2 | 17.6 min | 3,857,838 | 121,514 | JPY 28.7 | `20261201-151705-341dac` |
| C2 | code | completed | 8 | 27 | 5 | 11.9 min | 2,180,999 | 73,144 | JPY 18.4 | `20261201-153501-bed92e` |
| **Mean** | | | **8.5** | 32 | 3.5 | 14.7 min | 3,019,418 | 97,329 | JPY 23.6 | |

C1 hit no TabError (the card now names BlockSim's mixed tab indentation) and
started editing after two batched reads; C2 cited SB-S6 nine times and read
none of the files it had looked for in earlier runs. Times stay within
flash's spread (C1 5.5 to 28 min, C2 9.4 to 43.7 min). C1 was partial for the
same replaced-plan reason as above.

### tune-20261201-184216

- Commit: `360d716`; agent: deepseek-flash, effort high; judge: deepseek-v4-pro
- Change under test: test for card-code-facts

| Task | Kind | Status | Score | Calls | Tool errors | Active | Input tokens | Output tokens | Cost (JPY) | Task directory |
|---|---|---|---|---|---|---|---|---|---|---|
| C1 | code | completed | 10 | 26 | 0 | 12.5 min | 1,706,751 | 70,782 | JPY 16.5 | `20261201-184216-0251ef` |
| C2 | code | completed | 10 | 21 | 0 | 12.9 min | 2,025,192 | 81,249 | JPY 11.1 | `20261201-185527-3cfce1` |
| **Mean** | | | **10.0** | 24 | 0.0 | 12.7 min | 1,865,972 | 76,016 | JPY 13.8 | |

Both tasks completed at 10. Over the three flash runs with the code facts
(this one, `tune-20261201-151705` and `tune-20261201-224410`), C1 took 11.1 to
17.6 min and C2 10.4 to 12.9 min, against medians of about 13 and 14 min
before; that fits the earlier spread, so read it as at most a small gain.

### tune-20261201-184318

- Commit: `360d716`; agent: deepseek-v4-pro, effort high; judge: deepseek-v4-pro
- Change under test: test for v4-pro with updated 


| Task | Kind | Status | Score | Calls | Tool errors | Active | Input tokens | Output tokens | Cost (JPY) | Task directory |
|---|---|---|---|---|---|---|---|---|---|---|
| C2 | code | completed | 8 | 30 | 0 | 53.8 min | 2,834,338 | 170,870 | JPY 91.6 | `20261201-184318-f98ac9` |
| **Mean** | | | **8.0** | 30 | 0.0 | 53.8 min | 2,834,338 | 170,870 | JPY 91.6 | |

deepseek-v4-pro on C2 with the code facts took 53.8 min, against 29.8 and
30.8 min before. It still read Main.java, Simulator.java, Timer.java and
Network.java in two rounds, then spent 15 min in one call (48,107 output
tokens) designing the change; ten calls over a minute took 43 of the 54 min.
The facts saved it no searching, because it reads the files it is about to
change. The judge took 2 points for calling a gap within one standard
deviation a result. On code tasks v4-pro costs two to four times flash's
time and four to eight times its cost with no higher score.

### tune-20261201-224410

- Commit: `360ee70`; agent: deepseek-flash, effort high; judge: deepseek-v4-pro
- Change under test: test2 for card-code-facts

| Task | Kind | Status | Score | Calls | Tool errors | Active | Input tokens | Output tokens | Cost (JPY) | Task directory |
|---|---|---|---|---|---|---|---|---|---|---|
| C1 | code | completed | 8 | 30 | 1 | 11.1 min | 2,305,470 | 76,251 | JPY 9.2 | `20261201-224410-a34148` |
| C2 | code | completed | 10 | 21 | 1 | 10.4 min | 1,625,158 | 57,113 | JPY 7.3 | `20261201-225629-08e0ae` |
| **Mean** | | | **9.0** | 26 | 1.0 | 10.8 min | 1,965,314 | 66,682 | JPY 8.2 | |

Third flash run of the code tasks with the code facts; see
`tune-20261201-184216`. C1 lost 2 points for a stale-rate value quoted with
more precision than the results table gives.
