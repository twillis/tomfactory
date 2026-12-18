import pytest
from cost_records import cost_record
from pytest_bdd import given, parsers, scenarios, then, when
from test_reading_a_runs_changes import answered, ask

scenarios("reading-what-runs-cost.feature")

RUN_9 = ('the factory\'s costs hold run 9 on "/work/app", a change, accepted, $6.00: design $2.00, tests and build '
         '$3.00, review and docs $1.00, with 300 lines of code, 100 of tests and 50 of docs changed, and 1 question '
         'the operator answered')
TWELVE_RUNS = ('the factory\'s costs hold instead only 12 accepted runs on "/work/app", costing $1 to $12, '
               'newest the cheapest')


@pytest.fixture
def ctx():
    return {}


def shown_run(ctx, run_id):
    [run] = [run for codebase in answered(ctx)["codebases"] for run in codebase["runs"] if run["id"] == run_id]
    return run


@given(RUN_9)
def _run_9(factory):
    phases = {"design": 2.0, "tests_and_build": 3.0, "review_and_docs": 1.0}
    factory.costs.append(cost_record(9, "/work/app", 6.0, phases=phases, lines=((250, 50), (80, 20), (50, 0)),
                                     operator_answers=1))


@given('they hold run 8 on "/work/app", a tidy-code run, rejected, $4.00, with no change size recorded')
def _run_8(factory):
    factory.costs.append(cost_record(8, "/work/app", 4.0, kind="tidy-code", outcome="rejected"))


@given('they hold run 7 on "/work/lib", a change, accepted, $2.00, with 40 lines of code changed')
def _run_7(factory):
    factory.costs.append(cost_record(7, "/work/lib", 2.0, lines=((30, 10), (0, 0), (0, 0))))


@given(parsers.parse('the workbench is started for that factory with the token "{token}"'))
def _started(ctx, start, token):
    ctx["app"] = start(token)


@given(TWELVE_RUNS)
def _twelve_runs(factory):  # the fake is read at request time, so this holds after the start
    factory.costs[:] = [cost_record(run_id, "/work/app", 13.0 - run_id) for run_id in range(1, 13)]


@when("the operator chooses the costs")
def _chooses_the_costs(ctx):
    assert ask(ctx, "/api/costs?token=s3cret").status == 200


@when("the page is asked for the costs without a token")
def _asked_without_a_token(ctx):
    ask(ctx, "/api/costs")


@then('"/work/app" shows run 9 then run 8, and "/work/lib" shows run 7')
def _grouped_newest_first(ctx):
    codebases = answered(ctx)["codebases"]
    shown = [(codebase["codebase"], [run["id"] for run in codebase["runs"]]) for codebase in codebases]
    assert shown == [("/work/app", [9, 8]), ("/work/lib", [7])]


@then("run 9 shows $6.00: design $2.00, tests and build $3.00, review and docs $1.00")
def _cost_by_phase(ctx):
    run = shown_run(ctx, 9)
    assert (run["total"], run["design"], run["tests_and_build"], run["review_and_docs"]) == (6.0, 2.0, 3.0, 1.0)


@then("run 9 shows 300 lines of code, 100 of tests and 50 of docs, at $2.00 per 100 lines of code")
def _lines_and_per_100(ctx):
    run = shown_run(ctx, 9)
    assert (run["lines"], run["per_100_lines"]) == ({"code": 300, "tests": 100, "docs": 50}, 2.0)


@then("run 8 shows no change size and no cost per 100 lines")
def _no_change_size(ctx):
    run = shown_run(ctx, 8)
    assert (run["lines"], run["per_100_lines"]) == (None, None)


@then("run 9 shows 1 question the operator answered")
def _questions(ctx):
    assert shown_run(ctx, 9)["operator_answers"] == 1


@then('"/work/app" shows a median of $5.50 over its newest 10 accepted runs, against $11.50 over the 2 before them')
def _trend(ctx):
    [app] = answered(ctx)["codebases"]
    assert app["codebase"] == "/work/app"
    assert app["trend"]["per_run"] == {"recent": {"runs": 10, "valued": 10, "median": 5.5},
                                       "earlier": {"runs": 2, "valued": 2, "median": 11.5}}


@then("it is refused, and nothing about the factory's runs is in the reply")
def _refused(ctx, factory):
    assert (ctx["reply"].status, answered(ctx)) == (403, {"error": "refused"})
    assert factory.calls == []
    assert ask(ctx, "/api/costs?token=s3cret").status == 200  # the same ask, with the token, is answered
