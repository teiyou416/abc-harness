"""Command-line interface: `image build`, `run`, `ask`, `chat`, `trace summary`, and `export`."""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from collections.abc import Callable
from dataclasses import asdict, replace
from pathlib import Path
from typing import Any

from abc_harness.agent.judge import JUDGE_EFFORT
from abc_harness.agent.model import (
    API_KEY_NAMES,
    DEFAULT_EFFORT,
    DEFAULT_MODEL,
    EFFORTS,
    MODELS,
    ModelUnavailable,
    make_model,
)
from abc_harness.agent.secrets import Secrets, abc_home, default_env_file, save_env_values
from abc_harness.execution.export import ExportError, export_task
from abc_harness.execution.limits import (
    DEFAULT_CLOUD_LIMIT_USD,
    DEFAULT_LLM_CALL_LIMIT,
    DEFAULT_TIME_LIMIT_SECONDS,
    Budget,
)
from abc_harness.execution.runner import DockerRunner, RunnerError, build_image
from abc_harness.execution.sessions import ASK, RUN, SESSION_FILE, TUNING, ResumeError, SessionFolder
from abc_harness.execution.task import EXAMPLE_METRICS, TaskResult, run_task
from abc_harness.execution.trace import summarize_events
from abc_harness.interfaces.common.events import task_end
from abc_harness.interfaces.common.session_loop import AUTO_MODE, ChatSetup
from abc_harness.interfaces.terminal.chat import (
    choose_row,
    clean_runs,
    pick_session,
    run_chat,
    terminal_reader,
)
from abc_harness.interfaces.terminal.console import Console
from abc_harness.interfaces.terminal.display import color_diff, colors_on
from abc_harness.literature.pdf import PARSER_IMAGE
from abc_harness.planning.approval import AutoApprove
from abc_harness.planning.plan import Plan, PlanError, load_plan
from abc_harness.simulators import (
    DOCKER_DIR,
    PLAYGROUND_DOCKERFILE,
    PLAYGROUND_IMAGE,
    REPO_ROOT,
    SIMULATORS,
    SimulatorError,
)
from abc_harness.tools.read_skill import SkillError, load_skills, skill_name

Read = Callable[[str], str]
Write = Callable[[str], None]


S2_KEY = "SEMANTIC_SCHOLAR_API_KEY"  # optional; without it literature search uses OpenAlex only
PDF_PARSER = "pdf-parser"
PLAYGROUND = "playground"
# Images that are not a simulator's run image: name for --only -> (tag, Dockerfile, build context).
TOOL_IMAGES = {
    PLAYGROUND: (PLAYGROUND_IMAGE, PLAYGROUND_DOCKERFILE, DOCKER_DIR),
    PDF_PARSER: (PARSER_IMAGE, DOCKER_DIR / "mineru" / "Dockerfile", DOCKER_DIR / "mineru"),
}


def all_images() -> dict[str, tuple[str, Path, Path]]:
    """Every image the harness builds: name -> (tag, Dockerfile, build context)."""
    runs = {name: (sim.image_tag, sim.dockerfile, DOCKER_DIR) for name, sim in sorted(SIMULATORS.items())}
    return runs | TOOL_IMAGES

IMAGE_VERSIONS_DOC = REPO_ROOT / "docs" / "image-versions.md"
TUNING_TASKS = REPO_ROOT / "examples" / "tuning" / "testset_1.toml"
TUNE_AGENT = ("deepseek-flash", "high")  # the agent of the current tuning series (docs/test/tuning.md)
# The researcher's defaults in .env; the first-run key setup writes the model, and the dashboard's Manage page
# either. --model and --effort override them.
MODEL_SETTING, EFFORT_SETTING = "ABC_HARNESS_MODEL", "ABC_HARNESS_EFFORT"
ENV_FILE_HELP = "file holding API keys (default: .env in ABC_HOME)"
RUNNER_SETTING, RUNNERS, DEFAULT_RUNNER = "ABC_HARNESS_RUNNER", ("docker", "modal"), "modal"
MODAL_TOKEN_NAMES = ("MODAL_TOKEN_ID", "MODAL_TOKEN_SECRET")
# Developer mode: each task's ID when it starts and its run statistics when it ends. --dev turns it on for one
# command, this setting in .env for every command.
DEV_SETTING = "ABC_HARNESS_DEV"
# Auto mode for every ask, chat and dashboard: --auto turns it on for one command, this setting in .env (which the
# researcher writes, or the dashboard's Manage page) for every one. Tuning approves by itself and ignores it.
AUTO_SETTING = "ABC_HARNESS_AUTO"
SWITCH_VALUES = {"1": True, "true": True, "on": True, "0": False, "false": False, "off": False}


