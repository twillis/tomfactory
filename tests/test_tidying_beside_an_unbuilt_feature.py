"""Glue of features/tidying-beside-an-unbuilt-feature.feature (FR-207), bound one scenario at a time (FR-205): a real
tidy, run by the fake agent through the carrier on a scratch codebase whose one feature is bound by its own glue.
Markers: tests/scenario_requirements.py."""
from pytest_bdd import given, scenario, then, when

from tests.drivers.breaks import BDD, REPORTS_IGNORED, SCENARIOS
from tests.drivers.runs import (PLAN, REVIEW, SOUND, check_said, record_section, run_ended, settings_file, signed_off,
                                steps_run)

FEATURE = "tidying-beside-an-unbuilt-feature.feature"
SETTINGS = settings_file(**SCENARIOS, test_command="python -m pytest -q -p no:cacheprovider" + BDD)
ONE = "Feature: One\n  Scenario: One is one\n    Then one is one\n"
PAIR = ("Feature: Pair\n  Scenario: First of two\n    Then it is first\n"
        "  Scenario: Second of two\n    Then it is too\n")
GLUE = ("from pytest_bdd import scenario, then\n\n\n@scenario('../features/one.feature', 'One is one')\n"
        "def test_one():\n    pass\n\n\n@then('one is one')\ndef _():\n    import ok\n    assert ok.VALUE == 1\n")


def codebase(features):
    """The scratch codebase: ok.py, and glue binding features/one.feature, beside these signed-off features."""
    return {".factory.toml": SETTINGS, ".gitignore": REPORTS_IGNORED,
            "ok.py": "VALUE = 1\n", "tests/test_one.py": GLUE, **signed_off(features)}


def tidy(code):
    """A tidy that rewrites ok.py as `code`."""
    return {"envelope": {"summary": "tidied", "files_changed": ["ok.py"]}, "files": {"ok.py": code}}


@scenario(FEATURE, "A tidy beside a signed-off feature not yet built is accepted")
def test_a_tidy_beside_a_signed_off_feature_not_yet_built_is_accepted():
    pass


@given("a codebase whose main holds a signed-off feature that no test runs yet")
def _unbuilt_beside(ctx):
    ctx["files"] = codebase({"features/one.feature": ONE, "features/pair.feature": PAIR})


@when("a tidy that keeps every other scenario passing runs on it")
def _tidy_keeps(ctx, cycle):
    entries = [{"envelope": PLAN}, tidy("# The value every scenario reads.\nVALUE = 1\n"), SOUND, REVIEW]
    ctx["run"], _, _, ctx["target"] = cycle(entries, files=ctx["files"], run_kind="tidy-code", attempts=1)


@then("the tidy is accepted")
def _accepted(ctx, home):
    ended = run_ended(home, ctx["run"].id)
    assert ended.outcome == "accepted", ended.reason


@then("its record names that feature's scenarios as left for the run that builds them")
def _left_named(ctx, home):
    left = record_section(ctx["target"], home, ctx["run"].id, "## Scenarios left for the run that builds them")
    for title in ("First of two", "Second of two"):
        assert f"- features/pair.feature: {title}" in left, left


@scenario(FEATURE, "A tidy that breaks a scenario which ran before it is still sent back")
def test_a_tidy_that_breaks_a_scenario_which_ran_before_it_is_still_sent_back():
    pass


@given("a codebase whose scenarios all pass on main")
def _all_pass(ctx):
    ctx["files"] = codebase({"features/one.feature": ONE})


@when("a tidy leaves one of those scenarios failing")
def _tidy_breaks(ctx, cycle):
    entries = [{"envelope": PLAN}, tidy("VALUE = 2\n"), tidy("VALUE = 2\n")]     # a second try, to be sent back to
    ctx["run"], ctx["fake"], _, ctx["target"] = cycle(entries, files=ctx["files"], run_kind="tidy-code", attempts=2)


@then("the tidy is sent back naming that scenario")
def _sent_back(ctx, home):
    run_id, broken = ctx["run"].id, "features/one.feature: One is one (did not pass)"
    said = check_said(home, run_id, "test", "tests_pass", 0)
    assert not said.passed, said.note
    assert broken in said.note, said.note
    ran = steps_run(home, run_id)
    assert ran[ran.index("test") + 1] == "tidy_code", ran        # sent back: the tidy runs again after its test
    assert run_ended(home, run_id).outcome != "accepted"
    tidies = [call["prompt"] for call in ctx["fake"].calls if call["persona"].startswith("# Code writer")]
    assert len(tidies) == 2 and broken in tidies[1], tidies      # and the tidy is told which scenario it broke
