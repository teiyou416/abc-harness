"""Audit a saved task without executing its code, calling a model, or rewriting its artifacts."""
from __future__ import annotations

import json
import math
import statistics
from collections import defaultdict
from pathlib import Path
from typing import Any

from abc_harness.execution.report import executed_plans, format_value, metric_columns
from abc_harness.execution.trace import read_trace
from abc_harness.planning.approval import read_decisions
from abc_harness.planning.plan import Plan


class Findings:
    """PASS, FAIL, and INSUFFICIENT set the exit code."""

    def __init__(self) -> None:
        self.lines: list[str] = []
        self.status: set[str] = set()

    def add(self, status: str, message: str) -> None:
        self.status.add(status)
        self.lines.append(f"{status}: {message}")


def _order(root: Path, plans: list[Plan], events: list[dict[str, Any]], findings: Findings) -> set[str]:
    by_version = {p.version: p for p in plans}
    config_ids = {p.version: {s.run_id for s in p.runs()} for p in plans}
    decisions = [(d.plan_version, d.decision) for d in read_decisions(root)]
    traced: list[tuple[str, str]] = []
    approved: dict[str, bool] = {}
    passed: dict[str | None, bool] = {}  # plan version -> its latest validation verdict
    starts: set[str] = set()
    unversioned = 0
    issues_before = len(findings.lines)
    for i, event in enumerate(events, 1):
        kind = event["event"]
        if kind == "plan_decision":
            traced.append((event["plan_version"], event["decision"]))
            approved[event["plan_version"]] = event["decision"] == "approve"
        elif kind == "validation_finished":
            version = event.get("plan_version") or (plans[0].version if len(plans) == 1 else None)
            passed[version] = event["passed"]
        elif kind == "run_started":
            rid, version = event["run_id"], event.get("plan_version")
            where = f"trace.jsonl event {i} ({rid})"
            starts.add(rid)
            if not traced:
                findings.add("INSUFFICIENT", f"{where}: no prior plan decision in trace")
            if not version or not plans:
                unversioned += 1
                continue
            if not approved.get(version):
                findings.add("FAIL", f"{where}: no decision before it approves this plan")
            plan = by_version.get(version)
            if plan is None or (rid not in config_ids[version] and not rid.startswith("validation")):
                findings.add("FAIL", f"{where}: run does not match an executed plan")
            elif plan.validation and rid in config_ids[version] and passed.get(version) is not True:
                findings.add("FAIL" if passed.get(version) is False else "INSUFFICIENT",
                             f"{where}: no prior passing validation")  # fmt: skip
    if unversioned:
        findings.add("INSUFFICIENT", f"trace.jsonl: {unversioned} run start(s) without a plan version, or no plan.json")
    if traced != decisions:
        findings.add("FAIL" if decisions and traced else "INSUFFICIENT",
                     "approvals.jsonl and trace.jsonl do not corroborate the same decisions")
    if len(findings.lines) == issues_before:
        findings.add("PASS", f"trace.jsonl and approvals.jsonl: {len(starts)} recorded starts checked")
    return starts


def _table(report: str, heading: str) -> list[list[str]]:
    """Read the first Markdown table in the named report section."""
    sections = report.split(f"\n## {heading}\n")
    if len(sections) != 2:
        raise ValueError(f"report.md: missing or ambiguous {heading} section")
    section = sections[1].split("\n## ", 1)[0]
    rows = [line.strip("|").split(" | ") for line in section.splitlines() if line.startswith("|")]
    if len(rows) < 2:
        raise ValueError(f"report.md: missing {heading} table")
    return [[cell.strip() for cell in row] for row in rows]


