"""`abc-harness dashboard`: a local web page next to the terminal that does what `chat` does and reads the
sessions in runs/. This module is the server; `page_chat.PageChat` is the chat session it drives.

The server listens on 127.0.0.1 only and has no accounts (docs/dashboard.md). Its guards: a request whose Host
is not the dashboard's own is refused, which stops DNS rebinding; a POST from another origin, or without a JSON
body, is refused, so a page on another site cannot send a cross-site request; and only an allowlist of files
under runs/ and the package's static/ is served, each path resolved and checked to stay inside. Every response
passes through the same `redact` as the trace.
"""

from __future__ import annotations

import json
import mimetypes
import re
import sqlite3
import threading
import time
import webbrowser
from collections.abc import Callable
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlsplit

from abc_harness.agent.model import MODELS
from abc_harness.agent.secrets import Secrets, save_env_values
from abc_harness.agent.session import resumable_sessions
from abc_harness.execution import record
from abc_harness.execution.experiment_index import session_rows
from abc_harness.execution.sessions import SESSION_FILE
from abc_harness.interfaces.common.events import folder_summary
from abc_harness.interfaces.common.keys import WHERE
from abc_harness.interfaces.common.papers import paper_options
from abc_harness.interfaces.web.page_chat import PageChat, Refused

STATIC = Path(__file__).parent / "static"
STATIC_FILES = ("index.html", "style.css", "app.js", "markdown.js", "sessions.js", "chat.js", "papers.js", "keys.js")
DEFAULT_PORT, PORT_TRIES = 8765, 10  # when the port is busy, try the next 9
MAX_BODY = 1 << 20
# What the page may load: its own files and nothing else. The page has no inline script or style.
PAGE_POLICY = ("default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self'; connect-src 'self'; "
               "base-uri 'none'; form-action 'none'; frame-ancestors 'none'")  # fmt: skip
# A file from runs/ opened by itself (an SVG figure, say) runs no script and reaches nothing.
FILE_POLICY = "sandbox; default-src 'none'; img-src 'self'; style-src 'unsafe-inline'"
SESSION_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")
NOT_SESSIONS = {"tuning"}
# The session files the page may read, relative to a session folder. Anything else is refused.
SESSION_FILES = (
    re.compile(r"session\.md"),
    re.compile(r"(?P<task>[^/]+)/report\.md"),
    re.compile(r"(?P<task>[^/]+)/figures/[^/]+\.(?:png|svg|py)"),
    re.compile(r"(?P<task>[^/]+)/record/(?:(?:plans|code)/)?[^/]+\.(?:json|jsonl|md|toml|diff)"),
)
TEXT_TYPES = {".md", ".json", ".jsonl", ".toml", ".diff", ".py"}
TREE_LIMIT = 2000  # paths listed in a session's file tree
PING_SECONDS = 15  # a comment line on a quiet event stream, so a closed page is noticed


class Keys:
    """The API keys and Modal token in `.env`, read again after the page saves one: the next task uses it without
    a restart and `redact` covers it at once. Only the names in `keys` and `modal` can be saved, and no answer
    ever holds a key or any part of one (AGENTS.md hard rule 5)."""

    def __init__(self, env_file: Path, names: tuple[str, ...], modal: tuple[str, ...], model_setting: str,
                 fallback_model: str) -> None:  # fmt: skip
        self.env_file, self.names, self.modal = env_file, names, modal
        self.model_setting, self.fallback_model = model_setting, fallback_model
        self.reload()

    def reload(self) -> None:
        self.secrets = Secrets.load(self.env_file, names=self.names)

    def get(self, name: str) -> str | None:
        secrets = self.secrets
        return secrets.get(name) if secrets.has(name) else None

    def has(self, name: str) -> bool:
        return self.secrets.has(name)

    def redact(self, text: str) -> str:
        return self.secrets.redact(text)

    def listing(self) -> dict[str, Any]:
        """Per provider: its models, the key it needs, and whether that key is set; the same for the Modal token;
        and the default model."""
        providers: dict[str, dict[str, Any]] = {}
        for name, spec in MODELS.items():
            row = providers.setdefault(spec.provider.key_name, {"provider": spec.provider.name,
                                                                "key": spec.provider.key_name, "models": []})  # fmt: skip
            row["models"].append(name)
        secrets = self.secrets
        return {
            "providers": [{**row, "set": secrets.has(row["key"]), "where": WHERE.get(row["key"], "")}
                          for row in providers.values()],
            "modal": [{"key": name, "set": secrets.has(name), "where": WHERE.get(name, "")} for name in self.modal],
            "default_model": secrets.get(self.model_setting) if secrets.has(self.model_setting) else self.fallback_model,
            "models": list(MODELS),
            "env_file": str(self.env_file),
        }  # fmt: skip

    def save(self, body: dict[str, Any]) -> list[str]:
        """Save the keys in `body["values"]` and the default model, all or nothing. Returns the names saved."""
        values = body.get("values") or {}
        if not isinstance(values, dict):
            raise Refused(HTTPStatus.BAD_REQUEST, "values maps a key's name to its value")
        allowed = {row["key"] for row in self.listing()["providers"]} | set(self.modal)
        unknown = sorted(str(name) for name in values if name not in allowed)
        if unknown:
            raise Refused(HTTPStatus.BAD_REQUEST, f"not a key the dashboard sets: {', '.join(unknown)}; nothing was saved")
        entries: dict[str, str] = {}
        for name, value in values.items():
            if not isinstance(value, str):
                raise Refused(HTTPStatus.BAD_REQUEST, f"{name} must be text; nothing was saved")
            value = value.strip()
            if any(c.isspace() for c in value):
                raise Refused(HTTPStatus.BAD_REQUEST, f"{name} contains a space; nothing was saved. Check the key.")
            if value:
                entries[name] = value
        default = body.get("default_model")
        if default is not None:
            if default not in MODELS:
                raise Refused(HTTPStatus.BAD_REQUEST, f"unknown model {default!r}; nothing was saved")
            entries[self.model_setting] = default
        if not entries:
            raise Refused(HTTPStatus.BAD_REQUEST, "nothing to save")
        save_env_values(self.env_file, entries)
        self.reload()
        return sorted(entries)


