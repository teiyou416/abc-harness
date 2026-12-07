"""Code changes: the playground, source snapshots, the validation check, and export, with FakeRunner and
ScriptedModel (docs/project-spec.md, "Code changes" and "Playground")."""

from __future__ import annotations

import json
import sys
import tarfile
from dataclasses import replace

import pytest
from doubles.fake_runner import FakeClock, FakeRunner
from doubles.metrics import mean_check, metrics
from doubles.scripted_model import (
    ScriptedModel,
    last_tool_result,
    text_turn,
    tool_turn,
    write_command,
    write_metrics,
)

from abc_harness.agent.loop import run_agent_task
from abc_harness.execution.export import ExportError, export_task
from abc_harness.execution.limits import Budget
from abc_harness.execution.runner import RunnerError, RunOutcome
from abc_harness.interfaces.cli import prompt_decision
from abc_harness.planning.plan import Plan, PlanError, validate_plan

STRATEGY = "Models/Bitcoin/Strategy.py"
BASE = {"simTime": 86400, "HASH_POWERS": [50, 20, 30]}
FAKE_SNAPSHOT = "0" * 64


def edit_plan(**overrides):
    """A plan with a code change, as the agent proposes it: the description only."""
    plan = {
        "title": "Selfish mining", "question": "q", "simulator": "blocksim",
        "rationale": "BlockSim lacks selfish mining (BS-N2); SimBlock too (SB-N1).", "seeds": [1, 2],
        "metrics": metrics("stale_rate", "node0_block_share"), "run_timeout_seconds": 30, "baseline": BASE,
        "configurations": [{"name": "selfish"}, {"name": "honest", "edits": False}],
        "code_change": {"description": "Strategy.py: node 0 withholds blocks"},
        "validation": {"description": "Eyal and Sirer closed form", "params": {"HASH_POWERS": [1, 2]}, "seeds": [7],
                       "script": mean_check("node0_block_share", 0.625, 0.01)},
    }  # fmt: skip
    plan.update(overrides)
    return plan


def filled(plan):
    """The plan as the harness fills it from a snapshot, for checks that need no playground."""
    if plan.get("code_change"):
        plan = {**plan, "code_change": {**plan["code_change"], "source_snapshot": FAKE_SNAPSHOT, "files": [STRATEGY]}}
    return plan


def run(steps, tmp_path, runner=None, budget=None, review=None):
    runner = runner or FakeRunner()
    model = ScriptedModel(steps)
    result = run_agent_task("Does selfish mining pay?", model, runner, lambda q: "", review or (lambda p: ("approve", "")),
                            runs_root=tmp_path / "runs", budget=budget)  # fmt: skip
    return result, runner, model


def said(model, call):
    """The text of the last tool result the model saw in its `call`-th request."""
    content = model.calls[call][-1]["content"][0]["content"]
    return content if isinstance(content, str) else content[0]["text"]


def change(content="SELFISH = True\n", path=STRATEGY):
    """A playground command that writes one source file of BlockSim."""
    return tool_turn("run_command", {"command": write_command(f"/work/src/blocksim/{path}", content)})


@pytest.mark.parametrize(("change_", "message"), [
    ({"validation": {"description": "incomplete"}}, "validation check needs exactly"),
    ({"code_change": None, "configurations": [{"name": "a"}]}, "validation check belongs"),
    ({"code_change": {"description": " "}}, "needs a description"),
    ({"validation": {**edit_plan()["validation"], "script": "def f(:"}}, "validation script is not valid Python"),
    ({"validation": {**edit_plan()["validation"], "script": " "}}, "validation script must be Python source"),
])  # fmt: skip
def test_code_change_plans_are_validated(change_, message):
    data = filled(edit_plan(**change_))
    data = {k: v for k, v in data.items() if v is not None}
    if isinstance(change_.get("code_change"), dict):
        data["code_change"] = {**change_["code_change"], "source_snapshot": FAKE_SNAPSHOT, "files": [STRATEGY]}
    with pytest.raises(PlanError, match=message):
        validate_plan(data)


def test_a_snapshot_hash_must_be_the_harness_s():
    data = filled(edit_plan())
    data["code_change"]["source_snapshot"] = "abc"
    with pytest.raises(PlanError, match="SHA-256"):
        validate_plan(data)


def test_edits_flag_needs_a_code_change():
    data = edit_plan(configurations=[{"name": "a", "edits": False}])
    del data["code_change"], data["validation"]
    with pytest.raises(PlanError, match="only when the plan has a code change"):
        validate_plan(data)