def prompt_decision(
    plan: Plan, read: Read | None = None, write: Write = print, allow_revise: bool = False
) -> tuple[str, str]:
    """Show the plan and ask the researcher to decide.

    An empty answer (Enter) approves. End of input or an unreadable terminal
    counts as a rejection, so a closed terminal never starts a run.
    """
    read = read or input
    choices = "approve/revise/reject" if allow_revise else "approve/reject"
    shown = choices.replace("approve", "approve(default)", 1)
    if plan.code_diff and colors_on():
        plan = replace(plan, code_diff=color_diff(plan.code_diff))
    write(plan.render())
    write("")
    while True:
        try:
            answer = read(f"Approve this plan? [{shown}]: ").strip().lower()
        except (EOFError, OSError):
            return "reject", "no answer (input closed)"
        if answer in ("", "approve", "a", "yes", "y"):
            return "approve", ""
        if answer in ("reject", "no", "n") or (answer == "r" and not allow_revise):
            return "reject", _read_optional(read, "Reason (optional): ")
        if allow_revise and answer in ("revise", "r"):
            comment = _read_optional(read, "What should change? ")
            if comment:
                return "revise", comment
            write("A revision needs a comment.")
            continue
        write(f"Please answer one of: {choices}.")


def prompt_answer(question: str, read: Read | None = None, write: Write = print) -> str:
    read = read or input
    write(f"\nQuestion from the agent: {question}")
    return _read_optional(read, "Your answer: ")


def _read_optional(read: Read, prompt: str) -> str:
    try:
        return read(prompt).strip()
    except (EOFError, OSError):
        return ""


