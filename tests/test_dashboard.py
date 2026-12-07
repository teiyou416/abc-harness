"""The dashboard's server, driven over HTTP on a free port: its guards, the files it serves, and the sessions it lists."""

from __future__ import annotations

import http.client
import json
import shutil
import threading
import time

import pytest
from doubles.fake_runner import FakeRunner
from doubles.scripted_model import (
    ScriptedModel,
    last_tool_result,
    run_last_proposed,
    text_turn,
    tool_turn,
    write_metrics,
)
from test_literature import blocksim_plan

from abc_harness.agent.model import API_KEY_NAMES
from abc_harness.agent.session import ChatSession
from abc_harness.interfaces.common.session_loop import AUTO_MODE, ChatSetup
from abc_harness.interfaces.web.page_chat import PageChat
from abc_harness.interfaces.web.server import Dashboard, Defaults, Keys, bind
from abc_harness.planning.approval import read_decisions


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


def test_the_paper_menu_lists_the_library_by_title_and_label(tmp_path, served):
    library = tmp_path / "papers"
    (library / "FC").mkdir(parents=True)
    (library / "FC" / "Draft Copy.pdf").touch()
    (library / "Manual.PDF").touch()
    (library / "index.json").write_text(json.dumps({"a" * 64: {"path": "FC/Draft Copy.pdf", "title": "Consensus Latency"}}))
    setup = ChatSetup(None, FakeRunner(), key=lambda _name: None, literature=None, redact=lambda s: s,
                      library_dir=library, skills_dir=tmp_path / "skills", time_limit_seconds=600, llm_call_limit=50,
                      cloud_limit_usd=3.0)  # fmt: skip
    chat = PageChat(setup, lambda resume=None: ChatSession(tmp_path / "runs", resume=resume), ("scripted-model", "high"))
    client = served(Dashboard(tmp_path / "runs", lambda s: s, chat))
    # The label is what Send puts in the request, the same text the terminal's @ menu inserts.
    assert client.json("GET", "/api/papers") == (200, {"papers": [
        {"label": "papers/FC/Draft Copy.pdf", "title": "Consensus Latency"},
        {"label": "papers/Manual.PDF", "title": "Manual"},
    ]})
    setup.library_dir = tmp_path / "missing"
    assert client.json("GET", "/api/papers") == (200, {"papers": []})
    assert served(Dashboard(tmp_path / "runs", lambda s: s)).get("/api/papers")[0] == 404
    assert client.get("/static/papers.js")[0] == 200


def test_the_page_and_its_files_are_served_with_a_strict_policy(runs, served):
    client = served(Dashboard(runs, lambda s: s))
    status, headers, body = client.get("/")
    assert status == 200 and b"<title>ABC Harness</title>" in body
    assert "script-src 'self'" in headers["Content-Security-Policy"]
    status, headers, _ = client.get("/static/app.js")
    assert status == 200 and headers["Content-Type"].startswith("text/javascript")
    assert client.get("/static/../server.py")[0] == 404
    assert client.get("/static/nothing.js")[0] == 404


def test_the_page_loads_only_files_the_server_serves():
    import re

    from abc_harness.interfaces.web.server import STATIC, STATIC_FILES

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
    tree = {entry["path"]: entry["open"] for entry in detail["tree"]}  # every file is named; few may be opened
    assert tree["session.md"] and tree[f"{task.name}/report.md"] and not detail["more"]
    assert tree["trace.jsonl"] is False and tree[f"{task.name}/record/raw.tar.gz"] is False
    assert set(detail["files"]) == {path for path, served in tree.items() if served}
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


# The chat in the page. The chat loop runs on the test's main thread, as it does in `abc-harness dashboard`, so
# Stop's SIGINT reaches it; a driver thread plays the page over HTTP and quits the chat when it is done.


def wait_for(client, predicate, timeout=10.0):
    end = time.monotonic() + timeout
    while True:
        _, state = client.json("GET", "/api/state")
        if predicate(state):
            return state
        if time.monotonic() > end:
            raise AssertionError(f"timed out waiting; the last state was {state}")
        time.sleep(0.02)


def idle(state):
    return state["session"] is not None and not state["busy"]


def pending(kind):
    return lambda state: (state["pending"] or {}).get("kind") == kind


