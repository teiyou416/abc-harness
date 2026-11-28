"""FakeRunner replaces DockerRunner in tests that must not need Docker.

It copies fixture source instead of exporting it from an image, and instead of
starting a container it writes fixture output (or fails, or times out) and
advances an optional fake clock by a fixed number of seconds. Each image tag
points to a fake image ID; `rebuild` points the tag at a new ID, as
`abc-harness image build` would. The tag behind an ID selects the fixture set:
a tag containing "blocksim" gets BlockSim files.

`playground` runs the agent's command with this machine's shell, on a temporary copy of the host copy in which
/work stands for that copy, and returns the same copy-back the Docker runner would; `playground_handler` replaces
the shell. `convert_pdf` stands in for the PDF parser image: it copies a trimmed, recorded
MinerU output (tests/fixtures/pdf/) whatever the PDF says. `plot` stands in for
the analysis environment of a run image. For a figure (its data includes results.json) it records the
script and the data and writes a fixed PNG and SVG instead of running
matplotlib. For a metric script it runs the script with this Python, its
`/data` and `/out` pointed at temporary folders, as the plot image would.
"""

from __future__ import annotations

import functools
import hashlib
import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
import types
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from abc_harness.execution.playground import CopyBack
from abc_harness.execution.runner import RunnerError, RunOutcome, local_copy_back

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"