class Dashboard:
    """What the server serves. `redact` scrubs keys from everything sent to the browser."""

    def __init__(self, runs_root: Path, redact: Callable[[str], str], chat: PageChat | None = None,
                 keys: Keys | None = None) -> None:  # fmt: skip
        self.runs_root = runs_root
        self.redact = redact
        self.chat = chat
        self.keys = keys

    def keys_or_refuse(self) -> Keys:
        if self.keys is None:
            raise Refused(HTTPStatus.NOT_FOUND, "this dashboard does not set keys")
        return self.keys

    def save_keys(self, body: dict[str, Any]) -> dict[str, Any]:
        keys = self.keys_or_refuse()
        saved = keys.save(body)
        if self.chat is not None:
            self.chat.keys_saved(saved, body.get("default_model"))
        return {"saved": saved, **keys.listing()}

    def chat_or_refuse(self) -> PageChat:
        if self.chat is None:
            raise Refused(HTTPStatus.NOT_FOUND, "this dashboard has no chat")
        return self.chat

    def papers(self) -> dict[str, Any]:
        """The local library's papers for the request box's @ menu: each one's label, which the page puts in the
        request, and its title, which the page shows."""
        folder = self.chat_or_refuse().setup.library_dir
        options = paper_options(folder) if folder is not None else []
        return {"papers": [{"label": label, "title": title} for label, title in options]}

    # Reading the sessions in runs/

    def sessions(self) -> dict[str, Any]:
        try:
            rows = session_rows(self.runs_root)
            resumable = {row["folder"] for row in resumable_sessions(self.runs_root)}
        except (OSError, sqlite3.Error) as e:
            raise Refused(HTTPStatus.INTERNAL_SERVER_ERROR, f"the experiment index cannot be read: {e}") from e
        return {"sessions": [{**row, "resumable": row["folder"] in resumable} for row in rows]}

    def session(self, name: str) -> dict[str, Any]:
        """The files of one session the page may read, each kept task's run statistics, and the session's file
        tree: every file's path, and whether the page may open it. The tree names files; it never reads one."""
        folder = self._session_dir(name)
        every = sorted(p.relative_to(folder).as_posix() for p in folder.rglob("*")
                       if p.is_file() and not any(part.startswith(".") for part in p.relative_to(folder).parts))  # fmt: skip
        files = [path for path in every if self._allowed(folder, path)]
        tasks = [{"folder": p.name, "summary": folder_summary(p)}
                 for p in sorted(folder.iterdir()) if p.is_dir() and record.is_task_folder(p)]  # fmt: skip
        served = set(files)
        tree = [{"path": path, "open": path in served} for path in every[:TREE_LIMIT]]
        return {"folder": folder.name, "files": files, "tasks": tasks, "tree": tree, "more": len(every) > TREE_LIMIT}

    def session_file(self, name: str, relative: str) -> Path:
        """A session file on the allowlist, resolved and checked to stay inside its session folder."""
        folder = self._session_dir(name)
        if not self._allowed(folder, relative):
            raise Refused(HTTPStatus.NOT_FOUND, f"{relative} is not a file the dashboard serves")
        path = (folder / relative).resolve()
        if not path.is_relative_to(folder) or not path.is_file():
            raise Refused(HTTPStatus.NOT_FOUND, f"{relative} is not a file the dashboard serves")
        return path

    def _session_dir(self, name: str) -> Path:
        root = self.runs_root.resolve()
        if not SESSION_NAME.fullmatch(name) or name in NOT_SESSIONS:
            raise Refused(HTTPStatus.NOT_FOUND, f"{name!r} is not a session folder")
        folder = (root / name).resolve()
        if folder.parent != root or not folder.is_dir() or not ((folder / SESSION_FILE).exists()
                                                                 or (folder / "trace.jsonl").exists()):  # fmt: skip
            raise Refused(HTTPStatus.NOT_FOUND, f"{name!r} is not a session folder")
        return folder

    @staticmethod
    def _allowed(folder: Path, relative: str) -> bool:
        for pattern in SESSION_FILES:
            match = pattern.fullmatch(relative)
            if match:
                task = match.groupdict().get("task")
                return task is None or record.is_task_folder(folder / task)
        return False

    def task_summary(self, name: str, task: str) -> dict[str, Any]:
        folder = self._session_dir(name)
        task_dir = (folder / task).resolve()
        if task_dir.parent != folder or not record.is_task_folder(task_dir):
            raise Refused(HTTPStatus.NOT_FOUND, f"{task!r} is not a task folder of {name}")
        return {"lines": folder_summary(task_dir)}


