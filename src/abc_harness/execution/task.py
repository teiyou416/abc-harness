"""One task: its plan versions, approved execution, and, once kept, its task folder.

`run_task` drives a task from a hand-written plan file. The agent loop in
`agent/loop.py` drives a task from a research question. Both use `Task` for
everything that touches the task's records.

A task starts in memory (docs/project-spec.md, "What each task saves"): plans,
decisions, the manifest, and the files the agent reads back (`memory_files`:
its transcript, playground logs, paper texts) are held here, and its working
source is in a temporary workspace. When the researcher first approves a plan,
before any run, the task gets its folder in the session folder (`<NN>-<title>/`
with `report.md`, `figures/`, and `record/`), and from then on each record is
written as it happens. Its events go to the session's trace from the start.
"""

from __future__ import annotations

import hashlib
import json
import platform
import secrets
import shutil
import sys
import threading
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass, field, replace
from datetime import datetime
from pathlib import Path
from typing import Any

from abc_harness import __version__
from abc_harness.execution import metrics as metric_scripts
from abc_harness.execution import raw_archive
from abc_harness.execution.limits import Budget, LimitReached
from abc_harness.execution.metrics import MetricError
from abc_harness.execution.playground import CopyBack, commit
from abc_harness.execution.record import CODE, MANIFEST, RECORD, RESULTS, RUNS_DIFF, write_json
from abc_harness.execution.report import write_report
from abc_harness.execution.runner import Runner, RunnerError, RunOutcome
from abc_harness.execution.sessions import Entry, SessionFolder
from abc_harness.execution.workspace import (
    SCRIPT,
    Snapshot,
    SnapshotError,
    Workspace,
    cached_export,
    diff_text,
    save_snapshot,
    write_diff,
)
from abc_harness.literature.pdf import (
    OUTPUT_FILE,
    PARSE_TIMEOUT_SECONDS,
    PARSER_IMAGE,
    ParseInfo,
    PdfError,
    figure_images,
)
from abc_harness.planning.approval import Decision, NotApproved, make_decision, require_approval, write_decision
from abc_harness.planning.plan import Plan, SimulationRunSpec, canonical_json, load_plan
from abc_harness.simulators import OUTPUT_DIR, PARAMS_FILE, PLAYGROUND_IMAGE, SIMULATORS, get_simulator

# A decision function shows the plan to the researcher and returns
# ("approve" | "revise" | "reject", comment).
DecideFn = Callable[[Plan], tuple[str, str]]
# A DecideFn may carry `decided_by` to name who decided (default: the researcher); the record keeps it.

EXAMPLE_METRICS = Path(__file__).resolve().parents[3] / "examples" / "metrics"  # metric scripts for plan files

# Every image writes what it holds here at build time (docker/*/Dockerfile); tasks keep a copy (Task.record_image).
VERSIONS_FILE = "/opt/abc-harness/versions.txt"

MAX_PLANS = 4  # plan versions one task may execute

# Task statuses (docs/project-spec.md "Run and task status").
COMPLETED, PARTIAL, STOPPED, REJECTED, FAILED, NOT_EXECUTED = (
    "completed", "partial", "stopped_by_limit", "rejected", "failed", "not_executed",
)  # fmt: skip


@dataclass
class RunRecord:
    run_id: str
    configuration: str
    seed: int
    params: dict[str, Any]
    status: str = "missing"
    exit_code: int | None = None
    duration_seconds: float | None = None
    metrics: dict[str, float] = field(default_factory=dict)
    raw_files: list[str] = field(default_factory=list)
    diff_file: str | None = None
    error: str | None = None
    metric_script: str | None = None  # the kept analysis/metrics-<sha>.py that computed `metrics`
    plan_version: str | None = None  # the plan the run belongs to
    source_sha256: str | None = None  # the source snapshot it ran, for a run on edited source


@dataclass
class Execution:
    """One approved plan this task ran: its records, and its validation check on the latest edited source."""

    plan: Plan
    records: list[RunRecord]
    validation_records: list[RunRecord] = field(default_factory=list)
    validation: dict[str, Any] | None = None


class RunRefused(Exception):
    """A run_plan request outside what the task may run; the message goes back to the model."""


@dataclass
class TaskResult:
    task_id: str
    folder: Path | None  # the task folder; None for a task that was not kept
    status: str
    stop_reason: str
    runs: list[RunRecord]
    summary: str | None = None  # the agent's final answer, if it wrote one
    report: str = ""  # report.md's text, also for a task that was not kept
    manifest: dict[str, Any] = field(default_factory=dict)
    trace_path: Path | None = None  # the session's trace
    memory: dict[str, str] = field(default_factory=dict)  # files the agent read back (history.md, ...), at the end
    executed: bool = False  # whether it started an approved plan's runs

    @property
    def events(self) -> list[dict[str, Any]]:
        """This task's events from the session's trace."""
        from abc_harness.execution.trace import read_trace

        return read_trace(self.trace_path, self.task_id) if self.trace_path else []


def new_task_id() -> str:
    return f"{datetime.now():%Y%m%d-%H%M%S}-{secrets.token_hex(3)}"


