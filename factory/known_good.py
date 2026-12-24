"""The factory maintains itself: a known-good copy, the canary, and the rollback (spec 007; FR-168, FR-169).

A gate, so hand-built (FR-166; spec 007, D2). The known-good copy is a separate clone of the factory, with its own
environment, in the factory's home. It drives nothing but the canary: after a factory change is merged, it drives the
checkout's factory through one tiny run, start to finish, with the scripted agent. If that run is accepted, the
known-good copy advances to the merge. If not, it reverts the merge with a new commit (history kept, nothing
discarded) and runs the canary again, to show the factory it left behind works.
"""
import json
import os
import pathlib
import stat
import sys
import tempfile
from dataclasses import dataclass

from factory import config, proc, workspace

DIR_NAME = "known-good"
SECONDS = 300           # the most a tiny run may take before the canary calls it failed


class Refused(Exception):
    """The install or the canary cannot go on; the message says why. operations.py hands it on as its own."""


@dataclass(frozen=True)
class Outcome:
    passed: bool
    said: str           # what the tiny run ended as, or why it never did


def where() -> pathlib.Path:
    """The known-good copy's folder, in the factory's home."""
    return config.home() / DIR_NAME


def _git(cwd, *args) -> str:
    try:
        return workspace.git(cwd, *args)
    except workspace.WorkspaceError as error:
        raise Refused(f"in {cwd}: {error}") from None


def _sync(folder) -> None:
    """The copy's own environment, as tomfactory's README makes one."""
    code, _, errors = proc.capture(["uv", "sync", "--project", str(folder)], cwd=folder, timeout=SECONDS)
    if code:
        raise Refused(f"uv sync failed in {folder}: {errors.strip()[-400:]}")


def commit() -> str:
    """The commit the known-good copy holds."""
    return _git(where(), "rev-parse", "HEAD")


def install(checkout) -> str:
    """A separate clone of `checkout` at its current commit, with its own environment (FR-168). Returns the commit."""
    if where().exists():
        raise Refused(f"a known-good copy is already installed at {where()}, holding {commit()}")
    at = _git(checkout, "rev-parse", "HEAD")
    _git(checkout, "clone", "--quiet", str(pathlib.Path(checkout).resolve()), str(where()))
    _git(where(), "checkout", "--quiet", "--detach", at)
    _sync(where())
    return at


def _advance(checkout, at) -> None:
    _git(where(), "fetch", "--quiet", str(pathlib.Path(checkout).resolve()), at)
    _git(where(), "checkout", "--quiet", "--detach", at)
    _sync(where())


def _ready(checkout) -> str:
    """The checkout's head, once it is fit for the canary: nothing uncommitted, and the head is a merge."""
    if _git(checkout, "status", "--porcelain"):
        raise Refused(f"{checkout} has uncommitted changes; the canary judges what is merged, so commit or stash them")
    head = _git(checkout, "rev-parse", "HEAD")
    if len(_git(checkout, "rev-list", "--parents", "-n", "1", head).split()) < 3:
        raise Refused(f"{checkout}'s head {head[:12]} is not a merge; the canary follows a merged factory run")
    return head


def canary(checkout, tiny_run=None, by=config.PACKAGE_DIR) -> str:
    """Judge the merged factory at `checkout` by one tiny run (FR-169); advance or revert. Returns what happened.
    Only the known-good copy runs it (`by`, the package doing the judging): the factory being judged cannot."""
    if not where().exists():
        raise Refused(f"no known-good copy is installed; make one first with `factory known-good install`")
    if not pathlib.Path(by).resolve().is_relative_to(where().resolve()):
        raise Refused(f"the canary is run by the known-good copy, never by the factory it judges:"
                      f" {where()}/.venv/bin/python -P -m factory canary {checkout} (-P, so a run from inside the"
                      f" checkout does not import the checkout's own factory)")
    tiny_run = tiny_run or run_tiny
    head = _ready(checkout)
    first = tiny_run(checkout)
    if first.passed:
        _advance(checkout, head)
        return f"canary passed at {head[:12]} ({first.said}); the known-good copy now holds it"
    _git(checkout, "revert", "--no-edit", "-m", "1", head)
    reverted = _git(checkout, "rev-parse", "HEAD")
    again = tiny_run(checkout)
    after = "passes" if again.passed else f"fails too ({again.said}): repair it with the known-good copy at {where()}"
    return (f"canary failed at {head[:12]}: {first.said}. Reverted the merge as {reverted[:12]}; the reverted tree"
            f" {after}")


# ---- the tiny run: driven inside the checkout's own interpreter, with its own scripted agent ----

PLAN = {"plan": "Add hello.py with greet(), which returns 'hello'.", "ideals_addressed": [], "conflicts": []}
TEST = "from hello import greet\n\n\ndef test_greets():\n    assert greet() == 'hello'\n"


def _speaks(blocking=None):
    said = {"questions": [], "measure": [], "rulings_checked": []}
    if blocking is None:
        said["no_behaviour_change"] = "no"      # the analyst's (Q855)
    else:
        said.update(blocking=[], notes=[])
    return {"envelope": said}


