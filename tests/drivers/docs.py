"""The docs a run keeps true: the reviewer's and documenter's scripted replies about an untrue doc, the factory's own
README and manual, and the check of what they name (FR-197 to FR-201)."""
from dataclasses import dataclass

from factory import config, doc_claims

CLAIM = "CHANGELOG.md says `factory frobnicate` exists; the change removed it"
UNTRUE = {"envelope": {"verdict": "untrue_doc", "reasons": [CLAIM], "ideals_broken": []}}
MENDED = {"envelope": {"summary": "CHANGELOG.md no longer names factory frobnicate", "files_changed": ["CHANGELOG.md"]},
          "files": {"CHANGELOG.md": "- Added a greeting; factory frobnicate is gone.\n"}}

DOCS = ("README.md", "docs/manual.md")
REVIEWING = "# Task: review the result"
UNTRUE_DOCS = ("Docs the change made untrue", "quotes the claim")       # the untrue_docs fragment


def the_readme_and_manual() -> dict[str, str]:
    """The factory's own README and manual, by name."""
    return {name: (config.CLONE / name).read_text() for name in DOCS}


def known_names():
    """Every command, setting and step the factory has, by kind."""
    return doc_claims.known_names()


@dataclass(frozen=True)
class Found:
    """A name a doc's code block shows, by its kind, and the line it is on."""
    kind: str
    line: str


def named(text) -> list[Found]:
    """What the text's code blocks name."""
    return [Found(n.kind, n.line) for n in doc_claims.named(text)]


def unknown(text, known) -> list[Found]:
    """What the text's code blocks name that is not among `known`."""
    return [Found(n.kind, n.line) for n in doc_claims.unknown(text, known)]
