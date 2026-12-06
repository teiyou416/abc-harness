# Plan: experiment index and resuming a chat session

Status: agreed with the maintainer on 2026-12-06. Work item 1 is merged into
`dev`; work item 2 is implemented on `feat/chat-resume`, not merged. Delete this
file when both work items are merged into `dev`; by then the spec, the
architecture and the glossary say everything that stays true.

Read [AGENTS.md](../AGENTS.md) first. Its hard rules all still hold; this plan
changes none of them.

## What the researcher gets

1. **Experiment index.** In any session the agent can look up what was already
   run in earlier sessions (simulator, parameters, seeds, metrics, status) and
   open the evidence behind it, instead of knowing only the current chat
   session.
2. **Resume.** `abc-harness chat --resume` lists earlier chat sessions; the
   researcher picks one and continues it, for example going back to
   yesterday's selfish-mining session after working on something else today.

## Decisions already made

Do not reopen these; ask the maintainer if one turns out to be impossible.

| Topic | Decision |
|---|---|
| Source of truth | Files stay the only place evidence lives. Hard rule 6 and the retention rules are unchanged: `session.md` and `trace.jsonl` are kept as today, `record/` only for kept tasks. |
| SQLite's role | A disposable index built from the files. Deleting it loses nothing. |
| What it holds | Experiment records only: sessions, their requests, kept tasks and runs. No researcher preferences, no agent-written notes, no trace events, no tuning runs. |
| Updating | One code path: rebuild the whole database from the files. No incremental sync, no migrations (a schema change means delete and rebuild). |
| Agent access | Pull, not push: a read-only tool where the agent writes its own `SELECT`. Nothing from the index is added to the prompt automatically. |
| Reusing an old result | Allowed, if the answer names the earlier task, links to its `record/`, states any difference in parameters or source snapshot, and does not count it as a run of the current task. |
| Reading other sessions | The agent may read any session's kept task folder, read-only. A paper's text read there cannot be cited; it must be opened again in the current task, as with `previous/`. |
| Resume target | A resumed chat session writes into its original session folder: `session.md` and the trace are appended to, new kept tasks continue the numbering. |
| Resume fidelity | A chat reply comes back only as its question and answer from `session.md`. Nothing extra is saved to make resume richer. |
| Playground on resume | Not restored. A new task starts from the original source, exactly as a later task in a live chat session does; the agent can read an earlier snapshot's diff and apply it. |
| Later, not now | Long-term memory (preferences, lessons, semantic search) with a vector database; LLMOps analysis of traces and tuning runs, possibly as more tables in the same file. |

Follow the maintainer's standing preference: keep harness code minimal. The
agent does the work; the harness only guards trust.

## Work item 1: experiment index (branch `feat/experiment-index`)

### Database

`runs/.cache/index.sqlite`, next to the other disposable caches. `runs/` is
already gitignored. Use the standard library `sqlite3`; add no dependency.

Three tables. Parameter and metric names differ per simulator and per plan, so
they are JSON columns queried with SQLite's JSON functions
(`metrics->>'stale_rate'`), never fixed columns.

| Table | One row per | Columns (at least) |
|---|---|---|
| `sessions` | session folder | `folder` (name, primary key), `kind` (`chat`, `ask`, `run`), `started`, `title`, `requests`, `kept_tasks`, `active` |
| `tasks` | request of a session | `session`, `task_id`, `kept` (0 for a chat reply or a plan that never ran), `folder` (path relative to `runs/`, null unless kept), `started`, `question`, `title`, `simulator`, `status`, `approved_by` |
| `runs` | simulation run of a kept task | `task_folder`, `run_id`, `configuration`, `seed`, `status`, `duration_seconds`, `plan_version`, `source_sha256`, `params` (JSON), `metrics` (JSON) |

Sources: `record/results.json` for runs, `record/plans/` and
`record/approvals.jsonl` and `record/manifest.json` for the task, `session.md`
or the trace (`execution/results.py`, `_entries_from_trace`) for requests. A
request that kept no task gets its `tasks` row with the question and status
only; its answer stays in `session.md`. Failed and partial runs are indexed
with their status, so the agent sees that a configuration was tried.

Check first whether a session's kind is recorded anywhere today. If it is not,
record it when the session starts (the trace is the natural place) and treat a
session without it as unknown; resume needs it.

Excluded: everything under `runs/tuning/` and `runs/.cache/`.

### Rebuild

One function builds the database from scratch into a temporary file and
renames it over the old one, so a reader never sees a half-built index. Call
it:

- when a session starts,
- when a kept task ends,
- from `abc-harness results`, beside `write_index`,
- from the query tool when the file is missing.

A session folder with unreadable or missing records is skipped with its rows
left out, never an exception that stops a session. `abc-harness clean` needs
no index code: the next rebuild drops what was deleted.

### Tool: `query_experiments`

Input: one SQL statement. Output: column names and rows as text, with the
schema in the tool description so the agent can write a query without a
discovery call.

Read-only is enforced in code, not by the prompt (hard rule 4):

- open the file with a `mode=ro` URI,
- one statement per call,
- a `sqlite3` authorizer that allows only `SELECT`, reads and functions, and
  denies `ATTACH`, pragmas and everything else,
