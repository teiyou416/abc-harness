"""The Modal runner against a fake Modal: isolation settings, transfer, timeouts, cleanup, and a whole task."""

from __future__ import annotations

import json
import sys
import types
from pathlib import Path

import pytest
from doubles.fake_modal import FakeModal

from abc_harness.execution import modal_runner
from abc_harness.execution.figures import PLOT_IMAGE
from abc_harness.execution.modal_runner import (
    IDLE_SECONDS,
    MODAL_GRACE_SECONDS,
    TASK_TAG,
    TIMEOUT_EXIT,
    TRANSFER_BYTES_PER_SECOND,
    ModalRunner,
    ModalSdk,
)
from abc_harness.execution.runner import RunnerError
from abc_harness.execution.task import run_task
from abc_harness.simulators import SIMULATORS

IMAGES = {sim.image_tag: sim.docker_context for sim in SIMULATORS.values()}
IMAGES[PLOT_IMAGE] = Path(__file__).resolve().parents[1] / "docker" / "plot"
SIMBLOCK = SIMULATORS["simblock"].image_tag


def runner(api=None):
    return ModalRunner(api or FakeModal(), IMAGES)


def test_an_image_is_built_once_per_tag_and_unknown_tags_are_refused():
    api = FakeModal()
    r = runner(api)
    assert r.image_info(SIMBLOCK) == {"image": SIMBLOCK, "image_id": "im-simblock"}
    r.image_info(SIMBLOCK)
    assert api.builds == ["simblock"]
    assert r.image_info("im-simblock")["image_id"] == "im-simblock"
    with pytest.raises(RunnerError, match="no Dockerfile"):
        r.image_info("abc-harness-unknown:1")


def test_a_run_uploads_its_directory_runs_offline_and_brings_the_output_back(tmp_path):
    api = FakeModal()
    workdir = tmp_path / "run"
    (workdir / "src").mkdir(parents=True)
    (workdir / "src" / "Main.java").write_text("class Main {}")
    outcome = runner(api).run(SIMBLOCK, "task-1", "base__seed-1", workdir, "javac ...", 60)
    assert (outcome.exit_code, outcome.timed_out) == (0, False)
    assert (workdir / "out" / "stdout.txt").exists() and (workdir / "src" / "Main.java").exists()
    (sandbox,) = api.sandboxes
    assert (sandbox.cpu, sandbox.memory_mb, sandbox.timeout_seconds) == (2.0, 4096, 60 + MODAL_GRACE_SECONDS)
    assert sandbox.tags == {TASK_TAG: "task-1"} and sandbox.terminated
    command = next(c for c in sandbox.commands if c[:2] == ["sh", "-c"])[2]
    assert command.startswith("timeout -k 10 60 sh -c ")


def test_a_run_that_hits_its_timeout_is_reported_as_timed_out(tmp_path):
    api = FakeModal(on_command=lambda command, workdir, image: TIMEOUT_EXIT)
    (tmp_path / "run").mkdir()
    outcome = runner(api).run(SIMBLOCK, "t", "r", tmp_path / "run", "sleep 99", 5)
    assert (outcome.exit_code, outcome.timed_out) == (None, True)
    assert api.sandboxes[0].terminated


def test_the_sandbox_ends_even_when_the_command_fails_inside_the_harness(tmp_path):
    def boom(command, workdir, image):
        raise ConnectionError("lost the connection")

    api = FakeModal(on_command=boom)
    (tmp_path / "run").mkdir()
    with pytest.raises(ConnectionError):
        runner(api).run(SIMBLOCK, "t", "r", tmp_path / "run", "x", 5)
    assert api.sandboxes[0].terminated


def test_export_copies_a_file_or_folder_out_of_the_image(tmp_path):
    api = FakeModal(files={"/opt/simblock/REVISION": "abc123\n"})
    runner(api).export(SIMBLOCK, "/opt/simblock/REVISION", tmp_path / "rev.txt")
    assert (tmp_path / "rev.txt").read_text() == "abc123\n"
    with pytest.raises(RunnerError, match="not in image"):
        runner(api).export(SIMBLOCK, "/nope", tmp_path / "x")
    assert all(s.terminated for s in api.sandboxes)


