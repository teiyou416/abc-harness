"""One task: its artifact directory, plan versions, approved execution, and final artifacts.

`run_task` drives a task from a hand-written plan file. The agent loop in
`agent.py` drives a task from a research question. Both use `Task` for
everything that touches the artifact directory.
"""

from __future__ import annotations

import difflib
import hashlib
import json
import platform
import secrets
import shutil
import statistics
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
from abc_harness.execution.limits import Budget, LimitReached
from abc_harness.execution.metrics import MetricError
from abc_harness.execution.report import write_json, write_report
from abc_harness.execution.results import publish, results_root
from abc_harness.execution.runner import Runner, RunnerError, RunOutcome
from abc_harness.execution.trace import Trace
from abc_harness.execution.trace_check import check_task
from abc_harness.execution.workspace import Workspace
from abc_harness.literature.pdf import (
    OUTPUT_FILE,
    PARSE_TIMEOUT_SECONDS,
    PARSER_IMAGE,
    ParseInfo,
    PdfError,
    figure_images,
)
from abc_harness.planning.approval import NotApproved, read_decisions, record_decision, require_approval
from abc_harness.planning.plan import Plan, SimulationRunSpec, canonical_json, load_plan
from abc_harness.simulators import OUTPUT_DIR, PARAMS_FILE, get_simulator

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
    source_sha256: str | None = None  # the edited source it ran, for a run on edited source


@dataclass
class Execution:
    """One approved plan this task ran: its records, and its validation check on the latest edited source."""

    plan: Plan
    records: list[RunRecord]
    validation_records: list[RunRecord] = field(default_factory=list)
    validation: dict[str, Any] | None = None
    validated_source: str | None = None  # the edited source's SHA-256 the check last passed on


class RunRefused(Exception):
    """A run_plan request outside what the task may run; the message goes back to the model."""


