"""LangGraph carries a run; the factory keeps its rules and its records (FR-178).

Outcomes are read from the records (the steps rows, the run's state and outcome) and the fake agent's calls, never
from LangGraph's own state: the checkpoint is a cache, and the records are the one source of truth.
"""
import sqlite3
from contextlib import closing

import pytest
from langgraph.checkpoint.sqlite import SqliteSaver

from factory import driver, engine, operations, records, workflows
from factory.agent import AgentResult
from factory.store import open_store
from tests.conftest import (BUILD, PLAN, WRONG, aligned_round, commit_files, drive_with, names, script,
                            sprint_settings, to_the_end)
from tests.drivers.dialogue import BUILD_TO_THE_END
from tests.drivers.runs import LEAD_KNOWS, QUESTION
from tests.fake_agent import FakeAgent
from tests.test_dialogue import STILL
from tests.test_questions import MEASURE

CHECKPOINT_FILES = ("checkpoints.db", "checkpoints.db-wal", "checkpoints.db-shm")
UNREADABLE = {"another version's format": "update checkpoints set type = 'from-a-newer-langgraph'",
              "damaged": "update checkpoints set checkpoint = x'00ff00ff'"}


# ---- where a driver enters: from the records alone ----

def recorded(store, state, step, question):
    """A run on record in `state` at `step`, with `question` (asked at, round, measure) open, if one is given."""
    queued = state == "queued"
    run = records.new_run(store, "Add a greeting", "/nowhere", "0" * 40, current_step=step, queued=queued)
    if state in ("working", "awaiting_approval"):
        records.set_state(store, run.id, state, current_step=step)
    if question:
        asked_at, round_, measure = question
        records.ask(store, run.id, asked_at, "test_writer", "Tabs or spaces?", round=round_, measure=measure)
    if state == "ended":
        records.end(store, run.id, "needs-me", "interrupted")
    return store.get("runs", run.id)


@pytest.mark.fr("FR-178")
@pytest.mark.parametrize("state, step, question, enters", [
    ("ended", "build", None, None),
    ("planning", "dialogue_analyst", None, "dialogue_analyst"),
    ("working", "build", None, "build"),
    ("working", "write_tests", ("write_tests", None, False), "answer_question"),
    ("working", "write_tests", ("write_tests", None, True), "write_tests"),
    ("planning", "dialogue_planner", ("dialogue_planner", 1, False), "dialogue_planner"),
    ("working", "test", ("build", None, False), "test"),
    ("awaiting_approval", "dialogue_check", None, RuntimeError),
    ("queued", None, None, RuntimeError),
    ("working", "plan", None, RuntimeError),
], ids=["ended: not carried", "planning at the first step", "working at a later step",
        "its own question open: the lead", "a measurement open: the step again", "a dialogue's question: the step",
        "a question asked at another step: the step", "awaiting approval: refused", "queued: refused",
        "a step the workflow lacks: refused"])
def test_a_driver_enters_where_the_records_alone_say(home, state, step, question, enters):
    from factory import carrier

    store = open_store(home)
    run = recorded(store, state, step, question)
    if enters is not RuntimeError:
        assert carrier._next_node(store, run, workflows.SPRINT_STEPS) == enters
        return
    with pytest.raises(RuntimeError) as refused:        # a driver handed such a run is a factory bug: loudly
        carrier._next_node(store, run, workflows.SPRINT_STEPS)
    assert state in str(refused.value) and (step is None or step in str(refused.value))


# ---- a wait, and a checkpoint kept or lost ----