def test_cleanup_ends_every_sandbox_of_the_task_and_only_those():
    api = FakeModal()
    r = runner(api)
    mine = [api.create_sandbox("im-simblock", 2, 4096, 60, {TASK_TAG: "mine"}) for _ in range(2)]
    other = api.create_sandbox("im-simblock", 2, 4096, 60, {TASK_TAG: "other"})
    r.cleanup("mine")
    assert all(s.terminated for s in mine) and not other.terminated


def test_cleanup_that_cannot_reach_modal_raises_for_the_record():
    with pytest.raises(RunnerError, match="could not end"):
        runner(FakeModal(fail_list=True)).cleanup("t")


def test_an_unreachable_modal_is_a_runner_error(tmp_path):
    (tmp_path / "run").mkdir()
    with pytest.raises(RunnerError, match="could not start a sandbox"):
        runner(FakeModal(fail_create=True)).run(SIMBLOCK, "t", "r", tmp_path / "run", "x", 5)


def test_sandbox_exec_runs_as_nobody_and_brings_back_scratch_only(tmp_path):
    def build(command, workdir, image):
        root = workdir.parents[1]
        (workdir / "built.class").write_text("ok")
        (workdir / "old.txt").unlink()
        (root / "work" / "src" / "code.py").write_text("changed")  # dropped: the source never comes back
        return 0, b"compiled\n"

    api = FakeModal(on_command=build)
    source, scratch = tmp_path / "src", tmp_path / "scratch"
    source.mkdir(), scratch.mkdir()
    (source / "code.py").write_text("original")
    (scratch / "old.txt").write_text("stale")
    outcome = runner(api).sandbox(SIMBLOCK, "t", "sandbox-1", source, scratch, "javac x", 60)
    assert (outcome.exit_code, outcome.output) == (0, "compiled\n")
    assert sorted(p.name for p in scratch.iterdir()) == ["built.class"]
    assert (source / "code.py").read_text() == "original"
    command = next(c for c in api.sandboxes[0].commands if c[:2] == ["sh", "-c"])[2]
    assert "chown -R 65534:65534 /work/scratch" in command and "setpriv --reuid=65534" in command
    assert command.endswith(" 2>&1") and not api.sandboxes[0].terminated  # kept for the next command


def _uploaded(sandbox):
    """The names in every archive the runner uploaded to this sandbox, per command."""
    import io
    import tarfile

    return [sorted(tarfile.open(fileobj=io.BytesIO(c[1])).getnames()) for c in sandbox.uploads]


@pytest.fixture
def clock(monkeypatch):
    now = [1000.0]
    monkeypatch.setattr(modal_runner.time, "monotonic", lambda: now[0])
    return now


def _folders(tmp_path):
    source, scratch = tmp_path / "src", tmp_path / "scratch"
    source.mkdir(), scratch.mkdir()
    (source / "Main.java").write_text("class Main {}")
    return source, scratch


def test_sandbox_commands_share_one_sandbox_and_send_only_what_changed(tmp_path, clock):
    def compile_(command, workdir, image):
        if "javac" in command:
            (workdir / "classes").mkdir()
            (workdir / "classes" / "Main.class").write_text("bytecode")
        return 0, b""

    api = FakeModal(on_command=compile_)
    r = runner(api)
    source, scratch = _folders(tmp_path)
    (scratch / "notes.txt").write_text("v1")
    r.sandbox(SIMBLOCK, "t", "sandbox-1", source, scratch, "javac Main.java", 60)
    assert (scratch / "classes" / "Main.class").read_text() == "bytecode"
    (sandbox,) = api.sandboxes
    assert sandbox.idle_timeout_seconds == IDLE_SECONDS and not sandbox.terminated
    assert _uploaded(sandbox) == [["Main.java"], ["notes.txt"]]

    clock[0] += 60
    (source / "Main.java").write_text("class Main { int x; }")
    r.sandbox(SIMBLOCK, "t", "sandbox-2", source, scratch, "ls", 60)
    assert len(api.sandboxes) == 1
    assert _uploaded(sandbox)[2:] == [["Main.java"]]  # neither notes.txt nor the class files went up again
    assert (sandbox._path("/work/src/Main.java")).read_text() == "class Main { int x; }"
    fetched = [c for c in sandbox.commands if c[:3] == ["tar", "-c", "-C"]]
    assert len(fetched) == 1  # the second command changed nothing, so nothing came back


