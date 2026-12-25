"""Breaking a guard scenario (FR-185 as amended, FR-194): the break proposer is asked for one break of each of the
operator's scenarios, even one the test writer named in `already_true`, while the run's own guard tests still get
none. Each test carries its markers here as well as in tests/scenario_requirements.py's SCENARIOS: run alone, as the red
run runs this file, the workbench's conftest is not loaded, and the S8 gate would refuse an unmarked test."""
import pytest
from pytest_bdd import given, scenario, then, when

from tests.conftest import WRITE_TESTS, script, told

FEATURE = "breaking-a-guard-scenario.feature"
PROPOSING = "# Task: break what each new test claims"
GUARDS_A_SCENARIO = "guards the operator's scenario features/greeting.feature: An empty name is still greeted"


@pytest.mark.fr("FR-185")
@pytest.mark.fr("FR-194")
@scenario(FEATURE, "The break proposer is asked for a break of a guard scenario")
def test_the_break_proposer_is_asked_for_a_break_of_a_guard_scenario():
    pass


@pytest.mark.fr("FR-185")
@scenario(FEATURE, "A guard test that is not one of the operator's scenarios still gets no break")
def test_a_guard_test_that_is_not_one_of_the_operators_scenarios_still_gets_no_break():
    pass


@pytest.fixture
def ctx():
    return {}


def naming(test, why):
    """The happy test writer's reply, its envelope naming one test in `already_true`."""
    return {**WRITE_TESTS, "envelope": {**WRITE_TESTS["envelope"], "already_true": [{"test": test, "why": why}]}}


@given("a run whose test writer named one of the operator's scenarios in already_true")
def _names_a_scenario(ctx):
    """The case the scenario describes. It does not change what the proposer's prompt holds: `already_true` is not
    one of the proposer's inputs, so the prompt asks the same of every run."""
    ctx["write_tests"] = naming("test_empty_name_still_greets", GUARDS_A_SCENARIO)


@given("a run whose test writer named a test of its own, not one of the operator's scenarios, in already_true")
def _names_its_own(ctx):
    """The case the scenario describes. It does not change what the proposer's prompt holds: `already_true` is not
    one of the proposer's inputs, so the prompt asks the same of every run."""
    ctx["write_tests"] = naming("test_greets", "a guard of the run's own")


@when("the break proposer is asked for its breaks")
def _asked(ctx, cycle):
    _, fake, _, _ = cycle(script(write_tests=ctx["write_tests"]))
    ctx["told"] = told(fake, PROPOSING)


@then("it is asked to give that scenario a break that bypasses, in the run's code, the behaviour it guards")
def _a_break_that_bypasses(ctx):
    for phrase in ("one break for each of the operator's scenarios", "even when it is named in `already_true`",
                   "bypass, in a file the run changed, the behaviour the scenario guards"):
        assert phrase in ctx["told"], phrase


@then("it is still told to give that test no break")
def _no_break(ctx):
    assert "**No break** for a test the test writer named in `already_true`" in ctx["told"]
