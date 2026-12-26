"""A doc the change made untrue goes back to the documenter once, then the run is rejected (FR-197: the operator's
"we also need to make sure the docs are updated to be accurate in every merge", and "A", 2026-12-18). The route is
hand-built, so its scenarios are bound here, and its unit tests are in tests/test_workflow.py; the run that builds the
rest binds the others."""
from pytest_bdd import given, scenario, then, when

from tests.drivers.docs import CLAIM, MENDED, UNTRUE
from tests.drivers.runs import DOCUMENT, REVIEW, run_ended, script, steps_run

FEATURE = "keeping-the-docs-true.feature"


# ---- scenarios 4 and 5 of keeping-the-docs-true.feature ----

@scenario(FEATURE, "A doc the change made untrue goes back to the documenter once")
def test_a_doc_the_change_made_untrue_goes_back_to_the_documenter_once():
    pass


@scenario(FEATURE, "A doc still untrue after the documenter's second try rejects the run")
def test_a_doc_still_untrue_after_the_documenters_second_try_rejects_the_run():
    pass


@given("a final review that names a doc the change made untrue")
def _names_one(ctx):
    ctx["reviews"] = [UNTRUE, MENDED, REVIEW]


@given("a documenter already sent back once for an untrue doc")
def _sent_back_once(ctx):
    ctx["reviews"] = [UNTRUE, MENDED]


def runs(ctx, cycle):
    ctx["run"], ctx["fake"], _, _ = cycle(script(document=DOCUMENT, review=ctx["reviews"]))


@when("the run carries on")
def _carries_on(ctx, cycle):
    runs(ctx, cycle)


@when("the final review names an untrue doc again")
def _named_again(ctx, cycle):
    ctx["reviews"] = [*ctx["reviews"], UNTRUE]
    runs(ctx, cycle)


@then("the documenter is asked once more, with the doc and the claim the review named")
def _asked_once_more(ctx):
    mends = [call for call in ctx["fake"].calls if call["prompt"].startswith("# Task: mend the docs")]
    assert len(mends) == 1 and CLAIM in mends[0]["prompt"]


@then("the change is reviewed again")
def _reviewed_again(ctx, home):
    ended = run_ended(home, ctx["run"].id)
    assert ended.outcome == "accepted", ended.reason
    assert steps_run(home, ctx["run"].id)[-5:] == ["document", "review", "mend_docs", "review", "finish"]


@then("the run is rejected, saying which doc is still untrue")
def _rejected(ctx, home):
    ended = run_ended(home, ctx["run"].id)
    assert ended.outcome == "rejected"
    assert "still untrue" in ended.reason and "CHANGELOG.md" in ended.reason
    assert steps_run(home, ctx["run"].id)[-3:] == ["review", "mend_docs", "review"]
