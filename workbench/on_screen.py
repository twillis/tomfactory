"""What the operator is looking at when sending a message, and the line that tells the coordinator (WB-20)."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Lines:
    first: int
    last: int


@dataclass(frozen=True)
class OnScreen:
    codebase: str
    path: str
    lines: Lines | None


def told(text: str, on_screen: OnScreen | None) -> str:
    """What the coordinator is sent: the text, after a line naming what is on screen if anything is."""
    if on_screen is None:
        return text
    return f"{_naming(on_screen)}\n\n{text}"


def _naming(on_screen: OnScreen) -> str:
    what = on_screen.path
    if on_screen.lines is not None:
        what = f"{_lines_words(on_screen.lines)} of {on_screen.path}"
    return f"I am reading {what}, as last committed in the codebase {on_screen.codebase}."


def _lines_words(lines: Lines) -> str:
    if lines.first == lines.last:
        return f"line {lines.first}"
    return f"lines {lines.first} to {lines.last}"