def build_parser() -> argparse.ArgumentParser:
    home = abc_home()  # every default path is in it, wherever the command runs from
    parser = argparse.ArgumentParser(prog="abc-harness", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    image = sub.add_parser("image", help="manage execution images")
    image_sub = image.add_subparsers(dest="image_command", required=True)
    build = image_sub.add_parser("build", help="build the execution image of each simulator and the tool images")
    build.add_argument("--only", default="all", choices=["all", *sorted(SIMULATORS), *TOOL_IMAGES],
                       help="build one image instead of all")  # fmt: skip
    versions = image_sub.add_parser("versions", help="write what each local image holds to docs/image-versions.md")
    versions.add_argument("--out", type=Path, default=IMAGE_VERSIONS_DOC)

    def task_options(p: argparse.ArgumentParser) -> None:
        p.add_argument("--runs-dir", type=Path, default=home / "runs", help="where session folders go (default: runs/ in ABC_HOME)")
        p.add_argument("--time-limit-seconds", type=float, default=DEFAULT_TIME_LIMIT_SECONDS,
                       help="active runtime limit per task (default: 7200)")  # fmt: skip
        p.add_argument("--quiet", action="store_true",
                       help="hide live progress: the status line and the line kept for each tool call")  # fmt: skip
        p.add_argument("--cloud-limit-usd", type=float, default=DEFAULT_CLOUD_LIMIT_USD,
                       help=f"estimated cloud spend per task on the Modal runner (default: {DEFAULT_CLOUD_LIMIT_USD})")  # fmt: skip
        p.add_argument("--runner", choices=RUNNERS,
                       help=f"where images run (default: {RUNNER_SETTING} in .env, else {DEFAULT_RUNNER})")  # fmt: skip
        p.add_argument("--env-file", type=Path, help=ENV_FILE_HELP)

    run = sub.add_parser("run", help="review a plan file (TOML or plan.json) and run it after approval")
    run.add_argument("plan", type=Path)
    run.add_argument("--metrics", type=Path, help="the metric script for the plan's metrics "
                     "(default: examples/metrics/<simulator>.py)")  # fmt: skip
    task_options(run)

    def developer_option(p: argparse.ArgumentParser) -> None:
        p.add_argument("--dev", action="store_true",
                       help=f"developer mode: show each task's ID and its run statistics (time, model calls and "
                            f"tokens, tools, cost); {DEV_SETTING}=1 in .env turns it on for every command")  # fmt: skip

    def agent_options(p: argparse.ArgumentParser, fixed: tuple[str, str] | None = None) -> None:
        """`fixed` is a (model, effort) pair that ignores .env, for runs that must compare with earlier ones."""
        model_help = f"default: {fixed[0]}, whatever .env says" if fixed else \
            f"default: {MODEL_SETTING} in .env, else {DEFAULT_MODEL}"  # fmt: skip
        effort_help = f"default: {fixed[1]}, whatever .env says" if fixed else \
            f"default: {EFFORT_SETTING} in .env, else {DEFAULT_EFFORT}"  # fmt: skip
        p.add_argument("--model", help=model_help)
        p.add_argument("--effort", choices=EFFORTS, help=effort_help)
        if fixed:
            p.set_defaults(model=fixed[0], effort=fixed[1])
        p.add_argument("--llm-call-limit", type=int, default=DEFAULT_LLM_CALL_LIMIT, help="per task")
        p.add_argument("--skills-dir", type=Path, default=home / "skills", metavar="DIR",
                       help="your skills, one <name>/SKILL.md each (default: skills/ in ABC_HOME)")  # fmt: skip
        p.add_argument("--library", type=Path, default=home / "papers", metavar="DIR",
                       help="the local library: PDFs the agent may open; name a paper in your request to have it read (default: papers/ in ABC_HOME)")  # fmt: skip
        task_options(p)

    ask = sub.add_parser("ask", help="describe an experiment; the agent drafts a plan for your approval")
    ask.add_argument("question", help="the research question, in any language")
    ask.add_argument("--skill", action="append", default=[], metavar="NAME",
                     help="give the agent this skill whole (repeatable); others it reads when they match")  # fmt: skip
    agent_options(ask)
    chat = sub.add_parser("chat", help="a chat session with the agent; each request runs as its own task")
    agent_options(chat)
    chat.add_argument("--resume", nargs="?", const="", metavar="SESSION_FOLDER",
                      help="continue an earlier chat session in its own folder: lists the recent ones to pick "
                           "from, or takes the session folder's name")  # fmt: skip
    dashboard = sub.add_parser("dashboard", help="a local web page next to the terminal: chat with the agent and "
                                                 "read the sessions in runs/")  # fmt: skip
    agent_options(dashboard)
    for p in (run, ask, chat, dashboard):
        developer_option(p)
    dashboard.add_argument("--port", type=int, default=8765,
                           help="where to listen on 127.0.0.1 (default: 8765; if busy, the next free of 9 more)")  # fmt: skip
    dashboard.add_argument("--no-browser", action="store_true", help="do not open the page in the browser")
    dashboard.add_argument("--auto", action="store_true",
                           help=f"start in auto mode: approve every plan without asking you; the page can turn it "
                                f"off (default: {AUTO_SETTING} in .env, else off)")  # fmt: skip
    for p in (ask, chat):
        p.add_argument("--auto", action="store_true",
                       help="auto mode: approve every plan without asking you; the plan is still shown, and its "
                            f"approval record and report say auto mode approved it (default: {AUTO_SETTING} in "
                            ".env, else off)")  # fmt: skip
        p.add_argument("--keep-replies", action="store_true",
                       help="keep the record of a task that runs no plan (normally only kept tasks stay): for "
                            "finding out why an answer went wrong")  # fmt: skip
    tune = sub.add_parser("tune", help="run the tuning tasks unattended, judge each answer, and sum up the metrics; "
                                       "the script approves every first plan itself")  # fmt: skip
    tune.add_argument("--tasks", type=Path, default=TUNING_TASKS)
    tune.add_argument("--only", nargs="+", metavar="ID",
                      help="run only these tasks (a partial run), by ID, such as Q1 or C2")
    tune.add_argument("--mode", nargs="+", choices=["easy", "medium", "hard", "all"],
                      help="run every task of these kinds: easy (questions that need no simulation), medium "
                      "(experiments on the simulator's parameters), hard (experiments that change its code), all "
                      "(every task, as without --mode and --only); with --only, both")  # fmt: skip
    tune.add_argument("--judge-model", default="deepseek-v4-pro",
                      help="the judge; keep it the same across runs (default: deepseek-v4-pro)")  # fmt: skip
    tune.add_argument("--note", default="", help="the change under test, for the record")
    agent_options(tune, fixed=TUNE_AGENT)  # tuning runs compare with each other, so .env does not move them
    tune.set_defaults(quiet=False)

    results = sub.add_parser("results", help="rebuild runs/README.md and the experiment index, and session.md "
                                             "for sessions a crash left without one")  # fmt: skip
    results.add_argument("--runs-dir", type=Path, default=home / "runs")

    trace = sub.add_parser("trace", help="inspect task traces")
    trace_sub = trace.add_subparsers(dest="trace_command", required=True)
    clean = sub.add_parser("clean", help="free disk space in runs/: working files a crash left and kept replies of "
                                         "ended sessions, or a task, session or tuning run you name")  # fmt: skip
    clean.add_argument("--runs-dir", type=Path, default=home / "runs")
    named = clean.add_mutually_exclusive_group()
    named.add_argument("--task", metavar="FOLDER", help="delete this task folder and its evidence")
    named.add_argument("--session", metavar="FOLDER", help="delete this session folder: its tasks, session.md, trace")
    named.add_argument("--tuning", metavar="RUN_ID", help="delete the tasks of this tuning run (its summary stays)")
    clean.add_argument("--yes", action="store_true", help="remove without asking; without it, only list")
    export = sub.add_parser("export", help="package a task's modified simulator source")
    export.add_argument("task", type=Path, help="a task folder: runs/<session folder>/<task folder>")
    export.add_argument("--runs-dir", type=Path, default=home / "runs")
    export.add_argument("--runner", choices=RUNNERS,
                        help=f"where to get the original source if it is not cached (default: {RUNNER_SETTING} in .env)")
    export.add_argument("--env-file", type=Path, help=ENV_FILE_HELP)
    summary = trace_sub.add_parser("summary", help="summarize model calls, tokens, tools, and errors")
    summary.add_argument("task_dir", type=Path, help="a task folder: runs/<session folder>/<task folder>")
    return parser


def _chat(
    args: argparse.Namespace, model: Any, literature: Any, redact: Callable[[str], str], key: Callable[[str], Any],
    runner: Any,
) -> int:
    from abc_harness.agent.session import ChatSession

    setup = ChatSetup(model, runner, key, literature, redact, args.library, args.skills_dir,
                      args.time_limit_seconds, args.llm_call_limit, args.cloud_limit_usd,
                      auto={"on": args.auto}, developer={"on": args.dev})  # fmt: skip
    skills, spend = setup.skills, setup.spend  # spend: this chat's running cost, shown at the right of the input box

    def status() -> str:
        m = setup.model
        pinned = f" · skills (next task): {', '.join(skills.pinned)}" if skills.pinned else ""
        mode = " · AUTO-APPROVE (/auto off)" if setup.auto["on"] else ""
        return f"{m.name} · effort {m.effort}{mode}{pinned} · /help for commands · Alt+Enter for a new line"

    console = None if args.quiet else Console()

    def turn(session: ChatSession, text: str) -> Any:
        try:
            return setup.run_turn(session, text, lambda question: prompt_answer(question, read=read),
                                  lambda plan: prompt_decision(plan, read=read, allow_revise=True),
                                  on_event=console,
                                  on_start=_announce if setup.developer["on"] else None)  # fmt: skip
        finally:
            if console:
                console.idle()  # a stopped task must not leave the status line over the prompt

    read = terminal_reader(args.runs_dir / ".chat_history", status, setup.models, skills, cost=spend.short,
                           library_dir=args.library)
    print(f"ABC Harness chat with {model.name}.")

    def new_session(resume: str | None = None) -> ChatSession:
        return ChatSession(args.runs_dir, keep_replies=args.keep_replies, resume=resume)

    first = None
    choose = choose_row if sys.stdin.isatty() and sys.stdout.isatty() else None
    if args.resume is not None:
        try:
            name = args.resume or pick_session(args.runs_dir, read, print, choose)
            first = new_session(name) if name else None  # none picked: a new chat session
        except ResumeError as e:
            print(f"error: {e}", file=sys.stderr)
            return 2
    return run_chat(new_session, turn, read, show_answers=args.quiet, models=setup.models, limits=setup.limits,
                    skills=skills, spend=spend, auto=setup.auto, first=first, choose=choose,
                    developer=setup.developer)  # fmt: skip


def _dashboard(args: argparse.Namespace) -> int:
    """The dashboard starts without the model's key or the Modal token: the page says what is missing, its Keys
    page saves them, and a request makes the model and the runner once they are there."""
    from abc_harness.agent.session import ChatSession
    from abc_harness.interfaces.web.page_chat import PageChat
    from abc_harness.interfaces.web.server import Dashboard, Defaults, Keys, serve
    from abc_harness.literature import HttpFetcher, Literature

    keys = Keys(args.env_file, (*API_KEY_NAMES, *MODAL_TOKEN_NAMES, S2_KEY, RUNNER_SETTING), MODAL_TOKEN_NAMES,
                Defaults(auto=AUTO_SETTING, developer=DEV_SETTING, model=MODEL_SETTING, effort=EFFORT_SETTING,
                         model_default=DEFAULT_MODEL, effort_default=DEFAULT_EFFORT))  # fmt: skip
    try:
        name, effort = default_model(args, keys.secrets)
        developer = developer_mode(args, keys.get(DEV_SETTING))
        args.auto_flag, args.auto = args.auto, auto_mode(args, keys.get(AUTO_SETTING))
    except ValueError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    try:
        model = make_model(name, effort, keys.get)
    except ModelUnavailable:
        model = None
    try:
        runner = make_runner(args)
    except (RunnerError, ValueError):
        runner = None

    def missing(model_name: str) -> list[str]:
        spec = MODELS.get(model_name)
        needed = [spec.provider.key_name] if spec else []
        runner_name = args.runner or (keys.get(RUNNER_SETTING) or DEFAULT_RUNNER).lower()
        needed += MODAL_TOKEN_NAMES if runner_name == "modal" else ()
        return [n for n in needed if not keys.has(n)]

    literature = Literature(HttpFetcher(), keys.get(S2_KEY))
    setup = ChatSetup(model, runner, keys.get, literature, keys.redact, args.library, args.skills_dir,
                      args.time_limit_seconds, args.llm_call_limit, args.cloud_limit_usd,
                      auto={"on": args.auto}, developer={"on": developer})  # fmt: skip
    chat = PageChat(setup, lambda resume=None: ChatSession(args.runs_dir, resume=resume), (name, effort),
                    make_runner=lambda: make_runner(args), missing_keys=missing)  # fmt: skip
    _announce_auto(args)
    return serve(Dashboard(args.runs_dir, keys.redact, chat, keys, args.skills_dir), args.port,
                 open_browser=not args.no_browser)


def _tune(
    args: argparse.Namespace, model: Any, literature: Any, redact: Callable[[str], str], key: Callable[[str], Any],
    runner: Any,
) -> int:
    import subprocess

    from abc_harness.agent.judge import JudgeRefused, default_model, judge, prepare, prepare_answer
    from abc_harness.agent.loop import run_agent_task
    from abc_harness.interfaces.terminal.tuning import (
        NO_RESEARCHER_REPLY,
        QUESTION,
        load_tasks,
        new_run_id,
        run_tuning,
        select_tasks,
        tuning_approver,
    )

    tasks = load_tasks(args.tasks)
    if args.only or args.mode:
        try:
            tasks = select_tasks(tasks, args.only, args.mode)
        except ValueError as e:
            print(f"error: {e} in {args.tasks}", file=sys.stderr)
            return 2
    judge_name = args.judge_model or default_model(model.name, lambda name: key(name) is not None)
    if judge_name is None:
        print("error: no judge model: add a key for a model other than the agent's to .env", file=sys.stderr)
        return 2
    try:
        judge_model = make_model(judge_name, JUDGE_EFFORT, key)
    except ModelUnavailable as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, check=False).stdout.strip()
    dirty = subprocess.run(["git", "status", "--porcelain", "src"], capture_output=True, text=True, check=False).stdout.strip()
    run_id = new_run_id()
    meta = {"run_id": run_id, "commit": commit + ("+uncommitted" if dirty else ""), "model": model.name,
            "effort": model.effort, "judge_model": judge_name, "tasks_file": str(args.tasks),
            "task_ids": [t["id"] for t in tasks], "note": args.note}  # fmt: skip
    print(f"Tuning run {run_id}: {len(tasks)} tasks with {model.name} (effort {model.effort}), judged by "
          f"{judge_name}. Every plan is approved by the script, and every question gets a fixed reply.")

    out_dir = args.runs_dir / "tuning" / run_id
    # A tuning run is one session: its trace, and every task it ran in a folder named by the task's ID.
    session = SessionFolder(args.runs_dir, path=out_dir, index=False, kind=TUNING)

    def run_one(task: dict[str, str]) -> Path:
        result = run_agent_task(
            task["request"], model, runner, lambda question: NO_RESEARCHER_REPLY, tuning_approver(),
            runs_root=args.runs_dir, session=session, folder_name=task["id"],
            budget=Budget(time_limit_seconds=args.time_limit_seconds, llm_call_limit=args.llm_call_limit,
                                 cloud_limit_usd=args.cloud_limit_usd),
            redact=redact, literature=literature, on_start=_announce, library_dir=args.library,
            on_event=None if args.quiet else Console(),
        )  # fmt: skip
        assert result.folder is not None
        return result.folder

    def judge_one(task: dict[str, str], task_dir: Path) -> tuple[dict[str, Any] | None, str]:
        try:
            prepared = (prepare_answer(task_dir, task["reference"], redact) if task.get("kind") == QUESTION
                        else prepare(task_dir, redact))  # fmt: skip
            record = judge(prepared, judge_model)
        except JudgeRefused as e:
            return None, str(e)
        return record, ""

    try:
        run_tuning(tasks, run_one, judge_one, out_dir, meta)
    finally:
        session.close()
    return 0


