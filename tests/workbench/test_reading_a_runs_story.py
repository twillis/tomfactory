import pytest
from pytest_bdd import given, parsers, scenarios, then, when
from story_records import check_record, run_record, step_record
from test_reading_a_runs_changes import answered, ask

scenarios("reading-a-runs-story.feature")


@pytest.fixture
def ctx():
    return {}


def step_named(ctx, name):
    return [step for step in answered(ctx)["steps"] if step["name"] == name]


@given(parsers.parse('the factory\'s run 7 was asked "{request}"'))
def _asked(factory, request):
    factory.records[7] = run_record(7, request=request)


@given('it was planned twice: version 1 sent back with "Name the route /bye.", version 2 agreed')
def _planned_twice(factory):
    factory.records[7]["plans"] = [  # oldest first, as the factory lists them
        {"version": 1, "text": "# Plan 1\n", "decision": "revised", "comment": "Name the route /bye.",
         "created_at": "2026-12-17T09:10:00Z"},
        {"version": 2, "text": "# Plan 2\n", "decision": "agreed", "comment": None,
         "created_at": "2026-12-17T09:20:00Z"},
    ]


@given('it asked "Which route?" and was answered "a, /bye" by the operator')
def _asked_a_question(factory):
    factory.records[7]["questions"] = [
        {"question": "Which route?", "answer": "a, /bye", "answered_by": "operator", "asked_by": "planner",
         "asked_at": "2026-12-17T09:05:00Z", "answered_at": "2026-12-17T09:06:00Z", "round": 1, "step": "plan"},
    ]


@given('its steps were "build", which failed and then passed on its second try, and "test", which passed')
def _steps(factory):
    at = "2026-12-17T10:00:{}Z".format
    factory.records[7]["steps"] = [
        step_record("build", 1, False, at("00.000"), at("12.500"), 0.25),
        step_record("build", 2, True, at("13.000"), at("43.000"), 0.5),
        step_record("test", 1, True, at("44.000"), at("48.000"), None),
    ]


@given(parsers.parse('it ended accepted, "{reason}"'))
def _ended(factory, reason):
    factory.records[7]["run"] |= {"outcome": "accepted", "reason": reason}


@given(parsers.parse('the workbench is started for that factory with the token "{token}"'))
def _started(ctx, start, token):
    ctx["app"] = start(token)


@given(parsers.parse('run 7\'s "test" step found the smell "{note}"'))
def _smell_found(factory, note):
    [test] = [step for step in factory.records[7]["steps"] if step["name"] == "test"]
    test["checks"] = [check_record("test size", False, True, note),
                      check_record("line length", True, True, "every line is within 120"),
                      check_record("lint", False, False, "not a smell")]


@given("the factory's run 8 is waiting for the operator's agreement to its plan")
def _run_8_waiting(factory):
    factory.runs.insert(0, factory.runs[0] | {"id": 8, "state": "planning", "outcome": None})
    factory.records[8] = run_record(8, state="planning", outcome=None, reason=None, ended_at=None)
    factory.records[8]["waiting"] = {"for": "agreement", "short": "agreement",
                                     "says": "Waiting for the operator's agreement to its plan."}


@when(parsers.parse("the operator chooses run {n:d}'s story"))
def _chooses_a_story(ctx, n):
    assert ask(ctx, f"/api/runs/{n}/story?token=s3cret").status == 200


@when(parsers.parse("the page is asked for run {n:d}'s story"))
def _asked_for_a_story(ctx, n):
    ask(ctx, f"/api/runs/{n}/story?token=s3cret")


@when("the page is asked for run 7's story without a token")
def _asked_without_a_token(ctx):
    ask(ctx, "/api/runs/7/story")


@then(parsers.parse('it shows run 7 was asked "{request}"'))
def _shows_asked(ctx, request):
    assert answered(ctx)["run"]["id"] == 7
    assert answered(ctx)["run"]["asked"] == request


@then(parsers.parse('it shows run 7 ended accepted, with "{reason}"'))
def _shows_ended(ctx, reason):
    run = answered(ctx)["run"]
    assert (run["outcome"], run["reason"]) == ("accepted", reason)


@then("the plan shown first is version 2, agreed")
def _plan_first(ctx):
    assert answered(ctx)["plans"][0] == {"version": 2, "settled": "agreed", "comment": None, "text": "# Plan 2\n"}


@then('version 1 is shown as sent back, with "Name the route /bye."')
def _version_1(ctx):
    plan = {"version": 1, "settled": "sent back", "comment": "Name the route /bye.", "text": "# Plan 1\n"}
    assert answered(ctx)["plans"][1:] == [plan]


@then('"Which route?" is shown, answered "a, /bye" by the operator')
def _question(ctx):
    assert answered(ctx)["questions"] == [{"question": "Which route?", "answer": "a, /bye", "answered_by": "operator"}]


@then('the steps are shown in order: "build" failed, "build" passed on its second try, then "test" passed')
def _steps_in_order(ctx):
    shown = [(step["name"], step["attempt"], step["result"]) for step in answered(ctx)["steps"]]
    assert shown == [("build", 1, "failed"), ("build", 2, "passed"), ("test", 1, "passed")]
    assert [step["failure"] for step in answered(ctx)["steps"]] == ["the build broke", None, None]


@then("each shows how long it took and, where the factory recorded one, what it cost")
def _time_and_cost(ctx):
    shown = [(step["seconds"], step["cost_usd"]) for step in answered(ctx)["steps"]]
    assert shown == [(12.5, 0.25), (30.0, 0.5), (4.0, None)]


@then(parsers.parse('the "test" step shows the smell "{note}"'))
def _shows_the_smell(ctx, note):
    assert [step["smells"] for step in step_named(ctx, "test")] == [[{"name": "test size", "note": note}]]
    assert [step["smells"] for step in step_named(ctx, "build")] == [[], []]


@then("it shows run 8 is waiting for the operator's agreement to its plan")
def _shows_waiting(ctx):
    assert answered(ctx)["run"]["id"] == 8
    says = "Waiting for the operator's agreement to its plan."
    assert answered(ctx)["waiting"] == {"for": "agreement", "says": says}


@then("it is not found, and nothing about any run is in the reply")
def _not_found(ctx, factory):
    assert (ctx["reply"].status, answered(ctx)) == (404, {"error": "the factory holds no run 99"})
    [call] = factory.calls
    assert call[call.index("show"):] == ["show", "99", "--json", "--read-only"]


@then("it is refused, and nothing about the factory's runs is in the reply")
def _refused(ctx, factory):
    assert (ctx["reply"].status, answered(ctx)) == (403, {"error": "refused"})
    assert factory.calls == []
