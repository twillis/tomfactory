import pytest
from pytest_bdd import given, parsers, scenarios, then, when
from story_records import check_record, run_record, stage_record, step_record
from test_reading_a_runs_changes import answered, ask

scenarios("reading-a-runs-steps.feature")

STAGES = [stage_record("plan", "planner", "planning", "done", 2),
          stage_record("build", "code writer", "building", "done", 1)]


@pytest.fixture
def ctx():
    return {}


def story_step(story, step_id):
    [step] = [step for step in story["steps"] if step["id"] == step_id]
    return step


@given(parsers.parse('the factory\'s run 7 was asked "{request}"'))
def _asked(factory, request):
    factory.records[7] = run_record(7, request=request)


FACTS = 'its target is "{target}", its branch "{branch}", its kind "{kind}" and its attempt limit {limit:d}'
STEP_70 = 'its step 70, "{name}" by the code writer, was asked "{asked}" and produced the summary "{summary}"'


@given(parsers.parse(FACTS))
def _facts(factory, target, branch, kind, limit):
    factory.records[7]["run"] |= {"target": target, "branch": branch, "run_kind": kind, "attempt_limit": limit}


@given("its stages were planning by the planner, done in 2 tries, and building by the code writer, done in 1")
def _stages(factory):
    factory.records[7]["stages"] = STAGES


@given(parsers.parse(STEP_70))
def _step_70(factory, name, asked, summary):
    produced = {"summary": summary, "files_changed": ["app/bye.py"]}
    factory.records[7]["steps"].append(step_record(
        name, 1, True, "2026-12-17T10:00:00Z", "2026-12-17T10:00:30Z", 0.5, step_id=70, persona="code writer",
        asked=asked, produced=produced))


@given('step 70\'s checks were "tests_pass", which passed, and "lines_within_length", which failed with "2 lines"')
def _step_70_checks(factory):
    [step] = [step for step in factory.records[7]["steps"] if step["id"] == 70]
    step["checks"] = [check_record("tests_pass", True, False, None),
                      check_record("lines_within_length", False, True, "2 lines")]


@given(parsers.parse('its step 71, "test", run by the factory itself, produced the output "{output}"'))
def _step_71(factory, output):
    factory.records[7]["steps"].append(step_record(
        "test", 1, True, "2026-12-17T10:00:31Z", "2026-12-17T10:00:35Z", None, step_id=71, persona=None,
        kind="code", asked="", produced={"output": output, "contained": True}))


@given(parsers.parse('the workbench is started for that factory with the token "{token}"'))
def _started(ctx, start, token):
    ctx["app"] = start(token)


@when(parsers.parse("the operator chooses run {n:d}'s story"))
def _chooses_a_story(ctx, n):
    assert ask(ctx, f"/api/runs/{n}/story?token=s3cret").status == 200


@when(parsers.parse("the operator chooses step {s:d} of run {n:d}"))
def _chooses_a_step(ctx, s, n):
    assert ask(ctx, f"/api/runs/{n}/steps/{s}?token=s3cret").status == 200


@when("the page is asked for step 99 of run 7")
def _asked_for_step_99(ctx):
    ask(ctx, "/api/runs/7/steps/99?token=s3cret")


@when("the page is asked for step 70 of run 7 without a token")
def _asked_without_a_token(ctx):
    ask(ctx, "/api/runs/7/steps/70")


@then('it shows run 7\'s target "/work/app", branch "factory/7-farewell", kind "change" and attempt limit 3')
def _shows_facts(ctx):
    run = answered(ctx)["run"]
    assert (run["target"], run["branch"], run["kind"], run["attempt_limit"]) == ("/work/app", "factory/7-farewell",
                                                                                "change", 3)


@then("it shows when run 7 started and when it ended")
def _shows_started_and_ended(ctx):
    run = answered(ctx)["run"]
    assert (run["started"], run["ended"]) == ("2026-12-17T09:00:00+00:00", "2026-12-17T11:00:00+00:00")


@then("the stages are shown in order: planning by the planner, done in 2 tries; building by the code writer, done in 1")
def _shows_stages(ctx):
    assert answered(ctx)["stages"] == [
        {"name": "plan", "by": "planner", "group": "planning", "state": "done", "tries": 2},
        {"name": "build", "by": "code writer", "group": "building", "state": "done", "tries": 1},
    ]


@then('step 70 shows "tests_pass" passed')
def _shows_passed_check(ctx):
    check = story_step(answered(ctx), 70)["checks"][0]
    assert check == {"name": "tests_pass", "passed": True, "smell": False, "note": None}


@then('step 70 shows "lines_within_length" failed, with "2 lines"')
def _shows_failed_check(ctx):
    check = story_step(answered(ctx), 70)["checks"][1]
    assert check == {"name": "lines_within_length", "passed": False, "smell": True, "note": "2 lines"}


@then('it shows step 70 was "build" by the code writer, asked "# Task: build it"')
def _shows_step_70(ctx):
    step = answered(ctx)
    shown = (step["id"], step["name"], step["persona"], step["asked"])
    assert shown == (70, "build", "code writer", "# Task: build it")


@then('it shows step 70 produced the summary "Built /bye."')
def _shows_step_70_produced(ctx):
    assert answered(ctx)["produced"]["summary"] == "Built /bye."


@then("it shows step 70's checks as the story does")
def _shows_checks_as_the_story(ctx):
    detail = answered(ctx)
    story = ask(ctx, "/api/runs/7/story?token=s3cret")
    assert story.status == 200
    assert len(detail["checks"]) == 2
    assert story_step(answered(ctx), 70)["checks"] == detail["checks"]


@then("it shows step 71 was asked nothing")
def _shows_step_71_asked_nothing(ctx):
    assert (answered(ctx)["asked"], answered(ctx)["persona"]) == ("", None)


@then('it shows step 71 produced the output "3 passed"')
def _shows_step_71_output(ctx):
    assert answered(ctx)["produced"]["output"] == "3 passed"


@then("it is not found, and nothing about any step is in the reply")
def _not_found(ctx):
    assert (ctx["reply"].status, answered(ctx)) == (404, {"error": "no step 99 among run 7's steps"})


@then("it is refused, and nothing about the factory's runs is in the reply")
def _refused(ctx, factory):
    assert (ctx["reply"].status, answered(ctx)) == (403, {"error": "refused"})
    assert factory.calls == []
    assert ask(ctx, "/api/runs/7/steps/70?token=s3cret").status == 200  # the same step, with the token, is answered
