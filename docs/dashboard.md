# Dashboard design (M9)

The dashboard is a local web page that does what `abc-harness chat` does,
next to the terminal, not instead of it. `abc dashboard` starts it on the
researcher's own machine and opens the browser. This file is the design the
maintainer agreed on 2026-12-07; [M9](development-plan.md#m9-dashboard-planned)
lists the steps and their acceptance. When a step lands, move what is then
true into [architecture.md](architecture.md), the [glossary](glossary.md) and
[status.md](status.md), and keep only what is still to build here.

## Decisions and why

| Decision | Why |
|---|---|
| One researcher, one machine. The server binds `127.0.0.1` only, with no accounts and no setting to bind elsewhere. | The MVP is a local tool. Accounts and remote access would add a trust boundary the harness does not guard. |
| Write a thin layer of our own: no Open WebUI, Chainlit, Gradio or Streamlit. | Open WebUI is a general chat client for OpenAI-style APIs. Approval and clarification would have to run as a plugin inside its process and container, which brings accounts, a database, a multi-GB image and a branding clause. Chat frameworks keep their own sessions and storage, but the session folder in `runs/` is the record. The harness stays small ([AGENTS.md](../AGENTS.md) hard rules 4 to 7). |
| Run on the host, not in Docker. | The harness itself starts Docker containers and reads `.env`. Inside a container it would need the host's Docker socket (which amounts to root on the host), the keys and `runs/` mounted in, and host paths for the playground mounts that differ from the container's. `install.sh` already installs the harness locally, so Docker would buy nothing. waku-agent's `waku dashboard` works the same way; it uses Docker only for its hosted multi-user deployment. |
| Standard library `http.server.ThreadingHTTPServer`, no new dependency. | The agent loop and its `ask`/`review` callbacks are synchronous and block. Threads fit them directly; an async framework (Starlette, aiohttp) would need a bridge between its event loop and a worker thread. The cost is about 100 to 150 more lines for routing, JSON and SSE. Move to a framework only if WebSocket or many more routes are needed; the session logic stays the same. |
| Static HTML, CSS and JavaScript, no build step, no framework, no CDN. | Nothing to install or compile, and the page works offline. Every asset ships inside the package. |
| Terminal and dashboard are equal entry points; a chat session is open in one of them at a time. | Two live views of one session would race over the same pending question. The existing `active.pid` lock (`execution/sessions.py`) already refuses to resume a session another process holds. |

## Out of scope

Several researchers or remote access; watching a terminal session live from
the browser; `/judge`, `/clean` and `/keep` (they stay in the terminal);
pinning skills and the `@` paper picker; testing a key when it is saved;
recording which entry point approved a plan (approvals from the page record
`researcher`, as in the terminal).

## How it runs

```
browser ──HTTP/SSE── server threads ──queues── main thread: chat session loop ── agent, runner
```

- **Main thread.** It runs the chat session loop, as `run_chat` does in the
  terminal: wait for the next request, run it as a task, repeat. It reads
  requests from a queue that the server fills, not from the terminal. It
  drives `SessionLoop` and builds each task with `ChatSetup`
  (`interfaces/session_loop.py`), as `run_chat` and `_chat` do, so both entry
  points share one loop ([step 1](#step-1-shared-session-logic)).
- **Server threads.** `serve_forever` runs in a daemon thread. Each request
  gets its own thread and only puts items on queues or reads state. It never
  calls the agent.
- **Questions and approvals.** The `ask` and `review` callbacks passed to
  `ChatSetup.run_turn` publish a pending prompt (id, kind, question or plan
  text and diff) and block on a queue until `POST /api/answer` delivers the
  answer. `review` returns `(decision, comment)` exactly as `prompt_decision`
  does: approve, revise (needs a comment), or reject. While it waits,
  `budget.waiting_for_human()` stops the active-runtime clock as it does now. A
  page reload shows the pending prompt again from `GET /api/state`.
- **Stop.** The Stop button sends `SIGINT` to the process itself
  (`os.kill(os.getpid(), signal.SIGINT)`). This is the same path as Ctrl-C in
  the terminal: `KeyboardInterrupt` in the main thread stops the task, removes
  its containers and writes its report. That is why the loop runs on the main
  thread. Ctrl-C in the dashboard's terminal stops a running task the same way;
  with no task running it closes the session and quits.
- **Live output.** The `on_event` callback feeds a `Console`, as in the
  terminal; its lines, its status line and the loop's text output go to the
  page over SSE, so the page says what the terminal says. Everything sent to
  the browser passes through the same `redact` as the trace.
- **One active session per dashboard.** New, resume and stop act on that
  session. Other sessions can only be read.

## HTTP surface

Paths are a suggestion. Every response is JSON except static files, SSE and
artifacts.

| Method and path | Does |
|---|---|
| `GET /` and `/static/...` | the page |
| `GET /api/state` | the active session, a running task, the pending prompt, auto mode, model and effort, limits and spend (`Spend`), and which keys are missing |
| `GET /api/events` | SSE: trace events, output lines, a pending prompt, turn end |
| `POST /api/request` | `{text}`: run a request as a new task (refused while one runs) |
| `POST /api/answer` | `{id, answer}` or `{id, decision, comment}` |
| `POST /api/stop` | stop the running task |
| `POST /api/session` | `{action: "new"}` or `{action: "resume", folder}` |
| `POST /api/settings` | `{auto}`, `{model}`, `{effort}` for the following tasks |
| `GET /api/sessions` | sessions in `runs/` (as `resumable_sessions` and the experiment index list them) |
| `GET /api/sessions/<folder>/...` | `session.md`, a task's `report.md`, `figures/*`, plan and record files |
| `GET /api/summary/<folder>/<task>` | a kept task's run statistics, as the terminal prints them |
| `GET /api/keys` | per provider key and the Modal token: set or not set; the default model |
| `POST /api/keys` | `{values: {NAME: value}, default_model}` |

## Guards

- **Host and Origin.** Refuse any request whose `Host` is not
  `127.0.0.1:<port>` or `localhost:<port>`, which stops DNS rebinding. Refuse
  a `POST` whose `Origin`, when present, is not the dashboard's own, and any
  `POST` without `Content-Type: application/json`. A page on another site then
  cannot send a "simple" cross-site request, so it cannot approve a plan or
  spend cloud money (hard rule 3). There is no token.
- **Files.** Serve only files under `runs/` and the package's `static/`.
  Resolve each path and check that it stays inside, which refuses `..` and
  symlinks out. Serve an allowlist (`session.md`, `report.md`, `figures/*`,
  plan and record JSON and Markdown), never `.env`, `runs/.cache/` or
  `tuning/`.
- **Keys.** No response ever contains a key or any part of one. `POST
  /api/keys` writes through `agent/secrets.save_env_values` to the same file
  the CLI uses (`default_env_file()`). It refuses a value containing
  whitespace and saves nothing when one value is refused, as `ask_for_keys`
  does. The page clears the fields after saving and stores nothing in
  `localStorage`. The server logs no request bodies. A saved key is used by
  the next task without a restart and is added to redaction at once.

## Pages

- **Chat.** Request box; live task progress, as `Console` shows it; answer box
  for clarifications; plan view with Approve, Revise and Reject; Stop; auto mode
  switch, clearly marked when on; model and effort select; spend and limits.
- **Sessions.** List; open one to read `session.md`, its task reports and
  figures; resume it (refused with the reason if another process holds it).
- **Keys.** One row per provider in the [model registry](../src/abc_harness/agent/model.py),
  naming its models and the key it needs, set or not set, with where to get it
  (`key_setup.WHERE`); Modal token id and secret; default model
  (`ABC_HARNESS_MODEL`). The dashboard starts even with no model key. The chat
  page then points to the Keys page.

## Where the code goes

- `src/abc_harness/interfaces/dashboard.py`: server, guards, routes. The
  bridge between queues and the session loop is `page_chat.py`. Split a module
  before it passes about 600 lines (waku's single 100 KB module is the
  warning).
- `src/abc_harness/interfaces/static/`: `index.html`, `style.css`, a few `.js`
  files.
- `interfaces/cli.py`: `dashboard` subcommand with `--port` (default 8765;
  when it is busy, try the next 9), `--no-browser`, and the `chat` options that
  apply (`--model`, `--runner`, `--auto`, the limits, `--runs-dir`). Print the
  URL and open it with `webbrowser`.
- Check that `uv_build` packs `static/` into the installed package, so that
  `abc dashboard` from `install.sh` serves the page.
- Each new module gets a row in the [module map](architecture.md#module-map).

## Tests

- Offline, in `make check` (`tests/test_dashboard.py`): start the server on
  port 0 with a scripted model and a fake runner, as the existing chat tests
  do, and drive it with `urllib`. Cover: a request runs and its events arrive
  over SSE; a clarification is answered; approve, revise and reject record the
  right decision; Stop ends the task with a report; a second request while one
  runs is refused; resuming a session held by another process is refused;
  keys are saved to a temporary `.env`, never returned, and a value with a
  space saves nothing; a wrong `Host`, a foreign `Origin` and a non-JSON
  `POST` are refused; `..` and paths outside `runs/` are refused.
- The front end has no unit tests. After each step, drive the real page in a
  browser once, end to end, with a real model and Docker.

## Steps

### Step 1: shared session logic

Done: `interfaces/session_loop.py` holds the session loop (`SessionLoop`) and
what each task gets (`ChatSetup`); the terminal chat drives them, and
`tests/test_session_loop.py` drives them without a terminal.

### Step 2: server and reading

Done: `abc dashboard` starts, opens the browser, and lists sessions with their
`session.md`, reports and figures. Guards and file allowlist in place.

### Step 3: chat in the page

Done, except the live check with a real model on Docker.

Request, live progress, clarification, approval, Stop, new and resume, auto
mode, model and effort.

### Step 4: keys page

As [Keys](#guards) and [Pages](#pages) describe.