def drive(tmp_path, model, script, runner=None, auto=False, runs=None, keys=None):
    """Run `script(client, chat)` against a dashboard whose chat loop runs here; return the chat."""
    setup = ChatSetup(model, runner or FakeRunner(), key=lambda _name: None, literature=None, redact=lambda s: s,
                      library_dir=None, skills_dir=tmp_path / "skills", time_limit_seconds=600, llm_call_limit=50,
                      cloud_limit_usd=3.0, auto={"on": auto})  # fmt: skip
    runs = runs or tmp_path / "runs"
    chat = PageChat(setup, lambda resume=None: ChatSession(runs, resume=resume), ("scripted-model", "high"))
    server = bind(Dashboard(runs, lambda s: s, chat, keys), 0)
    threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True).start()
    client = Client(server.port)
    errors = []

    def driver():
        try:
            wait_for(client, idle)
            script(client, chat)
        except BaseException as e:  # noqa: BLE001 - re-raised on the main thread
            errors.append(e)
        finally:
            if chat.in_turn:  # never leave the loop waiting
                chat.stop_asked = True
                chat.stop_task()
            chat.quit()

    thread = threading.Thread(target=driver, daemon=True)
    thread.start()
    try:
        assert chat.run() == 0
    finally:
        thread.join(10)
        server.shutdown()
        server.server_close()
    if errors:
        raise errors[0]
    return chat


def events(client, until, timeout=10.0, last_seen=None):
    """Read the event stream from its start (or after `last_seen`) until `until(item)`; return the items read."""
    connection = http.client.HTTPConnection("127.0.0.1", client.port, timeout=timeout)
    headers = {"Host": client.host} | ({"Last-Event-ID": str(last_seen)} if last_seen is not None else {})
    connection.request("GET", "/api/events", headers=headers)
    response = connection.getresponse()
    assert response.status == 200 and response.getheader("Content-Type").startswith("text/event-stream")
    items = []
    try:
        while True:
            line = response.fp.readline().decode()
            if line.startswith("data: "):
                items.append(json.loads(line[6:]))
                if until(items[-1]):
                    return items
    finally:
        connection.close()


def decisions(session_dir):
    return [json.loads(line)["decision"] for line in (session_dir / "trace.jsonl").read_text().splitlines()
            if '"plan_decision"' in line]  # fmt: skip


def test_a_request_runs_through_approval_and_its_output_arrives_over_sse(tmp_path):
    def script(client, chat):
        assert client.json("POST", "/api/request", {"text": "Run it."})[0] == 200
        waiting = wait_for(client, pending("plan"))
        plan = waiting["pending"]
        assert "Plan:" in plan["plan"]
        assert waiting["usage"]["llm_calls"] >= 1 and waiting["limits"]["llm_call_limit"] == 50  # the rings
        status, body = client.json("POST", "/api/request", {"text": "Another."})
        assert status == 409 and "running" in body["error"]  # one request at a time
        assert client.json("POST", "/api/answer", {"id": "wrong", "decision": "approve"})[0] == 409
        assert client.json("POST", "/api/answer", {"id": plan["id"], "decision": "approve"})[0] == 200
        assert wait_for(client, idle)["usage"] is None  # no task runs
        lines = [i["text"] for i in events(client, lambda i: "Report:" in i.get("text", "")) if i["type"] == "line"]
        assert lines[1] == "› Run it." and any("approved" in line for line in lines)
        assert not any("Run statistics" in line or line.startswith("Task ") for line in lines)  # developer mode is off
        later = events(client, lambda i: True, last_seen=3)
        assert later[0]["seq"] == 4  # a reconnecting page gets what it missed
        restarted = events(client, lambda i: True, last_seen=10**6)
        assert restarted[0]["seq"] == 1  # a page from before a restart gets everything

    chat = drive(tmp_path, ScriptedModel(experiment()), script)
    (turn,) = chat.loop.session.turns
    assert turn.status == "completed" and read_decisions(turn.folder / "record")[-1].decided_by == "researcher"


def test_a_question_is_answered_from_the_page(tmp_path):
    model = ScriptedModel([tool_turn("ask_researcher", {"question": "Which delay?"}),
                           lambda messages: text_turn(f"You said {last_tool_result(messages)['content']}")])  # fmt: skip

    def script(client, chat):
        client.json("POST", "/api/request", {"text": "Plan something."})
        prompt = wait_for(client, pending("question"))["pending"]
        assert prompt["question"] == "Which delay?"
        client.json("POST", "/api/answer", {"id": prompt["id"], "answer": "60 seconds"})
        wait_for(client, idle)
        lines = [i for i in events(client, lambda i: i.get("kind") == "answer") if i["type"] == "line"]
        assert lines[-1]["kind"] == "answer" and "60 seconds" in lines[-1]["text"]  # the page renders it as Markdown
        assert all("kind" not in i for i in lines[:-1] if i["text"].startswith("›"))

    chat = drive(tmp_path, model, script)
    assert "60 seconds" in chat.loop.session.turns[0].summary


