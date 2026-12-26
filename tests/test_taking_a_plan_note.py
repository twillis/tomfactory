"""Glue of features/taking-a-plan-note.feature (2026-12-24). Markers here and in tests/scenario_requirements.py's
SCENARIOS."""
import pytest
from pytest_bdd import given, scenario, then, when

from tests.drivers.dialogue import BUILD_TO_THE_END, NOT_TAKEN, NOTES, TAKEN, noted, sprint  # noqa: F401 (a fixture)
from tests.drivers.runs import (agree, agreed_choices, approve, plan_decisions, plan_recorded, plan_text, run_ended,
                                run_standing, steps_recorded, waiting_for)

FEATURE = "taking-a-plan-note.feature"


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
    ctx["run"], ctx["fake"] = noted(sprint, after=BUILD_TO_THE_END)


@when("the operator reads the plan")
def _reads(ctx):
    ctx["text"] = plan_text(ctx["run"].id)


@then("each note has a number to name it by")
def _numbered(ctx):
    for number, (who, note) in enumerate(zip(("the architect", "the plan check", "the plan check"), NOTES), 1):
        assert f"Note {number}, {who}: {note}" in ctx["text"], ctx["text"]


@when("the operator agrees to it, taking one note by its number")
def _agrees_taking(ctx, home):
    ctx["steps"] = steps_recorded(home, ctx["run"].id)
    agree(ctx["run"].id, take=[2])
    ctx["agreed"] = run_standing(home, ctx["run"].id)[0]


@then("the plan is agreed without another round of planning")
def _agreed(ctx, home):
    run_id = ctx["run"].id
    assert plan_decisions(home, run_id) == [(1, "superseded"), (2, "agreed")]
    taken, not_taken = taken_and_not(plan_recorded(home, run_id, 2))
    assert f"Note 2, the plan check: {NOTES[1]}" in taken and NOTES[0] not in taken and NOTES[2] not in taken
    assert f"Note 1, the architect: {NOTES[0]}" in not_taken and f"Note 3, the plan check: {NOTES[2]}" in not_taken
    assert agreed_choices(home, run_id)[-1] == {"version": 2, "took": [2]}
    assert steps_recorded(home, run_id) == ctx["steps"]       # no round ran
    assert (ctx["agreed"], waiting_for(run_id)) == ("awaiting_approval", "approval")


@then("the test writer and the builder are given that note as part of the plan")
def _given_it(ctx, home):
    approve(ctx["run"].id)
    assert run_ended(home, ctx["run"].id).outcome == "accepted"
    for task in ("# Task: write the tests", "# Task: build the change"):
        prompt = next(call["prompt"] for call in ctx["fake"].calls if call["prompt"].startswith(task))
        assert NOTES[1] in taken_and_not(prompt)[0], task       # its place: the note is in the plan either way
        assert "sent back" not in prompt.lower(), task
