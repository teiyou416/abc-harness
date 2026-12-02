"""One-off: move tasks saved before session folders into the current layout (docs/project-spec.md, "What each task
saves").

    uv run python scripts/migrate_layout.py [--runs-dir runs] [--reply-sessions] [--yes]

Without --yes it only prints what it would do. Each old `runs/<task_id>/` becomes a task folder
(`report.md`, `figures/`, `record/`) in a session folder: tasks of one chat session share one, built from that
session's `runs/sessions/<id>/session.jsonl`; any other task gets a session of its own. Each old task's
`trace.jsonl` is appended to its session's trace with the task's ID on every event. Working files, paper copies,
playground logs and transcripts are dropped; a snapshot that ran is kept as its changed files when the old
workspace still holds it. Sessions that kept no task become session folders only with --reply-sessions.
Everything old is moved, not deleted, to `runs/.old-layout/` (and `results/` to `runs/.old-layout/results/`), so
the researcher can check the result and delete that folder afterwards.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

from abc_harness.execution import raw_archive
from abc_harness.execution.record import CODE, RECORD, RUNS_DIFF, read_json, write_json
from abc_harness.execution.report import ANSWER_END, ANSWER_START, SUMMARY_HEADING
from abc_harness.execution.results import write_index
from abc_harness.execution.sessions import Entry, slug, write_session_file
from abc_harness.execution.trace import TRACE_FILE
from abc_harness.execution.workspace import save_snapshot
from abc_harness.planning.plan import load_plan

OLD = ".old-layout"
LINKS = re.compile(r"\]\(((?:results\.json|raw/|raw\.tar\.gz|changes/|analysis/|validation\.json|trace\.jsonl|"
                   r"literature\.json|papers/|sandbox/|approvals\.jsonl|plans/|plan\.json)[^)]*)\)")


def is_old_task(path: Path) -> bool:
    return (path / "manifest.json").is_file() and not (path / RECORD).exists()


def migrate_task(old: Path, new: Path, trace: Path | None) -> None:
    """Write `old` (a task directory in the old layout) as the task folder `new`; append its trace to `trace`."""
    record = new / RECORD
    (record / "plans").mkdir(parents=True)
    manifest: dict[str, Any] = read_json(old / "manifest.json") or {}
    manifest.setdefault("task_id", old.name)
    plan = read_json(old / "plan.json")
    if plan and not manifest.get("plan_version"):
        manifest["plan_version"] = load_plan(old / "plan.json").version
    if not manifest.get("executed_plans") and plan:
        manifest["executed_plans"] = [manifest["plan_version"]]
    for name, image in (manifest.get("images") or {}).items():
        versions = image.get("versions")
        if isinstance(versions, str) and (old / versions).is_file():
            image["versions"] = (old / versions).read_text(encoding="utf-8")
    write_json(record / "manifest.json", manifest)

    for path in sorted((old / "plans").glob("*.json")) if (old / "plans").is_dir() else []:
        shutil.copy2(path, record / "plans" / path.name)
    if plan and manifest.get("plan_version"):
        target = record / "plans" / f"{manifest['plan_version'][:12]}.json"
        if not target.exists():
            shutil.copy2(old / "plan.json", target)
    if (old / "plan.toml").is_file():
        shutil.copy2(old / "plan.toml", record / "plans" / "plan.toml")
    for name in ("approvals.jsonl", "literature.json", "judge.jsonl"):
        if (old / name).is_file():
            shutil.copy2(old / name, record / name)

    code = record / CODE
    for path in sorted((old / "analysis").glob("*.py")) if (old / "analysis").is_dir() else []:
        code.mkdir(exist_ok=True)
        shutil.copy2(path, code / path.name)
    run_diffs = []
    for path in sorted((old / "changes").glob("*.diff")) if (old / "changes").is_dir() else []:
        code.mkdir(exist_ok=True)
        if path.name.startswith("code-"):
            shutil.copy2(path, code / f"snapshot-{path.name.removeprefix('code-')}")
        elif path.name.startswith("edits"):
            shutil.copy2(path, code / path.name)
        else:
            run_diffs.append(f"### {path.stem}\n{path.read_text(encoding='utf-8')}\n")
    if run_diffs:
        (record / RUNS_DIFF).write_text("".join(run_diffs), encoding="utf-8")
    sha, simulator = manifest.get("source_snapshot"), manifest.get("simulator")
    snapshot, original = old / "workspace" / "snapshots" / str(sha), old / "workspace" / "original" / str(simulator)
    if sha and snapshot.is_dir() and original.is_dir():
        files = manifest.get("edited_files") or []
        save_snapshot(original, snapshot, files, code / f"snapshot-{sha[:12]}.tar.gz")

    runs = read_json(old / "results.json") or []
    for run in runs if isinstance(runs, list) else []:
        if run.get("diff_file"):
            run["diff_file"] = RUNS_DIFF
        if str(run.get("metric_script") or "").startswith("analysis/"):
            run["metric_script"] = "code/" + run["metric_script"].removeprefix("analysis/")
    validation = read_json(old / "validation.json")
    if validation and str(validation.get("check_script") or "").startswith("analysis/"):
        validation["check_script"] = "code/" + validation["check_script"].removeprefix("analysis/")
    if validation and str(validation.get("metric_script") or "").startswith("analysis/"):
        validation["metric_script"] = "code/" + validation["metric_script"].removeprefix("analysis/")
    write_json(record / "results.json", {"runs": runs if isinstance(runs, list) else [],
                                         "validations": [validation] if validation else []})

    if (old / raw_archive.ARCHIVE).is_file():
        shutil.copy2(old / raw_archive.ARCHIVE, record / raw_archive.ARCHIVE)
    elif (old / raw_archive.RAW_DIR).is_dir():
        shutil.copytree(old / raw_archive.RAW_DIR, record / raw_archive.RAW_DIR)
        raw_archive.pack(record)
    if (old / "figures").is_dir():
        shutil.copytree(old / "figures", new / "figures")

    report = (old / "report.md").read_text(encoding="utf-8") if (old / "report.md").is_file() else ""
    answer = (old / "answer.md").read_text(encoding="utf-8").strip() if (old / "answer.md").is_file() else ""
    (new / "report.md").write_text(_new_report(report, answer), encoding="utf-8")

    if trace is not None and (old / TRACE_FILE).is_file():
        task_id = manifest["task_id"]
        with trace.open("a", encoding="utf-8") as out:
            for line in (old / TRACE_FILE).read_text(encoding="utf-8").splitlines():
                if line.strip():
                    event = json.loads(line)
                    event.pop("task_id", None)
                    out.write(json.dumps({"ts": event.pop("ts", ""), "event": event.pop("event", ""),
                                          "task_id": task_id, **event}, ensure_ascii=False) + "\n")


def _new_report(report: str, answer: str) -> str:
    """The old report with the answer marked and links into the record."""
    if answer and SUMMARY_HEADING in report and answer in report and ANSWER_START not in report:
        report = report.replace(answer, f"{ANSWER_START}\n{answer}\n{ANSWER_END}", 1)

    def link(match: re.Match[str]) -> str:
        target = match.group(1)
        if target.startswith(("papers/", "sandbox/", "plan.json")):
            return f"]({RECORD}/literature.json)" if target.startswith("papers/") else f"]({RECORD}/plans/)"
        if target.startswith("trace.jsonl"):
            return "](../trace.jsonl)"
        if target.startswith("validation.json"):
            return f"]({RECORD}/results.json)"
        if target.startswith("analysis/"):
            return f"]({RECORD}/code/{target.removeprefix('analysis/')})"
        if target.startswith("changes/code-"):
            return f"]({RECORD}/code/snapshot-{target.removeprefix('changes/code-')})"
        if target.startswith("changes/"):
            return f"]({RECORD}/{RUNS_DIFF})"
        return f"]({RECORD}/{target})"

    return LINKS.sub(link, report)


@dataclass
class Session:
    session_id: str
    started: datetime
    lines: list[dict[str, Any]] = field(default_factory=list)  # session.jsonl
    tasks: list[Path] = field(default_factory=list)  # old kept task directories, in order


def _time(stamp: str) -> datetime:
    return datetime.strptime(stamp[:15], "%Y%m%d-%H%M%S")


def plan(runs: Path, reply_sessions: bool) -> list[Session]:
    old_tasks = sorted(p for p in runs.iterdir() if p.is_dir() and is_old_task(p))
    sessions: dict[str, Session] = {}
    for folder in sorted(p for p in (runs / "sessions").iterdir() if p.is_dir()) if (runs / "sessions").is_dir() else []:
        log = folder / "session.jsonl"
        lines = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines() if line.strip()] if log.is_file() else []
        sessions[folder.name] = Session(folder.name, _time(folder.name), lines)
    out: list[Session] = []
    for task in old_tasks:
        session_id = (read_json(task / "manifest.json") or {}).get("session_id")
        if session_id and session_id in sessions:
            sessions[session_id].tasks.append(task)
        else:
            out.append(Session(task.name, _time(task.name), [], [task]))
    out += [s for s in sessions.values() if s.tasks or (reply_sessions and s.lines)]
    return sorted(out, key=lambda s: s.started)


def write_session(runs: Path, session: Session) -> Path:
    titles = [str((read_json(t / "plan.json") or {}).get("title") or "") for t in session.tasks]
    title = next((t for t in titles if t), "") or " ".join(
        re.findall(r"[A-Za-z0-9]+", session.lines[0]["question"])[:6] if session.lines else [])
    folder = runs / f"{session.started:%Y-%m-%d-%H%M}-{slug(title, 'chat')}"
    base, n = folder, 2
    while folder.exists():
        folder = base.with_name(f"{base.name}-{n}")
        n += 1
    folder.mkdir()
    trace = folder / TRACE_FILE
    trace.touch()
    placed: dict[str, Path] = {}
    for number, (task, title) in enumerate(zip(session.tasks, titles, strict=True), start=1):
        new = folder / f"{number:02d}-{slug(title)}"
        migrate_task(task, new, trace)
        placed[task.name] = new
    entries = []
    if session.lines:
        for line in session.lines:
            entries.append(Entry(line.get("task_id", ""), line.get("question", ""), line.get("answer"),
                                 line.get("status", ""), line.get("stop_reason", ""), placed.get(line.get("task_id", "")),
                                 line.get("model") or "", str(line.get("ts", ""))[11:16]))  # fmt: skip
    else:
        for task in session.tasks:
            manifest = read_json(task / "manifest.json") or {}
            answer = (task / "answer.md").read_text(encoding="utf-8").strip() if (task / "answer.md").is_file() else None
            question = manifest.get("question") or (read_json(task / "plan.json") or {}).get("question", "")
            entries.append(Entry(task.name, question, answer, manifest.get("status", ""),
                                 manifest.get("stop_reason", ""), placed[task.name], manifest.get("model") or ""))  # fmt: skip
    write_session_file(folder, entries, session.started, None,
                       note="Moved from the earlier layout: tasks that were not kept have their answer here only.")
    return folder


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--runs-dir", type=Path, default=Path("runs"))
    parser.add_argument("--reply-sessions", action="store_true", help="also keep sessions that kept no task")
    parser.add_argument("--yes", action="store_true", help="do it; without it, only list")
    args = parser.parse_args(argv)
    runs: Path = args.runs_dir
    sessions = plan(runs, args.reply_sessions)
    for s in sessions:
        print(f"{s.started:%Y-%m-%d %H:%M}  {len(s.tasks)} tasks, {len(s.lines)} requests  ({s.session_id})")
    print(f"{len(sessions)} session folders.")
    if not args.yes:
        print("Nothing changed; run again with --yes.")
        return 0
    old = runs / OLD
    old.mkdir(exist_ok=True)
    for s in sessions:
        print(f"wrote {write_session(runs, s)}")
    for path in [p for p in runs.iterdir() if p.is_dir() and is_old_task(p)] + [runs / "sessions"]:
        if path.exists():
            shutil.move(str(path), str(old / path.name))
    results = runs.parent / "results"
    if results.is_dir():
        shutil.move(str(results), str(old / "results"))
    write_index(runs)
    print(f"Done. The old layout is in {old}; delete it once the new folders look right.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