def test_revise_and_reject_record_the_researchers_decision(tmp_path):
    model = ScriptedModel([tool_turn("propose_plan", blocksim_plan()), write_metrics("blocksim"), run_last_proposed,
                           tool_turn("propose_plan", blocksim_plan()), run_last_proposed, text_turn("Not run.")])  # fmt: skip

    def script(client, chat):
        client.json("POST", "/api/request", {"text": "Run it."})
        plan = wait_for(client, pending("plan"))["pending"]
        status, body = client.json("POST", "/api/answer", {"id": plan["id"], "decision": "revise"})
        assert status == 400 and "comment" in body["error"]
        assert client.json("POST", "/api/answer", {"id": plan["id"], "decision": "maybe"})[0] == 400
        client.json("POST", "/api/answer", {"id": plan["id"], "decision": "revise", "comment": "Use 5 seeds."})
        second = wait_for(client, lambda s: pending("plan")(s) and s["pending"]["id"] != plan["id"])["pending"]
        client.json("POST", "/api/answer", {"id": second["id"], "decision": "reject", "comment": "Not now."})
        wait_for(client, idle)

    chat = drive(tmp_path, model, script)
    assert decisions(chat.loop.session.dir) == ["revise", "reject"]


def test_auto_mode_from_the_page_approves_without_a_prompt(tmp_path):
    def script(client, chat):
        assert client.json("POST", "/api/settings", {"auto": "yes"})[0] == 400
        client.json("POST", "/api/settings", {"auto": True})
        assert client.json("GET", "/api/state")[1]["auto"] is True
        client.json("POST", "/api/request", {"text": "Run it."})
        wait_for(client, lambda s: idle(s) and s["session"]["tasks"])

    chat = drive(tmp_path, ScriptedModel(experiment()), script)
    (turn,) = chat.loop.session.turns
    assert read_decisions(turn.folder / "record")[-1].decided_by == AUTO_MODE


def test_developer_mode_from_the_page_shows_the_task_id_and_run_statistics(tmp_path):
    def script(client, chat):
        assert client.json("POST", "/api/settings", {"developer": "yes"})[0] == 400
        client.json("POST", "/api/settings", {"developer": True})
        assert client.json("GET", "/api/state")[1]["developer"] is True
        client.json("POST", "/api/request", {"text": "Run it."})
        lines = [i["text"] for i in events(client, lambda i: "Run statistics" in i.get("text", "")) if i["type"] == "line"]
        assert any(line.startswith("Task ") for line in lines)

    drive(tmp_path, ScriptedModel(experiment()), script, auto=True)


def test_stop_ends_the_running_task_with_its_report_and_the_chat_goes_on(tmp_path):
    started, released = threading.Event(), threading.Event()

    def slow(run_id, workdir):
        started.set()
        while not released.is_set():
            time.sleep(0.02)  # Stop's SIGINT interrupts this on the main thread

    runner = FakeRunner(inspect=slow)
    model = ScriptedModel([*experiment()[:3], text_turn("Still here.")])

    def script(client, chat):
        assert client.json("POST", "/api/stop", {})[0] == 409  # nothing runs yet
        client.json("POST", "/api/request", {"text": "Run it."})
        plan = wait_for(client, pending("plan"))["pending"]
        client.json("POST", "/api/answer", {"id": plan["id"], "decision": "approve"})
        assert started.wait(10)
        assert client.json("POST", "/api/stop", {})[0] == 200
        wait_for(client, idle)
        client.json("POST", "/api/request", {"text": "Are you there?"})
        wait_for(client, lambda s: idle(s) and len(s["session"]["tasks"]) == 2)

    try:
        chat = drive(tmp_path, model, script, runner=runner)
    finally:
        released.set()
    stopped, after = chat.loop.session.turns
    assert stopped.status == "failed" and "interrupted" in stopped.stop_reason
    assert (stopped.folder / "report.md").exists() and runner.cleanups == [stopped.task_id]
    assert after.status == "not_executed"
    assert any("Stopped the task" in i.get("text", "") for i in chat.log)


