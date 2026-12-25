"""Driving the factory in process with the scripted fake agent, and the factory's operations and records as the
orchestrator calls them (FR-206).

FakeAgent, script, to_the_end, told, REVIEW, speaks, planner_says, aligned_round, blob_of, commit_files and git are
defined in tests/conftest.py and tests/fake_agent.py and offered here as this driver's interface; the run-driving move
makes this their home.

QUESTION, LEAD_KNOWS and LEAD_UNSURE are a step's question and the lead's two answers."""
import pytest

from factory import cli, config, operations, records
from factory.store import open_store
from factory.workspace import Workspace
from tests.conftest import drive_with

# The scripted-run names, brought in from their two modules: this driver's interface until the run-driving move
# makes this module their home.
from tests.conftest import (REVIEW, aligned_round, blob_of, commit_files, git, planner_says, script,  # noqa: F401
                            speaks, to_the_end, told)  # noqa: F401
from tests.fake_agent import FakeAgent

QUESTION = {"envelope": {"question": "Should the greeting end with an exclamation mark?"}}
LEAD_KNOWS = {"envelope": {"answer": "No. The plan says to return exactly 'hello'.", "confident": "yes"}}
LEAD_UNSURE = {"envelope": {"answer": "The documents do not say.", "confident": "no"}}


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


def questions_asked(run_id):
    """The questions waiting, as `factory questions` gives them."""
    return operations.questions(run_id).questions


def waiting_for(run_id):
    """What the run waits for, as `factory status` says."""
    return operations.waiting(run_id)["for"]


def steps_shown(run_id):
    """The run's steps, as `factory show` gives them."""
    return operations.show(run_id).steps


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


def default_settings():
    """A codebase's settings where its .factory.toml chooses nothing."""
    return config.TargetConfig()


def settings_file(**chosen):
    """The text of a .factory.toml with these settings chosen."""
    return config.factory_toml(**chosen)


def settings_at_head(target):
    """The codebase's settings as its head commit holds them."""
    return config.read_target_config(target, git(target, "rev-parse", "HEAD"))


def checkout_head(home, run_id):
    """The commit the run's checkout is at, the checkout being where the factory at `home` recorded it."""
    return Workspace.of(open_store(home).get("runs", run_id)).head()


# ---- what a run recorded: named values, never the store's rows ----

def runs_recorded(home) -> int:
    """How many runs the factory at `home` recorded."""
    return len(open_store(home).query("runs"))


def run_standing(home, run_id) -> tuple[str, str]:
    """Where the run stands as the factory at `home` recorded it: its state and the base commit it is on."""
    run = open_store(home).get("runs", run_id)
    return run.state, run.base_commit


def plan_decisions(home, run_id) -> list[tuple[int, str]]:
    """Each plan recorded for the run, oldest first, as its version and what the operator decided of it."""
    return [(plan.version, plan.decision) for plan in open_store(home).query("plans", {"run_id": run_id})]


def plan_recorded(home, run_id, version) -> str:
    """The text of this version of the run's plan, as recorded."""
    [plan] = open_store(home).query("plans", {"run_id": run_id, "version": version})
    return plan.text


def current_decision(home, run_id) -> str:
    """What the operator decided of the run's current plan."""
    return records.current_plan(open_store(home), run_id).decision


def steps_recorded(home, run_id) -> int:
    """How many steps the factory at `home` recorded for the run."""
    return len(open_store(home).query("steps", {"run_id": run_id}))


def agreed_choices(home, run_id):
    """What each agreement to the run's plan chose (its version and the notes it took), oldest first."""
    return [event.payload for event in open_store(home).query("events", {"run_id": run_id, "kind": "agreed"})]
