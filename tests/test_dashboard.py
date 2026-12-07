"""The dashboard's server, driven over HTTP on a free port: its guards, the files it serves, and the sessions it lists."""

from __future__ import annotations

import http.client
import json
import shutil
import threading

import pytest
from doubles.fake_runner import FakeRunner
from doubles.scripted_model import ScriptedModel, run_last_proposed, text_turn, tool_turn, write_metrics
from test_literature import blocksim_plan

from abc_harness.agent.session import ChatSession
from abc_harness.interfaces.dashboard import Dashboard, bind


def experiment(answer="The 60 s delay raised the stale rate."):
    return [tool_turn("propose_plan", blocksim_plan()), write_metrics("blocksim"), run_last_proposed, text_turn(answer)]


class Client:
    def __init__(self, port):
        self.port = port
        self.host = f"127.0.0.1:{port}"

    def call(self, method, path, body=None, headers=None):
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        sent = {"Host": self.host}
        if body is not None:
            sent["Content-Type"] = "application/json"
            body = json.dumps(body) if not isinstance(body, (bytes, str)) else body
        sent.update(headers or {})
        connection.request(method, path, body=body, headers=sent)
        response = connection.getresponse()
        data = response.read()
        connection.close()
        return response.status, dict(response.getheaders()), data

    def get(self, path, **kw):
        return self.call("GET", path, **kw)

    def json(self, method, path, body=None, **kw):
        status, _, data = self.call(method, path, body, **kw)
        return status, json.loads(data)


@pytest.fixture
def served(tmp_path):
    """A server on a free port over a runs folder; stopped after the test."""
    servers = []

    def start(app):
        server = bind(app, 0)
        threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True).start()
        servers.append(server)
        return Client(server.port)

    yield start
    for server in servers:
        server.shutdown()
        server.server_close()


@pytest.fixture(scope="module")
def one_session(tmp_path_factory):
    root = tmp_path_factory.mktemp("built") / "runs"
    session = ChatSession(root)
    session.run_turn("Run it.", ScriptedModel(experiment()), FakeRunner(), lambda q: "", lambda plan: ("approve", ""))
    session.close()
    return root


@pytest.fixture
def runs(one_session, tmp_path):
    """A runs folder with one ended chat session holding one kept task, and a secret-looking file beside it."""
    root = tmp_path / "runs"
    shutil.copytree(one_session, root, symlinks=True)
    (tmp_path / ".env").write_text("DEEPSEEK_API_KEY=sk-secret-value-123\n")
    return root


def session_and_task(runs):
    (session,) = [p for p in runs.iterdir() if p.is_dir() and not p.name.startswith(".")]
    (task,) = [p for p in session.iterdir() if p.is_dir()]
    return session, task


def test_the_page_and_its_files_are_served_with_a_strict_policy(runs, served):
    client = served(Dashboard(runs, lambda s: s))
    status, headers, body = client.get("/")
    assert status == 200 and b"<title>ABC Harness</title>" in body
    assert "script-src 'self'" in headers["Content-Security-Policy"]
    status, headers, _ = client.get("/static/app.js")
    assert status == 200 and headers["Content-Type"].startswith("text/javascript")
    assert client.get("/static/../dashboard.py")[0] == 404
    assert client.get("/static/nothing.js")[0] == 404


def test_the_page_loads_only_files_the_server_serves():
    import re

    from abc_harness.interfaces.dashboard import STATIC, STATIC_FILES

    page = (STATIC / "index.html").read_text()
    loaded = set(re.findall(r'(?:src|href)="/static/([^"]+)"', page))
    assert loaded and loaded <= set(STATIC_FILES) and all((STATIC / name).is_file() for name in STATIC_FILES)
    assert "<script>" not in page and "style=" not in page  # the policy allows no inline script or style


def test_sessions_are_listed_and_their_files_read(runs, served):
    client = served(Dashboard(runs, lambda s: s))
    session, task = session_and_task(runs)
    status, listing = client.json("GET", "/api/sessions")
    (row,) = listing["sessions"]
    assert status == 200 and row["folder"] == session.name and row["kept_tasks"] == 1 and row["resumable"]
    status, detail = client.json("GET", f"/api/sessions/{session.name}")
    assert "session.md" in detail["files"] and f"{task.name}/report.md" in detail["files"]
    assert not any(f.endswith("trace.jsonl") or "raw" in f for f in detail["files"])
    assert detail["tasks"][0]["folder"] == task.name and any("Run statistics" in s for s in detail["tasks"][0]["summary"])
    status, headers, body = client.get(f"/api/sessions/{session.name}/{task.name}/report.md")
    assert status == 200 and headers["Content-Type"] == "text/plain; charset=utf-8"
    assert headers["Content-Security-Policy"].startswith("sandbox") and body.startswith(b"#")
    status, summary = client.json("GET", f"/api/summary/{session.name}/{task.name}")
    assert status == 200 and summary["lines"]


@pytest.mark.parametrize("path", [
    "/api/sessions/{session}/trace.jsonl",  # in the session, not on the allowlist
    "/api/sessions/{session}/{task}/record/raw.tar.gz",
    "/api/sessions/{session}/../.env",
    "/api/sessions/{session}/%2e%2e/.env",
    "/api/sessions/{session}/{task}/../../.env",
    "/api/sessions/../.env",
    "/api/sessions/.cache/index.sqlite",
    "/api/sessions/tuning/x/report.md",
    "/api/sessions/{session}/session.md%00",
])
def test_paths_outside_the_allowlist_are_refused(runs, served, path):
    client = served(Dashboard(runs, lambda s: s))
    session, task = session_and_task(runs)
    status, _, body = client.get(path.format(session=session.name, task=task.name))
    assert status in (400, 404) and b"sk-secret" not in body


def test_a_symlink_out_of_the_session_is_refused(runs, served, tmp_path):
    client = served(Dashboard(runs, lambda s: s))
    session, task = session_and_task(runs)
    (task / "report.md").unlink()
    (task / "report.md").symlink_to(tmp_path / ".env")
    assert client.get(f"/api/sessions/{session.name}/{task.name}/report.md")[0] == 404


@pytest.mark.parametrize("host", ["evil.example:80", "127.0.0.1", "localhost:1", None])
def test_a_request_for_another_host_is_refused(runs, served, host):
    client = served(Dashboard(runs, lambda s: s))
    headers = {"Host": host} if host else {"Host": ""}
    assert client.get("/api/sessions", headers=headers)[0] == 421
    assert client.get("/", headers={"Host": f"localhost:{client.port}"})[0] == 200


def test_a_post_from_another_origin_or_without_json_is_refused(runs, served):
    client = served(Dashboard(runs, lambda s: s))
    status, body = client.json("POST", "/api/nothing", {}, headers={"Origin": "http://evil.example"})
    assert status == 403 and "another site" in body["error"]
    status, body = client.json("POST", "/api/nothing", "a=1", headers={"Content-Type": "application/x-www-form-urlencoded"})
    assert status == 415
    status, body = client.json("POST", "/api/nothing", "{not json")
    assert status == 400


def test_every_response_is_redacted(runs, served):
    session, task = session_and_task(runs)
    report = task / "report.md"
    report.write_text(report.read_text() + "\nleaked sk-secret-value-123\n")
    client = served(Dashboard(runs, lambda s: s.replace("sk-secret-value-123", "[REDACTED]")))
    _, _, body = client.get(f"/api/sessions/{session.name}/{task.name}/report.md")
    assert b"sk-secret" not in body and b"[REDACTED]" in body
