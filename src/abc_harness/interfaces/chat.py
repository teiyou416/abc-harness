"""`abc-harness chat`: a scrolling chat session in the terminal, one task per request.

The loop reads a line, runs slash commands itself, and sends anything else to
the chat session, which runs it as a new task. Ctrl-C during a task stops
that task (its containers are removed and its report is written) and returns
to the prompt. At the chat prompt Ctrl-C clears the draft; a quick second
Ctrl-C or Ctrl-D at an empty prompt leaves the chat. Input is
a callable so tests can drive the loop without a terminal; the command line
passes a prompt_toolkit session with history.
"""

from __future__ import annotations

import json
import re
import sys
from bisect import bisect_left
from collections import Counter
from collections.abc import Callable
from dataclasses import asdict, dataclass
from functools import cache
from pathlib import Path
from time import monotonic
from typing import Any

from abc_harness.agent.model import EFFORTS, MODELS, efforts_of
from abc_harness.agent.session import ChatSession, Turn, resumable_sessions
from abc_harness.execution.cleanup import (
    LARGE_RUNS_BYTES,
    CleanupError,
    apply_cleanup,
    describe,
    dir_size,
    human_size,
    kept_tasks,
    plan_cleanup,
    plan_session_removal,
    plan_task_removal,
    plan_tuning_removal,
)
from abc_harness.execution.money import jpy, to_jpy
from abc_harness.execution.results import write_index
from abc_harness.execution.sessions import ResumeError
from abc_harness.interfaces.console import (
    Spend,
    Write,
    folder_summary,
    judgment_lines,
    task_summary,
)
from abc_harness.interfaces.terminal import ECHO_BAND, RESET, colors_on, splash
from abc_harness.literature.library import LIBRARY_INDEX, library_pdfs
from abc_harness.tools.read_skill import SkillError, skill_name

Read = Callable[[str], str]
Choose = Callable[[str, list[str]], "int | None"]  # a title and rows -> the row picked, or None
PROMPT = "› "
RESUME_LIST = 20  # the sessions /resume lists
HELP = """Type a research request and press Enter (Alt+Enter for a new line). Each request runs as its own task.
Type @ in a request to choose a local paper. Filter by title or path, then press Enter to insert the paper and keep typing.
  /tasks          list this chat session's tasks
  /model [name]   show the model, or switch the following tasks to another one
  /effort [level] show the effort, or set it for the following tasks
  /skills [name]  list your skills, or pin one to your next request only; /skills off [name] unpins
  /auto [on|off]  approve every plan without asking (auto mode), or ask again; shows the mode without an argument
  /status         show the model, effort, limits, tasks, estimated cost, and disk use
  /judge [n]      ask a model whether task n's answer (default: the latest with a plan) follows from its results
  /clean          free disk space: list what can go, then ask; /clean --task <folder>, --session <folder>,
                  or --tuning <id> deletes one
  /keep           also keep the records of this chat session's replies (tasks that ran no plan)
  /new            start a new chat session; the agent forgets the earlier tasks
  /resume         end this chat session and continue an earlier one in its own folder: pick one, or
                  /resume <session folder>
  /help           show this help
  /quit           leave (or Ctrl-D)
At the chat prompt Ctrl-C clears your draft. Press it twice within one second to quit.
Ctrl-C while a task runs stops that task and returns here."""
# (command, description) for the input box's menu, read from HELP so the two never disagree. HELP's
# descriptions start at a fixed column.
HELP_COLUMN = 18
COMMANDS = [(line.split()[0], line[HELP_COLUMN:].strip()) for line in HELP.splitlines() if line.startswith("  /")]


@dataclass
class ModelControl:
    """How the chat shows and switches the model and its effort. `switch` and `set_effort` return why they
    refused, or None."""

    current: Callable[[], str]
    switch: Callable[[str], str | None]
    available: Callable[[], list[str]]
    effort: Callable[[], str] | None = None
    set_effort: Callable[[str], str | None] | None = None


@dataclass
class SkillControl:
    """The researcher's skills in this chat: `available()` reads skills/ again (name to description, or raises
    SkillError for a broken file), and `pinned` are the names the next request gets whole. The chat clears
    `pinned` after that request, so a skill the researcher wants again is pinned again."""

    available: Callable[[], dict[str, str]]
    pinned: list[str]


