"""Run a shell command in the task's playground (docs/project-spec.md, "Playground").

The playground holds every simulator's source at /work/src/<simulator> (writable), the original at
/work/original/<simulator> (read-only), the metric script at /work/analysis, and /work/scratch for builds and
trial output. The agent reads, changes, builds and tries the source here, before or after approval. After each
command the changed source and metric script come back to the task workspace; the result names them. Nothing
run here counts as a result: only run_plan's simulation runs of an approved source snapshot reach the report.
"""

from __future__ import annotations

from typing import Any

from abc_harness.execution.playground import ANALYSIS, ORIGINAL, SCRATCH, SOURCE
from abc_harness.execution.runner import RunnerError
from abc_harness.tools.base import ToolContext, ToolError

DEFAULT_TIMEOUT = 120
MAX_TIMEOUT = 600
# The model sees the end of the output, about one tool result's worth (8,192 tokens at 3 characters a token), so
# one command can read 500 lines of source; the log keeps all of it.
OUTPUT_CHARS = 24_000
LISTED_FILES = 20  # changed files named in the result

SPEC: dict[str, Any] = {
    "name": "run_command",
    "description": "Run a shell command in your playground: a sandbox with every simulator, its toolchain "
    "(SimBlock: JDK 21; BlockSim: Python 3.11 with pandas 1.5.3), the analysis environment "
    "(/opt/analysis/bin/python with numpy, pandas, scipy, matplotlib), no network, and nothing to install. "
    "The shell is sh, not bash: it has no `time`, no `<(...)` and no `${var:0:n}`. "
    f"{SOURCE}/<simulator>/ is the simulator source, yours to read, search (grep -rn, sed -n), and change (a quoted "
    f"heredoc, sed -i, or a short Python script); {ORIGINAL}/<simulator>/ is the original, read-only, to diff "
    f"against or restore from; {ANALYSIS}/metrics.py is your metric script; {SCRATCH} is the working directory, "
    "for builds and trial output. Papers, task/history.md, plans and run results are not in the playground: read "
    "and search them on the host with read_file and search_files. Usable before and after approval. After each command the files you changed under "
    f"{SOURCE} and {ANALYSIS} are saved, and the result lists them; at propose_plan the harness takes the plan's "
    "simulator folder as the plan's code change, so restore anything you do not mean to propose. Try a "
    "configuration the way run_plan runs it, without editing parameter files: `abc-try [--original] <simulator> "
    "'<parameters as JSON>' [seed]` runs your source (with --original, the unchanged source, for a baseline) in a "
    "fresh run folder /work/scratch/try/<simulator>-<n>/, keeps its raw output in out/ there and its parameters in "
    "params.json, and measures the run with /work/analysis/metrics.py if it exists, printing the metrics (a metric "
    "the original source cannot produce should be null). Run tries one after another; each prints its run folder. "
    "Do several steps in one command where "
    "you can (change, build, try), and read several files in one command (`tail -n +1 a.py b.py` prints each with "
    f"its name): up to {OUTPUT_CHARS:,} characters of output reach you, about 500 lines of source. Longer output is "
    "cut to its last part; the whole of it is in the log the result names. Keep each command short; seed sweeps and long runs belong in run_plan. Files in scratch/ last between "
    "commands only while the playground stays open; it closes while you wait for the researcher.",
    "input_schema": {
        "type": "object",
        "properties": {
            "command": {"type": "string"},
            "timeout_seconds": {"type": "integer", "description": f"Default {DEFAULT_TIMEOUT}, at most {MAX_TIMEOUT}. For a trial, "
                                "set a few times its expected time: one that hangs holds the playground until "
                                "the timeout."},
        },
        "required": ["command"],
    },
}


def run(ctx: ToolContext, args: dict[str, Any]) -> str:
    command = str(args.get("command", "")).strip()
    if not command:
        raise ToolError("command must not be empty")
    try:
        timeout = min(MAX_TIMEOUT, max(1, int(args.get("timeout_seconds") or DEFAULT_TIMEOUT)))
    except (TypeError, ValueError) as e:
        raise ToolError("timeout_seconds must be a whole number") from e
    ctx.task.budget.check_time()
    try:
        outcome, log, copy_back = ctx.task.playground(command, timeout)
    except RunnerError as e:
        raise ToolError(f"{e}. The next command reopens the playground from your saved source.") from e
    status = "timed out" if outcome.timed_out else f"exit code {outcome.exit_code}"
    output = outcome.output or "(no output)"
    if len(output) > OUTPUT_CHARS:
        # Keep the end, where errors and test summaries usually are.
        output = f"[showing the last {OUTPUT_CHARS} of {len(output)} characters]\n" + output[-OUTPUT_CHARS:]
    notes = []
    if copy_back.error:
        notes.append(f"[not saved: {copy_back.error}. Your source and metric script are as they were before this "
                     "command; the next command reopens the playground from them]")  # fmt: skip
    elif copy_back.changed:
        shown = copy_back.changed[:LISTED_FILES]
        more = f" and {len(copy_back.changed) - len(shown)} more" if len(copy_back.changed) > len(shown) else ""
        notes.append(f"[saved changes under /work: {', '.join(shown)}{more}]")
    if copy_back.refused:
        notes.append(f"[not saved, only regular files are: {', '.join(copy_back.refused[:LISTED_FILES])}]")
    return "\n".join([f"[{status} after {outcome.duration_seconds:.1f}s; full output in task/{log}]", output, *notes])
