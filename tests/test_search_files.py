"""search_files: line search and file listing, limited to the paths read_file may read."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest
from doubles.fake_runner import FakeRunner
from doubles.scripted_model import ScriptedModel, text_turn, tool_turn

from abc_harness.agent.loop import run_agent_task
from abc_harness.execution.task import Task
from abc_harness.tools import HANDLERS, ToolContext, ToolError

SOURCE = Path(__file__).resolve().parent / "fixtures" / "simblock" / "source"
CONFIG = "task/sim/main/java/simblock/settings/SimulationConfiguration.java"  # a copy of the fixture source


@pytest.fixture
def ctx(tmp_path):
    task = Task(FakeRunner(), tmp_path / "runs")
    task._keep("a plan")  # the task folder, as after the first approval
    shutil.copytree(SOURCE, task.folder / "sim")
    return ToolContext(task, ask=lambda q: "", review=lambda plan: ("approve", ""))


def search(ctx, **args):
    return HANDLERS["search_files"](ctx, args)


def test_matching_lines_come_back_as_readable_paths_with_line_numbers(ctx):
    result = search(ctx, path="task/sim/", pattern=r"NUM_OF_NODES\s*=", glob="*.java")
    lines = result.splitlines()
    assert lines[0].startswith("[2 matching lines in 1 files under task/sim/")
    assert lines[1] == f"{CONFIG}:6: public static final int NUM_OF_NODES = 300; // 600;//800;//6000;"
    # The path and line work with read_file as they are.
    path, line = lines[1].split(":")[:2]
    read = HANDLERS["read_file"](ctx, {"path": path, "offset": int(line), "limit": 1})
    assert "NUM_OF_NODES = 300" in read


def test_without_a_pattern_it_lists_files_by_name(ctx):
    result = search(ctx, path="task/sim", glob="*.java")
    assert result.splitlines()[1:] == [CONFIG, "task/sim/main/java/simblock/simulator/Main.java"]
    assert "No file matches." in search(ctx, path="task/sim", glob="*.py")


@pytest.mark.parametrize("path", ["task", "task/", "examples", "examples/"])
def test_read_file_lists_the_top_of_task_and_examples(ctx, path):
    result = HANDLERS["read_file"](ctx, {"path": path})
    assert result.startswith(f"[{path}: directory, ")
    if path.startswith("task"):
        assert "sim/" in result.splitlines()


def test_case_and_result_limits(ctx):
    assert "No line matches." in search(ctx, path="task/sim", pattern="num_of_nodes")
    assert "[2 matching lines" in search(ctx, path="task/sim", pattern="num_of_nodes", ignore_case=True)
    capped = search(ctx, path="task/sim", pattern=".", max_results=3)
    assert "showing the first 3" in capped and len(capped.splitlines()) == 4


def test_files_held_in_memory_are_searched_with_those_on_disk_and_binary_files_are_not(ctx):
    ctx.task.memory_files["papers/p.txt"] = "intro\nThe stale rate was 0.41% at 12.6 s.\n"
    (ctx.task.folder / "papers").mkdir()
    (ctx.task.folder / "papers" / "fig.png").write_bytes(b"\x89PNG\r\n\x1a\n\0\0stale rate")
    result = search(ctx, path="task/papers/", pattern="stale rate")
    assert result.splitlines()[1:] == ["task/papers/p.txt:2: The stale rate was 0.41% at 12.6 s."]
    assert search(ctx, path="task/papers/p.txt", pattern="intro").splitlines()[1] == "task/papers/p.txt:1: intro"
    listing = HANDLERS["read_file"](ctx, {"path": "task/papers"})
    assert "fig.png (" in listing and "p.txt (" in listing and "in memory" in listing


def test_before_approval_task_holds_only_what_is_in_memory(tmp_path):
    task = Task(FakeRunner(), tmp_path / "runs")
    task.memory_files["history.md"] = "# Transcript\nline two\n"
    ctx = ToolContext(task, ask=lambda q: "", review=lambda plan: ("approve", ""))
    assert HANDLERS["read_file"](ctx, {"path": "task"}).splitlines()[1] == "history.md (22 characters, in memory)"
    assert "line two" in HANDLERS["read_file"](ctx, {"path": "task/history.md"})
    with pytest.raises(ToolError, match="no folder yet"):
        HANDLERS["read_file"](ctx, {"path": "task/report.md"})


@pytest.mark.parametrize(("args", "message"), [
    ({"path": "/etc", "pattern": "root"}, "path must start with"),
    ({"path": "task/../../..", "pattern": "x"}, "outside task/"),
    ({"path": "source/simblock/", "pattern": "x"}, "read simulator source in the playground"),
    ({"path": "task/sim", "pattern": "("}, "invalid regular expression"),
    ({"path": "task/missing", "pattern": "x"}, "nothing at task/missing"),
    ({"path": "task/sim", "pattern": "x", "max_results": "many"}, "whole number"),
])  # fmt: skip
def test_refused_searches(ctx, args, message):
    with pytest.raises(ToolError, match=message):
        search(ctx, **args)


def test_symlinks_out_of_a_root_are_not_followed(ctx, tmp_path):
    secret = tmp_path / "outside.txt"
    secret.write_text("TOP SECRET\n")
    (ctx.task.folder / "link.txt").symlink_to(secret)
    assert "No line matches." in search(ctx, path="task/", pattern="TOP SECRET")


def test_the_agent_can_search_and_the_call_is_traced(tmp_path):
    model = ScriptedModel([
        tool_turn("search_files", {"path": "examples/", "pattern": "INTERVAL", "glob": "simblock-*.toml"}),
        text_turn("Found it."),
    ])  # fmt: skip
    run_agent_task("Where is the block interval set?", model, FakeRunner(), lambda q: "", lambda p: ("approve", ""),
                   runs_root=tmp_path / "runs")  # fmt: skip
    result = model.calls[1][-1]["content"][0]["content"]
    assert "examples/simblock-baseline.toml:19: INTERVAL = 600000" in result
