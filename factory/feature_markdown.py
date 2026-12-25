"""Presentation: a feature file as Markdown, for the operator to read on a phone (FR-202).

Read line by line, each line stripped. Blank lines and `#` comments are left out; every other line reaches the
operator. An outline's `<name>` placeholders are set in code spans, because a Markdown viewer reads a bare `<name>` as
an HTML tag and hides it, and the operator must see every word they sign off. Kept out of the hand-built gate, so a
later run may make it read better.
"""
import re

from factory.checks import SCENARIO

EXAMPLES = re.compile(r"^(?:Examples|Scenarios):\s*(.*?)\s*$")
PLACEHOLDER = re.compile(r"<[^<>`\n]+>")      # an outline's <name>, which a viewer would hide as a tag
STEP = re.compile(r"^(?:Given|When|Then|And|But)\s|^\*\s")
DOC_STRING = ('"""', "```")


def markdown(text) -> str:
    """The Markdown made from a feature file's text: headings, numbered scenarios, steps as bullets."""
    reader = _Reader()
    for line in text.splitlines():
        reader.read(line.strip())
    return "\n".join(PLACEHOLDER.sub(lambda found: f"`{found.group(0)}`", line) for line in reader.lines) + "\n"


class _Reader:
    """What has been made so far, and what the next line needs to know."""

    def __init__(self):
        self.lines = []             # the Markdown so far
        self.tags = []              # @tags held for the next heading
        self.number = 0             # scenarios so far, numbered across the file
        self.in_examples = False    # inside an Examples block, whose table is shown as a list
        self.header = None          # that table's header row, once read
        self.in_doc_string = False

    def read(self, line) -> None:
        if self.in_doc_string:
            self._doc_string(line)
        elif not line or line.startswith("#"):
            return
        elif line.startswith("@"):
            self.tags += line.split()
        elif line.startswith("|"):
            self._row(line)
        elif line.startswith(DOC_STRING):
            self.in_doc_string = True
        else:
            self._other(line)

    def _doc_string(self, line) -> None:
        if line.startswith(DOC_STRING):
            self.in_doc_string = False
        else:
            self.lines.append(f"  > {line}".rstrip())

    def _row(self, line) -> None:
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if not self.in_examples:
            self.lines.append("  - " + " | ".join(cells))
        elif self.header is None:
            self.header = cells
        else:
            self.lines.append("- " + "; ".join(f"{head}: {value}" for head, value in zip(self.header, cells)))

    def _other(self, line) -> None:
        scenario = SCENARIO.match(line)
        examples = EXAMPLES.match(line)
        if examples:
            self._heading(f"Examples: {examples.group(1)}".rstrip(), examples=True)
        elif scenario:
            self.number += 1
            self._heading(f"**{self.number}. {scenario.group(1)}**")
        elif line.startswith("Feature:"):
            self._heading("# " + line.removeprefix("Feature:").strip())
        elif line.startswith("Rule:"):
            self._heading("## " + line.removeprefix("Rule:").strip())
        elif line.startswith("Background:"):
            self._heading("**Background**")
        elif STEP.match(line):
            self.lines.append(f"- {line}")
        else:
            self.lines.append(line)         # description text, as it is

    def _heading(self, text, examples=False) -> None:
        """A heading starts a block of its own, after one blank line, carrying any tags held for it."""
        if self.tags:
            text += f" _{' '.join(self.tags)}_"
            self.tags = []
        if self.lines:
            self.lines.append("")
        self.lines.append(text)
        self.in_examples, self.header = examples, None