@pytest.mark.fr("FR-178")
@pytest.mark.parametrize("checkpoint", ["kept", "deleted", "another version's format", "damaged"])
def test_a_wait_never_runs_paid_work_again_with_its_checkpoint_kept_or_lost(home, target, fake_notify, checkpoint):
    fake = drive_with(FakeAgent(script()))
    run = operations.request("Add a greeting", target)
    assert run.state == "awaiting_approval"
    assert (home / "checkpoints.db").is_file(), "the checkpoint is a cache in a file of its own, beside factory.db"
    if checkpoint == "deleted":         # how the operator drops the cache, while no driver runs
        for name in CHECKPOINT_FILES:
            (home / name).unlink(missing_ok=True)
    if checkpoint in UNREADABLE:        # what a LangGraph upgrade could leave: a checkpoint this one cannot read
        with sqlite3.connect(home / "checkpoints.db") as cache:
            cache.execute(UNREADABLE[checkpoint])
    store = open_store(home)
    before, called = names(store, run), len(fake.calls)

    run = operations.approve(run.id)
    after = names(store, run)
    assert after[:len(before)] == before
    assert after[len(before)] == "baseline"             # where engine.after_wait sends an approval
    assert "plan" not in after[len(before):]
    assert len(fake.calls) - called == 6, "only the agent steps after the wait are paid for"
    assert run.outcome == "accepted", run.reason


def carried_to_its_end(target):
    run, _ = to_the_end(target, FakeAgent(script()))
    assert run.outcome == "accepted", run.reason
    return run, run.base_commit


def approved_after_main_moved(target):
    """A dialogue's plan agreed, then approved after main moved: restarted on the new head, re-checked, built."""
    commit_files(target, sprint_settings())
    drive_with(FakeAgent([*aligned_round(), STILL, *BUILD_TO_THE_END]))
    run = operations.agree(operations.request("Add a greeting", target).id)
    commit_files(target, {"NOTES.md": "merged meanwhile\n"})
    assert operations.approve(run.id).base_commit != run.base_commit
    return run, run.base_commit     # the thread at the base it was restarted from


def waiting_for_the_operator(target):
    drive_with(FakeAgent(script()))
    run = operations.request("Add a greeting", target)
    assert run.state == "awaiting_approval"
    return run, run.base_commit


@pytest.mark.fr("FR-178")
@pytest.mark.parametrize("setup, kept", [
    (carried_to_its_end, False),            # its graph reached END: the thread is needed no more
    (approved_after_main_moved, False),     # a base left behind is deleted when the run is next carried
    (waiting_for_the_operator, True),       # a live run keeps its thread
], ids=["carried to its end", "approved after main moved", "waiting for the operator"])
def test_a_checkpoint_thread_is_kept_only_while_its_run_may_go_on_from_it(home, target, fake_notify, setup, kept):
    run, base = setup(target)
    with closing(open_store(home).files.checkpoints()) as connection:
        found = SqliteSaver(connection).get_tuple({"configurable": {"thread_id": f"{run.id}@{base}"}})
    assert (found is not None) == kept


# ---- the records win over a checkpoint that lags them ----

class Died(BaseException):
    """A driver process dying between a record write and its checkpoint. Nothing in the factory catches it."""


def dies_moving_to_build(real):
    def move(gw, run_id, **fields):
        moved = real(gw, run_id, **fields)
        if fields.get("current_step") == "build":       # the move is on record; the checkpoint never hears of it
            raise Died()
        return moved
    return move


def dies_entering_the_lead(real):
    """Dies the moment the step's own question is read back, as the lead's node begins: before the lead's steps
    row is opened, so no record is written by the lead."""
    def pending_question(gw, run_id):
        asked = real(gw, run_id)
        if asked is not None and asked.step == "write_tests":
            raise Died()
        return asked
    return pending_question


def dies_on_the_next_wait(real):
    def await_operator(gw, run_id):
        raise Died()
    return await_operator


ASKS = [{"envelope": PLAN}, QUESTION, LEAD_KNOWS, *script()[1:]]
MEASURES = [{"envelope": PLAN}, MEASURE, *script()[1:]]


