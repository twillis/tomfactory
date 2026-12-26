"""Model grades: a step starts on its own grade, and a retry climbs one grade at a time (FR-088, FR-109)."""
from dataclasses import replace

import pytest

from factory import agent, operations, workflows, engine
from factory.run_record import facts
from factory.store import open_store
from tests.drivers.runs import (BREAKS, ARCHITECT, BUILD, DOCUMENT, drive_with, PLAN, REVIEW, WRITE_TESTS, SOUND,
                                aligned_round, commit_files, sprint_settings, to_the_end)
from tests.fake_agent import FakeAgent
from tests.test_sprint_cycle import ACCEPT, ONE_APPROVAL_RETRO


@pytest.mark.fr("FR-109")
@pytest.mark.parametrize("own, tries, grade", [
    ("light", 0, "light"), ("light", 1, "middle"), ("light", 2, "standard"), ("light", 5, "standard"),
    ("middle", 0, "middle"), ("middle", 1, "standard"), ("middle", 3, "standard"),
    ("standard", 0, "standard"), ("standard", 2, "standard"),         # never climbs to the strongest by itself
    ("strongest", 0, "strongest"), ("strongest", 2, "strongest"),     # only a step that starts there runs there
])
def test_a_retry_climbs_one_grade_and_never_past_the_standard_one(own, tries, grade):
    step = replace(workflows.LEAD, model=own)
    assert engine.grade_for(step, tries) == grade


@pytest.mark.fr("FR-158")
@pytest.mark.parametrize("own, tries, climbs_to, effort", [
    (None, 0, "high", "medium"), (None, 1, "high", "high"), (None, 3, "high", "high"),   # medium, then one up, no further
    ("low", 1, "high", "medium"), ("low", 4, "high", "high"),
    ("xhigh", 0, "high", "xhigh"), ("xhigh", 2, "high", "xhigh"),     # a step set above the ceiling stays where it was set
    (None, 2, "max", "xhigh"), (None, 1, "medium", "medium"),
])
def test_a_step_starts_at_medium_effort_and_a_retry_climbs_one_effort(own, tries, climbs_to, effort):
    step = replace(workflows.LEAD, effort=own)
    assert engine.effort_for(step, tries, climbs_to) == effort


@pytest.mark.fr("FR-109")
def test_every_grade_names_a_model():
    assert set(agent.MODELS) == set(engine.GRADES)


@pytest.mark.fr("FR-109")
def test_a_documenter_that_fails_runs_again_on_a_stronger_model_and_the_record_says_which(home, target, fake_notify):
    no_summary = {"envelope": {"files_changed": []}}                     # not the reply the documenter owes
    fake = drive_with(FakeAgent([{"envelope": PLAN}, WRITE_TESTS, BUILD, BREAKS, ARCHITECT, no_summary, DOCUMENT,
                                 REVIEW]))
    run = operations.request("Add a greeting", target)
    run = operations.approve(run.id)
    assert run.outcome == "accepted", run.reason
    assert [call["model"] for call in fake.calls] == ["standard"] * 5 + ["light", "middle", "standard"]
    assert [call["effort"] for call in fake.calls][5:7] == ["medium", "high"]       # and thinks harder (FR-158)
    table = "\n".join(facts(open_store(home), run))
    assert "| Model |" in table and "| document | 1 | light |" in table and "| document | 2 | middle |" in table


@pytest.mark.fr("FR-109")
def test_a_question_does_not_climb_and_work_found_wanting_does(home, target, fake_notify):
    """An answered question says nothing of the model, so the next attempt stays on its grade; a reply in the wrong
    shape is the model's own, so the one after climbs. (The agent program failing ends the run as needs-me; it is
    never retried, so it cannot climb either.)"""
    asked = {"envelope": {"measure": "Which PostgreSQL version is it?"}}
    no_summary = {"envelope": {"files_changed": []}}
    fake = drive_with(FakeAgent([{"envelope": PLAN}, WRITE_TESTS, BUILD, BREAKS, ARCHITECT, asked, no_summary, DOCUMENT,
                                 REVIEW]))
    run = operations.request("Add a greeting", target)
    run = operations.approve(run.id)
    assert run.state == "awaiting_approval", run.reason          # the documenter asked; the operator answers
    run = operations.answer(run.id, "18.6")
    assert run.outcome == "accepted", run.reason
    assert [call["model"] for call in fake.calls][5:] == ["light", "light", "middle", "standard"]


@pytest.mark.fr("FR-109")
def test_a_build_sent_new_work_starts_again_at_its_first_grade_and_effort(home, target, fake_notify):
    """Converge sends unbuilt work back to a build whose grade and effort had climbed: it is new work, so the build
    climbs afresh, as its attempts are counted afresh (the operator's "b" to Q785)."""
    commit_files(target, sprint_settings('\n[steps.build]\nmodel = "light"\n'))
    rework = {"envelope": {**ACCEPT["envelope"], "verdict": "rework", "unbuilt": ["the farewell is not built"]}}
    no_summary = {"envelope": {"files_changed": []}}            # found wanting: the next build climbs
    fake = FakeAgent([*aligned_round(), WRITE_TESTS, no_summary, BUILD, BREAKS, SOUND, DOCUMENT, rework,
                      BUILD, BREAKS, SOUND, DOCUMENT, ACCEPT, ONE_APPROVAL_RETRO])
    run, _ = to_the_end(target, fake)
    assert run.outcome == "accepted", run.reason
    builds = [(call["model"], call["effort"]) for call in (fake.calls[5], fake.calls[6], fake.calls[11])]
    assert builds == [("light", "medium"), ("middle", "high"), ("light", "medium")]
