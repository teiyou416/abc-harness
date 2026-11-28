"""ScriptedModel replaces the Claude API in agent tests.

It replays a fixed list of turns. A turn is either a ModelTurn or a function
that builds one from the conversation so far, which lets a script use the
plan_version that an earlier propose_plan call returned.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

from abc_harness.agent.model import ModelDeadlineExceeded, ModelTurn, RetryNotice

Step = ModelTurn | Callable[[list[dict[str, Any]]], ModelTurn]


def tool_turn(name: str, tool_input: dict[str, Any], text: str = "", thinking: str = "") -> ModelTurn:
    content: list[dict[str, Any]] = [{"type": "thinking", "thinking": thinking, "signature": "sig"}] if thinking else []
    content += [{"type": "text", "text": text}] if text else []
    content.append({"type": "tool_use", "id": f"toolu_{name}_{abs(hash(json.dumps(tool_input))) % 10**8}",
                    "name": name, "input": tool_input})  # fmt: skip
    return ModelTurn(content=content, stop_reason="tool_use", model="scripted", usage={"input_tokens": 100})


def text_turn(text: str, stop_reason: str = "end_turn") -> ModelTurn:
    return ModelTurn(content=[{"type": "text", "text": text}], stop_reason=stop_reason, model="scripted",
                     usage={"input_tokens": 100, "output_tokens": 20})  # fmt: skip


def last_tool_result(messages: list[dict[str, Any]]) -> dict[str, Any]:
    """Return the most recent tool_result block the harness sent back."""
    for message in reversed(messages):
        if message["role"] == "user" and isinstance(message["content"], list):
            return message["content"][-1]
    raise AssertionError("no tool result yet")


def run_last_proposed(messages: list[dict[str, Any]]) -> ModelTurn:
    """Call run_plan with the plan_version from the latest propose_plan result, however many turns back."""
    for message in reversed(messages):
        if message["role"] == "user" and isinstance(message["content"], list):
            content = message["content"][0].get("content")
            if isinstance(content, str) and content.startswith('{"plan_version"'):
                return tool_turn("run_plan", {"plan_version": json.loads(content)["plan_version"]})
    raise AssertionError("no plan proposed")


class ScriptedModel:
    name = "scripted-model"

    def __init__(self, steps: list[Step], clock: Any = None, seconds_per_call: float = 0.0) -> None:
        self.steps = list(steps)
        self.clock = clock  # a FakeClock; each call advances it by seconds_per_call
        self.seconds_per_call = seconds_per_call
        self.calls: list[list[dict[str, Any]]] = []
        self.requests: list[dict[str, Any]] = []

    def create(
        self,
        system: str,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
        max_tokens: int = 65_536,
        timeout_seconds: float | None = None,
        on_retry: RetryNotice | None = None,
    ) -> ModelTurn:
        self.calls.append(json.loads(json.dumps(messages)))
        self.requests.append({"system": system, "tools": [t["name"] for t in tools], "max_tokens": max_tokens,
                              "timeout_seconds": timeout_seconds})  # fmt: skip
        if self.clock:
            if timeout_seconds is not None and self.seconds_per_call > timeout_seconds:
                self.clock.advance(timeout_seconds)
                raise ModelDeadlineExceeded("scripted call outlasted its deadline")
            self.clock.advance(self.seconds_per_call)
        if not self.steps:
            raise AssertionError("ScriptedModel ran out of steps")
        step = self.steps.pop(0)
        return step(messages) if callable(step) else step


EXAMPLE_METRICS = Path(__file__).resolve().parents[2] / "examples" / "metrics"


def write_metrics(simulator: str = "simblock", script: str | None = None) -> ModelTurn:
    """The agent writes its metric script in the playground: by default the simulator's example."""
    content = script if script is not None else (EXAMPLE_METRICS / f"{simulator}.py").read_text()
    return tool_turn("run_command", {"command": write_command("/work/analysis/metrics.py", content)})


def write_command(path: str, content: str) -> str:
    """A shell command that writes `content` to `path` in the playground."""
    return f"mkdir -p $(dirname {path}) && cat > {path} <<'ABC_EOF'\n{content.rstrip(chr(10))}\nABC_EOF"