@pytest.mark.fr("FR-178")
@pytest.mark.parametrize("patched, dies, entries, first, step, rows", [
    ("move", dies_moving_to_build, script(), "build", "red", 1),
    ("pending_question", dies_entering_the_lead, ASKS, "answer_question", "write_tests", 2),
    # Today's driver also runs the step that asked again here; what this case pins is _next_node's rule that a
    # measurement, recorded with its measure flag, never sends a resumed run to the lead (FR-100).
    ("await_operator", dies_on_the_next_wait, MEASURES, "write_tests", "write_tests", 2),
], ids=["after the move", "entering the lead", "after a measurement is asked"])
def test_the_records_win_over_a_checkpoint_that_lags_them(home, target, fake_notify, monkeypatch,
                                                          patched, dies, entries, first, step, rows):
    drive_with(FakeAgent(entries))
    run = operations.request("Add a greeting", target)
    real = getattr(records, patched)
    monkeypatch.setattr(records, patched, dies(real))
    with pytest.raises(Died):
        operations.approve(run.id)
    monkeypatch.setattr(records, patched, real)         # the process is gone; what it wrote stays
    store = open_store(home)
    died = names(store, run)
    driver.end_run(store, run.id, "needs-me", "interrupted")        # as reconcile ends a run whose driver died

    run = operations.resume(run.id)
    taken = names(store, run)
    assert taken[len(died)] == first
    assert taken.count(step) == rows
    assert ("answer_question" in taken) == (first == "answer_question")
    assert run.outcome == "accepted", run.reason


# ---- a long run, and a factory error inside a node ----

@pytest.mark.fr("FR-178")
def test_a_run_longer_than_langgraphs_default_limit_of_25_nodes_is_carried_to_its_end(cycle):
    wrong = dict(BUILD, files={"hello.py": WRONG})
    run, _, store, _ = cycle(script(build=[wrong] * 12 + [BUILD]), attempts=20)    # 34 nodes after the approval
    assert run.outcome == "accepted", run.reason
    assert names(store, run).count("build") == 13


@pytest.mark.fr("FR-178")
def test_a_factory_error_inside_a_node_ends_the_run_needing_the_operator_and_is_raised_again(
        home, target, fake_notify, monkeypatch):
    problem = ValueError("no edge leads from here")

    def broken(*args, **kwargs):
        raise problem

    monkeypatch.setattr(engine, "next_step", broken)
    drive_with(FakeAgent(script()))
    with pytest.raises(ValueError) as raised:
        operations.request("Add a greeting", target)
    assert raised.value is problem, "the node's own exception, not one LangGraph wrapped it in"

    store = open_store(home)
    run = store.query("runs", order="-id", limit=1)[0]
    assert (run.state, run.outcome) == ("ended", "needs-me")
    assert run.reason == "the factory itself failed: ValueError: no edge leads from here"
    errors = [event.summary for event in store.query("events", {"run_id": run.id, "kind": "error"})]
    assert "ValueError: no edge leads from here" in errors


# ---- what a run's end and a step's end say (2026-12-24) ----

@pytest.mark.fr("FR-018")
def test_a_run_that_left_no_findings_ends_accepted_as_clean(cycle):
    run, _, store, _ = cycle(script())
    assert (run.outcome, run.reason) == ("accepted", engine.ACCEPTED_CLEAN)
    assert store.query("events", {"run_id": run.id, "kind": "left"}) == []


ACCOUNT = "Updated the manual's outcome list."


def replied(envelope):
    return AgentResult(ok=True, text="", envelope=envelope, timed_out=False, denials=[], duration_seconds=0.1,
                       tokens=None, cost_estimate=None, error=None)


@pytest.mark.fr("FR-026")
@pytest.mark.parametrize("reply, passed, account", [
    (replied({"summary": ACCOUNT}), True, ACCOUNT),
    (replied({"summary": ACCOUNT}), False, None),
    (replied({"files_changed": []}), True, None),
    (replied({"summary": "  "}), True, None),
    (replied(None), True, None),
    (None, True, None),
], ids=["a passed step's summary", "a failed step", "no summary", "an empty summary", "no envelope", "a code step"])
def test_a_passed_steps_end_carries_its_account_and_no_other_does(home, reply, passed, account):
    store = open_store(home)
    run = records.new_run(store, "Add a greeting", "/nowhere", "0" * 40)
    doing = driver.Doing(store, run, engine.get("document", workflows.STEPS), None, None, 60)
    with driver.recorded(doing, "", "0" * 40, {}):
        doing.went(reply, [], engine.StepResult(passed, None if passed else "check"))
    [ended] = store.query("events", {"run_id": run.id, "kind": "step_end"})
    assert ended.payload.get("account") == account
