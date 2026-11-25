from __future__ import annotations

import os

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
    assert _defaults(tmp_path, env, ("tune",)) == ("claude-sonnet-5-5", "high")  # tuning keeps its fixed model


def test_a_wrong_default_in_env_names_the_line_to_fix(tmp_path):
    with pytest.raises(ValueError, match="ABC_HARNESS_MODEL in"):
        _defaults(tmp_path, "ABC_HARNESS_MODEL=gpt-9\n")
    with pytest.raises(ValueError, match="unknown effort 'huge'"):
        _defaults(tmp_path, "ABC_HARNESS_EFFORT=huge\n")


def test_the_default_model_is_not_redacted(tmp_path):
    (tmp_path / ".env").write_text("ABC_HARNESS_MODEL=deepseek-v4-pro\n")
    secrets = Secrets.load(tmp_path / ".env", names=("ABC_HARNESS_MODEL",))
    assert secrets.redact("ran with deepseek-v4-pro") == "ran with deepseek-v4-pro"
