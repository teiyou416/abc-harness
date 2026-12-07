# Dashboard decisions (M9)

The dashboard is a local web page that does what `abc-harness chat` does,
next to the terminal, not instead of it. `abc dashboard` starts it on the
researcher's own machine and opens the browser. The maintainer agreed on this
design on 2026-12-07; [architecture](architecture.md#dashboard) describes how
it works now, and [M9](development-plan.md#m9-dashboard) lists its acceptance.
This file keeps the decisions, what is out of scope, and what is left.

## Decisions and why

| Decision | Why |
|---|---|
| One researcher, one machine. The server binds `127.0.0.1` only, with no accounts and no setting to bind elsewhere. | The MVP is a local tool. Accounts and remote access would add a trust boundary the harness does not guard. |
| Write a thin layer of our own: no Open WebUI, Chainlit, Gradio or Streamlit. | Open WebUI is a general chat client for OpenAI-style APIs. Approval and clarification would have to run as a plugin inside its process and container, which brings accounts, a database, a multi-GB image and a branding clause. Chat frameworks keep their own sessions and storage, but the session folder in `runs/` is the record. The harness stays small ([AGENTS.md](../AGENTS.md) hard rules 4 to 7). |
| Run on the host, not in Docker. | The harness itself starts Docker containers and reads `.env`. Inside a container it would need the host's Docker socket (which amounts to root on the host), the keys and `runs/` mounted in, and host paths for the playground mounts that differ from the container's. `install.sh` already installs the harness locally, so Docker would buy nothing. waku-agent's `waku dashboard` works the same way; it uses Docker only for its hosted multi-user deployment. |
| The `@` menu shows a paper as `@"Title"` in the request box, and Send replaces it in place with its library path in backticks (`` `papers/FC/Draft.pdf` ``). | It is the same text the terminal's `@` menu inserts and the label the agent's list of library papers uses, so the agent finds the paper either way and decides itself when to read it. An added instruction such as "read this paper" would move the reference out of the researcher's sentence and make every pick parse the whole PDF. |
| Standard library `http.server.ThreadingHTTPServer`, no new dependency. | The agent loop and its `ask`/`review` callbacks are synchronous and block. Threads fit them directly; an async framework (Starlette, aiohttp) would need a bridge between its event loop and a worker thread. The cost is about 100 to 150 more lines for routing, JSON and SSE. Move to a framework only if WebSocket or many more routes are needed; the session logic stays the same. |
| Static HTML, CSS and JavaScript, no build step, no framework, no CDN. | Nothing to install or compile, and the page works offline. Every asset ships inside the package. |
| The Manage page saves the researcher's copy of `SOUL.md` and `rules.md` to the home folder's `prompts/` (`~/.abc/prompts/` once installed), never into the package. | An installed harness is a git checkout in `~/.abc/app`: an edited prompt there would block `abc update` and `uninstall.sh`. Everything a researcher keeps (`.env`, prompts, skills, papers, runs) lives in the home folder, beside the checkout. A skills folder without the template shows the checkout's `skills/example/`. The manifest records each prompt's SHA-256 and which were the researcher's. |
| Auto mode may be a default in `.env` (`ABC_HARNESS_AUTO`), set on the Manage page. | The maintainer chose it on 2026-12-07. The page asks before saving it, warns while it is saved, and `ask`, `chat` and the dashboard each say at the start that it came from `.env`. |
| Terminal and dashboard are equal entry points; a chat session is open in one of them at a time. | Two live views of one session would race over the same pending question. The existing `active.pid` lock (`execution/sessions.py`) already refuses to resume a session another process holds. |

## Out of scope

Several researchers or remote access; watching a terminal session live from
the browser; `/clean` and `/keep` (they stay in the terminal);
pinning skills; testing a key when it is saved;
recording which entry point approved a plan (approvals from the page record
`researcher`, as in the terminal).

## What is left

The live acceptance in [M9](development-plan.md#m9-dashboard): the real page
in a browser, with a real model, runs a SimBlock task on Docker through
clarification, approval and report; Stop removes the task's containers and
keeps its report; a session open in `chat` cannot be resumed from the page; a
key saved on the page is used by the next task and never appears in a
response, the trace or the page. On 2026-12-07 the page ran a SimBlock request
on Docker with `deepseek-flash` through clarification to the plan; the
approval, the run, Stop and the rest were not done live. The Manage page
(settings, keys, prompts, skills) has offline tests only.
