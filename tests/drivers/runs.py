"""Driving the factory in process with the scripted fake agent: the scratch codebases, the speakers' and steps' scripted
replies, the factory's operations as the orchestrator calls them, and what a run recorded, as named values (FR-206).

FakeAgent is defined in tests/fake_agent.py, which factory/known_good.py's canary loads by that path, and is offered
here to the glue.

QUESTION, LEAD_KNOWS and LEAD_UNSURE are a step's question and the lead's two answers."""
import contextlib
import json
import re
import subprocess
import tempfile
from dataclasses import dataclass

import pytest

from factory import cli, config, operations, records, run_record
from factory.store import open_store
from factory.workspace import Workspace
from tests.fake_agent import FakeAgent

QUESTION = {"envelope": {"question": "Should the greeting end with an exclamation mark?"}}
LEAD_KNOWS = {"envelope": {"answer": "No. The plan says to return exactly 'hello'.", "confident": "yes"}}
LEAD_UNSURE = {"envelope": {"answer": "The documents do not say.", "confident": "no"}}


# ---- a scratch codebase ----

def git(cwd, *args):
    """Run git in a test repository and return its output."""
    done = subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True)
    return done.stdout.strip()


def make_target(path, extra_files=None):
    """A git repository with one commit holding the default target files."""
    path.mkdir(parents=True, exist_ok=True)
    git(path, "init", "-q", "-b", "main")
    git(path, "config", "user.name", "Test Operator")
    git(path, "config", "user.email", "operator@example.invalid")
    (path / ".factory.toml").write_text(config.DEFAULT_FACTORY_TOML)
    (path / ".gitignore").write_text(config.DEFAULT_GITIGNORE)
    for name, text in (extra_files or {}).items():
        file = path / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(text)
    git(path, "add", "-A")
    git(path, "commit", "-q", "-m", "base")
    return path


def commit_files(target, files):
    """Write these files into a target and commit them. Returns the target."""
    for name, text in (files or {}).items():
        (target / name).parent.mkdir(parents=True, exist_ok=True)
        (target / name).write_text(text)
    if files:
        git(target, "add", "-A")
        git(target, "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-q", "-m", "files")
    return target


def blob_of(text) -> str:
    """Git's object id for this text's exact bytes, as a sign-off records it (FR-203). Run outside any repository:
    contained, the factory's own checkout is a worktree whose git folder is hidden, and git there fails."""
    data = text if isinstance(text, bytes) else text.encode()
    return subprocess.run(["git", "hash-object", "--stdin"], input=data, capture_output=True, check=True,
                          cwd=tempfile.gettempdir()).stdout.decode().strip()


def signed_off(files) -> dict:
    """These files, with a sign-off record beside each .feature, in FR-203's format, matching its text, so a run
    on them is not refused (FR-204)."""
    entry = {"signed_off": "2026-12-24T00:00:00Z", "words": "Yes", "shown": ["# shown"]}
    return {**files, **{name.removesuffix(".feature") + ".sign-offs.json":
                        json.dumps([{"blob": blob_of(text), **entry}], indent=2) + "\n"
                        for name, text in files.items() if name.endswith(".feature")}}


def layered(glue_check="refuse", layers=True) -> dict:
    """A scratch codebase's files keeping a step vocabulary and drivers (FR-206): nums.py, a driver reaching it, a
    vocabulary of one Given step, and settings naming both (neither, where `layers` is false)."""
    paths = {"step_vocabulary": ("tests/steps/",), "drivers": ("tests/drivers/",)} if layers else {}
    return {"nums.py": "def add(a, b):\n    return a + b\n",
            "tests/drivers/numbers.py": ('"""Reaches nums for the scenarios."""\nimport nums\n\n\n'
                                         'def add_up(*values):\n    """Adds the numbers up, through nums."""\n'
                                         '    total = 0\n'
                                         '    for value in values:\n        total = nums.add(total, value)\n'
                                         '    return total\n'),
            "tests/steps/vocabulary.py": "from pytest_bdd import given\n\n\n@given('a number')\ndef a_number():\n"
                                         "    return 1\n",
            ".factory.toml": config.factory_toml(**paths, glue_check=glue_check)}


SPRINT_TOML = 'cycle = "sprint"'


def sprint_settings(extra=""):
    return {".factory.toml": config.DEFAULT_FACTORY_TOML.replace('cycle = "auto"', SPRINT_TOML) + extra}


def section(text, heading):
    """The text after `heading`, up to the next line that starts with `## `."""
    return re.split(r"^## ", text.split(heading, 1)[1], maxsplit=1, flags=re.M)[0]


def default_backlog_done_file() -> str:
    """The backlog's done file where a codebase's .factory.toml chooses nothing."""
    return config.TargetConfig().backlog_done_file


