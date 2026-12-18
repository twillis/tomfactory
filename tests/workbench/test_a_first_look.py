import json
import re

import pytest
from pytest_bdd import given, parsers, scenarios, then, when
from test_reading_a_codebases_runs import held_run
from test_reading_a_runs_changes import ask

scenarios("a-first-look.feature")

NO_RUNS_YET = 'const NO_RUNS_YET = "The factory has no runs yet. Ask the coordinator to start one.";'
WAITS_FOR = {"answers to 2 questions": "answers", "agreement to its plan": "agreement",
             "approval of the plan it agreed to": "approval"}


def page_of(app) -> str:
    return app.answer("/?token=s3cret").body.decode()


def function_text(page: str, name: str) -> str:
    """One function of the page's script, from its first line to the brace that closes it at the same indent."""
    lines = page.splitlines()
    [first] = [index for index, line in enumerate(lines) if f"function {name}(" in line]
    indent = lines[first][:len(lines[first]) - len(lines[first].lstrip())]
    last = next(index for index in range(first + 1, len(lines)) if lines[index].rstrip() == indent + "}")
    return "\n".join(lines[first:last + 1])


def ids(reply) -> list[int]:
    return [run["id"] for run in json.loads(reply.body)["runs"]]


def runs_shown(ctx) -> dict[int, dict]:
    return {run["id"]: run for run in json.loads(ctx["runs"].body)["runs"]}


@pytest.fixture
def ctx():
    return {}


@given("a factory that has never run, so it holds no database yet")
def _never_run(factory):
    factory.runs.clear()
    factory.no_database = True


@given("the factory holds runs 1 and 2")
def _runs_1_and_2(factory):
    factory.runs[:] = [held_run(1, "/work/a"), held_run(2, "/work/a")]


@given(parsers.parse("the factory holds run 4, waiting for {what}"))
def _run_4_waiting(factory, what):
    factory.runs[:] = [held_run(4, "/work/a") | {"state": "awaiting_approval", "outcome": None}]
    factory.waiting[4] = {"for": WAITS_FOR[what], "says": f"Waiting for {what}."}


@given("the factory holds run 5, building, and run 6, accepted")
def _runs_5_and_6(factory):
    factory.runs[:] = [held_run(5, "/work/a") | {"state": "working", "outcome": None},
                       held_run(6, "/work/a") | {"state": "ended", "outcome": "accepted"}]


@given(parsers.parse('the workbench is started for that factory with the token "{token}"'))
def _started(ctx, start, token):
    ctx["app"] = start(token)


@given("the operator has opened the page")
@when("the operator opens the page")
def _opens(ctx):
    ctx["page"] = ask(ctx, "/?token=s3cret")
    ctx["runs"] = ask(ctx, "/api/runs?token=s3cret")
    ctx["codebases"] = ask(ctx, "/api/codebases?token=s3cret")


@when("the factory starts run 3")
def _starts_run_3(factory):
    factory.runs.append(held_run(3, "/work/a"))


@then("the run list is empty and says the factory has no runs yet, and to ask the coordinator to start one")
def _no_runs_yet(ctx):
    assert (ctx["runs"].status, ctx["runs"].body) == (200, b'{"runs": []}')
    page = ctx["page"].body.decode()
    assert NO_RUNS_YET in page
    shown = function_text(page, "showRuns")
    assert "answer.runs.length === 0" in shown and "NO_RUNS_YET" in shown


@then("the list of codebases is empty")
def _no_codebases(ctx):
    assert (ctx["codebases"].status, ctx["codebases"].body) == (200, b'{"codebases": []}')


@then("no error is shown")
def _no_error(ctx):
    assert [ctx[name].status for name in ("page", "runs", "codebases")] == [200, 200, 200]
    assert b"error" not in ctx["runs"].body + ctx["codebases"].body


@then("the run list shows run 3 first within 30 seconds, without the page being reloaded")
def _run_3_appears(ctx, factory):
    page = ctx["page"].body.decode()
    [seconds] = re.findall(r"const REFRESH_SECONDS = (\d+);", page)
    assert 0 < int(seconds) <= 30
    assert "setInterval(refreshLists, REFRESH_SECONDS * 1000)" in page
    refresh = function_text(page, "refreshLists")
    assert "if (refreshing) return;" in refresh
    assert "await Promise.all([showRuns(), showCodebases()]);" in refresh
    started = [line.strip() for line in page.split("// ---- Start-up.")[1].splitlines()]
    assert "refreshLists();" in started
    assert "showRuns();" not in started and "showCodebases();" not in started
    assert ids(ask(ctx, "/api/runs?token=s3cret")) == [3, 2, 1]
    # nothing but the two lists is read again: never a run's story, files or step
    assert {call[call.index("factory") + 1] for call in factory.calls} == {"status", "codebases"}


@then(parsers.parse('run 4\'s badge says "{badge}", not its state'))
def _waiting_badge(ctx, badge):
    run = runs_shown(ctx)[4]
    assert (run["stands"], run["state"]) == (badge, "awaiting_approval")
    drawn = function_text(ctx["page"].body.decode(), "runBadge")
    assert "run.stands" in drawn
    assert "badge(run.state" not in drawn and "badge(run.outcome" not in drawn


@then('run 5\'s badge says "working" and run 6\'s says "accepted"')
def _not_waiting_badges(ctx):
    shown = runs_shown(ctx)
    assert (shown[5]["stands"], shown[6]["stands"]) == ("working", "accepted")
    assert (shown[5]["waiting"], shown[6]["waiting"]) == (None, None)
    # the page's badge draws those words for a run not waiting: the outcome's badge and the still-going badge
    drawn = [line.strip() for line in function_text(ctx["page"].body.decode(), "runBadge").splitlines()]
    drawing = [line for line in drawn if "badge(" in line]
    outcome = [line for line in drawing if "OUTCOME_KINDS[run.outcome]" in line]
    going = [line for line in drawing if line.startswith("return badge(") and '"going"' in line]
    assert outcome and going
    assert all("badge(run.stands," in line for line in outcome + going), drawing


@pytest.mark.fr("WB-21")
@pytest.mark.parametrize(("function", "route"), [("showRuns", "/api/runs"), ("showCodebases", "/api/codebases")])
def test_a_list_s_error_reply_leaves_it_as_last_drawn(start, function, route):
    shown = function_text(page_of(start("s3cret")), function)
    asked = shown.index(f'await ask("{route}")')
    guard = shown.index("if (answer.error) return;")
    assert asked < guard < shown.index("list.replaceChildren()")
    assert "|| []" not in shown
