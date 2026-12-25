"""Glue of features/a-run-ends-saying-what-it-left.feature (2026-12-24); scenario 1, built by hand at a2ed6e0, is a
guard. Markers here and in tests/scenario_requirements.py's SCENARIOS."""
import pytest
from pytest_bdd import given, scenario, then, when

import tests.test_trying_breaks_quickly as quick
from factory import carrier, cli, engine, inputs, records, workflows
from factory.engine import CheckResult, Run, StepResult
from tests.conftest import (ARCHITECT, BREAKS, BUILD, DOCUMENT, SOUND, WRITE_TESTS, aligned_round, commit_files,
                            sprint_settings)
from tests.drivers.dialogue import RETRO
from tests.test_survivors import STRENGTHENED

FEATURE = "a-run-ends-saying-what-it-left.feature"
store = quick.store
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
    ctx["store"], ctx["run"] = store, records.new_run(store, request="Build it", target="/tmp/t", base_commit="abc")
    quick.recorded(store, ctx["run"].id, "check_survivors", failure="check")
    quick.recorded(store, ctx["run"].id, "strengthen_tests")


@when("the final review finds a Then step that checks less than its sentence says")
def _weak_then(ctx):
    store, run, converge = ctx["store"], ctx["run"], engine.get("converge", workflows.SPRINT_STEPS)
    step = records.start_step(store, run.id, "converge", "agent", "reviewer", "")
    records.finish_step(store, step.id, WEAK["envelope"], [{"name": "verdict", "passed": False, "note": FOUND}],
                        False, "check")
    result = StepResult(False, "check", CheckResult(False, FOUND, name="verdict"), verdict="weak_then")
    carried = carrier.Carried(store, run.id, workflows.SPRINT_STEPS, *([None] * 5))
    ctx["then"] = engine.next_step(converge, result, **carrier._engine_inputs(carried, run, converge))


@then("the tests are sent back to be strengthened, with the review's findings")
def _sent_back(ctx):
    assert ctx["then"] == Run("strengthen_tests"), ctx["then"]
    assert FOUND in inputs.INPUTS["failure"](inputs.Sources(ctx["store"], ctx["run"], None, None, None))


@given("a run in which a step's findings were recorded and not chased, its tries used")
def _weak_twice(ctx):
    ctx["entries"] = [*aligned_round(), WRITE_TESTS, BUILD, BREAKS, ARCHITECT, DOCUMENT, WEAK,
                      STRENGTHENED, BREAKS, SOUND, DOCUMENT, WEAK, RETRO]     # converge's second weak_then is left


@when("the run ends accepted")
def _ends(ctx, cycle, target):
    ctx["run"], _, ctx["store"], _ = cycle(ctx["entries"], target=commit_files(target, sprint_settings()))
    assert ctx["run"].outcome == "accepted", ctx["run"].reason


@then("its end line says it was accepted with findings left for the merge, and names the step")
def _says_so(ctx):
    assert "accepted — with findings left for the merge, from the converge step" in cli.ended(ctx["run"])
    left = ctx["store"].query("events", {"run_id": ctx["run"].id, "kind": "left"})
    assert [event.payload["step"] for event in left] == ["converge"]