def settings_file(**chosen):
    """The text of a .factory.toml with these settings chosen."""
    return config.factory_toml(**chosen)


def docs_paths_at_head(target) -> list[str]:
    """The doc paths the codebase's settings at its head commit name."""
    return config.read_target_config(target, git(target, "rev-parse", "HEAD")).docs_paths


# ---- a dialogue's speakers (FR-119 to FR-129): what each says in one round ----

PLAN = {"plan": "Add hello.py that prints hello.", "edits": [], "ideals_addressed": ["keeps the layers apart"],
        "conflicts": []}


def checked(questions):
    """Why no ruling settles each question, one item each, as every speaker says (FR-156)."""
    return [f"no ruling in the standing documents settles: {q}" for q in questions]


def speaks(questions=(), measure=(), blocking=None, notes=(), cost=0.0, no_behaviour_change="no"):
    """The analyst's batch, or with `blocking` the architect's or the plan check's: what would break the build or
    contradict a ruling, and the notes the planner may take or leave (FR-130). The analyst's says whether the ask
    changes no behaviour (Q855)."""
    said = {"questions": list(questions), "measure": list(measure), "rulings_checked": checked(questions)}
    if blocking is None:
        said["no_behaviour_change"] = no_behaviour_change
    else:
        said.update(blocking=list(blocking), notes=list(notes))
    return {"envelope": said, "cost": cost}


def merges(*groups):
    """The light model's reply to the merge of a round's questions (FR-132): each group, the question ids that ask
    the same thing, the one to keep first."""
    return {"envelope": {"merged": [list(group) for group in groups]}}


def planner_says(plan=PLAN["plan"], questions=(), measure=(), estimate="small: one file, about $5", declined=(),
                 how_much="little: the ask is plain", cost=0.0):
    """The planner's batch: aligned, with the plan and an estimate, when it asks nothing."""
    aligned = not questions and not measure
    return {"envelope": {"questions": list(questions), "measure": list(measure), "rulings_checked": checked(questions),
                         "aligned": "yes" if aligned else "no",
                         "how_much": how_much, "plan": plan if aligned else "", "estimate": estimate if aligned else "",
                         "edits": [], "declined": list(declined), "ideals_addressed": PLAN["ideals_addressed"],
                         "conflicts": []},
            "cost": cost}


def aligned_round(plan=PLAN["plan"]):
    """One round in which nobody asks anything and the planner proposes aligned."""
    return [speaks(), planner_says(plan), speaks(blocking=()), speaks(blocking=())]


# ---- a scripted run: what each persona "does", for the fake agent ----

TEST = ("from hello import greet\n\n\ndef test_greets():\n    assert greet() == 'hello'\n\n\n"
        "def test_empty_name_still_greets():\n    assert greet('') == 'hello'\n")
CODE = "def greet(name=''):\n    return 'hello'\n"
WRONG = "def greet(name=''):\n    return 'goodbye'\n"

WRITE_TESTS = {"envelope": {"summary": "greeting tests", "test_files": ["tests/test_hello.py"],
                            "edge_cases": ["an empty name"]},
               "files": {"tests/test_hello.py": TEST}}
BUILD = {"envelope": {"summary": "added greet", "files_changed": ["hello.py"], "verdict": "accept", "reasons": [],
                      "defective_tests": []},
         "files": {"hello.py": CODE},
         "events": [("agent_text", "BUILDER-PRIVATE-THOUGHT", {"text": "BUILDER-PRIVATE-THOUGHT"})]}
ARCHITECT = {"envelope": {"summary": "sound, with one thing to tidy later",
                          "suggestions": ["the greeting text is repeated; give it one home"], "warnings": []},
             "files": {"docs/backlog.md": "- the greeting text is repeated; give it one home\n"}}
SOUND = {"envelope": {"summary": "sound", "suggestions": [], "warnings": []}}    # an architect with nothing to add
REVIEW = {"envelope": {"verdict": "accept", "reasons": ["it matches the request"], "ideals_broken": []}}
BREAKS = {"envelope": {"breaks": []}}     # a breaker that proposes nothing: no extra test run (FR-185)
DOCUMENT = {"envelope": {"summary": "Added a greeting.", "files_changed": ["CHANGELOG.md"]},
            "files": {"CHANGELOG.md": "- Added a greeting.\n"}}
STRENGTHENED = {"envelope": {"summary": "test_greets now compares the whole greeting",
                             "strengthened": ["tests/test_hello.py"]}}
ORDER = ["plan", "baseline", "write_tests", "red", "build", "test", "propose_breaks", "try_breaks", "check_survivors",
         "check_scenario_breaks",
         "architecture_review", "document", "review", "finish"]


