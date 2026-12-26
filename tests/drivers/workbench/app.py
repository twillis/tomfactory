"""The workbench's app built in process, over a fake factory and a fake claude. The `factory` fixture needs `codebase`
from tests/drivers/workbench/codebase.py."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

NO_DATABASE = "   Building tomfactory\nfactory: there is no factory database in /tmp/home to read\n"
UV_SAYS = "warning: `VIRTUAL_ENV=/elsewhere` does not match the project environment path `.venv`\nBuilt factory\n"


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


def summary_on_step_page(record, run_id, step_id) -> str:
    """The account the workbench's step page shows for the step, from `factory show --json` output (`record`)."""
    from workbench.factory import Factory
    details = Factory(Path("."), run_command=lambda args: record).step_details(run_id)
    return next(detail for detail in details if detail.step.id == step_id).produced["summary"]


def entries_held(app) -> int:
    """How many entries the App's conversation holds, read in process, so a step can tell that a refused request added
    none."""
    return len(app.conversation.state()["entries"])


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


class FakeClaude:  # reads what tests/drivers/workbench/fake_claude.py recorded, and sets its canned replies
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
