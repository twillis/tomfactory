import json
import os
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

import pytest

# The requirement each scenario covers (constitution S8): WB-n in specs/workbench/specification.md for the workbench's,
# FR-nnn in specs/*/spec.md for the factory's own. A scenario is the glue of a hand-built feature file, which stays as
# the operator wrote it, so its marker is given here, at collection.
# A scenario of the same name in two feature files covers the same requirement.
SCENARIOS = {
    # a-first-look.feature
    "A factory with no runs yet opens to an empty page that says how to begin": ("WB-32", "WB-17"),
    "A run started after the page opened appears without reloading": ("WB-21",),
    "A waiting run's badge says what it waits for": ("WB-3",),
    "A run not waiting for anyone keeps its state or outcome on its badge": ("WB-3",),
    # a-coordinator-that-ends.feature
    "The conversation says the coordinator ended, and is no longer replying": ("WB-22",),
    "The next message starts the coordinator again, carrying on the same session": ("WB-22",),
    # reading-a-runs-changes.feature
    "The page lists the factory's runs, newest first": ("WB-3",),
    "Choosing a run shows the files it changed as a folder tree": ("WB-4",),
    "Choosing a file shows it before and after the run, side by side": ("WB-5",),
    "An added or deleted file has nothing on one side": ("WB-5",),
    "A run whose branch is gone says so": ("WB-4",),
    "Only the operator's own browser, with the token, is answered": ("WB-2",),
    "The workbench listens on this machine only": ("WB-1",),
    "Reviewing changes nothing": ("WB-7",),
    # reading-a-codebases-runs.feature (its token scenario shares its name, and WB-2, with the one above)
    "The run list still shows only the newest runs": ("WB-3",),
    "A codebase's page lists every run on it, newest first": ("WB-31",),
    "An older run opens like any other": ("WB-4", "WB-5", "WB-24"),
    "A codebase the factory has no run on is not found": ("WB-31",),
    # reading-a-runs-steps.feature
    "The story shows the run's facts": ("WB-25", "WB-26"),
    "The story shows each stage of the run, who did it, how it stands and how many tries it took": ("WB-25", "WB-26"),
    "Every check on a step is shown, whether it passed, and what it said when it failed": ("WB-25", "WB-26"),
    "Choosing a step shows what its agent was asked and what it produced": ("WB-27",),
    "A step the factory ran itself shows its output, and was asked nothing": ("WB-27",),
    "A step the run does not hold is not found": ("WB-27",),
    # reading-a-runs-story.feature
    "Choosing a run shows how it ended, beside what it was asked": ("WB-24", "WB-25", "WB-26"),
    "The plan is shown as it was agreed, and each version before it with how it was settled": ("WB-25", "WB-26"),
    "Each question is shown with its answer, and who answered it": ("WB-25", "WB-26"),
    "Each step is shown in order, with every try, whether it passed, how long it took and what it cost":
        ("WB-25", "WB-26"),
    "A smell found by a step is shown with that step": ("WB-25", "WB-26"),
    "A run still waiting says what it waits for": ("WB-25", "WB-26"),
    "A run the factory does not hold is not found": ("WB-6", "WB-24"),
    # reading-the-codebase.feature
    "The codebases to read are those the factory's runs worked on": ("WB-17",),
    "Choosing a codebase shows its files as a folder tree": ("WB-18",),
    "A file not yet committed is not shown": ("WB-18",),
    "Choosing a file shows its text as last committed": ("WB-19",),
    "A file outside the codebase's last commit is not shown": ("WB-19",),
    "Asking about the file on screen tells the coordinator what the operator is looking at": ("WB-20",),
    "A message sent with nothing on screen names nothing": ("WB-20",),
    "The runs, the codebase and the conversation share one page": ("WB-21",),
    "Reading the codebase changes nothing": ("WB-7",),
    # reading-what-runs-cost.feature
    "Each codebase's runs are shown together, newest first, with what each cost by phase":
        ("WB-28", "WB-29", "WB-30"),
    "A run shows the lines it changed and what each 100 lines of code cost": ("WB-29", "WB-30"),
    "A run shows how many questions the operator answered": ("WB-29", "WB-30"),
    "Each codebase shows its median cost over its recent accepted runs, against the runs before them":
        ("WB-29", "WB-30"),
    # starting-the-workbench.feature
    "The workbench is a command of its own": ("WB-23",),
    "Asked to, the workbench opens its page in the browser": ("WB-23",),
    "Not asked to, it opens nothing": ("WB-23",),
    # talking-to-the-coordinator.feature
    "The first message starts the coordinator, with the factory's own first prompt": ("WB-10", "WB-11", "WB-13"),
    "Later messages go to the same coordinator": ("WB-10",),
    "The reply appears as it is written": ("WB-12", "WB-14", "WB-15"),
    "Each reply shows what it cost": ("WB-12", "WB-15"),
    "One message at a time": ("WB-10", "WB-13"),
    "Opening the page again shows the conversation so far": ("WB-14",),
    "Restarting the workbench carries on the same conversation": ("WB-9",),
    "A step the coordinator was not allowed is shown, not hidden": ("WB-12", "WB-15"),
    "Stopping the workbench stops its coordinator": ("WB-10",),
    "The conversation answers only the operator's own browser, with the token": ("WB-2", "WB-16"),
    # keeping-the-docs-true.feature: two bound by hand with the route (tests/test_untrue_doc_route.py), the other six
    # by the run that built the rest (tests/test_keeping_the_docs_true.py)
    "A doc the change made untrue goes back to the documenter once": ("FR-197",),
    "A doc still untrue after the documenter's second try rejects the run": ("FR-197",),
    "The documenter is asked to make the docs true, not only to log the change": ("FR-198",),
    "A new codebase's documenter may change its README": ("FR-199",),
    "The final review names a doc the change made untrue": ("FR-200",),
    "The docs name nothing the factory does not have": ("FR-201",),
    "A doc that names something the factory does not have is caught": ("FR-201",),
    "A sentence that begins with \"factory\" is not a command": ("FR-201",),
    # arranging-the-page.feature
    "The page opens with its three panes at their normal size": ("WB-33",),
    "Maximising a pane gives it the page, with a way back to each of the others": ("WB-33",),
    "Collapsing a side pane leaves a rail, named for it, that brings it back": ("WB-33",),
    "The centre pane cannot be collapsed": ("WB-33",),
    "The page keeps its arrangement when it is opened again": ("WB-34",),
    # folding-a-codebases-files.feature
    "A codebase's folders open folded, so only its top level is shown at first": ("WB-35",),
    "A folder opens and folds again when the operator chooses it": ("WB-35",),
    # reading-the-coordinators-replies.feature
    "While the coordinator works on a reply, the conversation says so": ("WB-36",),
    "A reply's markdown is shown rendered, with its source a toggle away": ("WB-37",),
    "A reply's markdown cannot run anything in the page": ("WB-37",),
    # a-runs-cost-at-a-glance.feature
    "A run's total cost is among its first facts": ("WB-38",),
    "A run that is still going shows what it has cost so far": ("WB-38",),
    # reopening-the-page.feature
    "Reloading the page keeps it open": ("WB-2",),
    "The address without the token opens the page again in the browser that was given it": ("WB-2",),
    "A browser that was never given the token is still refused": ("WB-2",),
    "What the browser keeps is out of the page's scripts' reach and is accepted only from the workbench's own page":
        ("WB-2",),
    "A workbench started again, with a new token, does not let the old one in": ("WB-2",),
    "Two workbenches open in one browser each keep their own way in": ("WB-2",),
    # breaking-a-guard-scenario.feature
    "The break proposer is asked for a break of a guard scenario": ("FR-185", "FR-194"),
    # trying-breaks-quickly.feature
    "A break runs its own test's file and the operator's scenarios, not the run's other test files": ("FR-185",),
    "A scenario that fails under another test's break still counts as fallen under a break": ("FR-185", "FR-194"),
    "A break whose test cannot be traced to one of the run's test files runs them all, as today": ("FR-185",),
    "Converge sends unbuilt work back to the build though the build had been retried": ("FR-059", "FR-105"),
    "Unbuilt work converge finds a second time is left for the review": ("FR-059",),
    "A guard test that is not one of the operator's scenarios still gets no break": ("FR-185",),
    # a-run-ends-saying-what-it-left.feature
    "The final review's weak Then steps are strengthened even after break-hunting strengthened the tests":
        ("FR-175",),
    "An accepted run whose findings were left for the merge says so": ("FR-018",),
    # the-documenters-work-shown.feature
    "The documenter is told to leave the history out of its searches": ("FR-198",),
    "The documenter's account is shown with its step": ("FR-026",),
    # taking-a-plan-note.feature
    "Notes raised on a plan can each be named": ("FR-130",),
    "The operator agrees to a plan, taking a note, and no planning round is run": ("FR-130",),
    # choosing-a-run-kind.feature
    "A change request that says it alters no behaviour is asked about first": ("FR-066",),
}


