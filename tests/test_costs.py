"""`factory costs`: what every run cost, for other programs to read (FR-189).

Each run with at least one priced step, newest first: its id, target, kind, state, outcome and times; its cost by
phase (from the stage group of each step) and in total; its newest change size; and how many of its questions the
operator answered.
"""
import json
import re
import time

import pytest

from factory import cli, operations, records
from factory.store import now, open_store
from tests.drivers.runs import script

PHASES = ("design", "tests_and_build", "review_and_docs")
COST_KEYS = {"id", "target", "kind", "state", "outcome", "created_at", "ended_at", "phases", "total", "change_size",
             "operator_answers"}
SIZE = {"code": {"added": 64, "removed": 13, "files": 1}, "tests": {"added": 30, "removed": 0, "files": 1},
        "docs": {"added": 2, "removed": 0, "files": 1}, "other": {"added": 0, "removed": 0, "files": 0}}


@pytest.fixture
def store(home):
    return open_store(home)


def a_run(store, outcome="accepted", run_kind="change"):
    """A run on record; ended with `outcome`, or left planning when it is None."""
    run = records.new_run(store, "Add a greeting", "/tmp/target", "abc", run_kind=run_kind)
    return records.end(store, run.id, outcome, "done") if outcome else run


def priced(store, run, name, cost, **row):
    """A finished step of `run` that cost `cost` (None: no cost was recorded)."""
    return store.insert("steps", {"run_id": run.id, "name": name, "kind": "agent", "attempt": 1, "asked": "",
                                  "started_at": now(), "ended_at": now(), "cost_estimate": cost, **row})


# ---- the phases ----

@pytest.mark.fr("FR-189")
@pytest.mark.parametrize("name, phase", [
    ("dialogue_planner", "design"), ("answer_question", "design"), ("merge_questions", "design"),
    ("check_plan", "design"), ("amend_plan", "design"),
    ("write_tests", "tests_and_build"), ("build", "tests_and_build"),
    ("architecture_review", "review_and_docs"),
    ("an_old_step_no_group_places", "review_and_docs"),       # the operator, Q714
])
def test_a_steps_cost_is_counted_in_the_phase_of_its_stage_group_and_the_total_is_their_sum(store, name, phase):
    run = a_run(store)
    priced(store, run, name, 1.25)
    priced(store, run, "plan", 2.0)
    expected = dict.fromkeys(PHASES, 0.0)
    expected[phase] += 1.25
    expected["design"] += 2.0
    [cost] = operations.costs()
    assert cost.phases == expected
    assert cost.total == 3.25


# ---- which runs, and in what order ----

@pytest.mark.fr("FR-189")
def test_only_runs_with_a_recorded_cost_are_given_newest_first_and_a_cost_of_nothing_counts(store):
    spent = a_run(store, "accepted", run_kind="tidy-code")
    priced(store, spent, "build", 4.5)
    priced(store, spent, "review", None)            # an unpriced step beside a priced one adds nothing
    unpriced = a_run(store, "rejected")
    priced(store, unpriced, "build", None)
    a_run(store, "needs-me")                        # no steps at all
    free = a_run(store, outcome=None)               # still planning, and its only cost is 0.0
    priced(store, free, "plan", 0.0)

    found = operations.costs(read_only=True)
    assert [cost.id for cost in found] == [free.id, spent.id]
    newest, oldest = found
    assert (newest.state, newest.outcome, newest.ended_at, newest.total) == ("planning", None, None, 0.0)
    ended = store.get("runs", spent.id)
    assert (oldest.target, oldest.kind, oldest.state, oldest.outcome, oldest.created_at, oldest.ended_at) == (
        "/tmp/target", "tidy-code", "ended", "accepted", ended.created_at, ended.ended_at)
    assert (oldest.total, oldest.change_size, oldest.operator_answers) == (4.5, None, 0)   # no change_size: null


# ---- change_size ----

