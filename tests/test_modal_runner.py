"""The Modal runner against a fake Modal: isolation settings, transfer, timeouts, cleanup, and a whole task."""

from __future__ import annotations

import json
import sys
import types

import pytest
from doubles.fake_modal import FakeModal
from doubles.fake_runner import FakeRunner

from abc_harness.execution import modal_runner
from abc_harness.execution.modal_runner import (
    IDLE_SECONDS,
    MODAL_GRACE_SECONDS,
    TASK_TAG,
    TIMEOUT_EXIT,
    ModalRunner,
    ModalSdk,
)
from abc_harness.execution.playground import MAX_FILES
from abc_harness.execution.runner import RunnerError
from abc_harness.execution.task import run_task
from abc_harness.interfaces.cli import all_images
from abc_harness.simulators import PLAYGROUND_IMAGE, SIMULATORS

IMAGES = {tag: (dockerfile, context) for tag, dockerfile, context in all_images().values()}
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
    assert (sandbox.cpu, sandbox.memory_mb) == (2.0, 4096)
    assert sandbox.timeout_seconds >= 60 + MODAL_GRACE_SECONDS + modal_runner.RUN_TRANSFER_SECONDS
    assert sandbox.tags == {TASK_TAG: "task-1"} and sandbox.terminated
    command = next(c for c in sandbox.commands if c[:2] == ["sh", "-c"])[2]
    assert command.startswith("timeout -k 10 60 sh -c ")


def test_a_run_brings_back_only_what_it_keeps_and_gets_time_to_move_it(tmp_path):
    def simulate(command, workdir, image):
        FakeRunner.entrypoint(workdir, image)
        (workdir / "src" / "dist").mkdir(parents=True)
        (workdir / "src" / "dist" / "output.json").write_text("x" * 1000)  # the visualizer's output
        (workdir / "src" / "Main.java").write_text("seeded")
        return 0

    api = FakeModal(on_command=simulate)
    workdir = tmp_path / "run"
    (workdir / "src").mkdir(parents=True)
    (workdir / "src" / "Main.java").write_text("class Main {}")
    outcome = runner(api).run(SIMBLOCK, "t", "base__seed-1", workdir, "run", 60, ("out", "src/Main.java", "src/Gone.java"))
    assert outcome.exit_code == 0 and (workdir / "out" / "stdout.txt").exists()
    assert (workdir / "src" / "Main.java").read_text() == "seeded"
    assert not (workdir / "src" / "dist").exists()  # left in the sandbox
    (sandbox,) = api.sandboxes
    assert sandbox.timeout_seconds >= 60 + MODAL_GRACE_SECONDS + modal_runner.RUN_TRANSFER_SECONDS


def test_a_run_whose_sandbox_modal_ends_is_a_runner_error(tmp_path):
    def ended(command, workdir, image):
        raise TimeoutError("SandboxTimeoutError")

    workdir = tmp_path / "run"
    workdir.mkdir()
    with pytest.raises(RunnerError, match="stopped before the run finished: TimeoutError"):
        runner(FakeModal(on_command=ended)).run(SIMBLOCK, "t", "r", workdir, "run", 60, ("out",))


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
    with pytest.raises(RunnerError, match="ConnectionError: lost the connection"):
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


@pytest.fixture
def clock(monkeypatch):
    now = [1000.0]
    monkeypatch.setattr(modal_runner.time, "monotonic", lambda: now[0])
    return now


def _host(tmp_path):
    """A host copy of the playground and the original source, as the task workspace holds them."""
    host, original = tmp_path / "playground", tmp_path / "original"
    (host / "src" / "simblock").mkdir(parents=True)
    (host / "analysis").mkdir()
    (host / "src" / "simblock" / "Main.java").write_text("class Main {}")
    (original / "simblock").mkdir(parents=True)
    (original / "simblock" / "Main.java").write_text("class Main {}")
    return host, original


def _command(runner_, host, original, command, name="s1"):
    return runner_.playground(PLAYGROUND_IMAGE, "t", name, host, original, host.parent / "scratch", command, 60)


