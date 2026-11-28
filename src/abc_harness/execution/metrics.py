"""Metric scripts: the agent computes a plan's metrics from each run's raw output.

The agent writes `/work/analysis/metrics.py` in its playground, which copies it back to the task workspace. At
each `run_plan` the harness runs it once per completed simulation run in the analysis environment of the
simulator's run image, as `nobody`, with the run's raw output and `params.json` read-only at /data and only /out
writable; the script writes /out/metrics.json. Each version of the script
that computed a value is kept as `analysis/metrics-<sha256 prefix>.py` in the artifact directory, and every
run record names the one that computed its metrics, so rerunning that script on the saved raw output
reproduces the value. Example scripts for SimBlock and BlockSim are in `examples/metrics/`.

A plan that edits code carries a validation check script in the plan itself, so approval covers it. The
harness runs it the same way once the check's runs are measured, with each run's raw output folder at
/data/<run id>/ and every run's metrics in /data/metrics.json; exit code 0 passes. It is kept as
`analysis/validation-<sha256 prefix>.py`.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
import tempfile
from pathlib import Path
from typing import TYPE_CHECKING, Any

from abc_harness.execution import workspace
from abc_harness.execution.runner import RunnerError

if TYPE_CHECKING:
    from abc_harness.execution.task import Task

SCRIPT = "analysis/metrics.py"  # what the agent names the current script; /work/analysis/metrics.py in the playground
METRIC_TIMEOUT_SECONDS = 120
CHECK_TIMEOUT_SECONDS = 300
PARAMS_FILE = "params.json"  # written into each run's raw output folder for the script


class MetricError(Exception):
    """The script could not compute the run's metrics; the message goes into the run record."""


class NoMetricScript(Exception):
    """The agent has not written analysis/metrics.py yet."""


def snapshot(task: Task, path: str = SCRIPT) -> str:
    """Keep the current script as analysis/metrics-<sha>.py; return that path relative to the artifact directory."""
    if path != SCRIPT:
        if re.fullmatch(r"analysis/metrics-[0-9a-f]{12}\.py", path) and (task.artifact_dir / path).is_file():
            return path
        raise NoMetricScript("choose analysis/metrics.py or a saved metric script from this task")
    source = task.workspace.root / workspace.SCRIPT
    if not source.is_file():
        raise NoMetricScript("write /work/analysis/metrics.py in the playground first: it reads one run's raw output "
                             "from /data and writes /out/metrics.json; start from the example for your simulator in "
                             "/work/analysis/examples/")  # fmt: skip
    return keep(task, "metrics", source.read_bytes())


def keep(task: Task, kind: str, data: bytes) -> str:
    """Keep a script as analysis/<kind>-<sha>.py in the artifact directory; return that relative path."""
    rel = f"analysis/{kind}-{hashlib.sha256(data).hexdigest()[:12]}.py"
    dest = task.artifact_dir / rel
    if not dest.exists():
        dest.parent.mkdir(exist_ok=True)
        dest.write_bytes(data)
    return rel


def analysis_image(task: Task, simulator: str) -> str:
    """The simulator's run image, whose analysis environment runs metric, validation and figure scripts."""
    try:
        image_id = task.simulator_image(simulator)
    except RunnerError as e:
        raise MetricError(str(e)) from e
    task.record_image(simulator, image_id)
    return image_id


def check(task: Task, simulator: str, source: str, runs: dict[str, tuple[Path, dict[str, float]]]) -> tuple[bool, str, str]:
    """Run a validation check script on its runs (run id -> raw output folder and metrics). Returns whether it
    passed, the end of its output, and the kept script's path. Raises MetricError, or LimitReached."""
    script = keep(task, "validation", source.encode("utf-8"))
    image_id = analysis_image(task, simulator)
    timeout = min(CHECK_TIMEOUT_SECONDS, task.budget.remaining_seconds)
    with tempfile.TemporaryDirectory(prefix="abc-check-") as tmp:
        metrics = Path(tmp) / "metrics.json"
        metrics.write_text(json.dumps({rid: values for rid, (_, values) in runs.items()}, indent=2), encoding="utf-8")
        out = Path(tmp) / "out"
        out.mkdir()
        data = [folder for folder, _ in runs.values()] + [metrics]
        name = f"check-{Path(script).stem.removeprefix('validation-')[:8]}"
        outcome = task.runner.plot(image_id, task.task_id, name, data, task.artifact_dir / script, out, timeout)
    if outcome.timed_out:
        return False, f"the check script did not finish within {timeout:.0f}s", script
    return outcome.exit_code == 0, outcome.output[-1500:].strip(), script


def compute(task: Task, simulator: str, script: str, raw_dir: Path, metrics: list[str], name: str) -> dict[str, float]:
    """Run the kept script `script` on one run's raw output and return the plan's metrics. Raises MetricError,
    or LimitReached through the task's budget."""
    image_id = analysis_image(task, simulator)
    timeout = min(METRIC_TIMEOUT_SECONDS, task.budget.remaining_seconds)
    data = sorted(p for p in raw_dir.iterdir() if p.is_file())
    with tempfile.TemporaryDirectory(prefix="abc-metrics-") as out:
        outcome = task.runner.plot(image_id, task.task_id, name, data, task.artifact_dir / script, Path(out), timeout)
        if outcome.timed_out:
            raise MetricError(f"{SCRIPT} did not finish within {timeout:.0f}s")
        if outcome.exit_code != 0:
            raise MetricError(f"{SCRIPT} failed with exit code {outcome.exit_code}: {outcome.output[-1500:].strip()}")
        result = Path(out) / "metrics.json"
        if not result.is_file():
            raise MetricError(f"{SCRIPT} wrote no /out/metrics.json")
        try:
            values: Any = json.loads(result.read_text(encoding="utf-8"))
        except (ValueError, UnicodeDecodeError) as e:
            raise MetricError(f"/out/metrics.json is not JSON: {e}") from e
    if not isinstance(values, dict):
        raise MetricError("/out/metrics.json must be an object of metric name to number")
    missing = [m for m in metrics if m not in values]
    if missing:
        raise MetricError(f"/out/metrics.json lacks {', '.join(missing)}")
    picked = {}
    for m in metrics:
        v = values[m]
        if v is None:  # the metric does not apply to this run, e.g. a strategy's metric on the original source
            continue
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
            raise MetricError(f"{m} is not a finite number: {v!r}")
        picked[m] = float(v)
    return picked


def write_params(raw_dir: Path, params: dict[str, Any], seed: int) -> None:
    (raw_dir / PARAMS_FILE).write_text(json.dumps({"params": params, "seed": seed}, indent=2) + "\n", encoding="utf-8")