def write_image_versions(out: Path, runner: Any = None) -> int:
    """Write docs/image-versions.md from each local image's versions file: the maintainer's verified build,
    for researchers to compare with their own."""
    from datetime import date

    runner = runner or DockerRunner()
    images = [(name, tag) for name, (tag, _, _) in all_images().items()]
    sections, missing = [], []
    for name, tag in images:
        try:
            image_id, text = _versions(runner, tag)
        except Exception as e:  # noqa: BLE001 - report every image that cannot be read, then stop
            missing.append(f"{tag}: {e}")
            continue
        sections += [f"## {name}", "", f"`{tag}`, image `{image_id}`", "", "```text", text, "```", ""]
    if missing:
        print("error: no versions file in " + "; ".join(missing) + "; rebuild with `abc-harness image build`",
              file=sys.stderr)  # fmt: skip
        return 2
    head = out.read_text(encoding="utf-8").split("\n## ", 1)[0] if out.exists() else "# Image versions\n"
    head = head.split("\nGenerated ")[0].rstrip().removesuffix("Not generated yet.").rstrip()
    out.write_text(f"{head}\n\nGenerated by `abc-harness image versions` on {date.today().isoformat()}.\n\n"
                   + "\n".join(sections), encoding="utf-8")  # fmt: skip
    print(f"Wrote {out} for {len(images)} images.")
    return 0


