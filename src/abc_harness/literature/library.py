"""The services a task may search (`Literature`) and the papers one task has found (`Library`).

The library is the only record of what the agent found. Full texts and the
figures the agent views are held in memory: a full text is read back as
`task/papers/<stem>.txt`, and a PDF's cropped figures stay in the parse cache.
Once the task is kept, `literature.json` in its record is saved after every
change. A quote counts only if `locate` finds it in a found paper, and a figure
reading only if the agent viewed that figure.

Full text comes from one of two tracks (`sources` records which): arXiv's
HTML rendering, or a PDF parsed by MinerU. A PDF is either one from the
researcher's local library (`shelve`, parsed on first read) or, when arXiv has
no HTML for a paper, the arXiv PDF.
"""

from __future__ import annotations

import hashlib
import json
import re
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from abc_harness.literature import fulltext, openalex, pdf, semantic_scholar
from abc_harness.literature.figures import EXTENSIONS, Figure, media_type, slug
from abc_harness.literature.http import Fetcher, FetchError, PoliteClient
from abc_harness.literature.papers import Paper, normalize
from abc_harness.literature.pdf import PdfConvert, PdfError

LITERATURE_FILE = "literature.json"
PAPERS_DIR = "papers"
# Venues a search can be limited to: the ones both services can filter by (openalex.py, semantic_scholar.py).
VENUES = ("FC", "AFT", "ICBC")
MIN_QUOTE_CHARS = 20
MAX_RESULTS = 10
FOLDER_PART = re.compile(r"[\w][\w .-]{0,59}")  # one folder name inside the local library
LIBRARY_INDEX = "index.json"  # in the local library: what the harness kept there


@dataclass
class Literature:
    """The academic services available to every task. Holds the only copy of the Semantic Scholar key."""

    fetcher: Fetcher
    semantic_scholar_key: str | None = None
    client: PoliteClient = field(init=False)
    clock: Callable[[], float] | None = None
    sleep: Callable[[float], None] | None = None

    def __post_init__(self) -> None:
        extra: dict[str, Any] = {}
        if self.clock:
            extra["clock"] = self.clock
        if self.sleep:
            extra["sleep"] = self.sleep
        self.client = PoliteClient(self.fetcher, **extra)

    @property
    def services(self) -> list[str]:
        return ["openalex", "arxiv_html"] + (["semantic_scholar"] if self.semantic_scholar_key else [])

    def search(self, service: str, query: str, limit: int, venues: list[str] | None, time_left: float) -> list[Paper]:
        if service == "semantic_scholar":
            assert self.semantic_scholar_key
            url = semantic_scholar.search_url(query, limit, venues)
            body = self.client.get(url, time_left, {"x-api-key": self.semantic_scholar_key})
            return semantic_scholar.parse(body, query)
        body = self.client.get(openalex.search_url(query, limit, venues), time_left)
        return openalex.parse(body, query)

    def full_text(self, arxiv_id: str, time_left: float) -> tuple[str, list[str], list[Figure]]:
        """Return (url, lines, figures) of the paper's HTML rendering; raises FetchError if neither host has it."""
        errors = []
        for template in fulltext.HTML_URLS:
            url = template.format(id=arxiv_id)
            try:
                html = self.client.get(url, time_left).decode("utf-8", errors="replace")
            except FetchError as e:
                errors.append(str(e))
                continue
            lines, figures = fulltext.parse(html, url)
            if len(lines) > 20:
                return url, lines, figures
            errors.append(f"{url} held no paper text")
        raise FetchError(fulltext.HTML_URLS[0].format(id=arxiv_id), None, "; ".join(errors))