@dataclass
class TaskResult:
    task_id: str
    artifact_dir: Path
    status: str
    stop_reason: str
    runs: list[RunRecord]
    summary: str | None = None  # the agent's final answer, if it wrote one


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
        **manifest_fields: Any,
    ) -> None:
        self.runner = runner
        self.images: dict[str, str] = {}  # simulator name -> the image ID this task uses (simulator_image)
        self._lock = threading.RLock()  # parallel runs share the budget
        # A runner shared by the tasks of a chat counts its spend from its start; this task pays from here on.
        self._cloud_seen = getattr(runner, "spent_usd", 0.0)
        # Parsed PDFs, keyed by parser image and PDF content, shared by all tasks under runs_root.
        self.pdf_cache = pdf_cache or runs_root / ".cache" / "pdf"
        self.pdf_parses: list[dict[str, Any]] = []
        self.budget = budget or Budget()
        self.task_id = new_task_id()
        self.artifact_dir = runs_root / self.task_id
        self.artifact_dir.mkdir(parents=True)
        (self.artifact_dir / "plans").mkdir()
        self.trace = Trace(self.artifact_dir / "trace.jsonl", redact=redact, listener=on_event)
        self.plans: dict[str, Plan] = {}
        self.executions: list[Execution] = []  # the plans this task ran, in order (at most MAX_PLANS)
        self.summary: str | None = None
        self.sandbox_calls = 0
        self.figure_calls = 0
        self.metric_calls = 0
        self.workspace = Workspace(self.artifact_dir, runner)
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
        self.trace.event("task_started", task_id=self.task_id, **manifest_fields)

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
        """The image ID this task uses for a simulator: the one its image tag points to the first time the task
        asks, kept for the rest of the task, so the source the agent reads, the sandbox, and the runs share one
        image. Plans do not pin it; the manifest records it. Raises RunnerError when the image is missing."""
        if simulator_name not in self.images:
            self.images[simulator_name] = self.runner.image_info(get_simulator(simulator_name).image_tag)["image_id"]
        return self.images[simulator_name]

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
        """Keep, once per task, the ID and the versions file of an image the task ran: a simulator (at its first
        sandbox command or run, so never before approval), `plot`, or `pdf-parser` (at their first use). The versions file lists what the image holds (its Python and system packages and the
        simulator commit or model snapshot), so a result can be traced to its environment without pinning
        it. An image built before versions files existed gets no file, and the manifest says so."""
        images = self.manifest.setdefault("images", {})
        if name in images:
            return
        dest = self.artifact_dir / "images" / f"{name}.txt"
        dest.parent.mkdir(exist_ok=True)
        try:
            self.runner.export(image_id, VERSIONS_FILE, dest)
            versions = str(dest.relative_to(self.artifact_dir))
        except Exception:  # noqa: BLE001 - a missing record must not stop the task
            dest.unlink(missing_ok=True)
            versions = None
        images[name] = {"image_id": image_id, "versions": versions}
        write_json(self.artifact_dir / "manifest.json", self.manifest)

    def approved_plan(self) -> Plan | None:
        """The plan version the researcher's latest decision approved, if that decision was an approval."""
        decisions = read_decisions(self.artifact_dir)
        if not decisions or decisions[-1].decision != "approve":
            return None
        return self.plans.get(decisions[-1].plan_version)

    def original_source(self, simulator_name: str) -> Path:
        """The simulator source for reading, exported from the image its tag points to now."""
        image = self.simulator_image(simulator_name)
        self.started_containers = True
        return self.workspace.original(simulator_name, image)

    def sandbox(self, plan: Plan, command: str, timeout_seconds: float) -> tuple[RunOutcome, str]:
        """Sandbox exec for an approved plan with permitted edits. Returns (outcome, saved log path)."""
        require_approval(self.artifact_dir, plan.version)
        assert plan.permitted_paths
        image = self.simulator_image(plan.simulator)
        self.record_image(plan.simulator, image)
        edited = self.workspace.edited(plan.simulator, image)
        self.sandbox_calls += 1
        name = f"sandbox-{self.sandbox_calls}"
        self.check_cloud()
        timeout = min(timeout_seconds, self.budget.remaining_seconds)
        self.started_containers = True
        self.trace.event("sandbox_started", call=self.sandbox_calls, command=command, timeout_seconds=timeout)
        outcome = self.runner.sandbox(image, self.task_id, name, edited, self.workspace.scratch_dir,
                                      command, timeout)  # fmt: skip
        log = Path("sandbox") / f"{self.sandbox_calls:03d}.log"
        (self.artifact_dir / log).parent.mkdir(exist_ok=True)
        status = "timed out" if outcome.timed_out else f"exit code {outcome.exit_code}"
        (self.artifact_dir / log).write_text(f"$ {command}\n{outcome.output}\n[{status}, "
                                             f"{outcome.duration_seconds:.1f}s]\n", encoding="utf-8")  # fmt: skip
        self.trace.event("sandbox_finished", call=self.sandbox_calls, exit_code=outcome.exit_code,
                         timed_out=outcome.timed_out, duration_seconds=round(outcome.duration_seconds, 3),
                         log=str(log), output_tail=outcome.output[-2000:])  # fmt: skip
        if outcome.timed_out and timeout < timeout_seconds:
            raise LimitReached("time", f"active runtime ran out during sandbox command {self.sandbox_calls}")
        self.check_cloud()
        return outcome, str(log)

    def cached_pdf_output(self, pdf: Path) -> Path | None:
        """The parser output of an earlier parse of this PDF's bytes by the current parser image, if any."""
        try:
            image_id = self.runner.image_info(PARSER_IMAGE)["image_id"]
            digest = hashlib.sha256(pdf.read_bytes()).hexdigest()
        except (RunnerError, OSError):
            return None
        cache = self.pdf_cache / image_id.removeprefix("sha256:")[:16] / digest
        return cache if (cache / "parse.json").exists() else None

    def convert_pdf(self, pdf: Path, out_dir: Path) -> ParseInfo:
        """Parse a PDF with the PDF parser image, or reuse an earlier parse of the same bytes by the same image.

        The parse runs outside the active-runtime budget, under its own timeout. Raises PdfError.
        """
        try:
            image_id = self.runner.image_info(PARSER_IMAGE)["image_id"]
        except RunnerError as e:
            raise PdfError(f"the PDF parser image {PARSER_IMAGE} is missing; run `abc-harness image build`") from e
        self.record_image("pdf-parser", image_id)
        digest = hashlib.sha256(pdf.read_bytes()).hexdigest()
        cache = self.pdf_cache / image_id.removeprefix("sha256:")[:16] / digest
        rel_pdf = _relative(pdf, self.artifact_dir)
        if (cache / "parse.json").exists():
            shutil.copytree(cache, out_dir, dirs_exist_ok=True)
            meta = json.loads((cache / "parse.json").read_text(encoding="utf-8"))
            info = ParseInfo(image_id, meta["revision"], meta["seconds"], True, digest)
        else:
            info = self._parse_pdf(pdf, rel_pdf, out_dir, image_id, digest)
            _store_in_cache(out_dir, cache)
        record = {"pdf": rel_pdf, "sha256": digest, "image_id": image_id, "revision": info.revision,
                  "seconds": round(info.seconds, 3), "cached": info.cached}  # fmt: skip
        self.pdf_parses.append(record)
        self.trace.event("pdf_parse_finished", **record)
        return info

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
        log = _relative(out_dir / "parser.log", self.artifact_dir)
        error = None
        if outcome.timed_out:
            error = f"the PDF parser did not finish within {PARSE_TIMEOUT_SECONDS // 60} minutes"
        elif outcome.exit_code != 0 or not (out_dir / OUTPUT_FILE).exists():
            error = f"the PDF parser failed (exit code {outcome.exit_code}); see task/{log}"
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
        """Store a proposed plan version under plans/ so every version stays inspectable."""
        self.plans[plan.version] = plan
        path = self.artifact_dir / "plans" / f"{plan.short_version}.json"
        path.write_text(canonical_json(plan.data) + "\n", encoding="utf-8")
        self.trace.event("plan_proposed", plan_version=plan.version, runs=len(plan.runs()),
                         validation_runs=len(plan.validation_runs()))  # fmt: skip

    def review(self, plan: Plan, decide: DecideFn) -> tuple[str, str]:
        """Show a plan to the researcher, outside the active-runtime budget, and record the decision."""
        self.trace.event("human_wait_started", reason="plan_review", plan_version=plan.version)
        with self.budget.waiting_for_human():
            decision, comment = decide(plan)
        decided_by = getattr(decide, "decided_by", "researcher")
        record_decision(self.artifact_dir, plan.version, decision, comment, decided_by)
        self.trace.event("plan_decision", plan_version=plan.version, decision=decision, comment=comment,
                         decided_by=decided_by)  # fmt: skip
        return decision, comment

    def execute(self, plan: Plan, configurations: list[str] | None = None,
                seeds: list[int] | None = None) -> tuple[str, str]:  # fmt: skip
        """Run the selected simulation runs of an approved plan that have not run yet: the cross product of
        `configurations` and `seeds`, all of the plan when they are None. Returns the task's (status, reason)
        over every plan it executed.

        Nothing runs twice. Every call first measures again, with the current metric script, the runs an older
        script measured, so all values come from one script. For a plan with permitted edits it saves the
        diff of the edited source and runs the validation check whenever that source differs from the one
        the check last passed on, so a check always gates the code that runs. A task executes at most
        MAX_PLANS plan versions; a later plan's configuration names must differ from the earlier ones'."""
        require_approval(self.artifact_dir, plan.version)
        if plan.legacy:
            raise RunRefused("this plan is from before metric scripts and cannot run again")
        selected = _selection(plan, configurations, seeds)
        script = metric_scripts.snapshot(self)  # no script, no run
        simulator = get_simulator(plan.simulator)
        image = self.simulator_image(plan.simulator)
        execution = self._execution(plan, simulator, image)
        self.started_containers = True
        original = self.workspace.original(plan.simulator, image)
        self.manifest["metric_script"] = script
        try:
            self._remeasure(script)
            edited, source = None, None
            if plan.permitted_paths:
                edited, source = self._freeze_edits(plan, image)
                if execution.validated_source != source:
                    failure = self._validate(execution, simulator, edited, source, script)
                    if failure:
                        return FAILED, failure
            jobs = [(spec, record, edited if spec.edited and edited is not None else original)
                    for spec, record in zip(plan.runs(), execution.records, strict=True)
                    if record.status == "missing" and (spec.configuration, spec.seed) in selected]  # fmt: skip
            for _, record, base in jobs:
                record.source_sha256 = source if base is edited else None
            self._run_jobs([lambda j=job: self._run_one(*j, plan, simulator, script) for job in jobs], plan)
        except LimitReached as e:
            self.trace.event("limit_reached", limit=e.limit, detail=str(e))
            self._cleanup()
            return STOPPED, str(e)
        return self._overall()

    def status(self) -> tuple[str, str]:
        """The task's status over every plan it ran so far."""
        return self._overall()

    def _overall(self) -> tuple[str, str]:
        """The task's status over every run of every plan it executed: a run never started counts as missing."""
        records = self.records
        completed = sum(r.status == "completed" for r in records)
        if completed == len(records):
            return COMPLETED, "all planned simulation runs completed"
        if completed:
            return PARTIAL, f"{completed} of {len(records)} simulation runs completed"
        return FAILED, "no simulation run completed"

    def _execution(self, plan: Plan, simulator: Any, image: str) -> Execution:
        """The plan's execution, started on its first call: records, plan.json, and the simulator revision."""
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
        (self.artifact_dir / "plan.json").write_text(canonical_json(plan.data) + "\n", encoding="utf-8")
        self.manifest.update(image=simulator.image_tag, image_id=image)
        self.manifest.update(plan_version=plan.version, simulator=plan.simulator, command=simulator.command())
        self.manifest["executed_plans"] = [e.plan.version for e in self.executions]
        revision_file = self.artifact_dir / "simulator_revision.txt"
        self.runner.export(image, simulator.revision_path_in_image, revision_file)
        self.manifest["simulator_revision"] = revision_file.read_text(encoding="utf-8").strip()
        self.trace.event("workspace_prepared", plan_version=plan.version,
                         simulator_revision=self.manifest["simulator_revision"])  # fmt: skip
        return execution

    def _freeze_edits(self, plan: Plan, image: str) -> tuple[Path, str]:
        """Check and record the edited source as it is now: only permitted files changed, the diff saved under
        its hash. Returns (the edited tree, its SHA-256)."""
        edited = self.workspace.edited(plan.simulator, image)
        changed = self.workspace.changed_files(plan.simulator)
        outside = [f for f in changed if f not in plan.permitted_paths]
        if outside:
            raise NotApproved(f"the edited source changes files the approved plan does not permit: "
                              f"{', '.join(outside)}")  # fmt: skip
        source = _tree_sha256(edited)
        diff = self.artifact_dir / "changes" / "edits.diff"
        self.workspace.save_diff(plan.simulator, diff)
        shutil.copyfile(diff, diff.with_name(f"edits-{source[:12]}.diff"))
        self.manifest["edited_files"] = changed
        self.trace.event("edits_frozen", files=changed, source_sha256=source)
        return edited, source

    def _validate(self, execution: Execution, simulator: Any, edited: Path, source: str, script: str) -> str | None:
        """Run the plan's validation check on the edited source with this SHA-256, and judge it on the current
        metrics. Returns why it failed, or None if it passed."""
        plan = execution.plan
        check = plan.validation
        assert check is not None
        specs = [replace(s, run_id=f"validation-{source[:8]}__seed-{s.seed}") for s in plan.validation_runs()]
        ran = execution.validation_records and execution.validation_records[0].source_sha256 == source
        if not ran:  # the same source failed before: judge its runs again, do not rerun them
            execution.validation_records = [RunRecord(s.run_id, s.configuration, s.seed, s.params,
                                                      plan_version=plan.version, source_sha256=source)
                                            for s in specs]  # fmt: skip
            for spec, record in zip(specs, execution.validation_records, strict=True):
                self.budget.check_time()
                require_approval(self.artifact_dir, plan.version)
                self._run_one(spec, record, edited, plan, simulator, script)
        passed = self._judge_validation(execution, script)
        if passed:
            execution.validated_source = source
            return None
        values = [r for r in execution.validation_records if r.status == "completed"]
        if len(values) != len(specs):
            failed = [f"{r.run_id}: {r.error}" for r in execution.validation_records if r.status != "completed"]
            return (f"validation check failed: only {len(values)} of {len(specs)} validation runs completed "
                    f"({'; '.join(failed)}); no configuration was run")  # fmt: skip
        mean = execution.validation["mean"] if execution.validation else None
        return (f"validation check failed: mean {check['metric']} {mean:.6g} is outside "
                f"{check['expected']} ± {check['tolerance']}; no configuration was run")  # fmt: skip

    def _judge_validation(self, execution: Execution, script: str) -> bool:
        """The check's verdict on the validation runs' current metrics, written to validation.json."""
        check = execution.plan.validation
        assert check is not None
        runs = execution.validation_records
        values = [r.metrics[check["metric"]] for r in runs if r.status == "completed" and check["metric"] in r.metrics]
        mean = statistics.fmean(values) if values else None
        passed = len(values) == len(runs) and mean is not None and abs(mean - check["expected"]) <= check["tolerance"]
        execution.validation = {"plan_version": execution.plan.version, "passed": passed, "metric": check["metric"],
                                "mean": mean, "n": len(values), "planned": len(runs), "expected": check["expected"],
                                "tolerance": check["tolerance"], "metric_script": script,
                                "source_sha256": runs[0].source_sha256 if runs else None,
                                "runs": [asdict(r) for r in runs]}  # fmt: skip
        write_json(self.artifact_dir / "validation.json", execution.validation)
        self.manifest["validation_passed"] = passed
        self.trace.event("validation_finished", plan_version=execution.plan.version, passed=passed, mean=mean,
                         n=len(values), expected=check["expected"], tolerance=check["tolerance"])  # fmt: skip
        return passed

    def _remeasure(self, script: str) -> None:
        """Measure again, with the current script, every run whose simulator exited 0 under an older script, and
        judge again a validation check whose runs it measured."""
        stale = [r for e in self.executions for r in [*e.validation_records, *e.records]
                 if r.exit_code == 0 and r.metric_script is not None and r.metric_script != script]  # fmt: skip
        if not stale:
            return
        self.trace.event("remeasure_started", metric_script=script, runs=len(stale))
        self._run_jobs([lambda r=r: self._measure(r, self.plans[r.plan_version], script) for r in stale],
                       self.executions[-1].plan)  # fmt: skip
        for execution in self.executions:
            if any(r in stale for r in execution.validation_records) and self._judge_validation(execution, script):
                execution.validated_source = execution.validation_records[0].source_sha256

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
            require_approval(self.artifact_dir, plan.version)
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
        run_dir = self.artifact_dir / "workspace" / "runs" / spec.run_id
        shutil.copytree(base, run_dir / "src")
        (run_dir / PARAMS_FILE).write_text(json.dumps({"params": spec.params, "seed": spec.seed}) + "\n",
                                           encoding="utf-8")  # fmt: skip

        timeout = min(plan.run_timeout_seconds, self.budget.remaining_seconds)
        limited_by_budget = timeout < plan.run_timeout_seconds
        self.trace.event("run_started", run_id=spec.run_id, plan_version=plan.version, seed=spec.seed,
                         params=spec.params, timeout_seconds=timeout)
        image = self.simulator_image(plan.simulator)
        outcome = self.runner.run(image, self.task_id, spec.run_id, run_dir, simulator.command(), timeout)
        record.exit_code = outcome.exit_code
        record.duration_seconds = round(outcome.duration_seconds, 3)

        # The entrypoint wrote the parameters and seed into src/: that change is the run's diff.
        diff_path = self.artifact_dir / "changes" / f"{spec.run_id}.diff"
        record.diff_file = _save_diff(base, run_dir / "src", _changed(base, run_dir / "src"), diff_path)
        raw_dir = self.artifact_dir / "raw" / spec.run_id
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
            values = metric_scripts.compute(self, script, self.artifact_dir / "raw" / record.run_id, plan.metrics, name)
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
        """Write results.json from the run records so far; figures read it before the task ends."""
        write_json(self.artifact_dir / "results.json", [asdict(r) for r in self.records])

    def close(self, status: str, stop_reason: str) -> TaskResult:
        if self.started_containers:
            self._cleanup()
        self._charge_cloud()  # the last sandboxes, so the manifest's estimate is complete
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
        write_json(self.artifact_dir / "manifest.json", self.manifest)
        self.write_results()
        plan = self.executed or (list(self.plans.values())[-1] if self.plans else None)
        write_report(self.artifact_dir, plan, self.records, self.manifest, self.summary,
                     [e.plan for e in self.executions])  # fmt: skip
        self.trace.event("task_finished", status=status, stop_reason=stop_reason,
                         active_seconds=self.budget.active_seconds, llm_calls=self.budget.llm_calls)  # fmt: skip
        self.trace.close()
        if self.executed is not None:
            self._check_evidence()
            try:
                publish(self.artifact_dir, results_root(self.artifact_dir.parent))
            except OSError as e:  # a convenience copy; the task and its evidence are complete without it
                print(f"! could not copy the results to {results_root(self.artifact_dir.parent)}: {e}", file=sys.stderr)
        return TaskResult(self.task_id, self.artifact_dir, status, stop_reason, self.records, self.summary)

    def _check_evidence(self) -> None:
        """Run `trace check` on the closed task and keep its verdict in trace_check.json.

        Only a task that executed a plan has evidence to check. The check reads the finished artifacts and
        changes none of them; a failure of the check itself is recorded, never raised.
        """
        try:
            code, lines = check_task(self.artifact_dir)
        except (ArithmeticError, AttributeError, LookupError, OSError, TypeError, ValueError) as e:
            # check_task reports unreadable evidence itself; this keeps a checker bug from failing an ended task
            code, lines = 3, [f"ERROR: the check itself failed: {type(e).__name__}: {e}"]
        verdict = {0: "PASS", 1: "FAIL", 2: "INSUFFICIENT"}.get(code, "ERROR")
        write_json(self.artifact_dir / "trace_check.json", {
            "verdict": verdict, "exit_code": code, "lines": lines,
            "checked_at": datetime.now().astimezone().isoformat(timespec="seconds"),
            "rerun": "uv run abc-harness trace check <this directory>",
        })  # fmt: skip