def _versions(runner: Any, tag: str) -> tuple[str, str]:
    """An image's ID and the versions file it wrote at build time."""
    from abc_harness.execution.task import VERSIONS_FILE

    image_id = runner.image_info(tag)["image_id"]
    with tempfile.TemporaryDirectory() as tmp:
        runner.export(image_id, VERSIONS_FILE, Path(tmp) / "versions.txt")
        return image_id, (Path(tmp) / "versions.txt").read_text(encoding="utf-8").strip()


def playground_mismatches(playground: str, run_images: dict[str, str]) -> list[str]:
    """What a run image's versions file holds that the playground's lacks, section by section (the image's own
    name aside): the playground must hold every simulator's toolchain and the same analysis environment."""
    def sections(text: str) -> dict[str, set[str]]:
        found: dict[str, set[str]] = {}
        current = ""
        for line in text.splitlines():
            if line.startswith("## "):
                current = line[3:].strip()
            elif line.strip():
                found.setdefault(current, set()).add(line.strip())
        found.pop("image", None)
        return found

    held = sections(playground)
    problems = []
    for name, text in run_images.items():
        for section, lines in sections(text).items():
            for line in sorted(lines - held.get(section, set())):
                problems.append(f"{name} {section}: {line}")
    return problems


def check_playground(runner: Any = None) -> int:
    """Fail when the playground image differs from a run image in a version they share (docs/project-spec.md,
    "Execution environment")."""
    runner = runner or DockerRunner()
    _, playground = _versions(runner, PLAYGROUND_IMAGE)
    runs = {name: _versions(runner, sim.image_tag)[1] for name, sim in sorted(SIMULATORS.items())}
    problems = playground_mismatches(playground, runs)
    if problems:
        print("error: the playground image differs from the run images; rebuild them together:\n  "
              + "\n  ".join(problems[:40]), file=sys.stderr)  # fmt: skip
        return 3
    print("The playground image holds every version the run images hold.")
    return 0


