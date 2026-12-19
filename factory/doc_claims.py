"""Control: what a doc names. Reads Markdown and changes nothing (FR-201).

A doc names a command, a setting or a step in three places only, so prose is never read as a claim:

  command   a fenced block tagged bash, sh, shell or console, or untagged: the word after `factory` (or a path
            ending in `/factory`), unless it starts with `-` or `<`; a comment is not read
  setting   a fenced toml block: each key, up to the block's first [table] header
  step      the table whose header row has a `Step` cell: the backticked names in that column
"""
import re
from typing import NamedTuple

from factory import config, workflows

SHELLS = ("bash", "sh", "shell", "console", "")     # "" is an untagged block
FENCE = re.compile(r"^\s*```(\w*)")
COMMENT = re.compile(r"(^|\s)#.*")
KEY = re.compile(r"^\s*([A-Za-z_]\w*)\s*=")
BACKTICKED = re.compile(r"`([^`]+)`")


class Named(NamedTuple):
    """One thing a doc names: its kind (command, setting or step), its name, and the text of the line it is on."""
    kind: str
    name: str
    line: str


def named(text) -> list[Named]:
    """Everything a doc names, from its code blocks and its table of steps."""
    found = []
    for tag, lines in _fences(text):
        if tag in SHELLS:
            found += _commands(lines)
        elif tag == "toml":
            found += _settings(lines)
    return found + list(_steps(text))


def unknown(text, known: dict[str, set[str]]) -> list[Named]:
    """What a doc names that is not in `known`, by kind."""
    return [found for found in named(text) if found.name not in known[found.kind]]


def known_names() -> dict[str, set[str]]:
    """What the factory has: its commands, its settings and its steps."""
    from factory import cli     # presentation; imported here so this layer never depends on it at load
    return {"command": set(cli.command_names()), "setting": set(config.SETTINGS), "step": workflows.step_names()}


def _fences(text):
    """Each fenced block, as (its language tag, "" for none; its lines)."""
    tag, lines = None, []
    for line in text.splitlines():
        fence = FENCE.match(line)
        if tag is None and fence:
            tag, lines = fence.group(1), []
        elif fence:
            yield tag, lines
            tag = None
        elif tag is not None:
            lines.append(line)


def _commands(lines):
    for line in lines:
        words = COMMENT.sub("", line).split()
        for word, after in zip(words, words[1:]):
            if _is_factory(word) and not after.startswith(("-", "<")):
                yield Named("command", after, line)


def _is_factory(word) -> bool:
    return word == "factory" or word.endswith("/factory")


def _settings(lines):
    for line in lines:
        if line.strip().startswith("["):      # a table's keys are not top-level settings
            return
        key = KEY.match(line)
        if key:
            yield Named("setting", key.group(1), line)


def _steps(text):
    column = None
    for line in text.splitlines():
        cells = _cells(line)
        if not cells:                       # not a table row: any table has ended
            column = None
        elif column is None:
            column = cells.index("Step") if "Step" in cells else None
        elif column < len(cells):
            yield from (Named("step", name, line) for name in BACKTICKED.findall(cells[column]))


def _cells(line) -> list[str]:
    """A table row's cells; [] for a line that is not one."""
    row = line.strip()
    if not row.startswith("|"):
        return []
    return [cell.strip() for cell in row.strip("|").split("|")]
