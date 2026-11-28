"""Executes simulation runs inside the execution image (AGENTS.md hard rules 4, 5, 7).

It also runs the agent's playground commands in the playground image, the PDF
parser image, one container per PDF, and the analysis environment of a run image,
one container per metric, validation or figure script, under the same rules. The parser gets more
CPU and memory than a simulation because MinerU needs about 5 GB for a
20-page paper.

Every container runs with no network, CPU and memory limits, no environment
variables from the host, and a label that names its task. Cleanup removes
every container carrying that label, so a timeout or a limit never leaves a
simulator running.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from abc_harness.execution import playground
from abc_harness.execution.playground import CopyBack, CopyBackError

TASK_LABEL = "org.abc-harness.task"
CONTAINER_WORKDIR = "/work"
# The docker CLI itself needs these to find its daemon and config. Nothing
# else from the host environment reaches the CLI, and no variable at all is
# forwarded into a container.
DOCKER_CLI_ENV_ALLOWLIST = ("PATH", "HOME", "DOCKER_HOST", "DOCKER_CONTEXT", "DOCKER_CONFIG", "DOCKER_CERT_PATH")


class RunnerError(RuntimeError):
    """Docker could not do what the harness asked (missing image, daemon unreachable, cleanup failed)."""


@dataclass(frozen=True)
class RunOutcome:
    exit_code: int | None
    timed_out: bool
    duration_seconds: float
    output: str = ""  # combined stdout and stderr; filled by sandbox exec only


MAX_SANDBOX_OUTPUT = 200_000
ANALYSIS_PYTHON = "/opt/analysis/bin/python"  # the analysis environment in every execution image
PLOT_DATA = "/data"  # the task's results, read-only
PLOT_SCRIPT = "/work/figure.py"  # read-only
PLOT_OUTPUT = "/out"  # writable; the working directory
PDF_INPUT = "/in/paper.pdf"  # read-only
PDF_OUTPUT = "/out"  # writable; receives structured_content.json and images/
# Parse to a zip, unpack it inside the container (zipfile drops absolute and ".." paths), and keep only what
# the harness reads plus the Markdown for people.
PDF_COMMAND = (
    f"mineru-kit parse {PDF_INPUT} -o {PDF_OUTPUT}/paper.zip --format zip --tier basic"
    f" && python -c \"import zipfile; zipfile.ZipFile('{PDF_OUTPUT}/paper.zip').extractall('{PDF_OUTPUT}')\""
    f" && rm -f {PDF_OUTPUT}/paper.zip {PDF_OUTPUT}/middle_json.json"
    " && cat /opt/mineru/REVISION"
)


class Runner(Protocol):
    """What the task orchestration needs from an execution backend. Each simulator has its own image."""

    def image_info(self, image: str) -> dict[str, str]: ...

    def export(self, image: str, image_path: str, dest: Path) -> None: ...

    def run(
        self, image: str, task_id: str, run_id: str, workdir: Path, command: str, timeout_seconds: float,
        keep: tuple[str, ...] = (),
    ) -> RunOutcome: ...

    def playground(
        self, image: str, task_id: str, name: str, host: Path, original: Path, scratch: Path, command: str,
        timeout_seconds: float,
    ) -> tuple[RunOutcome, CopyBack]: ...

    def close_playground(self, task_id: str) -> None: ...

    def convert_pdf(self, image: str, task_id: str, name: str, pdf: Path, out_dir: Path,
                    timeout_seconds: float) -> RunOutcome: ...

    def plot(self, image: str, task_id: str, name: str, data: list[Path], script: Path, out_dir: Path,
             timeout_seconds: float) -> RunOutcome: ...

    def cleanup(self, task_id: str) -> None: ...


def docker_cli_env() -> dict[str, str]:
    return {k: v for k, v in os.environ.items() if k in DOCKER_CLI_ENV_ALLOWLIST}


def _docker(*args: str, check: bool = True, timeout: float | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["docker", *args], env=docker_cli_env(), capture_output=True, text=True, check=check, timeout=timeout
    )


class DockerRunner:
    name = "docker"

    def __init__(self, cpus: str = "2", memory: str = "4g", pdf_cpus: str = "6", pdf_memory: str = "6g") -> None:
        self.cpus = cpus
        self.memory = memory
        self.pdf_cpus = pdf_cpus
        self.pdf_memory = pdf_memory

    def image_info(self, image: str) -> dict[str, str]:
        result = _docker("image", "inspect", image, "--format", "{{.Id}}", check=False)
        if result.returncode != 0:
            raise RunnerError(f"execution image {image} not found; run `abc-harness image build` first")
        return {"image": image, "image_id": result.stdout.strip()}

    def export(self, image: str, image_path: str, dest: Path) -> None:
        """Copy a path out of the image without starting it."""
        container_id = _docker("create", image).stdout.strip()
        try:
            _docker("cp", f"{container_id}:{image_path}", str(dest))
        finally:
            _docker("rm", "-f", container_id, check=False)

    def run(
        self, image: str, task_id: str, run_id: str, workdir: Path, command: str, timeout_seconds: float,
        keep: tuple[str, ...] = (),
    ) -> RunOutcome:
        name = f"abc-{task_id}-{run_id}".replace("__", "-")
        args = [
            "run", "--rm", "--name", name,
            "--label", f"{TASK_LABEL}={task_id}",
            "--network", "none",
            "--cpus", self.cpus, "--memory", self.memory,
            "-v", f"{workdir.resolve()}:{CONTAINER_WORKDIR}",
            "-w", CONTAINER_WORKDIR,
            image, "sh", "-c", command,
        ]  # fmt: skip
        started = time.monotonic()
        try:
            result = _docker(*args, check=False, timeout=timeout_seconds)
        except subprocess.TimeoutExpired:
            _docker("rm", "-f", name, check=False)
            return RunOutcome(None, True, time.monotonic() - started)
        return RunOutcome(result.returncode, False, time.monotonic() - started)

    def playground(
        self, image: str, task_id: str, name: str, host: Path, original: Path, scratch: Path, command: str,
        timeout_seconds: float,
    ) -> tuple[RunOutcome, CopyBack]:
        """One playground command in a fresh container over a copy of the host copy (src/ and analysis/), with the
        original source read-only and scratch/ a host folder that persists. It runs as the host's own user, so
        what it writes stays the researcher's to remove. Returns the outcome and what to copy back."""
        container = f"abc-{task_id}-{name}"
        with tempfile.TemporaryDirectory(prefix=".playground-", dir=host.parent) as tmp:
            work = Path(tmp) / "work"
            shutil.copytree(host, work)
            scratch.mkdir(parents=True, exist_ok=True)
            args = [
                "run", "--rm", "--name", container,
                "--label", f"{TASK_LABEL}={task_id}",
                "--network", "none",
                "--cpus", self.cpus, "--memory", self.memory,
                "--user", f"{os.getuid()}:{os.getgid()}", "-e", "HOME=/tmp",
                "-v", f"{(work / 'src').resolve()}:{playground.SOURCE}",
                "-v", f"{(work / 'analysis').resolve()}:{playground.ANALYSIS}",
                "-v", f"{original.resolve()}:{playground.ORIGINAL}:ro",
                "-v", f"{scratch.resolve()}:{playground.SCRATCH}",
                "-w", playground.SCRATCH,
                image, "sh", "-c", command,
            ]  # fmt: skip
            outcome = self._run_capturing(args, container, timeout_seconds)
            return outcome, local_copy_back(work, host)

    def close_playground(self, task_id: str) -> None:
        """Nothing to close: each playground command is its own container."""

    def convert_pdf(self, image: str, task_id: str, name: str, pdf: Path, out_dir: Path,
                    timeout_seconds: float) -> RunOutcome:
        """Parse one PDF with the PDF parser image: the PDF read-only, the output directory writable."""
        container = f"abc-{task_id}-{name}"
        args = [
            "run", "--rm", "--name", container,
            "--label", f"{TASK_LABEL}={task_id}",
            "--network", "none",
            "--cpus", self.pdf_cpus, "--memory", self.pdf_memory,
            "-v", f"{pdf.resolve()}:{PDF_INPUT}:ro",
            "-v", f"{out_dir.resolve()}:{PDF_OUTPUT}",
            image, "sh", "-c", PDF_COMMAND,
        ]  # fmt: skip
        return self._run_capturing(args, container, timeout_seconds)

    def plot(self, image: str, task_id: str, name: str, data: list[Path], script: Path, out_dir: Path,
             timeout_seconds: float) -> RunOutcome:
        """Run one figure script: each data file or folder read-only under /data, only out_dir writable."""
        container = f"abc-{task_id}-{name}"
        mounts = [arg for path in data for arg in ("-v", f"{path.resolve()}:{PLOT_DATA}/{path.name}:ro")]
        args = [
            "run", "--rm", "--name", container,
            "--label", f"{TASK_LABEL}={task_id}",
            "--network", "none",
            "--cpus", self.cpus, "--memory", self.memory,
            *mounts,
            "-v", f"{script.resolve()}:{PLOT_SCRIPT}:ro",
            "-v", f"{out_dir.resolve()}:{PLOT_OUTPUT}",
            "-w", PLOT_OUTPUT,
            image, ANALYSIS_PYTHON, PLOT_SCRIPT,
        ]  # fmt: skip
        return self._run_capturing(args, container, timeout_seconds)

    def _run_capturing(self, args: list[str], container: str, timeout_seconds: float) -> RunOutcome:
        started = time.monotonic()
        try:
            result = subprocess.run(["docker", *args], env=docker_cli_env(), stdout=subprocess.PIPE,
                                    stderr=subprocess.STDOUT, text=True, errors="replace", timeout=timeout_seconds,
                                    check=False)  # fmt: skip
        except subprocess.TimeoutExpired as e:
            _docker("rm", "-f", container, check=False)
            partial = e.stdout.decode(errors="replace") if isinstance(e.stdout, bytes) else (e.stdout or "")
            return RunOutcome(None, True, time.monotonic() - started, partial[-MAX_SANDBOX_OUTPUT:])
        return RunOutcome(result.returncode, False, time.monotonic() - started, result.stdout[-MAX_SANDBOX_OUTPUT:])

    def cleanup(self, task_id: str) -> None:
        """Remove every container of the task. Raises RunnerError if that cannot be confirmed."""
        listed = _docker("ps", "-aq", "--filter", f"label={TASK_LABEL}={task_id}", check=False)
        if listed.returncode != 0:
            raise RunnerError(f"could not list the task's containers: {listed.stderr.strip()}")
        ids = listed.stdout.split()
        if ids:
            removed = _docker("rm", "-f", *ids, check=False)
            if removed.returncode != 0:
                raise RunnerError(f"could not remove containers {', '.join(ids)}: {removed.stderr.strip()}")


def local_copy_back(work: Path, host: Path) -> CopyBack:
    """What a command changed in `work` (a copy of the host copy) that the host copy lacks."""
    after, before = playground.scan(work), playground.scan(host)
    try:
        fetch, deleted = playground.compare(after, before)
    except CopyBackError as e:
        return CopyBack(refused=after["refused"], error=str(e))
    return CopyBack({p: (work / p).read_bytes() for p in fetch}, {p: after["files"][p][1] for p in fetch}, deleted,
                    after["refused"])  # fmt: skip


def build_image(dockerfile: Path, context: Path, tag: str) -> str:
    """Build an image from its Dockerfile and build context and return its image ID."""
    subprocess.run(["docker", "build", "-f", str(dockerfile), "-t", tag, str(context)], env=docker_cli_env(), check=True)
    return _docker("image", "inspect", tag, "--format", "{{.Id}}").stdout.strip()


def running_containers(task_id: str) -> list[str]:
    """The task's running containers. A failed `docker ps` raises, so it cannot pass for "none left"."""
    return _docker("ps", "-q", "--filter", f"label={TASK_LABEL}={task_id}").stdout.split()