@pytest.mark.parametrize(("tty", "no_color"), [(True, False), (True, True), (False, False)])
def test_review_diff_colors_follow_terminal_settings(monkeypatch, tty, no_color):
    monkeypatch.setattr(sys.stdout, "isatty", lambda: tty)
    if no_color:
        monkeypatch.setenv("NO_COLOR", "")
    else:
        monkeypatch.delenv("NO_COLOR", raising=False)
    diff = "--- a/src/model.py\n+++ b/src/model.py\n@@ -1,2 +1,2 @@\n keep\n-old\n+new\n"
    plan = replace(validate_plan(filled(edit_plan())), code_diff=diff)
    output = []
    prompt_decision(plan, read=lambda _: "approve", write=output.append)
    if tty and not no_color:
        assert " keep\n\x1b[31m-old\x1b[0m\n\x1b[32m+new\x1b[0m\n" in output[0]
    else:
        assert output[0] == plan.render()


def test_review_shows_the_change_validation_and_which_source_each_configuration_runs():
    text = validate_plan(filled(edit_plan())).render()
    assert "Code change (source snapshot 000000000000; the runs use exactly this):" in text
    assert "Strategy.py: node 0 withholds blocks" in text and f"files: {STRATEGY}" in text
    assert "passes if this script exits 0" in text and "| print(f\"mean node0_block_share" in text
    assert "honest: baseline [original source]" in text and "selfish: baseline [edited source]" in text


def coding_steps(plan=None):
    return [
        tool_turn("run_command", {"command": "ls /work/src/blocksim && grep -rn 'def ' /work/src/blocksim/Main.py"}),
        change(),
        write_metrics("blocksim"),
        tool_turn("propose_plan", plan or edit_plan()),
        run_last_proposed_after_tools,
        text_turn("Done."),
    ]


def run_last_proposed_after_tools(messages):
    """run_plan with the version from the propose_plan result, several turns back."""
    for message in reversed(messages):
        if message["role"] == "user" and isinstance(message["content"], list):
            content = message["content"][0].get("content")
            if isinstance(content, str) and content.startswith('{"plan_version"'):
                return tool_turn("run_plan", {"plan_version": json.loads(content)["plan_version"]})
    raise AssertionError("no plan proposed")


def test_agent_changes_tries_validates_and_runs_both_sources(tmp_path):
    seen = {}
    runner = FakeRunner(inspect=lambda run_id, workdir: seen.setdefault(run_id, (workdir / "src" / STRATEGY).exists()))
    result, runner, model = run(coding_steps(), tmp_path, runner)
    assert result.status == "completed", result.stop_reason
    assert "InputsConfig.py" in said(model, 1)  # the source listing, before any approval
    assert f"[saved changes under /work: src/blocksim/{STRATEGY}]" in said(model, 2)
    validation = next(r for r in seen if r.startswith("validation-"))  # named after the snapshot's hash
    assert seen == {validation: True, "selfish__seed-1": True, "selfish__seed-2": True,
                    "honest__seed-1": False, "honest__seed-2": False}  # fmt: skip
    assert runner.runs[0] == validation and validation.endswith("__seed-7")
    d, rec = result.folder, result.folder / "record"
    plan = json.loads((rec / "plans" / f"{result.manifest['plan_version'][:12]}.json").read_text())
    sha = plan["code_change"]["source_snapshot"]
    assert plan["code_change"]["files"] == [STRATEGY] and validation.endswith(f"-{sha[:8]}__seed-7")
    diff = (rec / "code" / f"snapshot-{sha[:12]}.diff").read_text()
    assert f"--- /dev/null\n+++ b/src/{STRATEGY}" in diff and "+SELFISH = True" in diff
    assert (rec / "code" / f"snapshot-{sha[:12]}.tar.gz").is_file()  # the snapshot's changed files
    assert json.loads((rec / "results.json").read_text())["validations"][-1]["passed"] is True
    report = (d / "report.md").read_text()
    assert "## Code changes and validation" in report and "**passed**" in report
    events = [e["event"] for e in result.events]
    assert events.index("sandbox_finished") < events.index("snapshot_used") < events.index("validation_finished")
    # Export rebuilds the snapshot from the original source and its changed files, checked against its hash.
    archive = export_task(d, runner, tmp_path / "runs" / ".cache" / "export")
    with tarfile.open(archive) as tar:
        names = tar.getnames()
        assert tar.extractfile(f"src/{STRATEGY}").read().decode() == "SELFISH = True\n"
    assert f"snapshot-{sha[:12]}.diff" in names and "report.md" in names


