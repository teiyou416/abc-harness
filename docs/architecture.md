# Architecture

## Task lifecycle

```mermaid
flowchart LR
    Ask["ask / chat"] --> Loop["Agent loop"] --> Tools["Tool dispatch"] --> Review
    Run["run with plan file"] --> Review["Plan review and decision"]
    Review -->|approved version| Task["Task.execute"]
    Task --> Runner["Modal or Docker"] --> Raw["Raw output"]
    Raw --> Metrics["Metric script"] --> Report["Results and report"]
```

A question that needs no simulation can end with a sourced answer. For an experiment,
the agent reads the named simulator's card first, or compares all cards when choosing.
The agent may request clarification. The harness records approval for the exact plan hash.

## What stays in code

The harness keeps in code only what makes a result trustworthy; the agent does
the rest (metric scripts, batches, the report's prose), even when that costs
more model calls. In code:

- approval bound to a plan version, and refusal of anything unapproved;
- runs of exactly the approved source snapshot, checked by hash;
- the three limits (active runtime, LLM calls, cloud spend);
- sandbox isolation (no network, no keys, read-only inputs), the playground's copy-back, and cleanup;
- credentials kept to their clients;
- the record: trace, plans and approvals, raw output, diffs, images, and the
  planned-versus-completed accounting with `missing` runs.

## Module map

Paths below are relative to [src/abc_harness](../src/abc_harness/). Imports go down the
table or stay within a layer. Planning and literature are peers. The
[rulebook tests](../tests/test_rulebook.py) check import direction and module coverage.

| Layer | Source | Responsibility |
|---|---|---|
| Entry | [`interfaces/__init__.py`](../src/abc_harness/interfaces/__init__.py) | Interface package. `terminal/` and `web/` are the two front ends and never import each other; both use `common/`, which imports neither. Only `cli.py` sees all three. |
| Entry | [`interfaces/cli.py`](../src/abc_harness/interfaces/cli.py) | Argument parsing, runner and model selection, approval prompts, command dispatch; starts the terminal chat or the dashboard. |
| Entry | [`interfaces/common/events.py`](../src/abc_harness/interfaces/common/events.py) | What to say about a task, for any front end: the line and status for each trace event, the task summary, the chat's running cost, and estimated costs. |
| Entry | [`interfaces/common/session_loop.py`](../src/abc_harness/interfaces/common/session_loop.py) | What every chat task gets (model and effort switching, auto mode, pinned skills, limits, running cost) and the open chat session (new, resume, run a request, stop it on Ctrl-C), for any front end. |
| Entry | [`interfaces/common/papers.py`](../src/abc_harness/interfaces/common/papers.py) | The local library's papers as the researcher picks them with `@`: each one's label and title, for the terminal and the dashboard. |
| Entry | [`interfaces/common/keys.py`](../src/abc_harness/interfaces/common/keys.py) | Where to get each API key, shown by the terminal prompt and the dashboard. |
| Entry | [`interfaces/terminal/chat.py`](../src/abc_harness/interfaces/terminal/chat.py) | The terminal chat: interactive prompt, slash commands, picking a session to resume, skill selection. |
| Entry | [`interfaces/terminal/console.py`](../src/abc_harness/interfaces/terminal/console.py) | Live terminal output of a task: the event text from `common/events.py`, drawn under the status line. |
| Entry | [`interfaces/terminal/display.py`](../src/abc_harness/interfaces/terminal/display.py) | How the terminal looks: color switch, palette by line kind, the animated status line, the chat's opening coin. Knows nothing about trace events. |
| Entry | [`interfaces/terminal/key_setup.py`](../src/abc_harness/interfaces/terminal/key_setup.py) | First-run prompt for the model (when none is set) and the keys a command lacks; saves them to `.env`. |
| Entry | [`interfaces/terminal/tuning.py`](../src/abc_harness/interfaces/terminal/tuning.py) | Load and filter tuning tasks, approve plans, collect scores and trace statistics. |
| Entry | [`interfaces/web/server.py`](../src/abc_harness/interfaces/web/server.py) | `abc-harness dashboard`: the local web server on 127.0.0.1, its Host, Origin and JSON guards, the routes, the server-sent event stream, the allowlist of session files it serves, and redaction of every response. |
| Entry | [`interfaces/web/page_chat.py`](../src/abc_harness/interfaces/web/page_chat.py) | The chat session the dashboard drives: its loop on the main thread fed by a queue, the pending question or plan, Stop by SIGINT, and the output the page shows. |
| Entry | [`interfaces/web/static/`](../src/abc_harness/interfaces/web/static/) | The dashboard page: HTML, CSS, and one script per view, with no build step and nothing loaded from elsewhere. |
| Entry | [`__init__.py`](../src/abc_harness/__init__.py) | CLI entry point. |
| Agent | [`agent/loop.py`](../src/abc_harness/agent/loop.py) | The agent loop: call the model, run the requested tools, compress the context at the soft limit. |
| Agent | [`agent/session.py`](../src/abc_harness/agent/session.py) | Per-request task lifecycle, previous-task context, the session folder, `session.md`, kept replies, and which sessions can be resumed. |
| Agent | [`agent/model.py`](../src/abc_harness/agent/model.py) | Model registry, provider capabilities, effort levels, prices and Messages API client. |
| Agent | [`agent/openai_model.py`](../src/abc_harness/agent/openai_model.py) | Translate between loop messages and stateless OpenAI Responses requests. |
| Agent | [`agent/judge.py`](../src/abc_harness/agent/judge.py) | Prepare saved evidence, apply the appropriate rubric and record verdicts. |
| Agent | [`agent/context.py`](../src/abc_harness/agent/context.py) | Token estimates, the in-memory task transcript and its index, and the message that starts a new window. |
| Agent | [`agent/secrets.py`](../src/abc_harness/agent/secrets.py) | Names the home folder (`ABC_HOME`, else the checkout), reads API keys from its `.env`, writes entries into it, and redacts keys from traces. |
| Agent | [`agent/prompts/`](../src/abc_harness/agent/prompts/) | Identity, workflow, compaction instructions and both judge rubrics. The researcher's copy of `SOUL.md` or `rules.md` in the home folder's `prompts/` replaces the harness's own. |
| Tools | [`tools/__init__.py`](../src/abc_harness/tools/__init__.py) | The explicit list of tools the agent can call. |
| Tools | [`tools/base.py`](../src/abc_harness/tools/base.py) | `ToolContext` (shared task state), `ToolOutput` (a result with images), `ToolError` (refusal), `EndTask` (ends the task). |
| Tools | [`tools/describe_simulator.py`](../src/abc_harness/tools/describe_simulator.py) | Returns a simulator's capability card. |
| Tools | [`tools/search_papers.py`](../src/abc_harness/tools/search_papers.py) | Searches all venues and preprints, or only the venues the agent names (FC, AFT, ICBC can be named). |
| Tools | [`tools/save_paper.py`](../src/abc_harness/tools/save_paper.py) | Keeps a paper the agent read in the local library, optionally in a folder, after checking the library index for the same file, arXiv id, DOI, or title. |
| Tools | [`tools/read_paper.py`](../src/abc_harness/tools/read_paper.py) | Opens a paper's full text (arXiv HTML, or a PDF parsed by MinerU) into memory and returns its source, outline, and figure and table list. |
| Tools | [`tools/read_skill.py`](../src/abc_harness/tools/read_skill.py) | Discover, pin, load and hash researcher skills. |
| Tools | [`tools/view_figure.py`](../src/abc_harness/tools/view_figure.py) | Shows the model one figure (or, for a PDF, a table) as an image and records that it was viewed. |
| Tools | [`tools/read_file.py`](../src/abc_harness/tools/read_file.py) | Reads lines of a file, or lists a folder, under the roots in `tools/paths.py`, nothing else. |
| Tools | [`tools/search_files.py`](../src/abc_harness/tools/search_files.py) | Searches the same paths: matching lines as `path:line: text` for a regular expression, or file names for a glob. |
| Tools | [`tools/paths.py`](../src/abc_harness/tools/paths.py) | The readable roots on the host (`examples/`, `task/`, in a chat session `previous/<task_id>/`, and `sessions/<session folder>/<task folder>/`, a kept task of any session; simulator source is read in the playground) and the path check shared by `read_file` and `search_files`. |
| Tools | [`tools/query_experiments.py`](../src/abc_harness/tools/query_experiments.py) | Runs one `SELECT` on the experiment index, opened read-only: an authorizer refuses every other statement, and rows and time are capped. |
| Tools | [`tools/ask_researcher.py`](../src/abc_harness/tools/ask_researcher.py) | Asks the researcher a question; the wait is not active time. |
| Tools | [`tools/propose_plan.py`](../src/abc_harness/tools/propose_plan.py) | Check plan structure, simulator parameters and citations, then request a version-bound decision. |
| Tools | [`tools/run_plan.py`](../src/abc_harness/tools/run_plan.py) | Run selected missing runs or remeasure selected saved output with a named script. |
| Tools | [`tools/plan_status.py`](../src/abc_harness/tools/plan_status.py) | Inspect configuration coverage, metrics and validation for an executed plan. |
| Tools | [`tools/make_figure.py`](../src/abc_harness/tools/make_figure.py) | After `run_plan`, runs the agent's matplotlib script in the analysis environment and shows it the PNG. |
| Tools | [`tools/run_command.py`](../src/abc_harness/tools/run_command.py) | Runs a shell command in the task's playground: read, change, build and try the simulator source. |
| Execution | [`execution/task.py`](../src/abc_harness/execution/task.py) | Own plan review, source snapshots, validation, run selection, measurement and finalization. |
| Execution | [`execution/modal_runner.py`](../src/abc_harness/execution/modal_runner.py) | Modal images, transfers, the kept playground, parallelism, spend estimation and cleanup. |
| Execution | [`execution/runner.py`](../src/abc_harness/execution/runner.py) | Runner protocol, Docker builds, isolated containers and cleanup. |
| Execution | [`execution/playground.py`](../src/abc_harness/execution/playground.py) | The playground's folders, its content scan, and the all-or-nothing copy-back to the host copy. |
| Execution | [`execution/workspace.py`](../src/abc_harness/execution/workspace.py) | The temporary task workspace (original source, the host copy of the playground, source snapshots), snapshot diffs, keeping a snapshot as its changed files and rebuilding it, and the cache of files exported from images. |
| Execution | [`execution/sessions.py`](../src/abc_harness/execution/sessions.py) | A session's folder: its trace and the kind recorded at its start, where kept tasks go, `session.md` written as each request ends, its title when it ends, when the experiment index is rebuilt, and opening the folder again for a resumed chat session. |
| Execution | [`execution/record.py`](../src/abc_harness/execution/record.py) | Where a task folder's files are, and reading them back (manifest, results, plans, the task's trace events). |
| Execution | [`execution/raw_archive.py`](../src/abc_harness/execution/raw_archive.py) | Pack a kept task's `record/raw/` into `raw.tar.gz` when it ends, and read files back from it. |
| Execution | [`execution/figures.py`](../src/abc_harness/execution/figures.py) | Stage results and selected raw runs, execute figure scripts and archive images and logs. |
| Execution | [`execution/cleanup.py`](../src/abc_harness/execution/cleanup.py) | List and remove crash leftovers and kept replies of ended sessions, or a named task, session or tuning run. |
| Execution | [`execution/export.py`](../src/abc_harness/execution/export.py) | `abc-harness export`: packages the source snapshot the latest batch ran with the plan, diff, and validation result. |
| Execution | [`execution/money.py`](../src/abc_harness/execution/money.py) | Convert recorded costs to yen for display. |
| Execution | [`execution/limits.py`](../src/abc_harness/execution/limits.py) | Track active time, model calls and estimated cloud spend. |
| Execution | [`execution/trace.py`](../src/abc_harness/execution/trace.py) | Writes the session's `trace.jsonl`, passes each redacted event to an optional listener (the live terminal output), and summarises it. |
| Execution | [`execution/metrics.py`](../src/abc_harness/execution/metrics.py) | Snapshot metric scripts and measure saved raw output in the analysis environment. |
| Execution | [`execution/results.py`](../src/abc_harness/execution/results.py) | Write `runs/README.md`, and add to a crashed session's `session.md` the requests its trace has and the file lacks. |
| Execution | [`execution/experiment_index.py`](../src/abc_harness/execution/experiment_index.py) | The experiment index, `runs/.cache/index.sqlite`: its schema, and the one function that rebuilds it whole from the session folders. |
| Execution | [`execution/report.py`](../src/abc_harness/execution/report.py) | Write task artifacts and compute shared per-configuration statistics. |
| Planning | [`planning/plan.py`](../src/abc_harness/planning/plan.py) | Plan format, validation, version hash, and the text the researcher reviews. |
| Planning | [`planning/approval.py`](../src/abc_harness/planning/approval.py) | Records decisions in `approvals.jsonl` and refuses unapproved versions. |
| Literature | [`literature/__init__.py`](../src/abc_harness/literature/__init__.py) | The public names of the literature layer. |
| Literature | [`literature/library.py`](../src/abc_harness/literature/library.py) | `Literature` (the services and the Semantic Scholar key) and `Library` (one task's papers, figures, and views in `literature.json`; the quote check). |
| Literature | [`literature/openalex.py`](../src/abc_harness/literature/openalex.py) | OpenAlex search: request URL and response parsing. |
| Literature | [`literature/semantic_scholar.py`](../src/abc_harness/literature/semantic_scholar.py) | Semantic Scholar search: request URL and response parsing. |
| Literature | [`literature/pdf.py`](../src/abc_harness/literature/pdf.py) | Turns MinerU's output for a PDF into the same text lines and figure list, with tables as viewable figures; the parser image name and timeout. |
| Literature | [`literature/fulltext.py`](../src/abc_harness/literature/fulltext.py) | Turns arXiv's HTML rendering of a paper into text lines, Markdown tables, an outline, and a figure list. |
| Literature | [`literature/figures.py`](../src/abc_harness/literature/figures.py) | The `Figure` record, and an image's format, size, and token cost read from its header. |
| Literature | [`literature/papers.py`](../src/abc_harness/literature/papers.py) | The `Paper` record, paper IDs, and the text normalisation used to match quotes. |
| Literature | [`literature/http.py`](../src/abc_harness/literature/http.py) | HTTP requests with per-host pauses and retries that fit the task's remaining time. |
| Simulators | [`simulators/__init__.py`](../src/abc_harness/simulators/__init__.py) | Load simulator descriptors and capability cards, locate entrypoints and check parameters. |

## Execution environment

The host owns credentials, literature requests, plan decisions and evidence. Each
simulator descriptor names the image, source location and capability card. Its
entrypoint applies parameters and a seed to a per-run source copy. The same
entrypoint supplies parameter checks before agent plan review. See the
[SimBlock](../docker/simblock/abc_run.py) and [BlockSim](../docker/blocksim/abc_run.py) implementations.

The task resolves the playground image and the simulator's run image once and records
their IDs. The agent reads, edits and trials simulator source in its
[playground](project-spec.md#playground) (including [`abc-try`](../docker/playground/try.py)),
and `execution/playground.py` brings changed source and metric files back to the host
copy atomically. At `propose_plan` the harness saves the simulator's source snapshot
and puts its hash in the plan; each batch verifies that hash and copies the snapshot
into each run. An approved validation script reads raw run folders under
`/data/<run_id>/` and `/data/metrics.json` in the analysis environment; exit zero
passes and a failed check blocks the batch. A new source snapshot needs new validation
runs, while a changed metric script can remeasure saved validation output first.

Each run's metric script reads raw output at `/data` and writes `/out/metrics.json`.
Remeasurement selects saved outputs by plan, configuration and seed. The trace
records measurements and script versions. Figures receive results and only the
raw runs requested. See the [plot helpers](../docker/analysis/abcplot.py).

Modal builds from the repository Dockerfiles in the researcher's account.
Simulation runs execute in parallel up to the runner limit, returning only `out/` and
the rewritten source files; a run's sandbox lives for its timeout plus time to move
its files. On Modal a task reuses one playground sandbox, closed
during human waits and reopened from the host copy (losing `/work/scratch`); Docker
runs each playground command in a fresh container with `/work/scratch` persisted on
the host. Playground commands start in `/work/scratch`. Both runners record each command
with its cut output in the trace, block network access,
and tag resources by task for cleanup.
PDF parsing ([Dockerfile](../docker/mineru/Dockerfile)) has a separate timeout and a cache keyed by image and PDF digest.
Files the harness exports from an image (each simulator's original source, its revision, and the image's
versions file) go through a cache under `runs/.cache/export/`, keyed by image ID and path and shared by
every task, so only the first task on an image pays for the export sandboxes. Each entry keeps its tree
hash; an entry that no longer matches is exported again, so a changed cache never becomes a plan's original.
See [limits](project-spec.md#limits) and the [verified image inventory](image-versions.md).

## Context and evidence

The loop estimates input size before each model call. At the soft limit a
tool-free model call summarizes the window and counts against the call budget.
The next window draws plan versions, decisions and run results from task records.
The task transcript is held in memory and served to the agent as `task/history.md`;
full tool results remain there when the window shows a truncated result.
The summary keeps the facts the agent established (source locations, formulas, chosen
design), so the agent looks up a specific passage instead of rereading the transcript.
While adding to the transcript, the harness adds one line per entry to
`task/history-index.md`: the entry's line range, its context window, and for a tool result
the tool, one key argument (a path, the start of a command, a paper ID or a plan
version), its length and whether it failed. The agent reads the index first, then only
the lines it needs. The harness writes the index; no model call is involved. Neither is written to disk:
the trace records the same model and tool calls.

Each chat request has its own approval and limits. The session supplies earlier
task context and read-only access to those tasks. A task lives in memory until
its first approval, when the harness creates its folder in the session folder;
a task that started no approved run leaves its answer in `session.md` and its
events in the session's trace ([what is kept](project-spec.md#what-each-task-saves)). Nothing from other
sessions enters the prompt: the agent looks earlier experiments up in the
[experiment index](glossary.md#evidence) with `query_experiments` and reads a kept task's folder
under `sessions/`. The index is rebuilt whole from the session folders and holds no evidence. The judge reads the saved
answer and evidence. Tuning questions also supply reference points, reading-tool
results and the number of proposed plans. See [what a task folder holds](#what-a-task-folder-holds).

## Dashboard

`abc-harness dashboard` serves a local web page that does what `chat` does,
next to the terminal; [dashboard.md](dashboard.md) gives the decisions behind
it. It listens on `127.0.0.1` only (port 8765, else the next free of 9), with
no accounts, and opens the browser.

```
browser ──HTTP/SSE── server threads ──queues── main thread: chat session loop ── agent, runner
```

- **One loop, two entry points.** `PageChat` (`interfaces/web/page_chat.py`) runs
  the chat session loop on the main thread with `SessionLoop` and builds each
  task with `ChatSetup` (`interfaces/common/session_loop.py`), as the terminal chat
  does. It reads requests from a queue the server fills. Server threads only
  queue work and read state; they never call the agent. One request runs at a
  time; new and resume are refused while it runs. A session open in another
  process cannot be resumed (`active.pid`).
- **Questions and approvals.** The `ask` and `review` callbacks publish a
  pending prompt (a question, or the rendered plan with its diff) and block
  until `POST /api/answer` delivers the answer: approve, revise (with a
  comment), or reject. The approval records `researcher`, as in the terminal.
  The active-runtime clock stops while it waits, and a reload shows the
  prompt again.
- **Stop.** Stop sends `SIGINT` to the process, the path Ctrl-C takes: the
  task stops, its containers are removed and its report is written. A Stop
  that arrives after the task ended does nothing; Ctrl-C in the dashboard's
  terminal with no task running quits.
- **Output.** Each trace event goes through a `Console`, as in the terminal;
  its lines, its status line and the loop's own lines go to the page as
  server-sent events, the last 2000 kept for a page that connects later; the
  agent's final reply comes with kind `answer`, and the page renders it as
  Markdown, as it does `session.md`. A
  mark starts each opened session's output, and a resumed session shows its
  earlier requests from `session.md` first. The status line carries what the
  running task has used of its limits.
- **The page.** The sessions in `runs/` on the left: picking one resumes it,
  or opens its `session.md` to read when it cannot be resumed. The chat in
  the middle, with model, effort and auto mode in the request box and a ring
  per limit above it. The open session's file tree on the right: every file
  is listed, and only those on the allowlist open. A button at each end of
  the top bar hides or shows the column on its side, drawn pressed while the
  column shows: a panel icon for the sessions, an arrow for the files (left
  to show, right to hide). The browser remembers which; on a narrower window
  a column is a drawer instead.
- **Manage.** One view with four tabs. *Settings* saves auto mode, developer
  mode, the default model and its effort (`ABC_HARNESS_AUTO`, `_DEV`,
  `_MODEL`, `_EFFORT`) to the same `.env` the CLI uses, and switches the open
  chat to them. *API keys* saves a provider key or the Modal token through
  `save_env_values`, all or nothing (a value with whitespace saves nothing),
  then reads `.env` again: the next task uses the key and redaction covers it
  at once. *Prompts* edits the researcher's copy of `SOUL.md` and `rules.md`
  in the home folder's `prompts/`, which replaces the harness's own for the next task
  (the manifest names it in `custom_prompts`), or deletes it. *Skills*
  creates, edits and deletes `skills/<name>/SKILL.md`, each checked as the
  loader checks it before it is written. The dashboard starts without the
  model's key or the Modal token and makes the model and the runner when they
  are there.

| Method and path | Does |
|---|---|
| `GET /`, `/static/<file>` | the page: `index.html`, `style.css`, `app.js`, `markdown.js`, and one script per view |
| `GET /api/state` | the session and its tasks, whether a task runs, the pending prompt, the status line, auto mode, model and effort, limits and what the running task has used of them, spend, missing keys |
| `GET /api/events` | server-sent events: output lines, a session opened, status line, pending prompt, state changed |
| `POST /api/request`, `/api/answer`, `/api/stop` | `{text}`; `{id, answer}` or `{id, decision, comment}`; `{}` |
| `POST /api/session`, `/api/settings` | `{action: "new"}` or `{action: "resume", folder}`; `{auto}`, `{developer}`, `{model}`, `{effort}` |
| `GET /api/sessions`, `/api/sessions/<folder>` | the sessions in `runs/`; one session's files on the allowlist, each kept task's run statistics, and its file tree (every file's path, and whether it opens) |
| `GET /api/sessions/<folder>/<file>`, `/api/summary/<folder>/<task>` | one file on the allowlist; a kept task's run statistics |
| `GET /api/papers` | the local library's papers for the request box's `@` menu: each one's label (the library folder's name and the path inside it) and title |
| `GET /api/keys`, `POST /api/keys` | per provider key and Modal token: set or not set, and the default model; `{values: {NAME: value}, default_model}` |
| `GET /api/defaults`, `POST /api/defaults` | auto mode, developer mode, model and effort in `.env`, and each model's efforts; `{auto, developer, model, effort}`, all four or nothing |
| `GET /api/prompts`, `POST /api/prompts` | `SOUL.md` and `rules.md` as the next task gets them, and whether each is the researcher's copy; `{name, text}` or `{name, reset: true}` |
| `GET /api/skills`, `POST /api/skills` | every skill's `SKILL.md`, why one cannot be used, and the template; `{name, action: "create" \| "save" \| "delete", text}` |

Guards, in `interfaces/web/server.py`:

- A request whose `Host` is not `127.0.0.1:<port>` or `localhost:<port>` is
  refused, which stops DNS rebinding. A `POST` whose `Origin`, when present, is
  not the dashboard's own, or without `Content-Type: application/json`, is
  refused, so a page on another site cannot send a cross-site request to
  approve a plan or spend cloud money (hard rule 3). There is no token.
- Only an allowlist of session files is served (`session.md`, a kept task's
  `report.md`, `figures/*.png|svg|py`, and JSON, Markdown, TOML and diff files
  under `record/`), each path resolved and checked to stay in its session
  folder: never `.env`, the trace, raw output, `runs/.cache/` or `tuning/`.
- Every response passes through the secrets' `redact`; no response holds a key
  or any part of one, and the server logs no request. The page allows only its
  own scripts and styles; a served file comes with a sandbox policy, so an SVG
  opened by itself runs no script.

## What a task folder holds

A kept task's folder is `runs/<session folder>/<NN>-<plan title>/`
([layout](project-spec.md#what-each-task-saves)). Start with its `report.md`. Match a
configuration and seed to its entry in `record/results.json`, its raw files and the
archived metric script named in the entry. To reproduce the measurement, unpack the
run's folder from `record/raw.tar.gz` (`tar -xzf raw.tar.gz raw/<run_id>`), then run
that script in the analysis environment with that folder mounted read-only at `/data`
and an empty writable directory at `/out`. Compare `/out/metrics.json` with that run's
recorded values.

| Path | Contents |
|---|---|
| `report.md` | the readable report: plans, per-run results, metrics, figures, citations, and the agent's final answer under "Agent summary", which the judge reads |
| `figures/` | each figure the agent drew: PNG, optional SVG, the script that drew it, its output, and `index.json` with the captions |
| `record/plans/` | every plan version proposed, as its canonical JSON named by version hash; a run-mode task also keeps the plan file as written |
| `record/approvals.jsonl` | every decision, bound to a plan version |
| `record/results.json` | per-run status, metrics and raw file paths, and the latest validation verdict with its runs |
| `record/raw.tar.gz` | the simulator's own output, `raw/<run_id>/`: `stdout.txt`, `blockList.txt`, `static.json` from SimBlock; `result.xlsx` and one CSV per sheet from BlockSim. Plain files in `record/raw/` while the task runs |
| `record/code/` | metric and validation scripts by content hash; `snapshot-<hash>.diff` and `snapshot-<hash>.tar.gz`, each approved snapshot's diff against the original source and its changed files; `runs.diff`, every run's parameter and seed edits |
| `record/manifest.json` | simulator commit, image IDs with each image's versions (Python and system packages), command, limits, PDF parses, skills, and task status |
| `record/literature.json` | (agent tasks) searches, found and opened papers, figure lists, viewed figures, and the source of each full text |
| `record/judge.jsonl` | tuning judgments: score, reason, faulted sentences, judge model, prompt hash, tokens, and estimated cost |

The trace is the session's: `<session folder>/trace.jsonl`, opened by `session_started` with the session's kind, each task event naming its task.
The transcript, playground logs and paper texts are held in memory. The source the
containers need as files is the task workspace, `runs/.cache/tmp/<task_id>/` (under
`runs/` because Docker mounts only shared folders), removed when the task ends:
`original/` (the simulator source from the run image), `playground/` (the host copy of
the playground's `src/` and `analysis/`), `scratch/` (the Docker playground's builds and
trials), `snapshots/` (each plan version's source snapshot, which its runs use), and
`runs/` (each simulation run's source copy). `export` rebuilds a snapshot from
`record/code/` ([how](project-spec.md#code-changes)).