def test_deletions_travel_both_ways(tmp_path, clock):
    def tidy(command, workdir, image):
        if "rm" in command:
            (workdir / "made-here.txt").unlink()
        else:
            (workdir / "made-here.txt").write_text("x")
        return 0, b""

    api = FakeModal(on_command=tidy)
    r = runner(api)
    source, scratch = _folders(tmp_path)
    (scratch / "host.txt").write_text("from the host")
    r.sandbox(SIMBLOCK, "t", "s1", source, scratch, "make", 60)
    assert (scratch / "made-here.txt").exists()
    (scratch / "host.txt").unlink()
    r.sandbox(SIMBLOCK, "t", "s2", source, scratch, "rm made-here.txt", 60)
    (sandbox,) = api.sandboxes
    assert not sandbox._path("/work/scratch/host.txt").exists()
    assert sorted(p.name for p in scratch.iterdir()) == []


def test_an_idle_sandbox_is_replaced_before_modal_ends_it(tmp_path, clock):
    api = FakeModal(on_command=lambda command, workdir, image: 0)
    r = runner(api)
    source, scratch = _folders(tmp_path)
    (scratch / "keep.txt").write_text("kept")
    r.sandbox(SIMBLOCK, "t", "s1", source, scratch, "ls", 60)
    clock[0] += IDLE_SECONDS - 10
    r.sandbox(SIMBLOCK, "t", "s2", source, scratch, "ls", 60)
    first, second = api.sandboxes
    assert first.terminated  # still alive, inside the margin: ended here, not left running
    assert _uploaded(second) == [["Main.java"], ["keep.txt"]]  # everything again


def test_a_lost_sandbox_is_a_runner_error_and_the_next_command_starts_afresh(tmp_path, clock):
    api = FakeModal(on_command=lambda command, workdir, image: 0)
    r = runner(api)
    source, scratch = _folders(tmp_path)
    (scratch / "keep.txt").write_text("kept")
    r.sandbox(SIMBLOCK, "t", "s1", source, scratch, "ls", 60)
    api.sandboxes[0].gone = True
    with pytest.raises(RunnerError, match="stopped before the command finished"):
        r.sandbox(SIMBLOCK, "t", "s2", source, scratch, "ls", 60)
    assert (scratch / "keep.txt").read_text() == "kept"
    outcome = r.sandbox(SIMBLOCK, "t", "s3", source, scratch, "ls", 60)
    assert outcome.exit_code == 0 and len(api.sandboxes) == 2
    assert _uploaded(api.sandboxes[1]) == [["Main.java"], ["keep.txt"]]


def test_another_image_gets_its_own_sandbox(tmp_path, clock):
    api = FakeModal(on_command=lambda command, workdir, image: 0)
    r = runner(api)
    source, scratch = _folders(tmp_path)
    r.sandbox(SIMBLOCK, "t", "s1", source, scratch, "ls", 60)
    r.sandbox(SIMULATORS["blocksim"].image_tag, "t", "s2", source, scratch, "ls", 60)
    assert [s.image for s in api.sandboxes] == ["simblock", "blocksim"] and api.sandboxes[0].terminated


def test_the_kept_sandbox_is_charged_while_it_lives_and_cleanup_ends_it(tmp_path, clock):
    api = FakeModal(on_command=lambda command, workdir, image: 0)
    r = runner(api)
    source, scratch = _folders(tmp_path)
    r.sandbox(SIMBLOCK, "t", "s1", source, scratch, "ls", 60)
    clock[0] += 100
    r.sandbox(SIMBLOCK, "t", "s2", source, scratch, "ls", 60)
    assert r.spent_usd == pytest.approx(modal_runner.estimated_usd(100, r.cpus, r.memory_mb))
    clock[0] += 20
    r.cleanup("t")
    assert api.sandboxes[0].terminated
    assert r.spent_usd == pytest.approx(modal_runner.estimated_usd(120, r.cpus, r.memory_mb))


