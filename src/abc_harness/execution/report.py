"""Writes `report.md` at the top of a task folder: what was planned, what ran, and what was measured.

Every number in the report comes from `record/results.json`, and every row links to
the raw output it was computed from (AGENTS.md hard rule 6). The agent's final answer
is its "Agent summary" section. A task that was not kept gets the same text, held in
memory for the session.
"""

from __future__ import annotations

import statistics
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from abc_harness.execution.task import RunRecord

from abc_harness.execution import raw_archive
from abc_harness.execution.figures import load_index
from abc_harness.execution.money import usd_in_jpy
from abc_harness.execution.record import RECORD, read_json
from abc_harness.literature.library import Library
from abc_harness.planning.approval import Decision
from abc_harness.planning.plan import Plan, load_plan

SUMMARY_HEADING = "## Agent summary"
ANSWER_START = "<!-- agent answer -->"  # marks where the answer begins and ends, since it may hold ## headings
ANSWER_END = "<!-- end of agent answer -->"


def final_answer(report: str) -> tuple[str, str]:
    """(the agent's final answer, the report without it), from the markers around the answer. A report without
    them falls back to split_summary, which cannot tell where an answer with its own level-two heading ends."""
    start, end = report.find(ANSWER_START), report.find(ANSWER_END)
    if start < 0 or end < start:
        return split_summary(report)
    answer = report[start + len(ANSWER_START):end].strip()
    return answer, report[:start] + report[end + len(ANSWER_END):]


def split_summary(report: str) -> tuple[str, str]:
    """(the Agent summary section, the report without it)."""
    start = report.find(SUMMARY_HEADING)
    if start < 0:
        return "", report
    end = report.find("\n## ", start + len(SUMMARY_HEADING))
    end = len(report) if end < 0 else end
    return report[start + len(SUMMARY_HEADING):end], report[:start] + report[end:]


def format_value(value: float) -> str:
    return f"{value:.4f}" if abs(value) < 1 else f"{value:.1f}"


def executed_plans(folder: Path) -> list[Plan]:
    """The plans a task folder ran, in order."""
    versions = (read_json(folder / RECORD / "manifest.json") or {}).get("executed_plans") or []
    return [load_plan(folder / RECORD / "plans" / f"{v[:12]}.json") for v in versions]


def metric_columns(plans: list[Plan]) -> list[str]:
    """Every metric of the plans, each once, in plan order: the report's metric columns."""
    return list(dict.fromkeys(m for p in plans for m in p.metrics))


def write_report(
    folder: Path | None,
    plan: Plan | None,
    records: list[RunRecord],
    manifest: dict[str, Any],
    summary: str | None = None,
    plans: list[Plan] | None = None,
    library: Library | None = None,
    decisions: list[Decision] | None = None,
) -> str:
    """Write `folder/report.md` (only the text, for a task without a folder) and return it. `plan` is the one the
    task ran last (or proposed last); `plans` every plan it ran, if more than one; `library` the papers the task
    read, for its citations."""
    record = folder / RECORD if folder is not None else None
    text = (_planless_report(manifest, summary) if plan is None or record is None
            else _report(folder, record, plan, records, manifest, summary, plans, library, decisions or []))
    if folder is not None:
        (folder / "report.md").write_text(text, encoding="utf-8")
    return text


def _answer(summary: str) -> list[str]:
    return [SUMMARY_HEADING, "", ANSWER_START, summary.strip(), ANSWER_END, ""]


