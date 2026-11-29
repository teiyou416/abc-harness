"""Copies of each executed task's answer, report, results, and figures in `results/`, named so a person can find them.

`runs/<task_id>/` stays the record and the evidence; `results/` is a convenience copy beside it
(`runs_root.parent / "results"`). Each task that executed a plan gets one folder named by date, plan title,
and the end of its task ID, holding what the researcher reads: the answer, report, results, figures, and in
`code/` the metric script that computed the values and any edits the agent made to the simulator, as a diff.
`results/README.md` lists them all, newest first, with the source directory of each. Copying is safe because a finished task's files no longer change; a judgment added later only
changes the index, which `write_index` rebuilds.
"""

from __future__ import annotations

import json
import re
import shutil
from pathlib import Path
from typing import Any

COPIED_FILES = ("answer.md", "report.md", "results.json", "validation.json")
FIGURE_SUFFIXES = (".png", ".svg", ".py")
TASK_FILE = "task.json"
SLUG_CHARS = 60


def results_root(runs_root: Path) -> Path:
    return runs_root.parent / "results"


def folder_name(task_id: str, title: str) -> str:
    """'2026-11-24-selfish-mining-vs-honest-mining-02d0fb' from the task ID and the plan title."""
    day = f"{task_id[0:4]}-{task_id[4:6]}-{task_id[6:8]}"
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:SLUG_CHARS].rstrip("-") or "task"
    return f"{day}-{slug}-{task_id.rsplit('-', 1)[-1]}"


def publish(task_dir: Path, root: Path, index: bool = True) -> Path | None:
    """Copy a task that executed a plan into `root` and, with `index`, rebuild the index. Returns the folder,
    or None for a task with no executed plan (a chat reply, a rejected plan), which has no results to show."""
    plan = _read_json(task_dir / "plan.json")
    manifest = _read_json(task_dir / "manifest.json")
    if plan is None or manifest is None:
        return None
    task_id = task_dir.name
    out = root / folder_name(task_id, str(plan.get("title") or ""))
    if out.exists():
        shutil.rmtree(out)
    (out / "figures").mkdir(parents=True)
    for name in COPIED_FILES:
        if (task_dir / name).is_file():
            shutil.copy2(task_dir / name, out / name)
    for figure in sorted((task_dir / "figures").glob("*")) if (task_dir / "figures").is_dir() else []:
        if figure.suffix in FIGURE_SUFFIXES:
            shutil.copy2(figure, out / "figures" / figure.name)
    if not any((out / "figures").iterdir()):
        (out / "figures").rmdir()
    _copy_code(task_dir, out / "code")
    info = {"task_id": task_id, "source": str(task_dir.resolve()), "title": plan.get("title", ""),
            "question": manifest.get("question") or plan.get("question", ""), "status": manifest.get("status", "")}  # fmt: skip
    (out / TASK_FILE).write_text(json.dumps(info, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    if index:
        write_index(root)
    return out


def _copy_code(task_dir: Path, code: Path) -> None:
    """The metric scripts the results name (usually one) and the agent's edits to the simulator: one diff per
    source snapshot that ran, or the edit diffs of an older task."""
    scripts = {r.get("metric_script") for r in _read_json(task_dir / "results.json") or [] if r.get("metric_script")}
    edits = (sorted((task_dir / "changes").glob("code-*.diff")) or sorted((task_dir / "changes").glob("edits-*.diff"))
             or [task_dir / "changes" / "edits.diff"])  # fmt: skip
    files = [task_dir / s for s in sorted(scripts)] + edits
    for f in (f for f in files if f.is_file()):
        code.mkdir(exist_ok=True)
        shutil.copy2(f, code / f.name)


def publish_all(runs_root: Path) -> list[Path]:
    """Rebuild `results/` from every task under `runs_root` that executed a plan, the older ones included."""
    root = results_root(runs_root)
    tasks = sorted(d for d in runs_root.iterdir() if d.is_dir() and (d / "plan.json").exists()) if runs_root.is_dir() else []
    folders = [out for d in tasks if (out := publish(d, root, index=False)) is not None]
    if folders:
        write_index(root)  # once, after every copy
    return folders


def folder_of(task_dir: Path) -> Path | None:
    """The task's folder in `results/`, if it was copied there."""
    plan = _read_json(task_dir / "plan.json")
    out = results_root(task_dir.parent) / folder_name(task_dir.name, str((plan or {}).get("title") or ""))
    return out if plan is not None and (out / TASK_FILE).is_file() else None


def write_index(root: Path) -> None:
    """`README.md`: one row per folder, newest first, with the judge's latest score read from the source."""
    rows = []
    folders = [(p, _read_json(p / TASK_FILE) or {}) for p in root.iterdir() if (p / TASK_FILE).exists()]
    for folder, info in sorted(folders, key=lambda item: str(item[1].get("task_id", "")), reverse=True):
        figures = len(list((folder / "figures").glob("*.png"))) if (folder / "figures").is_dir() else 0
        rows.append(f"| [{folder.name}]({folder.name}/answer.md) | {_cell(info.get('question', ''))} | "
                    f"{info.get('status', '')} | {_score(Path(info.get('source', '')))} | {figures} | "
                    f"`{info.get('source', '')}`{_deleted(info.get('source', ''))} |")  # fmt: skip
    lines = [
        "# Results",
        "",
        "Copies of each executed task's answer, report, results, and figures. The evidence (raw output, plans,",
        "approvals, trace) stays in the source directory; links in a copied report.md to raw output point there.",
        "A source marked deleted was removed with `abc-harness clean --task`; its copy here has no evidence left.",
        "Rebuild this folder with `abc-harness results`.",
        "",
        "| Folder | Question | Status | Judge | Figures | Source |",
        "|---|---|---|---|---|---|",
        *rows,
    ]
    (root / "README.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def _deleted(source: str) -> str:
    """A note for a task the researcher deleted: its evidence is gone, and only this copy is left."""
    return "" if not source or Path(source).exists() else " (deleted: no evidence left)"


def _score(task_dir: Path) -> str:
    path = task_dir / "judge.jsonl"
    if not path.is_file():
        return "-"
    lines = [line for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    record = json.loads(lines[-1]) if lines else {}
    return f"{record['score']}/10" if record.get("status") == "scored" else "-"


def _cell(text: str, limit: int = 120) -> str:
    text = " ".join(str(text).split()).replace("|", "\\|")
    return text if len(text) <= limit else text[: limit - 1] + "…"


def _read_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
