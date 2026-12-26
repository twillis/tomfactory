"""Converge's send-back of unbuilt work is its own (FR-059, FR-105; the operator's "b" to Q785, 2026-12-21): the
build's earlier retries do not use it up, and the build has its attempts afresh from it. Scenario 4 of
features/trying-breaks-quickly.feature is bound here alone; scenarios 1, 2, 3 and 5 are in
tests/test_trying_breaks_quickly.py, on main before this run. Step records are written to a store and the engine is
asked what follows, with the inputs the carrier reads from them (tests/drivers/routes.py)."""
import pytest
from pytest_bdd import given, scenario, then, when

from tests.drivers.routes import REWORK, Next, new_run, recorded, store, told_of_failure, what_follows  # noqa: F401

FEATURE = "trying-breaks-quickly.feature"


@pytest.mark.fr("FR-059")
@pytest.mark.fr("FR-105")
@scenario(FEATURE, "Converge sends unbuilt work back to the build though the build had been retried")
def test_converge_sends_unbuilt_work_back_though_the_build_had_been_retried():
    pass


def built_after_retries(store):
    """A run whose build replied malformed, was refused by its checks twice, then passed; its id."""
    run_id = new_run(store)
    for failure in ("malformed", "check", "check", None):
        recorded(store, run_id, "build", failure=failure)
    return run_id


def sends_back(store, run_id):
    """Converge says `rework`, naming unbuilt work; what the run does next."""
    recorded(store, run_id, "converge", REWORK, failure="check")
    return what_follows(store, run_id, "converge", verdict="rework")


@given("a run whose build ran three times before its tests passed")
def _retried(ctx, store):
    ctx["run_id"] = built_after_retries(store)


@when("converge finds work unbuilt")
def _unbuilt(ctx, store):
    ctx["then"] = sends_back(store, ctx["run_id"])


@then("the build runs again, told what converge found")
def _built_again(ctx, store):
    assert ctx["then"] == Next("build"), ctx["then"]
    told = told_of_failure(store, ctx["run_id"])
    assert "verdict: unbuilt work" in told, told


@pytest.mark.fr("FR-105")
def test_a_build_sent_back_by_converge_has_three_tries_then_ends_needs_me(store):
    run_id = built_after_retries(store)
    assert sends_back(store, run_id) == Next("build")
    walked = []
    for _ in range(3):
        recorded(store, run_id, "build", failure="check")
        walked.append(what_follows(store, run_id, "build", check="a_check", note="a check refused it"))
    assert walked[:2] == [Next("build"), Next("build")], walked
    assert walked[2] == Next(ends="needs-me"), walked