def _report(folder: Path, record: Path, plan: Plan, records: list[RunRecord], manifest: dict[str, Any],
            summary: str | None, plans: list[Plan] | None, library: Library | None,
            decisions: list[Decision]) -> str:  # fmt: skip
    lines = [
        f"# {plan.data['title']}",
        "",
        f"- Task: `{manifest['task_id']}`",
        f"- Status: **{manifest['status']}** ({manifest['stop_reason']})",
        f"- Plan version: `{plan.version}`" + (
            f" (the last of {len(plans)} plans this task ran: " + ", ".join(f"`{p.short_version}`" for p in plans) + ")"
            if plans and len(plans) > 1 else ""),
        f"- Simulator: {plan.simulator} at `{manifest.get('simulator_revision', 'not prepared')}`",
        f"- Execution image: `{manifest.get('image_id', 'not used')}` (built as `{manifest.get('image', '-')}`)",
        (
            f"- Active runtime: {manifest['active_seconds']:.1f}s; "
            f"waiting for the researcher: {manifest['waiting_seconds']:.1f}s"
        ),
    ]
    lines += _pdf_parse_line(manifest)
    lines += _approver_line(decisions, plan.version)
    lines += _cloud_line(manifest)
    lines += _skills_line(manifest)
    if manifest.get("test_double"):
        lines.append("- **These results come from a test double, not from a real simulator.**")
    if manifest.get("cleanup_error"):
        lines.append(f"- **Container cleanup failed; check `docker ps` for leftovers:** {manifest['cleanup_error']}")
    if manifest.get("question"):
        lines.append(f"- Researcher's request: {manifest['question']}")
    lines += ["", f"Question: {plan.data['question']}", ""]
    if summary:
        lines += _answer(summary)

    lines += ["## Planned versus completed runs", "", "| Configuration | Planned | Completed | Not completed |", "|---|---|---|---|"]
    by_config: dict[str, list[RunRecord]] = {}
    for r in records:
        by_config.setdefault(r.configuration, []).append(r)
    for name, rs in by_config.items():
        missing = [f"{r.run_id} ({r.status})" for r in rs if r.status != "completed"]
        done = sum(r.status == "completed" for r in rs)
        lines.append(f"| {name} | {len(rs)} | {done} | {', '.join(missing) or '-'} |")

    plans = plans or [plan]
    metrics = metric_columns(plans)
    definitions = {name: d for p in plans for name, d in p.metric_definitions.items()}
    lines += ["", "## Results", ""]
    lines += [
        ("Each value is the mean over completed runs, with the sample standard deviation and the number of runs. "
         "Each row of [record/results.json](record/results.json) names the metric script used for that run. "
         "Earlier measurements and their script versions are in the session's trace.jsonl. Metric definitions:"),
        "",
        *(f"- `{name}`: {definition}" for name, definition in definitions.items()),
        "",
        "| Configuration | " + " | ".join(metrics) + " |",
        "|---|" + "---|" * len(metrics),
    ]
    for name, cells in metric_rows(records, metrics):
        lines.append(f"| {name} | " + " | ".join(cells) + " |")

    lines += _figures(folder)
    lines += _code_changes(folder, record, plan, manifest)
    lines += _citations(library, plan)
    packed = raw_archive.packed(record)
    archive = f"{RECORD}/{raw_archive.ARCHIVE}"
    lines += ["", "## Simulation runs", "", "| Run | Status | " + " | ".join(metrics) + " | Raw output | Changes |"]
    lines.append("|---|---|" + "---|" * len(metrics) + "---|---|")
    for r in records:
        metric_cells = [format_value(r.metrics[m]) if m in r.metrics else "-" for m in metrics]
        status = r.status if not r.error else f"{r.status}: {r.error}"
        names = ", ".join(Path(f).name for f in r.raw_files)
        raw = (f"{names} in [{archive}]({archive})" if packed and names
               else ", ".join(f"[{Path(f).name}]({RECORD}/{f})" for f in r.raw_files) or "-")
        diff = f"[diff]({RECORD}/{r.diff_file})" if r.diff_file else "-"
        lines.append(f"| {r.run_id} | {status} | " + " | ".join(metric_cells) + f" | {raw} | {diff} |")

    scripts = {r.metric_script for r in records if r.plan_version == plan.version and r.metric_script}
    script = min(scripts) if scripts else manifest.get("metric_script")
    lines += [
        "",
        "## Reproduce",
        "",
        "Rerun the last approved plan using one of its saved metric scripts:" if len(scripts) > 1
        else "Rerun the approved plan:",
        "",
        "```bash",
        f"uv run abc-harness run {manifest.get('plan_file') or f'{record}/plans/{plan.short_version}.json'}"
        + (f" --metrics {record}/{script}" if script else ""),
        "```",
        "",
        ("Recalculate a run's metrics: run the metric script named in its row of `record/results.json` in the plot "
         "image, with `raw/<run_id>/` at /data and an empty /out; it writes /out/metrics.json."
         + (f" Unpack that folder first: `tar -xzf {archive} -C record raw/<run_id>`." if packed else "")),
        "",
    ]
    return "\n".join(lines)