def run_task(
    plan_path: Path,
    runner: Runner,
    decide: DecideFn,
    runs_root: Path = Path("runs"),
    budget: Budget | None = None,
    on_start: Callable[[Path], None] | None = None,
    on_event: Callable[[dict[str, Any]], None] | None = None,
    metric_script: Path | None = None,
) -> TaskResult:
    """Review and run a hand-written plan file (milestone M1) with a metric script, by default the simulator's
    example in examples/metrics/. `on_event` receives every trace event."""
    plan = load_plan(plan_path)
    metric_script = metric_script or EXAMPLE_METRICS / f"{plan.simulator}.py"
    task = Task(runner, runs_root, budget, on_event=on_event, mode="plan_file", plan_file=str(plan_path))
    if on_start:
        on_start(task.artifact_dir)
    shutil.copyfile(plan_path, task.artifact_dir / "plan.toml")
    status, stop_reason = FAILED, "unknown"
    try:
        task.simulator_image(plan.simulator)  # a missing image fails before the review, not after
        task.add_plan(plan)
        decision, _ = task.review(plan, decide)
        if decision != "approve":
            status, stop_reason = REJECTED, "plan rejected by researcher"
        else:
            script = task.workspace.root / metric_scripts.SCRIPT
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


def _relative(path: Path, root: Path) -> str:
    try:
        return str(path.resolve().relative_to(root.resolve()))
    except ValueError:
        return str(path)


