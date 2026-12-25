"""Glue of features/choosing-a-run-kind.feature (the operator's b to Q855, 2026-12-24). Marker here and in
tests/scenario_requirements.py's SCENARIOS."""
import pytest
from pytest_bdd import given, scenario, then, when

from factory import operations
from factory.store import open_store
from tests.conftest import planner_says, speaks
from tests.test_dialogue import sprint, start     # noqa: F401 (sprint is a fixture)


@pytest.mark.fr("FR-066")
@scenario("choosing-a-run-kind.feature", "A change request that says it alters no behaviour is asked about first")
def test_a_change_request_that_says_it_alters_no_behaviour_is_asked_about_first():
    pass


@given("a request sent as a change that says it alters no behaviour")
def _no_behaviour_changed(ctx):
    ctx["said"] = [speaks(no_behaviour_change="yes"), planner_says(), speaks(blocking=()), speaks(blocking=())]


@when("planning starts")
def _planning(ctx, home, sprint, fake_notify):
    ctx["run"], _ = start(sprint, ctx["said"], request="Rename greet to welcome; it changes no behaviour")
    ctx["store"] = open_store(home)


@then("before any plan the operator is asked whether it should be a tidy of the code or of the tests")
def _asked(ctx):
    run_id = ctx["run"].id
    assert ctx["store"].query("plans", {"run_id": run_id}) == []        # the planner said aligned: no plan yet
    asked = operations.questions(run_id).questions
    assert [(q.step, q.asked_by) for q in asked] == [("run_kind", "factory")], asked
    for offered in ("a)", "b)", "c)", "tidy of the code", "tidy of the tests"):
        assert offered in asked[0].question, offered
    assert operations.waiting(run_id)["for"] == "answers"