class Library:
    def __init__(
        self,
        record_dir: Path | None,
        literature: Literature | None = None,
        convert: PdfConvert | None = None,
        library_dir: Path | None = None,
        notify: Callable[[str, dict[str, Any]], None] | None = None,
        memory: dict[str, Any] | None = None,
        temp_dir: Path | None = None,
    ) -> None:
        self.record_dir = record_dir  # where literature.json goes, once the task is kept
        self.memory = memory if memory is not None else {}  # task path -> text the agent reads back (task/papers/)
        self.temp_dir = temp_dir  # a downloaded PDF waits here for the parser
        self.texts: dict[str, str] = {}  # full text path -> text
        self.images: dict[str, bytes] = {}  # viewed figure path -> image bytes
        self.parse_dirs: dict[str, Path] = {}  # "papers/<stem>/pdf" -> the parse cache folder it stands for
        self.pdf_bytes: dict[str, bytes] = {}  # paper id -> a downloaded PDF, for save_paper
        self.library_dir = library_dir  # the researcher's local library, where `keep` saves papers
        self.notify = notify  # tells the trace when a paper is kept
        self.kept: dict[str, str] = {}  # paper id -> file name in the local library
        self.literature = literature
        self.convert = convert  # parses PDFs; None when the task has no PDF parser
        self.papers: dict[str, Paper] = {}
        self.searches: list[dict[str, Any]] = []
        self.full_texts: dict[str, str] = {}  # paper id -> its full text's path under task/
        self.figures: dict[str, list[Figure]] = {}  # paper id -> figures listed in its full text
        self.viewed: dict[str, dict[str, list[str]]] = {}  # paper id -> figure label -> saved image paths
        self.sources: dict[str, dict[str, Any]] = {}  # paper id -> where its full text came from and how
        # Local-library papers not parsed until first read: paper id -> the PDF, and how the agent saw it.
        self.shelf: dict[str, Path] = {}
        self.shelf_labels: dict[str, str] = {}

    @classmethod
    def load(cls, record_dir: Path) -> Library:
        """Rebuild a task's library from literature.json, for checks after the task; the texts are not kept."""
        library = cls(None)
        path = record_dir / LITERATURE_FILE
        if path.exists():
            data = json.loads(path.read_text(encoding="utf-8"))
            library.papers = {p["id"]: Paper(**p) for p in data.get("papers", [])}
            library.searches = data.get("searches", [])
            library.full_texts = data.get("full_texts", {})
            library.figures = {k: [Figure(**f) for f in v] for k, v in data.get("figures", {}).items()}
            library.viewed = data.get("viewed", {})
            library.sources = data.get("sources", {})
        return library

    def search(self, query: str, venues: list[str] | None, limit: int, time_left: float) -> tuple[list[Paper], list[str]]:
        """Search all venues and preprints, or only `venues` (some of VENUES). Returns (papers, service errors)."""
        assert self.literature is not None
        limit = max(1, min(limit, MAX_RESULTS))
        venues = venues or None
        if venues is None:
            services = ["openalex"] + (["semantic_scholar"] if self.literature.semantic_scholar_key else [])
        else:
            services = ["semantic_scholar" if self.literature.semantic_scholar_key else "openalex"]
        found: list[Paper] = []
        errors: list[str] = []
        for service in services:
            try:
                found += self.literature.search(service, query, limit, venues, time_left)
            except FetchError as e:
                errors.append(f"{service}: {e}")
        results = []
        for paper in found:
            known = self.papers.get(paper.id)
            if known:
                known.queries = sorted(set(known.queries) | set(paper.queries))
                known.abstract = known.abstract or paper.abstract
                paper = known
            else:
                self.papers[paper.id] = paper
            if paper not in results:
                results.append(paper)
        self.searches.append({"query": query, "venues": venues, "services": services,
                              "results": [p.id for p in results], "errors": errors})  # fmt: skip
        self.save()
        return results, errors

    def read(self, paper_id: str, time_left: float) -> tuple[str, list[str]]:
        """Fetch and save a paper's full text. Returns (path relative to the artifact directory, lines).

        arXiv HTML first; if arXiv has none and a PDF parser is available, the arXiv PDF parsed by MinerU. A
        local-library paper with an arXiv id is read the same way, falling back to its own PDF. Reading keeps
        nothing in the local library; `keep` does. Raises FetchError or PdfError.
        """
        rel = self.full_texts.get(paper_id)
        if rel is not None and rel in self.texts:
            return rel, self.texts[rel].splitlines()
        rel = None
        paper = self.papers[paper_id]
        local = self.shelf.get(paper_id)
        if paper.arxiv_id and self.literature is not None:
            try:
                rel = self._read_arxiv(paper_id, paper.arxiv_id, time_left, pdf_fallback=local is None)
            except (FetchError, PdfError):
                if local is None:
                    raise
        if rel is None:
            assert local is not None
            if self.convert is None:
                raise PdfError("this task has no PDF parser")
            label = self.shelf_labels[paper_id]
            rel = self._parse_local(paper_id, local, f"PDF from the researcher's local library ({label})")
        return rel, self.texts[rel].splitlines()

    def _read_arxiv(self, paper_id: str, arxiv_id: str, time_left: float, pdf_fallback: bool) -> str:
        assert self.literature is not None
        stem = _file_stem(arxiv_id)
        try:
            url, lines, figures = self.literature.full_text(arxiv_id, time_left)
            header, source = [f"# Source: {url}"], {"kind": "arxiv_html", "url": url}
        except FetchError as html_error:
            if self.convert is None or not pdf_fallback:
                raise
            url = pdf.ARXIV_PDF_URL.format(id=arxiv_id)
            data = self.literature.client.get(url, time_left)
            if not data.startswith(b"%PDF"):
                raise FetchError(url, None, "the response is not a PDF") from html_error
            if self.temp_dir is None:
                raise PdfError("this task has nowhere to put a downloaded PDF") from html_error
            downloaded = self.temp_dir / f"{stem}.pdf"
            downloaded.parent.mkdir(parents=True, exist_ok=True)
            downloaded.write_bytes(data)
            self.pdf_bytes[paper_id] = data
            parsed, source = self._parse_pdf(downloaded, url, stem)
            source = {**source, "url": url, "html_error": str(html_error)}
            lines, figures, header = parsed.lines, parsed.figures, _pdf_header(f"{url} (no HTML on arXiv)", source)
        return self._save_text(paper_id, stem, header, lines, figures, source)

    def keep(self, paper_id: str, folder: str, time_left: float) -> tuple[str, str | None]:
        """Save a read paper's PDF in the local library under `folder` and record it in the index.

        Returns (path relative to the library, None) for a new file, or (path, why) when the library already
        holds the paper: the same file, arXiv id, DOI, or title. Raises KeepError.
        """
        if self.library_dir is None:
            raise KeepError("this task has no local library")
        paper = self.papers.get(paper_id)
        if paper is None:
            raise KeepError(f"unknown paper {paper_id!r}")
        if paper_id in self.shelf:
            return self.shelf_labels[paper_id].split("/", 1)[1], "it is a local-library paper already"
        if paper_id not in self.full_texts:
            raise KeepError(f"read {paper_id} with read_paper first, then decide whether to keep it")
        parts = [part for part in folder.replace("\\", "/").split("/") if part]
        if len(parts) > 3 or any(part in (".", "..") or part.startswith(".") or not FOLDER_PART.fullmatch(part)
                                 for part in parts):  # fmt: skip
            raise KeepError("folder must be up to three plain names such as security or security/mev")
        index = sync_index(self.library_dir)
        duplicate = _find_duplicate(index, paper)
        if duplicate:
            return duplicate
        if paper_id in self.pdf_bytes:
            data = self.pdf_bytes[paper_id]
        elif paper.arxiv_id and self.literature is not None:
            url = pdf.ARXIV_PDF_URL.format(id=paper.arxiv_id)
            try:
                data = self.literature.client.get(url, time_left)
            except FetchError as e:
                raise KeepError(f"could not download the PDF: {e}") from e
            if not data.startswith(b"%PDF"):
                raise KeepError(f"{url} did not return a PDF")
        else:
            raise KeepError(f"{paper_id} has no PDF to keep")
        digest = hashlib.sha256(data).hexdigest()
        if digest in index:
            return index[digest]["path"], "the same file is already there"
        target = self.library_dir.joinpath(*parts)
        name = library_file_name(paper.title, paper.arxiv_id or paper_id, target)
        target.mkdir(parents=True, exist_ok=True)
        staging = target / f".{name}.part"
        staging.write_bytes(data)
        staging.rename(target / name)
        path = (target / name).relative_to(self.library_dir).as_posix()
        index[digest] = {"path": path, "title": paper.title, "arxiv_id": paper.arxiv_id, "doi": paper.doi}
        write_index(self.library_dir, index)
        self.kept[paper_id] = path
        self.save()
        if self.notify:
            self.notify("library_paper_added", {"paper": paper_id, "file": path})
        return path, None

    def shelve(self, path: Path, label: str, cached_output: Path | None = None,
               entry: dict[str, Any] | None = None) -> Paper:
        """List a PDF from the researcher's local library without parsing it; `read` parses it on first use.

        `label` is how the agent sees the file (e.g. papers/Some Title.pdf). With `cached_output`, an earlier
        parse of the same bytes, the entry shows the paper's own title and first abstract sentence. `entry` is
        the file's record in the library index (title, arXiv id, DOI) when the harness kept it there.
        """
        entry = entry or {}
        title, abstract = entry.get("title") or path.stem, ""
        if cached_output is not None:
            try:
                data = json.loads((cached_output / pdf.OUTPUT_FILE).read_text(encoding="utf-8"))
                parsed = pdf.parse_structured(data, "")
                title, abstract = parsed.title or title, parsed.abstract
            except (OSError, ValueError, AttributeError, TypeError):
                pass  # the file name still identifies it
        paper = self._register_local(path, title, abstract)
        paper.arxiv_id, paper.doi = entry.get("arxiv_id"), entry.get("doi")
        self.shelf[paper.id] = path
        self.shelf_labels[paper.id] = label
        self.save()
        return paper

    def _register_local(self, path: Path, title: str, abstract: str) -> Paper:
        name = slug(path.stem)[:40] or "paper"
        paper_id, n = f"local:{name}", 1
        while paper_id in self.papers:
            n += 1
            paper_id = f"local:{name}-{n}"
        paper = Paper(id=paper_id, title=title, year=None, venue="", authors=[], abstract=abstract,
                      url=str(path), source="local")  # fmt: skip
        self.papers[paper_id] = paper
        return paper

    def _parse_local(self, paper_id: str, path: Path, origin: str) -> str:
        stem = paper_id.replace(":", "-")
        parsed, source = self._parse_pdf(path, self.shelf_labels.get(paper_id, path.name), stem)
        source = {**source, "file": path.name}
        paper = self.papers[paper_id]
        paper.title = parsed.title or paper.title
        paper.abstract = parsed.abstract or paper.abstract
        return self._save_text(paper_id, stem, _pdf_header(origin, source), parsed.lines, parsed.figures, source)

    def _parse_pdf(self, pdf_path: Path, pdf_name: str, stem: str) -> tuple[pdf.ParsedPdf, dict[str, Any]]:
        """Parse a PDF where it is; `pdf_name` is how the record names it (a library path or a URL)."""
        assert self.convert is not None
        out_rel = f"{PAPERS_DIR}/{stem}/pdf"
        info, out_dir = self.convert(pdf_path)
        self.parse_dirs[out_rel] = out_dir
        try:
            data = json.loads((out_dir / pdf.OUTPUT_FILE).read_text(encoding="utf-8"))
            parsed = pdf.parse_structured(data, out_rel)
        except (OSError, ValueError, AttributeError, TypeError) as e:
            raise PdfError(f"the PDF parser output could not be read: {e}") from e
        if not parsed.lines:
            raise PdfError("the PDF parser found no text in the PDF")
        source = {"kind": "pdf", "pdf": pdf_name, "parser_image_id": info.image_id,
                  "parser_revision": info.revision, "pdf_sha256": info.pdf_sha256,
                  "parse_seconds": round(info.seconds, 3), "cached": info.cached}  # fmt: skip
        return parsed, source

    def _save_text(self, paper_id: str, stem: str, header: list[str], lines: list[str], figures: list[Figure],
                   source: dict[str, Any]) -> str:  # fmt: skip
        rel = f"{PAPERS_DIR}/{stem}.txt"
        self.texts[rel] = self.memory[rel] = "\n".join(header + lines) + "\n"
        for figure in figures:
            figure.line += len(header)  # line numbers in the saved file, which starts with the header
        self.full_texts[paper_id] = rel
        self.figures[paper_id] = figures
        self.sources[paper_id] = source
        self.save()
        return rel

    def figure(self, paper_id: str, label: str) -> Figure | None:
        return next((f for f in self.figures.get(paper_id, []) if f.label.lower() == label.strip().lower()), None)

    def view(self, paper_id: str, label: str, time_left: float) -> tuple[Figure, list[tuple[str, bytes]], list[str]]:
        """Fetch and save a figure's images. Returns (figure, [(saved path, image bytes)], skipped notes).

        Formats the API refuses, such as SVG, are skipped with a note. A figure counts as viewed once at
        least one of its images could be shown.
        """
        figure = self.figure(paper_id, label)
        assert figure is not None
        folder = str(Path(self.full_texts[paper_id]).with_suffix("")) + "/figures"
        shown: list[tuple[str, bytes]] = []
        skipped: list[str] = []
        saved = self.viewed.get(paper_id, {}).get(figure.label)
        if saved and all(rel in self.images or "://" not in rel for rel in saved):
            shown = [(rel, self.image(rel)) for rel in saved]
            return figure, shown, skipped
        for number, url in enumerate(figure.images, start=1):
            local = "://" not in url  # an image the PDF parser cropped, in the parse cache
            if local:
                data = self.image(url)
            else:
                assert self.literature is not None
                data = self.literature.client.get(url, time_left)
            kind = media_type(data)
            if kind is None:
                skipped.append(f"{url}: not an image format the model can view (for example SVG)")
                continue
            rel = url if local else f"{folder}/{slug(figure.label)}-{number}.{EXTENSIONS[kind]}"
            if not local:
                self.images[rel] = data
            shown.append((rel, data))
        if shown:
            self.viewed.setdefault(paper_id, {})[figure.label] = [rel for rel, _ in shown]
            self.save()
        return figure, shown, skipped

    def image(self, rel: str) -> bytes:
        """A figure image by its path: one fetched in this task, or one the PDF parser cropped."""
        if rel in self.images:
            return self.images[rel]
        for prefix, folder in self.parse_dirs.items():
            if rel.startswith(prefix + "/"):
                return (folder / rel.removeprefix(prefix + "/")).read_bytes()
        raise FileNotFoundError(rel)

    def attach(self, record_dir: Path) -> None:
        """The task was kept: save literature.json in its record from now on."""
        self.record_dir = record_dir
        self.save()

    def locate(self, paper_id: str, quote: str) -> str | None:
        """Where the quote appears verbatim (ignoring case, spacing, and Unicode forms), or None."""
        found = self._find(paper_id, quote)
        if found is None:
            return None
        rel, line = found
        return "abstract" if line == 0 else f"{rel} line {line}"

    def in_pdf_table(self, paper_id: str, quote: str) -> bool:
        """Whether the quote starts inside a table of a PDF-parsed full text, whose numbers may be wrong."""
        found = self._find(paper_id, quote)
        if found is None or found[1] == 0 or self.sources.get(paper_id, {}).get("kind") != "pdf":
            return False
        rel, line = found
        return pdf.is_table_line(self.texts[rel].splitlines()[line - 1])

    def _find(self, paper_id: str, quote: str) -> tuple[str, int] | None:
        """(full text path, 1-based line) of the quote, ("abstract", 0) for the abstract, or None."""
        paper = self.papers.get(paper_id)
        target = normalize(quote)
        if paper is None or len(target) < MIN_QUOTE_CHARS:
            return None
        if target in normalize(paper.abstract):
            return "abstract", 0
        rel = self.full_texts.get(paper_id)
        if rel is None or rel not in self.texts:
            return None
        lines = self.texts[rel].splitlines()
        # The header lines are the harness's own words, not the paper's.
        normalized = ["" if line.startswith(("# Source:", "# Note:")) else normalize(line) for line in lines]
        joined, starts = "", []
        for text in normalized:
            starts.append(len(joined))
            joined += text + " "
        index = joined.find(target)
        if index < 0:
            return None
        return rel, max(i for i, start in enumerate(starts) if start <= index) + 1

    def save(self) -> None:
        if self.record_dir is None:
            return
        data = {
            "services": (self.literature.services if self.literature else []) + (["mineru_pdf"] if self.convert else []),
            "searches": self.searches,
            "papers": [p.as_dict() for p in self.papers.values()],
            "full_texts": self.full_texts,
            "figures": {k: [f.as_dict() for f in v] for k, v in self.figures.items()},
            "viewed": self.viewed,
            "sources": self.sources,
            "local_library": self.shelf_labels,
            "kept_in_library": self.kept,
        }
        (self.record_dir / LITERATURE_FILE).write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n",
                                                    encoding="utf-8")  # fmt: skip