def _store_in_cache(out_dir: Path, cache: Path) -> None:
    """Copy a finished parse into the cache. Another task may store the same parse first; either copy is fine."""
    staging = cache.with_name(f".{cache.name}.{secrets.token_hex(4)}")
    shutil.copytree(out_dir, staging)
    try:
        staging.rename(cache)
    except OSError:
        shutil.rmtree(staging, ignore_errors=True)


def _changed(original_root: Path, run_root: Path) -> list[str]:
    """Files of the original tree whose content differs in the run's copy; build output is not compared."""
    return [p.relative_to(original_root).as_posix() for p in sorted(original_root.rglob("*"))
            if p.is_file() and (run_root / p.relative_to(original_root)).is_file()
            and p.read_bytes() != (run_root / p.relative_to(original_root)).read_bytes()]  # fmt: skip


def _last_line(path: Path) -> str:
    lines = path.read_text(encoding="utf-8", errors="replace").strip().splitlines() if path.is_file() else []
    return lines[-1][:300] if lines else ""


def _save_diff(original_root: Path, changed_root: Path, files: list[str], dest: Path) -> str:
    dest.parent.mkdir(parents=True, exist_ok=True)
    chunks = []
    for rel in files:
        before = (original_root / rel).read_text(encoding="utf-8").splitlines(keepends=True)
        after = (changed_root / rel).read_text(encoding="utf-8").splitlines(keepends=True)
        chunks.extend(difflib.unified_diff(before, after, f"a/src/{rel}", f"b/src/{rel}"))
    dest.write_text("".join(chunks), encoding="utf-8")
    return str(dest.relative_to(dest.parents[1]))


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


def _tree_sha256(root: Path) -> str:
    """One hash of every file's path and content under root."""
    digest = hashlib.sha256()
    for path in sorted(p for p in root.rglob("*") if p.is_file()):
        digest.update(path.relative_to(root).as_posix().encode() + b"\0" + path.read_bytes() + b"\0")
    return digest.hexdigest()