def test_a_large_scratch_gets_time_to_travel_and_a_sandbox_ended_by_modal_is_a_runner_error(tmp_path):
    def ended(command, workdir, image):
        raise TimeoutError("SandboxTimeoutError")  # what Modal raises when a sandbox outlives its lifetime

    api = FakeModal(on_command=ended)
    source, scratch = tmp_path / "src", tmp_path / "scratch"
    source.mkdir(), scratch.mkdir()
    (scratch / "output.json").write_bytes(b"x" * TRANSFER_BYTES_PER_SECOND * 10)
    (scratch / "keep.txt").write_text("kept")
    with pytest.raises(RunnerError, match="stopped before the command finished.*SandboxTimeoutError"):
        runner(api).sandbox(SIMBLOCK, "t", "sandbox-1", source, scratch, "java Main", 60)
    (sandbox,) = api.sandboxes
    assert sandbox.timeout_seconds >= 60 + MODAL_GRACE_SECONDS + 20 and sandbox.terminated
    assert (scratch / "keep.txt").read_text() == "kept"


def test_a_figure_script_gets_its_data_and_script_and_returns_out(tmp_path):
    def draw(command, workdir, image):
        root = workdir.parents[0]
        assert (root / "data" / "results.json").exists() and (root / "work" / "figure.py").exists()
        (workdir / "figure.png").write_bytes(b"png")
        return 0

    api = FakeModal(on_command=draw)
    (tmp_path / "results.json").write_text("[]")
    (tmp_path / "s.py").write_text("print(1)")
    out = tmp_path / "out"
    runner(api).plot(SIMBLOCK, "t", "fig-1", [tmp_path / "results.json"], tmp_path / "s.py", out, 120)
    assert (out / "figure.png").read_bytes() == b"png"
    command = next(c for c in api.sandboxes[0].commands if c[:2] == ["sh", "-c"])[2]
    assert "python /work/figure.py" in command and "setpriv" in command


def test_a_pdf_parse_gets_more_cpu_and_returns_its_output(tmp_path):
    def parse(command, workdir, image):
        root = workdir
        assert (root / "in" / "paper.pdf").read_bytes() == b"%PDF"
        (root / "out" / "structured_content.json").write_text("{}")
        return 0, b"mineru 4.2.3\n"

    api = FakeModal(on_command=parse)
    (tmp_path / "p.pdf").write_bytes(b"%PDF")
    outcome = runner(api).convert_pdf(SIMBLOCK, "t", "pdf-1", tmp_path / "p.pdf", tmp_path / "out", 900)
    assert outcome.output == "mineru 4.2.3\n" and (tmp_path / "out" / "structured_content.json").exists()
    assert (api.sandboxes[0].cpu, api.sandboxes[0].memory_mb) == (6.0, 6144)


def test_a_whole_task_runs_through_the_modal_runner(write_plan, tmp_path):
    api = FakeModal()
    result = run_task(write_plan(), runner(api), lambda plan: ("approve", ""), runs_root=tmp_path / "runs")
    assert result.status == "completed", result.stop_reason
    manifest = json.loads((result.artifact_dir / "manifest.json").read_text())
    assert manifest["runner"] == "modal" and manifest["images"]["simblock"]["image_id"] == "im-simblock"
    assert (result.artifact_dir / "images" / "simblock.txt").exists()
    assert all(r.status == "completed" for r in result.runs)
    assert api.sandboxes and all(s.terminated for s in api.sandboxes)
    # one sandbox per run and one per measurement of its metrics
    assert sum(s.tags == {TASK_TAG: result.task_id} for s in api.sandboxes) == 2 * len(result.runs)