SCRIPT = [
    _speaks(),
    {"envelope": {"questions": [], "measure": [], "rulings_checked": [], "aligned": "yes", "how_much": "little",
                  "plan": PLAN["plan"], "estimate": "small", "edits": [], "declined": [], "ideals_addressed": [],
                  "conflicts": []}},
    _speaks(blocking=()), _speaks(blocking=()),
    {"envelope": {"summary": "a greeting test", "test_files": ["tests/test_hello.py"], "edge_cases": ["no name"]},
     "files": {"tests/test_hello.py": TEST}},
    {"envelope": {"summary": "added greet", "files_changed": ["hello.py"], "verdict": "accept", "reasons": [],
                  "defective_tests": []},
     "files": {"hello.py": "def greet():\n    return 'hello'\n"}},
    {"envelope": {"breaks": [{"file": "hello.py", "find": "'hello'", "replace": "'goodbye'", "test": "test_greets",
                              "why": "greet would return another word"}]}},
    {"envelope": {"summary": "sound", "suggestions": [], "warnings": []}},
    {"envelope": {"summary": "Added a greeting.", "files_changed": ["CHANGELOG.md"]},
     "files": {"CHANGELOG.md": "- Added a greeting.\n"}},
    {"envelope": {"verdict": "accept", "unbuilt": [], "details": [], "requirement_changes": [],
                  "reasons": ["it matches the plan"], "ideals_broken": []}},
    {"envelope": {"summary": "fine", "worked": [], "did_not": [], "refinement": [], "opportunities": [],
                  "threats": []}},
]

# Run by the checkout's interpreter, in the checkout: its own operations, its own scripted agent, its own script.
# The script is the judged factory's: its replies have the shape its own steps ask for, which the judge's older
# script may not (found merging run 241's Step 1, whose planner reply gained a key).
DRIVER = """
import json, os, pathlib, sys, time
from factory import config, known_good, operations
from factory.store import open_store
pathlib.Path(os.environ["TOMFACTORY_FAKE_SCRIPT"]).write_text(json.dumps(known_good.SCRIPT))
scratch = pathlib.Path(sys.argv[1])
target = operations.init_target(scratch)
settings = ((target / ".factory.toml").read_text()
            .replace('cycle = "auto"', 'cycle = "sprint"')
            .replace('red_command = ""',
                     'red_command = "python -m pytest -q -p no:cacheprovider --junitxml=test-report.xml {paths}"')
            .replace('test_report = ""', 'test_report = "test-report.xml"'))
(target / ".factory.toml").write_text(settings)
with open(target / ".gitignore", "a") as ignored:
    ignored.write("test-report.xml\\n")
import subprocess
subprocess.run(["git", "-c", "user.name=canary", "-c", "user.email=canary@localhost", "commit", "-qam", "sprint"],
               cwd=target, check=True)
run = operations.request("Add a greeting", target)
deadline = time.monotonic() + float(sys.argv[2])
while time.monotonic() < deadline:
    run = open_store(config.home()).get("runs", run.id)
    if run.state == "ended":
        break
    if run.state == "awaiting_approval":
        if (operations.waiting(run.id) or {}).get("for") == "agreement":   # a dialogue's plan: agreed, then approved
            operations.agree(run.id)
        operations.approve(run.id)
    time.sleep(0.2)
print(json.dumps({"state": run.state, "outcome": run.outcome, "reason": run.reason, "step": run.current_step}))
"""


def run_tiny(checkout) -> Outcome:
    """One tiny run of the checkout's factory, in a fresh home and on a scratch codebase, with its scripted agent."""
    checkout = pathlib.Path(checkout).resolve()
    with tempfile.TemporaryDirectory(prefix="tomfactory-canary-") as scratch:
        scratch = pathlib.Path(scratch)
        bin_dir = scratch / "bin"
        bin_dir.mkdir()
        silent = bin_dir / "notify-send"            # the desktop stays quiet during a canary
        silent.write_text("#!/bin/sh\n")
        silent.chmod(silent.stat().st_mode | stat.S_IEXEC)
        env = {**os.environ, "TOMFACTORY_HOME": str(scratch / "home"), "PYTHONPATH": str(checkout),
               "TOMFACTORY_AGENT": "tests.fake_agent:run_agent",
               "TOMFACTORY_FAKE_SCRIPT": str(scratch / "script.json"),
               "PATH": f"{bin_dir}{os.pathsep}{os.environ.get('PATH', '')}"}
        python = checkout / ".venv" / "bin" / "python"
        try:
            code, out, errors = proc.capture([str(python if python.exists() else sys.executable), "-c", DRIVER,
                                              str(scratch / "target"), str(SECONDS)],
                                             cwd=checkout, timeout=SECONDS + 30, env=env)
        except TimeoutError:
            return Outcome(False, f"the tiny run did not end within {SECONDS} seconds")
        if code:
            return Outcome(False, f"the tiny run could not be driven: {errors.strip()[-600:]}")
        ended = json.loads(out.strip().splitlines()[-1])
        if ended["state"] != "ended":
            return Outcome(False, f"the tiny run stopped at {ended['step']} ({ended['state']})")
        if ended["outcome"] != "accepted":
            return Outcome(False, f"the tiny run ended {ended['outcome']}: {ended['reason']}")
        return Outcome(True, "the tiny run was accepted")
