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
from dataclasses import dataclass
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlsplit

from abc_harness.agent.loop import EDITABLE_PROMPTS, builtin_prompt, custom_prompt_dir, custom_prompts
from abc_harness.agent.model import MODELS, efforts_of
from abc_harness.agent.secrets import Secrets, save_env_values
from abc_harness.agent.session import resumable_sessions
from abc_harness.execution import record
from abc_harness.execution.experiment_index import session_rows
from abc_harness.execution.sessions import SESSION_FILE
from abc_harness.interfaces.common.events import folder_summary
from abc_harness.interfaces.common.keys import WHERE
from abc_harness.interfaces.common.papers import paper_options
from abc_harness.interfaces.web.page_chat import PageChat, Refused
from abc_harness.tools.read_skill import (
    BUILTIN_TEMPLATE,
    NAME,
    SKILL_FILE,
    TEMPLATE,
    SkillError,
    check_skill,
    parse_skill,
)

STATIC = Path(__file__).parent / "static"
STATIC_FILES = ("index.html", "style.css", "app.js", "markdown.js", "sessions.js", "chat.js", "papers.js", "keys.js",
                "manage.js")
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


@dataclass(frozen=True)
class Defaults:
    """The names in `.env` of the researcher's defaults, and the harness's own model and effort without them."""

    auto: str
    developer: str
    model: str
    effort: str
    model_default: str
    effort_default: str

    @property
    def names(self) -> tuple[str, ...]:
        return self.auto, self.developer, self.model, self.effort


class Keys:
    """The API keys and Modal token in `.env`, and the researcher's defaults there, read again after the page saves
    one: the next task uses it without a restart and `redact` covers it at once. Only the names in `keys`, `modal`
    and `defaults` can be saved, and no answer ever holds a key or any part of one (AGENTS.md hard rule 5)."""

    def __init__(self, env_file: Path, names: tuple[str, ...], modal: tuple[str, ...], defaults: Defaults) -> None:
        self.env_file, self.modal, self.settings = env_file, modal, defaults
        self.names = (*names, *defaults.names)
        self.model_setting, self.fallback_model = defaults.model, defaults.model_default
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

    def defaults(self) -> dict[str, Any]:
        """Auto mode, developer mode, the model and the effort that chat, ask and the dashboard start with."""
        names = self.settings

        def switch(name: str) -> bool:
            return (self.get(name) or "").strip().lower() in ("1", "true", "on")

        model = self.get(names.model) or names.model_default
        model = model if model in MODELS else names.model_default
        effort = (self.get(names.effort) or names.effort_default).lower()
        return {"auto": switch(names.auto), "developer": switch(names.developer), "model": model, "effort": effort,
                "efforts": {name: list(efforts_of(spec)) for name, spec in MODELS.items()},
                "env_file": str(self.env_file)}  # fmt: skip

    def save_defaults(self, body: dict[str, Any]) -> dict[str, Any]:
        """Save all four defaults, or nothing. Returns them as saved."""
        names = self.settings
        auto, developer, model, effort = (body.get(k) for k in ("auto", "developer", "model", "effort"))
        if not isinstance(auto, bool) or not isinstance(developer, bool):
            raise Refused(HTTPStatus.BAD_REQUEST, "auto and developer are true or false; nothing was saved")
        if model not in MODELS:
            raise Refused(HTTPStatus.BAD_REQUEST, f"unknown model {model!r}; nothing was saved")
        if effort not in efforts_of(MODELS[model]):
            raise Refused(HTTPStatus.BAD_REQUEST, f"{model} accepts effort {', '.join(efforts_of(MODELS[model]))}; "
                                                  "nothing was saved")  # fmt: skip
        save_env_values(self.env_file, {names.auto: "1" if auto else "0", names.developer: "1" if developer else "0",
                                        names.model: model, names.effort: effort})  # fmt: skip
        self.reload()
        return {"auto": auto, "developer": developer, "model": model, "effort": effort}


