"""The chat session the dashboard page drives (docs/dashboard.md).

The chat session loop runs on the main thread (`PageChat.run`), as `run_chat` does in the terminal, and reads its
requests from a queue the server fills. Server threads only put work on queues and read state; they never call
the agent. A question or a plan to approve becomes the pending prompt, which the page answers with
POST /api/answer. Stop sends SIGINT to the process itself, the path Ctrl-C takes in the terminal: the task stops,
its containers are removed and its report is written. The output the page shows is what the terminal shows, as
plain text: the lines `common.events.EventText` gives for each trace event, its status, and the lines the loop
writes after each task. The one exception is the agent's final reply (kind `answer`), which the page renders as
Markdown.
"""

from __future__ import annotations

import os
import queue
import signal
import threading
import uuid
from collections.abc import Callable
from http import HTTPStatus
from typing import Any

from abc_harness.agent.model import EFFORTS, MODELS, closest_effort, efforts_of
from abc_harness.agent.session import ChatSession, Turn
from abc_harness.execution.runner import RunnerError
from abc_harness.execution.sessions import ResumeError
from abc_harness.interfaces.common.events import EventText
from abc_harness.interfaces.common.session_loop import ChatSetup, SessionLoop

LOG_LIMIT = 2000  # output items kept for a page that connects later or reloads
DECISIONS = ("approve", "revise", "reject")


class Refused(Exception):
    """A request the dashboard will not serve: its HTTP status and the reason, which the page shows."""

    def __init__(self, status: HTTPStatus, reason: str) -> None:
        super().__init__(reason)
        self.status = status


