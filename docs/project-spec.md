# ABC Harness

ABC Harness turns a researcher's question into a reproducible blockchain simulation. From a local CLI, the researcher describes an idea, reviews the proposed experiment, and approves it. The agent then runs the experiment and returns a report linked to the underlying data.

The first release supports idea-driven experiments with [SimBlock](https://github.com/dsg-titech/simblock) and the Bitcoin model of [BlockSim](https://github.com/maher243/BlockSim). [architecture.md](architecture.md) describes the system as built. [AGENTS.md](../AGENTS.md) defines the rules for changing this repository, and the [development plan](development-plan.md) defines the milestone order.

Terms such as task, plan version, simulation run, and citation are defined in the [glossary](glossary.md).

## What a researcher can do

1. **Describe an experiment.** Enter a question in natural language. The agent identifies the comparison, the variable to change, and the metric to measure. It asks for clarification when a missing detail would change the meaning of the result.
2. **Review the evidence.** When the plan needs a reference, the agent searches academic indexes and preprints, limited to named venues when that fits the question. The plan links each cited paper to the assumption, parameter, or metric it supports.
3. **Approve a plan.** The plan names the simulator, explains why it fits, and lists the baseline, parameters, repetitions, seeds, metrics, permitted edits, and, when the agent proposes one, a validation check for new code. The researcher can approve, request changes, or reject it through the CLI.
4. **Inspect the result.** The agent executes the approved plan, checks which simulation runs completed, and reports measurements with links to the raw output. When a simulator cannot represent an assumption, the agent explains the limitation before execution. On request, the researcher can export the modified simulator source.

## MVP boundaries

- Use one agent loop and a local CLI. The model client supports a fixed list of models from five providers behind one thin interface: Claude (Opus 5.5 by default, Sonnet 5.5, Haiku 5.5, Fable 5.2), DeepSeek (`deepseek-v4-pro`, `deepseek-flash`), and Kimi on Moonshot's China platform (`kimi-k3.1-pro`, `kimi-k3.1-pro-highspeed`, `kimi-k3`), Qwen on Alibaba Model Studio's Beijing region (`qwen4-max`, `qwen3.8-flash`), the latter three through their Anthropic-compatible APIs, and OpenAI (`gpt-6.2-sol`, `gpt-6.2-astra`, `gpt-6-luna`) through its Responses API, translated to the same interface. The researcher supplies each provider's API key in `.env`, which also holds any other external service key. A model that cannot see images (`deepseek-v4-pro`) cannot read figures or check its own figures; the tools say so instead of pretending.
- Run the harness on the researcher's Mac. The initial target is an Apple M5 with 32 GB of memory. Simulators run in a local Docker container (see [Execution environment](#execution-environment)).
- Apply two hard limits to each task, **active runtime** and **LLM calls**, with the values in [Limits](#limits). Active runtime excludes time spent waiting for the researcher and time spent parsing PDFs; the trace records both separately. The limit exists to stop a model that spins; a PDF parse is not model work, so it has its own timeout per PDF instead. Every model call counts toward the call limit, including calls made for summarization or by any future sub-agent. Each model call, with its retries, may use only the task's remaining active time, and a response that arrives after the limit, even a final answer, leaves the task `stopped_by_limit`. Stop when either limit is reached and preserve partial results.
- Use the Human Interaction tool for clarification and plan approval. Bind approval to the displayed plan version.
- Limit writes to the task workspace and the files explicitly permitted in the approved plan.
- Keep the first release focused on literature-assisted experiment planning and execution. Full paper reproduction, additional simulators (such as BlockEmulator), custom tools, a web interface, sub-agents, and LLM Ops beyond the trace, the run statistics, and the on-demand [judge](#judge) (diagnosis of failed tasks, release gates, and judged offline evaluation suites) are future work.
- Deliberately not built: DBLP and IEEE Xplore search, BlockSim's Ethereum model, automatic retry of a failed simulation run (the report shows it as failed), and memory across conversations (a `MEMORY.md` or `USER.md`). The researcher's own [skills](#skills) are supported; skills that ship with the harness are not.

## Limits

Every number that bounds a task lives in this table; other documents name the limit and link here. The code holds the same values, and the column "Set in" says where.

| Limit | Value | Set in |
|---|---|---|
| Active runtime per task (waiting for the researcher and parsing PDFs excluded) | 2 hours; `--time-limit-seconds` changes it | `execution/limits.py` |
| LLM calls per task, summary calls included | 500; `--llm-call-limit` changes it | `execution/limits.py` |
| Output per model reply, thinking included | 65,536 tokens | `agent/model.py`, `agent/context.py` |
| Soft context limit: compress before an input this large | 106,496 tokens | `agent/context.py` |
| Hard context limit: input plus one full reply | 180,224 tokens | `agent/context.py` |
| Reply of the summary call, thinking included | 32,768 tokens | `agent/context.py` |
| Summary length | 1,500 words | `agent/prompts/compact.md` |
| One tool result in the context window | 8,192 tokens | `agent/context.py` |
| Simulation run and sandbox exec container | 2 CPUs, 4 GB of memory; each run's timeout is set by its plan | `execution/runner.py` |
| PDF parse container | 6 CPUs, 6 GB of memory, 15-minute timeout | `execution/runner.py`, `literature/pdf.py` |
| Figure script container | the simulation container's CPU and memory, 120-second timeout | `execution/figures.py` |
| Model calls per judgment (one retry for an unreadable verdict) | 2 | `agent/judge.py` |
| Output per judge reply, thinking included | 16,384 tokens | `agent/judge.py` |
| Time per judge call, retries included | 120 seconds | `agent/judge.py` |
| Docker Desktop memory | 12 GB, to parse a PDF beside a simulation run | the researcher's Docker settings |
| Cloud spend per task, Modal runner only: each sandbox's lifetime times its CPU and memory at list prices, checked before and after every sandbox, so a task can pass it by one sandbox's cost | $3, about an hour of 8 parallel sandboxes; `--cloud-limit-usd` changes it | `execution/limits.py`, prices in `execution/modal_runner.py` |
| Simulation runs at once per task (Modal runner only) | 8 | `execution/modal_runner.py` |
| A sandbox's lifetime on Modal's side, the backstop if the harness dies | its command's timeout plus 5 minutes, plus 2 s per 5 MB uploaded for sandbox exec, figures, and PDFs, whose folders travel in and out | `execution/modal_runner.py` |

## Simulator selection

Each supported simulator has a capability card in the repository. A card lists what the simulator models, which parameters can be changed and how, which outputs and metrics it produces, known limitations, and the pinned revision. The plan must justify the simulator by citing entries from its card. When the researcher names a simulator, the agent reads only that card and does not compare; otherwise it reads every card and justifies its choice against the others. When neither simulator can represent the experiment, even with permitted edits, the agent names the missing capability and stops before execution.

## Approval lifecycle

- Before approval, the agent may only read files, search literature, and ask the researcher questions.
- The researcher can approve, request changes with comments, or reject. A change request produces a new plan version that needs its own approval. A rejection ends the task without starting any simulator container.
- The harness writes each decision to the artifact directory with the plan hash and version. The runner and sandbox exec refuse to start unless an approval for the current plan version exists.
- A change to the simulator, parameters, metrics, permitted edits, or validation check requires a new plan version and fresh approval. The execution image is not part of the plan or the approval: a task uses its simulator's current image throughout, the same one for the source the agent reads, its sandbox commands, and every run, and the manifest records that image's ID. Rebuilding an image therefore changes no plan version, and an old plan.json that still names an image runs in the current one.
- Each decision names who made it. The researcher makes every decision, with two exceptions that approve every plan without a review: a tuning run (`abc-harness tune`, [tuning](test/tuning.md)), where the tuning script also answers the agent's questions with a fixed reply so the harness can be measured unattended; and auto mode ([glossary](glossary.md)), which the researcher turns on with `ask --auto`, `chat --auto`, or `/auto` in chat, still shown each plan and still asked the agent's questions. The approval record and the report name the tuning script or auto mode.
- A task may run up to 4 approved plan versions, one after another, each with its own approval and configuration names new to the task; they share the task's limits. The agent runs a plan in parts (configurations and seeds it selects) and never runs a simulation run twice.
- Retrying one simulation run once after a transient failure, with an unchanged configuration, would not require new approval, and the trace would record the retry. The harness does not retry yet: a failed run is reported as failed.

## Permitted edits

- **Parameters.** The harness applies parameter values from the approved plan to the task workspace. The agent does not edit parameter files directly.
- **New or modified code.** When a simulator lacks a required capability, such as a selfish mining strategy, the plan lists the files the agent may create or change, describes the intended behavior, and may state a validation check. The agent proposes one by default when it adds new behaviour that a known result can check, and none for a small change or when nothing exists to check against; a plan without one is shown and reported as not validated, and the researcher can ask for a check. For selfish mining, the check can compare the simulated revenue share against the closed-form result of Eyal and Sirer (2014) within a stated tolerance, check that the strategy publishes its private chain at the right events, or both.
- Approval covers the scope of the edit, not a specific diff. After approval, the agent writes, builds, and tests the code in the task workspace. If the plan has a validation check and it passes, the experiment proceeds without another review. If it fails, no configuration runs until the agent's fixed code passes, and the report explains any failure. The agent cannot relax the validation check without a new plan version.
- The validation check runs a stated configuration and seeds on the edited source, then a check script that is part of the plan: it reads those runs' raw output and metrics and passes if it exits 0. The researcher approves the script with the plan, and the harness runs it and records its output; the agent cannot change it after approval. It runs before the first run of the edited source, and again before any later run whose edited source differs from the one it passed on, so it always gates the code that runs.
- The agent edits files only with its write tools, and only the files the approved plan permits. Its own tests and builds go to a scratch directory. At every `run_plan` the harness refuses to run if any other source file differs from the original, and saves the diff of the source it runs; each run records that source's hash.
- A configuration can run the original source instead of the edited one, for example an honest-mining baseline next to a selfish-mining strategy.
- **Metrics.** The plan names each metric with a definition the researcher approves. After approval the agent writes a metric script, which the harness runs on each completed run's raw output in the plot image, with no network and the raw output read-only; it writes one number per metric, or null where a metric does not apply (for example a strategy's metric on a run of the original source). A script failure fails that run with the script's error; the agent may select configurations and seeds of one approved plan and explicitly remeasure their saved outputs with a working or archived script, and every value names the kept script version that computed it. A quantity the raw output lacks needs edited source that prints it for the script to read.
- The artifact directory always contains the full diff against the pinned simulator revision. `abc-harness export <task_id>` packages the modified source for the researcher.

### Sandbox exec

- Sandbox exec runs the agent's build and test commands in the execution image after approval of a plan with permitted edits. The edited source is read-only there; only the scratch directory is writable. It has no network and no host environment.
- Sandbox exec output never counts as a result. Only simulation runs of the approved plan enter `results.json` and the report.
- A plan's validation check, when it has one, still gates the experiment, whatever the agent's own tests show.
- Every sandbox command and its output go to `trace.jsonl` and `sandbox/`, and the agent's test files stay in the artifact directory.
- Sandbox exec time and the model calls around it count toward the task's limits.

## Execution environment

Simulators run in a prebuilt Docker image with pinned simulator revisions, no network access, and no API key. Each image's entrypoint applies a run's parameters and seed and runs the simulator; `propose_plan` runs the entrypoint's own parameter check on each configuration before review, so a plan with a parameter the simulator would not accept is refused with the reason and never reaches the researcher. The harness and model client stay on the host. [architecture.md](architecture.md#execution-environment) describes the mechanism.

Since [M5.4](development-plan.md#m54-cloud-runner-done-2026-11-25), the same images run in Modal Sandboxes, the default, so a researcher needs no Docker; Docker stays for local work. The researcher chooses the runner (`modal` or `docker`); the agent cannot. Sandboxes have no network and no API key, and the harness, not the agent, creates and removes them. Modal builds each image from its Dockerfile in the researcher's own account. Plans do not pin an execution image on either runner, so approval does not cover the environment: the manifest records the image each task used and the versions it holds. The simulator and plot Dockerfiles pin every dependency; the PDF parser's pins only its MinerU release. Simulation inputs and outputs then pass through Modal, a third party. A spike on 2026-11-24 ran one SimBlock run locally (arm64) and on Modal (x86_64) from the same inputs and seed: every raw output was byte-identical except SimBlock's own wall-clock line in `stdout.txt`, and the sandbox reached neither DNS nor TCP.

## Literature sources

- A search covers all venues and preprints (OpenAlex, plus Semantic Scholar when the researcher configures its API key in `.env`), or only the venues the agent names among those both services can filter by: FC, AFT, and IEEE ICBC (Semantic Scholar with a key, OpenAlex otherwise). A researcher who wants those venues searched first says so in a skill.
- DBLP is not used: it answers automated requests with a bot check (see [gotchas](context/gotchas.md)). IEEE Xplore may be added when the researcher configures an API key.
- The researcher can keep PDFs in a local library (`papers/`, or `--library`). The harness lists them for the agent and parses one only when the agent opens it; the researcher names a paper in the request to have it read, and the agent checks the list before searching online. An opened library paper can be cited like a found one. Reading a paper keeps nothing; the agent keeps a paper it read with `save_paper`, when the researcher asks or the paper supports an approved plan, optionally in a folder. The harness saves the PDF named by title, records it in the library's `index.json` (keyed by file content, so moved files keep their record), and refuses a duplicate by file, arXiv id, DOI, or title; a later task reads a kept arXiv paper from arXiv's HTML and falls back to the PDF. Above 100 PDFs, the terminal suggests removing some.
- Full text comes from two tracks. For a paper with an arXiv version, the harness reads arXiv's HTML rendering, with tables as text and figures as images; figures in SVG are not viewable. When arXiv has no HTML for the paper, and for every PDF from the local library, the PDF parser (MinerU, in its own container without network) turns the PDF into text, LaTeX formulas, tables, and cropped figure and table images. Papers without an arXiv version that are not in the local library are available by abstract only.
- Text parsed from a PDF is machine-recognized and labelled so in the saved text, the tool result, and the report. In our tests 96 to 98% of sentences matched arXiv's HTML exactly, but table numbers lost decimal points. So the agent cites a value from such a table only as a figure reading, after viewing the table's image; the harness refuses a quote taken from it.
- Parsing a 20-page paper takes 1 to 6 minutes on CPU, mostly for formulas. Each parse is cached by the PDF's content and the parser image, so the same paper is parsed once.
- A plan cites a paper with the parameter, assumption, or metric it supports and either a quote copied from the paper or a figure reading. The harness checks that the paper came from a search in the same task or was opened from the local library, and that its quote appears verbatim in the abstract or saved full text, or its figure reading names a figure the agent viewed in the task. It does not refuse the plan: the review lists each citation it could not confirm, and the researcher decides. Citations are part of the plan, so the approval covers them, and the review marks figure readings as approximate.
- The artifact directory keeps every search, found paper, figure list, viewed figure, and the source of each full text in `literature.json`, and each full text, PDF, parser output, and viewed figure image in `papers/`. The manifest records each PDF parse with the parser image ID, the MinerU and model revisions, and the time it took. The report lists each citation with the place the harness found its quote, or, for a figure reading, the image it was read from and a note that it is approximate and not checked against text.

## Run and task status

- Each simulation run ends as `completed`, `failed`, `timeout`, or `missing`. A run is `completed` when the simulator exits with status 0 and its expected output parses. A planned run that never started is `missing`, whether a limit stopped the task or the agent never requested it.
- Each task ends as `completed`, `partial`, `stopped_by_limit`, `rejected`, `not_executed`, or `failed`. A task is `completed` only when every planned simulation run of every plan it ran completed and any validation check passed. A task is `not_executed` when the agent ends without running a plan, for example because no simulator can represent the question.
- The harness writes the report and manifest for every status, including partial and stopped tasks.

## What each task saves

Give each task an ID and an artifact directory. Save the approved plan and all decisions, cited sources, simulator revisions and image digest, configuration, code changes, validation results, random seeds where available, raw output, figures with the scripts that drew them, and a short report.

When a task that executed a plan ends, the harness also copies its answer, report, results, validation, figures, and code (the metric script and the agent's edits as a diff, in `code/`) to the results folder `results/<date>-<plan title>-<id>/` and lists it in `results/README.md` with its source directory, so the researcher finds every result there, and the run statistics name that folder. The copy is for reading; the artifact directory stays the evidence. `abc-harness results` rebuilds the folder from `runs/`.

A chat session (`abc-harness chat`) is a conversation of several tasks: each researcher request runs as its own task with its own approval, report, and limits. The harness gives each new task the earlier tasks' questions, plans, results, figures, and final answers from their records, and lets the agent read their artifact directories; a paper is cited only if found or opened again in the new task.

After a plan runs, the agent may draw static figures of the task's results. It writes a matplotlib script, which the harness runs in the plot image with the results read-only and no network. The script, PNG, and SVG are kept together, and the report shows each figure with its caption and a link to its script, so every plotted value can be traced to the results. Include enough information to rerun the experiment.

Append events to `trace.jsonl` as work happens. Show brief progress, retries, and errors in the terminal. Record model calls with the model's summarized thinking, tool calls, active and waiting time, errors, and the final stop reason. At the end, print the run statistics: time, model calls and tokens, tool calls, and completed simulation runs. Record token usage when the provider supplies it and label cost estimates as estimates.

## Skills

- A skill is the researcher's own instruction file, `skills/<name>/SKILL.md`, with a `name` (the folder's name) and a `description` saying when it applies. Use one for a preferred way of running an experiment, a tone for answers, or the settings and method of an experiment that must stay fixed. `skills/` is the researcher's, like `papers/`; only its guide `skills/README.md` and the template `skills/example/`, which the harness never loads, are in the repository.
- Every task lists the skills in its system prompt by name and description, and the agent reads one with `read_skill` when the request matches. Without skills, the agent is not offered `read_skill` at all. The researcher can pin a skill so the agent gets it whole in the system prompt, where it survives context compaction: `/skills <name>` in chat pins it to the next request only, after which it is cleared (pin it again to use it again; `/skills off` unpins before sending), and `ask --skill <name>` pins it to that task.
- A skill instructs the agent only. Approval, limits, permitted edits, and the validation check are enforced in code, and a skill cannot change them. A pinned skill is not enforced either: the researcher checks the plan against it at review.
- The manifest records each skill a task used, pinned or read, with its SHA-256, and the report lists them. Tuning runs load no skills, so their results stay comparable.

## Judge

After a task that executed a plan, the researcher may ask a model to judge whether the agent's final answer is supported by the task's results: `abc-harness judge runs/<task_id>`, or `/judge` in chat. The judgment is advice for the researcher, labelled as model-assessed, and never changes the task's status, report, or evidence.

- **When.** Only on request, and only for a task that executed a plan. The harness shows the judge model and an estimated cost first and asks before calling it.
- **What the judge sees.** Only saved artifacts: the researcher's question, the executed plan, the harness-computed Results table, the validation verdict, and the agent's final answer. Each part has a length cap; nothing is sent to the judge that the task did not already send to a model, and keys are redacted.
- **What it scores.** One dimension in the first version, `conclusion_supported` from 0 to 10: does every claim of the final answer follow from the results, without overstating a difference within the spread or generalising past the tested parameters? The judge must check each number before scoring, and quote the sentences it faults.
- **Tuning questions.** In a tuning run, a task of kind `question` (no simulation needed, [test set 1](test/testset_1.md)) is scored on a second dimension, `answer_quality` from 0 to 10, by a second rubric: is the answer correct against the task's reference points, are its sources ones the agent read in the task, and did it avoid a plan it did not need? The judge sees the question, the reference points, the results of the agent's reading tools (cards, papers, files) from the trace, the number of plans proposed, and the answer. This dimension exists only in tuning runs, since only they have reference points.
- **Which model.** `--model` chooses it; by default the first listed model with a key in `.env` that is not the task's own model, because a model favours its own answers. A judgment by the task's own model is allowed but recorded as such.
- **Limits.** A judgment runs after the task ended, so it does not use the task's limits; it has its own (see [Limits](#limits)).
- **Record.** Each judgment appends one line to `judge.jsonl` in the task directory: the score, the reason and quoted sentences, the judge model and effort, the prompt's hash, token usage, estimated cost, and the time. An unreadable verdict is recorded as `no_verdict`, never guessed. The run statistics show the latest judgment.

## Acceptance criteria

| Capability | How to verify it |
|---|---|
| Simulator integration | Run one real example with each supported simulator. Record its revision, command, configuration, and output. |
| Literature retrieval | Give the agent a question that needs a reference without supplying a paper. Verify that it finds a relevant source and uses it to justify a specific choice in the plan. |
| Library paper | Put a paper's PDF in the local library and name it in the request. Verify that the report cites it, that the citation is labelled as machine-recognized, and that a value from one of its tables is cited as a figure reading. |
| Simulator selection | Verify that the agent explains its choice using the capabilities required by the experiment. If neither simulator fits, it identifies the missing capability. |
| Plan approval | Approving a plan allows the corresponding run to start. Rejecting it starts no simulator container. Revising it requires approval of the new version. |
| Permitted edits | A change to a simulator source file the approved plan does not permit, and any write outside the task workspace, is refused; builds and tests in `scratch/` are allowed. Agent-written code that fails its plan's validation check does not run the configurations, and the report explains why; edited source without a check is labelled not validated. |
| Result verification | Match planned configurations and repetitions against completed runs. Recalculate a reported metric from raw output with the kept metric script. A deliberately omitted run must appear as missing in the report. |
| Controlled stopping | Exercise the time and call limits using smaller test budgets. Verify that the harness stops, removes active containers, and retains the trace and available results. |

## Delivery order

The [development plan](development-plan.md) lists the milestones, their demonstrations, and their acceptance checks. In short: first run an ordinary SimBlock example from plan approval to a checkable result, then add the agent loop, BlockSim and simulator selection, literature retrieval, and agent-written code. The MVP demonstration compares honest mining and selfish mining across mining-power shares, measuring reward share. Before treating the results as validated, document the strategy reference, reward definition, baseline, and simulator assumptions. An unexpected result is a valid outcome to report.