def make_runner(args: argparse.Namespace) -> Any:
    """The runner a command uses: --runner if given, else ABC_HARNESS_RUNNER in .env, else Modal. The Modal
    runner gets the Modal token from .env and nothing else. Raises ValueError for a choice it cannot make."""
    secrets = Secrets.load(args.env_file, names=(RUNNER_SETTING, *MODAL_TOKEN_NAMES))
    name = args.runner or (secrets.get(RUNNER_SETTING).lower() if secrets.has(RUNNER_SETTING) else DEFAULT_RUNNER)
    if name == "docker":
        return DockerRunner()
    if name != "modal":
        raise ValueError(f"unknown runner {name!r} ({RUNNER_SETTING} in {args.env_file}); choose docker or modal")
    missing = [n for n in MODAL_TOKEN_NAMES if not secrets.has(n)]
    if missing:
        raise ValueError(f"the Modal runner needs {' and '.join(missing)} in {args.env_file}; create a token in "
                         "Modal under Settings, API Tokens")  # fmt: skip
    from abc_harness.execution.modal_runner import ModalRunner, ModalSdk

    images = {tag: (dockerfile, context) for tag, dockerfile, context in all_images().values()}
    return ModalRunner(ModalSdk(*(secrets.get(n) for n in MODAL_TOKEN_NAMES)), images)


def default_model(args: argparse.Namespace, secrets: Secrets) -> tuple[str, str]:
    """The model and effort a command uses: --model and --effort if given, else the researcher's defaults in
    .env (MODEL_SETTING, EFFORT_SETTING), else the harness's. The first-run key setup and the dashboard's Manage
    page write them; /model in chat changes the model for that chat only."""
    name = args.model or (secrets.get(MODEL_SETTING) if secrets.has(MODEL_SETTING) else DEFAULT_MODEL)
    effort = args.effort or (secrets.get(EFFORT_SETTING).lower() if secrets.has(EFFORT_SETTING) else DEFAULT_EFFORT)
    if name not in MODELS:
        where = "--model" if args.model else f"{MODEL_SETTING} in {args.env_file}"
        raise ValueError(f"unknown model {name!r} ({where}); choose one of: {', '.join(MODELS)}")
    if effort not in EFFORTS:
        raise ValueError(f"unknown effort {effort!r} ({EFFORT_SETTING} in {args.env_file}); "
                         f"choose one of: {', '.join(EFFORTS)}")  # fmt: skip
    return name, effort


def developer_mode(args: argparse.Namespace, setting: str | None) -> bool:
    """--dev, else DEV_SETTING in .env (`setting`), else off. Raises ValueError for a value it does not know."""
    return _switch(args.dev, setting, DEV_SETTING, args.env_file)


def auto_mode(args: argparse.Namespace, setting: str | None) -> bool:
    """--auto, else AUTO_SETTING in .env (`setting`), else off. Raises ValueError for a value it does not know."""
    return _switch(args.auto, setting, AUTO_SETTING, args.env_file)


def _switch(flag: bool, setting: str | None, name: str, env_file: Path) -> bool:
    if flag or setting is None:
        return bool(flag)
    if setting.strip().lower() not in SWITCH_VALUES:
        raise ValueError(f"unknown value {setting!r} for {name} in {env_file}; use 1 or 0")
    return SWITCH_VALUES[setting.strip().lower()]