def run_chat(
    new_session: Callable[..., ChatSession],
    run_turn: Callable[[ChatSession, str], Turn],
    read: Read,
    write: Write = print,
    show_answers: bool = False,
    models: ModelControl | None = None,
    limits: Callable[[], tuple[float, int]] | None = None,
    judge: Callable[[Path], None] | None = None,
    skills: SkillControl | None = None,
    spend: Spend | None = None,
    auto: dict[str, bool] | None = None,
    first: ChatSession | None = None,
    choose: Choose | None = None,
) -> int:
    """Run the chat session until the researcher leaves. Returns the exit status.

    `new_session()` starts a session and `new_session(<session folder>)` resumes one (/resume), raising
    ResumeError if it cannot; `first` is a session already resumed (`chat --resume`).

    `auto["on"]` is auto mode: the turn approves every plan without asking. /auto switches it.
    Each session is closed when it ends (/quit, /new, /resume, or an error): it writes session.md and names its folder.

    `choose` is the picker /resume opens (`choose_row` on a terminal); without it /resume lists the sessions by number.

    `show_answers` prints each final answer after its task; leave it off when the live output already shows it.
    `limits` returns the active runtime limit in seconds and the LLM call limit that each following task gets.
    """
    session = first or new_session()
    write(_resumed_note(session) if first else
          f"Chat session {session.session_id} (folder: {session.dir}). /help lists the commands.")  # fmt: skip
    size = dir_size(session.runs_root)
    if size > LARGE_RUNS_BYTES:
        write(_disk_note(session.runs_root, size))
    current = [session]  # the session to close when the chat ends, however it ends
    try:
        return _converse(current, new_session, run_turn, read, write, show_answers, models, limits, judge, skills,
                         spend, auto, choose)  # fmt: skip
    finally:
        current[0].close()


def _converse(
    current: list[ChatSession], new_session: Callable[..., ChatSession], run_turn: Callable[[ChatSession, str], Turn],
    read: Read, write: Write, show_answers: bool, models: ModelControl | None,
    limits: Callable[[], tuple[float, int]] | None, judge: Callable[[Path], None] | None, skills: SkillControl | None,
    spend: Spend | None, auto: dict[str, bool] | None, choose: Choose | None,
) -> int:
    session = current[0]
    while True:
        try:
            line = read(PROMPT).strip()
        except (EOFError, KeyboardInterrupt):
            write("Bye.")
            return 0
        if not line:
            continue
        if line.startswith("/"):
            command, _, argument = line.partition(" ")
            if command in ("/quit", "/exit"):
                write("Bye.")
                return 0
            if command == "/help":
                write(HELP)
            elif command == "/tasks":
                write(_task_list(session))
            elif command == "/status":
                write(_status(session, models, limits, spend, auto))
            elif command == "/judge":
                _judge_command(session, argument.strip(), judge, write)
            elif command == "/clean":
                _clean_command(session.runs_root, argument.strip(), read, write)
            elif command == "/keep":
                session.keep_replies = True
                write(f"From now on, a reply's record is kept in {session.dir / 'replies'}/.")
            elif command == "/new":
                session.close()
                session = current[0] = new_session()
                write(f"New chat session {session.session_id}; earlier tasks are forgotten.")
            elif command == "/resume":
                try:
                    name = argument.strip() or pick_session(session.runs_root, read, write, choose)
                    resumed = new_session(name) if name else None  # checked before this session is closed
                except ResumeError as e:
                    write(f"! {e}")
                    continue
                if resumed is not None:
                    session.close()
                    session = current[0] = resumed
                    write(_resumed_note(session))
            elif command == "/model":
                write(_model_command(models, argument.strip()))
            elif command == "/effort":
                write(_effort_command(models, argument.strip().lower()))
            elif command == "/auto":
                write(_auto_command(auto, argument.strip().lower()))
            elif command == "/skills":
                write(_skills_command(skills, argument.strip()))
            else:
                write(f"! unknown command {command}; /help lists the commands")
            continue
        try:
            turn = run_turn(session, line)
        except KeyboardInterrupt:
            if skills is not None:
                skills.pinned.clear()  # a pinned skill applies to one request, stopped or not
            last = session.turns[-1] if session.turns else None
            where = f" Its report: {last.folder / 'report.md'}" if last and last.folder else ""
            write(f"\n! Stopped the task; its containers were removed.{where}")
            continue
        if skills is not None:
            skills.pinned.clear()  # a pinned skill applies to one request; pin it again for the next
        if show_answers and turn.summary:
            write(f"\n{turn.summary.strip()}")
        lines = (task_summary(turn.result.manifest, turn.result.events, [asdict(r) for r in turn.result.runs],
                              turn.result.folder) if turn.result is not None
                 else folder_summary(turn.folder) if turn.folder is not None else [])  # fmt: skip
        for out in lines:
            write(out)