def test_the_review_shows_the_diff_and_the_playground_closes_while_it_waits(tmp_path):
    reviewed = []
    steps = [change(), tool_turn("propose_plan", edit_plan()), text_turn("ok")]
    _, runner, model = run(steps, tmp_path, review=lambda p: reviewed.append(p.render()) or ("revise", "more seeds"))
    assert "+SELFISH = True" in reviewed[0] and "Diff against the original source:" in reviewed[0]
    assert runner.closed  # closed for the review
    result = json.loads(said(model, 2))
    assert result["code_change_files"] == [STRATEGY] and len(result["source_snapshot"]) == 12


def test_a_changed_playground_must_be_described_and_an_unchanged_one_must_not(tmp_path):
    undescribed = {k: v for k, v in edit_plan(configurations=[{"name": "a"}]).items()
                   if k not in ("code_change", "validation")}  # fmt: skip
    steps = [tool_turn("propose_plan", edit_plan()), change(), tool_turn("propose_plan", undescribed),
             text_turn("ok")]  # fmt: skip
    _, runner, model = run(steps, tmp_path)
    assert "matches the original" in said(model, 1)
    assert "differs from the original" in said(model, 3) and "rm -rf /work/src/blocksim" in said(model, 3)
    assert runner.runs == []


def test_a_field_the_harness_would_drop_from_code_change_refuses_the_plan(tmp_path):
    plan = edit_plan()
    nested = {**plan, "code_change": {**plan["code_change"], "validation": plan.pop("validation")}}
    _, runner, model = run([change(), tool_turn("propose_plan", nested), text_turn("ok")], tmp_path)
    assert "code_change takes only `description`, but it also has validation" in said(model, 2)
    assert "next to code_change" in said(model, 2) and runner.runs == []


def test_the_review_warns_about_rewritten_files_and_lists_files_left_out(tmp_path):
    reviewed = []
    steps = [
        tool_turn("run_command", {"command": "echo '# note' >> /work/src/blocksim/InputsConfig.py && "
                                             "touch /work/src/blocksim/result.xlsx"}),
        change(),
        tool_turn("propose_plan", edit_plan()),
        text_turn("ok"),
    ]  # fmt: skip
    run(steps, tmp_path, review=lambda p: reviewed.append(p) or ("revise", "x"))
    plan = reviewed[0]
    assert plan.code_change["files"] == ["InputsConfig.py", STRATEGY]
    assert any("InputsConfig.py, which the entrypoint rewrites" in n for n in plan.code_notes)
    assert any("left out: result.xlsx" in n for n in plan.code_notes)
    assert "entrypoint rewrites" in plan.render()


def test_runs_use_the_approved_snapshot_not_later_playground_changes(tmp_path):
    seen = {}
    runner = FakeRunner(inspect=lambda run_id, workdir: seen.setdefault(run_id, (workdir / "src" / STRATEGY).read_text()
                                                                         if (workdir / "src" / STRATEGY).exists() else None))  # fmt: skip
    plan = {k: v for k, v in edit_plan(configurations=[{"name": "selfish"}]).items() if k != "validation"}
    steps = [change(), write_metrics("blocksim"), tool_turn("propose_plan", plan), change("SELFISH = False\n"),
             run_last_proposed_after_tools, text_turn("Done.")]  # fmt: skip
    result, _, _ = run(steps, tmp_path, runner)
    assert result.status == "completed", result.stop_reason
    assert set(seen.values()) == {"SELFISH = True\n"}
    with tarfile.open(export_task(result.folder, FakeRunner(), tmp_path / "runs" / ".cache" / "export")) as tar:
        assert tar.extractfile(f"src/{STRATEGY}").read().decode() == "SELFISH = True\n"
    # The later playground change never ran; the workspace is working state, removed when the task ends.
    assert not (tmp_path / "runs" / ".cache" / "tmp" / result.task_id).exists()


def test_a_snapshot_changed_behind_the_harness_s_back_does_not_run(tmp_path):
    def tamper(messages):
        snapshots = next((tmp_path / "runs" / ".cache" / "tmp").glob("*/workspace/snapshots"))
        target = next(p for p in snapshots.iterdir() if p.name != ".staging")
        (target / STRATEGY).write_text("tampered\n")
        return run_last_proposed_after_tools(messages)

    plan = {k: v for k, v in edit_plan().items() if k != "validation"}
    steps = [change(), write_metrics("blocksim"), tool_turn("propose_plan", plan), tamper,
             lambda m: text_turn(last_tool_result(m)["content"])]  # fmt: skip
    _, runner, model = run(steps, tmp_path)
    assert "missing or changed" in said(model, 4)
    assert runner.runs == []


