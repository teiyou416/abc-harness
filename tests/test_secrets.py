from __future__ import annotations

import os
from pathlib import Path

import pytest

from abc_harness.agent.secrets import MissingSecret, Secrets, parse_env_file
from abc_harness.interfaces import cli


def test_env_file_parsing(tmp_path):
    env = tmp_path / ".env"
    env.write_text('# comment\n\nANTHROPIC_API_KEY="sk-quoted-value"\nexport OTHER_KEY=plain-value\nEMPTY=\n')
    assert parse_env_file(env) == {"ANTHROPIC_API_KEY": "sk-quoted-value", "OTHER_KEY": "plain-value", "EMPTY": ""}


def test_malformed_line_is_an_error(tmp_path):
    env = tmp_path / ".env"
    env.write_text("not a key value line\n")
    with pytest.raises(ValueError, match=":1:"):
        parse_env_file(env)


def test_loading_never_touches_the_process_environment(tmp_path, monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    env = tmp_path / ".env"
    env.write_text("ANTHROPIC_API_KEY=sk-from-dotenv-file\n")
    secrets = Secrets.load(env)
    assert secrets.get("ANTHROPIC_API_KEY") == "sk-from-dotenv-file"
    assert "ANTHROPIC_API_KEY" not in os.environ
    assert "sk-from" not in repr(secrets)


def test_missing_key_raises(tmp_path, monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    with pytest.raises(MissingSecret):
        Secrets.load(tmp_path / "absent.env").get("ANTHROPIC_API_KEY")


def test_redact_skips_short_values():
    secrets = Secrets({"A_KEY": "sk-long-secret-value", "B_KEY": "x"})
    assert secrets.redact("key sk-long-secret-value and x") == "key [REDACTED] and x"


def test_redact_scrubs_credentials_but_not_settings():
    secrets = Secrets({"DEEPSEEK_API_KEY": "sk-deepseek-secret", "GITHUB_TOKEN": "ghp-long-token",
                       "OTHER_PROVIDER": "deepseek"})  # fmt: skip
    text = "model deepseek-flash, key sk-deepseek-secret, token ghp-long-token"
    assert secrets.redact(text) == "model deepseek-flash, key [REDACTED], token [REDACTED]"


def test_ask_without_a_key_exits_before_any_task(tmp_path, monkeypatch, capsys):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    code = cli.main(["ask", "anything", "--env-file", str(tmp_path / "none.env"), "--runs-dir", str(tmp_path / "r")])
    assert code == 2
    assert ".env" in capsys.readouterr().err
    assert not (tmp_path / "r").exists()


def _defaults(tmp_path, env, argv=("ask", "q")):
    from abc_harness.interfaces import cli

    (tmp_path / ".env").write_text(env)
    args = cli.build_parser().parse_args([*argv, "--env-file", str(tmp_path / ".env")])
    secrets = Secrets.load(args.env_file, names=(cli.MODEL_SETTING, cli.EFFORT_SETTING))
    return cli.default_model(args, secrets)


def test_the_default_model_and_effort_come_from_env_unless_given(tmp_path):
    from abc_harness.agent.model import DEFAULT_EFFORT, DEFAULT_MODEL

    assert _defaults(tmp_path, "") == (DEFAULT_MODEL, DEFAULT_EFFORT)
    env = "ABC_HARNESS_MODEL=claude-sonnet-5-5\nABC_HARNESS_EFFORT=Max\n"
    assert _defaults(tmp_path, env) == ("claude-sonnet-5-5", "max")
    assert _defaults(tmp_path, env, ("chat",)) == ("claude-sonnet-5-5", "max")
    assert _defaults(tmp_path, env, ("ask", "q", "--model", "claude-opus-5-5", "--effort", "low")) == (
        "claude-opus-5-5", "low")  # fmt: skip
    assert _defaults(tmp_path, env, ("tune",)) == ("deepseek-flash", "high")  # tuning keeps its fixed model


def test_a_wrong_default_in_env_names_the_line_to_fix(tmp_path):
    with pytest.raises(ValueError, match="ABC_HARNESS_MODEL in"):
        _defaults(tmp_path, "ABC_HARNESS_MODEL=gpt-9\n")
    with pytest.raises(ValueError, match="unknown effort 'huge'"):
        _defaults(tmp_path, "ABC_HARNESS_EFFORT=huge\n")


def test_developer_mode_comes_from_dev_or_env(tmp_path):
    from abc_harness.interfaces import cli

    def developer(env, *flags):
        (tmp_path / ".env").write_text(env)
        args = cli.build_parser().parse_args(["chat", *flags, "--env-file", str(tmp_path / ".env")])
        return cli.developer_mode(args, Secrets.load(args.env_file).get(cli.DEV_SETTING) if env else None)

    assert developer("") is False
    assert developer("", "--dev") is True
    assert developer("ABC_HARNESS_DEV=1\n") is True
    assert developer("ABC_HARNESS_DEV=off\n") is False
    assert developer("ABC_HARNESS_DEV=0\n", "--dev") is True
    with pytest.raises(ValueError, match="ABC_HARNESS_DEV in"):
        developer("ABC_HARNESS_DEV=maybe\n")


def test_auto_mode_comes_from_auto_or_env(tmp_path):
    from abc_harness.interfaces import cli

    def auto(env, *flags):
        (tmp_path / ".env").write_text(env)
        args = cli.build_parser().parse_args(["chat", *flags, "--env-file", str(tmp_path / ".env")])
        return cli.auto_mode(args, Secrets.load(args.env_file).get(cli.AUTO_SETTING) if env else None)

    assert auto("") is False
    assert auto("", "--auto") is True
    assert auto("ABC_HARNESS_AUTO=1\n") is True
    assert auto("ABC_HARNESS_AUTO=0\n") is False
    with pytest.raises(ValueError, match="ABC_HARNESS_AUTO in"):
        auto("ABC_HARNESS_AUTO=maybe\n")


def test_the_default_model_is_not_redacted(tmp_path):
    (tmp_path / ".env").write_text("ABC_HARNESS_MODEL=deepseek-v4-pro\n")
    secrets = Secrets.load(tmp_path / ".env", names=("ABC_HARNESS_MODEL",))
    assert secrets.redact("ran with deepseek-v4-pro") == "ran with deepseek-v4-pro"


def test_save_env_values_fills_empty_entries_and_keeps_the_rest(tmp_path):
    from abc_harness.agent.secrets import save_env_values

    env = tmp_path / ".env"
    env.write_text("# DEEPSEEK_API_KEY= in a comment stays\nDEEPSEEK_API_KEY=\nABC_HARNESS_MODEL=deepseek-flash\n")
    env.chmod(0o644)
    save_env_values(env, {"DEEPSEEK_API_KEY": "sk-new-value", "MODAL_TOKEN_ID": "ak-new-id"})
    assert env.read_text() == ("# DEEPSEEK_API_KEY= in a comment stays\nDEEPSEEK_API_KEY=sk-new-value\n"
                               "ABC_HARNESS_MODEL=deepseek-flash\nMODAL_TOKEN_ID=ak-new-id\n")  # fmt: skip
    assert env.stat().st_mode & 0o777 == 0o600


def test_save_env_values_creates_a_private_file(tmp_path):
    from abc_harness.agent.secrets import save_env_values

    env = tmp_path / ".env"
    save_env_values(env, {"DEEPSEEK_API_KEY": "sk-new-value"})
    assert parse_env_file(env) == {"DEEPSEEK_API_KEY": "sk-new-value"}
    assert env.stat().st_mode & 0o777 == 0o600


def _args(tmp_path, *argv):
    return cli.build_parser().parse_args([*argv, "--env-file", str(tmp_path / ".env")])


@pytest.fixture
def no_host_keys(monkeypatch):
    for name in (*cli.API_KEY_NAMES, *cli.MODAL_TOKEN_NAMES, cli.RUNNER_SETTING, cli.MODEL_SETTING):
        monkeypatch.delenv(name, raising=False)


def test_missing_keys_names_only_what_the_command_uses(tmp_path, no_host_keys):
    assert cli.missing_keys(_args(tmp_path, "ask", "q")) == ["DEEPSEEK_API_KEY", "MODAL_TOKEN_ID", "MODAL_TOKEN_SECRET"]
    assert cli.missing_keys(_args(tmp_path, "ask", "q", "--runner", "docker", "--model", "kimi-k3")) == [
        "MOONSHOT_API_KEY"]
    assert cli.missing_keys(_args(tmp_path, "run", "plan.toml")) == ["MODAL_TOKEN_ID", "MODAL_TOKEN_SECRET"]
    (tmp_path / ".env").write_text("DEEPSEEK_API_KEY=sk-present-value\nABC_HARNESS_RUNNER=docker\n")
    assert cli.missing_keys(_args(tmp_path, "chat")) == []


def test_key_setup_saves_what_the_researcher_pastes(tmp_path, no_host_keys):
    from abc_harness.interfaces.terminal.key_setup import ask_for_keys

    answers, shown = iter(["sk-pasted-key", " ak-token-id ", "as-token-secret"]), []
    assert ask_for_keys(["DEEPSEEK_API_KEY", "MODAL_TOKEN_ID", "MODAL_TOKEN_SECRET"], tmp_path / ".env",
                        read_secret=lambda prompt: next(answers), show=shown.append)  # fmt: skip
    assert parse_env_file(tmp_path / ".env") == {"DEEPSEEK_API_KEY": "sk-pasted-key", "MODAL_TOKEN_ID": "ak-token-id",
                                                 "MODAL_TOKEN_SECRET": "as-token-secret"}  # fmt: skip
    assert not any("sk-pasted" in line for line in shown)
    assert cli.missing_keys(_args(tmp_path, "ask", "q")) == []


def test_key_setup_saves_nothing_when_cancelled(tmp_path):
    from abc_harness.interfaces.terminal.key_setup import ask_for_keys

    answers = iter(["sk-pasted-key", ""])
    assert not ask_for_keys(["DEEPSEEK_API_KEY", "MODAL_TOKEN_ID"], tmp_path / ".env",
                            read_secret=lambda prompt: next(answers), show=lambda line: None)  # fmt: skip
    assert not (tmp_path / ".env").exists()


def test_no_key_setup_outside_a_terminal(tmp_path, no_host_keys):
    cli.offer_key_setup(_args(tmp_path, "ask", "q"), interactive=False)
    assert not (tmp_path / ".env").exists()


def test_every_default_path_is_in_abc_home_wherever_the_command_runs(tmp_path, monkeypatch):
    from abc_harness.agent.secrets import abc_home, default_env_file

    monkeypatch.chdir(tmp_path)
    (tmp_path / ".env").write_text("")  # a .env in the working folder is not read
    home = abc_home()
    assert default_env_file() == home / ".env"
    args = cli.build_parser().parse_args(["chat"])
    assert (args.runs_dir, args.library, args.skills_dir) == (home / "runs", home / "papers", home / "skills")
    assert cli.build_parser().parse_args(["clean"]).runs_dir == home / "runs"


def test_abc_home_without_the_setting_is_the_checkout(monkeypatch):
    from abc_harness.agent.secrets import abc_home

    monkeypatch.delenv("ABC_HOME")
    assert (abc_home() / "src" / "abc_harness" / "__init__.py").is_file()


def test_key_setup_creates_abc_home_when_saving(tmp_path, monkeypatch):
    from abc_harness.agent.secrets import save_env_values

    monkeypatch.setenv("ABC_HOME", str(tmp_path / "fresh"))
    monkeypatch.chdir(tmp_path)
    args = cli.build_parser().parse_args(["chat"])
    assert args.env_file is None
    from abc_harness.agent.secrets import default_env_file

    save_env_values(default_env_file(), {"DEEPSEEK_API_KEY": "sk-new-value"})
    assert parse_env_file(tmp_path / "fresh" / ".env") == {"DEEPSEEK_API_KEY": "sk-new-value"}


def test_install_script_is_valid_sh():
    import subprocess

    script = Path(__file__).resolve().parents[1] / "install.sh"
    subprocess.run(["sh", "-n", str(script)], check=True)


def test_first_run_asks_for_the_model_before_its_key(tmp_path, no_host_keys, monkeypatch):
    from abc_harness.interfaces.terminal import key_setup

    shown: list[str] = []
    choose, ask = key_setup.choose_model, key_setup.ask_for_keys
    monkeypatch.setattr(key_setup, "choose_model", lambda models, default: choose(
        models, default, read=lambda prompt: "kimi-k3", show=shown.append))
    monkeypatch.setattr(key_setup, "ask_for_keys", lambda names, env, settings: ask(
        names, env, read_secret=lambda prompt: "sk-kimi-key", show=shown.append, settings=settings))
    cli.offer_key_setup(_args(tmp_path, "chat", "--runner", "docker"), interactive=True)
    assert parse_env_file(tmp_path / ".env") == {"ABC_HARNESS_MODEL": "kimi-k3", "MOONSHOT_API_KEY": "sk-kimi-key"}
    assert any("deepseek-flash" in line and "(default)" in line for line in shown)


def test_choose_model_takes_a_number_enter_or_nothing_off_the_list():
    from abc_harness.interfaces.terminal.key_setup import choose_model

    models = [("deepseek-flash", "DeepSeek"), ("claude-sonnet-5-5", "Anthropic")]
    pick = lambda answer: choose_model(models, "deepseek-flash", read=lambda p: answer, show=lambda line: None)
    assert pick("2") == "claude-sonnet-5-5"
    assert pick("") == "deepseek-flash"
    assert pick("9") is None and pick("gpt-9") is None


def test_no_model_choice_when_one_is_set(tmp_path, no_host_keys, monkeypatch):
    from abc_harness.interfaces.terminal import key_setup

    asked: list[list[str]] = []
    monkeypatch.setattr(key_setup, "choose_model", lambda models, default: pytest.fail("asked for a model"))
    monkeypatch.setattr(key_setup, "ask_for_keys", lambda names, env, settings=None: asked.append(names))
    cli.offer_key_setup(_args(tmp_path, "chat", "--runner", "docker", "--model", "claude-sonnet-5-5"),
                        interactive=True)  # fmt: skip
    assert asked == [["ANTHROPIC_API_KEY"]]


@pytest.mark.parametrize("setting", ["Users/me/.abc", ".abc"])
def test_a_relative_abc_home_is_refused(monkeypatch, setting):
    from abc_harness.agent.secrets import abc_home

    monkeypatch.setenv("ABC_HOME", setting)
    with pytest.raises(ValueError, match="absolute"):
        abc_home()
    assert cli.main(["results"]) == 2


def test_abc_home_may_start_with_a_tilde(monkeypatch):
    from abc_harness.agent.secrets import abc_home

    monkeypatch.setenv("ABC_HOME", "~/.abc")
    assert abc_home() == Path.home() / ".abc"
