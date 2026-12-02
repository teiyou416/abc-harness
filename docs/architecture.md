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
| Entry | [`interfaces/__init__.py`](../src/abc_harness/interfaces/__init__.py) | Interface package. |
| Entry | [`interfaces/cli.py`](../src/abc_harness/interfaces/cli.py) | Argument parsing, runner and model selection, approval prompts, command dispatch. |
| Entry | [`interfaces/chat.py`](../src/abc_harness/interfaces/chat.py) | Interactive prompt, slash commands, skill selection and interrupts. |
| Entry | [`interfaces/tuning.py`](../src/abc_harness/interfaces/tuning.py) | Load and filter tuning tasks, approve plans, collect scores and trace statistics. |
| Entry | [`interfaces/console.py`](../src/abc_harness/interfaces/console.py) | What to say about each trace event, task summary and estimated costs. |
| Entry | [`interfaces/key_setup.py`](../src/abc_harness/interfaces/key_setup.py) | First-run prompt for the keys a command lacks; saves them to `.env`. |
| Entry | [`interfaces/terminal.py`](../src/abc_harness/interfaces/terminal.py) | How the terminal looks: color switch, palette by line kind, the animated status line, the chat's opening coin. Knows nothing about trace events. |
| Entry | [`__init__.py`](../src/abc_harness/__init__.py) | CLI entry point. |
| Agent | [`agent/loop.py`](../src/abc_harness/agent/loop.py) | The agent loop: call the model, run the requested tools, compress the context at the soft limit. |
| Agent | [`agent/session.py`](../src/abc_harness/agent/session.py) | Per-request task lifecycle, previous-task context and chat reply storage. |
| Agent | [`agent/model.py`](../src/abc_harness/agent/model.py) | Model registry, provider capabilities, effort levels, prices and Messages API client. |
| Agent | [`agent/openai_model.py`](../src/abc_harness/agent/openai_model.py) | Translate between loop messages and stateless OpenAI Responses requests. |
| Agent | [`agent/judge.py`](../src/abc_harness/agent/judge.py) | Prepare saved evidence, apply the appropriate rubric and record verdicts. |
| Agent | [`agent/context.py`](../src/abc_harness/agent/context.py) | Token estimates, `history.md` and its index, and the message that starts a new window. |
| Agent | [`agent/secrets.py`](../src/abc_harness/agent/secrets.py) | Reads API keys from `.env` (here, else `~/.abc/.env`), writes entries into it, and redacts keys from traces. |
| Agent | [`agent/prompts/`](../src/abc_harness/agent/prompts/) | Identity, workflow, compaction instructions and both judge rubrics. |
| Tools | [`tools/__init__.py`](../src/abc_harness/tools/__init__.py) | The explicit list of tools the agent can call. |
| Tools | [`tools/base.py`](../src/abc_harness/tools/base.py) | `ToolContext` (shared task state), `ToolOutput` (a result with images), `ToolError` (refusal), `EndTask` (ends the task). |
| Tools | [`tools/describe_simulator.py`](../src/abc_harness/tools/describe_simulator.py) | Returns a simulator's capability card. |
| Tools | [`tools/search_papers.py`](../src/abc_harness/tools/search_papers.py) | Searches all venues and preprints, or only the venues the agent names (FC, AFT, ICBC can be named). |
| Tools | [`tools/save_paper.py`](../src/abc_harness/tools/save_paper.py) | Keeps a paper the agent read in the local library, optionally in a folder, after checking the library index for the same file, arXiv id, DOI, or title. |
| Tools | [`tools/read_paper.py`](../src/abc_harness/tools/read_paper.py) | Opens a paper's full text (arXiv HTML, or a PDF parsed by MinerU) in `papers/` and returns its source, outline, and figure and table list. |
| Tools | [`tools/read_skill.py`](../src/abc_harness/tools/read_skill.py) | Discover, pin, load and hash researcher skills. |
| Tools | [`tools/view_figure.py`](../src/abc_harness/tools/view_figure.py) | Shows the model one figure (or, for a PDF, a table) as an image and records that it was viewed. |
| Tools | [`tools/read_file.py`](../src/abc_harness/tools/read_file.py) | Reads lines of a file, or lists a folder, under the roots in `tools/paths.py`, nothing else. |
| Tools | [`tools/search_files.py`](../src/abc_harness/tools/search_files.py) | Searches the same paths: matching lines as `path:line: text` for a regular expression, or file names for a glob. |
| Tools | [`tools/paths.py`](../src/abc_harness/tools/paths.py) | The readable roots on the host (`examples/`, `task/`, and in a chat session `previous/<task_id>/`; simulator source is read in the playground) and the path check shared by `read_file` and `search_files`. |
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
| Execution | [`execution/workspace.py`](../src/abc_harness/execution/workspace.py) | Original source, the host copy of the playground, source snapshots and their diffs, and the cache of files exported from images. |
| Execution | [`execution/raw_archive.py`](../src/abc_harness/execution/raw_archive.py) | Pack a kept task's `raw/` into `raw.tar.gz` when it ends, and read files back from it. |
| Execution | [`execution/figures.py`](../src/abc_harness/execution/figures.py) | Stage results and selected raw runs, execute figure scripts and archive images and logs. |
| Execution | [`execution/cleanup.py`](../src/abc_harness/execution/cleanup.py) | List and remove what is not kept (working files, tasks that ran no plan, crash leftovers), or a named task or tuning run. |
| Execution | [`execution/export.py`](../src/abc_harness/execution/export.py) | `abc-harness export`: packages the source snapshot the latest batch ran with the plan, diff, and validation result. |
| Execution | [`execution/money.py`](../src/abc_harness/execution/money.py) | Convert recorded costs to yen for display. |
| Execution | [`execution/limits.py`](../src/abc_harness/execution/limits.py) | Track active time, model calls and estimated cloud spend. |
| Execution | [`execution/trace.py`](../src/abc_harness/execution/trace.py) | Writes `trace.jsonl`, passes each redacted event to an optional listener (the live terminal output), and summarises it. |
| Execution | [`execution/metrics.py`](../src/abc_harness/execution/metrics.py) | Snapshot metric scripts and measure saved raw output in the analysis environment. |
| Execution | [`execution/results.py`](../src/abc_harness/execution/results.py) | Publish readable task copies and rebuild the results index. |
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
the host. Playground commands start in `/work/scratch`. Both runners archive command
logs under `sandbox/`, block network access,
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
Full text tool results remain in `history.md` when the window shows a truncated result.
The summary keeps the facts the agent established (source locations, formulas, chosen
design), so the agent looks up a specific passage instead of rereading the transcript.
While writing `history.md`, the harness appends one line per entry to
`history-index.md`: the entry's line range, its context window, and for a tool result
the tool, one key argument (a path, the start of a command, a paper ID or a plan
version), its length and whether it failed. The agent reads the index first, then only
the lines it needs. The harness writes the index; no model call is involved.

