# Glossary

The words ABC Harness uses for research tasks, experiments, and evidence. Use
these terms in code, docs, prompts, and reports, and avoid the alternatives
listed under each.

## Tasks and experiments

**Task**:
One researcher request, however small, with one task ID, one trace, and one set of limits. A request the agent answers without any tool, or with a paper alone, is a task too. A task lives in memory until its first approval; only a task that starts an approved run is kept, in a task folder.
_Avoid_: job, session, run (a run is a simulation run), conversation

**Plan version**:
One immutable revision of a plan, identified by its content hash. An approval applies to exactly one plan version.
_Avoid_: plan draft, plan revision number

**Skill**:
The researcher's own instruction file, `skills/<name>/SKILL.md` in the home folder, with a description saying when it applies. The agent reads it with `read_skill` when a request matches, or gets it whole when the researcher pins it. It guides the agent and never overrides the harness's rules.
_Avoid_: plugin, prompt template, rule (rules.md is the harness's own)

**Tuning run**:
One unattended pass over the fixed tuning tasks (`abc-harness tune`) to measure the harness before and after a change: the tuning script approves each proposed plan, a judge scores each answer, and the trace gives the efficiency numbers. Recorded in [tuning](test/tuning.md).
_Avoid_: benchmark (a comparison of models, which this is not), eval

**Auto mode**:
The researcher's choice to have every plan approved without a review: `ask --auto`, `chat --auto`, or `/auto on` in chat, or `ABC_HARNESS_AUTO=1` in `.env` for every `ask`, `chat` and dashboard. The plan is still shown and the agent's questions still reach the researcher; the approval record and the report name auto mode as the approver.
_Avoid_: unattended mode (that is a tuning run), yolo

**Developer mode**:
The researcher's choice to also see what only someone working on the harness needs: each task's ID when it starts and its run statistics (time, model calls and tokens, tools, estimated cost) when it ends. `--dev` on `run`, `ask`, `chat` or `dashboard`, `ABC_HARNESS_DEV=1` in `.env`, `/dev on` in chat, or Dev on the dashboard. Off, a task ends with where its report is, and its status if it did not finish. It changes only what is shown; every record is written either way.
_Avoid_: debug mode, verbose

**Metric script**:
The agent's `analysis/metrics.py`, which computes the plan's metrics from one run's raw output. Every metric value records the script's SHA-256.
_Avoid_: analysis code, metric parser

**Simulator entrypoint**:
`/opt/abc-harness/run` in a simulator image: it applies `params.json` to the source, runs the simulator, and leaves the outputs to keep in `out/`.
_Avoid_: wrapper, launcher

**Simulation run**:
One simulator invocation for one configuration and one seed. A task usually contains many simulation runs.
_Avoid_: experiment, trial, job

**Chat session**:
Everything from starting `abc-harness chat` until leaving it (or `/new`), and what is added when it is resumed later (`chat --resume`, `/resume`). Each request in it runs as its own task; the next task learns about the earlier ones from the session summary. Its kept tasks are saved together in one session folder.
_Avoid_: conversation, thread, conversation task

**Dashboard**:
The local web page `abc-harness dashboard` serves on 127.0.0.1, next to the terminal: it does what `chat` does, reads the sessions in `runs/`, and saves keys to `.env` ([how it works](architecture.md#dashboard)). One researcher on one machine; no accounts.
_Avoid_: web UI, GUI, frontend, console (Console is the terminal's live output)

**Session summary**:
The block at the start of each later task in a chat session, written by the harness from the earlier tasks' records: their requests, plans, results, figures and answers. The earlier tasks are readable under `previous/<task_id>/`: a kept task from its folder, a chat reply from memory. In a resumed chat session the requests from before come from `session.md`, and a chat reply among them has its question and answer in the summary and no files.
_Avoid_: chat history, memory

**Chat reply**:
A task in a chat session that ended without starting an approved run. It stays in memory, readable during the session; afterwards only its answer in `session.md` and its events in the session's trace remain, unless its record is kept with `--keep-replies` or `/keep` ([retention](project-spec.md#what-each-task-saves)).
_Avoid_: chat task, small talk

**Context window**:
The messages the model sees in one call of a task. When the next call would pass the soft limit, the harness starts a new context window from the request, the task state, the compaction summary and the latest tool results.
_Avoid_: conversation, context (alone)

**Task transcript**:
Every message of every context window of one task, verbatim, with full tool results, held in memory and served to the agent as `task/history.md`. `task/history-index.md`, written by the harness, gives each entry's line range, so the agent finds an earlier passage there and reads only those lines. It is not saved; the trace records the same calls.
_Avoid_: conversation history, chat log, memory

**Compaction summary**:
The model's own summary of a context window that filled up (`prompts/compact.md`): what it understood, the facts it established, what it tried, and what is open. It never states measurements, plan versions or decisions.
_Avoid_: memory, digest

**Task state**:
The block the harness writes from its records at the start of a new context window: plan versions, decisions, clarifications, papers, results, figures and limits. Trust it over the compaction summary.
_Avoid_: progress summary, memory

**Task workspace**:
`runs/.cache/tmp/<task_id>/`, the host side of a task's code while it runs: the original source, the copy of the playground's source and metric script, and the source snapshots. Working state, removed when the task ends; a kept task keeps each snapshot's diff and changed files in `record/code/`.
_Avoid_: sandbox, scratch directory

**Execution image**:
A prebuilt Docker image the agent's work runs in: a run image per simulator, holding that simulator at a pinned commit with its toolchain and the analysis environment, or the playground image, holding every simulator with the same toolchains and analysis environment.
_Avoid_: container, environment

**Runner**:
The harness component that executes simulations, playground commands, PDF parses, metric and validation scripts, and figures in Docker or Modal.
_Avoid_: executor, launcher

**Playground**:
The task's sandbox from the playground image, where the agent reads, changes, builds and tries the simulator source with `run_command`, before and after approval. Nothing run there counts as a result.
_Avoid_: sandbox exec, shell, terminal

**Test double**:
A fake model, runner, simulator, or HTTP response used in tests. Results from a test double are labelled as such.
_Avoid_: mock (for these project-level fakes)

**Code change**:
The source snapshot in a plan version, which the harness copies from the playground at `propose_plan`, with its diff against the original source and the agent's description of its purpose. Approval covers this exact snapshot, and runs use it.
_Avoid_: permitted edit, patch, allowed file

**Metric**:
A quantity a plan measures in every run, given as a name and a definition the researcher approves. The agent's metric script computes it from the run's raw output; capability cards list common ones.
_Avoid_: built-in metric, custom metric (every metric is defined by its plan since M7)

**Validation check**:
The plan's test of agent-written code: validation runs of the edited source and a check script, part of the plan, that reads their raw output and metrics and exits 0 to pass. Optional: the agent proposes one by default for new behaviour a known result can check. The harness runs it before any configuration on that source; if it fails, no configuration runs until the fixed code passes. Edited source without one is labelled not validated.
_Avoid_: unit test, sanity check, acceptance test

**Edited source**:
A plan version's source snapshot, which that version's runs use. A configuration runs either the edited source or the original source.
_Avoid_: modified simulator, fork, patched source

**Result figure**:
A figure the agent draws from the task's own results with `make_figure`, kept with the script that drew it. Not to be confused with a figure in a paper, which the agent views.
_Avoid_: plot, chart, graph

**Analysis environment**:
The Python environment in every execution image that runs metric, validation and figure scripts, with read-only inputs and no network.
_Avoid_: plot image, plotting container, matplotlib sandbox

## Evidence

**Judgment**:
A model's score of whether a finished task's final answer is supported by its results, generated during tuning and recorded in `judge.jsonl`. Tuning questions are scored against their reference points and sources. It is advice labelled as model-assessed, never evidence, and never changes the task.
_Avoid_: evaluation, grade, review (a review is the researcher's decision on a plan)

**Home folder**:
The one folder holding everything the researcher keeps: `.env`, `prompts/`, `skills/`, `papers/` and `runs/`. It is `~/.abc` (or `ABC_HOME`), for an installed harness and a developer's checkout alike; which folder a command runs from does not matter. It is never inside the code: an installed harness's code is `~/.abc/app`.
_Avoid_: working directory, data dir, workspace (that is a task's temporary folder)

**Session folder**:
`runs/<date>-<time>-<title>/`, one per session (a chat session, one `ask`, or one `run`): `session.md` with every request and its full answer, the session's `trace.jsonl`, and a task folder for each kept task. `runs/README.md` lists every session folder ([layout](project-spec.md#what-each-task-saves)).
_Avoid_: results folder, output folder

**Experiment index**:
`runs/.cache/index.sqlite`, a SQLite index of what the sessions ran: one row per session, per request, and per simulation run of a kept task, with parameters and metrics as JSON. The harness rebuilds it whole from the session folders, so deleting it loses nothing; it holds no evidence, only where the evidence is. The agent reads it with `query_experiments` and opens a kept task of any session under `sessions/<session folder>/<task folder>/`. Tuning runs are not in it and cannot read it.
_Avoid_: memory, database (alone), results database, history

**Task folder**:
`<session folder>/<NN>-<plan title>/`, a kept task: `report.md` and `figures/` for reading, `record/` for the evidence the report links to. A measurement's source is always its `record/`; the task's events are in the session's trace.
_Avoid_: artifact directory, run directory (a run is a simulation run)

**Found paper**:
A paper that a literature search returned during the task. Found papers and library papers the agent opened are the only ones that can be cited.
_Avoid_: source, reference

**Local library**:
The researcher's folder of PDFs (`papers/` in the home folder unless `--library` names another). The agent sees every PDF in it listed by file name, and the harness parses one only when the agent opens it; the researcher points the agent at a paper by naming it in the request. A library paper the agent opened can be cited like a found paper. When the researcher asks, or a paper supports an approved plan, the agent can keep a paper it read in the library with `save_paper`, named by its title; the library's `index.json` records its arXiv id and DOI and prevents keeping it twice.
_Avoid_: paper folder, thesis folder, supplied paper

**PDF parser image**:
The container image that turns one PDF into text, formulas, tables, and cropped figure images, without network. Its parse time does not count toward the task's time limit.
_Avoid_: MinerU container, OCR service

**Machine-recognized text**:
A full text the PDF parser produced. It may differ from the paper in places, notably table numbers, so values from its tables are cited as figure readings.
_Avoid_: OCR text, extracted text

**Citation**:
An entry in a plan that ties one found or library paper to the parameter, assumption, or metric it supports. Every citation rests on either a quote or a figure reading.
_Avoid_: reference, source

**Quote**:
A passage copied verbatim from a found or library paper's abstract or saved full text. The harness confirms it appears there, and flags one taken from a table of machine-recognized text.
_Avoid_: excerpt, snippet, evidence text

**Figure reading**:
A value the model reads off a figure it viewed during the task (or a table image, for machine-recognized text), stated with its uncertainty. It is approximate and cannot be checked against text.
_Avoid_: figure value, extracted data, digitized value