def script(**changes):
    """The happy script, with any step's entry replaced. A list gives one entry per attempt."""
    entries = {"plan": {"envelope": PLAN}, "write_tests": WRITE_TESTS, "build": BUILD, "propose_breaks": BREAKS,
               "architecture_review": ARCHITECT, "review": REVIEW, "document": DOCUMENT}
    entries.update(changes)
    flat = []
    for name in ("plan", "write_tests", "build", "propose_breaks", "architecture_review", "document", "review"):
        value = entries[name]
        flat += value if isinstance(value, list) else [value]
    return flat


def told(fake, task) -> str:
    """The prompt of the first call that starts with `task`, its whitespace made single spaces."""
    return " ".join(next(call["prompt"] for call in fake.calls if call["prompt"].startswith(task)).split())


# ---- driving a run ----

_patch = None


def use_monkeypatch(monkeypatch):
    """This test's monkeypatch, so drive_with can swap the launcher without being handed it; conftest's autouse
    fixture hands it over as each test starts."""
    global _patch
    _patch = monkeypatch


def in_process(fake):
    """A launcher that carries the run forward here and now, with a fake agent, through the carrier (FR-178)."""
    from factory import carrier

    def launcher(store, run, state, step):
        records.set_state(store, run.id, state, current_step=step)
        carrier.advance(store, run.id, adapter=fake)

    return launcher


def drive_with(fake):
    """From here on in this test, every run is carried forward here and now, by this fake agent.

    Operations normally hand a run to a detached driver process (operations.launch). This
    replaces that one function, so a whole run happens inside the test.
    """
    _patch.setattr(operations, "launch", in_process(fake))
    return fake


def to_the_end(target, fake, request="Add a greeting", **kw):
    """Request, then approve whenever the run waits for approval, until it ends or asks a question.

    Returns the run and how many times it was approved.
    """
    drive_with(fake)
    run, waits = operations.request(request, target, **kw), 0
    while run.state == "awaiting_approval" and not _question_waiting(run.id):
        waits += 1
        if (operations.waiting(run.id) or {}).get("for") == "agreement":      # a dialogue's plan: agreed, then approved
            operations.agree(run.id)
        run = operations.approve(run.id)
    return run, waits


def _question_waiting(run_id) -> bool:
    with _reading(config.home()) as store:
        return records.pending_question(store, run_id) is not None


def start(target, entries, request="Add a greeting", **kw):
    fake = drive_with(FakeAgent(entries))
    return operations.request(request, target, **kw), fake


def not_driven(store, run, state, step):
    """A launcher that hands the run to no driver: it only records where the run carries on from."""
    records.set_state(store, run.id, state, current_step=step)


# ---- the operations, as the orchestrator calls them ----

def request(text, target):
    """`factory request`: the run asked for."""
    return operations.request(text, target)


def agree(run_id, **chosen):
    """`factory agree`, with its choices (`take=[...]`)."""
    return operations.agree(run_id, **chosen)


def approve(run_id):
    """`factory approve`."""
    return operations.approve(run_id)


def plan_text(run_id):
    """The plan as `factory plan` shows it."""
    return operations.plan(run_id).text


@dataclass(frozen=True)
class Asked:
    """A question waiting: the step that asked it, who asked, and the question."""
    step: str
    asked_by: str
    question: str


def questions_asked(run_id) -> list[Asked]:
    """The questions waiting, as `factory questions` gives them."""
    return [Asked(q.step, q.asked_by, q.question) for q in operations.questions(run_id).questions]


def waiting_for(run_id):
    """What the run waits for, as `factory status` says."""
    return operations.waiting(run_id)["for"]


def step_shown(run_id, name) -> int:
    """The id of the run's first step of that name, as `factory show` gives its steps."""
    return next(step.id for step in operations.show(run_id).steps if step.name == name)


def init_target(path):
    """`factory init-target`: a new codebase at `path`."""
    return operations.init_target(path)


def hand_to_no_driver(monkeypatch):
    """From here on in this test, a run started or resumed is handed to no driver: it waits where it is."""
    monkeypatch.setattr(operations, "launch", not_driven)


def refusal(action) -> str:
    """The message of the refusal `action()` meets; fails where it was not refused."""
    with pytest.raises(operations.Refused) as refused:
        action()
    return str(refused.value)


def command(args, capsys) -> tuple[int, str]:
    """A factory command run as from the shell: its exit code and what it printed, from a clean capture."""
    capsys.readouterr()
    return cli.main(args), capsys.readouterr().out


# ---- what a run recorded: named values, never the store's rows ----

@contextlib.contextmanager
def _reading(home):
    """The factory's store at `home`, opened read-only and closed after."""
    store = open_store(home, read_only=True)
    try:
        yield store
    finally:
        store.db.close()


def _steps(store, run_id, name):
    return [s for s in store.query("steps", {"run_id": run_id}) if s.name == name]


def names(store, run):
    return [s.name for s in store.query("steps", {"run_id": run.id})]