def _scenario_of(item) -> str | None:
    """The scenario a collected test is the glue of, by name; None for a test that is not a scenario. pytest-bdd
    gives a scenario's test the docstring "<feature>: <scenario>"."""
    function = getattr(item, "function", None)
    said = getattr(function, "__doc__", None) or ""
    if "_pytest_bdd_example" not in getattr(item, "fixturenames", ()):
        return None
    return next((name for name in SCENARIOS if said.endswith(": " + name)), said)


@pytest.hookimpl(tryfirst=True)         # before the factory's S8 gate (tests/conftest.py) reads the markers
def pytest_collection_modifyitems(config, items):
    """Each scenario's test is given the markers of the requirements its scenario covers; one not in the table is
    refused, so a new scenario is placed before it runs (constitution S8)."""
    unplaced = []
    for item in items:
        name = _scenario_of(item)
        if name is None:
            continue
        if name not in SCENARIOS:
            unplaced.append(name)
            continue
        for requirement in SCENARIOS[name]:
            item.add_marker(pytest.mark.fr(requirement))
    if unplaced:
        raise pytest.UsageError("these scenarios cover no requirement in tests/workbench/conftest.py's SCENARIOS:\n  "
                                + "\n  ".join(sorted(set(unplaced))))


@dataclass
class Repo:  # a small git repository standing in for the codebase run 7 worked on
    path: Path
    branch: str = "factory/7-greet"
    base_commit: str = ""
    before: dict[str, str] = field(default_factory=dict)
    after: dict[str, str] = field(default_factory=dict)

    def git(self, *args: str) -> str:
        command = ["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false"]
        command += ["-C", str(self.path), *args]
        return subprocess.run(command, capture_output=True, text=True, check=True).stdout.strip()

    def commit(self, files: dict[str, str | bytes | None], message: str) -> None:
        for name, content in files.items():
            file = self.path / name
            if content is None:
                file.unlink()
            else:
                file.parent.mkdir(parents=True, exist_ok=True)
                file.write_bytes(content if isinstance(content, bytes) else content.encode())
        self.git("add", "-A")
        self.git("commit", "-q", "-m", message)