@pytest.mark.fr("FR-189")
def test_change_size_is_the_runs_newest_change_size_event_in_exactly_its_contracted_shape(cycle):
    run, _, store, _ = cycle(script())          # the fake agent prices each agent step at 0.0
    assert run.outcome == "accepted", run.reason
    [recorded] = [event.payload for event in store.query("events", {"run_id": run.id, "kind": "change_size"})]
    [cost] = operations.costs()
    assert cost.id == run.id and cost.change_size == recorded
    assert set(cost.change_size) == {"code", "tests", "docs", "other"}
    assert all(set(counts) == {"added", "removed", "files"} for counts in cost.change_size.values())
    records.event(store, run.id, "change_size", "sized again", SIZE)
    assert operations.costs()[0].change_size == SIZE                      # the newer event wins


# ---- operator_answers ----

@pytest.mark.fr("FR-189")
def test_operator_answers_counts_each_runs_questions_the_operator_answered_and_no_others(store):
    run = a_run(store)
    priced(store, run, "plan", 1.0)
    for by in ("operator", "orchestrator", "lead", None):
        asked = records.ask(store, run.id, "plan", "planner", f"answered by {by}?")
        if by:
            records.answer(store, asked.id, "yes", by)
    other = a_run(store)
    priced(store, other, "plan", 1.0)
    for _ in range(2):
        records.answer(store, records.ask(store, other.id, "plan", "planner", "again?").id, "yes", "operator")
    assert {cost.id: cost.operator_answers for cost in operations.costs()} == {run.id: 1, other.id: 2}


# ---- speed (the operator, Q708) ----

# 250 runs with 3 priced steps each, inserted through the store in one transaction. Each step's `produced` is a JSON
# list of 15,000 zeros (about 45 KB; 34 MB over the 750 steps) and its `asked` 10 KB of text (7.5 MB). Decoding
# `produced` is what makes a whole-row read of steps slow. Estimated, not measured (the test writer could run
# nothing): setup about 1-2 s, a whole-row `store.query("steps")` about 0.2-0.5 s. Rather than depend on one
# machine's speed for that whole-row read to pass 1 second, the test times it beside `costs`: a `costs` that reads
# whole rows takes as long as it does, so it fails the last assertion on any machine.
RUNS, ZEROS, ASKED = 250, 15_000, "x" * 10_000


@pytest.mark.fr("FR-189")
def test_costs_answers_in_under_a_second_over_many_runs_reading_only_the_columns_it_needs(store):
    produced = {"lines": [0] * ZEROS}
    with store.transaction():
        for _ in range(RUNS):
            run = a_run(store)
            for name in ("plan", "build", "review"):
                priced(store, run, name, 0.5, asked=ASKED, produced=produced)
    started = time.perf_counter()
    store.query("steps")
    whole_rows = time.perf_counter() - started
    started = time.perf_counter()
    found = operations.costs(read_only=True)
    took = time.perf_counter() - started
    assert len(found) == RUNS and found[0].total == 1.5
    assert took < 1.0
    assert took < whole_rows / 3, f"costs took {took:.2f}s, a whole-row read of steps {whole_rows:.2f}s"


# ---- the command ----

@pytest.mark.fr("FR-189")
def test_the_json_form_gives_each_run_with_exactly_its_contracted_keys(store, capsys):
    run = a_run(store)
    priced(store, run, "build", 1.5)
    capsys.readouterr()
    assert cli.main(["costs", "--json"]) == 0
    [given] = json.loads(capsys.readouterr().out)
    assert set(given) == COST_KEYS
    assert (given["id"], given["total"], given["phases"]["tests_and_build"]) == (run.id, 1.5, 1.5)


@pytest.mark.fr("FR-189")
def test_the_table_gives_one_line_per_run_with_its_id_its_total_and_its_code_lines(store, capsys):
    sized = a_run(store)
    priced(store, sized, "build", 12.5)
    records.event(store, sized.id, "change_size", "sized", SIZE)
    unsized = a_run(store)
    priced(store, unsized, "review", 0.75)
    capsys.readouterr()
    assert cli.main(["costs"]) == 0
    lines = capsys.readouterr().out.splitlines()
    [sized_line] = [line for line in lines if "12.50" in line]
    [unsized_line] = [line for line in lines if "0.75" in line]
    assert re.search(rf"\b{sized.id}\b", sized_line) and "+64" in sized_line and "13" in sized_line
    assert re.search(rf"\b{unsized.id}\b", unsized_line) and "—" in unsized_line    # no change size
