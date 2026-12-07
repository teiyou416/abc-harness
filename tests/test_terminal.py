"""Terminal drawing without trace events: the status line's animations and the chat's opening coin
(terminal.display.StatusLine, terminal.display.splash)."""

from __future__ import annotations

import io

from abc_harness.interfaces.common.events import Animation
from abc_harness.interfaces.terminal.display import COIN_DIAMETER, SPLASH_CREDIT, StatusLine, coin, splash


def test_the_status_line_writes_lasting_lines_above_itself_and_hides():
    screen, lines = io.StringIO(), []
    line = StatusLine(screen, live=True, color=False, tick_seconds=0)
    line.update([], lines.append, ("Thinking", Animation.COIN))
    line.update([("tool", "● pwd")], lines.append, ("pwd", Animation.PROMPT))
    line.hide()
    assert lines == ["● pwd"]
    assert "\r₿ Thinking · " in screen.getvalue() and "\r$ pwd · " in screen.getvalue()
    assert screen.getvalue().endswith("\r\033[K") and line.text == ""


def test_lines_are_colored_by_kind_not_by_their_text():
    lines = []
    line = StatusLine(io.StringIO(), live=False, color=True, tick_seconds=0)
    line.update([("warn", "✓ looks fine"), ("note", "! not a problem"), ("text", "plain")], lines.append)
    assert lines == ["\033[31m✓ looks fine\033[0m", "\033[2m! not a problem\033[0m", "plain"]


def test_off_a_terminal_nothing_is_drawn():
    screen = io.StringIO()
    StatusLine(screen, live=False, color=False, tick_seconds=0).update([], lambda s: None, ("Thinking", Animation.COIN))
    assert screen.getvalue() == ""


def test_splash_fills_one_screen_and_centres_the_coin():
    art = coin()
    assert len(art) == COIN_DIAMETER // 2 and max(len(row) for row in art) <= COIN_DIAMETER
    assert " " in art[len(art) // 2].strip()  # the ₿ is cut out of the middle of the coin
    screen = splash(80, 30, color=False)
    assert screen.count("\n") == 29  # the cursor ends on the last row, where the input box starts
    assert "\033" not in screen
    middle = screen.split("\n")[screen.split("\n").index(next(r for r in screen.split("\n") if r.strip()))]
    assert middle.startswith(" " * ((80 - COIN_DIAMETER) // 2))


def test_splash_shrinks_the_coin_to_fit_and_keeps_the_credit_when_none_fits():
    for columns, lines in ((80, 24), (80, 15), (30, 40), (20, 10)):
        assert splash(columns, lines, color=False).count("\n") == lines - 1
    assert "█" in splash(80, 24, color=False)  # a default terminal shows the coin
    assert "█" not in splash(80, 15) and SPLASH_CREDIT in splash(80, 15)
    assert splash(20, 10) == "\n" * 9  # too narrow even for the credit