def test_new_and_resume_from_the_page(tmp_path):
    runs = tmp_path / "runs"
    held = ChatSession(runs)  # another harness holds this session open
    held.run_turn("Hello?", ScriptedModel([text_turn("Hi.")]), FakeRunner(), lambda q: "", lambda p: ("approve", ""))
    ended = ChatSession(runs)
    ended.run_turn("Earlier?", ScriptedModel([text_turn("Yes.")]), FakeRunner(), lambda q: "", lambda p: ("approve", ""))
    ended_name = ended.close().name

    def script(client, chat):
        first = client.json("GET", "/api/state")[1]["session"]["id"]
        status, body = client.json("POST", "/api/session", {"action": "resume", "folder": held.dir.name})
        assert status == 409 and "open in a running harness" in body["error"]
        assert client.json("GET", "/api/state")[1]["session"]["id"] == first  # still open
        assert client.json("POST", "/api/session", {"action": "new"})[0] == 200
        assert client.json("GET", "/api/state")[1]["session"]["id"] != first
        assert client.json("POST", "/api/session", {"action": "resume", "folder": ended_name})[0] == 200
        session = client.json("GET", "/api/state")[1]["session"]
        assert session["folder"] == ended_name and session["resumed"] == 1
        marks = [i for i in chat.log if i["type"] == "session"]  # where the page starts each session's output
        assert len(marks) == 3 and marks[-1] == {**marks[-1], "folder": ended_name, "resumed": 1}

    try:
        drive(tmp_path, ScriptedModel([]), script, runs=runs)
    finally:
        held.close()


def test_a_model_without_its_key_is_refused_and_named(tmp_path):
    def script(client, chat):
        status, body = client.json("POST", "/api/settings", {"model": "claude-opus-5-5"})
        assert status == 409 and "ANTHROPIC_API_KEY" in body["error"]
        assert client.json("POST", "/api/settings", {"model": "no-such-model"})[0] == 400
        assert client.json("GET", "/api/state")[1]["model"] == "scripted-model"

    drive(tmp_path, ScriptedModel([]), script)


def test_without_a_model_a_request_says_what_is_missing(tmp_path):
    def script(client, chat):
        chat.setup.model = None
        chat.wanted = ("deepseek-flash", "high")
        assert client.json("GET", "/api/state")[1]["model_ready"] is False
        client.json("POST", "/api/request", {"text": "Hello?"})
        wait_for(client, idle)
        assert any("DEEPSEEK_API_KEY" in i.get("text", "") for i in chat.log)

    chat = drive(tmp_path, ScriptedModel([]), script)
    assert chat.loop.session.turns == []


# The Keys page

KEY = "sk-test-0123456789abcdef"


def keys_for(tmp_path):
    env = tmp_path / "keys.env"
    env.write_text("# my keys\nABC_HARNESS_RUNNER=docker\n")
    return Keys(env, (*API_KEY_NAMES, "MODAL_TOKEN_ID", "MODAL_TOKEN_SECRET"), ("MODAL_TOKEN_ID", "MODAL_TOKEN_SECRET"),
                Defaults("ABC_HARNESS_AUTO", "ABC_HARNESS_DEV", "ABC_HARNESS_MODEL", "ABC_HARNESS_EFFORT",
                         "deepseek-flash", "high"))  # fmt: skip


@pytest.fixture
def no_host_keys(monkeypatch):
    for name in (*API_KEY_NAMES, "MODAL_TOKEN_ID", "MODAL_TOKEN_SECRET", "ABC_HARNESS_MODEL", "ABC_HARNESS_EFFORT",
                 "ABC_HARNESS_AUTO", "ABC_HARNESS_DEV"):
        monkeypatch.delenv(name, raising=False)


