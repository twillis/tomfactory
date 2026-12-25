"""Control: the operator's sign-off of a codebase's scenarios, the rule and the record's format (FR-203, FR-204).

A codebase's operator features are the `.feature` files under its `hand_built` entries. Each has a record beside it,
`x.feature` -> `x.sign-offs.json`: a JSON list of entries, oldest first. A feature is signed off at a commit when an
entry's `blob` is the repository's object id of the feature's exact bytes there. This module writes nothing.
"""
import json

from factory import config, workspace


def record_path(feature) -> str:
    """Where a feature's sign-offs are kept: beside it."""
    return feature.removesuffix(".feature") + ".sign-offs.json"


def is_operators(path, hand_built) -> bool:
    """Is this file one of the operator's features: a `.feature` under a hand-built entry?"""
    return path.endswith(".feature") and config.under(path, hand_built)


def features_at(target, commit, hand_built) -> list[str]:
    """The operator's features as committed at `commit`."""
    return sorted(name for name in workspace.committed_files(target, commit, hand_built)
                  if is_operators(name, hand_built))


def entries(text) -> list[dict]:
    """A record's entries; ValueError unless it is a JSON list of objects that each have a `blob`."""
    found = json.loads(text)
    if not isinstance(found, list) or not all(isinstance(entry, dict) and "blob" in entry for entry in found):
        raise ValueError("a sign-off record is a JSON list of entries, each with its blob")
    return found


def with_entry(text, entry) -> str:
    """A record's new text: its entries (none when `text` is None) and then this one. ValueError where the record
    cannot be read, so its history is never written over."""
    kept = [] if text is None else entries(text)
    return json.dumps([*kept, entry], indent=2, ensure_ascii=False) + "\n"


def unsigned(target, commit, hand_built) -> list[str]:
    """Each operator feature at `commit` that has no sign-off matching its text there, with why (FR-204)."""
    found = [_why_unsigned(target, commit, feature) for feature in features_at(target, commit, hand_built)]
    return [why for why in found if why]


def _why_unsigned(target, commit, feature) -> str | None:
    """Why this feature is not signed off at `commit`; None where it is."""
    text = workspace.committed(target, commit, record_path(feature))
    if text is None:
        return f"{feature}: never signed off"
    try:
        kept = entries(text)
    except ValueError:
        return f"{feature}: its sign-off record cannot be read; mend it by hand"
    blob = workspace.blob_id(target, commit, feature)
    if any(entry["blob"] == blob for entry in kept):
        return None
    if not kept:
        return f"{feature}: never signed off"
    return f"{feature}: changed since it was signed off on {kept[-1].get('signed_off')}"