class KeepError(Exception):
    """A paper could not be kept in the local library."""


def sync_index(library_dir: Path) -> dict[str, dict[str, Any]]:
    """Bring the library's index.json in line with the PDFs on disk and return it.

    The index maps each file's SHA-256 to its path, title, arXiv id, and DOI, so a file the researcher moves or
    renames keeps its record; a removed file loses it, and a file added by hand gets a record titled by its name.
    An older index keyed by path is carried over. An index that exists but cannot be read is moved aside to
    `index.json.damaged-<time>` before a new one is written, so the DOIs and ids it held can be recovered; if it
    cannot be moved, it is left as it is and nothing is written.
    """
    index_path = library_dir / LIBRARY_INDEX
    damaged = False
    try:
        raw = json.loads(index_path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raw = {}
    except (OSError, ValueError):
        raw, damaged = {}, True
    if not isinstance(raw, dict):
        raw, damaged = {}, True
    by_digest = {k: v for k, v in raw.items() if isinstance(v, dict) and len(k) == 64}
    by_path = {k: v for k, v in raw.items() if isinstance(v, dict) and len(k) != 64}
    index: dict[str, dict[str, Any]] = {}
    for path in library_pdfs(library_dir):
        relative = path.relative_to(library_dir).as_posix()
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        entry = dict(by_digest.get(digest) or by_path.get(relative) or {"title": path.stem})
        entry["path"] = relative
        index[digest] = entry
    if damaged:
        try:
            index_path.replace(index_path.with_name(f"{LIBRARY_INDEX}.damaged-{time.strftime('%Y%m%d-%H%M%S')}"))
        except OSError:
            return index
    if index != raw and (index or raw):
        write_index(library_dir, index)
    return index


def library_pdfs(library_dir: Path) -> list[Path]:
    """Every PDF in the library and its folders, leaving out unfinished downloads."""
    if not library_dir.is_dir():
        return []
    return sorted(p for p in library_dir.rglob("*") if p.suffix.lower() == ".pdf" and p.is_file()
                  and not p.name.startswith("."))  # fmt: skip


def _find_duplicate(index: dict[str, dict[str, Any]], paper: Paper) -> tuple[str, str] | None:
    title = _title_key(paper.title)
    for entry in index.values():
        if paper.arxiv_id and entry.get("arxiv_id") == paper.arxiv_id:
            return entry["path"], "the same arXiv id is already there"
        if paper.doi and entry.get("doi") and entry["doi"].lower() == paper.doi.lower():
            return entry["path"], "the same DOI is already there"
        if title and _title_key(entry.get("title") or "") == title:
            return entry["path"], "a paper with the same title is already there"
    return None


def _title_key(title: str) -> str:
    """A title reduced to letters and digits, so "A: B" and the file name "A B" match."""
    return re.sub(r"[\W_]+", "", normalize(title))


def write_index(library_dir: Path, index: dict[str, dict[str, Any]]) -> None:
    library_dir.mkdir(parents=True, exist_ok=True)
    staging = library_dir / f".{LIBRARY_INDEX}.part"
    staging.write_text(json.dumps(index, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    staging.replace(library_dir / LIBRARY_INDEX)


def library_file_name(title: str, paper_ref: str, folder: Path) -> str:
    """A file name from the paper's title, as researchers name their own; the paper's id settles a clash."""
    clean = "".join(c if c.isalnum() or c in " -_,.()'" else " " for c in title)
    ref = "".join(c if c.isalnum() or c in "-." else "-" for c in paper_ref)
    clean = " ".join(clean.split()).strip(" .")[:120] or ref
    name = f"{clean}.pdf"
    if (folder / name).exists():
        name = f"{clean} ({ref}).pdf"
    return name


def _pdf_header(origin: str, source: dict[str, Any]) -> list[str]:
    cached = ", reused from the parse cache" if source["cached"] else ""
    return [(f"# Source: {origin}; parsed by {source['parser_revision']} in image "
            f"{source['parser_image_id']} ({source['parse_seconds']:.0f}s{cached})"), pdf.NOTE]  # fmt: skip


def _file_stem(arxiv_id: str) -> str:
    return arxiv_id.replace("/", "_")
