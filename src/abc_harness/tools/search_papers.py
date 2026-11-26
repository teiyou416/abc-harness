"""Search the literature: all venues and preprints, or only the venues the agent names."""

from __future__ import annotations

from typing import Any

from abc_harness.literature.library import MAX_RESULTS, VENUES
from abc_harness.tools.base import ToolContext, ToolError

SPEC: dict[str, Any] = {
    "name": "search_papers",
    "description": "Search academic papers by keywords, in all venues and preprints, or only in the venues you "
    f"name ({', '.join(VENUES)} can be named). Returns each paper's id, title, authors, year, venue, abstract, "
    "and whether read_paper can fetch its full text. A plan can cite only papers returned here or opened "
    "from the researcher's local library in this task.",
    "input_schema": {
        "type": "object",
        "properties": {
            "query": {"type": "string", "description": "Keywords, for example 'bitcoin block propagation delay'."},
            "venues": {"type": "array", "items": {"type": "string", "enum": list(VENUES)},
                       "description": "Only these venues. Default: all venues and preprints."},
            "limit": {"type": "integer", "description": f"Number of results, 1 to {MAX_RESULTS}. Default 5."},
        },
        "required": ["query"],
    },
}


def run(ctx: ToolContext, args: dict[str, Any]) -> str:
    if ctx.library is None:
        raise ToolError("literature search is not configured for this task")
    query = str(args.get("query", "")).strip()
    if not query:
        raise ToolError("query must not be empty")
    venues = args.get("venues") or []
    if not isinstance(venues, list) or any(v not in VENUES for v in venues):
        raise ToolError(f"venues must be a list of {', '.join(VENUES)}")
    try:
        limit = int(args.get("limit") or 5)
    except (TypeError, ValueError) as e:
        raise ToolError("limit must be a whole number") from e
    ctx.task.budget.check_time()
    papers, errors = ctx.library.search(query, venues, limit, ctx.task.budget.remaining_seconds)
    if not papers and errors:
        raise ToolError("the search failed: " + "; ".join(errors))
    scope = f"venues {', '.join(venues)}" if venues else "all venues and preprints"
    header = f"[{len(papers)} results for {query!r} in {scope}]"
    if errors:
        header += " [partial: " + "; ".join(errors) + "]"
    if not papers:
        return header + "\nNothing found. Try other keywords" + (", or leave out venues." if venues else ".")
    return header + "\n\n" + "\n\n".join(p.brief() for p in papers)
