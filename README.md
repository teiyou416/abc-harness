# ABC Harness

ABC Harness is a local CLI that turns a researcher's question into a
reproducible blockchain simulation. The researcher reviews an experiment plan
and approves it. The harness then runs the simulator in a sandbox (Modal, or local Docker) and
writes a report linked to the raw output.

An agent drafts the plan from a research question, reads papers to justify
it, and can change the simulator source within the files the plan permits; a
hand-written plan runs too.
[docs/status.md](docs/status.md) says what works today.

## Requirements

- macOS on Apple silicon (other platforms are untested)
- [uv](https://docs.astral.sh/uv/)
- A [Modal](https://modal.com) account of your own, with a token in `.env`
  (`MODAL_TOKEN_ID`, `MODAL_TOKEN_SECRET`; Modal, Settings, API Tokens). Every
  simulation, sandbox command, figure, and PDF parse runs in Modal Sandboxes,
  built from this repository's Dockerfiles in your account; each task's
  estimated cloud spend is capped ([Limits](docs/project-spec.md#limits)).
- Or, to run locally with `ABC_HARNESS_RUNNER=docker`: Docker Desktop or
  another Docker-compatible runtime, with enough memory to parse a PDF beside a
  simulation run, and the images built with `abc-harness image build`.
- Network access for the first `uv sync`

## Run the SimBlock example

These are the commands used to produce the M1 example run.

```bash
uv sync
uv run abc-harness image build
uv run abc-harness run examples/simblock-baseline.toml
```

`image build` creates four images (about 4.5 GB in all; build one with `--only`):

- `abc-harness-sim:simblock-8a1285a`: SimBlock at commit
  `8a1285aa37b832385b0be2ae6f804885a4a7031f` with JDK 21.
- `abc-harness-sim:blocksim-603361d`: BlockSim at commit
  `603361dab49101cdd820dbfd86e19536d841cbae` with Python 3.11 and pandas 1.5.3.
- `abc-harness-pdf:mineru-4.2.3`: the PDF parser, MinerU 4.2.3 with its CPU
  models, used to read papers given as PDF. Parsing needs more memory than a
  simulation run; see the requirements above.
- `abc-harness-plot:mpl-3.11.2`: matplotlib 3.11.2 and numpy 2.5.4, used to
  run the figure scripts the agent writes after an experiment.

`uv run abc-harness run examples/blocksim-baseline.toml` runs the BlockSim
example the same way.

`run` prints the plan and asks `Approve this plan? [approve(default)/reject]:`.

- Answer `approve`, or press Enter, to run the 10 simulation runs (about 30 seconds). The
  command prints `Artifacts: runs/<task_id>`.
- Answer `reject` to stop. The command prints `No simulator was started.` and
  still writes the decision, the trace and a report.

## Ask the agent

Copy `.env.example` to `.env` and set `DEEPSEEK_API_KEY` for the default
model, or `ANTHROPIC_API_KEY` for a Claude model (see [Models](#models)). The
harness reads each key from this file and passes it only to that provider's
client; it never enters a container, a trace, or git.

```bash
cp .env.example .env   # then edit .env
uv run abc-harness ask "With 300 nodes, does a 30 s block interval produce more orphans than 600 s?"
```

The agent may ask clarification questions, then shows a plan and asks
`Approve this plan? [approve(default)/revise/reject]:`. Choose `revise` to send it
back with a comment; every new version needs a fresh approval.

Each task stops at its limits on active runtime and model calls; change them
with `--time-limit-seconds` and `--llm-call-limit` (defaults in
[Limits](docs/project-spec.md#limits)).

During a task, one status line at the bottom of the terminal says what the
task is doing now, such as `Thinking`, `Using read_file task/plan.json`, or
`Running simulation 132/216`, with the task's elapsed time; it is redrawn in
place, not scrolled. Each tool call (`● read_file task/plan.json`), milestones
(plan decisions, the validation result, saved figures), retries, errors, and
the final answer stay on screen above it. Use
`--quiet` to hide live progress. See `trace.jsonl` and `history.md` for details. At the
end, `ask` and `run` print the agent's summary and the run statistics: active
and waiting time, model calls and tokens, an estimated cost at list prices
(`MODELS` in `src/abc_harness/agent/model.py`, from the official pricing page; not a bill), tool
calls, and completed simulation runs. The experiment's results are in `report.md`.

To have the agent read a paper you choose, put its PDF in `papers/` and name
it in the request. The harness parses a PDF when the agent opens it (1 to 6
minutes for a 20-page paper, not counted toward the task's time limit, and
cached for the next task), and the agent can cite it:

```bash
uv run abc-harness ask "Reproduce Figure 2 of papers/selfish-mining.pdf."
```

Papers you keep for reference go in `papers/` (another folder with
`--library DIR`), named by their titles. The agent sees the list, checks it
before searching online, and parses only the papers it opens; a parsed paper's
own title appears in the list from then on. Ask the agent to keep papers it
found ("save these in a folder called security") and it saves their PDFs
there, named by title; `papers/index.json` records each one's arXiv id and DOI
and stops the same paper being saved twice. You can move or rename the files;
the index follows them. Above 100 PDFs, the terminal
suggests removing some.

### Models

`--model` (and `/model` in chat) takes one of: `deepseek-flash` (default),
`deepseek-v4-pro`, `claude-opus-5-5`, `claude-sonnet-5-5`, `claude-haiku-5-5`,
`claude-fable-5-2`, `kimi-k3.1-pro`, `kimi-k3.1-pro-highspeed`, `kimi-k3`, `gpt-6.2-sol`,
`gpt-6.2-astra`, `gpt-6-luna`, `qwen4-max`, and `qwen3.8-flash`. The DeepSeek models need `DEEPSEEK_API_KEY` in `.env`
and send your question, papers, and results to DeepSeek's servers.
`deepseek-v4-pro` cannot see images, so it cannot read figures in papers or
check the figures it draws.

The Kimi models `kimi-k3.1-pro`, `kimi-k3.1-pro-highspeed`, and `kimi-k3` need
`MOONSHOT_API_KEY` in `.env`, from the China platform (platform.moonshot.cn),
and send your question, papers, and results to Moonshot's servers. They accept
only effort `low`, `high`, or `max`, and their cost estimate is in CNY (`¥`).

The OpenAI models `gpt-6.2-sol`, `gpt-6.2-astra`, and `gpt-6-luna` need
`OPENAI_API_KEY` in `.env` and send your question, papers, and results to
OpenAI's servers. Requests are sent with `store: false`, so OpenAI keeps no
conversation. They accept effort `low`, `medium`, `high`, or `xhigh`.

The Qwen models `qwen4-max` and `qwen3.8-flash` need `DASHSCOPE_API_KEY` in
`.env`, from Alibaba Model Studio (Bailian) in the Beijing region, and send
your question, papers, and results to Alibaba's servers. `qwen4-max` accepts
effort `low`, `high`, or `xhigh`; `qwen3.8-flash` accepts `low`, `medium`, or
`xhigh` and is treated as unable to see images until that is verified. Their
cost estimate is in CNY (`¥`).

`--effort` (and `/effort` in chat) sets how hard the model thinks: `low`,
`medium`, `high` (default), `xhigh`, or `max`. Each task records its model and
effort in `manifest.json`. `/model` keeps the effort when the new model accepts
it and otherwise moves to its nearest level (the lower one on a tie), and says
so.

### Chat

Ready-made prompts, in Chinese, Japanese, and English, are in `examples/prompts/`;
`examples/prompts/common-ancestor-reproduction.md` reproduces a stubborn-mining
experiment from a paper and draws a comparison figure.

For follow-up questions, start a conversation instead:

```bash
uv run abc-harness chat
```

Type a request and press Enter (Alt+Enter, or Esc then Enter, for a new
line; the arrow keys recall earlier input). Each request runs as its own
task, with its own directory, approval, report, and limits, so a
follow-up such as "now with 1000 nodes" gets a new plan to approve. The agent
remembers the earlier tasks of the conversation: the harness gives it each
one's question, plan, results, figures, and final answer, and it can read
their files. A request the agent answers without proposing a plan is a chat
reply: it is still recorded, but under
`runs/sessions/<session_id>/replies/<task_id>/`, so `runs/` lists only tasks
with a plan. Ctrl-C during a task stops that task and returns to the prompt;
Ctrl-C or Ctrl-D at an empty prompt leaves. Commands: `/tasks` lists the
conversation's tasks,
`/model` shows the model and the available ones and `/model <name>` switches
the following tasks to another listed model,
`/effort` shows the effort and `/effort <level>` sets it for the following tasks,
`/status` shows the model, effort, limits, task count, estimated cost, and disk use,
`/judge [n]` asks a model to judge a task's answer (see [Ask a model to judge the answer](#ask-a-model-to-judge-the-answer)),
`/clean [days]` frees disk space (see [Free disk space](#free-disk-space)),
`/new` starts over, `/help`, and `/quit`. The conversation's log is
`runs/sessions/<session_id>/session.jsonl`.

`uv run abc-harness trace summary runs/<task_id>` counts the task's model
calls, tokens, tool calls, and errors.

Run `uv run abc-harness trace check runs/<task_id>` to audit saved evidence offline.
It compares run starts with the plan version and approval records, checks that edited plans passed
validation before formal runs, checks that every completed run kept its raw output and names the kept metric
script that measured it, and checks results.json against the two metric tables in report.md. It does not
rerun metric scripts; see [Check a result](#check-a-result) for that.
Exit codes: 0 for consistent evidence, 1 for a contradiction, 2 for insufficient evidence
(including older run starts without a plan version). It does not grade the agent's prose,
but it does look for every number of the agent's final answer in what the task saw or produced
(tool results, your messages, the plan, results, and report tables, never the agent's own words).
A number without a source is a `WARN` line, not a failure: it may be one the agent derived, such
as a ratio, or one it got wrong, so check it. Warnings do not change the exit code.
The harness runs this check by itself when a task that executed a plan ends:
the run statistics show its verdict (with the problems found, if any), and
`trace_check.json` in the task directory keeps the full result.

## Ask a model to judge the answer

`uv run abc-harness judge runs/<task_id>` (or `/judge` in chat, `/judge 2`
for task 2 of `/tasks`) asks a model whether the agent's final answer follows
from the task's results: does it call a difference within the spread "clear",
or generalise past the tested parameters? It shows the judge model and an
estimated cost first; Enter judges. The default judge is another model than
the task's own, since a model favours its own answers; `--model` picks one.

It only judges a task that executed a plan and whose evidence check found no
contradiction, and it sees only saved artifacts: your question, the plan, the
harness's tables, the validation check, the evidence check, and the answer.
The score (0 to 10), the reason, and the sentences it faults go to
`judge.jsonl` and the run statistics, labelled as model-assessed. It is
advice: it never changes the task, its report, or its status.

## Free disk space

`runs/` grows mostly with the agent's sandbox builds in each task's
`workspace/scratch/`. `uv run abc-harness clean` lists what can go and removes
nothing; add `--yes` to remove it. It removes only:

- the sandbox files in `workspace/scratch/` of tasks that have ended, leaving a
  `REMOVED.md` note in their place;
- with `--older-than DAYS`, whole tasks that ran no simulation (rejected, or
  ended without running a plan, chat replies included) and started more than
  that many days ago.

Raw output, plans, approvals, traces, and reports of every other task are
kept, and a running task is never touched. In chat, `/clean` (or `/clean 30`)
shows the same list and asks before removing; Enter means no. Chat also says
so at startup when `runs/` is over 5 GB.

## Check a result

Open `runs/<task_id>/report.md`. It lists planned versus completed runs, the
mean of each metric per configuration, and every run with links to its raw
output and to the source diff it ran with.

Every metric value comes from the agent's metric script, kept beside the
results as `analysis/metrics-<hash>.py` and named in each run's entry of
`results.json`. The report lists each metric with the definition you approved;
read the script to check it computes that. To recalculate one run, run the
script with that run's folder as `/data` and an empty folder as `/out`; it writes
`/out/metrics.json`. The examples in `examples/metrics/` use only the Python
standard library:

```bash
mkdir -p /tmp/out && sed -e 's|"/data"|"runs/<task_id>/raw/interval-30s__seed-1"|' -e 's|"/out"|"/tmp/out"|' \
  runs/<task_id>/analysis/metrics-<hash>.py | python3 - && cat /tmp/out/metrics.json
```

The values must equal that run's row in `report.md` and its entry in
`runs/<task_id>/results.json`.

## What a task directory holds

| Path | Contents |
|---|---|
| `plan.toml`, `plan.json` | the plan file as written (run mode), and the executed plan's canonical form, whose SHA-256 is the plan version |
| `plans/` | every plan version proposed in the task |
| `approvals.jsonl` | every decision, bound to a plan version |
| `trace.jsonl` | every event, with active and waiting time and the stop reason |
| `history.md` | (agent tasks) every message of every context window, with full tool results |
| `figures/` | (agent tasks) each figure the agent drew: PNG, SVG, the script that drew it, its output, and `index.json` with the captions; the report shows them |
| `literature.json`, `papers/` | (agent tasks) searches, found and opened library papers, full texts, PDFs and their parser output, viewed figures |
| `manifest.json` | simulator commit, image ID, command, limits, PDF parses, and task status; `images` names each image the task ran and its versions file |
| `images/<name>.txt` | what each image the task ran holds: Python and system packages, simulator commit |
| `results.json`, `report.md` | per-run status and metrics, and the readable report |
| `answer.md` | the agent's final answer on its own (also in `report.md` under "Agent summary"); the judge and the number check read it |
| `raw/<run_id>/` | the simulator's own output: `stdout.txt`, `blockList.txt`, `static.json` from SimBlock; `result.xlsx` and one CSV per sheet from BlockSim |
| `changes/<run_id>.diff`, `changes/edits.diff` | the parameter and seed edits applied to each run's source, and the agent's permitted edits |
| `validation.json` | the validation check's runs and verdict, for a plan with permitted edits |
| `judge.jsonl` | every judgment you asked for: score, reason, faulted sentences, judge model, prompt hash, tokens, and estimated cost |
| `trace_check.json` | the verdict and findings of the `trace check` the harness ran when the task ended (only for a task that executed a plan) |
| `sandbox/` | every sandbox exec command and its output |
| `workspace/` | `original/` (the simulator source copied from the image, never changed), `edited/` (the agent's copy), `scratch/` (its builds and tests), and `runs/` (each simulation run's source copy, removed after its output is saved) |

## Develop

```bash
make check         # lint and offline tests; run before every commit
make test-docker   # integration tests against the execution image
make test-live     # the real model APIs and literature services; needs .env
```

| Read | For |
|---|---|
| [AGENTS.md](AGENTS.md) | rules and definitions for changing the repo |
| [docs/README.md](docs/README.md) | the index of all docs |
