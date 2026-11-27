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
  that needs no simulation directly, from what it read, with no plan,
  stopping once a card or paper answers it.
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
- `make_figure` draws result figures; `search_files` searches source and task
  files; `chat` keeps a conversation of tasks (`/tasks`, `/model`, `/effort`,
  `/status`, `/clean`, `/new`); `abc-harness clean` frees disk space. [M5.1]
- The researcher's skills (`skills/<name>/SKILL.md`) are listed in each
  task's system prompt for the agent to read with `read_skill`, or pinned
  whole for the next request with `/skills <name>` in chat, or with
  `ask --skill`; the manifest and report name each skill used with its SHA-256.
- Each task that executed a plan is copied (answer, report, results, figures,
  code) to `results/<date>-<plan title>-<id>/`, indexed in `results/README.md`;
  `abc-harness results` rebuilds it from `runs/`.
- Fourteen models: four Claude models, two DeepSeek models, three Kimi models
  (China platform; all three pass the live tool-call test, and `kimi-k3.1-pro` ran a full BlockSim task on
  2026-11-23), three OpenAI models, and two Qwen models (Beijing region); the OpenAI and Qwen models pass the live tool-call
  test (2026-11-23) but have not yet run a full task, and `qwen3.8-flash` sometimes calls another tool instead of
  answering after the tool result, so it fails that test intermittently; `deepseek-flash`
  is the default, and `ABC_HARNESS_MODEL` and `ABC_HARNESS_EFFORT` in `.env`
  set the researcher's own default for `ask` and `chat`. [M5.1]
- The terminal shows a status line, each tool call, milestones, and errors,
  and ends with run statistics and an estimated cost. [M5.1]
- Per-task limits on active runtime and model calls (`--time-limit-seconds`,
  `--llm-call-limit`; [values](project-spec.md#limits)).
- `abc-harness judge` and `/judge` ask another model whether a finished task's
  answer follows from its results, on request, and keep the judgment in
  `judge.jsonl` as model-assessed advice. [M5.2]
- `make eval-judge` scores 36 gold cases: 27 on `conclusion_supported` and,
  since 2026-11-27, 9 tuning questions on `answer_quality` (labels drafted by
  the agent, not yet reviewed). After the judge was given the whole of what
  the agent read (2026-11-27), deepseek-v4-pro agreed on all 33 scored cases
  ($0.22). [M5.2]
- `abc-harness tune` (`make tune`) runs the eleven tasks of test set 1
  ([testset_1.md](test/testset_1.md)) unattended,
  approving each first plan as the tuning script, judges each answer, and sums
  up score, calls, tool errors, runtime, tokens, and cost for
  [docs/test/tuning.md](test/tuning.md). Its default agent is still
  claude-sonnet-5-5; the test set 1 runs pass `--model deepseek-flash`.
  Latest questions run (`tune-20261127-201727`): Q1 to Q6 all 10, JPY 0.5 a
  question.
- Plans no longer pin an execution image; each task records the image IDs it
  ran and their versions files (`images/`), the BlockSim and plot images pin
  every Python package, and `abc-harness image versions` writes
  [image-versions.md](image-versions.md). [M5.4 step 1]
- Modal is the default runner (a Modal token in `.env`; `--runner docker` or
  `ABC_HARNESS_RUNNER=docker` for local Docker): simulations, sandbox commands,
  figures, and PDF parses run in Modal Sandboxes built from the same
  Dockerfiles, with no network, sandbox commands and figure scripts as
  `nobody`, and up to 8 runs of a plan at once. A task keeps one sandbox for
  its sandbox commands and moves only changed files (about 1 s per command
  after the first). Modal and Docker gave the same raw output and metrics
  (2026-11-25); each new sandbox costs 7 to 15 s against under 1 s on Docker.
- On the Modal runner each task has a third limit, estimated cloud spend ($3
  by default, `--cloud-limit-usd`); the report and run statistics show the
  estimate, and `chat` shows this chat's model and Modal cost (from zero at
  each start) under the input box and in `/status`. [M5.4 step 3]
- `make check` runs ruff and 367 offline tests; `make test-docker` runs 11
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
- M7, M7.1: tuning runs have used batches, `plan_status` and agent-written
  check scripts, but never `remeasure_with`, and no check has yet faced a
  deliberately wrong strategy.
- `agent/secrets.py` falls back to the host environment for a key missing
  from `.env`, against hard rule 5.
- Semantic Scholar search has run only against a hand-written response; no
  key was available. Its venue names for FC, AFT, and ICBC are unchecked.

## Next

No milestone is planned after M7. Open: the secrets fallback, a test set 1
run of the code tasks after the short-sandbox-command rules, and the unverified
checks above.
