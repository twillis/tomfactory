"""Glue of features/the-documenters-work-shown.feature (2026-12-24). Markers here and in
tests/scenario_requirements.py's SCENARIOS."""
import pytest
from pytest_bdd import given, scenario, then, when

from tests.drivers.docs import MENDED, UNTRUE
from tests.drivers.runs import (LEAD_UNSURE, QUESTION, REVIEW, FakeAgent, command, default_settings, script,
                                steps_shown, to_the_end)
from tests.drivers.workbench.app import step_details

FEATURE = "the-documenters-work-shown.feature"
ACCOUNT = "The manual's outcome list now names the findings a run left."
DOCUMENTED = {"envelope": {"summary": ACCOUNT, "files_changed": ["CHANGELOG.md"]},
              "files": {"CHANGELOG.md": "- Added a greeting.\n"}}


@pytest.mark.fr("FR-198")
@scenario(FEATURE, "The documenter is told to leave the history out of its searches")
def test_the_documenter_is_told_to_leave_the_history_out_of_its_searches():
    pass


@pytest.mark.fr("FR-026")
@scenario(FEATURE, "The documenter's account is shown with its step")
def test_the_documenters_account_is_shown_with_its_step():
    pass


@when("the document step's prompt is written")
def _written(ctx, cycle):
    _, fake, _, _ = cycle(script(review=[UNTRUE, MENDED, REVIEW]))      # both documenter steps: document, mend_docs
    ctx["prompts"] = [call["prompt"] for call in fake.calls
                      if call["prompt"].startswith(("# Task: document the change", "# Task: mend the docs"))]


@then("it tells the documenter to leave the run records, retros and earlier changelog entries out of its searches")
def _history_left_out(ctx):
    assert len(ctx["prompts"]) == 2
    for prompt in ctx["prompts"]:
        assert "### Searching" in prompt, prompt[:40]
        searching = prompt.split("### Searching", 1)[1].split("\n#", 1)[0]    # up to the next heading
        for named in ("docs/runs/", "docs/retros/", default_settings().backlog_done_file,
                      "read only the top of the changelog"):
            assert named in searching, (prompt[:40], named)


@given("a document step that has finished with an account for the operator")
def _documented(ctx, home, target, fake_notify):
    ctx["run"], _ = to_the_end(target, FakeAgent(script(document=DOCUMENTED, review=[QUESTION, LEAD_UNSURE])))
    assert ctx["run"].state == "awaiting_approval"      # the review, the next step, asked: the run goes on
    ctx["step"] = next(step for step in steps_shown(ctx["run"].id) if step.name == "document")


@when("the operator looks at that step, while the run is still going")
def _looks(ctx, capsys):
    run_id, step_id = str(ctx["run"].id), str(ctx["step"].id)
    code, ctx["shown"] = command(["show", run_id, "--step", step_id], capsys)
    assert code == 0
    code, record = command(["show", run_id, "--json", "--read-only"], capsys)
    assert code == 0
    details = step_details(record, ctx["run"].id)
    ctx["workbench"] = next(detail for detail in details if detail.step.id == ctx["step"].id)


@then("the account is shown there")
def _shown(ctx):
    assert ACCOUNT in ctx["shown"].split("--- what happened ---", 1)[1], ctx["shown"]
    assert ctx["workbench"].produced["summary"] == ACCOUNT      # the workbench's step page: a guard (Q857)