def test_failed_validation_stops_the_task_before_any_configuration(tmp_path):
    plan = edit_plan(validation={**edit_plan()["validation"], "script": mean_check("node0_block_share", 0.33, 0.02)})
    result, runner, _ = run(coding_steps(plan), tmp_path)
    assert result.status == "failed"
    assert "validation check failed: mean node0_block_share 0.625, required 0.33 ± 0.02" in result.stop_reason
    assert len(runner.runs) == 1 and runner.runs[0].startswith("validation-")
    assert all(r.status == "missing" for r in result.runs)
    assert "the check script]" in (result.folder / "report.md").read_text()
    assert "**failed**" in (result.folder / "report.md").read_text()


def test_validation_runs_execute_in_parallel_on_a_parallel_runner(tmp_path):
    import threading
    import time

    class Parallel(FakeRunner):
        parallel_runs = 4

        def __init__(self) -> None:
            super().__init__()
            self.active = self.most = 0
            self.count = threading.Lock()

        def run(self, *args, **kwargs):
            with self.count:
                self.active += 1
                self.most = max(self.most, self.active)
            try:
                time.sleep(0.05)
                return super().run(*args, **kwargs)
            finally:
                with self.count:
                    self.active -= 1

    plan = edit_plan(configurations=[{"name": "selfish"}], seeds=[1],
                     validation={**edit_plan()["validation"], "seeds": [7, 8, 9]})
    result, runner, _ = run(coding_steps(plan), tmp_path, Parallel())
    assert result.status == "completed", result.stop_reason
    assert runner.most > 1 and len(runner.runs) == 4
    validations = json.loads((result.folder / "record" / "results.json").read_text())["validations"]
    assert validations[-1]["passed"] is True and validations[-1]["n"] == 3


EVENT_CHECK = """import json, os, sys
DATA = "/data"
for run in sorted(d for d in os.listdir(DATA) if os.path.isdir(os.path.join(DATA, d))):
    seed = json.load(open(os.path.join(DATA, run, "params.json")))["seed"]
    print(f"{run}: seed {seed}, files {sorted(os.listdir(os.path.join(DATA, run)))}")
print("node 0 published its private chain one block early")
sys.exit(1)
"""


def test_a_check_script_reads_raw_output_and_its_reason_stops_the_task(tmp_path):
    plan = edit_plan(validation={**edit_plan()["validation"], "script": EVENT_CHECK})
    result, runner, _ = run(coding_steps(plan), tmp_path)
    assert result.status == "failed" and "published its private chain one block early" in result.stop_reason
    assert "__seed-7: seed 7, files [" in result.stop_reason and "params.json" in result.stop_reason
    assert len(runner.runs) == 1
    validation = json.loads((result.folder / "record" / "results.json").read_text())["validations"][-1]
    assert validation["passed"] is False and validation["check_script"].startswith("code/validation-")
    assert "one block early" in (result.folder / "report.md").read_text()


def test_older_plans_load_as_legacy():
    old = {**edit_plan()["validation"], "metric": "node0_block_share", "expected": 0.625, "tolerance": 0.01}
    del old["script"]
    plan = Plan(filled(edit_plan(validation=old)))
    assert plan.legacy and "passes if the mean node0_block_share is 0.625 ± 0.01" in plan.render()
    permitted = {k: v for k, v in edit_plan().items() if k != "code_change"}
    permitted["permitted_edits"] = [{"path": STRATEGY, "purpose": "x"}]
    assert Plan(permitted).legacy


def test_playground_commands_run_before_approval_and_their_output_is_not_a_result(tmp_path):
    steps = [tool_turn("run_command", {"command": "cat /work/original/blocksim/Main.py | head -n 1"}),
             lambda m: text_turn(last_tool_result(m)["content"])]  # fmt: skip
    result, runner, model = run(steps, tmp_path)
    assert runner.sandbox_calls and "exit code 0" in said(model, 1)
    assert result.status == "not_executed"