class Server(ThreadingHTTPServer):
    """One thread per request; requests only read state or put work on queues."""

    daemon_threads = True

    def __init__(self, app: Dashboard, port: int) -> None:
        super().__init__(("127.0.0.1", port), Handler)
        self.app = app
        self.port = self.server_address[1]
        self.hosts = {f"127.0.0.1:{self.port}", f"localhost:{self.port}"}
        self.origins = {f"http://{host}" for host in self.hosts}

    @property
    def url(self) -> str:
        return f"http://127.0.0.1:{self.port}/"


def bind(app: Dashboard, port: int) -> Server:
    """A server on `port`, or on the next free one of the following 9; port 0 takes any free port."""
    for candidate in [port] if port == 0 else range(port, port + PORT_TRIES):
        try:
            return Server(app, candidate)
        except OSError:
            continue
    raise OSError(f"ports {port} to {port + PORT_TRIES - 1} are all in use; pass --port")


class Handler(BaseHTTPRequestHandler):
    server: Server
    server_version = "abc-harness"
    sys_version = ""

    def log_message(self, format: str, *args: Any) -> None:
        """Log nothing: a request body may hold a key."""

    def do_GET(self) -> None:
        self._handle(post=False)

    def do_POST(self) -> None:
        self._handle(post=True)

    def _handle(self, post: bool) -> None:
        try:
            self._guard(post)
            path = unquote(urlsplit(self.path).path)
            if post:
                self._send_json(self._post(path, self._body()))
            else:
                self._get(path)
        except Refused as e:
            self._send_json({"error": str(e)}, e.status)
        except (BrokenPipeError, ConnectionResetError):
            pass
        except (ValueError, OSError) as e:  # a path the file system refuses, such as one with a NUL
            self._send_json({"error": f"cannot serve this: {e}"}, HTTPStatus.BAD_REQUEST)
        except Exception as e:  # noqa: BLE001 - the page shows the error instead of waiting for an answer
            self._send_json({"error": f"the dashboard failed: {e!r}"}, HTTPStatus.INTERNAL_SERVER_ERROR)

    def _guard(self, post: bool) -> None:
        if self.headers.get("Host") not in self.server.hosts:
            raise Refused(HTTPStatus.MISDIRECTED_REQUEST, "this dashboard answers only to its own address")
        if post:
            origin = self.headers.get("Origin")
            if origin is not None and origin not in self.server.origins:
                raise Refused(HTTPStatus.FORBIDDEN, "a request from another site is refused")
            if (self.headers.get("Content-Type") or "").split(";")[0].strip().lower() != "application/json":
                raise Refused(HTTPStatus.UNSUPPORTED_MEDIA_TYPE, "send JSON")

    def _body(self) -> dict[str, Any]:
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            length = -1
        if not 0 <= length <= MAX_BODY:
            raise Refused(HTTPStatus.BAD_REQUEST, "the body is missing or too large")
        try:
            body = json.loads(self.rfile.read(length) or b"{}")
        except ValueError:
            raise Refused(HTTPStatus.BAD_REQUEST, "the body is not JSON") from None
        if not isinstance(body, dict):
            raise Refused(HTTPStatus.BAD_REQUEST, "the body must be a JSON object")
        return body

    def _get(self, path: str) -> None:
        app = self.server.app
        if path in ("/", "/index.html"):
            return self._send_static("index.html")
        if path.startswith("/static/"):
            return self._send_static(path.removeprefix("/static/"))
        if path == "/api/sessions":
            return self._send_json(app.sessions())
        if path == "/api/state":
            return self._send_json(app.chat_or_refuse().state())
        if path == "/api/events":
            return self._send_events(app.chat_or_refuse())
        if path == "/api/keys":
            return self._send_json(app.keys_or_refuse().listing())
        if path == "/api/papers":
            return self._send_json(app.papers())
        parts = path.split("/")
        if len(parts) == 4 and parts[:3] == ["", "api", "sessions"]:
            return self._send_json(app.session(parts[3]))
        if len(parts) > 4 and parts[:3] == ["", "api", "sessions"]:
            return self._send_file(app.session_file(parts[3], "/".join(parts[4:])))
        if len(parts) == 5 and parts[:3] == ["", "api", "summary"]:
            return self._send_json(app.task_summary(parts[3], parts[4]))
        raise Refused(HTTPStatus.NOT_FOUND, f"no such page: {path}")

    def _post(self, path: str, body: dict[str, Any]) -> dict[str, Any]:
        actions: dict[str, Callable[[], dict[str, Any]]] = {
            "/api/request": lambda: self.server.app.chat_or_refuse().request(body),
            "/api/answer": lambda: self.server.app.chat_or_refuse().answer(body),
            "/api/stop": lambda: self.server.app.chat_or_refuse().stop(),
            "/api/session": lambda: self.server.app.chat_or_refuse().session(body),
            "/api/settings": lambda: self.server.app.chat_or_refuse().settings(body),
            "/api/keys": lambda: self.server.app.save_keys(body),
        }
        if path not in actions:
            raise Refused(HTTPStatus.NOT_FOUND, f"no such action: {path}")
        return actions[path]()

    def _send_events(self, chat: PageChat) -> None:
        """Server-sent events: every output item after the one the page saw last, then each new one."""
        try:
            seen = int(self.headers.get("Last-Event-ID") or 0)
        except ValueError:
            seen = 0
        if seen > chat.seq:  # the page saw a dashboard that has since restarted: send everything
            seen = 0
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "text/event-stream; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        redact = self.server.app.redact
        while True:
            items = chat.since(seen, PING_SECONDS)
            text = "".join(f"id: {item['seq']}\ndata: {redact(json.dumps(item, ensure_ascii=False))}\n\n"
                           for item in items) or ": ping\n\n"  # fmt: skip
            self.wfile.write(text.encode())
            self.wfile.flush()
            if items:
                seen = items[-1]["seq"]

    def _send_static(self, name: str) -> None:
        if name not in STATIC_FILES:
            raise Refused(HTTPStatus.NOT_FOUND, f"no such file: {name}")
        kind = mimetypes.guess_type(name)[0] or "application/octet-stream"
        self._send((STATIC / name).read_bytes(), f"{kind}; charset=utf-8", PAGE_POLICY)

    def _send_file(self, path: Path) -> None:
        if path.suffix in TEXT_TYPES:
            text = self.server.app.redact(path.read_text(encoding="utf-8", errors="replace"))
            return self._send(text.encode(), "text/plain; charset=utf-8", FILE_POLICY)
        self._send(path.read_bytes(), mimetypes.guess_type(path.name)[0] or "application/octet-stream", FILE_POLICY)

    def _send_json(self, data: dict[str, Any], status: HTTPStatus = HTTPStatus.OK) -> None:
        text = self.server.app.redact(json.dumps(data, ensure_ascii=False, default=str))
        self._send(text.encode(), "application/json; charset=utf-8", FILE_POLICY, status)

    def _send(self, body: bytes, kind: str, policy: str, status: HTTPStatus = HTTPStatus.OK) -> None:
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Content-Security-Policy", policy)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)


def serve(app: Dashboard, port: int = DEFAULT_PORT, open_browser: bool = True,
          write: Callable[[str], None] = lambda text: print(text, flush=True)) -> int:
    """Serve the page until Ctrl-C. The server runs in a daemon thread; the main thread waits."""
    try:
        server = bind(app, port)
    except OSError as e:
        write(f"error: {e}")
        return 2
    threading.Thread(target=server.serve_forever, name="dashboard", daemon=True).start()
    write(f"ABC Harness dashboard: {server.url} (only this machine can open it).")
    write("Ctrl-C here stops a running task; with none running it quits.")
    if open_browser:
        webbrowser.open(server.url)
    try:
        if app.chat is not None:
            return app.chat.run()
        while True:
            time.sleep(0.5)
    except KeyboardInterrupt:
        return 0
    finally:
        server.shutdown()
        server.server_close()
        write("Bye.")
