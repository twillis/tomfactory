import json
from subprocess import CalledProcessError

import pytest
from conftest import FakeFactory
from story_records import PROMPT, check_record, run_record, step_record

from workbench.errors import NotFound
from workbench.factory import Factory

START, THREE_LATER = "2026-12-17T10:00:00Z", "2026-12-17T10:00:03Z"


def story(start, factory, **record):
    factory.records[7] = run_record(7) | record
    reply = start("s3cret").answer("/api/runs/7/story?token=s3cret")
    assert reply.status == 200
    return json.loads(reply.body)


def plan(version, decision="agreed", comment=None):
    return {"version": version, "text": f"# Plan {version}\n", "decision": decision, "comment": comment,
            "created_at": START}


@pytest.mark.fr("WB-25")
@pytest.mark.parametrize(("decision", "settled"), [
    ("pending", "proposed, not yet settled"),
    ("agreed", "agreed"),
    ("approved", "approved"),
    ("revised", "sent back"),
    ("stale", "replanned, as the codebase had moved on"),
    ("abandoned", "abandoned"),
    ("superseded", "agreed, with notes taken into the next version"),     # agreed with notes taken (2026-12-24)
    ("put aside", "put aside"),  # a decision the workbench does not know is shown as the factory gave it
])
def test_each_plan_version_says_how_it_was_settled_in_plain_words(start, factory, decision, settled):
    [shown] = story(start, factory, plans=[plan(1, decision)])["plans"]
    assert shown["settled"] == settled


@pytest.mark.fr("WB-25")
def test_plans_are_shown_newest_first_whatever_order_the_factory_gives(start, factory):
    plans = story(start, factory, plans=[plan(2), plan(3), plan(1)])["plans"]
    assert [shown["version"] for shown in plans] == [3, 2, 1]


@pytest.mark.fr("WB-25")
@pytest.mark.parametrize(("passed", "started_at", "ended_at", "result", "seconds"), [
    (True, START, THREE_LATER, "passed", 3.0),
    (False, START, THREE_LATER, "failed", 3.0),
    (False, START, None, "going", None),  # a step not yet ended is going, never failed
    (False, None, None, "going", None),
])
def test_a_step_says_whether_it_passed_failed_or_is_going_and_how_long_it_took(
        start, factory, passed, started_at, ended_at, result, seconds):
    [step] = story(start, factory, steps=[step_record("build", 1, passed, started_at, ended_at, None)])["steps"]
    assert (step["result"], step["seconds"]) == (result, seconds)


@pytest.mark.fr("WB-25")
@pytest.mark.parametrize(("smell", "passed", "shown"), [
    (True, False, True),
    (True, True, False),
    (False, False, False),
    (False, True, False),
    (None, False, False),       # recorded before smells were marked: no `smell` at all
])
def test_only_a_check_marked_as_a_smell_that_did_not_pass_is_shown_as_a_smell(start, factory, smell, passed, shown):
    checks = [check_record("test size", passed, smell, "320 lines")]
    if smell is None:
        del checks[0]["smell"]
    [step] = story(start, factory, steps=[step_record("test", 1, True, START, THREE_LATER, 0.1, checks)])["steps"]
    assert step["smells"] == ([{"name": "test size", "note": "320 lines"}] if shown else [])


SAYS = "Waiting for answers."


@pytest.mark.fr("WB-25")
@pytest.mark.parametrize(("waiting", "shown"), [
    (None, None),
    ({"for": "answers", "short": "answers", "says": SAYS}, {"for": "answers", "says": SAYS}),
    ({"for": "paused", "short": "paused by you", "says": None}, {"for": "paused", "says": "paused by you"}),
    ({"for": "paused"}, {"for": "paused", "says": "paused"}),
])
def test_what_a_run_waits_for_is_in_the_factory_s_own_words_where_it_gives_them(start, factory, waiting, shown):
    assert story(start, factory, waiting=waiting)["waiting"] == shown


@pytest.mark.fr("WB-25")
def test_a_question_not_yet_answered_is_shown_without_an_answer(start, factory):
    question = {"question": "Which route?", "answer": None, "answered_by": None, "asked_by": "planner",
                "asked_at": START, "answered_at": None, "round": 1, "step": "plan"}
    shown = story(start, factory, questions=[question])["questions"]
    assert shown == [{"question": "Which route?", "answer": None, "answered_by": None}]


@pytest.mark.fr("WB-25")
def test_no_prompt_reply_or_field_the_workbench_does_not_name_reaches_the_reply(start, factory):
    checks = [check_record("test size", False, True, "320 lines")]
    shown = story(start, factory, steps=[step_record("test", 1, False, START, THREE_LATER, 0.1, checks)])
    assert PROMPT not in json.dumps(shown)
    assert set(shown) == {"run", "waiting", "plans", "questions", "stages", "steps"}
    assert set(shown["run"]) == {"id", "asked", "state", "outcome", "reason", "target", "branch", "kind",
                                 "attempt_limit", "started", "ended", "cost_usd"}
    [step] = shown["steps"]
    assert set(step) == {"id", "name", "persona", "attempt", "result", "failure", "seconds", "cost_usd", "checks",
                         "smells"}
    assert [set(check) for check in step["checks"]] == [{"name", "passed", "smell", "note"}]


@pytest.mark.fr("WB-25")
@pytest.mark.parametrize(("ended_at", "shown"), [
    ("2026-12-17T11:00:00Z", "2026-12-17T11:00:00+00:00"),
    (None, None),  # still running
])
def test_a_run_s_end_is_shown_in_iso_8601_or_as_null_while_it_runs(start, factory, ended_at, shown):
    assert story(start, factory, run=run_record(7, ended_at=ended_at)["run"])["run"]["ended"] == shown


