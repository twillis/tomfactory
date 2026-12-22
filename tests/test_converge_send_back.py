"""Converge's send-back of unbuilt work is its own (FR-059, FR-105; the operator's "b" to Q785, 2026-12-21): the
build's earlier retries do not use it up, and the build has its attempts afresh from it. Scenario 4 of
features/trying-breaks-quickly.feature is bound here alone; scenarios 1, 2, 3 and 5 are in
tests/test_trying_breaks_quickly.py, on main before this run. Step records are written to a store and the engine is
asked what follows, with the inputs the carrier reads from them."""
import pytest
from pytest_bdd import given, scenario, then, when

import tests.test_trying_breaks_quickly as quick
from factory import carrier, engine, inputs, records, workflows
from factory.engine import CheckResult, End, Run, StepResult

FEATURE = "trying-breaks-quickly.feature"
store = quick.store     # the factory's store, with a clock that moves on at each record
BUILD = engine.get("build", workflows.SPRINT_STEPS)
UNBUILT = StepResult(False, "check", CheckResult(False, "unbuilt work", name="verdict"), verdict="rework")


@pytest.mark.fr("FR-059")
@pytest.mark.fr("FR-105")
@scenario(FEATURE, "Converge sends unbuilt work back to the build though the build had been retried")
def test_converge_sends_unbuilt_work_back_though_the_build_had_been_retried():
    pass


@pytest.fixture
def ctx():
    return {}


def built_after_retries(store):
    """A run whose build replied malformed, was refused by its checks twice, then passed."""
    run = records.new_run(store, request="Build it", target="/tmp/target", base_commit="abc123")
    for failure in ("malformed", "check", "check", None):
        quick.recorded(store, run.id, "build", failure=failure)
    return run


def sends_back(store, run):
    """Converge says `rework`, naming unbuilt work; what the run does next."""
    quick.recorded(store, run.id, "converge", quick.REWORK, failure="check")
    return following(store, run, quick.CONVERGE, UNBUILT)


def following(store, run, step, result):
    carried = carrier.Carried(store, run.id, workflows.SPRINT_STEPS, *([None] * 5))
    return engine.next_step(step, result, **carrier._engine_inputs(carried, run, step))


@given("a run whose build ran three times before its tests passed")
def _retried(ctx, store):
    ctx["store"], ctx["run"] = store, built_after_retries(store)


@when("converge finds work unbuilt")
def _unbuilt(ctx):
    ctx["then"] = sends_back(ctx["store"], ctx["run"])


@then("the build runs again, told what converge found")
def _built_again(ctx):
    assert ctx["then"] == Run("build"), ctx["then"]
    told = inputs.INPUTS["failure"](inputs.Sources(ctx["store"], ctx["run"], None, None, None))
    assert "verdict: unbuilt work" in told, told


@pytest.mark.fr("FR-105")
def test_a_build_sent_back_by_converge_has_three_tries_then_ends_needs_me(store):
    run = built_after_retries(store)
    assert sends_back(store, run) == Run("build")
    refused = StepResult(False, "check", CheckResult(False, "a check refused it", name="a_check"))
    walked = []
    for _ in range(3):
        quick.recorded(store, run.id, "build", failure="check")
        walked.append(following(store, run, BUILD, refused))
    assert walked[:2] == [Run("build"), Run("build")], walked
    assert isinstance(walked[2], End) and walked[2].outcome == "needs-me", walked