@pytest.fixture
def codebase(tmp_path):
    repo = Repo(tmp_path / "codebase")
    repo.path.mkdir()
    repo.git("init", "-q", "-b", "main")
    base = {"app/greet.py": "print('hello')\n", "app/old.py": "print('old')\n", "README.md": "# Greeter\n"}
    repo.commit(base, "base")
    repo.base_commit = repo.git("rev-parse", "HEAD")
    repo.git("checkout", "-q", "-b", repo.branch)
    tip = {"app/greet.py": "print('hello, world')\n", "app/farewell.py": "print('goodbye')\n", "app/old.py": None}
    repo.commit(tip, "run 7")
    repo.git("checkout", "-q", "main")
    repo.commit({"README.md": "# Greeter, moved on\n"}, "main moves on since the run started")
    repo.before = {"app/greet.py": base["app/greet.py"], "app/old.py": base["app/old.py"], "app/farewell.py": ""}
    repo.after = {path: text or "" for path, text in tip.items()}
    return repo


NO_DATABASE = "   Building tomfactory\nfactory: there is no factory database in /tmp/home to read\n"


class FakeFactory:  # the factory's status, show, codebases and costs commands: canned JSON, every call recorded
    """`waiting` is what each run waits for, by id (FR-128); with `no_database`, status and codebases refuse as a
    factory that has never run does (FR-146), after a line of uv's."""

    def __init__(self, runs: list[dict], records: dict[int, dict] | None = None, costs: list[dict] | None = None,
                 waiting: dict[int, dict] | None = None, no_database: bool = False):
        self.runs, self.records, self.costs, self.calls = runs, records or {}, costs or [], []
        self.waiting, self.no_database = waiting or {}, no_database

    def __call__(self, args: list[str]) -> str:
        self.calls.append(list(args))
        if "costs" in args:
            return json.dumps(self.costs)
        if "show" in args:
            return json.dumps(self._show(args, int(args[args.index("show") + 1])))
        if self.no_database:
            raise subprocess.CalledProcessError(1, args, output="", stderr=NO_DATABASE)
        if "codebases" in args:
            newest_first = sorted(self.runs, key=lambda run: run["id"], reverse=True)
            return json.dumps(list(dict.fromkeys(run["target"] for run in newest_first)))
        return json.dumps([{"run": run, "waiting": self.waiting.get(run["id"])} for run in self._status(args)])

    def _show(self, args: list[str], run_id: int) -> dict:
        held = [{"run": run, "waiting": self.waiting.get(run_id)} for run in self.runs if run["id"] == run_id]
        if run_id not in self.records and not held:
            raise subprocess.CalledProcessError(1, args, output="", stderr=f"factory: there is no run {run_id}\n")
        return self.records.get(run_id) or held[0]

    def _status(self, args: list[str]) -> list[dict]:
        """In the order held: those on --target, the newest --limit (default: all with --target, else 10)."""
        runs, limit = self.runs, None if "--target" in args else 10
        if "--target" in args:
            runs = [run for run in runs if run["target"] == args[args.index("--target") + 1]]
        if "--limit" in args:
            limit = int(args[args.index("--limit") + 1])
        kept = sorted((run["id"] for run in runs), reverse=True)[:limit]
        return [run for run in runs if run["id"] in kept]