def _metrics(root: Path, plans: list[Plan], records: list[dict[str, Any]], starts: set[str],
             findings: Findings) -> None:  # fmt: skip
    """results.json against plan.json and report.md: every planned run, the kept metric script behind each value,
    and the report's tables. Values are not recomputed: that needs the plot image (see the report's Reproduce)."""
    expected = {s.run_id: s for p in plans for s in p.runs()}
    metrics = metric_columns(plans)
    rows = {r["run_id"]: r for r in records}
    if len(rows) != len(records) or rows.keys() != expected.keys():
        findings.add("FAIL", "results.json: run IDs differ from the executed plans")
        return
    report = (root / "report.md").read_text(encoding="utf-8")
    detail = _table(report, "Simulation runs")
    totals = _table(report, "Results")
    if (detail[0] != ["Run", "Status", *metrics, "Raw output", "Changes"]
            or totals[0] != ["Configuration", *metrics]):
        findings.add("INSUFFICIENT", "report.md: unrecognized metric table columns")
        return
    cells = {r[0]: r[2:-2] for r in detail[2:]}
    if len(cells) != len(detail[2:]) or cells.keys() != expected.keys():
        findings.add("FAIL", "report.md: simulation run rows differ from the executed plans")
        return
    values: defaultdict[tuple[str, str], list[float]] = defaultdict(list)
    count = 0
    before = len(findings.lines)
    for rid, spec in expected.items():
        row = rows[rid]
        if len(cells[rid]) != len(metrics):
            findings.add("INSUFFICIENT", f"report.md: malformed row for {rid}")
            continue
        if row["status"] not in {"missing", "completed", "timeout", "failed"}:
            findings.add("FAIL", f"results.json: invalid status for {rid}")
        if set(row["metrics"]) - set(next(p for p in plans if spec in p.runs()).metrics):
            findings.add("FAIL", f"results.json: unplanned metrics for {rid}")
        if row["status"] == "missing" and rid in starts:
            findings.add("FAIL", f"results.json: {rid} marked missing after recorded start")
        if row["status"] != "missing" and rid not in starts:
            findings.add("INSUFFICIENT", f"trace.jsonl: no start for {rid}")
        lost = [f for f in row.get("raw_files", []) if not (root / f).is_file()]
        if lost:
            findings.add("INSUFFICIENT", f"raw/: {rid} lacks {', '.join(lost)}")
        if row["metrics"] and not (row.get("metric_script") and (root / row["metric_script"]).is_file()):
            findings.add("FAIL", f"results.json: {rid} has metrics but no kept metric script")
        for idx, name in enumerate(metrics):
            where = f"{rid}/{name}"
            value = row["metrics"].get(name)
            if row["status"] != "completed" or value is None:
                if value is not None or cells[rid][idx] != "-":
                    findings.add("FAIL", f"{where}: unexpected measurement in results.json or report.md")
                continue
            if isinstance(value, bool) or not isinstance(value, (float, int)) or not math.isfinite(value):
                findings.add("FAIL", f"{where}: results.json holds no finite number ({value!r})")
                continue
            count += 1
            values[spec.configuration, name].append(value)
            if cells[rid][idx] != format_value(value):
                findings.add("FAIL", f"{where}: report.md differs from results.json ({value})")
    groups = {c["name"] for p in plans for c in p.data["configurations"]}
    if {r[0] for r in totals[2:]} != groups or len(totals[2:]) != len(groups):
        findings.add("FAIL", "report.md: Results configurations differ from the executed plans")
    for row in totals[2:]:
        for name, cell in zip(metrics, row[1:], strict=True):
            vs = values[row[0], name]
            expected_cell = "no data"
            if vs:
                mean = format_value(statistics.fmean(vs))
                sd = f" ± {format_value(statistics.stdev(vs))}" if len(vs) > 1 else ""
                expected_cell = f"{mean}{sd} (n={len(vs)})"
            if cell != expected_cell:
                findings.add("FAIL", f"report.md Results: {row[0]}/{name}: expected {expected_cell}, found {cell}")
    if len(findings.lines) == before:
        findings.add("PASS", f"results.json and report.md: {count} measurements checked against their metric scripts")


def check_task(root: Path) -> tuple[int, list[str]]:
    findings = Findings()
    try:
        events = read_trace(root / "trace.jsonl")
        if not events or events[-1]["event"] != "task_finished":
            findings.add("INSUFFICIENT", "trace.jsonl: no final task_finished event")
        plans = executed_plans(root)
        starts = _order(root, plans, events, findings)
        records = json.loads((root / "results.json").read_text(encoding="utf-8"))
        manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
        if manifest.get("test_double"):
            findings.lines.append("NOTE: measurements come from a test double.")
        if plans:
            finished = {e["run_id"]: e["status"] for e in events if e["event"] in ("run_finished", "run_measured")
                        and e["status"] != "ran"}  # the last word on each run: its finish, or its latest measurement
            for row in records:
                rid = row["run_id"]
                if rid in finished and finished[rid] != row["status"]:
                    findings.add("FAIL", f"{rid}: trace.jsonl and results.json disagree on run status")
                elif rid not in finished and row["status"] != "missing":
                    findings.add("INSUFFICIENT", f"trace.jsonl: no finish for {rid}")
            _metrics(root, plans, records, starts, findings)
        elif starts or records or not events or events[-1].get("status") not in {"rejected", "not_executed"}:
            findings.add("INSUFFICIENT", "plan.json: no executed plan to verify")
        else:
            findings.add("PASS", "results.json: no simulation measurements to verify")
    except (OSError, ValueError, KeyError, TypeError, AttributeError, IndexError) as exc:
        findings.add("INSUFFICIENT", f"missing or unreadable task evidence: {exc}")
    code = 1 if "FAIL" in findings.status else 2 if "INSUFFICIENT" in findings.status else 0
    return code, findings.lines
