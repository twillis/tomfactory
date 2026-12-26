"""Glue of features/a-run-ends-saying-what-it-left.feature (2026-12-24); scenario 1, built by hand at a2ed6e0, is a
guard. Markers here and in tests/scenario_requirements.py's SCENARIOS."""
import pytest
from pytest_bdd import given, scenario, then, when

from tests.drivers.dialogue import RETRO
from tests.drivers.routes import Next, new_run, recorded, store, told_of_failure, what_follows  # noqa: F401
from tests.drivers.runs import (ARCHITECT, BREAKS, BUILD, DOCUMENT, SOUND, STRENGTHENED, WRITE_TESTS, aligned_round,
                                commit_files, end_line, left_for_the_merge, run_ended, sprint_settings)

FEATURE = "a-run-ends-saying-what-it-left.feature"
FOUND = "the Then step 'the greeting is shown' asserts nothing about the greeting"
WEAK = {"envelope": {"verdict": "weak_then", "unbuilt": [], "details": [FOUND], "requirement_changes": [],
                     "reasons": [FOUND], "ideals_broken": []}}


@pytest.mark.fr("FR-175")
@scenario(FEATURE,
          "The final review's weak Then steps are strengthened even after break-hunting strengthened the tests")
def test_the_final_reviews_weak_then_steps_are_strengthened_even_after_break_hunting():
    pass


@pytest.mark.fr("FR-018")
@scenario(FEATURE, "An accepted run whose findings were left for the merge says so")
def test_an_accepted_run_whose_findings_were_left_for_the_merge_says_so():
    pass


@given("a run whose break-hunting has already sent the tests back to be strengthened once")
def _strengthened_once(ctx, store):
    ctx["run_id"] = run_id = new_run(store)
    recorded(store, run_id, "check_survivors", failure="check")
    recorded(store, run_id, "strengthen_tests")


@when("the final review finds a Then step that checks less than its sentence says")
def _weak_then(ctx, store):
    recorded(store, ctx["run_id"], "converge", WEAK["envelope"], failure="check", note=FOUND)
    ctx["then"] = what_follows(store, ctx["run_id"], "converge", verdict="weak_then", note=FOUND)


@then("the tests are sent back to be strengthened, with the review's findings")
def _sent_back(ctx, store):
    assert ctx["then"] == Next("strengthen_tests"), ctx["then"]
    assert FOUND in told_of_failure(store, ctx["run_id"])


@given("a run in which a step's findings were recorded and not chased, its tries used")
def _weak_twice(ctx):
    ctx["entries"] = [*aligned_round(), WRITE_TESTS, BUILD, BREAKS, ARCHITECT, DOCUMENT, WEAK,
                      STRENGTHENED, BREAKS, SOUND, DOCUMENT, WEAK, RETRO]     # converge's second weak_then is left


@when("the run ends accepted")
def _ends(ctx, cycle, target, home):
    ctx["run"], _, _, _ = cycle(ctx["entries"], target=commit_files(target, sprint_settings()))
    ended = run_ended(home, ctx["run"].id)
    assert ended.outcome == "accepted", ended.reason


@then("its end line says it was accepted with findings left for the merge, and names the step")
def _says_so(ctx, home):
    assert "accepted — with findings left for the merge, from the converge step" in end_line(home, ctx["run"].id)
    assert left_for_the_merge(home, ctx["run"].id) == ["converge"]