def test_the_sdk_adapter_blocks_the_network_and_passes_no_secret(monkeypatch):
    created = {}

    class FakeSandboxSdk:
        @staticmethod
        def create(*args, **kwargs):
            created.update(kwargs, entrypoint=args)
            return types.SimpleNamespace(set_tags=lambda tags: created.setdefault("tags", tags))

    fake = types.SimpleNamespace(
        Client=types.SimpleNamespace(from_credentials=lambda token_id, secret: "client"),
        App=types.SimpleNamespace(lookup=lambda name, create_if_missing, client: types.SimpleNamespace(app_id="ap")),
        Image=types.SimpleNamespace(from_id=lambda image_id, client: image_id),
        Sandbox=FakeSandboxSdk,
    )
    monkeypatch.setitem(sys.modules, "modal", fake)
    sdk = ModalSdk("ak-id", "as-secret")
    sdk.create_sandbox("im-x", 2, 4096, 360, {TASK_TAG: "t"})
    assert created["block_network"] is True and created["timeout"] == 360
    assert "secrets" not in created and "env" not in created
    assert "as-secret" not in repr(created)
    assert created["tags"] == {TASK_TAG: "t"}
    assert "trap 'exit 0' TERM" in created["entrypoint"][-1]  # terminate must not wait out a grace period


def test_the_image_contexts_exist():
    assert all((context / "Dockerfile").exists() for context in IMAGES.values())
    assert all(isinstance(context, Path) for context in IMAGES.values())


def _runner_for(tmp_path, env, argv, monkeypatch):
    from abc_harness.execution import modal_runner
    from abc_harness.interfaces import cli

    monkeypatch.setattr(modal_runner, "ModalSdk", lambda token_id, secret: FakeModal())
    (tmp_path / ".env").write_text(env)
    args = cli.build_parser().parse_args([*argv, "--env-file", str(tmp_path / ".env")])
    return cli.make_runner(args)


def test_the_runner_comes_from_the_flag_then_env_then_modal(tmp_path, monkeypatch):
    from abc_harness.execution.runner import DockerRunner

    tokens = "MODAL_TOKEN_ID=ak-1\nMODAL_TOKEN_SECRET=as-2\n"
    assert isinstance(_runner_for(tmp_path, tokens, ["run", "p.toml"], monkeypatch), ModalRunner)
    assert isinstance(_runner_for(tmp_path, "ABC_HARNESS_RUNNER=docker\n", ["run", "p.toml"], monkeypatch), DockerRunner)
    modal = _runner_for(tmp_path, "ABC_HARNESS_RUNNER=Modal\n" + tokens, ["run", "p.toml"], monkeypatch)
    assert isinstance(modal, ModalRunner) and SIMBLOCK in modal.images
    assert any("plot" in tag for tag in modal.images) and any("pdf" in tag for tag in modal.images)
    forced = _runner_for(tmp_path, "ABC_HARNESS_RUNNER=modal\n" + tokens, ["run", "p.toml", "--runner", "docker"],
                         monkeypatch)  # fmt: skip
    assert isinstance(forced, DockerRunner)


def test_a_runner_choice_that_cannot_work_says_what_to_fix(tmp_path, monkeypatch):
    with pytest.raises(ValueError, match="needs MODAL_TOKEN_ID and MODAL_TOKEN_SECRET"):
        _runner_for(tmp_path, "", ["run", "p.toml"], monkeypatch)
    with pytest.raises(ValueError, match="unknown runner 'k8s'"):
        _runner_for(tmp_path, "ABC_HARNESS_RUNNER=k8s\n", ["run", "p.toml"], monkeypatch)


def test_a_large_upload_is_written_in_drained_chunks():
    from abc_harness.execution.modal_runner import STDIN_CHUNK, _SdkSandbox

    class Stdin:
        def __init__(self):
            self.pending, self.received, self.eof = 0, b"", False

        def write(self, data):
            if self.pending + len(data) > STDIN_CHUNK:
                raise BufferError("Buffer size exceed limit. Call drain to flush the buffer.")
            self.pending += len(data)
            self.received += data

        def drain(self):
            self.pending = 0

        def write_eof(self):
            self.eof = True

    stdin = Stdin()
    process = types.SimpleNamespace(stdin=stdin, stdout=types.SimpleNamespace(read=lambda: b""), wait=lambda: 0,
                                    returncode=0)  # fmt: skip
    sandbox = _SdkSandbox(types.SimpleNamespace(exec=lambda *args, **kwargs: process))
    data = bytes(range(256)) * (5 * STDIN_CHUNK // 256 + 7)
    assert sandbox.exec(["tar", "-x"], stdin=data) == (0, b"")
    assert stdin.received == data and stdin.eof