@pytest.mark.fr("WB-38")
@pytest.mark.parametrize(("costs", "total"), [
    ([1.20, 0.25, 0.30], 1.75),
    ([1.20, None, 0.30], 1.50),  # a step with no recorded cost is skipped, as the factory's own total skips it
    ([None], None),  # no priced step: no total at all, never $0.00
    ([], None),
])
def test_a_run_s_cost_is_the_sum_of_its_priced_steps_and_none_when_no_step_is_priced(tmp_path, costs, total):
    steps = [step_record("build", n, True, START, THREE_LATER, cost, step_id=n) for n, cost in enumerate(costs, 1)]
    held = FakeFactory([], {7: run_record(7) | {"steps": steps}})
    expected = None if total is None else pytest.approx(total)
    assert Factory(tmp_path, run_command=held).run_story(7).cost_usd == expected


def commands(tmp_path):
    uv_run = ["uv", "run", "--project", str(tmp_path / "factory"), "python", "-m", "factory"]
    return [[*uv_run, "show", "7", "--json", "--read-only"]]


@pytest.mark.fr("WB-7")
@pytest.mark.fr("WB-24")
def test_a_story_reads_only_the_show_command_once(start, factory, tmp_path):
    story(start, factory)
    assert factory.calls == commands(tmp_path)


UV_SAYS = "warning: `VIRTUAL_ENV=/elsewhere` does not match the project environment path `.venv`\nBuilt factory\n"


@pytest.mark.fr("WB-6")
@pytest.mark.parametrize(("returncode", "stderr", "raised"), [
    (1, "factory: the database is locked\n", CalledProcessError),
    (2, "factory: there is no run 7\n", CalledProcessError),  # the words, but not show's refusal's exit code
    (1, "factory: there is no run 70\n", CalledProcessError),  # another run's refusal
    (1, UV_SAYS + "factory: there is no run 7\n", NotFound),  # the refusal is the last line, after uv's own
])
def test_only_show_s_own_refusal_of_the_run_is_not_found_and_any_other_failure_is_raised_as_it_was(
        tmp_path, returncode, stderr, raised):
    def failing(args):
        raise CalledProcessError(returncode, args, output="", stderr=stderr)

    with pytest.raises(raised) as caught:
        Factory(tmp_path, run_command=failing).run(7)
    if raised is NotFound:
        assert str(caught.value) == "the factory holds no run 7"
    else:
        assert caught.value.returncode == returncode


def step_reply(start, factory, step_id, *steps):
    factory.records[7] = run_record(7)
    factory.records[7]["steps"] = list(steps)
    reply = start("s3cret").answer(f"/api/runs/7/steps/{step_id}?token=s3cret")
    return reply.status, json.loads(reply.body)


@pytest.mark.fr("WB-27")
def test_a_step_s_reply_holds_its_named_fields_and_not_its_tokens_or_a_check_s_output(start, factory):
    checks = [check_record("test size", False, True, "320 lines")]
    step = step_record("build", 1, True, START, THREE_LATER, 0.1, checks, step_id=70, asked="# Asked",
                       produced={"summary": "done"})
    status, shown = step_reply(start, factory, 70, step)
    assert status == 200
    assert set(shown) == {"id", "name", "persona", "attempt", "result", "seconds", "cost_usd", "failure", "checks",
                          "asked", "produced"}
    assert PROMPT not in json.dumps(shown)


@pytest.mark.fr("WB-27")
@pytest.mark.parametrize(("step_id", "attempt"), [(70, 1), (71, 2)])
def test_a_step_is_found_by_its_id_not_its_name(start, factory, step_id, attempt):
    tries = [step_record("build", 1, False, START, THREE_LATER, 0.1, step_id=70),
             step_record("build", 2, True, START, THREE_LATER, 0.1, step_id=71)]
    status, shown = step_reply(start, factory, step_id, *tries)
    assert (status, shown["id"], shown["attempt"]) == (200, step_id, attempt)


@pytest.mark.fr("WB-27")
def test_a_step_of_another_run_is_not_found_among_this_run_s_steps(start, factory):
    factory.runs.insert(0, factory.runs[0] | {"id": 8})
    factory.records[8] = run_record(8)
    factory.records[8]["steps"] = [step_record("build", 1, True, START, THREE_LATER, 0.1, step_id=80)]
    status, shown = step_reply(start, factory, 80, step_record("build", 1, True, START, THREE_LATER, 0.1, step_id=70))
    assert (status, shown) == (404, {"error": "no step 80 among run 7's steps"})


@pytest.mark.fr("WB-7")
@pytest.mark.fr("WB-27")
def test_a_step_reads_only_the_show_command_once(start, factory, tmp_path):
    status, _ = step_reply(start, factory, 70, step_record("build", 1, True, START, THREE_LATER, 0.1, step_id=70))
    assert status == 200
    assert factory.calls == commands(tmp_path)


@pytest.mark.fr("WB-27")
def test_the_page_has_a_place_for_a_step_and_asks_for_it(start):
    page = start("s3cret").answer("/?token=s3cret").body
    assert b'id="step"' in page
    assert b"/steps/" in page
    assert b"innerHTML" not in page


@pytest.mark.fr("WB-26")
def test_the_page_has_a_place_for_the_story_asks_for_it_and_draws_nothing_as_html(start):
    page = start("s3cret").answer("/?token=s3cret").body
    assert b'id="story"' in page
    assert b"/story" in page
    assert b"innerHTML" not in page