@functools.cache
def _entrypoint(simulator: str) -> types.ModuleType:
    """The image's entrypoint module, docker/<simulator>/abc_run.py, loaded from the repository."""
    path = Path(__file__).resolve().parents[2] / "docker" / simulator / "abc_run.py"
    spec = importlib.util.spec_from_file_location(f"abc_run_{simulator}", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _fixtures(tag: str) -> Path:
    return FIXTURES / ("blocksim" if "blocksim" in tag else "simblock")


class FakeClock:
    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds


@dataclass
class FakeRunner:
    """Behaviour per run_id: "complete" (default), "fail", "timeout", "garbage" output, or "lost" (the runner
    loses the run's sandbox)."""

    behaviours: dict[str, str] = field(default_factory=dict)
    clock: FakeClock | None = None
    seconds_per_run: float = 1.0
    is_test_double: bool = True
    runs: list[str] = field(default_factory=list)
    images: list[str] = field(default_factory=list)
    exports: list[str] = field(default_factory=list)
    cleanups: list[str] = field(default_factory=list)
    cleanup_error: str | None = None  # set to make cleanup fail, as with an unreachable Docker daemon
    # playground commands: each is recorded; `playground_handler(command, work)` replaces the shell, where `work`
    # holds src/, analysis/, original/ and scratch/ as /work does
    sandbox_calls: list[str] = field(default_factory=list)
    playground_handler: Callable[[str, Path], RunOutcome] | None = None
    closed: list[str] = field(default_factory=list)  # close_playground calls
    # called with (run_id, workdir) before a run writes its output, so a test can see which source it got
    inspect: Callable[[str, Path], None] | None = None
    # extra stdout per run, appended after the fixture output; e.g. the ABC_METRIC lines edited code prints
    stdout_extra: Callable[[str, Path], str] | None = None
    # the PDF parser: "complete" (default), "fail", "timeout", or "garbage"; and the parser run time per PDF
    pdf_behaviour: str = "complete"
    seconds_per_pdf: float = 120.0
    pdf_calls: list[str] = field(default_factory=list)
    missing_images: set[str] = field(default_factory=set)  # tags that are not built
    # the plot image: "complete" (default), "fail", "timeout", or "no_output"; and what each call received
    plot_behaviour: str = "complete"
    plot_calls: list[dict[str, object]] = field(default_factory=list)
    metric_calls: list[str] = field(default_factory=list)  # the metric script of each measured run
    tags: dict[str, str] = field(default_factory=dict)  # tag -> current image ID
    built: dict[str, str] = field(default_factory=dict)  # every image ID that exists -> its tag

    def rebuild(self, tag: str, remove_old: bool = False) -> str:
        """Point the tag at a new image ID, as rebuilding the image would."""
        old = self._current(tag)
        if remove_old:
            del self.built[old]
        new = "sha256:" + hashlib.sha256(f"{old}-rebuilt".encode()).hexdigest()
        self.tags[tag], self.built[new] = new, tag
        return new

    def _current(self, tag: str) -> str:
        if tag not in self.tags:
            self.tags[tag] = "sha256:" + hashlib.sha256(tag.encode()).hexdigest()
            self.built[self.tags[tag]] = tag
        return self.tags[tag]

    def _tag(self, image: str) -> str:
        return self.built.get(image, image)

    def image_info(self, image: str) -> dict[str, str]:
        if image in self.missing_images:
            raise RunnerError(f"execution image {image} not found")
        if image.startswith("sha256:"):
            if image not in self.built:
                raise RunnerError(f"execution image {image} not found")
            return {"image": image, "image_id": image}
        return {"image": image, "image_id": self._current(image)}

    def export(self, image: str, image_path: str, dest: Path) -> None:
        self.exports.append(image_path)
        if image_path.endswith("versions.txt"):
            dest.write_text(f"## python\nfake==1.0\n## source\n{self._tag(image)}\n", encoding="utf-8")
        elif image_path.endswith("REVISION"):
            shutil.copyfile(_fixtures(self._tag(image)) / "REVISION", dest)
        else:
            shutil.copytree(_fixtures(self._tag(image)) / "source", dest)

    def run(
        self, image: str, task_id: str, run_id: str, workdir: Path, command: str, timeout_seconds: float,
        keep: tuple[str, ...] = (),
    ) -> RunOutcome:
        self.runs.append(run_id)
        if self.behaviours.get(run_id) == "lost":
            raise RunnerError("the Modal sandbox stopped before the run finished: SandboxTimeoutError: ")
        self.images.append(image)
        if self.inspect:
            self.inspect(run_id, workdir)
        behaviour = self.behaviours.get(run_id, "complete")
        if self.clock:
            self.clock.advance(min(self.seconds_per_run, timeout_seconds))
        if behaviour == "timeout" or self.seconds_per_run > timeout_seconds:
            return RunOutcome(None, True, timeout_seconds)
        if behaviour == "fail":
            return RunOutcome(1, False, self.seconds_per_run)
        code = self.entrypoint(workdir, "blocksim" if "blocksim" in self._tag(image) else "simblock", behaviour)
        if code != 0:
            return RunOutcome(code, False, self.seconds_per_run)
        if self.stdout_extra:
            with (workdir / "out" / "stdout.txt").open("a") as f:
                f.write(self.stdout_extra(run_id, workdir))
        return RunOutcome(0, False, self.seconds_per_run)

    def playground(
        self, image: str, task_id: str, name: str, host: Path, original: Path, scratch: Path, command: str,
        timeout_seconds: float,
    ) -> tuple[RunOutcome, CopyBack]:
        self.sandbox_calls.append(command)
        if self.clock:
            self.clock.advance(min(self.seconds_per_run, timeout_seconds))
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp) / "work"
            shutil.copytree(host, work)
            shutil.copytree(original, work / "original")
            (work / "scratch").mkdir()
            if self.playground_handler:
                outcome = self.playground_handler(command, work)
            else:
                done = subprocess.run(["sh", "-c", command.replace("/work", str(work))], cwd=work / "scratch",
                                      capture_output=True, text=True, timeout=60, check=False)  # fmt: skip
                outcome = RunOutcome(done.returncode, False, self.seconds_per_run, done.stdout + done.stderr)
            return outcome, local_copy_back(work, host)

    def close_playground(self, task_id: str) -> None:
        self.closed.append(task_id)

    def convert_pdf(
        self, image: str, task_id: str, name: str, pdf: Path, out_dir: Path, timeout_seconds: float
    ) -> RunOutcome:
        self.pdf_calls.append(pdf.name)
        if self.clock:
            self.clock.advance(min(self.seconds_per_pdf, timeout_seconds))
        if self.pdf_behaviour == "timeout" or self.seconds_per_pdf > timeout_seconds:
            return RunOutcome(None, True, timeout_seconds, "parsing...\n")
        if self.pdf_behaviour == "fail":
            return RunOutcome(1, False, self.seconds_per_pdf, "Traceback: the parser crashed\n")
        if self.pdf_behaviour == "garbage":
            (out_dir / "structured_content.json").write_text("not json")
        else:
            shutil.copytree(FIXTURES / "pdf" / "2007.05614", out_dir, dirs_exist_ok=True)
        return RunOutcome(0, False, self.seconds_per_pdf, "Parsed 1 input(s).\nmineru 4.2.3; models fixture\n")

    def plot(self, image: str, task_id: str, name: str, data: list[Path], script: Path, out_dir: Path,
             timeout_seconds: float) -> RunOutcome:
        if not any(p.name == "results.json" for p in data):
            return self._measure(data, script, out_dir)
        raw = next((p for p in data if p.name == "raw"), None)
        self.plot_calls.append({"script": script.read_text(), "data": sorted(p.name for p in data),
                                "raw_runs": sorted(d.name for d in raw.iterdir()) if raw else [],
                                "results": json.loads((next(p for p in data if p.name == "results.json")).read_text())})  # fmt: skip
        if self.clock:
            self.clock.advance(min(self.seconds_per_run, timeout_seconds))
        if self.plot_behaviour == "timeout":
            return RunOutcome(None, True, timeout_seconds, "drawing...\n")
        if self.plot_behaviour == "fail":
            return RunOutcome(1, False, 0.5, "Traceback (most recent call last):\nKeyError: 'stale_rat'\n")
        if self.plot_behaviour != "no_output":
            shutil.copyfile(FIXTURES / "literature" / "arxiv_2007.05614v2_expected_horizon.png", out_dir / "figure.png")
            (out_dir / "figure.svg").write_text("<svg xmlns='http://www.w3.org/2000/svg'/>")
        return RunOutcome(0, False, 0.5, "plotted 2 configurations\n")

    def _measure(self, data: list[Path], script: Path, out_dir: Path) -> RunOutcome:
        """Run a metric or validation check script locally: /data holds copies of `data`, /out is `out_dir`."""
        self.metric_calls.append(script.name)
        with tempfile.TemporaryDirectory() as tmp:
            for p in data:
                (shutil.copytree if p.is_dir() else shutil.copyfile)(p, Path(tmp) / p.name)
            code = script.read_text().replace('"/data"', repr(tmp)).replace('"/out"', repr(str(out_dir)))
            done = subprocess.run([sys.executable, "-I", "-c", code], check=False, capture_output=True, text=True,
                                  timeout=60)
        return RunOutcome(done.returncode, False, 0.1, done.stdout + done.stderr)

    def cleanup(self, task_id: str) -> None:
        self.cleanups.append(task_id)
        if self.cleanup_error:
            raise RunnerError(self.cleanup_error)

    @staticmethod
    def entrypoint(workdir: Path, simulator: str, behaviour: str = "complete") -> int:
        """What the image's /opt/abc-harness/run does, with fixture output in place of a real simulation: the
        image's own abc_run.py writes params.json into src/ (or refuses it), and the fixtures go to out/."""
        module = _entrypoint(simulator)
        out = workdir / "out"
        out.mkdir(exist_ok=True)
        try:
            if (workdir / "params.json").exists():  # a bare run directory, as some runner tests use, has none
                data = json.loads((workdir / "params.json").read_text())
                module.apply(workdir / "src", data["params"], data["seed"])
        except ValueError as e:
            (out / "stderr.txt").write_text(f"params.json: {e}\n")
            return 2
        (out / "stderr.txt").write_text("")
        if simulator == "blocksim":
            (out / "stdout.txt").write_text("")
            if behaviour == "garbage":
                (out / "SimOutput.csv").write_text("Total Blocks,Stale Blocks\n")
                return 0
            for name in ("SimOutput.csv", "Chain.csv"):
                shutil.copyfile(FIXTURES / "blocksim" / "output" / name, out / name)
            return 0
        if behaviour == "garbage":
            (out / "stdout.txt").write_text("not simblock output\n")
            (out / "blockList.txt").write_text("")
            return 0
        shutil.copyfile(FIXTURES / "simblock" / "stdout.txt", out / "stdout.txt")
        shutil.copyfile(FIXTURES / "simblock" / "blockList.txt", out / "blockList.txt")
        return 0