def metric_stats(records: list[RunRecord], metric: str) -> tuple[float | None, float | None, int]:
    """(mean, sample standard deviation, n) of one metric over the completed runs that have a value for it; the
    mean is None without values and the deviation None below two. The one rule for the report's table and the
    statistics run_plan gives the agent, so the agent's answer and the table the judge reads agree."""
    values = [r.metrics[metric] for r in records if r.status == "completed" and metric in r.metrics]
    mean = statistics.fmean(values) if values else None
    sd = statistics.stdev(values) if len(values) > 1 else None
    return mean, sd, len(values)


def metric_rows(records: list[RunRecord], metrics: list[str]) -> list[tuple[str, list[str]]]:
    """Per configuration, each metric as "mean ± sd (n=k)" over completed runs, or "no data"."""
    by_config: dict[str, list[RunRecord]] = {}
    for r in records:
        by_config.setdefault(r.configuration, []).append(r)
    rows = []
    for name, rs in by_config.items():
        cells = []
        for metric in metrics:
            mean, sd, n = metric_stats(rs, metric)
            if mean is None:
                cells.append("no data")
            elif sd is None:
                cells.append(f"{format_value(mean)} (n=1)")
            else:
                cells.append(f"{format_value(mean)} ± {format_value(sd)} (n={n})")
        rows.append((name, cells))
    return rows


def _cloud_line(manifest: dict[str, Any]) -> list[str]:
    if manifest.get("runner") != "modal" and not manifest.get("cloud_usd"):
        return []
    usd = manifest.get("cloud_usd", 0)
    return [f"- Runner: {manifest.get('runner')}; estimated cloud spend {usd_in_jpy(usd)} at list prices"]


def _skills_line(manifest: dict[str, Any]) -> list[str]:
    """The researcher's skills the agent followed: pinned ones were in its prompt, read ones it chose."""
    skills = manifest.get("skills") or []
    if not skills:
        return []
    named = ", ".join(f"`{s['name']}` ({s['how']}, sha256 `{s['sha256'][:12]}`)" for s in skills)
    return [f"- Skills: {named}"]


def _approver_line(decisions: list[Decision], plan_version: str) -> list[str]:
    """Say so when someone other than the researcher approved the plan, as a tuning run's script does."""
    approvals = [d for d in decisions if d.plan_version == plan_version and d.decision == "approve"]
    if approvals and approvals[-1].decided_by != "researcher":
        return [f"- **Approved by {approvals[-1].decided_by}, not by the researcher.**"]
    return []


def _planless_report(manifest: dict[str, Any], summary: str | None) -> str:
    """Report for a task that never executed a plan: rejected, stopped, or ended by the agent."""
    lines = [
        "# Task without an executed plan",
        "",
        f"- Task: `{manifest['task_id']}`",
        f"- Status: **{manifest['status']}** ({manifest['stop_reason']})",
        f"- Plan versions proposed: {len(manifest.get('plan_versions', []))}",
        "- No simulation run was started.",
    ]
    lines += _skills_line(manifest)
    lines += _cloud_line(manifest)
    lines += _pdf_parse_line(manifest)
    if manifest.get("question"):
        lines.append(f"- Researcher's request: {manifest['question']}")
    if summary:
        lines += ["", *_answer(summary)]
    return "\n".join(lines) + "\n"


def _citations(library: Library | None, plan: Plan) -> list[str]:
    """Each citation with what the harness found for it, from the papers the task read."""
    library = library or Library(None)
    citations = plan.data.get("citations") or []
    if not citations and not library.searches:
        return []
    lines = ["", "## Citations", ""]
    for c in citations:
        evidence = f"\"{c['quote']}\"" if "quote" in c else f"{c['figure']}: {c['reading']}"
        paper = library.papers.get(c["paper"])
        if paper is None:
            lines.append(f"- **{c['supports']}**: `{c['paper']}`: {evidence} "
                         "(_not checked: this citation came with the plan file, not from a search in this task_)")  # fmt: skip
            continue
        if "quote" in c:
            where = library.locate(c["paper"], c["quote"])
            found = f"quote found in {where}" if where else "**quote not found in the text the task read**"
        else:
            saved = next((v for k, v in library.viewed.get(c["paper"], {}).items()
                          if k.lower() == c["figure"].strip().lower()), None)  # fmt: skip
            images = f"viewed ({', '.join(saved)})" if saved else "**figure not viewed**"
            found = f"_figure reading: read off the figure by the model, approximate, not checked against text_; {images}"
        lines.append(f"- **{c['supports']}**: [{paper.title}]({paper.url}) ({paper.year or 'n.d.'}, "
                     f"{paper.venue or 'venue unknown'}): {evidence} ({found}{_text_source(library, c['paper'])})")  # fmt: skip
    if not citations:
        lines.append("The plan cites no paper.")
    lines += ["", (f"{len(library.searches)} searches found {len(library.papers)} papers, all listed in "
                   f"[record/literature.json]({RECORD}/literature.json) with the source of each full text read.")]
    return lines


