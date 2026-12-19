"""A doc the change made untrue goes back to the documenter once, then the run is rejected (FR-197: the operator's
"we also need to make sure the docs are updated to be accurate in every merge", and "A", 2026-12-18). The route is
hand-built, so its scenarios are bound here; the run that builds the rest binds the others."""
import pytest
from pytest_bdd import given, scenario, then, when

from factory import workflows
from factory.engine import End, Rework
from tests.conftest import DOCUMENT, REVIEW, names, script

FEATURE = "keeping-the-docs-true.feature"
CLAIM = "CHANGELOG.md says `factory frobnicate` exists; the change removed it"
UNTRUE = {"envelope": {"verdict": "untrue_doc", "reasons": [CLAIM], "ideals_broken": []}}
MENDED = {"envelope": {"summary": "CHANGELOG.md no longer names factory frobnicate", "files_changed": ["CHANGELOG.md"]},
          "files": {"CHANGELOG.md": "- Added a greeting; factory frobnicate is gone.\n"}}


def step(workflow, name):
    return next(entry for entry in workflow if entry.name == name)


@pytest.mark.fr("FR-197")
@pytest.mark.parametrize("workflow, final", [(workflows.STEPS, "review"), (workflows.SPEC_KIT_STEPS, "converge"),
                                             (workflows.SPRINT_STEPS, "converge")],
                         ids=["plain", "spec kit", "sprint"])
def test_a_final_review_sends_an_untrue_doc_to_the_documenter_once_then_rejects(workflow, final):
    route = step(workflow, final).routes["untrue_doc"]
    assert isinstance(route, Rework) and route.step == "mend_docs" and route.at_most == 1
    assert isinstance(route.then, End) and route.then.outcome == "rejected"
    mend = step(workflow, "mend_docs")
    assert mend.on_pass == final
    assert mend.inputs == (*step(workflow, "document").inputs, "failure")
    assert "docs_paths" in step(workflow, final).inputs


@pytest.mark.fr("FR-197")
@pytest.mark.parametrize("workflow", [workflows.TIDY_TESTS, workflows.TIDY_CODE], ids=["tidy-tests", "tidy-code"])
def test_a_tidy_has_no_documenter_to_send_an_untrue_doc_to(workflow):
    assert "mend_docs" not in {entry.name for entry in workflow}
    assert "untrue_doc" not in step(workflow, "review").routes


@pytest.mark.fr("FR-197")
@pytest.mark.parametrize("workflow, overrides, expected", [
    (workflows.SPRINT_STEPS, {"converge": {"rework_at_most": 3}}, {"rework": 3, "weak_then": 3, "untrue_doc": 1}),
    (workflows.STEPS, {"review": {"rework_at_most": 3}}, "needs a capped rework route"),
], ids=["converge: the setting leaves the untrue-doc route at once", "review: nothing else to cap, refused"])
def test_a_codebase_cannot_change_the_untrue_doc_routes_once(workflow, overrides, expected):
    if isinstance(expected, str):
        with pytest.raises(ValueError, match=expected):
            workflows.overridden(workflow, overrides)
        return
    converge = step(workflows.overridden(workflow, overrides), "converge")
    assert {verdict: route.at_most for verdict, route in converge.routes.items()} == expected


# ---- scenarios 4 and 5 of keeping-the-docs-true.feature ----

@scenario(FEATURE, "A doc the change made untrue goes back to the documenter once")
def test_a_doc_the_change_made_untrue_goes_back_to_the_documenter_once():
    pass


@scenario(FEATURE, "A doc still untrue after the documenter's second try rejects the run")
def test_a_doc_still_untrue_after_the_documenters_second_try_rejects_the_run():
    pass


@pytest.fixture
def ctx():
    return {}


@given("a final review that names a doc the change made untrue")
def _names_one(ctx):
    ctx["reviews"] = [UNTRUE, MENDED, REVIEW]


@given("a documenter already sent back once for an untrue doc")
def _sent_back_once(ctx):
    ctx["reviews"] = [UNTRUE, MENDED]


def runs(ctx, cycle):
    ctx["run"], ctx["fake"], ctx["store"], _ = cycle(script(document=DOCUMENT, review=ctx["reviews"]))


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
def _reviewed_again(ctx):
    assert ctx["run"].outcome == "accepted", ctx["run"].reason
    assert names(ctx["store"], ctx["run"])[-5:] == ["document", "review", "mend_docs", "review", "finish"]


@then("the run is rejected, saying which doc is still untrue")
def _rejected(ctx):
    assert ctx["run"].outcome == "rejected"
    assert "still untrue" in ctx["run"].reason and "CHANGELOG.md" in ctx["run"].reason
    assert names(ctx["store"], ctx["run"])[-3:] == ["review", "mend_docs", "review"]