def test_keys_are_saved_to_env_and_never_sent_back(tmp_path, served, no_host_keys):
    keys = keys_for(tmp_path)
    client = served(Dashboard(tmp_path / "runs", keys.redact, keys=keys))
    status, listing = client.json("GET", "/api/keys")
    deepseek = next(p for p in listing["providers"] if p["key"] == "DEEPSEEK_API_KEY")
    assert status == 200 and not deepseek["set"] and "deepseek-flash" in deepseek["models"] and deepseek["where"]
    status, _, body = client.call("POST", "/api/keys", {"values": {"DEEPSEEK_API_KEY": f"  {KEY} \n", "OPENAI_API_KEY": ""},
                                                        "default_model": "deepseek-v4-pro"})
    saved = json.loads(body)
    assert status == 200 and saved["saved"] == ["ABC_HARNESS_MODEL", "DEEPSEEK_API_KEY"] and KEY.encode() not in body
    assert next(p for p in saved["providers"] if p["key"] == "DEEPSEEK_API_KEY")["set"]
    assert saved["default_model"] == "deepseek-v4-pro"
    text = keys.env_file.read_text()
    assert f"DEEPSEEK_API_KEY={KEY}" in text and "# my keys" in text and "OPENAI_API_KEY" not in text
    assert keys.get("DEEPSEEK_API_KEY") == KEY  # the next task uses it without a restart
    assert keys.redact(f"leaked {KEY}") == "leaked [REDACTED]"  # and redaction covers it at once
    assert KEY.encode() not in client.get("/api/keys")[2]


@pytest.mark.parametrize("body", [
    {"values": {"DEEPSEEK_API_KEY": KEY, "OPENAI_API_KEY": "sk-two words"}},  # a space: nothing is saved
    {"values": {"DEEPSEEK_API_KEY": KEY, "PATH": "/tmp"}},  # not a key the page sets
    {"values": {"DEEPSEEK_API_KEY": KEY}, "default_model": "no-such-model"},
    {"values": {"DEEPSEEK_API_KEY": 12345}},
    {"values": {}},
])
def test_a_refused_value_saves_nothing(tmp_path, served, no_host_keys, body):
    keys = keys_for(tmp_path)
    before = keys.env_file.read_text()
    client = served(Dashboard(tmp_path / "runs", keys.redact, keys=keys))
    status, _, answer = client.call("POST", "/api/keys", body)
    assert status == 400 and KEY.encode() not in answer and b"two words" not in answer
    assert keys.env_file.read_text() == before and not keys.has("DEEPSEEK_API_KEY")


def test_the_chat_names_a_missing_key_until_the_keys_page_saves_it(tmp_path, no_host_keys):
    keys = keys_for(tmp_path)

    def script(client, chat):
        chat.setup.model, chat.setup.key = None, keys.get
        chat.wanted = ("deepseek-flash", "high")
        chat.missing_keys = lambda model: [n for n in ("DEEPSEEK_API_KEY",) if not keys.has(n)]
        assert client.json("GET", "/api/state")[1]["missing_keys"] == ["DEEPSEEK_API_KEY"]
        status, _ = client.json("POST", "/api/keys", {"values": {"DEEPSEEK_API_KEY": KEY}})
        assert status == 200 and client.json("GET", "/api/state")[1]["missing_keys"] == []
        assert chat.setup.switch("deepseek-flash", "high") is None  # the model can be made now

    drive(tmp_path, ScriptedModel([]), script, keys=keys)



# The Manage page: defaults, prompts, skills


def test_defaults_are_saved_to_env_and_switch_the_open_chat(tmp_path, no_host_keys):
    keys = keys_for(tmp_path)

    def script(client, chat):
        status, shown = client.json("GET", "/api/defaults")
        assert status == 200 and shown["auto"] is False and shown["model"] == "deepseek-flash"
        assert shown["effort"] == "high" and "high" in shown["efforts"]["deepseek-flash"]
        status, saved = client.json("POST", "/api/defaults", {"auto": True, "developer": True,
                                                              "model": "deepseek-flash", "effort": "low"})
        assert status == 200 and saved["auto"] and saved["developer"] and saved["effort"] == "low"
        text = keys.env_file.read_text()
        assert "ABC_HARNESS_AUTO=1" in text and "ABC_HARNESS_DEV=1" in text and "ABC_HARNESS_EFFORT=low" in text
        assert "# my keys" in text  # the rest of .env stays
        state = client.json("GET", "/api/state")[1]
        assert state["auto"] and state["developer"]  # the open chat uses them now

    drive(tmp_path, ScriptedModel([]), script, keys=keys)


@pytest.mark.parametrize("body", [
    {"auto": "yes", "developer": False, "model": "deepseek-flash", "effort": "high"},
    {"auto": False, "developer": False, "model": "no-such-model", "effort": "high"},
    {"auto": False, "developer": False, "model": "deepseek-flash", "effort": "huge"},
    {"auto": False, "developer": False},
])
def test_a_refused_default_saves_nothing(tmp_path, served, no_host_keys, body):
    keys = keys_for(tmp_path)
    before = keys.env_file.read_text()
    client = served(Dashboard(tmp_path / "runs", keys.redact, keys=keys))
    assert client.call("POST", "/api/defaults", body)[0] == 400
    assert keys.env_file.read_text() == before


