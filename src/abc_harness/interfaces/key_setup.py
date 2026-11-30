"""First-run key setup: when a command run from a terminal lacks a key it needs, ask for it and save it to
`.env` instead of stopping with an error.

Only the keys the command will use are asked for: the selected model's provider key, and the Modal token when
the runner is Modal. Input shows as dots in a framed box, is kept in no history, and goes
only to `.env` (AGENTS.md hard rule 5).
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from abc_harness.agent.secrets import save_env_values

# Where to get each key, shown before asking for it.
WHERE = {
    "ANTHROPIC_API_KEY": "console.anthropic.com, API Keys",
    "DEEPSEEK_API_KEY": "platform.deepseek.com, API Keys",
    "MOONSHOT_API_KEY": "platform.moonshot.cn (the China platform; an international key does not work)",
    "OPENAI_API_KEY": "platform.openai.com, API keys",
    "DASHSCOPE_API_KEY": "Alibaba Model Studio, Beijing region (a Singapore-region key does not work)",
    "MODAL_TOKEN_ID": "modal.com, Settings, API Tokens (the token id, ak-...)",
    "MODAL_TOKEN_SECRET": "modal.com, Settings, API Tokens (the token secret, as-...)",
}


def read_masked(label: str) -> str:
    """One hidden line inside a framed box titled with the key's name. Its own small application with no
    history, so the key is never written to the chat's history file. Enter sends; Ctrl-C or Ctrl-D sends an
    empty line, which cancels."""
    from prompt_toolkit.application import Application
    from prompt_toolkit.key_binding import KeyBindings
    from prompt_toolkit.layout import Layout
    from prompt_toolkit.styles import Style
    from prompt_toolkit.widgets import Frame, TextArea

    field = TextArea(password=True, multiline=False, prompt=" ")
    bindings = KeyBindings()

    @bindings.add("enter")
    def _(event):  # type: ignore[no-untyped-def]
        event.app.exit(result=field.text)

    @bindings.add("c-c")
    @bindings.add("c-d")
    def _(event):  # type: ignore[no-untyped-def]
        event.app.exit(result="")

    style = Style.from_dict({"frame.border": "#808080", "frame.label": "bold"})
    app: Application[str] = Application(layout=Layout(Frame(field, title=label.rstrip(": "))), key_bindings=bindings,
                                        style=style, erase_when_done=True)  # fmt: skip
    return app.run()


def ask_for_keys(
    names: list[str],
    env_file: Path,
    read_secret: Callable[[str], str] = read_masked,
    show: Callable[[str], None] = print,
) -> bool:
    """Ask for each missing key and save them all to `env_file`. Returns False, saving nothing, when the
    researcher leaves one empty or interrupts."""
    show(f"This command needs {len(names)} key(s) that {env_file} does not have yet. "
         "Paste each one (it shows as dots); leave one empty to cancel.")  # fmt: skip
    values: dict[str, str] = {}
    for name in names:
        show(f"\n{name}: from {WHERE.get(name, 'the provider')}")
        try:
            value = read_secret(f"{name}: ").strip()
        except (EOFError, KeyboardInterrupt):
            value = ""
        if not value:
            show("Cancelled; nothing was saved.")
            return False
        if any(c.isspace() for c in value):
            show(f"{name} contains a space; nothing was saved. Check the key and run the command again.")
            return False
        show(f"{name}: {'•' * 8} received")
        values[name] = value
    save_env_values(env_file, values)
    show(f"\nSaved to {env_file} (readable only by you). Edit that file to change a key later.\n")
    return True
