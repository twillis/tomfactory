"""A break runs only the tests that judge it, and converge's send-back is its own (FR-185, FR-059): the glue of
scenarios 1, 2, 3 and 5 of features/trying-breaks-quickly.feature, made on main before run 270's approval (the
operator's "Do both" to Q788), so the baseline runs them and the run binds scenario 4 alone. Each test carries its
markers here as well as in tests/scenario_requirements.py's SCENARIOS, as tests/test_breaking_a_guard_scenario.py does.

Scenarios 1 to 3 run the break check over a real checkout and a real pytest (tests/drivers/breaks.py), with the red
command watched to see which test files each break ran. Scenario 5 writes step records to a store and asks the engine
what follows converge, with the inputs the carrier reads from them (tests/drivers/routes.py)."""
import pytest
from pytest_bdd import given, scenario, then, when

from tests.drivers.breaks import B, C, GLUE, SCENARIO, a_break, tried  # noqa: F401 (a fixture)
from tests.drivers.routes import REWORK, Next, new_run, recorded, store, unbuilt_recorded, what_follows  # noqa: F401

FEATURE = "trying-breaks-quickly.feature"


@pytest.mark.fr("FR-185")
@scenario(FEATURE, "A break runs its own test's file and the operator's scenarios, not the run's other test files")
def test_a_break_runs_its_own_tests_file_and_the_operators_scenarios():
    pass


@pytest.mark.fr("FR-185")
@pytest.mark.fr("FR-194")
@scenario(FEATURE, "A scenario that fails under another test's break still counts as fallen under a break")
def test_a_scenario_that_fails_under_another_tests_break_still_counts():
    pass


@pytest.mark.fr("FR-185")
@scenario(FEATURE, "A break whose test cannot be traced to one of the run's test files runs them all, as today")
def test_a_break_whose_test_cannot_be_traced_runs_them_all():
    pass


@pytest.mark.fr("FR-059")
@scenario(FEATURE, "Unbuilt work converge finds a second time is left for the review")
def test_unbuilt_work_found_a_second_time_is_left_for_the_review():
    pass


# --- scenarios 1 to 3: which test files a break runs

@given("a run that changed three test files: one binding the operator's scenarios, and two others")
def _three_files(ctx):
    ctx["files"] = (B, C, GLUE)


@given("a break proposed for a test in one of the two others")
def _a_break_in_b(ctx):
    ctx["breaks"] = [a_break(test="tests.test_b::test_y")]


@given("a run whose bound scenario fails only under a break proposed for a test in another file")
def _fails_only_under_bs_break(ctx):
    ctx["breaks"] = [a_break(test="tests.test_c::test_z", find="x * 3", replace="x * 4"),
                     a_break(test="tests.test_b::test_y")]


@given("a break proposed for a test the factory cannot trace to one of the run's test files")
def _a_bare_name(ctx):
    ctx["breaks"] = [a_break(test="test_y")]


@when("the break is tried")
@when("the breaks are tried")
def _try(ctx, tried):
    ctx["tried"] = tried(ctx["breaks"])


@then("the tests run under it are that test's file and the file binding the operator's scenarios, not the third")
def _its_file_and_the_glue(ctx):
    assert ctx["tried"].ran == [[B, GLUE]], ctx["tried"].ran


@then("the scenario is counted as having failed under a break")
def _counted(ctx):
    assert ctx["tried"].ran == [[C, GLUE], [B, GLUE]], ctx["tried"].ran
    assert ctx["tried"].scenarios == [SCENARIO], ctx["tried"].note
    assert ctx["tried"].scenarios_caught()


@then("every test file of the run runs under it")
def _all_of_them(ctx):
    assert ctx["tried"].ran == [[B, C, GLUE]], ctx["tried"].ran


# --- scenario 5: converge's send-back, counted on its own

@given("a run converge has already sent back to the build once")
def _sent_back_once(ctx, store):
    ctx["run_id"] = run_id = new_run(store)
    recorded(store, run_id, "build")
    recorded(store, run_id, "converge", REWORK, failure="check")
    recorded(store, run_id, "build")


@when("converge finds work unbuilt again")
def _found_again(ctx, store):
    recorded(store, ctx["run_id"], "converge", REWORK, failure="check")
    ctx["then"] = what_follows(store, ctx["run_id"], "converge", verdict="rework")


@then("the run goes on to the retro with the finding recorded, and the build does not run again")
def _left_for_the_review(ctx, store):
    assert ctx["then"] == Next("retro", left="converge"), ctx["then"]
    assert unbuilt_recorded(store, ctx["run_id"]) == REWORK["unbuilt"]