def test_a_prompt_is_saved_as_the_researchers_copy_and_reset(tmp_path, served):
    from abc_harness.agent import loop

    client = served(Dashboard(tmp_path / "runs", lambda s: s))
    status, listing = client.json("GET", "/api/prompts")
    soul = next(p for p in listing["prompts"] if p["name"] == "SOUL.md")
    assert status == 200 and not soul["custom"] and soul["text"] == loop.builtin_prompt("SOUL.md")
    assert [p["name"] for p in listing["prompts"]] == ["SOUL.md", "rules.md"]

    status, listing = client.json("POST", "/api/prompts", {"name": "SOUL.md", "text": "# Who you are\nA careful one."})
    assert status == 200 and next(p for p in listing["prompts"] if p["name"] == "SOUL.md")["custom"]
    assert (loop.custom_prompt_dir() / "SOUL.md").read_text() == "# Who you are\nA careful one.\n"
    assert loop.system_prompt().startswith("# Who you are\nA careful one.")  # the next task runs with it

    assert client.json("POST", "/api/prompts", {"name": "SOUL.md", "reset": True})[0] == 200
    assert not (loop.custom_prompt_dir() / "SOUL.md").exists()
    assert loop.system_prompt().startswith(loop.builtin_prompt("SOUL.md").strip())


@pytest.mark.parametrize("body", [
    {"name": "compact.md", "text": "x"},  # only SOUL.md and rules.md are the researcher's to edit
    {"name": "../.env", "text": "x"},
    {"name": "rules.md", "text": "   "},
])
def test_a_refused_prompt_writes_nothing(tmp_path, served, body):
    from abc_harness.agent import loop

    client = served(Dashboard(tmp_path / "runs", lambda s: s))
    assert client.call("POST", "/api/prompts", body)[0] == 400
    assert not loop.custom_prompt_dir().exists()


SKILL = "---\nname: formal-tone\ndescription: Use for every answer\n---\nWrite formally.\n"


def test_a_skill_is_created_edited_and_deleted(tmp_path, served):
    from abc_harness.tools.read_skill import BUILTIN_TEMPLATE, load_skills

    skills = tmp_path / "skills"
    client = served(Dashboard(tmp_path / "runs", lambda s: s, skills_dir=skills))
    listing = client.json("GET", "/api/skills")[1]
    assert listing["skills"] == []
    # An installed harness keeps skills outside its checkout, so the template comes from the harness's own.
    assert listing["template"] == BUILTIN_TEMPLATE.read_text(encoding="utf-8") != ""
    status, listing = client.json("POST", "/api/skills", {"name": "formal-tone", "action": "create", "text": SKILL})
    assert status == 200 and [s["name"] for s in listing["skills"]] == ["formal-tone"]
    assert load_skills(skills)["formal-tone"].body == "Write formally."
    assert client.call("POST", "/api/skills", {"name": "formal-tone", "action": "create", "text": SKILL})[0] == 409

    edited = SKILL.replace("formally", "plainly")
    assert client.json("POST", "/api/skills", {"name": "formal-tone", "action": "save", "text": edited})[0] == 200
    assert load_skills(skills)["formal-tone"].body == "Write plainly."

    assert client.json("POST", "/api/skills", {"name": "formal-tone", "action": "delete"})[0] == 200
    assert load_skills(skills) == {} and not (skills / "formal-tone").exists()


@pytest.mark.parametrize("body", [
    {"name": "formal-tone", "action": "create", "text": SKILL.replace("name: formal-tone", "name: other")},
    {"name": "formal-tone", "action": "create", "text": "no front matter"},
    {"name": "../escape", "action": "create", "text": SKILL},
    {"name": "example", "action": "create", "text": SKILL},  # the template is never loaded
    {"name": "formal-tone", "action": "save", "text": SKILL},  # nothing to save over
])
def test_a_refused_skill_writes_nothing(tmp_path, served, body):
    skills = tmp_path / "skills"
    client = served(Dashboard(tmp_path / "runs", lambda s: s, skills_dir=skills))
    assert client.call("POST", "/api/skills", body)[0] in (400, 404)
    assert not skills.exists()