class PageChat:
    """The chat session the page drives. `run()` is its loop and must run on the main thread; every other method
    is called from a server thread and only reads state or puts work on a queue.

    `setup` builds each task. Its model may be None when the dashboard started without the model's key; then
    `wanted` (model name, effort) is made when a request comes. `make_runner` makes the runner the same way
    when `setup.runner` is None. `stop` interrupts the running task; by default it sends SIGINT to this process.
    `missing_keys(model)` names the keys a task with that model would lack.
    """

    def __init__(
        self, setup: ChatSetup, new_session: Callable[..., ChatSession], wanted: tuple[str, str],
        make_runner: Callable[[], Any] | None = None, stop: Callable[[], None] | None = None,
        missing_keys: Callable[[str], list[str]] | None = None,
    ) -> None:
        self.setup = setup
        self.missing_keys = missing_keys or (lambda model: [])
        self.new_session = new_session
        self.wanted = wanted
        self.make_runner = make_runner
        self.stop_task = stop or (lambda: os.kill(os.getpid(), signal.SIGINT))
        self.cond = threading.Condition()
        self.log: list[dict[str, Any]] = []
        self.seq = 0
        self.pending: dict[str, Any] | None = None
        self.answers: queue.Queue[dict[str, Any]] = queue.Queue()
        self.commands: queue.Queue[dict[str, Any]] = queue.Queue()
        self.busy = False  # a request or session change is queued or running
        self.in_turn = False  # a task is running
        self.stop_asked = False  # the page asked to stop it
        self.loop: SessionLoop | None = None
        self.status = ""
        self.event_text = EventText()

    # The main thread

    def run(self) -> int:
        """Run the chat session until `quit()` or Ctrl-C with no task running. Returns the exit status."""
        on_main = threading.current_thread() is threading.main_thread()
        previous = signal.signal(signal.SIGINT, self._on_sigint) if on_main else None
        try:
            self.loop = SessionLoop(self.new_session, self._turn, self.setup.skills, developer=self.setup.developer)
            self._session_opened()
            self._line(f"Chat session {self.loop.session.session_id} (folder: {self.loop.session.dir}).")
            while True:
                try:
                    command = self.commands.get(timeout=0.2)
                except queue.Empty:
                    continue
                if command["do"] == "quit":
                    return 0
                self._do(command)
        except KeyboardInterrupt:
            return 0
        finally:
            if self.loop is not None:
                self.loop.close()
            if on_main:
                signal.signal(signal.SIGINT, previous)

    def _on_sigint(self, signum: int, frame: Any) -> None:
        """Ctrl-C, or Stop on the page. A running task stops either way. With none running, Ctrl-C in the
        terminal quits, and a Stop that came too late does nothing."""
        from_page, self.stop_asked = self.stop_asked, False
        if self.in_turn or not from_page:
            raise KeyboardInterrupt

    def _do(self, command: dict[str, Any]) -> None:
        result: dict[str, Any] = {"ok": True}
        try:
            assert self.loop is not None
            if command["do"] == "request":
                self._request(command["text"])
            elif command["do"] == "new":
                session = self.loop.new()
                self._session_opened()
                self._line(f"New chat session {session.session_id}; earlier tasks are forgotten.")
            elif command["do"] == "resume":
                session = self.loop.resume(command["folder"])
                self._session_opened()
                self._line(f"Resumed the chat session in {session.dir}: {session.resumed} earlier requests.")
        except ResumeError as e:
            result = {"error": str(e)}
        finally:
            with self.cond:
                self.busy = False
            self.publish({"type": "state"})
            if "reply" in command:
                command["reply"].put(result)

    def _session_opened(self) -> None:
        """Mark where the output of a newly opened session starts: the page shows only what follows the last mark."""
        assert self.loop is not None
        session = self.loop.session
        self.publish({"type": "session", "folder": session.dir.name, "resumed": session.resumed})

    def _request(self, text: str) -> None:
        assert self.loop is not None
        self._line(f"› {text}")
        problem = self._ready()
        if problem:
            self._line(f"! {problem}")
            return
        self.in_turn = True
        try:
            lines = self.loop.request(text)
        finally:
            self.in_turn = False
            self._set_status("")
        for line in lines:
            self._line(line)

    def _ready(self) -> str | None:
        """Make the model and the runner if the dashboard started without them. Returns why it cannot."""
        if self.setup.model is None:
            problem = self.setup.switch(*self.wanted)
            if problem:
                return problem
        if self.setup.runner is None and self.make_runner is not None:
            try:
                self.setup.runner = self.make_runner()
            except (RunnerError, ValueError) as e:
                return str(e)
        return None

    def _turn(self, session: ChatSession, text: str) -> Turn:
        return self.setup.run_turn(session, text, self._ask, self._review, on_event=self._event,
                                   on_start=self._started, show=self._line)  # fmt: skip

    def _started(self, task: Any) -> None:
        if not self.setup.developer["on"]:
            return
        self._line(f"Task {task.task_id} in session folder {task.session.dir} (a folder of its own once a plan is "
                   "approved)")  # fmt: skip

    def _event(self, event: dict[str, Any]) -> None:
        status, lines = self.event_text(event)
        for kind, text in lines:
            self._line(text, kind)
        if status is not None:
            self._set_status(status[0])

    def _ask(self, question: str) -> str:
        self._line(f"Question from the agent: {question}")
        answer = str(self._wait({"kind": "question", "question": question}).get("answer", ""))
        self._line(f"Your answer: {answer}")
        return answer

    def _review(self, plan: Any) -> tuple[str, str]:
        reply = self._wait({"kind": "plan", "plan": plan.render()})
        return reply["decision"], reply.get("comment", "")

    def _wait(self, prompt: dict[str, Any]) -> dict[str, Any]:
        """Publish `prompt` and block until the page answers it. Ctrl-C or Stop interrupts the wait."""
        prompt["id"] = uuid.uuid4().hex[:12]
        with self.cond:
            self.pending = prompt
        self.publish({"type": "prompt", "prompt": prompt})
        try:
            while True:
                try:
                    answer = self.answers.get(timeout=0.2)
                except queue.Empty:
                    continue
                if answer.get("id") == prompt["id"]:
                    return answer
        finally:
            with self.cond:
                self.pending = None
            self.publish({"type": "prompt", "prompt": None})

    # Output to the page

    def publish(self, item: dict[str, Any]) -> None:
        with self.cond:
            self.seq += 1
            self.log.append({**item, "seq": self.seq})
            del self.log[:-LOG_LIMIT]
            self.cond.notify_all()

    def since(self, seq: int, timeout: float) -> list[dict[str, Any]]:
        """The items after `seq`, waiting up to `timeout` seconds for one."""
        with self.cond:
            if self.seq <= seq:
                self.cond.wait(timeout)
            return [item for item in self.log if item["seq"] > seq]

    def _line(self, text: str, kind: str = "") -> None:
        self.publish({"type": "line", "text": text, **({"kind": kind} if kind else {})})

    def _set_status(self, text: str) -> None:
        if text != self.status:
            self.status = text
            self.publish({"type": "status", "text": text, "spend": self.setup.spend.short(), "usage": self._usage()})

    def _usage(self) -> dict[str, float] | None:
        """What the running task has used of its limits, or None with no task running."""
        budget = self.setup.budget_in_use
        if not self.in_turn or budget is None:
            return None
        return {"active_seconds": round(budget.active_seconds, 1), "llm_calls": budget.llm_calls,
                "cloud_usd": round(budget.cloud_usd, 4)}  # fmt: skip

    def _current(self) -> tuple[str, str]:
        """The model and effort the next task uses."""
        model = self.setup.model
        if model is None:
            return self.wanted
        return model.name, getattr(model, "effort", None) or self.wanted[1]

    def quit(self) -> None:
        self.commands.put({"do": "quit"})

    # Server threads

    def state(self) -> dict[str, Any]:
        setup = self.setup
        name, effort = self._current()
        spec = MODELS.get(name)
        session = self.loop.session if self.loop is not None else None
        with self.cond:
            busy, pending, seq = self.busy, self.pending, self.seq
        return {
            "seq": seq,
            "session": None if session is None else {
                "id": session.session_id, "folder": session.dir.name, "resumed": session.resumed,
                "tasks": [{"task_id": t.task_id, "question": t.question, "status": t.status, "model": t.model,
                           "reply": t.is_reply, "folder": t.folder.name if t.folder else None}
                          for t in list(session.turns)],
            },
            "busy": busy, "running": self.in_turn, "pending": pending, "status": self.status,
            "auto": setup.auto["on"], "developer": setup.developer["on"],
            "model": name, "effort": effort, "model_ready": setup.model is not None,
            "models": setup.available(), "efforts": list(efforts_of(spec)) if spec else list(EFFORTS),
            "limits": {"time_limit_seconds": setup.time_limit_seconds, "llm_call_limit": setup.llm_call_limit,
                       "cloud_limit_usd": setup.cloud_limit_usd},
            "usage": self._usage(),
            "spend": setup.spend.lines(), "spend_short": setup.spend.short(),
            "missing_keys": self.missing_keys(name),
        }  # fmt: skip

    def request(self, body: dict[str, Any]) -> dict[str, Any]:
        text = str(body.get("text") or "").strip()
        if not text:
            raise Refused(HTTPStatus.BAD_REQUEST, "type a request first")
        with self.cond:
            if self.loop is None:
                raise Refused(HTTPStatus.SERVICE_UNAVAILABLE, "the chat session is still starting")
            if self.busy:
                raise Refused(HTTPStatus.CONFLICT, "a task is running; wait for it to end, or press Stop")
            self.busy = True
        self.commands.put({"do": "request", "text": text})
        return {"ok": True}

    def answer(self, body: dict[str, Any]) -> dict[str, Any]:
        with self.cond:
            pending = self.pending
        if pending is None or body.get("id") != pending["id"]:
            raise Refused(HTTPStatus.CONFLICT, "no question or plan is waiting for this answer")
        if pending["kind"] == "question":
            self.answers.put({"id": pending["id"], "answer": str(body.get("answer") or "").strip()})
            return {"ok": True}
        decision, comment = body.get("decision"), str(body.get("comment") or "").strip()
        if decision not in DECISIONS:
            raise Refused(HTTPStatus.BAD_REQUEST, f"decide one of: {', '.join(DECISIONS)}")
        if decision == "revise" and not comment:
            raise Refused(HTTPStatus.BAD_REQUEST, "a revision needs a comment")
        self.answers.put({"id": pending["id"], "decision": decision, "comment": comment})
        return {"ok": True}

    def stop(self) -> dict[str, Any]:
        if not self.in_turn:
            raise Refused(HTTPStatus.CONFLICT, "no task is running")
        self.stop_asked = True
        self.stop_task()
        return {"ok": True}

    def session(self, body: dict[str, Any]) -> dict[str, Any]:
        action, folder = body.get("action"), body.get("folder")
        if action not in ("new", "resume") or (action == "resume" and not (isinstance(folder, str) and folder)):
            raise Refused(HTTPStatus.BAD_REQUEST, 'send {"action": "new"} or {"action": "resume", "folder": ...}')
        with self.cond:
            if self.loop is None or self.busy:
                raise Refused(HTTPStatus.CONFLICT, "a task is running; wait for it to end, or press Stop")
            self.busy = True
        reply: queue.Queue[dict[str, Any]] = queue.Queue()
        self.commands.put({"do": action, "folder": folder, "reply": reply})
        result = reply.get(timeout=120)
        if "error" in result:
            raise Refused(HTTPStatus.CONFLICT, result["error"])
        return result

    def keys_saved(self, names: list[str], default_model: str | None) -> None:
        """After the page saved keys: the following tasks use them. A running task keeps the clients it has."""
        setup = self.setup
        if setup.model is None:
            if default_model in MODELS:
                self.wanted = (default_model, closest_effort(default_model, self.wanted[1]))
            setup.switch(*self.wanted)  # stays None while its key is still missing
        elif setup.model is not None and MODELS.get(setup.model.name) and \
                MODELS[setup.model.name].provider.key_name in names:  # fmt: skip
            setup.switch(*self._current())  # a new key for the model in use
        if setup.runner is not None and self.make_runner is not None and any("MODAL" in n for n in names):
            setup.runner = None  # made again, with the new token, when the next request comes
        self._line(f"Saved {', '.join(names)}; the following tasks use them.")
        self.publish({"type": "state"})

    def settings(self, body: dict[str, Any]) -> dict[str, Any]:
        """Auto mode, developer mode, the model or the effort for the following tasks."""
        setup = self.setup
        if "developer" in body:
            if not isinstance(body["developer"], bool):
                raise Refused(HTTPStatus.BAD_REQUEST, "developer is true or false")
            setup.developer["on"] = body["developer"]
        if "auto" in body:
            if not isinstance(body["auto"], bool):
                raise Refused(HTTPStatus.BAD_REQUEST, "auto is true or false")
            setup.auto["on"] = body["auto"]
            self._line("Auto mode is on: every plan is approved without asking you, and its record and report "
                       "say so." if body["auto"] else "Auto mode is off: you approve each plan.")  # fmt: skip
        name, effort = self._current()
        if "model" in body or "effort" in body:
            name = str(body.get("model") or name)
            effort = str(body["effort"]) if "effort" in body else closest_effort(name, effort)
            if name not in MODELS:
                raise Refused(HTTPStatus.BAD_REQUEST, f"unknown model {name!r}")
            if effort not in efforts_of(MODELS[name]):
                raise Refused(HTTPStatus.BAD_REQUEST, f"{name} accepts effort {', '.join(efforts_of(MODELS[name]))}")
            problem = setup.switch(name, effort)
            if problem:
                raise Refused(HTTPStatus.CONFLICT, problem)
            self.wanted = (name, effort)
            self._line(f"The following tasks use {name}, effort {effort}. Earlier tasks keep the model they ran with.")
        self.publish({"type": "state"})
        return {"ok": True}