def _uploaded(sandbox):
    """The names in every archive the runner uploaded to this sandbox."""
    import io
    import tarfile

    return [sorted(tarfile.open(fileobj=io.BytesIO(c[1])).getnames()) for c in sandbox.uploads]


def test_a_playground_command_runs_as_nobody_and_the_changed_source_comes_back(tmp_path, clock):
    def change(command, workdir, image):
        work = workdir.parent
        assert (work / "original" / "simblock" / "Main.java").exists()
        (work / "src" / "simblock" / "Main.java").write_text("class Main { int x; }")
        (work / "src" / "simblock" / "New.java").write_text("class New {}")
        (work / "analysis" / "metrics.py").write_text("print(1)")
        (workdir / "classes.jar").write_text("built")  # scratch stays in the sandbox
        return 0, b"done\n"

    api = FakeModal(on_command=change)
    host, original = _host(tmp_path)
    outcome, back = _command(runner(api), host, original, "javac x")
    assert (outcome.exit_code, outcome.output) == (0, "done\n") and back.error is None
    assert sorted(back.files) == ["analysis/metrics.py", "src/simblock/Main.java", "src/simblock/New.java"]
    assert back.files["src/simblock/Main.java"] == b"class Main { int x; }" and back.deleted == []
    (sandbox,) = api.sandboxes
    command = next(c for c in sandbox.commands if c[:2] == ["sh", "-c"])[2]
    assert "chown -R 65534:65534 /work/src /work/analysis /work/scratch" in command
    assert "setpriv --reuid=65534" in command and command.endswith(" < /dev/null 2>&1")  # stdin is empty
    assert ["chmod", "-R", "a-w", "/work/original"] in sandbox.commands
    assert sandbox.idle_timeout_seconds == IDLE_SECONDS and not sandbox.terminated  # kept for the next command


def test_commands_share_one_playground_and_only_changes_come_back(tmp_path, clock):
    api = FakeModal(on_command=lambda command, workdir, image: 0)
    r = runner(api)
    host, original = _host(tmp_path)
    _command(r, host, original, "ls")
    clock[0] += 60
    _, back = _command(r, host, original, "ls", "s2")
    (sandbox,) = api.sandboxes
    assert len(_uploaded(sandbox)) == 2  # the host copy and the original, once
    assert back.changed == [] and not [c for c in sandbox.commands if c[:3] == ["tar", "-c", "-C"]]


def test_a_deleted_file_comes_back_as_a_deletion(tmp_path, clock):
    def remove(command, workdir, image):
        (workdir.parent / "src" / "simblock" / "Main.java").unlink()
        return 0

    host, original = _host(tmp_path)
    _, back = _command(runner(FakeModal(on_command=remove)), host, original, "rm Main.java")
    assert back.deleted == ["src/simblock/Main.java"] and back.files == {}


def test_special_files_are_refused_and_too_much_change_is_not_brought_back(tmp_path, clock, monkeypatch):
    def link(command, workdir, image):
        (workdir.parent / "src" / "simblock" / "link.java").symlink_to("/etc/passwd")
        for i in range(3):
            (workdir.parent / "src" / "simblock" / f"out{i}.txt").write_text("x")
        return 0

    monkeypatch.setattr(modal_runner.playground, "MAX_FILES", 2)
    api = FakeModal(on_command=link)
    host, original = _host(tmp_path)
    _, back = _command(runner(api), host, original, "make")
    assert back.refused == ["src/simblock/link.java"] and back.files == {}
    assert "more than the 2 files" in back.error and api.sandboxes[0].terminated  # reopened from the host copy next
    assert MAX_FILES == 10_000


