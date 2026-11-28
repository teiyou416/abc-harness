"""Simulators as data. Each `simulators/<name>.toml` names a simulator's run image, where the image holds its source
and revision, and its capability card; the image's entrypoint `/opt/abc-harness/run` does the rest of a simulation
run: it reads `params.json` in the run directory, writes the parameters and seed into `src/`, runs the simulator,
and leaves the outputs to keep in `out/`. The playground image holds every simulator at the same place, with its
entrypoint at `/opt/abc-harness/<name>/run`. Adding a simulator needs a run image Dockerfile with that entrypoint,
the same lines in the playground Dockerfile, a card, and a TOML file here, and no harness code.
"""

from __future__ import annotations

import importlib.util
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parents[2]
ENTRYPOINT = "/opt/abc-harness/run"  # in every run image
DOCKER_DIR = REPO_ROOT / "docker"  # the build context of every execution image
# The playground image: every simulator, its toolchain, and the analysis environment (docker/playground).
PLAYGROUND_IMAGE = "abc-harness-playground:8a1285a-603361d-py3.11"
PLAYGROUND_DOCKERFILE = DOCKER_DIR / "playground" / "Dockerfile"
PARAMS_FILE = "params.json"  # the run's {"params": {...}, "seed": n}, next to src/
OUTPUT_DIR = "out"  # what the entrypoint leaves to keep as the run's raw output


class SimulatorError(ValueError):
    """Raised for an unknown simulator or a broken simulator definition."""


@dataclass(frozen=True)
class Simulator:
    name: str
    title: str
    commit: str
    image_tag: str
    dockerfile: Path  # built with DOCKER_DIR as its context
    source_path_in_image: str  # the same in the run image and the playground image
    revision_path_in_image: str
    card: Path
    source_extensions: tuple[str, ...]
    rewritten_files: tuple[str, ...]

    def describe(self) -> str:
        """The capability card the agent reads before planning."""
        return f"{self.card.read_text(encoding='utf-8').rstrip()}\n\nRevision: {self.title} {self.commit}\n"

    def check_params(self, params: dict[str, Any]) -> None:
        """Check one run's parameters with the entrypoint's own `check()`, so a plan the run would refuse is
        refused before review. A simulator whose entrypoint has no `check()` is checked only when it runs."""
        path = self.dockerfile.parent / "abc_run.py"
        spec = importlib.util.spec_from_file_location(f"abc_run_{self.name}", path)
        if spec is None or spec.loader is None or not path.is_file():
            return
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)  # stdlib imports and definitions only; main() runs under __main__
        check = getattr(module, "check", None)
        if check is None:
            return
        try:
            check(params)
        except ValueError as e:
            raise SimulatorError(str(e)) from e

    def command(self) -> str:
        """The command that runs one simulation run in the run directory."""
        return ENTRYPOINT


def load(path: Path) -> Simulator:
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    try:
        return Simulator(
            name=data["name"], title=data["title"], commit=data["commit"], image_tag=data["image_tag"],
            dockerfile=REPO_ROOT / data["dockerfile"], source_path_in_image=data["source_path_in_image"],
            revision_path_in_image=data["revision_path_in_image"], card=path.with_name(data["card"]),
            source_extensions=tuple(data["source_extensions"]), rewritten_files=tuple(data["rewritten_files"]),
        )  # fmt: skip
    except KeyError as e:
        raise SimulatorError(f"{path.name} lacks {e}") from e


SIMULATORS: dict[str, Simulator] = {s.name: s for s in (load(p) for p in sorted(HERE.glob("*.toml")))}


def get_simulator(name: str) -> Simulator:
    try:
        return SIMULATORS[name]
    except KeyError:
        raise SimulatorError(f"unknown simulator {name!r}; supported: {', '.join(SIMULATORS)}") from None


__all__ = ["DOCKER_DIR", "ENTRYPOINT", "OUTPUT_DIR", "PARAMS_FILE", "PLAYGROUND_DOCKERFILE", "PLAYGROUND_IMAGE", "SIMULATORS",
           "Simulator", "SimulatorError", "get_simulator"]
