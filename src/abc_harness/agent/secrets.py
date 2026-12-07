"""API keys from `.env` (AGENTS.md hard rule 5), and writing entries into it.

Keys are read into a `Secrets` object and handed to the one client that needs
each of them. They are never copied into `os.environ`, so no subprocess can
inherit them, and `Secrets.redact` scrubs their values from anything the
harness writes. Only entries named like a credential are scrubbed: other
`.env` lines are settings, and a value such as "deepseek" must not blank out
model names.
"""

from __future__ import annotations

import os
import re
from pathlib import Path

# The researcher's home: `.env`, prompts/, skills/, papers/ and runs/ all live in it, wherever a command runs from.
# The `abc` launcher install.sh writes sets ABC_HOME to ~/.abc; without it, the checkout the harness runs from
# is the home, so a developer's repository keeps its own files.
HOME_SETTING = "ABC_HOME"
CHECKOUT = Path(__file__).resolve().parents[3]


def abc_home() -> Path:
    setting = os.environ.get(HOME_SETTING)
    if not setting:
        return CHECKOUT
    home = Path(setting).expanduser()
    if not home.is_absolute():  # e.g. "Users/me/.abc": it would make a new home in every folder a command runs from
        raise ValueError(f"{HOME_SETTING} must be an absolute path, not {setting!r}; for example ~/.abc")
    return home


def default_env_file() -> Path:
    return abc_home() / ".env"


REDACTED = "[REDACTED]"
# Values shorter than this are not treated as secrets when redacting, so a
# placeholder such as "x" cannot blank out every "x" in a trace.
MIN_SECRET_LENGTH = 8
# Entry names treated as credentials, e.g. DEEPSEEK_API_KEY, GITHUB_TOKEN, DB_PASSWORD.
SECRET_NAME = re.compile(r"KEY|TOKEN|SECRET|PASSWORD|PASSWD|CREDENTIAL|AUTH", re.IGNORECASE)


class MissingSecret(KeyError):
    """Raised when a required key is in neither `.env` nor the environment."""


def parse_env_file(path: Path) -> dict[str, str]:
    """Parse KEY=VALUE lines. Blank lines and lines starting with # are ignored."""
    values: dict[str, str] = {}
    if not path.exists():
        return values
    for number, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[len("export ") :].lstrip()
        key, sep, value = line.partition("=")
        key, value = key.strip(), value.strip()
        if not sep or not key.isidentifier():
            raise ValueError(f"{path}:{number}: expected KEY=VALUE")
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
            value = value[1:-1]
        values[key] = value
    return values


def save_env_values(path: Path, values: dict[str, str]) -> None:
    """Write KEY=VALUE entries into `path`, keeping every other line. An existing uncommented entry with the
    same name is replaced in place; the rest are appended. The file ends readable by its owner only."""
    lines = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
    pending = dict(values)
    for i, raw in enumerate(lines):
        line = raw.strip()
        if line.startswith("export "):
            line = line[len("export ") :].lstrip()
        name = line.partition("=")[0].strip()
        if not raw.lstrip().startswith("#") and name in pending:
            lines[i] = f"{name}={pending.pop(name)}"
    lines += [f"{name}={value}" for name, value in pending.items()]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.touch(mode=0o600, exist_ok=True)
    path.chmod(0o600)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


class Secrets:
    def __init__(self, values: dict[str, str]) -> None:
        self._values = {k: v for k, v in values.items() if v}

    @classmethod
    def load(cls, path: Path | None = None, names: tuple[str, ...] = ("ANTHROPIC_API_KEY",)) -> Secrets:
        """Read `path` (default: `default_env_file()`), falling back to the process environment for the given
        names."""
        values = parse_env_file(path or default_env_file())
        for name in names:
            if name not in values and os.environ.get(name):
                values[name] = os.environ[name]
        return cls(values)

    def get(self, name: str) -> str:
        try:
            return self._values[name]
        except KeyError:
            raise MissingSecret(f"{name} is not set; add it to .env (see .env.example)") from None

    def has(self, name: str) -> bool:
        return name in self._values

    def redact(self, text: str) -> str:
        for name, value in self._values.items():
            if SECRET_NAME.search(name) and len(value) >= MIN_SECRET_LENGTH:
                text = text.replace(value, REDACTED)
        return text

    def __repr__(self) -> str:
        return f"Secrets({sorted(self._values)})"
