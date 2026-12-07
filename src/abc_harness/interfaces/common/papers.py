"""The local library's papers as the researcher picks them with @, in the terminal and on the dashboard."""

from __future__ import annotations

import json
from pathlib import Path

from abc_harness.literature.library import LIBRARY_INDEX, library_pdfs


def paper_options(folder: Path) -> list[tuple[str, str]]:
    """(label, title) for each PDF in the library: the label is how a request names it, the library folder's
name and the path inside it (`papers/FC/Draft.pdf`), as the agent's list of library papers shows it. Titles
come from the library's index; a PDF without one shows its file name. No PDF is hashed or parsed."""
    try:
        index = json.loads((folder / LIBRARY_INDEX).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        index = {}
    titles = {}
    if isinstance(index, dict):
        for key, entry in index.items():
            if isinstance(entry, dict) and isinstance(entry.get("title"), str):
                relative = entry.get("path", key)  # older indexes were keyed by path
                if isinstance(relative, str):
                    titles[relative] = entry["title"]
    options = []
    for path in library_pdfs(folder):
        relative = path.relative_to(folder).as_posix()
        options.append((f"{folder.name}/{relative}", titles.get(relative) or path.stem))
    return options
