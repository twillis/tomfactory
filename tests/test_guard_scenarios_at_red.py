"""Glue of features/guard-scenarios-at-red.feature (FR-176, FR-152), bound one scenario at a time (FR-205). Red runs
against a scratch codebase through the red driver (tests/drivers/red.py). Markers: tests/scenario_requirements.py."""
from pytest_bdd import given, scenario, then, when

from tests.drivers.red import OLD, STRICT, run_red, tests_red_ran

FEATURE = "guard-scenarios-at-red.feature"
COMMITTED = {"tests/test_other.py": OLD}      # beside the driver's own tests/test_old.py
GUARDS = {"tests/test_new.py": "def test_new_already_holds():\n    assert True\n\n\n"
                               "def test_new_also_holds():\n    assert True\n"}


@scenario(FEATURE, "A scenario whose new tests are all guards passes red")
def test_a_scenario_whose_new_tests_are_all_guards_passes_red():
    pass


@given("a run building a scenario whose new tests all pass before the build")
def _all_pass(ctx):
    ctx["written"] = GUARDS


@given("the test writer named each of them as a guard on existing behaviour")
def _each_named(ctx):
    ctx["already_true"] = ["test_new_already_holds", "test_new_also_holds"]


@when("red runs the scenario's tests")
def _red_runs(ctx, tmp_path):
    ctx["result"] = run_red(tmp_path, ctx["written"], COMMITTED, settings=STRICT, already_true=ctx["already_true"])


@then("red passes without running the whole suite")
def _passes_alone(ctx, tmp_path):
    assert ctx["result"].passed, ctx["result"].note
    assert tests_red_ran(tmp_path) == {"test_new_already_holds", "test_new_also_holds"}
