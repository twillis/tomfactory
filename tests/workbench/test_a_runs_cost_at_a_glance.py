import re

import pytest
from playwright.sync_api import expect
from pytest_bdd import given, parsers, scenarios, then, when

from tests.drivers.workbench.page_in_browser import open_page
from tests.drivers.workbench.story_records import run_record, step_record
from tests.steps.workbench.in_browser import *  # noqa: F401,F403 (the shared steps, from tests/steps/workbench/)

scenarios("a-runs-cost-at-a-glance.feature")

START, END = "2026-12-17T10:00:00Z", "2026-12-17T10:00:03Z"
WAITING = {"for": "agreement", "says": "Waiting for agreement to its plan."}


def hold(factory, run_id, costs, **run_fields):
    """Run `run_id` listed and held, its steps having cost `costs`; run 7 is listed already."""
    if run_id != 7:
        factory.runs.insert(0, factory.runs[0] | {"id": run_id})
    steps = [step_record("build", n, True, START, END, cost, step_id=n) for n, cost in enumerate(costs, 1)]
    factory.records[run_id] = run_record(run_id, **run_fields) | {"steps": steps}


def choose_story(page, run_id):
    page.locator("#runs li.run", has_text=f"#{run_id}").click()
    expect(page.locator("#story h2")).to_have_text(f"Run #{run_id}")


def assert_first_fact(page, label, shown):
    facts = page.locator("#story dl.facts")
    expect(facts.locator("dt").first).to_have_text(label)
    expect(facts.locator("dd").first).to_have_text(shown)


@given("the factory's run 7 ended, its steps having cost $1.20, $0.25 and $0.30")
def _run_7(factory):
    hold(factory, 7, [1.20, 0.25, 0.30])


@given("the factory's run 8 is waiting for the operator's agreement to its plan, its one step having cost $0.40")
def _run_8(factory):
    hold(factory, 8, [0.40], state="awaiting_agreement", outcome=None, ended_at=None)
    factory.records[8]["waiting"] = WAITING


@when(parsers.parse("the operator chooses run {run_id:d}'s story"))
def _chooses(page, served, run_id):
    open_page(page, served)
    choose_story(page, run_id)


@then("run 7's first facts include its total cost, $1.75")
def _total(page):
    assert_first_fact(page, "Cost", "$1.75")


@then("run 8's first facts include its cost so far, $0.40")
def _so_far(page):
    assert_first_fact(page, "Cost so far", "$0.40")


@pytest.mark.fr("WB-38")
def test_a_run_with_no_priced_step_shows_no_cost_not_even_0_00(page, served, factory):
    hold(factory, 8, [0.40], ended_at=None)
    hold(factory, 7, [None])
    open_page(page, served)
    choose_story(page, 8)
    assert_first_fact(page, "Cost so far", "$0.40")  # the fact is drawn for a run with a priced step...
    choose_story(page, 7)
    facts = page.locator("#story dl.facts")  # ...and left out for one with none
    expect(facts.locator("dt", has_text=re.compile(r"^Cost"))).to_have_count(0)
    expect(facts).not_to_contain_text("$0.00")