class Task:
    def __init__(
        self,
        runner: Runner,
        runs_root: Path = Path("runs"),
        budget: Budget | None = None,
        redact: Callable[[str], str] | None = None,
        pdf_cache: Path | None = None,
        on_event: Callable[[dict[str, Any]], None] | None = None,
        session: SessionFolder | None = None,
        folder_name: str | None = None,
        **manifest_fields: Any,
    ) -> None:
        self.runner = runner
        # A task outside any session (a test) gets a session of its own, which it closes when it ends.
        self.session = session or SessionFolder(runs_root, index=False)
        self._own_session = session is None
        self.folder_name = folder_name  # a tuning task's folder name: it is kept whatever happens
        self.images: dict[str, str] = {}  # simulator name -> the image ID this task uses (simulator_image)
        self._lock = threading.RLock()  # parallel runs share the budget
        # A runner shared by the tasks of a chat counts its spend from its start; this task pays from here on.
        self._cloud_seen = getattr(runner, "spent_usd", 0.0)
        # Parsed PDFs, keyed by parser image and PDF content, shared by all tasks under runs_root.
        self.pdf_cache = pdf_cache or runs_root / ".cache" / "pdf"
        self.pdf_parses: list[dict[str, Any]] = []
        self.budget = budget or Budget()
        self.task_id = new_task_id()
        self.folder: Path | None = None  # created at the first approval (_keep)
        self.trace = self.session.trace(self.task_id, redact, on_event)
        self.decisions: list[Decision] = []  # every decision, also those before the folder existed
        # Files the agent reads back under task/, held in memory and never saved: path -> text, or a function of
        # nothing that returns it (the transcript grows while the task runs).
        self.memory_files: dict[str, str | Callable[[], str]] = {}
        self.on_keep: list[Callable[[Path], None]] = []  # told the record folder when the task is kept
        self.library: Any = None  # the agent's papers (literature.library.Library), for the report's citations
        self.plans: dict[str, Plan] = {}
        self.executions: list[Execution] = []  # the plans this task ran, in order (at most MAX_PLANS)
        self.summary: str | None = None
        self.sandbox_calls = 0  # playground commands
        self.figure_calls = 0
        self.metric_calls = 0
        # Files exported from images (simulator source, versions files), keyed by image ID, shared like PDFs.
        self.export_cache = runs_root / ".cache" / "export"
        self.temp = runs_root / ".cache" / "tmp" / self.task_id  # working state, removed when the task ends
        self.workspace = Workspace(self.temp / "workspace", runner, self.export_cache)
        self.started_containers = False
        self.manifest: dict[str, Any] = {
            "task_id": self.task_id,
            "created_at": datetime.now().astimezone().isoformat(timespec="seconds"),
            "harness_version": __version__,
            "python": sys.version.split()[0],
            "host": f"{platform.system()} {platform.machine()}",
            "test_double": getattr(runner, "is_test_double", False),
            "runner": getattr(runner, "name", "docker"),
            **manifest_fields,
        }
        self.trace.event("task_started", **manifest_fields)

    @property
    def record(self) -> Path | None:
        """The task's record folder, once it is kept."""
        return self.folder / RECORD if self.folder is not None else None

    @property
    def executed(self) -> Plan | None:
        """The plan this task ran last."""
        return self.executions[-1].plan if self.executions else None

    @property
    def records(self) -> list[RunRecord]:
        """Every planned run of every plan this task ran, in order."""
        return [r for e in self.executions for r in e.records]

    @property
    def validation(self) -> dict[str, Any] | None:
        """The latest plan's validation check, if it has run."""
        return self.executions[-1].validation if self.executions else None

    def simulator_image(self, simulator_name: str) -> str:
        """The run image ID this task uses for a simulator: the one its image tag points to the first time the task
        asks, kept for the rest of the task, so the original source, the runs, and their metric scripts share one
        image. Plans do not pin it; the manifest records it. Raises RunnerError when the image is missing."""
        if simulator_name not in self.images:
            self.images[simulator_name] = self.runner.image_info(get_simulator(simulator_name).image_tag)["image_id"]
        return self.images[simulator_name]

    def playground_image(self) -> str:
        """The playground image ID this task uses, resolved once like a run image."""
        if "playground" not in self.images:
            self.images["playground"] = self.runner.image_info(PLAYGROUND_IMAGE)["image_id"]
        return self.images["playground"]

    def check_cloud(self) -> None:
        """Charge what the runner spent on sandboxes since the last check, then stop at the cloud spend limit.
        Only a cloud runner spends; with Docker this does nothing."""
        if self._charge_cloud():
            self.budget.check_cloud()

    def _charge_cloud(self) -> bool:
        """Add the runner's spend since the last charge to the budget. False for a runner that never spends."""
        spent = getattr(self.runner, "spent_usd", None)
        if spent is None:
            return False
        delta, self._cloud_seen = spent - self._cloud_seen, spent
        if delta > 0:  # under self._lock when runs are parallel
            self.budget.cloud_usd += delta
            self.trace.event("cloud_cost", usd=round(delta, 6), total_usd=round(self.budget.cloud_usd, 6))
        return True

    def record_image(self, name: str, image_id: str) -> None:
        """Keep, once per task, the ID and the versions file of an image the task ran: a simulator's run image (at
        its first run or metric script), `playground`, or `pdf-parser` (at their first use). The versions file
        lists what the image holds (its Python and system packages and the simulator commit or model snapshot),
        so a result can be traced to its environment without pinning it; the manifest keeps its text. An image
        built before versions files existed has none, and the manifest says so."""
        images = self.manifest.setdefault("images", {})
        if name in images:
            return
        dest = self.temp / "images" / f"{name}.txt"
        dest.parent.mkdir(parents=True, exist_ok=True)
        try:
            cached_export(self.runner, self.export_cache, image_id, VERSIONS_FILE, dest)
            versions = dest.read_text(encoding="utf-8")
        except Exception:  # noqa: BLE001 - a missing record must not stop the task
            versions = None
        dest.unlink(missing_ok=True)
        images[name] = {"image_id": image_id, "versions": versions}
        self.save_manifest()

    def save_manifest(self) -> None:
        if self.record is not None:
            write_json(self.record / MANIFEST, self.manifest)

    def approved_plan(self) -> Plan | None:
        """The plan version the researcher's latest decision approved, if that decision was an approval."""
        if not self.decisions or self.decisions[-1].decision != "approve":
            return None
        return self.plans.get(self.decisions[-1].plan_version)

    def _keep(self, title: str, reply: bool = False) -> Path:
        """Create the task folder and write what the task held so far: its plans, decisions and manifest. Called
        at the first approval, before any run, and at the end for a task kept without one."""
        assert self.folder is None
        self.folder = self.session.place(self.task_id, title, reply=reply, name=self.folder_name)
        record = self.folder / RECORD
        (record / "plans").mkdir(parents=True)
        for plan in self.plans.values():
            self._write_plan(plan)
        for decision in self.decisions:
            write_decision(record, decision)
        self.save_manifest()
        self.trace.event("task_kept", folder=str(self.folder))
        for told in self.on_keep:
            told(record)
        return self.folder

    def _write_plan(self, plan: Plan) -> None:
        assert self.record is not None
        path = self.record / "plans" / f"{plan.short_version}.json"
        path.write_text(canonical_json(plan.data) + "\n", encoding="utf-8")

    def playground(self, command: str, timeout_seconds: float) -> tuple[RunOutcome, str, CopyBack]:
        """One playground command, before or after approval. The changed source and metric script come back to the
        host copy all at once, or not at all. Returns (outcome, saved log path, what came back)."""
        image = self.playground_image()
        self.record_image("playground", image)
        self.workspace.prepare_playground({name: self.simulator_image(name) for name in SIMULATORS})
        self.sandbox_calls += 1
        name = f"sandbox-{self.sandbox_calls}"
        self.check_cloud()
        timeout = min(timeout_seconds, self.budget.remaining_seconds)
        self.started_containers = True
        self.trace.event("sandbox_started", call=self.sandbox_calls, command=command, timeout_seconds=timeout)
        outcome, copy_back = self.runner.playground(image, self.task_id, name, self.workspace.playground_dir,
                                                    self.workspace.originals_dir, self.workspace.scratch_dir,
                                                    command, timeout)  # fmt: skip
        if copy_back.error is None and (copy_back.files or copy_back.deleted):
            commit(self.workspace.playground_dir, copy_back)
        log = f"commands/{self.sandbox_calls:03d}.log"  # read back from memory; the trace keeps the output's end
        status = "timed out" if outcome.timed_out else f"exit code {outcome.exit_code}"
        self.memory_files[log] = f"$ {command}\n{outcome.output}\n[{status}, {outcome.duration_seconds:.1f}s]\n"
        self.trace.event("sandbox_finished", call=self.sandbox_calls, exit_code=outcome.exit_code,
                         timed_out=outcome.timed_out, duration_seconds=round(outcome.duration_seconds, 3),
                         output_tail=outcome.output[-2000:], changed=copy_back.changed,
                         refused=copy_back.refused, copy_back_error=copy_back.error)  # fmt: skip
        if outcome.timed_out and timeout < timeout_seconds:
            raise LimitReached("time", f"active runtime ran out during sandbox command {self.sandbox_calls}")
        self.check_cloud()
        return outcome, log, copy_back

    def pause_playground(self) -> None:
        """Close the playground while the agent waits for the researcher, so it costs nothing; the next command
        reopens it from the host copy."""
        if self.sandbox_calls:
            try:
                self.runner.close_playground(self.task_id)
            except Exception as e:  # noqa: BLE001 - Modal ends it at its idle timeout anyway
                self.trace.event("playground_close_failed", error=f"{type(e).__name__}: {e}")
            self.check_cloud()

    def take_snapshot(self, simulator_name: str) -> Snapshot | None:
        """The plan's code change from the host copy of the playground, kept under its hash."""
        return self.workspace.snapshot(simulator_name)

    def cached_pdf_output(self, pdf: Path) -> Path | None:
        """The parser output of an earlier parse of this PDF's bytes by the current parser image, if any."""
        try:
            image_id = self.runner.image_info(PARSER_IMAGE)["image_id"]
            digest = hashlib.sha256(pdf.read_bytes()).hexdigest()
        except (RunnerError, OSError):
            return None
        cache = self.pdf_cache / image_id.removeprefix("sha256:")[:16] / digest
        return cache if (cache / "parse.json").exists() else None

    def convert_pdf(self, pdf: Path) -> tuple[ParseInfo, Path]:
        """Parse a PDF with the PDF parser image, or reuse an earlier parse of the same bytes by the same image.
        Returns how, and the parse cache's folder holding the output, which the task only reads.

        The parse runs outside the active-runtime budget, under its own timeout. Raises PdfError.
        """
        try:
            image_id = self.runner.image_info(PARSER_IMAGE)["image_id"]
        except RunnerError as e:
            raise PdfError(f"the PDF parser image {PARSER_IMAGE} is missing; run `abc-harness image build`") from e
        self.record_image("pdf-parser", image_id)
        digest = hashlib.sha256(pdf.read_bytes()).hexdigest()
        cache = self.pdf_cache / image_id.removeprefix("sha256:")[:16] / digest
        rel_pdf = str(pdf)
        if (cache / "parse.json").exists():
            meta = json.loads((cache / "parse.json").read_text(encoding="utf-8"))
            info = ParseInfo(image_id, meta["revision"], meta["seconds"], True, digest)
            out_dir = cache
        else:
            out_dir = self.temp / "pdf" / digest
            info = self._parse_pdf(pdf, rel_pdf, out_dir, image_id, digest)
            if _store_in_cache(out_dir, cache):
                out_dir = cache
        record = {"pdf": rel_pdf, "sha256": digest, "image_id": image_id, "revision": info.revision,
                  "seconds": round(info.seconds, 3), "cached": info.cached}  # fmt: skip
        self.pdf_parses.append(record)
        self.trace.event("pdf_parse_finished", **record)
        return info, out_dir

    def _parse_pdf(self, pdf: Path, rel_pdf: str, out_dir: Path, image_id: str, digest: str) -> ParseInfo:
        out_dir.mkdir(parents=True, exist_ok=True)
        name = f"pdf-{len(self.pdf_parses) + 1}"
        self.started_containers = True
        self.trace.event("pdf_parse_started", pdf=rel_pdf, sha256=digest, image_id=image_id,
                         timeout_seconds=PARSE_TIMEOUT_SECONDS)  # fmt: skip
        self.check_cloud()
        with self.budget.parsing_pdf():
            outcome = self.runner.convert_pdf(image_id, self.task_id, name, pdf, out_dir, PARSE_TIMEOUT_SECONDS)
        self.check_cloud()
        (out_dir / "parser.log").write_text(outcome.output, encoding="utf-8")
        error = None
        if outcome.timed_out:
            error = f"the PDF parser did not finish within {PARSE_TIMEOUT_SECONDS // 60} minutes"
        elif outcome.exit_code != 0 or not (out_dir / OUTPUT_FILE).exists():
            error = (f"the PDF parser failed (exit code {outcome.exit_code}); the end of its output: "
                     f"{outcome.output[-1500:].strip()}")
        if error:
            self.trace.event("pdf_parse_failed", pdf=rel_pdf, error=error,
                             seconds=round(outcome.duration_seconds, 3))  # fmt: skip
            raise PdfError(error)
        try:
            keep = figure_images(json.loads((out_dir / OUTPUT_FILE).read_text(encoding="utf-8")))
        except (ValueError, AttributeError) as e:
            raise PdfError(f"the PDF parser wrote unreadable output: {e}") from e
        for image in (out_dir / "images").glob("*") if (out_dir / "images").is_dir() else []:
            if f"images/{image.name}" not in keep:
                image.unlink()
        revision = next((line for line in reversed(outcome.output.splitlines()) if line.startswith("mineru ")),
                        "unknown")  # fmt: skip
        meta = {"image_id": image_id, "revision": revision, "seconds": round(outcome.duration_seconds, 3),
                "pdf_sha256": digest}  # fmt: skip
        (out_dir / "parse.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
        return ParseInfo(image_id, revision, outcome.duration_seconds, False, digest)

    def add_plan(self, plan: Plan) -> None:
        """Keep a proposed plan version, so every version stays inspectable (in record/plans/ once kept)."""
        self.plans[plan.version] = plan
        if self.record is not None:
            self._write_plan(plan)
        self.trace.event("plan_proposed", plan_version=plan.version, runs=len(plan.runs()),
                         validation_runs=len(plan.validation_runs()))  # fmt: skip

    def review(self, plan: Plan, decide: DecideFn) -> tuple[str, str]:
        """Show a plan to the researcher, outside the active-runtime budget, and record the decision."""
        self.pause_playground()
        self.trace.event("human_wait_started", reason="plan_review", plan_version=plan.version)
        with self.budget.waiting_for_human():
            decision, comment = decide(plan)
        decided_by = getattr(decide, "decided_by", "researcher")
        made = make_decision(plan.version, decision, comment, decided_by)
        if decision == "approve" and self.folder is None:
            self._keep(str(plan.data.get("title") or "experiment"))  # before any run, the records go to disk
        self.decisions.append(made)
        if self.record is not None:
            write_decision(self.record, made)
        self.trace.event("plan_decision", plan_version=plan.version, decision=decision, comment=comment,
                         decided_by=decided_by)  # fmt: skip
        return decision, comment

    def execute(self, plan: Plan, configurations: list[str] | None = None,
                seeds: list[int] | None = None, *, remeasure_with: str | None = None) -> tuple[str, str]:
        """Run missing selections, or explicitly measure selected saved outputs of this plan."""
        if self.record is None and self.decisions:  # no folder yet: nothing was ever approved
            latest = self.decisions[-1]
            raise NotApproved(f"plan {plan.version[:12]} is not approved (latest decision: {latest.decision} "
                              f"for {latest.plan_version[:12]})")
        require_approval(self.record, plan.version)
        if plan.legacy:
            raise RunRefused("this plan is from an earlier harness (before metric scripts or source snapshots) and "
                             "cannot run again")
        selected = _selection(plan, configurations, seeds)
        try:
            if remeasure_with is None:
                self._run_selected(plan, selected)
            else:
                self._remeasure_selected(plan, selected, remeasure_with)
        except LimitReached as e:
            self.trace.event("limit_reached", limit=e.limit, detail=str(e))
            self._cleanup()
            return STOPPED, str(e)
        return self.status()

    def _run_selected(self, plan: Plan, selected: set[tuple[str, int]]) -> None:
        script = metric_scripts.snapshot(self)
        simulator = get_simulator(plan.simulator)
        image = self.simulator_image(plan.simulator)
        execution = self._execution(plan, simulator, image)
        jobs = [(spec, record) for spec, record in zip(plan.runs(), execution.records, strict=True)
                if record.status == "missing" and (spec.configuration, spec.seed) in selected]
        if not jobs:
            return
        self.started_containers = True
        self.manifest["metric_script"] = script
        original = self.workspace.original(plan.simulator, image)
        edited, source = None, None
        if plan.source_snapshot:
            edited, source = self._use_snapshot(plan)
            if plan.validation and not self._validate(execution, simulator, edited, source, script):
                return

        def run(spec: SimulationRunSpec, record: RunRecord) -> None:
            record.source_sha256 = source if spec.edited else None
            base = edited if spec.edited and edited is not None else original
            self._run_one(spec, record, base, plan, simulator, script)

        self._run_jobs([lambda j=j: run(*j) for j in jobs], plan)

    def _remeasure_selected(self, plan: Plan, selected: set[tuple[str, int]], path: str) -> None:
        execution = next((e for e in self.executions if e.plan.version == plan.version), None)
        if execution is None:
            raise RunRefused("this plan has no saved runs to measure")
        records = [r for r in execution.records if (r.configuration, r.seed) in selected
                   and r.exit_code == 0 and r.metric_script is not None]
        if not records:
            raise RunRefused("the selection has no saved simulation output to measure")
        script = metric_scripts.snapshot(self, path)
        if execution.validation_records and not self._check_saved_validation(execution, script):
            return
        self._run_jobs([lambda r=r: self._measure(r, plan, script) for r in records], plan)
        self.check_cloud()
        self.budget.check_time()

    def status(self) -> tuple[str, str]:
        """Derive task progress from recorded runs and validation verdicts."""
        if not self.executions:
            return NOT_EXECUTED, "no plan has run"
        # A plan whose validation check failed before any of its runs, and that a later plan replaced, ran nothing:
        # it does not decide the status, and the reason names it.
        replaced = [e for e in self.executions[:-1] if e.validation and not e.validation["passed"]
                    and all(r.status == "missing" for r in e.records)]  # fmt: skip
        executions = [e for e in self.executions if e not in replaced]
        status, reason = self._status_of(executions)
        if replaced:
            names = ", ".join(f"`{e.plan.short_version}`" for e in replaced)
            its, was = ("its", "was") if len(replaced) == 1 else ("their", "were")
            reason += f"; {names} failed {its} validation check and {was} replaced before any run"
        return status, reason

    @staticmethod
    def _status_of(executions: list[Execution]) -> tuple[str, str]:
        records = [r for e in executions for r in e.records]
        completed = sum(r.status == "completed" for r in records)
        for execution in executions:
            verdict = execution.validation
            if verdict and not verdict["passed"]:
                return PARTIAL if completed else FAILED, f"validation check failed: {verdict['output']}"
        if completed == len(records):
            return COMPLETED, "all planned simulation runs completed"
        if completed:
            return PARTIAL, f"{completed} of {len(records)} simulation runs completed"
        return FAILED, "no simulation run completed"

    def _execution(self, plan: Plan, simulator: Any, image: str) -> Execution:
        """The plan's execution, started on its first call: its run records and the simulator revision."""
        for execution in self.executions:
            if execution.plan.version == plan.version:
                return execution
        if len(self.executions) >= MAX_PLANS:
            raise RunRefused(f"this task already executed {MAX_PLANS} plans, its limit; start a new task")
        used = {r.configuration for r in self.records}
        clash = [c["name"] for c in plan.data["configurations"] if c["name"] in used]
        if clash:
            raise RunRefused(f"configuration names {', '.join(clash)} were used by an earlier plan of this task; "
                             "propose this plan with new names")  # fmt: skip
        self.record_image(plan.simulator, image)
        records = [RunRecord(s.run_id, s.configuration, s.seed, s.params, plan_version=plan.version)
                   for s in plan.runs()]  # fmt: skip
        execution = Execution(plan, records)
        self.executions.append(execution)
        self.manifest.update(image=simulator.image_tag, image_id=image)
        self.manifest.update(plan_version=plan.version, simulator=plan.simulator, command=simulator.command())
        self.manifest["executed_plans"] = [e.plan.version for e in self.executions]
        revision_file = self.temp / "simulator_revision.txt"
        revision_file.parent.mkdir(parents=True, exist_ok=True)
        cached_export(self.runner, self.export_cache, image, simulator.revision_path_in_image, revision_file)
        self.manifest["simulator_revision"] = revision_file.read_text(encoding="utf-8").strip()
        revision_file.unlink()
        self.save_manifest()
        self.trace.event("workspace_prepared", plan_version=plan.version,
                         simulator_revision=self.manifest["simulator_revision"])  # fmt: skip
        return execution

    def _use_snapshot(self, plan: Plan) -> tuple[Path, str]:
        """The approved source snapshot, checked against its hash; the record keeps its diff and changed files."""
        sha = plan.source_snapshot
        assert sha is not None and self.record is not None
        try:
            snapshot = self.workspace.snapshot_path(sha)
        except SnapshotError as e:
            raise RunRefused(str(e)) from e
        files = plan.code_change["files"] if plan.code_change else []
        diff = self.record / CODE / f"snapshot-{sha[:12]}.diff"
        if not diff.exists():
            original = self.workspace.originals_dir / plan.simulator
            write_diff(original, snapshot, files, diff)
            save_snapshot(original, snapshot, files, diff.with_suffix(".tar.gz"))
        self.manifest.update(edited_files=files, source_snapshot=sha)
        self.trace.event("snapshot_used", files=files, source_sha256=sha)
        return snapshot, sha

    def _validate(self, execution: Execution, simulator: Any, edited: Path, source: str, script: str) -> bool:
        """Reuse validation raw output for this source and check it with this metric script."""
        plan = execution.plan
        if not execution.validation_records or execution.validation_records[0].source_sha256 != source:
            specs = [replace(s, run_id=f"validation-{plan.short_version}-{source[:8]}__seed-{s.seed}")
                     for s in plan.validation_runs()]
            execution.validation_records = [RunRecord(s.run_id, s.configuration, s.seed, s.params,
                                                      plan_version=plan.version, source_sha256=source) for s in specs]
            execution.validation = None
            jobs = zip(specs, execution.validation_records, strict=True)
            self._run_jobs([lambda s=s, r=r: self._run_one(s, r, edited, plan, simulator, script)
                            for s, r in jobs], plan)  # fmt: skip
        return self._check_saved_validation(execution, script)

    def _check_saved_validation(self, execution: Execution, script: str) -> bool:
        verdict = execution.validation
        if verdict and verdict["passed"] and verdict["metric_script"] == script:
            return True
        jobs = [lambda r=r: self._measure(r, execution.plan, script) for r in execution.validation_records
                if r.exit_code == 0 and r.metric_script != script]
        self._run_jobs(jobs, execution.plan)
        self.budget.check_time()
        self.check_cloud()
        passed = self._judge_validation(execution, script)
        self.check_cloud()
        self.budget.check_time()
        return passed

    def _judge_validation(self, execution: Execution, script: str) -> bool:
        """The check script's verdict on the validation runs and their current metrics, written to results.json.
        The check runs only when every validation run completed."""
        check = execution.plan.validation
        assert check is not None
        runs = execution.validation_records
        completed = [r for r in runs if r.status == "completed"]
        passed, kept = False, None
        if len(completed) != len(runs):
            failed = "; ".join(f"{r.run_id}: {r.error}" for r in runs if r.status != "completed")
            output = f"only {len(completed)} of {len(runs)} validation runs completed ({failed})"
        else:
            with self._lock:
                self.started_containers = True
            try:
                assert self.record is not None
                passed, output, kept = metric_scripts.check(
                    self, execution.plan.simulator, check["script"], {r.run_id: (self.record / "raw" / r.run_id, r.metrics) for r in runs})
            except MetricError as e:
                output = str(e)
        execution.validation = {"plan_version": execution.plan.version, "passed": passed, "output": output,
                                "check_script": kept, "metric_script": script, "n": len(completed),
                                "planned": len(runs), "source_sha256": runs[0].source_sha256 if runs else None,
                                "runs": [asdict(r) for r in runs]}  # fmt: skip
        self.write_results()
        self.manifest["validation_passed"] = passed
        self.trace.event("validation_finished", plan_version=execution.plan.version, passed=passed, n=len(completed),
                         planned=len(runs), check_script=kept, metric_script=script,
                         source_sha256=runs[0].source_sha256 if runs else None, output=output)  # fmt: skip
        return passed

    def _run_jobs(self, jobs: list[Callable[[], None]], plan: Plan) -> None:
        """Run jobs one by one, or up to the runner's `parallel_runs` at once (Modal), each after checking the
        limits and the approval. The first limit stops new jobs and ends the running ones (their sandboxes are
        removed), and is raised; so is a Ctrl-C, without waiting for the jobs in flight."""
        def guarded(job: Callable[[], None]) -> None:
            if stop.is_set():
                return
            with self._lock:
                self.budget.check_time()
                self.check_cloud()
            require_approval(self.record, plan.version)
            job()

        stop = threading.Event()
        workers = getattr(self.runner, "parallel_runs", 1)
        if workers <= 1:
            for job in jobs:
                guarded(job)
            return
        pool = ThreadPoolExecutor(max_workers=workers, thread_name_prefix=f"run-{self.task_id}")
        futures = [pool.submit(guarded, job) for job in jobs]
        try:
            for future in futures:
                future.result()
        except BaseException:
            stop.set()
            pool.shutdown(wait=False, cancel_futures=True)
            self._cleanup()  # ends the runs still in flight
            raise
        pool.shutdown(wait=True)

    def _run_one(self, spec: SimulationRunSpec, record: RunRecord, base: Path, plan: Plan, simulator: Any,
                 script: str) -> None:  # fmt: skip
        assert self.record is not None
        run_dir = self.workspace.root / "runs" / spec.run_id
        shutil.copytree(base, run_dir / "src")
        (run_dir / PARAMS_FILE).write_text(json.dumps({"params": spec.params, "seed": spec.seed}) + "\n",
                                           encoding="utf-8")  # fmt: skip

        timeout = min(plan.run_timeout_seconds, self.budget.remaining_seconds)
        limited_by_budget = timeout < plan.run_timeout_seconds
        self.trace.event("run_started", run_id=spec.run_id, plan_version=plan.version, seed=spec.seed,
                         params=spec.params, timeout_seconds=timeout)
        image = self.simulator_image(plan.simulator)
        keep = ("out", *(f"src/{name}" for name in simulator.rewritten_files))  # all a run needs to bring back
        try:
            outcome = self.runner.run(image, self.task_id, spec.run_id, run_dir, simulator.command(), timeout, keep)
        except RunnerError as e:
            # A sandbox that stopped under this run fails the run, not the task; a limit still stops the task.
            with self._lock:
                self.budget.check_time()
                self.check_cloud()
            record.status, record.error = "failed", f"the run's sandbox stopped before the run finished: {e}"
            self.trace.event("run_finished", run_id=spec.run_id, status="failed", exit_code=None,
                             duration_seconds=None, error=record.error)  # fmt: skip
            shutil.rmtree(run_dir, ignore_errors=True)
            return
        record.exit_code = outcome.exit_code
        record.duration_seconds = round(outcome.duration_seconds, 3)

        # The entrypoint wrote the parameters and seed into src/: that change is the run's diff, one section of
        # code/runs.diff.
        diff = diff_text(base, run_dir / "src", _changed(base, run_dir / "src"))
        with self._lock:
            (self.record / CODE).mkdir(exist_ok=True)
            with (self.record / RUNS_DIFF).open("a", encoding="utf-8") as f:
                f.write(f"### {spec.run_id}\n{diff}\n")
        record.diff_file = RUNS_DIFF
        raw_dir = self.record / "raw" / spec.run_id
        raw_dir.mkdir(parents=True)
        outputs = run_dir / OUTPUT_DIR
        for path in sorted(outputs.iterdir()) if outputs.is_dir() else []:
            if path.is_file():
                shutil.copyfile(path, raw_dir / path.name)
                record.raw_files.append(f"raw/{spec.run_id}/{path.name}")
        shutil.rmtree(run_dir)

        if outcome.timed_out:
            record.status, record.error = "timeout", f"exceeded {timeout:.0f}s"
        elif outcome.exit_code != 0:
            reason = _last_line(raw_dir / "stderr.txt")
            record.status, record.error = "failed", f"exit code {outcome.exit_code}" + (f": {reason}" if reason else "")
        self.trace.event("run_finished", run_id=spec.run_id, status=record.status if record.error else "ran",
                         exit_code=record.exit_code, duration_seconds=record.duration_seconds,
                         error=record.error)  # fmt: skip
        if outcome.timed_out and limited_by_budget:
            raise LimitReached("time", f"active runtime ran out during {spec.run_id}")
        if not record.error:
            metric_scripts.write_params(raw_dir, spec.params, spec.seed)
            record.raw_files.append(f"raw/{spec.run_id}/{metric_scripts.PARAMS_FILE}")
            self._measure(record, plan, script)
        with self._lock:
            self.check_cloud()

    def _measure(self, record: RunRecord, plan: Plan, script: str) -> None:
        """Compute a run's metrics with the metric script; a script failure fails the run, not the task."""
        with self._lock:
            self.metric_calls += 1
            name = f"metrics-{self.metric_calls}"
        self.started_containers = True
        try:
            assert self.record is not None
            values = metric_scripts.compute(self, plan.simulator, script, self.record / "raw" / record.run_id,
                                            plan.metrics, name)  # fmt: skip
            record.status, record.error, record.metrics = "completed", None, values
        except MetricError as e:
            record.status, record.error, record.metrics = "failed", f"metric script: {e}", {}
        record.metric_script = script
        self.trace.event("run_measured", run_id=record.run_id, status=record.status, metric_script=script,
                         metrics=record.metrics, error=record.error)  # fmt: skip

    def _cleanup(self) -> None:
        """Remove the task's containers. A failure is recorded, never raised, so the results still get written."""
        try:
            self.runner.cleanup(self.task_id)
        except Exception as e:  # noqa: BLE001 - partial results must survive a broken Docker daemon
            error = f"{type(e).__name__}: {e}"
            self.manifest["cleanup_error"] = error
            self.trace.event("cleanup_failed", error=error)

    def write_results(self) -> None:
        """Write results.json from the run records and validation verdicts so far; figures read it before the task
        ends."""
        if self.record is not None:
            write_json(self.record / RESULTS, {"runs": [asdict(r) for r in self.records],
                                               "validations": [e.validation for e in self.executions if e.validation]})

    def close(self, status: str, stop_reason: str) -> TaskResult:
        if self.started_containers:
            self._cleanup()
        self._charge_cloud()  # the last sandboxes, so the manifest's estimate is complete
        title = str(next(iter(reversed(self.plans.values()))).data.get("title")) if self.plans else "no plan"
        if self.folder is None and self.folder_name is not None:
            self._keep(title)  # a tuning task: kept whatever happened
        elif self.folder is None and self.session.keep_replies:
            self._keep(title, reply=True)
        self.manifest.update(
            status=status,
            stop_reason=stop_reason,
            active_seconds=round(self.budget.active_seconds, 3),
            waiting_seconds=round(self.budget.waiting_seconds, 3),
            pdf_parse_seconds=round(self.budget.parsing_seconds, 3),
            pdf_parses=self.pdf_parses,
            limits={"time_limit_seconds": self.budget.time_limit_seconds, "llm_call_limit": self.budget.llm_call_limit,
                    "cloud_limit_usd": self.budget.cloud_limit_usd},
            cloud_usd=round(self.budget.cloud_usd, 4),
            llm_calls=self.budget.llm_calls,
            plan_versions=list(self.plans),
        )
        self.save_manifest()
        self.write_results()
        if self.record is not None and self.executed is not None:  # the report links to the packed raw output
            try:
                raw_archive.pack(self.record)
            except OSError as e:  # the plain files stay
                print(f"! could not pack {self.record / raw_archive.RAW_DIR}: {e}", file=sys.stderr)
        plan = self.executed or (list(self.plans.values())[-1] if self.plans else None)
        report = write_report(self.folder, plan, self.records, self.manifest, self.summary,
                              [e.plan for e in self.executions], self.library, self.decisions)  # fmt: skip
        self.trace.event("task_finished", status=status, stop_reason=stop_reason,
                         active_seconds=self.budget.active_seconds, llm_calls=self.budget.llm_calls)  # fmt: skip
        self.trace.close()
        shutil.rmtree(self.temp, ignore_errors=True)
        memory = {name: (text() if callable(text) else text) for name, text in self.memory_files.items()
                  if name.startswith("history")}  # fmt: skip
        question = str(self.manifest.get("question") or (plan.data.get("question") if plan else "") or "")
        self.session.add(Entry(self.task_id, question, self.summary, status, stop_reason, self.folder,
                               str(self.manifest.get("model") or ""), f"{datetime.now():%H:%M}"))  # fmt: skip
        if self.folder is not None and self.folder.parent == self.session.dir:
            self.session.reindex()  # a kept task ended: later tasks can look it up
        result = TaskResult(self.task_id, self.folder, status, stop_reason, self.records, self.summary, report,
                            self.manifest, self.session.trace_file.path, memory, self.executed is not None)  # fmt: skip
        if self._own_session:  # the session's folder takes its title now, so the task folder moves with it
            final = self.session.close()
            result.folder = self.folder = self.session.entries[-1].folder
            result.trace_path = final / self.session.trace_file.path.name
        return result


def run_task(
    plan_path: Path,
    runner: Runner,
    decide: DecideFn,
    runs_root: Path = Path("runs"),
    budget: Budget | None = None,
    on_start: Callable[[Path], None] | None = None,
    on_event: Callable[[dict[str, Any]], None] | None = None,
    metric_script: Path | None = None,
    session: SessionFolder | None = None,
) -> TaskResult:
    """Review and run a hand-written plan file (milestone M1) with a metric script, by default the simulator's
    example in examples/metrics/. `on_event` receives every trace event."""
    plan = load_plan(plan_path)
    metric_script = metric_script or EXAMPLE_METRICS / f"{plan.simulator}.py"
    task = Task(runner, runs_root, budget, on_event=on_event, session=session, mode="plan_file",
                plan_file=str(plan_path), question=load_plan(plan_path).data.get("question", ""))  # fmt: skip
    if on_start:
        on_start(task.session.dir)
    plan_file = plan_path.read_bytes()
    task.on_keep.append(lambda record: (record / "plans" / f"plan{plan_path.suffix}").write_bytes(plan_file))
    status, stop_reason = FAILED, "unknown"
    try:
        task.simulator_image(plan.simulator)  # a missing image fails before the review, not after
        task.add_plan(plan)
        decision, _ = task.review(plan, decide)
        if decision != "approve":
            status, stop_reason = REJECTED, "plan rejected by researcher"
        else:
            script = task.workspace.root / SCRIPT
            script.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(metric_script, script)
            status, stop_reason = task.execute(plan)
    except KeyboardInterrupt:
        status, stop_reason = FAILED, "interrupted by researcher"
        raise
    except Exception as e:  # noqa: BLE001 - the report must still be written
        status, stop_reason = FAILED, f"{type(e).__name__}: {e}"
        task.trace.event("error", error=stop_reason)
    finally:
        result = task.close(status, stop_reason)
    return result


def _store_in_cache(out_dir: Path, cache: Path) -> bool:
    """Copy a finished parse into the cache; True once the cache holds it. Another task may store the same parse
    first; either copy is fine."""
    staging = cache.with_name(f".{cache.name}.{secrets.token_hex(4)}")
    try:
        shutil.copytree(out_dir, staging)
        staging.rename(cache)
    except OSError:
        shutil.rmtree(staging, ignore_errors=True)
    return (cache / "parse.json").exists()


def _changed(original_root: Path, run_root: Path) -> list[str]:
    """Files of the original tree whose content differs in the run's copy; build output is not compared."""
    return [p.relative_to(original_root).as_posix() for p in sorted(original_root.rglob("*"))
            if p.is_file() and (run_root / p.relative_to(original_root)).is_file()
            and p.read_bytes() != (run_root / p.relative_to(original_root)).read_bytes()]  # fmt: skip


def _last_line(path: Path) -> str:
    lines = path.read_text(encoding="utf-8", errors="replace").strip().splitlines() if path.is_file() else []
    return lines[-1][:300] if lines else ""


def _selection(plan: Plan, configurations: list[str] | None, seeds: list[int] | None) -> set[tuple[str, int]]:
    """The (configuration, seed) pairs a run_plan call asks for; RunRefused for any the plan does not have."""
    names = [c["name"] for c in plan.data["configurations"]]
    unknown = [c for c in configurations or [] if c not in names]
    if unknown:
        raise RunRefused(f"the plan has no configuration {', '.join(map(str, unknown))}; it has {', '.join(names)}")
    stray = [s for s in seeds or [] if s not in plan.data["seeds"]]
    if stray:
        raise RunRefused(f"the plan has no seed {', '.join(map(str, stray))}; it has {plan.data['seeds']}")
    return {(c, s) for c in (configurations or names) for s in (seeds or plan.data["seeds"])}
