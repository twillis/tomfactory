"""The factory's `show` record of one run, in the shape measured on 2026-12-17, for tests to stand in for it."""

PROMPT = "THE STEP'S OWN PROMPT AND REPLY"


def run_record(run_id, **run_fields):
    run = {"id": run_id, "request": "Add a farewell page.", "state": "done", "outcome": "accepted",
           "reason": "it passed", "branch": "factory/7-greet", "base_commit": "0" * 40, "target": "/codebase",
           "created_at": "2026-12-17T09:00:00Z", "ended_at": "2026-12-17T11:00:00Z", "run_kind": "change",
           "attempt_limit": 3, "title": PROMPT}
    return {"run": run | run_fields, "plans": [], "questions": [], "steps": [], "waiting": None, "stages": []}


def held_run(n, target):
    return {"id": n, "target": target, "branch": f"factory/{n}-change", "base_commit": "0" * 40, "title": f"run {n}",
            "state": "done", "outcome": "accepted", "request": f"Change {n}.\nIn more words.",
            "created_at": f"2026-12-{n:02d}T09:00:00Z"}


def step_record(name, attempt, passed, started_at, ended_at, cost_estimate, checks=(), *, step_id=1,
                persona="code writer", kind="agent", asked=PROMPT, produced=None):
    return {"id": step_id, "name": name, "kind": kind, "persona": persona, "attempt": attempt, "passed": passed,
            "failure": None if passed else "the build broke", "started_at": started_at, "ended_at": ended_at,
            "cost_estimate": cost_estimate, "checks": list(checks), "asked": asked,
            "produced": {"summary": PROMPT} if produced is None else produced, "tokens": PROMPT}


def check_record(name, passed, smell, note):
    return {"name": name, "passed": passed, "smell": smell, "note": note, "output": PROMPT}


def stage_record(name, by, group, state, tries):
    return {"name": name, "by": by, "group": group, "state": state, "tries": tries}