def pick_session(runs_root: Path, read: Read, write: Write, choose: Choose | None = None) -> str | None:
    """Offer the chat sessions that can be resumed, newest first. Returns the folder name of the one picked, or
    None if there is none or the researcher picks none. With `choose` (a terminal) the researcher picks in a
    picker that leaves nothing on the screen; without it the sessions are listed and picked by number."""
    rows = resumable_sessions(runs_root)[:RESUME_LIST]
    if not rows:
        write("No earlier chat session to resume.")
        return None
    labels = [f"{str(row['started'] or '')[:16].replace('T', ' ')}  {row['title'] or row['folder']}  "
              f"({row['kept_tasks']} kept tasks, {row['requests']} requests)" for row in rows]  # fmt: skip
    if choose is not None:
        picked = choose("Resume which chat session?", labels)
        return None if picked is None else str(rows[picked]["folder"])
    for number, label in enumerate(labels, start=1):
        write(f"{number:>3}. {label}")
    try:
        answer = read("Resume which session? Its number, or Enter for none: ").strip()
    except (EOFError, KeyboardInterrupt):
        return None
    if not answer:
        return None
    if not answer.isdigit() or not 1 <= int(answer) <= len(rows):
        raise ResumeError(f"{answer!r} is not a number from 1 to {len(rows)}")
    return str(rows[int(answer) - 1]["folder"])


def choose_row(title: str, rows: list[str], *, input: Any = None, output: Any = None) -> int | None:
    """A full-screen picker: Up and Down move, Enter picks, Esc (or Ctrl+C) leaves. Returns the index of the row
    picked, or None. It draws on the terminal's alternate screen, so the chat comes back as it was."""
    from prompt_toolkit.application import Application
    from prompt_toolkit.data_structures import Point
    from prompt_toolkit.key_binding import KeyBindings
    from prompt_toolkit.layout import HSplit, Layout, Window
    from prompt_toolkit.layout.controls import FormattedTextControl

    at = 0
    keys = KeyBindings()

    def move(step: int) -> None:
        nonlocal at
        at = max(0, min(len(rows) - 1, at + step))

    keys.add("up")(lambda event: move(-1))
    keys.add("c-p")(lambda event: move(-1))
    keys.add("down")(lambda event: move(1))
    keys.add("c-n")(lambda event: move(1))
    keys.add("enter")(lambda event: event.app.exit(result=at))
    keys.add("escape")(lambda event: event.app.exit(result=None))
    keys.add("c-c")(lambda event: event.app.exit(result=None))

    def listing() -> list[tuple[str, str]]:
        return [("reverse" if i == at else "", f" {'>' if i == at else ' '} {row} \n") for i, row in enumerate(rows)]

    control = FormattedTextControl(listing, get_cursor_position=lambda: Point(0, at))  # the window scrolls to it
    body = HSplit([Window(FormattedTextControl([("bold", title)]), height=2),
                   Window(control, wrap_lines=False),
                   Window(FormattedTextControl([("#808080", "Up/Down: move   Enter: pick   Esc: cancel")]), height=1)])  # fmt: skip
    app: Application[int | None] = Application(Layout(body), key_bindings=keys, full_screen=True,
                                               input=input, output=output)  # fmt: skip
    app.ttimeoutlen = 0.05  # Esc alone leaves at once; an arrow key's escape sequence still arrives whole
    return app.run()


def _resumed_note(session: ChatSession) -> str:
    return (f"Resumed the chat session in {session.dir}: {session.resumed} earlier requests (/tasks lists them). "
            "/help lists the commands.")  # fmt: skip


def _auto_command(auto: dict[str, bool] | None, argument: str) -> str:
    if auto is None:
        return "! auto mode is not available here"
    if argument in ("on", "off"):
        auto["on"] = argument == "on"
    elif argument:
        return "! /auto takes on or off"
    if auto["on"]:
        return ("Auto mode is on: every plan is approved without asking you, and its record and report say so. "
                "/auto off asks again.")
    return "Auto mode is off: you approve each plan. /auto on approves them without asking."


def _task_list(session: ChatSession) -> str:
    if not session.turns:
        return "No task yet in this chat session."
    rows = [f"{i}. {t.task_id}  {'reply (no run)' if t.is_reply else t.status}  {t.model}{f' ({t.effort})' if t.effort else ''}  "
            f"{' '.join(t.question.split())[:60]}"
            for i, t in enumerate(session.turns, 1)]  # fmt: skip
    return "\n".join(rows)


