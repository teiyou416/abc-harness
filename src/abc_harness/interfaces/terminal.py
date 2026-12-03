"""How the terminal looks: whether to color, the palette, the live status line with its animations, and the
chat's opening coin. Nothing here knows about trace events; console.py decides what to say, this module
decides how it is drawn."""

from __future__ import annotations

import os
import shutil
import sys
import threading
import time
from collections.abc import Callable
from enum import Enum
from typing import Literal, TextIO

RESET = "\033[0m"
GOLD = "\033[38;5;214m"  # bitcoin gold: the coin, the spinner
GREEN = "\033[32m"
RED = "\033[31m"
CYAN = "\033[36m"
DIM = "\033[2m"
ECHO_BAND = "\033[48;5;237m"  # the researcher's lines in the chat's scrollback: a dark grey band

# What a lasting line is, which sets its color:
# text: plain; tool: a tool call (cyan marker); ok: a success (green marker); warn: a problem the researcher
# should see (red); note: an outcome the agent handles itself (dim).
Kind = Literal["text", "tool", "ok", "warn", "note"]


def colors_on(stream: TextIO | None = None) -> bool:
    """Color only on a terminal, and never when NO_COLOR is set."""
    return (stream or sys.stdout).isatty() and "NO_COLOR" not in os.environ


def color_diff(diff: str) -> str:
    """Highlight the old and new sides of a unified diff for terminal review."""
    colors = {"+": GREEN, "-": RED}
    lines = []
    for line in diff.splitlines():
        color = colors.get(line[:1])
        lines.append(f"{color}{line}{RESET}" if color else line)
    return "\n".join(lines)


def paint(kind: Kind, text: str) -> str:
    """`text` in the color of its kind. The marker (the first word) alone is colored for tool and ok lines."""
    if kind in ("tool", "ok"):
        marker, sep, rest = text.partition(" ")
        return f"{CYAN if kind == 'tool' else GREEN}{marker}{RESET}{sep}{rest}"
    if kind == "warn":
        return f"{RED}{text}{RESET}"
    if kind == "note":
        return f"{DIM}{text}{RESET}"
    return text


class Animation(Enum):
    """The marker in front of the status line."""

    COIN = "coin"  # a coin turning: its face, then its edge
    PROMPT = "prompt"  # a blinking shell prompt in front of the command
    SEARCH_PAPERS = "search_papers"  # a light sweeping across the literature
    SEARCH_FILES = "search_files"  # files flipped through one by one


FRAMES = {
    Animation.COIN: ("₿", "|"),
    Animation.PROMPT: ("$", "$", "$", " ", " ", " "),
    Animation.SEARCH_PAPERS: ("•··", "·•·", "··•", "·•·"),
    Animation.SEARCH_FILES: ("■□□", "□■□", "□□■", "□■□"),
}
MARKER_COLOR = {Animation.PROMPT: GREEN}  # every other marker is gold


class StatusLine:
    """One line at the bottom, redrawn in place, with an animated marker and a clock. Lasting lines are written
    above it through `update`, which clears the line, writes them, and draws it again, all under one lock so a
    tick never lands between them. It draws only when `live`; elsewhere only the lasting lines appear."""

    def __init__(self, stream: TextIO, live: bool, color: bool, tick_seconds: float) -> None:
        self.stream, self.live, self.color, self.tick_seconds = stream, live, color, tick_seconds
        self.text = ""
        self.animation = Animation.COIN
        self._lock = threading.RLock()
        self._drawn = False
        self._frame = 0
        self._started = time.monotonic()
        self._ticker: threading.Thread | None = None

    def restart_clock(self) -> None:
        self._started = time.monotonic()

    def update(self, lines: list[tuple[Kind, str]], write: Callable[[str], None],
               status: tuple[str, Animation] | None = None) -> None:  # fmt: skip
        """Write `lines` above the status line, then show `status` (None keeps the current one; "" hides it)."""
        with self._lock:
            self._clear()
            for kind, text in lines:
                write(paint(kind, text) if self.color else text)
            if status is not None:
                self.text, self.animation = status
            self._draw()
        if self.text and self.live and self.tick_seconds and self._ticker is None:
            self._ticker = threading.Thread(target=self._tick, daemon=True)
            self._ticker.start()

    def hide(self) -> None:
        with self._lock:
            self._clear()
            self.text = ""

    def _tick(self) -> None:
        while True:
            time.sleep(self.tick_seconds)
            with self._lock:
                if self.text:
                    self._frame += 1
                    self._clear()
                    self._draw()

    def _clear(self) -> None:
        if self._drawn:
            self.stream.write("\r\033[K")
            self.stream.flush()
            self._drawn = False

    def _draw(self) -> None:
        if not (self.live and self.text):
            return
        elapsed = int(time.monotonic() - self._started)
        clock = f"{elapsed // 60}m{elapsed % 60:02d}s" if elapsed >= 60 else f"{elapsed}s"
        width = max(20, shutil.get_terminal_size().columns - 1)
        frames = FRAMES[self.animation]
        marker = frames[self._frame % len(frames)]
        room = width - len(f"{marker}  · {clock}")
        text = self.text if len(self.text) <= room else self.text[: max(0, room - 1)] + "…"
        if self.color:
            marker = f"{MARKER_COLOR.get(self.animation, GOLD)}{marker}{RESET}"
        self.stream.write(f"\r{marker} {text} · {clock}")
        self.stream.flush()
        self._drawn = True


