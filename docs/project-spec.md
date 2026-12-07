# ABC Harness

ABC Harness turns a researcher's question into a reproducible blockchain simulation. From a local CLI, the researcher describes an idea, reviews the proposed experiment, and approves it. The agent then runs the experiment and returns a report linked to the underlying data.

The first release supports idea-driven experiments with [SimBlock](https://github.com/dsg-titech/simblock) and the Bitcoin model of [BlockSim](https://github.com/maher243/BlockSim). [architecture.md](architecture.md) describes the system as built. [AGENTS.md](../AGENTS.md) defines the rules for changing this repository, and the [development plan](development-plan.md) defines the milestone order.

Terms such as task, plan version, simulation run, and citation are defined in the [glossary](glossary.md).

## What a researcher can do

1. **Describe an experiment.** Enter a question in natural language. The agent identifies the comparison, the variable to change, and the metric to measure. It asks for clarification when a missing detail would change the meaning of the result.
2. **Review the evidence.** When the plan needs a reference, the agent searches academic indexes and preprints, limited to named venues when that fits the question. The plan links each cited paper to the assumption, parameter, or metric it supports.
3. **Approve a plan.** The plan names the simulator, explains why it fits, and lists the baseline, parameters, repetitions, seeds, metrics, any code change as an exact diff, and, when the agent proposes one, a validation check for new code. The researcher can approve, request changes, or reject it through the CLI.
4. **Inspect the result.** The agent executes the approved plan, checks which simulation runs completed, and reports measurements with links to the raw output. When a simulator cannot represent an assumption, the agent explains the limitation before execution. On request, the researcher can export the modified simulator source.

## MVP boundaries

One local CLI and one agent loop support SimBlock and the Bitcoin model of BlockSim.
The researcher chooses the model and runner. The [model registry](../src/abc_harness/agent/model.py)
defines providers, credentials, capabilities and supported effort levels. Apple silicon macOS
is the verified host. Runs use Modal by default or local Docker.

The harness enforces version-bound approval, runs of exactly the approved source snapshot and per-task limits.
Waiting for a researcher and PDF parsing are timed separately. Model calls, including
compaction and retries' elapsed time, must fit within the remaining active time.
Preserve partial results on a stop. The MVP excludes sub-agents, custom tools,
additional simulators, automatic retries of failed simulations and memory
across chat sessions: the [experiment index](#what-each-task-saves) and `chat --resume` are lookups of saved records, not memory the agent carries.
A local web page next to the chat, the dashboard, is beyond the MVP ([M9](development-plan.md#m9-dashboard), [how it works](architecture.md#dashboard)).

## Limits

Defaults are relative to the package root in [the module map](architecture.md#module-map).

| Limit | Value | Set in |
|---|---|---|
| Executed plan versions per task | 4 | `execution/task.py` |
| Active runtime per task (waiting for the researcher and parsing PDFs excluded) | 2 hours; `--time-limit-seconds` changes it | `execution/limits.py` |
| LLM calls per task, summary calls included | 500; `--llm-call-limit` changes it | `execution/limits.py` |
| Output per model reply, thinking included | 65,536 tokens | `agent/model.py`, `agent/context.py` |
| Soft context limit: compress before an input this large | 200,000 tokens | `agent/context.py` |
| Hard context limit: input plus one full reply | 272,000 tokens | `agent/context.py` |
| Reply of the summary call, thinking included | 32,768 tokens | `agent/context.py` |
| Summary length | 2,500 words | `agent/prompts/compact.md` |
| One tool result in the context window | 8,192 tokens | `agent/context.py` |
| Simulation run and playground container | 2 CPUs, 4 GB of memory; each run's timeout is set by its plan | `execution/runner.py` |
| Metric and validation scripts | 120 and 300 seconds respectively | `execution/metrics.py` |
| Playground command timeout | 120 seconds by default, up to 600 | `tools/run_command.py` |
| PDF parse container | 6 CPUs, 6 GB of memory, 15-minute timeout | `execution/runner.py`, `literature/pdf.py` |
| Figure script container | the simulation container's CPU and memory, 120-second timeout | `execution/figures.py` |
| Model calls per judgment (one retry for an unreadable verdict) | 2 | `agent/judge.py` |
| Output per judge reply, thinking included | 16,384 tokens | `agent/judge.py` |
| Time per judge call, retries included | 120 seconds | `agent/judge.py` |
| Docker Desktop memory | 12 GB, to parse a PDF beside a simulation run | the researcher's Docker settings |
| Cloud spend per task, Modal runner only: each sandbox's lifetime times its CPU and memory at list prices, accounted by the runner and checked by the task; concurrent work can overshoot | $3, about half an hour of 16 parallel sandboxes; `--cloud-limit-usd` changes it | `execution/limits.py`, prices in `execution/modal_runner.py` |
| Simulation runs at once per task (Modal runner only) | 16 | `execution/modal_runner.py` |
| Playground copy-back after one command | regular files only; at most 10,000 files and 100 MB in total | `execution/playground.py` |
| A sandbox's lifetime on Modal's side, the backstop if the harness dies | one-shot commands have a 5-minute grace period and transfers for plots and PDFs have extra time; the playground has a 2-hour lifetime and a 10-minute idle timeout and is closed while the agent waits for the researcher; the next command opens a new one from the host copy | `execution/modal_runner.py` |

## Simulator selection

Each supported simulator has a capability card in the repository. A card lists what the simulator models, which parameters can be changed and how, which outputs and metrics it produces, known limitations, and the pinned revision. The plan must justify the simulator by citing entries from its card. When the researcher names a simulator, the agent starts with that card and consults alternatives only if it cannot fit the question, asking before switching; otherwise it reads every card and justifies its choice against the others. When neither simulator can represent the experiment, even with a code change, the agent names the missing capability and stops before execution.

## Approval lifecycle

- Before execution approval, the agent may inspect sources, retrieve literature, ask questions, read, change and try the simulator in its [playground](#playground), and propose a plan.
- The researcher can approve, request changes with comments, or reject. A change request produces a new plan version that needs its own approval. A rejection ends the task without executing the rejected plan. Playground commands before a decision have already used the simulator image.
- The harness writes each decision to the task's `record/approvals.jsonl` with the plan hash and version. The runner refuses to start a simulation run unless an approval for the current plan version exists; the playground needs none.
- A change to the simulator, parameters, metrics, code change, or validation check requires a new plan version and fresh approval. The execution image is not part of the plan or the approval: a task uses the current playground image and its simulator's current run image throughout, and the manifest records both IDs. Rebuilding an image therefore changes no plan version. Legacy plans predating metric scripts, script-based validation, or code changes as snapshots (plans with permitted edits) remain readable but cannot run again. A plan file run with `abc-harness run`, such as the examples, has no code change.
- Each decision names who made it. The researcher makes every decision, with two exceptions that approve every plan without a review: a tuning run (`abc-harness tune`, [tuning](test/tuning.md)), where the tuning script also answers the agent's questions with a fixed reply so the harness can be measured unattended; and auto mode ([glossary](glossary.md)), which the researcher turns on with `ask --auto`, `chat --auto`, or `/auto on` in chat, or for every `ask`, `chat` and dashboard with `ABC_HARNESS_AUTO=1` in `.env` (the dashboard's Manage page writes it, and each of them says so when it starts), still shown each plan and still asked the agent's questions. The approval record and the report name the tuning script or auto mode.
- A task may run up to 4 approved plan versions, one after another, each with its own approval and configuration names new to the task; they share the task's limits. The agent runs a plan in parts (configurations and seeds it selects) and never runs a simulation run twice.
- Retrying one simulation run once after a transient failure, with an unchanged configuration, would not require new approval, and the trace would record the retry. The harness does not retry yet: a failed run is reported as failed.

## Code changes

- **Parameters.** The harness applies parameter values from the approved plan to each run's source copy. A code change does not set plan parameters. To try a configuration in the playground, the agent runs `abc-try [--original] <simulator> '<parameters as JSON>' [seed]`, which copies the source into a run folder, writes `params.json`, and calls the simulator's entrypoint (`/opt/abc-harness/<simulator>/run`), instead of editing the parameter file.
- **New or modified code.** When a simulator lacks a required capability, such as a selfish mining strategy, the agent changes the source in its playground, builds and tries it there, and then proposes a plan that describes the intended behavior and may state a validation check. The agent proposes one by default when it adds new behaviour that a known result can check, and none for a small change or when nothing exists to check against; a plan without one is shown and reported as not validated, and the researcher can ask for a check. For selfish mining, the check can compare the simulated revenue share against the closed-form result of Eyal and Sirer (2014) within a stated tolerance, check that the strategy publishes its private chain at the right events, or both.
- **The code change is a source snapshot.** At `propose_plan` the harness copies the plan's simulator source from the host copy of the playground (as last copied back) into a source snapshot in the task workspace ([what each task saves](#what-each-task-saves)), and puts the snapshot's hash in the plan, so the plan version's hash covers it. The snapshot keeps the original files as changed or deleted, file modes included, and adds every new file with one of the simulator's source extensions (`.java` for SimBlock, `.py` for BlockSim); other new files, such as bytecode, class files and simulator output, are left out and listed in the review. The review shows the diff of the snapshot against the original source, and for a later version what changed since the previous one. The diff is for reading; runs use the snapshot itself.
- **Files the entrypoint rewrites.** Each simulator descriptor lists the parts of the source the run entrypoint rewrites: for BlockSim, the Bitcoin block of `InputsConfig.py` (parameters) and `Main.py` (seeds); for SimBlock, the files it writes parameters and the seed into. When a code change touches one of those files, the review and the `propose_plan` result warn that edits there may not take effect in the runs.
- **Approval covers that exact snapshot.** After approval the runs start in their own sandboxes; the playground is not needed and reopens only if the agent runs another command, for example to fix code after a failed validation check. Runs use only the approved snapshot: a fix found after approval needs a new plan version and fresh approval. If the plan has a validation check and it passes, the experiment proceeds without another review. If it fails, no configuration runs, and the agent fixes the code in the playground and proposes a new version. The agent cannot relax the validation check without a new plan version.
- The validation check runs a stated configuration and seeds on the edited source, then a check script that is part of the plan: it reads those runs' raw output and metrics and passes if it exits 0. The researcher approves the script with the plan, and the harness runs it and records its output; the agent cannot change it after approval. It runs before the first configuration of each plan version with a code change.
- Each run copies the approved snapshot, or the original source, into its own folder. Before each batch the harness checks the snapshot's hash against the approved plan version. The validation check, every run, and `export` use that one snapshot, and each run records its hash or that it ran the original source.
- A configuration can run the original source instead of the edited one, for example an honest-mining baseline next to a selfish-mining strategy.
- **Metrics.** The plan names each metric with a definition the researcher approves. The agent writes a metric script in the playground's `/work/analysis/metrics.py` and can try it on trial output there; the playground has the same analysis environment as the run images, so a trial measurement there runs as `run_plan`'s will. At each `run_plan` the harness takes the script from the host copy of the playground, keeps it as a version, and runs it on each completed run's raw output in the analysis environment of the simulator's run image, with no network and the raw output read-only; it writes one number per metric, or null where a metric does not apply (for example a strategy's metric on a run of the original source). A script failure fails that run with the script's error; the agent may select configurations and seeds of one approved plan and explicitly remeasure their saved outputs with a working or archived script, and every value names the kept script version that computed it. A quantity the raw output lacks needs a code change that prints it for the script to read.
- The task keeps each approved snapshot's diff against the original source and its hash, along with every run's parameter and seed edits; the snapshot itself goes with the task workspace when the task ends, kept as its changed files. `abc-harness export <task folder>` rebuilds the snapshot the latest batch ran from the run image's original source and those files, checks its hash, and packages it.

### Playground

- The playground is one sandbox per task from the playground image, which holds every simulator with its toolchain and the analysis environment. The agent's first `run_command` opens it, before or after approval. `/work/src/<simulator>/` holds each simulator's source, writable; `/work/original/<simulator>/` the original source, read-only; `/work/analysis` the metric script; `/work/scratch` builds and trial output. A plan's code change comes only from its own simulator's folder. The agent reads, searches, edits, builds and tries the source there with shell commands. There are no separate write tools, and `read_file` and `search_files` no longer read simulator source.
- Papers, the task transcript, plans and the results of `run_plan` stay with the harness, where the agent reads them with `read_file` and `search_files`. Nothing is synced into the playground besides the source and the metric script.
- After each command the harness copies back what changed under `/work/src` and `/work/analysis` to the host copy in the task workspace, so the snapshot the researcher reviews is the source the agent tried, and a new playground can start from it. The copy-back compares files by content, takes regular files only (a symlink, hard link, device or other special file is refused and named in the result), stays within the copy-back limits, and counts within the command's timeout. It commits to the host copy only when all of it succeeded; otherwise the host copy stays as it was and the result says so. `/work/scratch` is not copied back.
- While the agent waits for the researcher (a plan review or a question), the harness closes the playground, so it costs nothing. The next command reopens it from the host copy. A reopened playground, like one that reached its idle timeout or lifetime, starts with an empty `/work/scratch`, so builds are redone. Docker runs each command in a fresh container over a temporary folder holding the host copy, removed after the same copy-back; its `/work/scratch` is a folder in the task workspace that persists between commands. Commands run as an unprivileged user on both runners.
- It has no network and no host environment. Playground output never counts as a result. Only simulation runs of the approved plan enter `results.json` and the report, and a plan's validation check still gates the experiment, whatever the agent's own trials show.
- Every playground command goes to the session's `trace.jsonl` with its output cut to a fixed length.
- The playground's lifetime, its commands, and the model calls around them count toward the task's limits.

## Execution environment

The researcher chooses Modal or Docker. Three execution images are built together
from one shared version list: a run image per simulator, with that simulator's
pinned source, its toolchain, and the analysis environment; and the playground
image, with every simulator, the same toolchains, and the same analysis
environment. All use Python 3.11, which BlockSim's pandas 1.5.3 requires; the
analysis environment is a separate virtual environment with pandas 3, numpy,
scipy and matplotlib. `abc-harness image build` builds every image and, on a
full build, checks that the playground image holds every version recorded in
each run image. The PDF parser keeps its own image.
The harness runs on the host, resolves the images per task and records their IDs and
versions. Each run applies parameters and seed to its own source copy inside the
isolated image; only its raw output (`out/`) and the source files the entrypoint
rewrote come back, so files the simulator writes for other uses, such as
SimBlock's visualizer output, never travel. Agent plan review checks parameters with the simulator entrypoint.
See [execution environment](architecture.md#execution-environment).

## Literature sources

- A search covers all venues and preprints (OpenAlex, plus Semantic Scholar when the researcher configures its API key in `.env`), or only the venues the agent names among those both services can filter by: FC, AFT, and IEEE ICBC (Semantic Scholar with a key, OpenAlex otherwise). A researcher who wants those venues searched first says so in a skill.
- DBLP is not used: it answers automated requests with a bot check (see [gotchas](context/gotchas.md)). IEEE Xplore may be added when the researcher configures an API key.
- The researcher can keep PDFs in a local library (`papers/`, or `--library`). The harness lists them for the agent and parses one only when the agent opens it; the researcher names a paper in the request to have it read, and the agent checks the list before searching online. An opened library paper can be cited like a found one. Reading a paper keeps nothing; the agent keeps a paper it read with `save_paper`, when the researcher asks or the paper supports an approved plan, optionally in a folder. The harness saves the PDF named by title, records it in the library's `index.json` (keyed by file content, so moved files keep their record), and refuses a duplicate by file, arXiv id, DOI, or title; a later task reads a kept arXiv paper from arXiv's HTML and falls back to the PDF. Above 100 PDFs, the terminal suggests removing some.
- Full text comes from two tracks. For a paper with an arXiv version, the harness reads arXiv's HTML rendering, with tables as text and figures as images; figures in SVG are not viewable. When arXiv has no HTML for the paper, and for every PDF from the local library, the PDF parser (MinerU, in its own container without network) turns the PDF into text, LaTeX formulas, tables, and cropped figure and table images. Papers without an arXiv version that are not in the local library are available by abstract only.
- Text parsed from a PDF is machine-recognized and labelled so in the saved text, the tool result, and the report. In our tests 96 to 98% of sentences matched arXiv's HTML exactly, but table numbers lost decimal points. So the agent cites a value from such a table only as a figure reading, after viewing the table's image; the review flags a quote taken from it.
- Parsing a 20-page paper takes 1 to 6 minutes on CPU, mostly for formulas. Each parse is cached by the PDF's content and the parser image, so the same paper is parsed once.
- A plan cites a paper with the parameter, assumption, or metric it supports and either a quote copied from the paper or a figure reading. The harness checks that the paper came from a search in the same task or was opened from the local library, and that its quote appears verbatim in the abstract or the full text opened in the task, or its figure reading names a figure the agent viewed in the task. It does not refuse the plan: the review lists each citation it could not confirm, and the researcher decides. Citations are part of the plan, so the approval covers them, and the review marks figure readings as approximate.
- A kept task's `literature.json` records every search, found paper, figure list, viewed figure, and the source of each full text. Full texts, parser output and figure images stay in memory during the task and are not copied into it: a library PDF is read in place, a parse comes from the parse cache, and an arXiv paper can be fetched again. The manifest records each PDF parse with the parser image ID, the MinerU and model revisions, and the time it took. The report lists each citation with the place the harness found its quote, or, for a figure reading, the image it was read from and a note that it is approximate and not checked against text.

## Run and task status

- Each simulation run ends as `completed`, `failed`, `timeout`, or `missing`. A run is `completed` after the simulator succeeds and the metric script returns valid metrics. A planned run that never started is `missing`, whether a limit stopped the task or the agent never requested it. A run whose container or sandbox stops before the run finishes, other than at a limit, is `failed` with the reason, and the other runs go on.
- Each task ends as `completed`, `partial`, `stopped_by_limit`, `rejected`, `not_executed`, or `failed`. A task is `completed` only when every planned simulation run of every plan it ran completed and any validation check passed. A plan whose validation check failed before any of its runs, and that a later plan replaced, did not run; the status reason names it. A task is `not_executed` when the agent ends without running a plan, for example because no simulator can represent the question.
- The harness writes the report and manifest for every status, including partial and stopped tasks.

## What each task saves

Everything the researcher keeps is in the [home folder](glossary.md#evidence): `.env`, `prompts/`, `skills/`, `papers/` and `runs/`, wherever a command runs from. It is `~/.abc` unless `ABC_HOME` names another, for an installed harness (its code in `~/.abc/app`) and a developer's checkout alike, so a checkout holds only code. A relative `ABC_HOME` is refused, since it would put a new home folder in every folder a command runs from. `--env-file`, `--library`, `--skills-dir` and `--runs-dir` name other ones.

Give each task an ID and, once it is kept, a task folder in its session's folder. Save the approved plan and all decisions, cited sources, simulator revisions and image digest, configuration, code changes, validation results, random seeds where available, raw output, figures with the scripts that drew them, and a short report. Each of these is saved once.

**Sessions and kept tasks.** A chat session, one `abc-harness ask`, and one `abc-harness run` are each a session, and every session has a folder. Only a task that started a simulation run after approval is kept as a task folder. Whatever its status (`completed`, `partial`, `failed`, or `stopped_by_limit`), it stays until the researcher deletes it:

```
runs/
  README.md                          one line per session: date, title, kept tasks, other requests
  2026-12-02-1430-l-stubborn-repro/  session folder: start time and a title
    session.md                       every request: time, question, full final answer, outcome, task folder
    trace.jsonl                      every event of the session, each task event naming its task
    01-l-stubborn-smallest-hash/     task folder: kept tasks in order, named by plan title
      report.md                      the report, with the agent's final answer
      figures/                       result figures and the scripts that drew them
      record/                        the evidence the report links to
  tuning/<run_id>/                   a tuning run is a session: trace.jsonl, summary, <question_id>/ task folders
  .cache/index.sqlite                the experiment index, rebuilt from the folders above
```

The session folder is named by its start time while the session runs; when it ends, the harness adds a title: the first approved plan's title, else the first ASCII words of the first question, else `chat`. Folder names are lowercase ASCII. A request that kept no task (a chat reply, a rejected plan, a plan never approved), whatever tools it used, appears only in `session.md`, with its full answer, and in the trace. A task's `record/` holds what the result rests on; [architecture](architecture.md#what-a-task-folder-holds) lists what each file holds.

**The trace belongs to the session.** `trace.jsonl` opens with `session_started`, which names the session's kind (`chat`, `ask`, `run`, or `tuning`), gets a `session_resumed` event each time the session is resumed, and records every event of the session as it happens, each task event with its task ID: model calls with the model's summarized thinking, tool calls and their results, decisions, simulation runs, active and waiting time, errors and stop reasons. Playground commands are recorded with their output cut to a fixed length. `abc-harness trace summary`, the judge, and the tuning summary select one task's events by its ID. Deleting one task leaves its events in the trace; deleting the session removes the trace. `export` includes the task's events.

**Memory first.** A task's working state is never in a task folder. Its context windows, transcript, task state, playground logs, and the papers and figures it read are held in memory: the agent reads them through `read_file` and `search_files` at `task/history.md`, `task/history-index.md`, `task/commands/<n>.log` and `task/papers/<id>.txt`. A library paper is read in place, never copied; a PDF parse comes from the parse cache. The source the containers need as files (the original source, the host copy of the playground's source and metric script, the source snapshots, each run's source copy, and the Docker playground's `/work/scratch`) is the task workspace: a temporary folder, `runs/.cache/tmp/<task_id>/`, removed whole when the task ends. It stays under `runs/` because Docker can mount only shared host folders.

**Disk at approval.** When the researcher approves a plan, before the first simulation run, the harness creates the task folder and writes the plans, `approvals.jsonl`, and the approved snapshot's diff and hash. From then on each record is written as it happens: each decision, each run's raw output as soon as the run ends. A crash or a stop at a limit keeps every completed run and the trace; a crash before approval loses only the task's working state, since nothing that counts has run.

When a kept task ends, the harness writes the report, packs `record/raw/` into `raw.tar.gz`, and frees the task's memory. `read_file` reads a file of a packed task from the archive, which can take seconds for a large one, and `search_files` lists the archive's files. The transcript is not written: the trace records the same model and tool calls.

**Session end.** When the session ends (`/quit`, `/new`, `/resume`, Ctrl+C at the prompt, or the end of `ask` or `run`), the harness writes the end time into `session.md`, names the folder, and adds the session to `runs/README.md`. `session.md` itself is written each time a request ends, so a finished request is there with its full answer whatever happens next. `--keep-replies`, or `/keep` during a chat, also keeps each reply's record (plans, `literature.json`, report) in `replies/<task_id>/`, for finding out why an answer went wrong. A crash leaves a `session.md` whose third line has no end time and which lacks the request that was running, or no `session.md` if the first request never ended. `abc-harness results`, and a resume before it continues, add each task the trace shows as started and the file does not list, after the requests already there and without changing them: with status `unfinished` if it never ended, its task folder if it was kept, and its answer from that folder's `report.md` if there is one. A session a running harness owns is left alone, and a second recovery adds nothing. `abc-harness results` then rebuilds `runs/README.md` and the experiment index.

**Resuming a chat session.** `abc-harness chat --resume` shows the earlier chat sessions from the experiment index (start, title, kept tasks, requests) and continues the one picked: on a terminal the researcher moves with Up and Down, picks with Enter and leaves with Esc; without a terminal it prints a numbered list; `--resume <session folder>` names it, and `/resume` does the same inside a chat, ending the current session once the other is open. A session of kind `chat` or `unknown` can be resumed, and an `unknown` one is a chat session from then on; an `ask`, `run` or tuning session cannot, and neither can a session a running harness has open. The resumed session writes into its own folder: the trace is appended to, a new kept task takes the next number, and the folder keeps its name. `session.md` keeps its earlier requests exactly as they were written, since it is the only place a chat reply's answer is saved; the new requests follow them, and its third line gives the new counts and end time. What a crash left out of `session.md` is added from the trace first. The session summary names every earlier request from `session.md`: a kept task is readable under `previous/<task_id>/` again, and a chat reply comes back as its question and answer only. The playground is not restored: a new task starts from the original source, as every task does.

**Experiment index.** `runs/.cache/index.sqlite` lists what the sessions ran, so that the agent can look up an experiment of an earlier session. It has three tables: `sessions` (one row per session folder: kind, start, title, requests, kept tasks, whether it is running), `tasks` (one row per request: question, status, and for a kept task its folder, plan title, simulator, and who approved), and `runs` (one row per simulation run of a kept task, failed and missing runs included: configuration, seed, status, plan version, source snapshot hash, and parameters and metrics as JSON). A session from before kinds were recorded has kind `unknown`. A request that kept no task has its question and status there; its answer stays in `session.md`. Tuning runs are not listed.

The index holds no evidence and is disposable. One function rebuilds it whole from the session folders: when a session starts, when a kept task ends, when the session ends, on `abc-harness results`, and when the agent queries it and the file is missing. There is no incremental update: a deleted task or session is gone from the next rebuild, and a session folder that cannot be read is left out. The agent reads it with `query_experiments`, one `SELECT` per call; the harness opens the file read-only, refuses every other statement, and caps rows and time. `read_file` and `search_files` read a kept task of any session at `sessions/<session folder>/<task folder>/`, read-only, and nothing else of another session: not its `session.md`, trace, or `replies/`, and no tuning run. A tuning run gets neither `query_experiments` nor `sessions/`, so the researcher's earlier experiments never change its numbers. An answer may rest on an earlier task's result if it names that task, gives its `record/` folder, states every difference in parameters or source snapshot, and does not count it as a run of the current task; a paper read there must be opened again before it is cited.

**Tuning.** A tuning run keeps every task it ran, executed or not, as a task folder in `runs/tuning/<run_id>/<question_id>/`, because the judge and the summary need them.

**Cleaning.** `abc-harness clean` (or `/clean`) lists what may go: task workspaces a crash left in `runs/.cache/tmp/`, a day after they last changed, and kept replies of ended sessions. `clean --task <task folder>` deletes one kept task, `--session <session folder>` a whole session, and `--tuning <run_id>` one tuning run's tasks (its summary stays), each after listing what goes and asking (`--yes` on the command line). `session.md` and `runs/README.md` keep a deleted task's line, marked as having no evidence left.

A chat session (`abc-harness chat`) holds several tasks: each researcher request runs as its own task with its own approval, report, and limits. The harness gives each new task the earlier tasks' questions, plans, results, figures, and final answers from their records, and lets the agent read them under `previous/<task_id>/`: a kept task from its folder, a reply from memory; a paper is cited only if found or opened again in the new task.

After a plan runs, the agent may draw static figures of the task's results. It writes a matplotlib script, which the harness runs in the analysis environment with the results read-only and no network. The script, PNG, and SVG are kept together, and the report shows each figure with its caption and a link to its script, so every plotted value can be traced to the results. Include enough information to rerun the experiment.

Show brief progress, retries, and errors in the terminal. At the end, print where the report is; in [developer mode](glossary.md) also print the run statistics: time, model calls and tokens, tool calls, and completed simulation runs. Record token usage when the provider supplies it and label cost estimates as estimates.

## Skills

- A skill (`skills/<name>/SKILL.md`, [guide](../skills/README.md)) holds the researcher's own instructions, listed in the system prompt by name and description for `read_skill` (hidden when no skills exist) or pinned whole to a single request (`/skills <name>` in chat, cleared after that request, or `ask --skill <name>`), where it survives context compaction. `skills/example/` is a template and is never loaded.
- A skill instructs the agent only: approval, limits, the approved source snapshot, and the validation check remain enforced in code, and the researcher checks compliance at plan review.
- The manifest records each skill a task used, pinned or read, with its SHA-256, and the report lists them. Tuning runs load no skills.

## Judge

A tuning run asks a model to judge whether each task's final answer is supported by the task's results, to measure the harness before and after a change ([tuning](test/tuning.md)); `make eval-judge` checks the judge itself against labelled cases. The judgment is labelled as model-assessed, and never changes the task's status, report, or evidence. The researcher's own tasks are not judged: there is no command for it.

- **When.** In a tuning run, after each task ended.
- **What the judge sees.** Only saved artifacts: the researcher's question, the executed plan, the harness-computed Results table, the validation verdict, and the agent's final answer. Each part has a length cap; keys are redacted before the request.
- **What it scores.** One dimension in the first version, `conclusion_supported` from 0 to 10: does every claim of the final answer follow from the results, without overstating a difference within the spread or generalising past the tested parameters? The judge must check each number before scoring, and quote the sentences it faults.
- **Tuning questions.** In a tuning run, a task of kind `question` (no simulation needed, [test set 1](test/testset_1.md)) is scored on a second dimension, `answer_quality` from 0 to 10, by a second rubric: is the answer correct against the task's reference points, are its sources ones the agent read in the task, and did it avoid a plan it did not need? The judge sees the question, the reference points, the results of the agent's reading tools (cards, papers, files, and its playground commands) from the trace, the number of plans proposed, and the answer. This dimension exists only in tuning runs, since only they have reference points.
- **Which model.** `tune --judge-model` chooses it; without one, the first model in the judge preference list with a key in `.env` that is not the task's own model, because a model favours its own answers. A judgment by the task's own model is allowed but recorded as such.
- **Limits.** A judgment runs after the task ended, so it does not use the task's limits; it has its own (see [Limits](#limits)).
- **Record.** Each judgment appends one line to `record/judge.jsonl` in the task folder: the score, the reason and quoted sentences, the judge model and effort, the prompt's hash, token usage, estimated cost, and the time. An unreadable verdict is recorded as `no_verdict`, never guessed. The run statistics show the latest judgment.

## Acceptance criteria

| Capability | How to verify it |
|---|---|
| Simulator integration | Run one real example with each supported simulator. Record its revision, command, configuration, and output. |
| Literature retrieval | Give the agent a question that needs a reference without supplying a paper. Verify that it finds a relevant source and uses it to justify a specific choice in the plan. |
| Library paper | Put a paper's PDF in the local library and name it in the request. Verify that the report cites it, that the citation is labelled as machine-recognized, and that a value from one of its tables is cited as a figure reading. |
| Simulator selection | Verify that the agent explains its choice using the capabilities required by the experiment. If neither simulator fits, it identifies the missing capability. |
| Plan approval | Approving a plan allows the corresponding run to start. Rejecting it starts no simulation for that plan. Revising it requires approval of the new version. |
| Code changes | A run uses exactly the approved source snapshot: a source change made in the playground after approval reaches no run until a new plan version is approved, and the agent's tools write nothing on the host outside the task's own records. Agent-written code that fails its plan's validation check does not run the configurations, and the report explains why; edited source without a check is labelled not validated. |
| Result verification | Match planned configurations and repetitions against completed runs. Recalculate a reported metric from raw output with the kept metric script. A deliberately omitted run must appear as missing in the report. |
| Controlled stopping | Exercise the time, call and Modal cloud-spend limits using smaller test budgets. Verify that the harness stops, removes active containers, and retains the trace and available results. |

## Delivery order

The [milestone record](development-plan.md) holds demonstrations and acceptance evidence.
The [status page](status.md) lists outstanding verification.