def _status(
    session: ChatSession, models: ModelControl | None, limits: Callable[[], tuple[float, int]] | None,
    spend: Spend | None = None, auto: dict[str, bool] | None = None,
) -> str:
    lines = [f"Chat session {session.session_id} (folder: {session.dir})"]
    if auto is not None:
        lines.append("Auto mode: on, plans are approved without asking you (/auto off)" if auto["on"]
                     else "Auto mode: off, you approve each plan")  # fmt: skip
    if models is not None:
        effort = f", effort {models.effort()}" if models.effort else ""
        lines.append(f"Model: {models.current()}{effort} (for the following tasks)")
    if limits is not None:
        seconds, calls = limits()
        lines.append(f"Limits per task: {seconds:g} s of active runtime, {calls} LLM calls")
    lines.append(f"Disk: {session.runs_root} uses {human_size(dir_size(session.runs_root))}; /clean frees space")
    if session.keep_replies:
        lines.append("Replies: their records are kept under replies/")
    if spend is not None:
        lines += spend.lines()
    if not session.turns:
        lines.append("Tasks: none yet")
        return "\n".join(lines)
    counts: dict[str, int] = {}
    for t in session.turns:
        if not t.is_reply:
            counts[t.status] = counts.get(t.status, 0) + 1
    tasks = sum(counts.values())
    by_status = f" ({', '.join(f'{n} {s}' for s, n in counts.items())})" if tasks else ""
    lines.append(f"Tasks that ran a plan: {tasks}{by_status}; replies: {len(session.turns) - tasks}; "
                 "/tasks lists both")  # fmt: skip
    return "\n".join(lines)


def _judge_command(
    session: ChatSession, argument: str, judge: Callable[[Path], None] | None, write: Write
) -> None:
    if judge is None:
        write("! this chat cannot judge tasks")
        return
    if argument:
        if not argument.isdigit() or not 1 <= int(argument) <= len(session.turns):
            write(f"! /judge takes a task number from /tasks (1 to {len(session.turns)}), not {argument!r}")
            return
        turn = session.turns[int(argument) - 1]
    else:
        planned = [t for t in session.turns if not t.is_reply]
        if not planned:
            write("! no task in this chat session ran a plan to judge")
            return
        turn = planned[-1]
    if turn.folder is None:
        write(f"! task {turn.task_id} was not kept, so there are no results to judge")
        return
    judge(turn.folder)


def judge_task(
    task_dir: Path, model_name: str | None, make: Callable[[str], Any], has_key: Callable[[str], bool],
    confirm: Callable[[], bool], redact: Callable[[str], str], write: Write = print,
    on_record: Callable[[dict[str, Any]], None] | None = None,
) -> int:
    """Check the task can be judged, show the judge and its estimated cost, and judge it if `confirm()` says yes.

    `make(name)` builds the judge's model client. Returns the exit status: 0 judged or declined, 1 the judge
    gave no verdict, 2 the task cannot be judged or no judge model is available.
    """
    from abc_harness.agent.judge import JUDGE_EFFORT, JudgeRefused, default_model, judge, prepare
    from abc_harness.agent.model import ModelUnavailable

    try:
        prepared = prepare(task_dir, redact)
    except JudgeRefused as e:
        write(f"! cannot judge {task_dir.name}: {e}")
        return 2
    name = model_name or default_model(prepared.task_model, has_key)
    if name is None:
        write("! no judge model: add a key for a model other than the task's own to .env, or pass --model")
        return 2
    try:
        model = make(name)
    except ModelUnavailable as e:
        write(f"! {e}")
        return 2
    same = " (the task's own model, which tends to favour its own answers)" if name == prepared.task_model else ""
    estimate = prepared.estimate(name)
    if estimate:
        typical, most, currency = estimate
        cost = (f"about {jpy(to_jpy({currency: typical}))}, at most {jpy(to_jpy({currency: most}))} "
                "at list prices")
    else:
        cost = "cost unknown (no list price)"
    write(f"Judge {task_dir.name} with {name}{same}, effort {JUDGE_EFFORT}: {cost}.")
    if not confirm():
        write("Not judged.")
        return 0
    record = judge(prepared, model)
    if on_record is not None:
        on_record(record)  # the chat's running cost
    for line in judgment_lines(record):
        write(line)
    return 0 if record["status"] == "scored" else 1


def _clean_command(runs_root: Path, argument: str, read: Read, write: Write) -> None:
    words = argument.split()
    named = {"--task": None, "--session": None, "--tuning": None}
    if len(words) == 2 and words[0] in named:
        named[words[0]] = words[1]
    elif words:
        write(f"! /clean takes nothing, --task <folder>, --session <folder>, or --tuning <run_id>, not {argument!r}")
        return

    def confirm() -> bool:
        try:
            return read("Remove these? [y/N]: ").strip().lower() in ("y", "yes")
        except (EOFError, KeyboardInterrupt):
            return False

    clean_runs(runs_root, confirm, write, task=named["--task"], session=named["--session"], tuning=named["--tuning"])