def _announce_auto(args: argparse.Namespace) -> None:
    """Auto mode that came from .env, not from --auto, is said once at the start, before any plan."""
    if args.auto and not args.auto_flag:
        print(f"Auto mode is on ({AUTO_SETTING} in {args.env_file}): every plan is approved without asking you, "
              "and its record and report say so.")  # fmt: skip


def missing_keys(args: argparse.Namespace) -> list[str]:
    """The keys this command will need that neither .env nor the environment has: the selected model's provider
    key (ask, chat) and the Modal token when the runner is Modal. An invalid choice is left to the usual error."""
    secrets = Secrets.load(args.env_file, names=(*API_KEY_NAMES, *MODAL_TOKEN_NAMES, RUNNER_SETTING, MODEL_SETTING,
                                                 EFFORT_SETTING))  # fmt: skip
    needed: list[str] = []
    if args.command in ("ask", "chat"):
        try:
            needed.append(MODELS[default_model(args, secrets)[0]].provider.key_name)
        except ValueError:
            pass
    runner = args.runner or (secrets.get(RUNNER_SETTING).lower() if secrets.has(RUNNER_SETTING) else DEFAULT_RUNNER)
    if runner == "modal":
        needed += MODAL_TOKEN_NAMES
    return [name for name in needed if not secrets.has(name)]


def offer_key_setup(args: argparse.Namespace, interactive: bool | None = None) -> None:
    """In a terminal, ask for the keys this command lacks and save them to .env. Elsewhere (a pipe, a script),
    do nothing: the command then stops with the usual error naming the missing key."""
    if not (sys.stdin.isatty() and sys.stdout.isatty() if interactive is None else interactive):
        return
    missing = missing_keys(args)
    if not missing:
        return
    from abc_harness.interfaces.terminal.key_setup import ask_for_keys, choose_model

    settings: dict[str, str] = {}
    if args.command in ("ask", "chat") and not args.model:
        secrets = Secrets.load(args.env_file, names=(MODEL_SETTING,))
        if not secrets.has(MODEL_SETTING) and MODELS[DEFAULT_MODEL].provider.key_name in missing:
            # First run: let the researcher pick a model before asking for its provider's key.
            name = choose_model([(n, s.provider.name) for n, s in MODELS.items()], DEFAULT_MODEL)
            if name is None:
                return
            args.model, settings = name, {MODEL_SETTING: name}
            missing = missing_keys(args)
    if missing:
        ask_for_keys(missing, args.env_file, settings=settings)
    elif settings:
        save_env_values(args.env_file, settings)


def _key_lookup(secrets: Secrets) -> Callable[[str], str | None]:
    return lambda name: secrets.get(name) if secrets.has(name) else None


def _confirm_yes(read: Read) -> bool:
    """Enter means yes: the researcher asked for the judgment already."""
    try:
        return read("Judge it? [Y/n]: ").strip().lower() in ("", "y", "yes")
    except (EOFError, KeyboardInterrupt, OSError):
        return False


def _announce(task: Any) -> None:
    print(f"Task {task.task_id} in session folder {task.session.dir} (a folder of its own once a plan is approved)")


def _print_result(result: TaskResult, session: SessionFolder, developer: bool) -> int:
    """Print where the task and its session ended up (docs/project-spec.md, "What each task saves"), after the
    run statistics in developer mode."""
    for line in task_end(result.manifest, result.events, [asdict(r) for r in result.runs], result.folder, developer):
        print(line)
    print(f"Session: {session.dir / SESSION_FILE}")
    return 0 if result.status in ("completed", "rejected", "not_executed") else 1


