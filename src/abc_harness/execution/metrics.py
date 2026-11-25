"""Metric scripts: the agent computes a plan's metrics from each run's raw output.

The agent writes `analysis/metrics.py` in the task workspace after approval. The harness runs it once per
completed simulation run in the plot image, as `nobody`, with the run's raw output and `params.json`
read-only at /data and only /out writable; the script writes /out/metrics.json. Each version of the script
that computed a value is kept as `analysis/metrics-<sha256 prefix>.py` in the artifact directory, and every
run record names the one that computed its metrics, so rerunning that script on the saved raw output
reproduces the value. Example scripts for SimBlock and BlockSim are in `examples/metrics/`.
"""

from __future__ import annotations

import hashlib
import json
import math
import tempfile
from pathlib import Path
from typing import TYPE_CHECKING, Any

from abc_harness.execution.figures import PLOT_IMAGE
from abc_harness.execution.runner import RunnerError

if TYPE_CHECKING:
    from abc_harness.execution.task import Task

SCRIPT = "analysis/metrics.py"  # the agent's path, under the task workspace
METRIC_TIMEOUT_SECONDS = 120
PARAMS_FILE = "params.json"  # written into each run's raw output folder for the script


class MetricError(Exception):
    """The script could not compute the run's metrics; the message goes into the run record."""


class NoMetricScript(Exception):
    """The agent has not written analysis/metrics.py yet."""


def snapshot(task: Task) -> str:
    """Keep the current script as analysis/metrics-<sha>.py; return that path relative to the artifact directory."""
    source = task.workspace.root / SCRIPT
    if not source.is_file():
        raise NoMetricScript(f"write {SCRIPT} first: it reads one run's raw output from /data and writes "
                             "/out/metrics.json; see examples/metrics/ for SimBlock and BlockSim")  # fmt: skip
    data = source.read_bytes()
    rel = f"analysis/metrics-{hashlib.sha256(data).hexdigest()[:12]}.py"
    dest = task.artifact_dir / rel
    if not dest.exists():
        dest.parent.mkdir(exist_ok=True)
        dest.write_bytes(data)
    return rel


def compute(task: Task, script: str, raw_dir: Path, metrics: list[str], name: str) -> dict[str, float]:
    """Run the kept script `script` on one run's raw output and return the plan's metrics. Raises MetricError,
    or LimitReached through the task's budget."""
    try:
        image_id = task.runner.image_info(PLOT_IMAGE)["image_id"]
    except RunnerError as e:
        raise MetricError(f"the plot image {PLOT_IMAGE} is missing; run `abc-harness image build`") from e
    task.record_image("plot", image_id)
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