def clean_runs(
    runs_root: Path, confirm: Callable[[], bool], write: Write = print, dry_run_hint: str = "Nothing was removed.",
    task: str | None = None, session: str | None = None, tuning: str | None = None,
) -> int:
    """List what a cleanup would remove (or, named, one task folder, one session folder, or one tuning run's
    tasks), and remove it only if `confirm()` says yes. Returns the exit status."""
    try:
        if task is not None:
            removals = plan_task_removal(runs_root, task)
        elif session is not None:
            removals = plan_session_removal(runs_root, session)
        elif tuning is not None:
            removals = plan_tuning_removal(runs_root, tuning)
        else:
            removals = plan_cleanup(runs_root)
    except CleanupError as e:
        write(f"! {e}")
        return 2
    if not removals:
        write(_nothing_to_remove(runs_root, tuning))
        return 0
    if task is not None or session is not None or tuning is not None:
        write(f"This deletes evidence from {runs_root}; it cannot be undone:")
    else:
        write(f"These can be removed from {runs_root} (the kept tasks' evidence stays):")
    for line in describe(removals, runs_root):
        write(line)
    if not confirm():
        write(dry_run_hint)
        return 0
    freed = apply_cleanup(removals)
    if (task is not None or session is not None) and runs_root.is_dir():
        write_index(runs_root)  # the index no longer lists what was deleted
    write(f"Removed {human_size(freed)}.")
    return 0


def _nothing_to_remove(runs_root: Path, tuning: str | None) -> str:
    if tuning is not None:
        return f"Tuning run {tuning} holds no task directories."
    kept = kept_tasks(runs_root)
    return (f"Nothing to remove in {runs_root}: it holds {len(kept)} kept tasks "
            f"({human_size(sum(dir_size(t) for t in kept))}), the evidence of plans that ran. "
            "/clean --task <folder> deletes one, /clean --session <folder> a session, /clean --tuning <run_id> a "
            "tuning run's tasks.")


def _disk_note(runs_root: Path, size: int) -> str:
    """At the start of a chat with a large runs/: where the space goes."""
    removable = sum(r.size for r in plan_cleanup(runs_root))
    if removable:
        return f"{runs_root} uses {human_size(size)}; {human_size(removable)} can be removed: /clean lists it."
    return (f"{runs_root} uses {human_size(size)}, almost all of it the evidence of {len(kept_tasks(runs_root))} kept "
            "tasks; /clean --task <folder> deletes one.")


def _model_command(models: ModelControl | None, name: str) -> str:
    if models is None:
        return "! this chat cannot switch models"
    if not name:
        listed = "\n".join(f"  {m}" for m in models.available())
        return f"Model: {models.current()}\nModels:\n{listed}\nSwitch with /model <name>; it applies to the following tasks."
    before = models.effort() if models.effort else None
    problem = models.switch(name)
    if problem:
        return f"! {problem}"
    spec = MODELS.get(name)
    note = " It cannot see images: figures in papers and its own figures are not shown to it." if spec and not spec.sees_images else ""
    after = models.effort() if models.effort else None
    if before and after and after != before:
        note += f" It has no effort {before}, so the effort is now {after}."
    return f"The following tasks use {name}.{note} Earlier tasks keep the model they ran with."


def _effort_command(models: ModelControl | None, level: str) -> str:
    if models is None or models.effort is None or models.set_effort is None:
        return "! this chat cannot change the effort"
    if not level:
        return (f"Effort: {models.effort()}\nLevels: {', '.join(EFFORTS)}\n"
                "Set it with /effort <level>; it applies to the following tasks.")  # fmt: skip
    if level not in EFFORTS:
        return f"! unknown effort {level!r}; choose one of: {', '.join(EFFORTS)}"
    problem = models.set_effort(level)
    if problem:
        return f"! {problem}"
    return f"The following tasks use effort {level}. Earlier tasks keep the effort they ran with."


def _skills_command(skills: SkillControl | None, argument: str) -> str:
    if skills is None:
        return "! this chat has no skills"
    try:
        available = skills.available()
    except SkillError as e:
        return f"! {e}"
    words = argument.split()
    if not words:
        if not available:
            return "No skills yet. Add one as skills/<name>/SKILL.md; skills/README.md says how."
        listed = "\n".join(f"  {'*' if name in skills.pinned else ' '} {name}: {about}" for name, about in available.items())
        return (f"Skills (* = will be used for your next request):\n{listed}\n"
                "Type /skills <name> to use one for your next request; /skills off cancels that before you send. "
                "Without it, the agent reads a skill by itself when your request matches its description.")  # fmt: skip
    if words[0] == "off":
        names = [skill_name(w) for w in words[1:]] or list(skills.pinned)
        missing = [n for n in names if n not in skills.pinned]
        if missing:
            return f"! not pinned: {', '.join(missing)}"
        skills.pinned[:] = [n for n in skills.pinned if n not in names]
        return f"{', '.join(names) or 'Nothing'} will not be used for your next request."
    names = [skill_name(w) for w in words]
    unknown = [n for n in names if n not in available]
    if unknown:
        return f"! no skill named {', '.join(unknown)}; /skills lists them"
    skills.pinned.extend(n for n in names if n not in skills.pinned)
    again = " ".join(f"/skills {n}" for n in names)
    return (f"{', '.join(names)} will be used for your next request. After that request it turns off; "
            f"type {again} again to use it again.")  # fmt: skip


