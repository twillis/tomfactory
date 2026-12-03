"""A Markdown outline: where its headings are, and how to set a document's headings below a section (FR-173).

When the factory fills a prompt with a document (the approved plan, say), the document's headings are pushed below
the heading above its placeholder, so the prompt's outline holds it. Lines inside fenced code are not headings.

Not handled: headings indented by one to three spaces, and setext headings (a line underlined with = or -); they are
left as they are. A `# ` line that a test runner prints into unfenced check output is taken as a heading, and moved.
"""
import re

HEADING = re.compile(r"^(#{1,6})(\s)")
FENCES = ("```", "~~~")
DEEPEST = 6         # Markdown has no level 7


def _fences(lines) -> tuple[list[bool], bool]:
    """For each line, whether it is part of fenced code (its opening and closing markers included); and whether a
    fence is still open after the last line. A fence closes only on the marker that opened it."""
    inside = []
    opened_with = None
    for line in lines:
        stripped = line.strip()
        marker = next((fence for fence in FENCES if stripped.startswith(fence)), None)
        if opened_with is None and marker:
            opened_with = marker
            inside.append(True)
        elif opened_with is not None:
            inside.append(True)
            if stripped.startswith(opened_with):
                opened_with = None
        else:
            inside.append(False)
    return inside, opened_with is not None


def _headings(lines) -> list[tuple[int, int]]:
    """Each heading outside fences, as (line index, level)."""
    inside, _ = _fences(lines)
    found = []
    for index, line in enumerate(lines):
        match = HEADING.match(line)
        if match and not inside[index]:
            found.append((index, len(match.group(1))))
    return found


def inside_fence(text) -> bool:
    """Whether `text` ends inside fenced code."""
    _, still_open = _fences(text.splitlines())
    return still_open


def section_level(text) -> int:
    """The level of the last heading outside fences in `text`; 0 if there is none."""
    headings = _headings(text.splitlines())
    if not headings:
        return 0
    _, level = headings[-1]
    return level


def nested(document, level) -> str:
    """The document with its headings pushed below a section of this level: its top heading one level deeper, the
    rest kept in step, none deeper than level 6. A document already below the section is left as it is."""
    lines = document.split("\n")
    headings = _headings(lines)
    if not headings:
        return document
    top = min(depth for _, depth in headings)
    if top > level:
        return document
    shift = level + 1 - top
    for index, depth in headings:
        deeper = min(DEEPEST, depth + shift)
        lines[index] = "#" * deeper + lines[index][depth:]
    return "\n".join(lines)
