"""Figures the agent draws from this task's results (the make_figure tool).

The agent writes a matplotlib script; the harness runs it in the analysis environment of the run image
with the task's results read-only at /data and only an output folder
writable, so the script can neither read anything else nor reach the network.
The script gets results.json (every run), plan.json (the plan run last) and
validation.json, written for it from the task's record. The script, its PNG and
SVG, and its output are kept side by side in the task folder's `figures/`, and
`figures/index.json` lists each figure with its caption, so the report can show
every figure next to the code that drew it.

A script can still type a number instead of reading it, which the harness
cannot prevent; keeping the script beside the figure makes that visible.
"""

from __future__ import annotations

import json
import os
import re
import shutil
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING, Any

from abc_harness.execution.limits import LimitReached
from abc_harness.execution.runner import RunnerError
from abc_harness.literature.figures import image_size, media_type

if TYPE_CHECKING:
    from abc_harness.execution.task import Task

PLOT_TIMEOUT_SECONDS = 120
FIGURES_DIR = "figures"
INDEX_FILE = "figures/index.json"
NAME = re.compile(r"^[a-z0-9][a-z0-9-]{0,47}$")
MAX_PNG_BYTES = 5_000_000
MAX_PNG_EDGE = 4000
RAW_DIR = "raw"  # sent only on request: a large task's raw output is hundreds of MB to upload per figure


class FigureError(Exception):
    """The figure could not be drawn; the message, with the script's output, goes back to the agent."""


@dataclass
class DrawnFigure:
    name: str
    png: str  # paths relative to the task folder
    svg: str | None
    script: str
    png_bytes: bytes
    output: str


