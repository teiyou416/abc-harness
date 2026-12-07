# Status

**What is true right now.** Rewrite this file whole when it changes; never
append to it. Demonstration numbers and acceptance runs belong to their
milestone in [development-plan.md](development-plan.md), and git records the
history.

**Last updated:** 2026-12-07

## What works

- `abc-harness run <plan>` reviews a hand-written plan and, after approval,
  runs SimBlock or BlockSim (Bitcoin model) on Modal by default or local Docker
  (`--runner docker`, `ABC_HARNESS_RUNNER=docker`). [M1, M3, M5.4]
- `abc-harness ask` and `chat` run the agent: it reads capability cards, asks
  clarifications together, and proposes versioned plans; long tasks compress
  into a transcript held in memory (`task/history.md`, with an index of each
  entry's line range), and questions needing no simulation get a sourced direct
  answer without a plan. [M2, M2.5, M3]
- Auto mode (`--auto`, `/auto on`, `ABC_HARNESS_AUTO` in `.env`) approves every
  plan without a review; records and reports name it, and `tune` uses it too.
- Literature tools search OpenAlex (plus Semantic Scholar with a key), read
  arXiv HTML or MinerU-parsed PDFs from `papers/`, view figures, save read
  papers with `save_paper`, and check every citation. [M4, M4.1, M4.2]
- Before approval the agent edits and trials simulator source in a per-task
  [playground](project-spec.md#playground); approval binds to the exact source
  snapshot used by validation, runs, and `export`. [M5]
- Simulators are defined as data (`src/abc_harness/simulators/<name>.toml`,
  `docker/<name>/abc_run.py`, and `docker/playground/Dockerfile`;
  [conventions](context/conventions.md#3-where-code-goes)). The agent's
  `analysis/metrics.py` computes plan metrics, validation uses an in-plan
  script (exit 0 passes), and a task may run up to 4 plans in selected batches
  or remeasure saved runs. [M7, M7.1]
- `make_figure` draws result figures; `search_files` searches task and example
  files; `chat` tracks tasks across a session and has slash commands (`/help`
  lists them). [M5.1]
- Researcher skills (`skills/<name>/SKILL.md`, [guide](../skills/README.md))
  are listed for `read_skill` or pinned to one request (`ask --skill`,
  `/skills <name>`), and recorded with their SHA-256.
- Each session (a chat, one `ask` or `run`, a tuning run) has a folder in
  `runs/` with `session.md` (every request and its answer), one `trace.jsonl`,
  and a numbered task folder (`report.md`, `figures/`, `record/`) for each task
  that started an approved run; `runs/README.md` lists the sessions
  ([layout](project-spec.md#what-each-task-saves)). A task stays in memory
  until its first approval; its workspace is a temporary folder removed when it
  ends, and its raw output is packed into `record/raw.tar.gz`. `--keep-replies`
  or `/keep` also keeps replies' records; `abc-harness clean` frees space, and
  `clean --task`/`--session` deletes evidence by name.
- The experiment index (`runs/.cache/index.sqlite`) lists every session, request
  and simulation run, rebuilt whole from the session folders; the agent queries
  it with `query_experiments` (one read-only `SELECT`) and reads a kept task of
  any session under `sessions/`. A session's trace records its kind.
- `chat --resume` and `/resume` continue an earlier chat session (kind `chat`
  or `unknown`, picked with the arrow keys on a terminal) in its own folder; `session.md` keeps its earlier requests as
  written. It is written as each request ends, and `abc-harness results` or
  the next resume adds a request a crash cut off, as `unfinished`.
- Fourteen models in the [model registry](../src/abc_harness/agent/model.py)
  (`deepseek-flash` default; `ABC_HARNESS_MODEL` and `ABC_HARNESS_EFFORT` in
  `.env`; missing keys fall back read-only to the host environment). In a
  terminal, `ask`, `chat` and `run` ask for the keys they lack (model key,
  Modal token) and save them to `.env`; when the model key is missing and no
  model is set, `ask` and `chat` first offer the model list and save the
  choice as `ABC_HARNESS_MODEL`; the keys are not tested on entry.
  `install.sh` installs into `~/.abc` with an `abc` command (`abc update`);
  everything kept is in the home folder (`~/.abc`, a checkout in development). `uninstall.sh`
  removes the checkout and the launcher, keeps the rest of `~/.abc`, and refuses if the
  checkout holds local changes. Tested on macOS only.
  `kimi-k3.1-pro` ran a full BlockSim task (2026-11-23); OpenAI and Qwen models
  pass the live tool-call test only, and `qwen3.8-flash` intermittently fails
  it by calling a second tool instead of answering. [M5.1]
- Per-task limits enforce active runtime, LLM calls, and on Modal estimated
  cloud spend ($3 default, `--cloud-limit-usd`); the terminal and `/status` show live progress and estimated
  model/Modal cost, and [developer mode](glossary.md) each task's ID and run statistics. [M5.1, M5.4]
- Execution images share Python 3.11 and a pinned analysis environment; tasks
  record the image IDs and `images/<name>.txt` they ran, and
  `abc-harness image versions` writes [image-versions.md](image-versions.md).
  Modal runs up to 16 simulation sandboxes in parallel and keeps one playground
  per task, closed during human waits. [M5.4]
- A tuning run judges each task into `judge.jsonl` (`/judge` and `abc-harness
  judge` were removed on 2026-12-07); `make eval-judge` checks 36 gold cases (27 `conclusion_supported`, 9
  `answer_quality` with unreviewed agent-drafted labels; 33 non-grey scored,
  all agreed by `deepseek-v4-pro` on 2026-11-27). [M5.2]
- `abc-harness tune` (`make tune`) runs [test set 1](test/testset_1.md)
  unattended, approving every proposed plan and recording metrics for
  [tuning.md](test/tuning.md), with `deepseek-flash` at high effort unless
  `--model` says otherwise (`.env` does not change it).
- `make check` runs `ruff`, rulebook checks, and the offline suite; integration
  and live checks run under `make test-docker`, `make test-modal`, and
  `make test-live`.

## Broken or not verified

- Two acceptance checks have run only with test doubles: a deliberately
  omitted run reported as missing, and a task stopped by a limit (time,
  calls, or cloud spend) on the Modal runner.
- The harness has run only on macOS with Apple silicon and Docker Desktop;
  CI also runs the offline checks on Ubuntu 24.04.
- Docker Desktop's default memory fits a PDF parse or a simulation run, not
  both at once; raise it as [Limits](project-spec.md#limits) says.
- MinerU quality was measured on two arXiv papers only.
- M7, M7.1: tuning runs have used batches, `plan_status` and agent-written
  check scripts, but never `remeasure_with`, and no check has yet faced a
  deliberately wrong strategy.
- Semantic Scholar search has run only against a hand-written response; no
  key was available. Its venue names for FC, AFT, and ICBC are unchecked.
- The experiment index and resume each have one live check (2026-12-06); no
  tuning run has measured the harness with the index yet.
- `make test-live` on 2026-12-01: the Kimi tool-call tests timed out because
  api.moonshot.cn was unreachable from the maintainer's network, and
  `qwen3.8-flash` timed out; three agent tests with Claude failed and were not
  diagnosed, among them `test_real_model_compresses_and_continues`, where a
  playground command (`find /`) hit its 60 s timeout.

## Next

Open: more tuning rounds of the code tasks with the playground
(C2 has no comparison yet), and the checks above.

In progress: [M9](development-plan.md#m9-dashboard): `abc-harness dashboard`, its Manage page included, is
built and tested offline; its live acceptance is left ([what](dashboard.md#what-is-left)).