def test_closing_ends_the_playground_and_the_next_command_reopens_it_from_the_host_copy(tmp_path, clock):
    api = FakeModal(on_command=lambda command, workdir, image: 0)
    r = runner(api)
    host, original = _host(tmp_path)
    _command(r, host, original, "ls")
    r.close_playground("t")
    (host / "src" / "simblock" / "Main.java").write_text("class Main { int y; }")  # a copy-back in between
    _command(r, host, original, "ls", "s2")
    first, second = api.sandboxes
    assert first.terminated and not second.terminated
    assert second._path("/work/src/simblock/Main.java").read_text() == "class Main { int y; }"


def test_an_idle_playground_is_replaced_before_modal_ends_it(tmp_path, clock):
    api = FakeModal(on_command=lambda command, workdir, image: 0)
    r = runner(api)
    host, original = _host(tmp_path)
    _command(r, host, original, "ls")
    clock[0] += IDLE_SECONDS - 10
    _command(r, host, original, "ls", "s2")
    first, second = api.sandboxes
    assert first.terminated and len(_uploaded(second)) == 2


def test_a_lost_playground_is_a_runner_error_and_the_next_command_starts_afresh(tmp_path, clock):
    api = FakeModal(on_command=lambda command, workdir, image: 0)
    r = runner(api)
    host, original = _host(tmp_path)
    _command(r, host, original, "ls")
    api.sandboxes[0].gone = True
    with pytest.raises(RunnerError, match="stopped before the command finished"):
        _command(r, host, original, "ls", "s2")
    outcome, _ = _command(r, host, original, "ls", "s3")
    assert outcome.exit_code == 0 and len(api.sandboxes) == 2


def test_the_playground_is_charged_while_it_lives_and_cleanup_ends_it(tmp_path, clock):
    api = FakeModal(on_command=lambda command, workdir, image: 0)
    r = runner(api)
    host, original = _host(tmp_path)
    _command(r, host, original, "ls")
    clock[0] += 100
    _command(r, host, original, "ls", "s2")
    assert r.spent_usd == pytest.approx(modal_runner.estimated_usd(100, r.cpus, r.memory_mb))
    clock[0] += 20
    r.cleanup("t")
    assert api.sandboxes[0].terminated
    assert r.spent_usd == pytest.approx(modal_runner.estimated_usd(120, r.cpus, r.memory_mb))


def test_a_playground_ended_by_modal_is_a_runner_error(tmp_path):
    def ended(command, workdir, image):
        raise TimeoutError("SandboxTimeoutError")  # what Modal raises when a sandbox outlives its lifetime

    api = FakeModal(on_command=ended)
    host, original = _host(tmp_path)
    with pytest.raises(RunnerError, match="stopped before the command finished.*SandboxTimeoutError"):
        _command(runner(api), host, original, "java Main")
    assert api.sandboxes[0].terminated
    assert (host / "src" / "simblock" / "Main.java").read_text() == "class Main {}"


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
    assert "/opt/analysis/bin/python /work/figure.py" in command and "setpriv" in command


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
    manifest = json.loads((result.folder / "record" / "manifest.json").read_text())
    assert manifest["runner"] == "modal" and manifest["images"]["simblock"]["image_id"] == "im-simblock"
    assert "## python" in manifest["images"]["simblock"]["versions"]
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


def test_the_image_dockerfiles_exist_inside_their_contexts():
    assert all(dockerfile.is_file() and dockerfile.is_relative_to(context) for dockerfile, context in IMAGES.values())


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
    assert PLAYGROUND_IMAGE in modal.images and any("pdf" in tag for tag in modal.images)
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


def test_a_playground_whose_original_cannot_be_made_read_only_is_not_used(tmp_path, clock, monkeypatch):
    from doubles.fake_modal import FakeSandbox

    real = FakeSandbox.exec
    monkeypatch.setattr(FakeSandbox, "exec", lambda self, args, stdin=None, workdir=None:
                        (1, b"") if args[:2] == ["chmod", "-R"] else real(self, args, stdin, workdir))  # fmt: skip
    api = FakeModal(on_command=lambda command, workdir, image: 0)
    host, original = _host(tmp_path)
    with pytest.raises(RunnerError, match="read-only"):
        _command(runner(api), host, original, "ls")
    assert api.sandboxes[0].terminated