- a row cap and a time limit (progress handler), both reported in the result
  when hit.

A refused or failing statement returns a tool error the agent can act on.

### Reading another session's kept task

Add one read-only root to `tools/paths.py`, shared by `read_file` and
`search_files`: `sessions/<session folder>/<task folder>/...`, resolving under
`runs/` to a kept task folder only. The same outside-the-root check applies. It
does not reach `session.md`, `trace.jsonl`, `replies/`, `tuning/` or `.cache/`.
The `folder` column of `tasks` gives the path the agent passes. Update
`ROOTS_HINT` and the tool descriptions.

### Prompt

Add the reuse rule from the decisions table to the workflow rules
(`agent/prompts/rules.md`), in the same place and tone as the rule about
citing papers from `previous/`. Keep it short.

### Docs to change in the same commits (hard rule 8)

- `docs/glossary.md`: add **Experiment index**; "memory" stays an avoided word.
- `docs/project-spec.md`, "What each task saves": the index file, what it
  holds, that it is rebuilt and disposable, and the new readable root.
- `docs/architecture.md`: the module map (a test fails on a module missing
  from it) and the tool list.
- `docs/status.md`, `docs/development-plan.md`.
- `AGENTS.md` only if a command changes; it is capped at 100 lines.

### Tests (offline, in `make check`)

- Rebuild from a fixture `runs/` tree: kept task, chat reply, failed run,
  crashed session without `session.md`, a `tuning/` folder that must not
  appear.
- Deleting the database and rebuilding gives the same rows; deleting a task
  folder and rebuilding removes its rows.
- The tool returns rows for a JSON-column query; refuses `INSERT`, `DELETE`,
  `ATTACH`, a pragma, and two statements; enforces the row cap.
- `sessions/...` reads a kept task of another session and refuses `..`,
  `session.md`, `replies/` and `tuning/`.

## Work item 2: resume (branch `feat/chat-resume`, cut from `dev` after item 1 is merged)

- **Entry points.** `abc-harness chat --resume` lists recent chat sessions
  from the `sessions` table (date, title, kept tasks, requests) and asks which;
  `--resume <session folder>` skips the list; `/resume` does the same inside a
  chat, closing the current session first as `/new` does. A session of kind
  `chat` or `unknown` can be resumed (decided 2026-12-06: every session from
  before kinds were recorded is `unknown`, and the researcher must be able to
  go back to those); `ask`, `run` and tuning sessions cannot. A resumed
  `unknown` session is a chat session from then on. A session folder marked
  active is refused.
- **Reopening the folder.** `SessionFolder` gets a way to open an existing
  folder: same directory, trace opened for appending, `kept` continuing from
  the task folders present, entries loaded from the existing records, no
  rename on close.
- **Earlier requests.** `session.md` is the only place a chat reply's answer
  is saved: the trace does not hold it, and `_entries_from_trace`
  (`execution/results.py`) fills in answers for kept tasks only. So do not
  rebuild the old entries from the trace and write the file again: that
  replaces every reply's answer with "(no answer)". Read the earlier requests
  from the existing `session.md`, or keep its request sections as they are
  and add the new ones after them. Sessions from November 2026 also have
  replies that are in `session.md` and not in the trace at all. A session
  folder a crash left without `session.md` gets one from the trace first, as
  `abc-harness results` does. After a resumed session, `session.md` lists old
  and new requests once each, in order, with the old answers unchanged and the
  counts on its third line correct.
- **Session summary.** `agent/session.py` builds it from in-memory turns
  today; let it build the same block from the loaded entries. A kept task
  points at its folder under `previous/<task_id>/`; a chat reply contributes
  its question and answer and has no files there.
- **Docs.** Glossary: a chat session now lasts until `/new` or leaving, and
  can be resumed later. Spec: session end and resume in "What each task
  saves". Chat help text, `AGENTS.md` commands line if it still fits.
- **Tests.** Resume a fixture session with one kept task and one reply: the
  summary names both, `previous/<task_id>/report.md` is readable, a new kept
  task is numbered `02-`, the folder name is unchanged, the trace has the old
  and new events, the reply's answer is still in `session.md` word for word,
  an active session is refused, an `unknown` session resumes, and an `ask`
  session does not.

## Out of scope

Cross-session notes or preferences, vector search, trace or tuning tables,
resuming `ask` or `run` sessions, restoring a playground, crash recovery of a
task in progress, any change to what is kept on disk.

## Acceptance

The maintainer's reviewer checks each item against this list:

1. `make check` passes; no new dependency in `pyproject.toml`.
2. With `runs/.cache/index.sqlite` deleted, the next session or
   `abc-harness results` recreates it with the same content.
3. In a fresh `ask` session, a question about an experiment run in an earlier
   session is answered from the index with the earlier task named and its
   `record/` linked, and no new simulation run is claimed.
4. No statement through `query_experiments` can change the database or read
   another file.
5. Tuning runs never appear in the index.
6. `chat --resume` continues an earlier chat session in its own folder, and
   its `session.md` and trace stay complete and ordered; no earlier answer is
   lost or changed.
7. Every doc listed above is updated, and nothing in the docs describes
   behavior that does not exist.
8. The amount of new harness code is small and has one rebuild path; anything
   resembling sync, migration or a second copy of evidence is a finding.
