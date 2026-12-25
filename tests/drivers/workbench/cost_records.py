"""The factory's `costs` entry of one run, in the shape measured on 2026-12-17, for tests to stand in for it."""

from tests.drivers.workbench.story_records import PROMPT


def _part(added_removed):
    added, removed = added_removed
    return {"added": added, "removed": removed, "files": 1}


def cost_record(run_id, target, total, *, kind="change", state="ended", outcome="accepted", phases=None,
                lines=None, operator_answers=0, created_at="2026-12-17T14:46:59.972Z"):
    """`lines` is None (no change size) or the (added, removed) pairs of the code, the tests and the docs."""
    change_size = None
    if lines is not None:
        code, tests, docs = lines
        change_size = {"code": _part(code), "tests": _part(tests), "docs": _part(docs),
                       "other": {"added": 0, "removed": 0, "files": 0}}
    return {"id": run_id, "target": target, "kind": kind, "state": state, "outcome": outcome,
            "created_at": created_at, "ended_at": None,
            "phases": phases or {"design": total, "tests_and_build": 0.0, "review_and_docs": 0.0},
            "total": total, "change_size": change_size, "operator_answers": operator_answers, "secret": PROMPT}