def test_only_regular_files_come_back(tmp_path):
    steps = [tool_turn("run_command", {"command": "ln -s /etc/passwd /work/src/blocksim/link.py"}),
             lambda m: text_turn(last_tool_result(m)["content"])]  # fmt: skip
    result, _, model = run(steps, tmp_path)
    assert "[not saved, only regular files are: src/blocksim/link.py]" in said(model, 1)
    assert result.folder is None and not (tmp_path / "runs" / ".cache" / "tmp" / result.task_id).exists()


def test_playground_time_counts_toward_the_task_limit(tmp_path):
    clock = FakeClock()
    runner = FakeRunner(clock=clock, seconds_per_run=8,
                        playground_handler=lambda c, w: RunOutcome(None, True, 2, "partial output"))  # fmt: skip
    steps = [tool_turn("run_command", {"command": "sleep 100"})]
    result, runner, _ = run(steps, tmp_path, runner, budget=Budget(time_limit_seconds=5, clock=clock))
    assert result.status == "stopped_by_limit"
    assert "sandbox command 1" in result.stop_reason
    assert "partial output" in next(e for e in result.events if e["event"] == "sandbox_finished")["output_tail"]


def test_a_playground_the_runner_loses_is_a_tool_error_the_agent_can_recover_from(tmp_path):
    def lost(command, work):
        raise RunnerError("the playground stopped before the command finished")

    steps = [tool_turn("run_command", {"command": "sh run.sh"}), lambda m: text_turn(last_tool_result(m)["content"])]
    result, _, model = run(steps, tmp_path, FakeRunner(playground_handler=lost))
    assert "stopped before the command finished" in said(model, 1) and "reopens the playground" in said(model, 1)
    assert result.status != "failed"


def test_simulator_source_is_read_in_the_playground_not_with_read_file(tmp_path):
    steps = [tool_turn("read_file", {"path": "source/blocksim/"}), text_turn("ok")]
    _, _, model = run(steps, tmp_path)
    assert "read simulator source in the playground" in said(model, 1)


def test_a_plan_without_a_code_change_runs_as_before(tmp_path):
    data = edit_plan(configurations=[{"name": "base"}])
    del data["code_change"], data["validation"]
    steps = [write_metrics("blocksim"), tool_turn("propose_plan", data), run_last_proposed_after_tools,
             text_turn("ok")]  # fmt: skip
    result, runner, _ = run(steps, tmp_path)
    assert result.status == "completed" and runner.runs == ["base__seed-1", "base__seed-2"]
    assert json.loads((result.folder / "record" / "results.json").read_text())["validations"] == []


def test_the_validation_checks_parameters_are_checked_before_review(tmp_path):
    reviewed = []
    bad = edit_plan(validation={**edit_plan()["validation"], "params": {"Bdelay": -1}})
    _, runner, model = run([change(), tool_turn("propose_plan", bad), text_turn("I will fix it.")], tmp_path,
                           review=lambda plan: reviewed.append(plan) or ("approve", ""))  # fmt: skip
    assert "validation: Bdelay must be a number between" in said(model, 2) and reviewed == [] and runner.runs == []


def test_a_code_change_without_a_validation_check_runs_unvalidated_and_says_so(tmp_path):
    plan = {k: v for k, v in edit_plan().items() if k != "validation"}
    assert "The edited source is NOT validated" in validate_plan(filled(plan)).render()
    result, runner, _ = run(coding_steps(plan), tmp_path)
    assert result.status == "completed", result.stop_reason
    assert not any(r.startswith("validation") for r in runner.runs) and len(runner.runs) == 4
    d = result.folder
    assert json.loads((d / "record" / "results.json").read_text())["validations"] == []
    assert "**No validation check: the edited source was not validated.**" in (d / "report.md").read_text()


def test_export_refuses_a_task_that_ran_no_plan(tmp_path):
    steps = [change(), tool_turn("propose_plan", edit_plan()), text_turn("ok")]
    result, runner, _ = run(steps, tmp_path, review=lambda plan: ("reject", "no"))
    assert result.folder is None  # a rejected plan leaves no task folder to export from
    with pytest.raises(ExportError, match="not a task folder"):
        export_task(tmp_path / "runs", runner, tmp_path / "runs" / ".cache" / "export")


def test_what_the_agent_reads_in_the_playground_is_kept_whole_for_the_judge(tmp_path):
    steps = [tool_turn("run_command", {"command": "printf '%03000d' 7"}), text_turn("ok")]
    result, _, _ = run(steps, tmp_path)
    call = next(e for e in result.events if e["event"] == "tool_call" and e["tool"] == "run_command")
    assert call["result"].count("0") >= 2999 and call["result"].rstrip().endswith("7")  # not cut at 2,000 characters
