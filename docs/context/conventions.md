# Conventions

How changes get made in ABC Harness, for the maintainer and coding agents
alike. A rule that a test can enforce belongs in the test instead of here, and
`AGENTS.md` lists those under "What `make check` blocks".

## 1. Language

Everything written into the repo is English. Conversation with the maintainer
is in Chinese. `AGENTS.md` hard rules 1 and 2 give the details.

## 2. How much process a change needs

Process scales with how much work is thrown away if the change is wrong, and
with whether other code depends on what changes.

| Tier | Examples | What to do |
|---|---|---|
| **Direct** | a bug fix, a test, a doc fix, a metric script, a gotcha | Make the change and run `make check`. |
| **Short plan** | a new CLI command, a new tool, a new simulator | Post a 5 to 10 line plan in chat and wait for the maintainer's yes. |
| **Design change** | the agent loop, the tool-call contract, the plan schema, the approval gate, the runner, the limits, the execution image, anything that changes what a hard rule protects | Update `docs/architecture.md` or `docs/project-spec.md` first and get the maintainer's yes before writing code. |

When unsure which tier applies, ask. A question costs less than rework.

## 3. Where code goes

The package `src/abc_harness/` has one folder per layer: `agent/`, `tools/`,
`execution/`, `planning/`, `literature/`, and `simulators/`, with
`interfaces/` (the command line, the terminal chat, and the dashboard) on top. The
[module map](../architecture.md#module-map) says what every file does.

- A module imports only from its own layer or a lower one (order: entry,
  agent, tools, execution, then planning and literature side by side,
  simulators). If a lower layer needs
  something from a higher one, move that code down or pass it in as a
  callback, as `execution/task.py` takes the review function.
- A new module gets a row in the module map in the same commit.
- Put a new file in an existing folder. Add a folder only when a group of files
  shares one job that no folder has.
- In `interfaces/`, terminal code goes in `terminal/` and dashboard code in
  `web/`; neither imports the other. What both need goes in `common/`, which
  imports neither. `cli.py` parses the command and starts either one.

- A new simulator is a run image Dockerfile with an entrypoint (`docker/<name>/abc_run.py`
  installed as `/opt/abc-harness/run`), the matching source, toolchain and
  `/opt/abc-harness/<name>/run` lines in `docker/playground/Dockerfile`, a
  capability card, and `src/abc_harness/simulators/<name>.toml`; no Python
  harness code changes.
- A new agent tool is one module in `tools/` that exports `SPEC` (the
  definition sent to the model) and `run(ctx, args)`, added to the explicit
  list in `tools/__init__.py`. It reads and changes task state only through
  `ToolContext`, never calls the model or another tool directly, signals a
  refused request by raising `ToolError`, and ends the task by raising
  `EndTask`. Closely related tools may share a module.
- Code under `src/` never imports from `tests/`.
- Simulator source never enters this repository. The execution image fetches it
  at a pinned commit.

## 4. Testing

- Tests live in `tests/`. Plain tests run offline with no Docker and no API
  key. Tests that need Docker carry `@pytest.mark.docker`, real Modal tests carry `@pytest.mark.modal`, and tests that call
  a real model or API carry `@pytest.mark.live`. The judge evaluation, which
  scores the gold cases in `tests/fixtures/judge/` with a real model, carries
  `@pytest.mark.judge_eval` and runs only with `make eval-judge`.
- Every behaviour change gets a test. A bug fix adds the case that would have
  caught the bug.
- **Prove the test can fail.** Break the code it guards, watch it go red, and
  put the code back. Mention what you broke in the commit body.
- Test the guards of the hard rules directly: a rejected plan starts no
  container, an unapproved plan version cannot run, a run uses exactly the
  approved source snapshot, the API key is absent from container environments
  and traces, and each limit stops a task under a small test budget.
- Write a guard as a closed set: allow what is named and refuse the rest.
- Never assert that a string appears in source code. Import the function and
  call it.
- A test double lives in `tests/doubles/` and says in its docstring what it
  replaces.

## 5. Git, branches and commits

Every push to either long-lived branch, and every pull request into one, runs
the GitHub Actions `check` job on Ubuntu 24.04. It installs the Python version
in `.python-version`, runs `uv sync --locked`, and runs `make check`.

| Branch | Holds | Receives changes from |
|---|---|---|
| `main` | the last state of `dev` that was checked and ran correctly | `dev` only |
| `dev` | integrated work in progress | work branches only |
| `feature/<name>`, `fix/<name>`, `docs/<name>` | one or more related changes | direct commits |

The workflow for every change:

1. `git switch dev && git switch -c feature/<name>`.
2. Commit on the work branch. Before each commit, run `make check` and confirm
   with `git branch --show-current` that you are not on `main` or `dev`.
3. Merge the work branch into `dev` locally with a merge commit
   (`git merge --no-ff`), after `make check` passes on the merge.
4. Merge `dev` into `main` locally with a merge commit after the relevant
   Docker, Modal and live tests and the current milestone demonstration pass.
5. Push `dev` and `main`, and check that the `check` job passes on both. A
   pull request is optional; it runs the same job before the merge.

Commit messages and content:

- A commit message describes the code, not the conversation. The subject says
  what changed in about 70 characters or fewer. The body says why in a few
  lines.
- Make one logical change per commit. A `uv.lock` change only rides along with
  a `pyproject.toml` change.
- Never commit `runs/`, `.env`, API keys, or simulator source.

## 6. Dependencies

Host runtime dependencies are listed in [pyproject.toml](../../pyproject.toml). Development tools go in the
`dev` dependency group. Simulator dependencies go in the execution image, never
in `pyproject.toml`.

## 7. The rulebook: what each file holds and how it grows

| File | Holds | How it grows |
|---|---|---|
| `AGENTS.md` | routing table, definitions, hard rules, checks, commands | 100 lines at most (test). Push detail down into the files below. |
| `docs/project-spec.md` | goals, MVP boundaries, required behaviour, acceptance criteria | Changes only with a maintainer decision. |
| `docs/architecture.md` | the system, and which module is which diagram box | Present tense. Fix a sentence in the same commit that makes it false. |
| `docs/development-plan.md` | milestones in dependency order, with what each delivered and how it was accepted | Mark a milestone done when its acceptance passes, and record its demonstration numbers there. |
| `docs/status.md` | what works, what is broken or not verified, what is next | Rewritten whole, never appended; 120 lines at most (test). Demonstration numbers go to the milestone instead. |
| `docs/context/conventions.md` | process, code layout, testing, git | Replace, never append. |
| `docs/context/gotchas.md` | traps someone already stepped on | The only append-only file. Each entry has a date and a `Retire when:` (test); 40 entries at most (test). |

A rule that can become a test becomes one: write the test, add a row to "What
`make check` blocks" in `AGENTS.md`, and delete the sentence here.