class Dashboard:
    """What the server serves. `redact` scrubs keys from everything sent to the browser."""

    def __init__(self, runs_root: Path, redact: Callable[[str], str], chat: PageChat | None = None,
                 keys: Keys | None = None, skills_dir: Path | None = None) -> None:  # fmt: skip
        self.runs_root = runs_root
        self.redact = redact
        self.chat = chat
        self.keys = keys
        self.skills_dir = skills_dir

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

    def save_defaults(self, body: dict[str, Any]) -> dict[str, Any]:
        """Save the defaults to `.env`, and switch the open chat to them too. A model whose key is missing is saved
        as the default, and the open chat keeps the model it has; `note` says so."""
        keys = self.keys_or_refuse()
        saved = keys.save_defaults(body)
        note = ""
        if self.chat is not None:
            self.chat.settings({"auto": saved["auto"], "developer": saved["developer"]})
            try:
                self.chat.settings({"model": saved["model"], "effort": saved["effort"]})
            except Refused as e:
                self.chat.wanted = (saved["model"], saved["effort"])  # made once its key is saved
                note = f"Saved; this chat keeps its model for now: {e}"
        return {**keys.defaults(), "note": note}

    # The researcher's own copies of SOUL.md and rules.md, in prompts/ in ABC_HOME; without one, the harness's

    def prompts(self) -> dict[str, Any]:
        custom = custom_prompts()
        return {"dir": str(custom_prompt_dir()), "prompts": [
            {"name": name, "custom": name in custom,
             "text": custom[name].read_text(encoding="utf-8") if name in custom else builtin_prompt(name)}
            for name in EDITABLE_PROMPTS]}  # fmt: skip

    def save_prompt(self, body: dict[str, Any]) -> dict[str, Any]:
        """Save the researcher's copy of one editable prompt, or remove it (`reset`) to use the harness's again.
        The next task runs with it; its manifest records each prompt's SHA-256 and which were the researcher's."""
        name = body.get("name")
        if name not in EDITABLE_PROMPTS:
            raise Refused(HTTPStatus.BAD_REQUEST, f"only {' and '.join(EDITABLE_PROMPTS)} can be edited")
        path = custom_prompt_dir() / name
        if body.get("reset") is True:
            path.unlink(missing_ok=True)
            return self.prompts()
        text = body.get("text")
        if not isinstance(text, str) or not text.strip():
            raise Refused(HTTPStatus.BAD_REQUEST, f"{name} cannot be empty; reset it to use the harness's own")
        path.parent.mkdir(parents=True, exist_ok=True)
        _write_text(path, text.strip() + "\n")
        return self.prompts()

    # The researcher's skills, skills/<name>/SKILL.md (skills/README.md)

    def skills(self) -> dict[str, Any]:
        folder = self._skills_or_refuse()
        rows = []
        for path in sorted(folder.glob(f"*/{SKILL_FILE}")) if folder.is_dir() else []:
            if path.parent.name == TEMPLATE:
                continue
            try:
                parse_skill(path)
                error = ""
            except SkillError as e:
                error = str(e)
            rows.append({"name": path.parent.name, "text": path.read_text(encoding="utf-8"), "error": error})
        template = folder / TEMPLATE / SKILL_FILE
        template = template if template.is_file() else BUILTIN_TEMPLATE
        return {"dir": str(folder), "skills": rows,
                "template": template.read_text(encoding="utf-8") if template.is_file() else ""}  # fmt: skip

    def save_skill(self, body: dict[str, Any]) -> dict[str, Any]:
        """Create, change or delete one skill. A skill is checked as the agent's loader would check it before it is
        written, so a saved skill never stops a task."""
        folder = self._skills_or_refuse()
        name, action = body.get("name"), body.get("action")
        if not isinstance(name, str) or not NAME.match(name) or name == TEMPLATE:
            raise Refused(HTTPStatus.BAD_REQUEST, "a skill's name uses lowercase letters, digits and hyphens, "
                                                  "such as 'formal-tone'")  # fmt: skip
        if action not in ("create", "save", "delete"):
            raise Refused(HTTPStatus.BAD_REQUEST, "action is create, save or delete")
        path = folder / name / SKILL_FILE
        if action == "delete":
            path.unlink(missing_ok=True)
            if path.parent.is_dir() and not any(path.parent.iterdir()):
                path.parent.rmdir()
            return self.skills()
        if action == "create" and path.exists():
            raise Refused(HTTPStatus.CONFLICT, f"a skill named {name!r} already exists")
        if action == "save" and not path.exists():
            raise Refused(HTTPStatus.NOT_FOUND, f"no skill named {name!r}")
        text = body.get("text")
        if not isinstance(text, str):
            raise Refused(HTTPStatus.BAD_REQUEST, "text is the whole SKILL.md")
        try:
            check_skill(text, path)
        except SkillError as e:
            raise Refused(HTTPStatus.BAD_REQUEST, f"{e}; nothing was saved") from None
        path.parent.mkdir(parents=True, exist_ok=True)
        _write_text(path, text.strip() + "\n")
        return self.skills()

    def _skills_or_refuse(self) -> Path:
        if self.skills_dir is None:
            raise Refused(HTTPStatus.NOT_FOUND, "this dashboard does not manage skills")
        return self.skills_dir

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


def _write_text(path: Path, text: str) -> None:
    """Write through a temporary file in the same folder, so a task never reads half a file."""
    temporary = path.with_name(f".{path.name}.tmp")
    temporary.write_text(text, encoding="utf-8")
    temporary.replace(path)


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
        if path == "/api/defaults":
            return self._send_json(app.keys_or_refuse().defaults())
        if path == "/api/prompts":
            return self._send_json(app.prompts())
        if path == "/api/skills":
            return self._send_json(app.skills())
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
            "/api/defaults": lambda: self.server.app.save_defaults(body),
            "/api/prompts": lambda: self.server.app.save_prompt(body),
            "/api/skills": lambda: self.server.app.save_skill(body),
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