def record(store, run, name, attempt=-1):
    return _steps(store, run.id, name)[attempt]


@dataclass(frozen=True)
class Said:
    """What a check said: whether it passed, and its note."""
    passed: bool
    note: str


@dataclass(frozen=True)
class Ended:
    """How a run ended: its outcome, and the reason given."""
    outcome: str | None
    reason: str | None


def checkout_head(home, run_id):
    """The commit the run's checkout is at, the checkout being where the factory at `home` recorded it."""
    with _reading(home) as store:
        return Workspace.of(store.get("runs", run_id)).head()


def runs_recorded(home) -> int:
    """How many runs the factory at `home` recorded."""
    with _reading(home) as store:
        return len(store.query("runs"))


def run_standing(home, run_id) -> tuple[str, str]:
    """Where the run stands as the factory at `home` recorded it: its state and the base commit it is on."""
    with _reading(home) as store:
        run = store.get("runs", run_id)
    return run.state, run.base_commit


def run_ended(home, run_id) -> Ended:
    """How the run ended, as the factory at `home` recorded it."""
    with _reading(home) as store:
        run = store.get("runs", run_id)
    return Ended(run.outcome, run.reason)


def run_branch(home, run_id) -> str:
    """The branch the run's work is on."""
    with _reading(home) as store:
        return store.get("runs", run_id).branch


def plan_decisions(home, run_id) -> list[tuple[int, str]]:
    """Each plan recorded for the run, oldest first, as its version and what the operator decided of it."""
    with _reading(home) as store:
        return [(plan.version, plan.decision) for plan in store.query("plans", {"run_id": run_id})]


def plan_recorded(home, run_id, version) -> str:
    """The text of this version of the run's plan, as recorded."""
    with _reading(home) as store:
        [plan] = store.query("plans", {"run_id": run_id, "version": version})
    return plan.text


def current_decision(home, run_id) -> str:
    """What the operator decided of the run's current plan."""
    with _reading(home) as store:
        return records.current_plan(store, run_id).decision


def steps_recorded(home, run_id) -> int:
    """How many steps the factory at `home` recorded for the run."""
    with _reading(home) as store:
        return len(store.query("steps", {"run_id": run_id}))


def agreed_choices(home, run_id):
    """What each agreement to the run's plan chose (its version and the notes it took), oldest first."""
    with _reading(home) as store:
        return [event.payload for event in store.query("events", {"run_id": run_id, "kind": "agreed"})]


def steps_run(home, run_id) -> list[str]:
    """The name of each step the run ran, in order."""
    with _reading(home) as store:
        return names(store, store.get("runs", run_id))


def passed_each(home, run_id, name) -> list[bool]:
    """Whether each attempt at the step passed, oldest first."""
    with _reading(home) as store:
        return [s.passed for s in _steps(store, run_id, name)]


def step_output(home, run_id, name, attempt=-1) -> str:
    """The output an attempt at the step produced."""
    with _reading(home) as store:
        return _steps(store, run_id, name)[attempt].produced["output"]


def _check(step, name):
    """The check of that name among those the step recorded."""
    return next(check for check in step.checks if check["name"] == name)


def check_said(home, run_id, name, check, attempt=-1) -> Said:
    """What the named check said of an attempt at the step."""
    with _reading(home) as store:
        step = _steps(store, run_id, name)[attempt]
    said = _check(step, check)
    return Said(said["passed"], said["note"])


def failing_each(home, run_id, name, check) -> list[list[str]]:
    """For each attempt at the step, oldest first, the tests the named check found failing."""
    with _reading(home) as store:
        steps = _steps(store, run_id, name)
    failing = []
    for step in steps:
        found = _check(step, check)
        failing_tests = found["failing"]["tests"]
        failing.append([failing_test["test"] for failing_test in failing_tests])
    return failing


def step_commits(home, run_id, name) -> list[str | None]:
    """The commit each attempt at the step made, oldest first; None for an attempt that made none."""
    with _reading(home) as store:
        found = [store.query("events", {"run_id": run_id, "step_id": step.id, "kind": "commit"})
                 for step in _steps(store, run_id, name)]
    return [each[0].payload["commit"] if each else None for each in found]


def left_for_the_merge(home, run_id) -> list[str]:
    """The step of each finding the run left for the merge."""
    with _reading(home) as store:
        return [e.payload["step"] for e in store.query("events", {"run_id": run_id, "kind": "left"})]


def record_section(target, home, run_id, heading) -> str:
    """A section of the run's record, as committed on its branch."""
    with _reading(home) as store:
        run = store.get("runs", run_id)
    return section(git(target, "show", f"{run.branch}:{run_record.name(run)}"), heading)


def end_line(home, run_id) -> str:
    """The line the factory ends the run's output with."""
    with _reading(home) as store:
        return cli.ended(store.get("runs", run_id))