@pytest.fixture
def factory(codebase):
    return FakeFactory([{"id": 7, "target": str(codebase.path), "branch": codebase.branch, "title": "greet",
                         "base_commit": codebase.base_commit, "state": "done", "outcome": "accepted",
                         "request": "Greet the world.", "created_at": "2026-12-17T09:00:00Z"}])


@pytest.fixture
def clone(tmp_path):  # the factory's clone, holding its coordinator command
    command = tmp_path / "factory" / "orchestrator" / "factory.md"
    command.parent.mkdir(parents=True)
    command.write_text("---\ndescription: coordinator\n---\nCoordinate @TOMFACTORY@ for: $ARGUMENTS\n")
    return tmp_path / "factory"


class FakeClaude:  # reads what tests/fake_claude.py recorded, and sets its canned replies
    def __init__(self, folder: Path):
        self.folder = folder

    def _lines(self, name: str) -> list[dict]:
        file = self.folder / name
        return [json.loads(line) for line in file.read_text().splitlines()] if file.exists() else []

    def starts(self) -> list[dict]:
        return self._lines("starts.jsonl")

    def received(self) -> list[dict]:
        return self._lines("received.jsonl")

    def reply_with(self, *replies: list) -> None:
        (self.folder / "replies.json").write_text(json.dumps(replies))

    def release(self) -> None:  # a reply held at {"fake": "hold"} goes on
        (self.folder / "release").write_text("")


@pytest.fixture
def claude(tmp_path, monkeypatch):  # every test that may start a coordinator gets the fake, never the real claude
    bin_folder, folder = tmp_path / "bin", tmp_path / "claude"
    bin_folder.mkdir()
    folder.mkdir()
    program = bin_folder / "claude"
    program.write_text(f"#!{sys.executable}\n" + (Path(__file__).parent / "fake_claude.py").read_text())
    program.chmod(0o755)
    monkeypatch.setenv("PATH", f"{bin_folder}{os.pathsep}{os.environ['PATH']}")
    monkeypatch.setenv("FAKE_CLAUDE_DIR", str(folder))
    return FakeClaude(folder)


@pytest.fixture
def start(factory, clone, claude, tmp_path):
    apps = []

    def start(token: str):
        from workbench.conversation import Conversation
        from workbench.costs import Costs
        from workbench.factory import Factory
        from workbench.home import Home
        from workbench.reading import Reading
        from workbench.review import Review
        from workbench.story import Stories
        from workbench.web import App

        conversation = Conversation(Factory(clone), Home(tmp_path / "home"), workdir=tmp_path)
        reading = Reading(Factory(clone, run_command=factory))
        stories = Stories(Factory(clone, run_command=factory))
        costs = Costs(Factory(clone, run_command=factory))
        apps.append(App(Review(Factory(clone, run_command=factory)), reading, stories, costs, conversation, token))
        return apps[-1]

    yield start
    for app in apps:
        app.stop()
