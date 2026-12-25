import json

import pytest

from tests.drivers.workbench.cost_records import cost_record
from tests.drivers.workbench.story_records import PROMPT


def costs(start, factory, *records):
    factory.costs = list(records)
    reply = start("s3cret").answer("/api/costs?token=s3cret")
    assert reply.status == 200
    return json.loads(reply.body)


def only_run(shown):
    [codebase] = shown["codebases"]
    [run] = codebase["runs"]
    return run


@pytest.mark.fr("WB-29")
@pytest.mark.parametrize(("total", "lines", "shown_lines", "per_100_lines"), [
    (6.0, ((250, 50), (0, 0), (0, 0)), {"code": 300, "tests": 0, "docs": 0}, 2.0),
    (6.0, ((0, 0), (0, 0), (0, 0)), {"code": 0, "tests": 0, "docs": 0}, None),  # no code lines: nothing to divide by
    (6.0, None, None, None),  # the factory recorded no change size
    (3.0, ((1, 2), (3, 4), (5, 6)), {"code": 3, "tests": 7, "docs": 11}, 100.0),  # lines removed count too
])
def test_a_run_s_lines_are_added_plus_removed_and_its_cost_per_100_lines_of_code_is_null_without_them(
        start, factory, total, lines, shown_lines, per_100_lines):
    run = only_run(costs(start, factory, cost_record(1, "/work/app", total, lines=lines)))
    assert (run["lines"], run["per_100_lines"]) == (shown_lines, per_100_lines)


@pytest.mark.fr("WB-29")
@pytest.mark.parametrize(("outcome", "state", "shown"), [
    ("accepted", "ended", "accepted"),
    ("rejected", "ended", "rejected"),
    (None, "running", "running"),  # no outcome yet: its state
])
def test_a_run_shows_its_outcome_or_until_it_has_one_its_state(start, factory, outcome, state, shown):
    run = only_run(costs(start, factory, cost_record(1, "/work/app", 1.0, outcome=outcome, state=state)))
    assert run["outcome"] == shown


def trend(recent, earlier=(0, 0, None)):
    def window(values):
        return dict(zip(("runs", "valued", "median"), values))
    return {"recent": window(recent), "earlier": window(earlier)}


NO_TREND = trend((0, 0, None))


@pytest.mark.fr("WB-29")
@pytest.mark.parametrize(("runs", "per_run", "per_100_lines"), [
    ([("rejected", 4.0, 100)], NO_TREND, NO_TREND),  # a codebase with no accepted run
    ([("accepted", 1.0, 200), ("accepted", 2.0, 200), ("accepted", 6.0, 200)],
     trend((3, 3, 2.0)), trend((3, 3, 1.0))),  # nothing earlier
    # 25 accepted, each costing its id: the newest 10 (16 to 25), the 10 before them (6 to 15); 1 to 5 in neither
    ([("accepted", float(n), None) for n in range(1, 26)],
     trend((10, 10, 20.5), (10, 10, 10.5)), trend((10, 0, None), (10, 0, None))),
    ([("accepted", 2.0, 100), ("rejected", 100.0, 100), (None, 50.0, 100), ("accepted", 4.0, 100)],
     trend((2, 2, 3.0)), trend((2, 2, 3.0))),  # only the accepted are counted
    ([("accepted", 1.0, 100), ("accepted", 3.0, 100), ("accepted", 5.0, None), ("accepted", 7.0, 0)],
     trend((4, 4, 4.0)), trend((4, 2, 2.0))),  # no change size, or no code lines: no value per 100 lines
    ([("accepted", 1.0, None), ("accepted", 2.0, None), ("accepted", 3.0, None)],
     trend((3, 3, 2.0)), trend((3, 0, None))),
])
def test_a_trend_is_the_median_of_the_newest_10_accepted_runs_by_id_against_the_10_before_them(
        start, factory, runs, per_run, per_100_lines):
    records = [cost_record(run_id, "/work/app", total, outcome=outcome,
                           lines=None if code is None else ((code, 0), (0, 0), (0, 0)))
               for run_id, (outcome, total, code) in enumerate(runs, start=1)]
    shown = costs(start, factory, *records[1::2], *records[::2])  # not in the order of their ids
    [codebase] = shown["codebases"]
    assert codebase["trend"] == {"per_run": per_run, "per_100_lines": per_100_lines}


@pytest.mark.fr("WB-29")
def test_codebases_come_in_the_order_of_their_newest_run_and_runs_newest_first(start, factory):
    shown = costs(start, factory, cost_record(3, "/b", 1.0), cost_record(5, "/a", 1.0), cost_record(9, "/b", 1.0))
    order = [(codebase["codebase"], [run["id"] for run in codebase["runs"]]) for codebase in shown["codebases"]]
    assert order == [("/b", [9, 3]), ("/a", [5])]


@pytest.mark.fr("WB-29")
def test_with_no_run_costed_there_are_no_codebases(start, factory):
    assert costs(start, factory) == {"codebases": []}


RUN_KEYS = {"id", "date", "kind", "outcome", "total", "design", "tests_and_build", "review_and_docs", "lines",
            "per_100_lines", "operator_answers"}


@pytest.mark.fr("WB-29")
def test_the_costs_hold_only_the_keys_the_workbench_names_and_a_run_s_date_is_its_utc_day(start, factory):
    shown = costs(start, factory, cost_record(1, "/work/app", 6.0, lines=((1, 0), (0, 0), (0, 0))))
    assert PROMPT not in json.dumps(shown)
    assert set(shown) == {"codebases"}
    [codebase] = shown["codebases"]
    assert set(codebase) == {"codebase", "trend", "runs"}
    assert set(codebase["trend"]) == {"per_run", "per_100_lines"}
    for each in codebase["trend"].values():
        assert set(each) == {"recent", "earlier"}
        assert [set(window) for window in each.values()] == [{"runs", "valued", "median"}] * 2
    [run] = codebase["runs"]
    assert set(run) == RUN_KEYS
    assert set(run["lines"]) == {"code", "tests", "docs"}
    assert run["date"] == "2026-12-17"


@pytest.mark.fr("WB-7")
@pytest.mark.fr("WB-28")
def test_the_costs_are_read_by_running_the_factory_s_costs_command_once_and_nothing_else(start, factory, tmp_path):
    costs(start, factory, cost_record(1, "/work/app", 1.0))
    clone = str(tmp_path / "factory")
    assert factory.calls == [["uv", "run", "--project", clone, "python", "-m", "factory", "costs", "--json",
                              "--read-only"]]


@pytest.mark.fr("WB-30")
def test_the_page_has_a_costs_entry_and_pane_asks_for_the_costs_and_draws_nothing_as_html(start):
    page = start("s3cret").answer("/?token=s3cret").body
    assert b'id="costs"' in page
    assert b'id="choose-costs"' in page
    assert b"/api/costs" in page
    assert b"innerHTML" not in page