Each chat request has its own approval and limits. The session supplies earlier
task context and read-only access to those tasks. A task that started no
approved run moves under its session when it ends and is removed when the
session ends; a kept task loses only its working files
([what is kept](project-spec.md#what-each-task-saves)). The judge reads the saved
answer and evidence. Tuning questions also supply reference points, reading-tool
results and the number of proposed plans. See [what a task directory holds](#what-a-task-directory-holds).

## What a task directory holds

Start with `runs/<task_id>/report.md`. Match a configuration and seed to its entry
in `results.json`, its raw files and the archived metric script named in the entry.
To reproduce the measurement, unpack the run's folder from `raw.tar.gz`
(`tar -xzf raw.tar.gz raw/<run_id>`), then run that script in the analysis environment
with that folder mounted read-only at `/data` and an empty writable directory at `/out`.
Compare `/out/metrics.json` with that run's recorded values.

| Path | Contents |
|---|---|
| `plan.toml`, `plan.json` | the plan file as written (run mode), and the most recently executed plan's canonical form, whose SHA-256 is the plan version |
| `plans/` | every plan version proposed in the task |
| `approvals.jsonl` | every decision, bound to a plan version |
| `trace.jsonl` | every event, with active and waiting time and the stop reason |
| `history.md` | (agent tasks) every message of every context window, with full tool results |
| `history-index.md` | (agent tasks) one line per entry of `history.md`: line range, context window, tool, key argument, length, error |
| `figures/` | (agent tasks) each figure the agent drew: PNG, optional SVG, the script that drew it, its output, and `index.json` with the captions; the report shows them |
| `literature.json`, `papers/` | (agent tasks) searches, found and opened library papers, full texts, PDFs and their parser output, viewed figures |
| `manifest.json` | simulator commit, image ID, command, limits, PDF parses, and task status; `images` names each image the task ran and its versions file |
| `images/<name>.txt` | what each image the task ran holds: Python and system packages, simulator commit |
| `results.json`, `report.md` | per-run status and metrics, and the readable report |
| `answer.md` | the agent's final answer on its own (also in `report.md` under "Agent summary"); the judge reads it |
| `raw/<run_id>/`, `raw.tar.gz` | the simulator's own output: `stdout.txt`, `blockList.txt`, `static.json` from SimBlock; `result.xlsx` and one CSV per sheet from BlockSim. Once a kept task ends, the whole `raw/` folder is packed into `raw.tar.gz` |
| `changes/<run_id>.diff`, `changes/code-*.diff` | the parameter and seed edits applied to each run's source, and the diff of each source snapshot that ran (older tasks: `edits*.diff`) |
| `analysis/` | archived metric and validation scripts identified by content hash |
| `validation.json` | latest recorded validation verdict and runs when a validation check was performed |
| `judge.jsonl` | on-demand or tuning judgments: score, reason, faulted sentences, judge model, prompt hash, tokens, and estimated cost |
| `sandbox/` | every playground command and its output |
| `workspace/` | `original/` (the simulator source copied from the run image, never changed), `playground/` (the host copy of the playground's `src/` and `analysis/`) and `scratch/` (the Docker playground's builds and trials), both removed when the task ends, `snapshots/` (each plan version's source snapshot, which its runs and `export` use), and `runs/` (each simulation run's source copy, removed after its output is saved) |
