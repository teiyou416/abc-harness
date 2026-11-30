# ABC Harness

A local CLI for reproducible blockchain experiments with SimBlock and BlockSim's
Bitcoin model. Review a versioned plan, run it in an isolated image, and inspect
the saved raw output, metric scripts and report. The agent can also answer a
question directly from a paper or simulator card.

## Install to use it

On macOS or Linux, one command installs the harness into `~/.abc/app` and adds an
`abc` command:

```bash
curl -fsSL https://raw.githubusercontent.com/teiyou416/abc-harness/main/install.sh | sh
```

Then run `abc chat` from any folder. The first run asks for your model API key
(DeepSeek for the default model) and a Modal token (Settings, API Tokens) and saves
them to `~/.abc/.env`. Results go into `runs/` in the folder you run it from. `abc
update` updates the install. Every command below works as `abc ...` in place of
`uv run abc-harness ...`.

## Requirements for development

Install uv and Python 3.13 or later. Development and real runs have been verified
on Apple silicon macOS. Run `uv sync` from the repository root. The harness reads
`.env` from the working directory, else `~/.abc/.env`.

- **Modal (default)**. You need a Modal token (Settings, API Tokens). The first
  `ask`, `chat` or `run` in a terminal asks for the keys it lacks and saves them
  to `.env`; you can also copy `.env.example` to `.env` and set `MODAL_TOKEN_ID`
  and `MODAL_TOKEN_SECRET` yourself. Modal builds the images in your account. Simulation inputs
  and outputs pass through Modal.
- **Local Docker**. Start a Docker-compatible runtime and run
  `uv run abc-harness image build`. Use `--runner docker` or set
  `ABC_HARNESS_RUNNER=docker` in `.env`. See [resource limits](docs/project-spec.md#limits).

## Run the SimBlock example

```bash
uv run abc-harness run examples/simblock-baseline.toml                 # Modal
uv run abc-harness run examples/simblock-baseline.toml --runner docker # local alternative
```

Choose one command. Enter approves the displayed plan and runs two configurations
with five seeds each. Rejecting it records the decision. The BlockSim example is
[blocksim-baseline.toml](examples/blocksim-baseline.toml). File-based runs use the
[example metric script](examples/metrics/) for the selected simulator unless you
supply `--metrics PATH`.

## Ask the agent

The default model uses `DEEPSEEK_API_KEY`. A missing key is asked for on first use and saved to `.env`.

```bash
uv run abc-harness ask "With 300 nodes, does a 30 s block interval produce more orphans than 600 s?"
uv run abc-harness chat
```

The agent can clarify the question, read papers and cards, and propose a plan.
Approve, revise with a comment, or reject it. Each new version needs its own
approval. `ask --auto`, `chat --auto`, and `/auto on` approve every proposed
version automatically and record who approved. An experiment can run in batches.

Place PDFs in `papers/` or choose `--library DIR`. Name a PDF in the question to
have the agent read it. Ask to save a paper to keep its PDF in the local library.
Use `ask --skill NAME` or `/skills NAME` in chat to pin researcher instructions
for one request. See the [skills guide](skills/README.md).

### Models

`--model` and `--effort` override `ABC_HARNESS_MODEL` and `ABC_HARNESS_EFFORT`
in `.env`. Built-in defaults are `deepseek-flash` and `high`. Requests go to the
selected provider. The [model registry](src/abc_harness/agent/model.py) lists
provider keys, supported efforts, image support and prices.

### Chat

Each request gets a task directory, approval history and budget. Later requests
can read earlier tasks in the same conversation. Use `/tasks`, `/status`,
`/model`, `/effort`, `/skills`, `/clean`, `/keep`, `/new` or `/help`. Ctrl-C during a task
returns to the prompt. Only tasks that ran an approved plan are kept: replies
are removed when the conversation ends, and `session.jsonl` keeps each question
and answer (`--keep-replies` or `/keep` keeps the replies). [Example research prompt](examples/prompts/common-ancestor-reproduction.md)

## Check a result

Start with `runs/<task_id>/report.md`. Match a configuration and seed to its entry
in `results.json`, its raw files and the archived metric script named in the entry.
To reproduce the measurement, run that script in the analysis environment with the raw run
directory mounted read-only at `/data` and an empty writable directory at `/out`.
Compare `/out/metrics.json` with that run's recorded values.

- `uv run abc-harness results` rebuilds the readable copies in `results/`.
- `uv run abc-harness trace summary runs/<task_id>` summarizes calls, tokens and errors.
- `uv run abc-harness export runs/<task_id>` packages the simulator source and evidence.
- `uv run abc-harness judge runs/<task_id>` or `/judge [n]` requests a model's
  assessment of an executed task with a final answer. The verdict goes to `judge.jsonl`.
- `uv run abc-harness clean` or `/clean` lists what is not kept (working files,
  tasks that ran no plan, crash leftovers). `--task <task_id>` deletes a kept task,
  `--tuning <run_id>` a tuning run's tasks. Add `--yes` to remove the listed files.

## What a task directory holds

| Path | Contents |
|---|---|
| `plan.toml`, `plan.json` | the plan file as written (run mode), and the most recently executed plan's canonical form, whose SHA-256 is the plan version |
| `plans/` | every plan version proposed in the task |
| `approvals.jsonl` | every decision, bound to a plan version |
| `trace.jsonl` | every event, with active and waiting time and the stop reason |
| `history.md` | (agent tasks) every message of every context window, with full tool results |
| `figures/` | (agent tasks) each figure the agent drew: PNG, optional SVG, the script that drew it, its output, and `index.json` with the captions; the report shows them |
| `literature.json`, `papers/` | (agent tasks) searches, found and opened library papers, full texts, PDFs and their parser output, viewed figures |
| `manifest.json` | simulator commit, image ID, command, limits, PDF parses, and task status; `images` names each image the task ran and its versions file |
| `images/<name>.txt` | what each image the task ran holds: Python and system packages, simulator commit |
| `results.json`, `report.md` | per-run status and metrics, and the readable report |
| `answer.md` | the agent's final answer on its own (also in `report.md` under "Agent summary"); the judge reads it |
| `raw/<run_id>/` | the simulator's own output: `stdout.txt`, `blockList.txt`, `static.json` from SimBlock; `result.xlsx` and one CSV per sheet from BlockSim |
| `changes/<run_id>.diff`, `changes/code-*.diff` | the parameter and seed edits applied to each run's source, and the diff of each source snapshot that ran (older tasks: `edits*.diff`) |
| `analysis/` | archived metric and validation scripts identified by content hash |
| `validation.json` | latest recorded validation verdict and runs when a validation check was performed |
| `judge.jsonl` | on-demand or tuning judgments: score, reason, faulted sentences, judge model, prompt hash, tokens, and estimated cost |
| `sandbox/` | every playground command and its output |
| `workspace/` | `original/` (the simulator source copied from the run image, never changed), `playground/` (the host copy of the playground's `src/` and `analysis/`) and `scratch/` (the Docker playground's builds and trials), both removed when the task ends, `snapshots/` (each plan version's source snapshot, which its runs and `export` use), and `runs/` (each simulation run's source copy, removed after its output is saved) |

## Develop

Run `make check` for lint and offline tests. Integration targets are
`make test-docker`, `make test-modal` and `make test-live`. Use `make eval-judge`
for the judge evaluation. See the [collaboration rules](AGENTS.md),
[documentation index](docs/README.md) and [source module map](docs/architecture.md#module-map).
