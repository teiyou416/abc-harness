# ABC Harness

```text
      ▄▄▄██████▄▄▄
    ▄██████████████▄
  ▄██████▀▀█▀▀▀██████▄
 ███▀▀▀▀▀  ▀   ▀███████
▄██████   █████▄  ▀████▄
███████   ▀███▀   ▄█████
███████   ▄█████▄ ▀▀████
▀██████   ███████▀  ███▀
 ███▄▄▄▄▄  ▄   ▄███████
  ▀██████▄▄█▄▄▄██████▀
    ▀██████████████▀
      ▀▀▀██████▀▀▀
 From Shudo Lab@KyotoU
```

A command-line assistant for blockchain simulation research. Describe an
experiment in plain words; the agent reads papers and simulators, proposes a
plan, and runs it with SimBlock or BlockSim only after you approve it. Every
result is saved so you can check and reproduce it.

## Install

You need macOS or Linux (on Windows, use WSL) with `git`, and two keys:

- a model API key: [DeepSeek](https://platform.deepseek.com) for the default model
- a [Modal](https://modal.com) token (Settings, API Tokens): simulations run in
  your Modal account, so you need no Docker

Then run:

```bash
curl -fsSL https://raw.githubusercontent.com/teiyou416/abc-harness/main/install.sh | sh
```

This installs the harness into `~/.abc` and adds the `abc` command. If the
installer says `~/.local/bin` is not on your PATH, add the line it prints to
`~/.zshrc` or `~/.bashrc` and open a new terminal.

Update with `abc update`. To uninstall, run:

```bash
curl -fsSL https://raw.githubusercontent.com/teiyou416/abc-harness/main/uninstall.sh | sh
```

Use the same `ABC_HOME` and `ABC_BIN` overrides you used for installation.
Uninstall removes the application checkout, its virtual environment and the
launcher. It keeps everything else in `~/.abc` (your keys, prompts, skills,
papers and results) and uv; delete `~/.abc` to remove those too.

## Use

Start a chat session from any folder:

```bash
abc chat
```

The first time, it asks for your two keys and saves them to `~/.abc/.env`.
Everything you keep lives in `~/.abc`, whichever folder you run `abc` from:
`papers/` (your PDFs), `skills/`, `prompts/` and `runs/` (your results).

In the chat input, type `@` to choose a PDF from `~/.abc/papers/` (or the folder
given by `--library`). Type part of the title or path to filter the menu and
use the arrow keys to highlight a paper. Press Enter to insert it, type your
question, then press Enter again to send. The menu shows paper titles, with paths for matching titles. Your question
shows the PDF filename. Move the cursor inside the reference to see or edit
its library path. The dashboard's request box has the same `@` menu: it shows
the paper as `@"Title"`, and Send puts the library path in its place. At the chat prompt, Ctrl+C clears your draft and shows an exit hint below the input.
Press Ctrl+C again within one second to quit.

Then type your question, for example:

```text
With 300 nodes, does a 30 s block interval produce more orphans than 600 s?
```

The agent may ask you to clarify, then shows a plan. Press Enter to approve it,
type `revise` to say what should change, or `reject` to stop. After the runs,
it answers in the chat. Type `/help` for the chat commands, and `/exit` or
Ctrl-D to leave. `abc chat --resume` shows your earlier chat sessions; pick one
with the arrow keys and Enter, or leave with Esc.

Each chat (or `ask`) gets a folder under `~/.abc/runs/`, named by date and topic.
Its `session.md` lists every question with its answer; each experiment that
ran has a folder in it with `report.md` (the results), `figures/`, and
`record/` (the evidence). `runs/README.md` lists all sessions.

| Command | What it does |
|---|---|
| `abc chat` | a chat session; one task per request (`--resume` continues an earlier one) |
| `abc dashboard` | the chat as a local web page, next to the terminal; also reads your sessions, reports and figures |
| `abc ask "<question>"` | one question, then exit |
| `abc results` | rebuild the list of sessions in `runs/README.md` and the experiment index |
| `abc export ~/.abc/runs/<session>/<task>` | package a task's simulator source to send to someone |
| `abc clean` | list files you can delete; add `--yes` to delete them |
| `abc update` | update the harness |

To change a key or the default model, edit `~/.abc/.env`.

## Develop

To change the harness itself, clone the repository and read [AGENTS.md](AGENTS.md). A checkout uses the same
`~/.abc` for keys, papers, skills and results as an installed harness, and holds only code.
