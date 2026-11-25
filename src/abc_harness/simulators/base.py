"""The interface every simulator adapter implements."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Protocol


class SimulatorError(ValueError):
    """Raised for invalid parameters or simulator output."""


class Simulator(Protocol):
    name: str
    image_tag: str
    docker_context: Path
    source_path_in_image: str
    revision_path_in_image: str

    def describe(self) -> str:
        """Return the capability card the agent reads before planning."""
        ...

    def validate_params(self, params: dict[str, Any]) -> None: ...

    def apply_params(self, source_dir: Path, params: dict[str, Any], seed: int) -> list[str]:
        """Edit the run's source copy in place and return the relative paths of changed files."""
        ...

    def command(self) -> str:
        """Return the shell command that builds and runs the simulator inside the run directory."""
        ...

    def raw_outputs(self) -> dict[str, str]:
        """Map a saved raw output name to its path relative to the run directory."""
        ...


def metric_inputs(simulator: Simulator, example: str) -> str:
    """The card's section on what a metric script can read for this simulator."""
    files = ", ".join(f"`{name}`" for name in simulator.raw_outputs())
    return ("## Metric script inputs\n\n"
            f"Each completed run keeps {files}, and `params.json` (the run's parameters and seed); the metric "
            f"script reads them under /data. `{example}` computes the metrics listed above; read it with "
            "`read_file` and copy what you need into `analysis/metrics.py`.\n")
