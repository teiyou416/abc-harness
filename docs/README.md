# docs: what is in here

Start with [AGENTS.md](../AGENTS.md) at the repo root. It routes each kind of
change to the one file that covers it. This folder holds those files.

## Find code by task

| Change | Start here |
|---|---|
| CLI, chat commands or tuning | [CLI dispatcher](../src/abc_harness/interfaces/cli.py) |
| Model behavior or tool access | [Agent loop](../src/abc_harness/agent/loop.py), [workflow rules](../src/abc_harness/agent/prompts/rules.md), [tool registry](../src/abc_harness/tools/__init__.py) |
| Plan fields, approval or execution | [Plan schema](../src/abc_harness/planning/plan.py), [approval records](../src/abc_harness/planning/approval.py), [task lifecycle](../src/abc_harness/execution/task.py) |
| Simulator parameters or raw output | [Simulator descriptors and cards](../src/abc_harness/simulators/), [image entrypoints](../docker/) |
| Other components | [Complete module map](architecture.md#module-map) |

## Start here

- [status.md](status.md): what works, what is broken or not verified, and
  what comes next. Rewritten whole rather than appended to.
- [development-plan.md](development-plan.md): milestones in dependency order,
  each with a demonstration and acceptance checks.

## What we are building

| File | What it answers |
|---|---|
| [project-spec.md](project-spec.md) | goals, MVP boundaries, required behaviour, acceptance criteria |
| [architecture.md](architecture.md) | the current architecture diagram, how the system works, and which module is which part |
| [glossary.md](glossary.md) | the project's terms and the words to avoid |
| [dashboard.md](dashboard.md) | the design of the planned local web page (M9), with the decisions behind it |

## Measurements

- [image-versions.md](image-versions.md): what the maintainer's verified build of each execution image contains, to compare with your own build.
- [test/tuning.md](test/tuning.md): the tuning runs, the baseline and every run after a change, to compare prompts and architecture.
- [test/testset_1.md](test/testset_1.md): the tasks tuning runs use from now on (questions, parameter tasks, code tasks) and how each kind is scored.

## Examples

- [examples/prompts/common-ancestor-reproduction.md](../examples/prompts/common-ancestor-reproduction.md): chat prompts that ask the agent to reproduce one experiment of the Common Ancestor paper.

## The rulebook

| File | What it answers |
|---|---|
| [context/conventions.md](context/conventions.md) | how much process a change needs, where code goes, testing, git |
| [context/gotchas.md](context/gotchas.md) | traps someone already stepped on |
