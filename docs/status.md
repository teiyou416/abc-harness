# Status

**What is true right now.** Rewrite this file whole when it changes; never
append to it. Demonstration numbers and acceptance runs belong to their
milestone in [development-plan.md](development-plan.md), and git records the
history.

**Last updated:** 2026-11-27

## What works

- `abc-harness run <plan>` reviews a hand-written plan and, after approval,
  runs SimBlock or BlockSim (Bitcoin model) in Docker. [M1, M3]
- `abc-harness ask` and `chat` run the agent: it reads every card and chooses
  a simulator (or only the named one's card), asks its open questions together,
  and proposes plans; the approved version runs. Long tasks compress their
  context into `history.md`. [M2, M2.5, M3]
- Auto mode (`--auto`, `/auto`) approves every plan without a review; records
  and report name it, and `tune` uses the same approver.
- The agent's rules mark each one Must or By default; it plans one seed to
  check that a simulation runs, several to compare, and answers a question
  that needs no simulation directly, from what it read, with no plan.
- The agent searches for papers, reads arXiv full texts, views figures, and
  opens PDFs from the local library (`papers/`) on demand, parsed by
  MinerU, and keeps papers there with `save_paper`; the harness checks every
  citation. [M4, M4.1, M4.2]
- With permitted edits, the agent changes simulator source in the sandbox;
  a plan's optional validation check must pass before any configuration runs;
  `abc-harness export` packages the edited source. [M5]
- M7 (lighter harness): the agent's metric script (`analysis/metrics.py`)
  computes every plan-defined metric from raw output; simulators are data
  (`simulators/<name>.toml` plus the image entrypoint
  `docker/<name>/abc_run.py`); plans are checked only for approval and
  safety, unconfirmed citations are shown at review, and the agent picks the
  search scope. The agent chooses batches and when to stop, and requests
  remeasurement of selected saved runs with `run_plan`. Changed code is
  validated again. A task may run up to 4 plans. [M7 steps 1-4]
- A plan's validation check is a script in the plan (exit 0 passes) that reads
  the validation runs' raw output and metrics. [M7.1]
- `make_figure` draws result figures in the plot image; `search_files`
  searches the source and task files; `chat` keeps a conversation of tasks
  with `/tasks`, `/model`, `/effort`, `/status`, `/clean`, and `/new`;
  `abc-harness clean` frees disk space without touching evidence. [M5.1]
- The researcher's skills (`skills/<name>/SKILL.md`) are listed in each
  task's system prompt for the agent to read with `read_skill`, or pinned
  whole for the next request with `/skills <name>` in chat, or with
  `ask --skill`; the manifest and report name each skill used with its SHA-256.
- Each task that executed a plan is copied, answer, report, results,
  figures, and code (metric script, edits diff), to `results/<date>-<plan title>-<id>/` with an index in
  `results/README.md`; `abc-harness results` rebuilds it from `runs/`.
- Fourteen models: four Claude models, two DeepSeek models, three Kimi models
  (China platform; all three pass the live tool-call test, and `kimi-k3.1-pro` ran a full BlockSim task on
  2026-11-23), three OpenAI models, and two Qwen models (Beijing region); the OpenAI and Qwen models pass the live tool-call
  test (2026-11-23) but have not yet run a full task, and `qwen3.8-flash` sometimes calls another tool instead of
  answering after the tool result, so it fails that test intermittently; `deepseek-flash`
  is the default, and `ABC_HARNESS_MODEL` and `ABC_HARNESS_EFFORT` in `.env`
  set the researcher's own default for `ask` and `chat`. [M5.1]
- The terminal shows a status line for the current action, each tool call,
  milestones, and errors above it, and ends with run statistics, including
  an estimated cost. [M5.1]
- Per-task limits on active runtime and model calls, changed with
  `--time-limit-seconds` and `--llm-call-limit`
  ([values](project-spec.md#limits)).
- `abc-harness judge` and `/judge` ask another model whether a finished task's
  answer follows from its results, on request, and keep the judgment in
  `judge.jsonl` as model-assessed advice. [M5.2]
- `make eval-judge` scores 36 gold cases: 27 on `conclusion_supported` and,
  since 2026-11-27, 9 tuning questions on `answer_quality` (labels drafted by
  the agent, not yet reviewed). 2026-11-27: claude-sonnet-5-5 agreed on 32 of
  33 scored cases ($0.30), deepseek-v4-pro on 30 of 33 ($0.14); both on all
  8 scored questions. [M5.2]
- `abc-harness tune` (`make tune`) runs the eleven tasks of test set 1
  ([testset_1.md](test/testset_1.md)) unattended,
  approving each first plan as the tuning script, judges each answer, and sums
  up score, calls, tool errors, runtime, tokens, and cost for
  [docs/test/tuning.md](test/tuning.md). Baseline 2026-11-24: mean score
  9.6, 3.2 tool errors and $0.49 per task.
- Plans no longer pin an execution image; each task records the image IDs it
  ran and their versions files (`images/`), the BlockSim and plot images pin
  every Python package, and `abc-harness image versions` writes
  [image-versions.md](image-versions.md). [M5.4 step 1]
- Modal is the default runner (a Modal token in `.env`; `--runner docker` or
  `ABC_HARNESS_RUNNER=docker` for local Docker): simulations, sandbox commands,
  figures, and PDF parses run in Modal Sandboxes built from the same
  Dockerfiles, with no network, sandbox commands and figure scripts as
  `nobody` so their inputs stay read-only, and up to 8 runs of a plan at
  once. A task keeps one sandbox for its sandbox commands and moves only
  changed files (2026-11-27: about 1 s per command after the first). 2026-11-25: a tiny SimBlock and a tiny BlockSim plan gave the same
  raw output and metrics on Modal and Docker (apart from SimBlock's wall-clock
  line and the timestamps inside BlockSim's Excel file), and no sandbox was
  left running. Each new sandbox costs fixed time: a tiny run took 7 s
  (SimBlock) and 15 s (BlockSim) on Modal against under 1 s on Docker. The five tuning tasks on Modal
  scored a mean 9.6, as on Docker, at $0.51 per task. [M5.4, done]
- On the Modal runner each task has a third limit, estimated cloud spend ($3
  by default, `--cloud-limit-usd`); the report and run statistics show the
  estimate, and `chat` shows this chat's model and Modal cost (from zero at
  each start) under the input box and in `/status`. [M5.4 step 3]
- `make check` runs ruff and 363 offline tests; `make test-docker` runs 11
  Docker tests, `make test-modal` runs 13 tests in real Modal Sandboxes, and
  `make test-live` runs 24 tests against the model APIs and literature
  services.

## Broken or not verified

- Two acceptance checks have run only with test doubles: a deliberately
  omitted run reported as missing, and a task stopped by a limit (time,
  calls, or cloud spend) on the Modal runner.
- The harness has run only on macOS with Apple silicon and Docker Desktop.
- Docker Desktop's default memory fits a PDF parse or a simulation run, not
  both at once; raise it as [Limits](project-spec.md#limits) says.
- MinerU quality was measured on two arXiv papers only.
- M7, M7.1: no tuning run covers M7 steps 3 and 4 or M7.1, and no agent has
  yet written a check script live or faced one with a deliberately wrong strategy.
- Semantic Scholar search has run only against a hand-written response; no
  key was available. Its venue names for FC, AFT, and ICBC are unchecked.

## Next

No milestone is planned after M7. Open: a tuning run with M7 steps 3 and 4
(plans run in parts are not yet measured), and the unverified checks above.
