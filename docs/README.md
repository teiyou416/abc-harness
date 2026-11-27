# docs: what is in here

Start with [AGENTS.md](../AGENTS.md) at the repo root. It routes each kind of
change to the one file that covers it. This folder holds those files.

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

## Measurements

- [image-versions.md](image-versions.md): what the maintainer's verified build of each execution image contains, to compare with your own build.
- [test/tuning.md](test/tuning.md): the tuning runs, the baseline and every run after a change, to compare prompts and architecture.
- [test/testset_1.md](test/testset_1.md): the tasks tuning runs use from now on (questions, parameter tasks, code tasks) and how each kind is scored.

## Reviews

- [Code health review](code-health-review.md) covers maintenance risks, supporting evidence, and the three recommended refactors.

## The rulebook

| File | What it answers |
|---|---|
| [context/conventions.md](context/conventions.md) | how much process a change needs, where code goes, testing, git |
| [context/gotchas.md](context/gotchas.md) | traps someone already stepped on |
