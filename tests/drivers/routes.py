"""A run's steps written to the record by hand, and where the engine sends the run next from them, with the inputs the
carrier reads (FR-059, FR-105, FR-175)."""
import itertools
from dataclasses import dataclass

import pytest

from factory import carrier, engine, inputs, records, workflows
from factory.engine import CheckResult, End, Run, StepResult
from factory.store import open_store

REWORK = {"verdict": "rework", "unbuilt": ["the form section's filter is not read the new way"]}


@pytest.fixture
def store(home, monkeypatch):
    """The factory's store, with a clock that moves on a millisecond at each record, so no two start together."""
    ticks = itertools.count()
    monkeypatch.setattr(records, "now", lambda: f"2026-12-21T10:00:00.{next(ticks):03d}Z")
    return open_store(home)


def new_run(store) -> int:
    """A run on the record, asked to build it; its id."""
    return records.new_run(store, request="Build it", target="/tmp/target", base_commit="abc123").id


def recorded(store, run_id, name, produced=None, failure=None, note="unbuilt work"):
    """One finished step on the run's record, as the driver leaves it."""
    step = records.start_step(store, run_id, name, "agent", "", "asked")
    checks_said = [{"name": "verdict", "passed": failure is None, "note": note}]
    return records.finish_step(store, step.id, produced or {}, checks_said, failure is None, failure)


@dataclass(frozen=True)
class Next:
    """Where the engine sends a run after a step: the step it runs next (and the step whose findings it leaves for the
    merge), or the outcome it ends on."""
    step: str | None = None
    left: str | None = None
    ends: str | None = None


def what_follows(store, run_id, step, verdict=None, check="verdict", note="unbuilt work") -> Next:
    """Where the engine sends the run after `step` failed its check `check`, saying `note` (and `verdict`)."""
    result = StepResult(False, "check", CheckResult(False, note, name=check), verdict=verdict)
    step, run = engine.get(step, workflows.SPRINT_STEPS), store.get("runs", run_id)
    carried = carrier.Carried(store, run_id, workflows.SPRINT_STEPS, *([None] * 5))
    decision = engine.next_step(step, result, **carrier._engine_inputs(carried, run, step))
    assert isinstance(decision, (Run, End)), decision
    return Next(decision.step, decision.left) if isinstance(decision, Run) else Next(ends=decision.outcome)


def told_of_failure(store, run_id) -> str:
    """What the next step is told of the failure it is sent back for."""
    return inputs.INPUTS["failure"](inputs.Sources(store, store.get("runs", run_id), None, None, None))


def unbuilt_recorded(store, run_id) -> list[str]:
    """The unbuilt work the run's latest converge step recorded."""
    return store.query("steps", {"run_id": run_id, "name": "converge"})[-1].produced["unbuilt"]