def load_index(folder: Path) -> dict[str, dict[str, Any]]:
    path = folder / INDEX_FILE
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def draw(task: Task, name: str, script: str, caption: str, raw_runs: list[str] | None = None) -> DrawnFigure:
    """Run one figure script in the analysis environment of the executed plan's run image and keep its output. Raises FigureError or LimitReached.

    The script gets results.json, plan.json, and validation.json. `raw_runs` adds raw output under /data/raw/:
    ["all"] for every run, or the run IDs named; without it no raw output is sent."""
    if not NAME.match(name):
        raise FigureError("name must be 1 to 48 lowercase letters, digits, or hyphens, e.g. 'revenue-vs-alpha'")
    if task.executed is None:
        raise FigureError("no plan has run yet; draw figures of results after run_plan")
    try:
        image_id = task.simulator_image(task.executed.simulator)
    except RunnerError as e:
        raise FigureError(str(e)) from e
    task.record_image(task.executed.simulator, image_id)
    task.check_cloud()
    task.write_results()
    assert task.folder is not None and task.record is not None
    root = task.folder
    folder = root / FIGURES_DIR
    folder.mkdir(exist_ok=True)
    script_path = folder / f"{name}.py"
    script_path.write_text(script, encoding="utf-8")
    staging = folder / f".out-{name}"
    shutil.rmtree(staging, ignore_errors=True)
    staging.mkdir()
    data = _data_files(task, task.temp / f"figure-{name}")
    raw_copy = task.temp / f"raw-{name}"
    shutil.rmtree(raw_copy, ignore_errors=True)
    if raw_runs:
        data.append(_raw_selection(task.record / RAW_DIR, raw_runs, raw_copy))

    task.figure_calls += 1
    timeout = min(PLOT_TIMEOUT_SECONDS, task.budget.remaining_seconds)
    task.started_containers = True
    task.trace.event("figure_started", name=name, call=task.figure_calls, timeout_seconds=timeout)
    try:
        outcome = task.runner.plot(image_id, task.task_id, f"figure-{task.figure_calls}", data, script_path, staging,
                                   timeout)  # fmt: skip
    finally:
        shutil.rmtree(raw_copy, ignore_errors=True)
    output = outcome.output[-4000:]
    (folder / f"{name}.log").write_text(outcome.output, encoding="utf-8")
    try:
        if outcome.timed_out:
            if timeout < PLOT_TIMEOUT_SECONDS:
                raise LimitReached("time", f"active runtime ran out while drawing figure {name}")
            raise FigureError(f"the script did not finish within {PLOT_TIMEOUT_SECONDS}s")
        if outcome.exit_code != 0:
            raise FigureError(f"the script failed with exit code {outcome.exit_code}:\n{output}")
        png = (staging / "figure.png").read_bytes() if (staging / "figure.png").is_file() else b""
        if media_type(png) != "image/png":
            raise FigureError("the script wrote no /out/figure.png; end it with abcplot.save(fig)")
        size = image_size(png) or (0, 0)
        if len(png) > MAX_PNG_BYTES or max(size) > MAX_PNG_EDGE:
            raise FigureError(f"figure.png is too large ({size[0]}x{size[1]} px, {len(png)} bytes); "
                              f"keep it under {MAX_PNG_EDGE} px a side")  # fmt: skip
    except FigureError as e:
        task.trace.event("figure_finished", name=name, ok=False, exit_code=outcome.exit_code,
                         timed_out=outcome.timed_out, duration_seconds=round(outcome.duration_seconds, 3),
                         error=str(e)[:2000])  # fmt: skip
        shutil.rmtree(staging, ignore_errors=True)
        raise
    shutil.move(staging / "figure.png", folder / f"{name}.png")
    svg = None
    if (staging / "figure.svg").is_file():
        shutil.move(staging / "figure.svg", folder / f"{name}.svg")
        svg = f"{FIGURES_DIR}/{name}.svg"
    shutil.rmtree(staging, ignore_errors=True)

    index = load_index(root)
    index[name] = {"caption": caption, "png": f"{FIGURES_DIR}/{name}.png", "svg": svg,
                   "script": f"{FIGURES_DIR}/{name}.py", "log": f"{FIGURES_DIR}/{name}.log",
                   "plot_image_id": image_id, "drawn_at": datetime.now().astimezone().isoformat(timespec="seconds"),
                   "data": [p.name for p in data], "raw_runs": raw_runs or []}  # fmt: skip
    (root / INDEX_FILE).write_text(json.dumps(index, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    task.manifest["plot_image_id"] = image_id
    task.trace.event("figure_finished", name=name, ok=True, exit_code=0, png=f"{FIGURES_DIR}/{name}.png",
                     duration_seconds=round(outcome.duration_seconds, 3))  # fmt: skip
    return DrawnFigure(name, f"{FIGURES_DIR}/{name}.png", svg, f"{FIGURES_DIR}/{name}.py", png, output)


def _data_files(task: Task, folder: Path) -> list[Path]:
    """results.json, plan.json and validation.json as the analysis environment's abcplot reads them."""
    from dataclasses import asdict

    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)
    files = {"results.json": [asdict(r) for r in task.records]}
    if task.executed is not None:
        files["plan.json"] = task.executed.data
    if task.validation is not None:
        files["validation.json"] = task.validation
    for file_name, data in files.items():
        (folder / file_name).write_text(json.dumps(data, indent=2, ensure_ascii=False, default=str) + "\n",
                                        encoding="utf-8")  # fmt: skip
    return [folder / file_name for file_name in files]


def _raw_selection(raw: Path, runs: list[str], copy: Path) -> Path:
    """The raw output to send: the whole folder for ["all"], else a folder of hard links to the named runs."""
    if not raw.is_dir():
        raise FigureError("this task has no raw output yet")
    if runs == ["all"]:
        return raw
    unknown = [r for r in runs if not (raw / r).is_dir()]
    if unknown:
        known = ", ".join(sorted(p.name for p in raw.iterdir() if p.is_dir())[:20])
        raise FigureError(f"no raw output for {', '.join(unknown)}; runs with raw output include: {known}")
    target = copy / RAW_DIR
    for run in runs:
        shutil.copytree(raw / run, target / run, copy_function=_link_or_copy)
    return target


def _link_or_copy(src: str, dst: str) -> None:
    try:
        os.link(src, dst)
    except OSError:
        shutil.copy2(src, dst)
