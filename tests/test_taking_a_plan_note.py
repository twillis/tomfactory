"""Glue of features/taking-a-plan-note.feature (2026-12-24). Markers here and in tests/scenario_requirements.py's
SCENARIOS."""
import pytest
from pytest_bdd import given, scenario, then, when

from factory import operations
from factory.store import open_store
from tests.conftest import planner_says, speaks
from tests.test_dialogue import BUILD_TO_THE_END, sprint, start     # noqa: F401 (sprint is a fixture)

FEATURE = "taking-a-plan-note.feature"
NOTES = ("keep the greeting in one constant", "name the test for the empty case", "say why hello is lower case")
TAKEN, NOT_TAKEN = "Notes taken into the plan, when it was agreed", "Notes raised on this plan, not taken into it"


def noted(sprint, notes=NOTES, after=()):
    """A plan proposed aligned with the architect's first note and the plan check's others beside it."""
    return start(sprint, [speaks(), planner_says(), speaks(blocking=(), notes=list(notes[:1])),
                          speaks(blocking=(), notes=list(notes[1:])), *after])


def taken_and_not(text) -> list[str]:
    assert TAKEN in text and NOT_TAKEN in text, text
    return text.split(TAKEN, 1)[1].split(NOT_TAKEN, 1)


@pytest.mark.fr("FR-130")
@scenario(FEATURE, "Notes raised on a plan can each be named")
def test_notes_raised_on_a_plan_can_each_be_named():
    pass


@pytest.mark.fr("FR-130")
@scenario(FEATURE, "The operator agrees to a plan, taking a note, and no planning round is run")
def test_the_operator_agrees_taking_a_note_and_no_planning_round_is_run():
    pass


@given("a plan with notes raised and not taken")
def _noted(ctx, home, sprint, fake_notify):
    (ctx["run"], ctx["fake"]), ctx["store"] = noted(sprint, after=BUILD_TO_THE_END), open_store(home)


@when("the operator reads the plan")
def _reads(ctx):
    ctx["text"] = operations.plan(ctx["run"].id).text


@then("each note has a number to name it by")
def _numbered(ctx):
    for number, (who, note) in enumerate(zip(("the architect", "the plan check", "the plan check"), NOTES), 1):
        assert f"Note {number}, {who}: {note}" in ctx["text"], ctx["text"]


@when("the operator agrees to it, taking one note by its number")
def _agrees_taking(ctx):
    ctx["steps"] = len(ctx["store"].query("steps", {"run_id": ctx["run"].id}))
    ctx["agreed"] = operations.agree(ctx["run"].id, take=[2])


@then("the plan is agreed without another round of planning")
def _agreed(ctx):
    store, run_id = ctx["store"], ctx["run"].id
    plans = store.query("plans", {"run_id": run_id})
    assert [(plan.version, plan.decision) for plan in plans] == [(1, "superseded"), (2, "agreed")]
    taken, not_taken = taken_and_not(plans[1].text)
    assert f"Note 2, the plan check: {NOTES[1]}" in taken and NOTES[0] not in taken and NOTES[2] not in taken
    assert f"Note 1, the architect: {NOTES[0]}" in not_taken and f"Note 3, the plan check: {NOTES[2]}" in not_taken
    assert store.query("events", {"run_id": run_id, "kind": "agreed"})[-1].payload == {"version": 2, "took": [2]}
    assert len(store.query("steps", {"run_id": run_id})) == ctx["steps"]       # no round ran
    assert (ctx["agreed"].state, operations.waiting(run_id)["for"]) == ("awaiting_approval", "approval")


@then("the test writer and the builder are given that note as part of the plan")
def _given_it(ctx):
    assert operations.approve(ctx["run"].id).outcome == "accepted"
    for task in ("# Task: write the tests", "# Task: build the change"):
        prompt = next(call["prompt"] for call in ctx["fake"].calls if call["prompt"].startswith(task))
        assert NOTES[1] in taken_and_not(prompt)[0], task       # its place: the note is in the plan either way
        assert "sent back" not in prompt.lower(), task