def _figures(folder: Path) -> list[str]:
    """Each figure the agent drew, with its caption and links to the script and the vector file."""
    index = load_index(folder)
    if not index:
        return []
    lines = ["", "## Figures", "",
             ("The agent drew these from this task's results with the scripts linked below, run in the plot image "
             "with the results read-only. Check a script to see where each plotted value comes from."), ""]  # fmt: skip
    for name, f in index.items():
        vector = f" · [SVG]({f['svg']})" if f.get("svg") else ""
        lines += [f"![{f['caption']}]({f['png']})", "",
                  f"**{name}**: {f['caption']} (script: [{f['script']}]({f['script']}){vector})", ""]  # fmt: skip
    return lines


def _pdf_parse_line(manifest: dict[str, Any]) -> list[str]:
    parses = manifest.get("pdf_parses") or []
    if not parses:
        return []
    cached = sum(1 for p in parses if p.get("cached"))
    reused = f", {cached} reused from the parse cache" if cached else ""
    return [(f"- PDF parsing: {len(parses)} PDF(s){reused}; {manifest.get('pdf_parse_seconds', 0):.1f}s, "
            "not counted in active runtime")]  # fmt: skip


def _text_source(library: Library, paper_id: str) -> str:
    source = library.sources.get(paper_id, {})
    if source.get("kind") != "pdf":
        return ""
    return f"; full text machine-recognized from the PDF ({source['pdf']}) by MinerU, so it may differ from the paper"


def _code_changes(folder: Path, record: Path, plan: Plan, manifest: dict[str, Any]) -> list[str]:
    """The agent's edits and the validation check that gated the experiment."""
    change = plan.code_change if not plan.legacy else None
    if not change:
        return []
    lines = ["", "## Code changes and validation", ""]
    sha = change["source_snapshot"]
    diff = f"{RECORD}/code/snapshot-{sha[:12]}.diff"
    lines.append(f"Code change: {change['description']}")
    if manifest.get("source_snapshot") != sha:
        lines.append(f"The plan's source snapshot `{sha[:12]}` never ran, so no diff was saved for it.")
    else:
        lines.append(f"The runs used source snapshot `{sha[:12]}`, which changes "
                     f"{', '.join(f'`{f}`' for f in change['files'])}. Full diff against the pinned revision: "
                     f"[{diff}]({diff}). Export the source with `uv run abc-harness export {folder}`.")  # fmt: skip
    check = plan.validation
    validations = (read_json(record / "results.json") or {}).get("validations")
    result = next((v for v in reversed(validations or []) if v.get("plan_version") == plan.version), None)
    if check is None:
        lines += ["", ("**No validation check: the edited source was not validated.** Its results rest on the "
                       "agent's code alone; read the diff before relying on them.")]
    else:
        lines += ["", f"Validation check: {check.get('description', '')}"]
    if check is not None and result is not None:
        verdict = "**passed**" if result["passed"] else "**failed**"
        script = result["check_script"]
        ran = f"[the check script]({RECORD}/{script})" if script else "the check script"
        lines += ["", (f"{result['n']} of {result['planned']} validation runs completed; {ran}: {verdict}. "
                       f"Runs, raw output, and the script's output: [record/results.json]({RECORD}/results.json).")]  # fmt: skip
        if result.get("output"):
            lines += ["", "```text", result["output"], "```"]
    elif check is not None and manifest.get("source_snapshot") == sha:
        lines += ["", "The validation check did not finish."]
    return lines