def main(argv: list[str] | None = None) -> int:
    try:
        parser = build_parser()
    except ValueError as e:  # an ABC_HOME that is not an absolute path
        print(f"error: {e}", file=sys.stderr)
        return 2
    args = parser.parse_args(argv)
    if hasattr(args, "env_file") and args.env_file is None:
        args.env_file = default_env_file()

    if args.command == "image" and args.image_command == "versions":
        return write_image_versions(args.out)

    if args.command == "image":
        images = all_images()
        for name in images if args.only == "all" else [args.only]:
            tag, dockerfile, context = images[name]
            print(f"Built {tag} ({build_image(dockerfile, context, tag)})")
        return check_playground() if args.only == "all" else 0

    if args.command == "clean":
        return clean_runs(args.runs_dir, confirm=lambda: args.yes, dry_run_hint="Run again with --yes to remove them.",
                          task=args.task, session=args.session, tuning=args.tuning)  # fmt: skip

    if args.command == "results":
        from abc_harness.execution import experiment_index
        from abc_harness.execution.results import INDEX_FILE, rebuild

        written = rebuild(args.runs_dir)
        print(f"Wrote {args.runs_dir / INDEX_FILE}" + (f" and added the requests a crash left out of session.md "
                                                        f"in {len(written)} sessions" if written else "") + ".")  # fmt: skip
        if args.runs_dir.is_dir():
            print(f"Rebuilt the experiment index, {experiment_index.rebuild(args.runs_dir)}.")
        return 0

    if args.command == "export":
        try:
            runner = make_runner(args)
            archive = export_task(args.task, runner, args.runs_dir / ".cache" / "export")
        except (ExportError, RunnerError, ValueError) as e:
            print(f"error: {e}", file=sys.stderr)
            return 2
        print(f"Exported: {archive}")
        return 0

    if args.command == "dashboard":
        return _dashboard(args)

    if args.command == "trace":
        from abc_harness.execution import record

        if not record.is_task_folder(args.task_dir):
            print(f"error: {args.task_dir} is not a task folder; pass runs/<session folder>/<task folder>",
                  file=sys.stderr)
            return 2
        print(json.dumps(summarize_events(record.task_events(args.task_dir)), indent=2, ensure_ascii=False))
        return 0

    if args.command in ("ask", "chat", "tune"):
        from abc_harness.agent.loop import run_agent_task
        from abc_harness.literature import HttpFetcher, Literature

        if args.command != "tune":  # tuning runs unattended with a fixed model
            offer_key_setup(args)

        secrets = Secrets.load(args.env_file, names=(*API_KEY_NAMES, S2_KEY, MODEL_SETTING, EFFORT_SETTING,
                                                     DEV_SETTING, AUTO_SETTING))  # fmt: skip

        key = _key_lookup(secrets)
        try:
            if args.command != "tune":
                args.dev = developer_mode(args, key(DEV_SETTING))
                args.auto_flag, args.auto = args.auto, auto_mode(args, key(AUTO_SETTING))
            name, effort = default_model(args, secrets)
            model = make_model(name, effort, key)
            runner = make_runner(args)
        except (ModelUnavailable, RunnerError, ValueError) as e:
            print(f"error: {e}", file=sys.stderr)
            return 2
        literature = Literature(HttpFetcher(), secrets.get(S2_KEY) if secrets.has(S2_KEY) else None)
        if args.command != "tune":
            _announce_auto(args)
        if args.command == "chat":
            return _chat(args, model, literature, secrets.redact, key, runner)
        if args.command == "tune":
            return _tune(args, model, literature, secrets.redact, key, runner)
        try:
            available = load_skills(args.skills_dir)
        except SkillError as e:
            print(f"error: {e}", file=sys.stderr)
            return 2
        pinned = [skill_name(name) for name in args.skill]
        unknown = [name for name in pinned if name not in available]
        if unknown:
            print(f"error: no skill named {', '.join(unknown)} in {args.skills_dir}/", file=sys.stderr)
            return 2
        session = SessionFolder(args.runs_dir, keep_replies=args.keep_replies, kind=ASK)
        result = run_agent_task(
            args.question,
            model,
            runner,
            prompt_answer,
            AutoApprove(AUTO_MODE, show=print) if args.auto else lambda plan: prompt_decision(plan, allow_revise=True),
            runs_root=args.runs_dir,
            session=session,
            budget=Budget(time_limit_seconds=args.time_limit_seconds, llm_call_limit=args.llm_call_limit,
                                 cloud_limit_usd=args.cloud_limit_usd),
            redact=secrets.redact,
            literature=literature,
            on_start=_announce if args.dev else None,
            library_dir=args.library,
            skills_dir=args.skills_dir,
            pinned_skills=pinned,
            on_event=None if args.quiet else Console(),
        )
        session.close()
        if args.quiet and result.summary:  # otherwise the live output showed it already
            print("\n" + result.summary.strip())
        result.folder = session.entries[-1].folder
        result.trace_path = session.dir / "trace.jsonl"
        return _print_result(result, session, args.dev)

    offer_key_setup(args)
    try:
        args.dev = developer_mode(args, _key_lookup(Secrets.load(args.env_file, names=(DEV_SETTING,)))(DEV_SETTING))
        plan = load_plan(args.plan)
        if plan.legacy:
            raise PlanError(f"{args.plan} is from before metric scripts and cannot run again")
        metrics = args.metrics or EXAMPLE_METRICS / f"{plan.simulator}.py"
        metrics.read_bytes()
        runner = make_runner(args)
    except (PlanError, SimulatorError, OSError, RunnerError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    session = SessionFolder(args.runs_dir, kind=RUN)
    result = run_task(
        args.plan,
        runner,
        prompt_decision,
        metric_script=metrics,
        runs_root=args.runs_dir,
        budget=Budget(time_limit_seconds=args.time_limit_seconds, cloud_limit_usd=args.cloud_limit_usd),
        on_start=lambda folder: print(f"Session folder: {folder}"),
        on_event=None if args.quiet else Console(),
        session=session,
    )
    session.close()
    result.folder = session.entries[-1].folder
    result.trace_path = session.dir / "trace.jsonl"
    return _print_result(result, session, args.dev)