# The ₿ cut out of the coin in the chat's opening screen, before it is scaled.
COIN_GLYPH = (
    ".....###.###......",
    ".....###.###......",
    "##############....",
    "...####.....####..",
    "...####......####.",
    "...####......####.",
    "...####.....####..",
    "...############...",
    "...####.......####",
    "...####........###",
    "...####........###",
    "...####.......####",
    "##############....",
    ".....###.###......",
    ".....###.###......",
)
COIN_DIAMETER, COIN_GLYPH_SHARE = 34, 0.56
COIN_SIZES = (34, 32, 30, 28, 26, 24)  # diameters to try, largest first; smaller ones no longer read as ₿
SPLASH_CREDIT = "From Shudo Lab@KyotoU"  # centred under the coin
SPLASH_GAP = 1  # blank rows between the credit and the greeting
SPLASH_BELOW = 6  # rows kept under the coin: the greeting lines and the input box with its status line


def coin(diameter: int = COIN_DIAMETER, samples: int = 4) -> list[str]:
    """A gold coin with a ₿ cut out of it, as text. Each character cell holds two square pixels
    (half blocks), and each pixel is gold when most of its samples are, which smooths the edges."""
    glyph_h, glyph_w = len(COIN_GLYPH), len(COIN_GLYPH[0])
    scale = diameter * COIN_GLYPH_SHARE / glyph_h
    r = diameter / 2

    def gold(x: float, y: float) -> bool:
        cx, cy = x - r, y - r
        if cx * cx + cy * cy > r * r:
            return False
        gx, gy = cx / scale + glyph_w / 2, cy / scale + glyph_h / 2
        return not (0 <= gx < glyph_w and 0 <= gy < glyph_h and COIN_GLYPH[int(gy)][int(gx)] == "#")

    def pixel(x: int, y: int) -> bool:
        hits = sum(gold(x + (i + 0.5) / samples, y + (j + 0.5) / samples) for i in range(samples) for j in range(samples))
        return hits * 2 >= samples * samples

    cells = {(True, True): "█", (True, False): "▀", (False, True): "▄", (False, False): " "}
    return ["".join(cells[pixel(x, y), pixel(x, y + 1)] for x in range(diameter)).rstrip()
            for y in range(0, diameter, 2)]  # fmt: skip


def splash(columns: int, lines: int, color: bool = True) -> str:
    """One screen for the chat to open on: the largest coin that fits, with the credit under it, centred across
    and placed just above the greeting and the input box, then blank lines down to the last row. A terminal too small for the smallest coin gets the credit alone."""
    size = next((d for d in COIN_SIZES if columns >= d + 4 and lines >= d // 2 + 2 + SPLASH_BELOW + SPLASH_GAP), 0)
    credit = " " * ((columns - len(SPLASH_CREDIT)) // 2) + SPLASH_CREDIT
    art = [" " * ((columns - size) // 2) + row if row else "" for row in coin(size)] + ["", credit] if size else [credit]
    if columns < len(SPLASH_CREDIT) or lines < len(art) + SPLASH_BELOW + SPLASH_GAP:
        return "\n" * (lines - 1)
    top = lines - len(art) - SPLASH_BELOW - SPLASH_GAP  # just above the greeting and the input box
    body = [f"{GOLD}{row}{RESET}" if color and row else row for row in art]
    return "\n" * top + "\n".join(body) + "\n" * (lines - top - len(art))