def paper_options(folder: Path) -> list[tuple[str, str]]:
    """Read index titles and list current PDF paths without hashing or parsing a PDF."""
    try:
        index = json.loads((folder / LIBRARY_INDEX).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        index = {}
    titles = {}
    if isinstance(index, dict):
        for key, entry in index.items():
            if isinstance(entry, dict) and isinstance(entry.get("title"), str):
                relative = entry.get("path", key)  # older indexes were keyed by path
                if isinstance(relative, str):
                    titles[relative] = entry["title"]
    options = []
    for path in library_pdfs(folder):
        relative = path.relative_to(folder).as_posix()
        options.append((f"{folder.name}/{relative}", titles.get(relative) or path.stem))
    return options


def completions(
    text: str, models: ModelControl | None = None, skills: SkillControl | None = None,
    papers: Callable[[], list[tuple[str, str]]] | None = None,
) -> list[tuple[str, str, int]]:
    """Return (replacement, description, characters before the cursor to replace)."""
    if not text.startswith("/"):
        mention = re.search(r"(?<![a-zA-Z0-9_.+@-])@([^@`\n]*)\Z", text) if papers else None
        if not mention:
            return []
        query = mention[1].casefold()
        return [(f"`{label}`", title, len(mention[0])) for label, title in papers()
                if query in label.casefold() or query in title.casefold()]
    command, space, argument = text.partition(" ")
    if not space:
        return [(name, about, len(command)) for name, about in COMMANDS if name.startswith(command)]
    if command == "/skills" and skills is not None:
        word = argument.rpartition(" ")[2]
        if argument.startswith("off "):
            options = [(name, "pinned") for name in skills.pinned]
        else:
            try:
                available = skills.available()
            except SkillError:
                return []
            options = [(name, ("pinned · " if name in skills.pinned else "") + about) for name, about in available.items()]
            options += [("off", "unpin a skill, or all of them")] if " " not in argument else []
        return [(name, about, len(word)) for name, about in options if name.startswith(word)]
    if command == "/auto":
        options = [("on", "approve every plan without asking"), ("off", "ask me to approve each plan")]
        return [(name, about, len(argument)) for name, about in options if name.startswith(argument)]
    if models is None or " " in argument:
        return []
    if command == "/model":
        options = [(name.split(" (")[0], name.partition(" (")[2].rstrip(")")) for name in models.available()]
    elif command == "/effort":
        spec = MODELS.get(models.current())
        options = [(level, "current" if models.effort and level == models.effort() else "")
                   for level in (efforts_of(spec) if spec else EFFORTS)]  # fmt: skip
    else:
        return []
    return [(name, about, len(argument)) for name, about in options if name.startswith(argument)]


def _paper_line(line: str, folder: str, cursor: int | None = None) -> tuple[str, list[int]]:
    """Hide library directories outside the reference being edited, mapping source offsets to display."""
    offsets = [0]
    visible = []
    hidden = set()
    for hit in re.finditer(r"`" + re.escape(folder) + r"/[^`\n]*?\.[pP][dD][fF]`", line):
        if cursor is None or not hit.start() < cursor < hit.end():
            hidden.update(range(hit.start() + 1, line.rindex("/", hit.start(), hit.end()) + 1))
    for i, char in enumerate(line):
        if i not in hidden:
            visible.append(char)
        offsets.append(len(visible))
    return "".join(visible), offsets


def terminal_reader(
    history_file: Path,
    status: Callable[[], str] | None = None,
    models: ModelControl | None = None,
    skills: SkillControl | None = None,
    cost: Callable[[], str] | None = None,
    library_dir: Path | None = None,
) -> Read:
    """A prompt_toolkit line reader drawn as an input box: a rule above the prompt and below it a rule and a
    status line (`status`, for example the model, with `cost` in color at its right end). History with the arrow keys, Enter sends, Alt+Enter (Esc
    Enter) adds a line. On a terminal it starts by pushing the cursor to the last row, so the box sits at
    the bottom from the first prompt. When a line is sent, the box is erased and the prompt with the answer stays in the
    scrollback, the answer highlighted, so the chat session reads as history above the next box.
    """
    import asyncio
    import shutil

    from prompt_toolkit import PromptSession
    from prompt_toolkit.application import get_app
    from prompt_toolkit.completion import Completer, Completion
    from prompt_toolkit.filters import Condition
    from prompt_toolkit.history import FileHistory
    from prompt_toolkit.key_binding import KeyBindings
    from prompt_toolkit.layout.processors import Processor, Transformation
    from prompt_toolkit.layout.utils import explode_text_fragments
    from prompt_toolkit.output import create_output
    from prompt_toolkit.output.vt100 import Vt100_Output
    from prompt_toolkit.styles import Style

    bindings = KeyBindings()
    at_chat_prompt = False
    last_interrupt: float | None = None

    repeat_window = 1.0
    hint_timer: asyncio.TimerHandle | None = None

    def hide_exit_hint(*_) -> None:
        nonlocal hint_timer
        if hint_timer is not None:
            hint_timer.cancel()
            hint_timer = None
            session.app.invalidate()

    @bindings.add("c-c", filter=Condition(lambda: at_chat_prompt))
    def clear_or_quit(event):  # type: ignore[no-untyped-def]
        nonlocal last_interrupt, hint_timer
        now = monotonic()
        if event.is_repeat and last_interrupt is not None and now - last_interrupt <= repeat_window:
            event.app.exit(exception=KeyboardInterrupt())
            return
        last_interrupt = now
        event.current_buffer.reset()
        hint_timer = asyncio.get_running_loop().call_later(repeat_window, hide_exit_hint)

    @bindings.add("escape", "enter")
    def _(event):  # type: ignore[no-untyped-def]
        event.current_buffer.insert_text("\n")

    @Condition
    def paper_menu_open() -> bool:
        state = get_app().current_buffer.complete_state
        return bool(state and state.completions and state.completions[0].text.startswith("`"))

    @bindings.add("enter", filter=paper_menu_open)
    def confirm_paper(event):  # type: ignore[no-untyped-def]
        buffer = event.current_buffer
        state = buffer.complete_state
        buffer.apply_completion(state.current_completion or state.completions[0])
        if buffer.document.current_char == " ":
            buffer.cursor_right()
        else:
            buffer.insert_text(" ")

    def rule() -> str:
        return "─" * max(1, get_app().output.get_size().columns)

    def toolbar() -> list[tuple[str, str]]:
        from prompt_toolkit.utils import get_cwidth

        line = [("class:rule", rule())]
        if hint_timer is not None:
            return line + [("", "\n"), ("class:status", " Press Ctrl+C again to exit.")]
        text = f" {status()}" if status else ""
        right = f"{cost()} " if cost else ""
        if not (text or right):
            return line
        gap = get_app().output.get_size().columns - get_cwidth(text) - get_cwidth(right)
        if gap < 2:  # too narrow for both: the cost wins, the settings can be read with /status
            text, gap = "", max(0, get_app().output.get_size().columns - get_cwidth(right))
        return line + [("", "\n"), ("class:status", text), ("", " " * gap), ("class:cost", right)]

    style = Style.from_dict({"rule": "#808080", "prompt": "bold", "status": "#808080", "cost": "bold #e5b72e",
                             "bottom-toolbar": "noreverse bg:default", "bottom-toolbar.text": ""})  # fmt: skip
    if sys.stdout.isatty():
        # Fill one screen: the coin in the middle, then the cursor on the last row, so the box starts at the
        # bottom and the history scrolls up above it.
        size = shutil.get_terminal_size()
        print(splash(size.columns, size.lines, color=colors_on()), end="", flush=True)
    class ChatCompleter(Completer):
        def __init__(self, folder: Path | None):
            self.papers = cache(lambda: paper_options(folder)) if folder is not None else None

        def get_completions(self, document, complete_event):  # type: ignore[no-untyped-def]
            options = completions(document.text_before_cursor, models, skills, self.papers)
            titles = Counter(about for text, about, _ in options if text.startswith("`"))
            for text, about, back in options:
                if text.startswith("`"):
                    detail = text[1:-1].partition("/")[2] if titles[about] > 1 else ""
                    yield Completion(text, start_position=-back, display=about, display_meta=detail)
                else:
                    yield Completion(text, start_position=-back, display_meta=about)

    class PaperDisplay(Processor):
        def apply_transformation(self, ti):  # type: ignore[no-untyped-def]
            line = ti.document.lines[ti.lineno]
            if "`" not in line:
                return Transformation(ti.fragments)
            cursor = ti.document.cursor_position_col if ti.lineno == ti.document.cursor_position_row else None
            _, offsets = _paper_line(line, library_dir.name, cursor)
            fragments = explode_text_fragments(ti.fragments)
            kept = [char for i, char in enumerate(fragments)
                    if i >= len(line) or offsets[i] < offsets[i + 1]]
            return Transformation(kept, lambda i: offsets[min(i, len(line))],
                                  lambda i: min(len(line), bisect_left(offsets, i)))

    def menu_rows() -> int:
        """Blank rows opened between the top rule and the prompt while the menu is open: prompt_toolkit draws
        the menu only inside the rows it owns, and it opens upward there because the box sits at the bottom."""
        state = session.default_buffer.complete_state
        # The menu's own list, not one recomputed from the text: picking an entry puts it in the text, and the
        # menu keeps showing every entry while you move through them.
        return min(MENU_ROWS, len(state.completions)) if state else 0

    class FittedOutput(Vt100_Output):
        """Draws the box at the height it needs. Asking the terminal where the cursor is (CPR) makes
        prompt_toolkit stretch the box from the cursor to the bottom row, so a prompt that starts mid-screen,
        as one does after the menu has grown the box upward, fills the rest of the screen. Without CPR it
        hides the status line unless it is told the rows below the cursor, so it is told one."""

        def get_rows_below_cursor_position(self) -> int:
            return 1

    output = FittedOutput.from_pty(sys.stdout) if sys.stdout.isatty() else create_output()
    if isinstance(output, FittedOutput):
        output.enable_cpr = False
    history_file.parent.mkdir(parents=True, exist_ok=True)
    session: PromptSession[str] = PromptSession(history=FileHistory(str(history_file)), key_bindings=bindings,
                                                style=style, erase_when_done=True, output=output,
                                                complete_while_typing=True, reserve_space_for_menu=0)  # fmt: skip

    session.app.key_processor.before_key_press += hide_exit_hint

    def read(message: str) -> str:
        nonlocal at_chat_prompt, last_interrupt
        hide_exit_hint()
        at_chat_prompt = message == PROMPT
        last_interrupt = None
        head, _, prompt = message.rpartition("\n")
        if head:
            print(head)  # a question's lines stay above the box; only its last line is the prompt
        opened = {"most": 0}

        def box() -> list[tuple[str, str]]:
            # The menu opens upward into blank rows between the top rule and the prompt. prompt_toolkit never
            # shrinks the rows it owns while reading, so once the menu closes those rows move above the box:
            # the box keeps its size at the bottom, and sending the line erases the blank rows with it.
            rows = menu_rows()
            opened["most"] = max(opened["most"], rows)
            return [("", "\n" * (opened["most"] - rows)), ("class:rule", rule() + "\n" * (1 + rows)),
                    ("class:prompt", prompt)]

        show_papers = at_chat_prompt and library_dir is not None
        answer = session.prompt(box, bottom_toolbar=toolbar,
                                input_processors=[PaperDisplay()] if show_papers else [],
                                completer=ChatCompleter(library_dir if at_chat_prompt else None))
        if opened["most"] and isinstance(output, FittedOutput):
            print(_scroll_back(opened["most"], shutil.get_terminal_size().lines), end="", flush=True)
        print()
        shown = _paper_line(answer, library_dir.name)[0] if show_papers else answer
        print(_echo(prompt + shown, shutil.get_terminal_size().columns))
        return answer

    return read


def _scroll_back(rows: int, lines: int) -> str:
    """Undo the scroll the completion menu caused. Opening it grew the box at the bottom of the screen by
    `rows`, which scrolled the screen up; sending the line erased the box, leaving those rows blank under the
    cursor. Scrolling the screen back down (reverse index at the top row) returns the history to where it was
    and the cursor to the top of a box of BOX_ROWS at the bottom, so the next box sits at the bottom again."""
    rows = min(rows, max(0, lines - BOX_ROWS))
    return f"\033[1;1H{'\033M' * rows}\033[{lines - BOX_ROWS + 1};1H"


BOX_ROWS = 4  # the input box: top rule, prompt line, bottom rule, status line
MENU_ROWS = 16  # the most completions prompt_toolkit's menu shows at once; it scrolls for more


def _echo(text: str, width: int) -> str:
    """The sent line as it stays in the scrollback: each line on a grey band padded to the terminal width."""
    from prompt_toolkit.utils import get_cwidth  # counts a CJK character as two columns

    if not colors_on():
        return text
    return "\n".join(f"{ECHO_BAND}{line}{' ' * max(0, width - get_cwidth(line))}{RESET}"
                     for line in text.split("\n"))  # fmt: skip
