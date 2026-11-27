"""Draw a figure of this task's results with a matplotlib script run in the plot image."""

from __future__ import annotations

from typing import Any

from abc_harness.execution.figures import PLOT_TIMEOUT_SECONDS, FigureError, draw
from abc_harness.tools.base import ToolContext, ToolError, ToolOutput

MAX_SCRIPT_CHARS = 20_000
MAX_CAPTION_CHARS = 800

SPEC: dict[str, Any] = {
    "name": "make_figure",
    "description": "Draw a static figure of this task's results, after run_plan. Write a Python script; the "
    "harness runs it in a container with matplotlib, numpy, pandas, scipy, and the `abcplot` helper, with no network, the "
    "results read-only under /data (results.json, plan.json, validation.json), and only /out writable. Raw "
    "simulator output is not sent unless you name it in raw_runs: most figures need only abcplot, and a large "
    "task's raw output takes minutes to upload for each figure. "
    "Read every value with abcplot or from /data; never type a number into the script.\n\n"
    "abcplot:\n"
    "- use_style(): call first.\n"
    "- figure(width=3.25, height=None, **subplots_kwargs) -> (fig, ax), as plt.subplots returns; with "
    "ncols=2, ax is an array of axes. Draw at this final size.\n"
    "- summary(metric) -> {configuration_name: Stat}, in plan order; a Stat has .mean, .sd (sample standard "
    "deviation, 0 for one run), .n, and unpacks as mean, sd, n = stat.\n"
    "- runs() -> list of dicts with run_id, configuration, seed, params, status, metrics (a dict of metric "
    "name to value); completed runs only.\n"
    "- params(configuration_name) -> that configuration's full parameters (baseline with its changes).\n"
    "- plan() -> plan.json as a dict.\n"
    "- save(fig): must be the last line; writes /out/figure.svg and /out/figure.png. Without it no figure "
    "exists.\n\n"
    "Example:\n"
    "import abcplot\n"
    "abcplot.use_style()\n"
    "stats = abcplot.summary('stale_rate')\n"
    "fig, ax = abcplot.figure()\n"
    "xs = [abcplot.params(name)['Bdelay'] for name in stats]\n"
    "ax.errorbar(xs, [s.mean for s in stats.values()], yerr=[s.sd for s in stats.values()], marker='o')\n"
    "ax.set_xlabel('Mean propagation delay (s)')\n"
    "ax.set_ylabel('Stale rate (fraction of blocks)')\n"
    "abcplot.save(fig)\n\n"
    "The result shows you the PNG; check it and call again with the same name to replace it. The report "
    f"shows each figure with its caption and script. A script may run for {PLOT_TIMEOUT_SECONDS}s.",
    "input_schema": {
        "type": "object",
        "properties": {
            "name": {"type": "string", "description": "File name: lowercase letters, digits, hyphens, e.g. "
                     "'revenue-vs-alpha'. The same name replaces an earlier figure."},
            "script": {"type": "string", "description": "The complete Python script."},
            "raw_runs": {"type": "array", "items": {"type": "string"}, "description": "Only for a figure that "
                         "needs raw simulator output, such as a distribution within runs: the run IDs whose raw "
                         "output to send under /data/raw/<run id>/, or [\"all\"]. Send as few as the figure needs."},
            "caption": {"type": "string", "description": "What the figure shows, including what the error bars "
                        "are and how many seeds each point averages, e.g. 'Stale rate per configuration; mean "
                        "± sample standard deviation over 5 seeds.'"},
        },
        "required": ["name", "script", "caption"],
    },
}


def run(ctx: ToolContext, args: dict[str, Any]) -> ToolOutput:
    name = str(args.get("name", "")).strip()
    script = str(args.get("script", ""))
    caption = " ".join(str(args.get("caption", "")).split())
    raw_runs = args.get("raw_runs")
    if raw_runs is not None and (not isinstance(raw_runs, list) or not all(isinstance(r, str) for r in raw_runs)):
        raise ToolError('raw_runs must be a list of run IDs, or ["all"]')
    if ctx.task.executed is None:
        raise ToolError("there are no results to draw yet; figures plot this task's results after run_plan")
    if not script.strip() or len(script) > MAX_SCRIPT_CHARS:
        raise ToolError(f"script must be 1 to {MAX_SCRIPT_CHARS} characters")
    if not caption or len(caption) > MAX_CAPTION_CHARS:
        raise ToolError(f"caption must be 1 to {MAX_CAPTION_CHARS} characters")
    ctx.task.budget.check_time()
    try:
        drawn = draw(ctx.task, name, script, caption, raw_runs or None)
    except FigureError as e:
        raise ToolError(f"figure {name!r} was not drawn: {e}") from e
    files = f"task/{drawn.png}" + (f" and task/{drawn.svg}" if drawn.svg else "")
    text = [f"[figure {name}: saved {files}; script task/{drawn.script}]", f"Caption: {caption}"]
    if drawn.output.strip():
        text.append(f"Script output:\n{drawn.output.strip()}")
    if not ctx.sees_images:
        text.append("The model running this task cannot see images, so the figure is saved and in the report but "
                    "not shown to you. Check the script instead: every value read from the results, axis labels with "
                    "units, error bars.")  # fmt: skip
        return ToolOutput("\n".join(text))
    text.append("Check the image: axis labels with units, error bars, readable legend. "
                "Call make_figure again with the same name to fix it.")  # fmt: skip
    return ToolOutput("\n".join(text), [(drawn.png, drawn.png_bytes)])
