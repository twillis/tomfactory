"""Questions: an agent may ask instead of finishing. A lead answers if it can; otherwise
the question comes to the operator. Either way it is all on record (FR-061 to FR-064).
"""
import time

import pytest

from factory import cli, config, operations, workflows, engine
from factory.checks import CheckResult
from factory.operations import Refused
from factory.store import open_store
from factory.engine import Ask, StepResult, next_step
from tests.conftest import BREAKS, ARCHITECT, BUILD, DOCUMENT, drive_with, in_process, PLAN, REVIEW, WRITE_TESTS
from tests.fake_agent import FakeAgent

QUESTION = {"envelope": {"question": "Should the greeting end with an exclamation mark?"}}
LEAD_KNOWS = {"envelope": {"answer": "No. The plan says to return exactly 'hello'.", "confident": "yes"}}
LEAD_UNSURE = {"envelope": {"answer": "The documents do not say.", "confident": "no"}}
AFTER_BUILD = [BREAKS, ARCHITECT, DOCUMENT, REVIEW]


def start(target, entries):
    fake = FakeAgent(entries)
    drive_with(fake)
    run = operations.request("Add a greeting", target)
    return run, fake


def asked(result_note="Tabs or spaces?"):
    return StepResult(False, "question", CheckResult(False, result_note, name="question"))


@pytest.mark.fr("FR-061")
def test_a_question_is_one_of_the_ways_a_step_can_end():
    build = engine.get("build", workflows.STEPS)
    assert next_step(build, asked(), {"build": 1}, 3, asked={"build": 1}, sent=()) == Ask("Tabs or spaces?")
    ended = next_step(build, asked(), {"build": 3}, 3, asked={"build": 3}, sent=())     # it cannot ask for ever
    assert ended.outcome == "needs-me" and "build" in ended.reason and "Tabs or spaces?" in ended.reason
    lead = workflows.LEAD
    assert (lead.capabilities, lead.may_change, lead.may_ask) == ("read", "nothing", False)   # it answers; it cannot ask


@pytest.mark.fr("FR-061")
@pytest.mark.fr("FR-062")
@pytest.mark.fr("FR-064")
def test_the_lead_answers_and_the_step_that_asked_runs_again_with_the_answer(home, target, fake_notify):
    run, fake = start(target, [{"envelope": PLAN}, WRITE_TESTS, QUESTION, LEAD_KNOWS, BUILD, *AFTER_BUILD])
    drive_with(fake)
    run = operations.approve(run.id)
    assert run.outcome == "accepted", run.reason                        # the operator was never involved

    names = [s.name for s in open_store(home).query("steps", {"run_id": run.id})]
    assert names[4:8] == ["build", "answer_question", "build", "test"]
    lead_call, second_build = fake.calls[3], fake.calls[4]
    assert "Expertise" in lead_call["persona"] and lead_call["capabilities"] == "read"
    assert "exclamation mark" in lead_call["prompt"] and PLAN["plan"] in lead_call["prompt"]
    assert "exclamation mark" in second_build["prompt"] and "return exactly 'hello'" in second_build["prompt"]

    view = operations.show(run.id)
    assert [(q.step, q.asked_by, q.answered_by) for q in view.questions] == [("build", "code_writer", "lead")]
    assert view.questions[0].question.startswith("Should the greeting") and "exactly 'hello'" in view.questions[0].answer
    kinds = [e.kind for e in open_store(home).query("events", {"run_id": run.id})]
    assert "question" in kinds and "answer" in kinds
    assert not [title for title, _ in fake_notify if "question" in title.lower()]


@pytest.mark.fr("FR-063")
@pytest.mark.fr("FR-064")
def test_a_question_the_lead_cannot_answer_comes_to_the_operator(home, target, fake_notify):
    run, fake = start(target, [{"envelope": PLAN}, WRITE_TESTS, QUESTION, LEAD_UNSURE, BUILD, *AFTER_BUILD])
    drive_with(fake)
    run = operations.approve(run.id)

    assert (run.state, run.current_step, run.outcome) == ("awaiting_approval", "build", None)
    assert fake_notify[-1] == (f"Run {run.id}: a question for you", "Should the greeting end with an exclamation mark?")
    pending = operations.show(run.id).questions[-1]
    assert (pending.asked_by, pending.answer, pending.answered_by) == ("code_writer", None, None)
    for refused in (operations.approve, lambda r: operations.revise(r, "a comment")):
        with pytest.raises(Refused, match="question"):
            refused(run.id)

    run = operations.answer(run.id, "Yes, end it with one.")
    assert run.outcome == "accepted", run.reason
    assert "Yes, end it with one." in fake.calls[4]["prompt"]
    answered = operations.show(run.id).questions[-1]
    assert (answered.answer, answered.answered_by) == ("Yes, end it with one.", "operator")
    with pytest.raises(Refused, match="no question"):
        operations.answer(run.id, "again")


@pytest.mark.fr("FR-063")
def test_a_question_during_planning_waits_and_then_the_plan_still_needs_approval(home, target, fake_notify):
    run, fake = start(target, [QUESTION, LEAD_UNSURE, {"envelope": PLAN}])
    assert (run.state, run.current_step) == ("awaiting_approval", "plan")
    with pytest.raises(Refused, match="no plan yet"):
        operations.plan(run.id)
    with pytest.raises(Refused, match="answer"):
        operations.answer(run.id, "   ")
    drive_with(fake)
    run = operations.answer(run.id, "No exclamation mark.")
    assert (run.state, run.current_step) == ("awaiting_approval", "plan")       # now the plan itself is waiting
    assert operations.plan(run.id).text == PLAN["plan"] and not [q for q in operations.show(run.id).questions if q.answer is None]


@pytest.mark.fr("FR-061")
def test_a_step_that_only_ever_asks_ends_needs_me(home, target, fake_notify):
    run, fake = start(target, [{"envelope": PLAN}, WRITE_TESTS, QUESTION, LEAD_KNOWS, QUESTION, LEAD_KNOWS, QUESTION])
    drive_with(fake)
    run = operations.approve(run.id)
    assert run.outcome == "needs-me" and "build" in run.reason and "asked 3 questions" in run.reason
    assert len(operations.show(run.id).questions) == 3


@pytest.mark.fr("FR-062")
def test_a_lead_that_fails_or_asks_back_is_treated_as_unable_to_answer(home, target, fake_notify):
    run, fake = start(target, [{"envelope": PLAN}, WRITE_TESTS, QUESTION, {"text": "no json at all"}])
    drive_with(fake)
    run = operations.approve(run.id)
    assert (run.state, run.current_step) == ("awaiting_approval", "build")      # it came to the operator


@pytest.mark.fr("FR-061")
def test_every_agent_is_told_how_to_ask_and_given_its_earlier_answers(home, target, fake_notify):
    run, fake = start(target, [{"envelope": PLAN}, WRITE_TESTS, BUILD, *AFTER_BUILD])
    drive_with(fake)
    operations.approve(run.id)
    for call in fake.calls:
        if "Task: break what each new test claims" in call["prompt"]:          # the breaker may not ask (FR-185)
            assert '"question"' not in call["prompt"]
            continue
        assert '"question"' in call["prompt"] and "If you cannot go on" in call["prompt"]


@pytest.mark.fr("FR-064")
def test_the_command_line_shows_and_answers_questions(home, target, fake_notify, monkeypatch, capsys):
    fake = FakeAgent([{"envelope": PLAN}, WRITE_TESTS, QUESTION, LEAD_UNSURE, BUILD, *AFTER_BUILD])
    monkeypatch.setattr(operations, "launch", in_process(fake))
    assert cli.main(["request", "Add a greeting", "--target", str(target)]) == 0
    assert cli.main(["approve"]) == 0
    capsys.readouterr()
    assert cli.main(["status"]) == 0
    assert "question for you" in capsys.readouterr().out
    assert cli.main(["approve"]) == 1 and "question" in capsys.readouterr().err
    assert cli.main(["answer", "Yes, with one."]) == 0
    capsys.readouterr()
    assert cli.main(["show"]) == 0
    out = capsys.readouterr().out
    assert "Should the greeting end with an exclamation mark?" in out and "Yes, with one." in out and "operator" in out


# ---- a measurement: a fact only a running system can give (FR-100) ----

MEASURE = {"envelope": {"measure": "Does 'create extension btree_gist' succeed on the test database, and which"
                                   " PostgreSQL version is it?"}}


@pytest.mark.fr("FR-100")
def test_asking_for_a_measurement_is_a_question_that_the_lead_is_not_asked():
    build = engine.get("build", workflows.STEPS)
    assert engine.question_in(build, MEASURE["envelope"]) == MEASURE["envelope"]["measure"]
    assert engine.asks_to_measure(MEASURE["envelope"]) and not engine.asks_to_measure(QUESTION["envelope"])
    assert engine.question_in(workflows.LEAD, MEASURE["envelope"]) is None          # the lead cannot ask either way
    measure = StepResult(False, "question", CheckResult(False, "Which version?", name="measure"))
    assert next_step(build, measure, {"build": 1}, 3, asked={"build": 1},
                     sent=()) == Ask("Which version?", measure=True)
    assert next_step(build, asked(), {"build": 1}, 3, asked={"build": 1},
                     sent=()) == Ask("Tabs or spaces?", measure=False)
    ended = next_step(build, measure, {"build": 3}, 3, asked={"build": 3}, sent=())
    assert ended.outcome == "needs-me"         # it cannot ask for ever


@pytest.mark.fr("FR-100")
def test_a_measurement_comes_straight_to_whoever_drives_the_run_and_its_answer_goes_back(home, target, fake_notify):
    run, fake = start(target, [{"envelope": PLAN}, WRITE_TESTS, MEASURE, BUILD, *AFTER_BUILD])     # no lead is scripted
    drive_with(fake)
    run = operations.approve(run.id)

    assert (run.state, run.current_step, run.outcome) == ("awaiting_approval", "build", None)
    assert fake_notify[-1] == (f"Run {run.id}: a measurement is asked for", MEASURE["envelope"]["measure"])
    names = [s.name for s in open_store(home).query("steps", {"run_id": run.id})]
    assert "answer_question" not in names
    with pytest.raises(Refused, match="question"):
        operations.approve(run.id)

    run = operations.answer(run.id, "It succeeds. PostgreSQL 18.6.")
    assert run.outcome == "accepted", run.reason
    assert "It succeeds. PostgreSQL 18.6." in fake.calls[3]["prompt"]
    asked_for = operations.show(run.id).questions[-1]
    assert (asked_for.asked_by, asked_for.answer) == ("code_writer", "It succeeds. PostgreSQL 18.6.")


@pytest.mark.fr("FR-100")
def test_every_agent_is_told_it_may_ask_for_a_measurement_and_the_orchestrator_how_to_answer(home, target, fake_notify):
    run, fake = start(target, [{"envelope": PLAN}, WRITE_TESTS, BUILD, *AFTER_BUILD])
    drive_with(fake)
    operations.approve(run.id)
    for call in fake.calls:
        if "Task: break what each new test claims" in call["prompt"]:          # the breaker may not ask (FR-185)
            continue
        assert '"measure"' in call["prompt"] and "only a running system can give" in call["prompt"]
    playbook = (config.PACKAGE_DIR.parent / "orchestrator" / "playbook.md").read_text()
    for says in ("a measurement is asked for", "Write the command yourself", "a decision"):
        assert says in playbook


@pytest.mark.fr("FR-100")
def test_the_command_line_says_a_measurement_is_asked_for(home, target, fake_notify, monkeypatch, capsys):
    fake = FakeAgent([{"envelope": PLAN}, WRITE_TESTS, MEASURE, BUILD, *AFTER_BUILD])
    monkeypatch.setattr(operations, "launch", in_process(fake))
    assert cli.main(["request", "Add a greeting", "--target", str(target)]) == 0
    assert cli.main(["approve"]) == 0
    capsys.readouterr()
    assert cli.main(["status"]) == 0
    out = capsys.readouterr().out
    assert "a measurement is asked for" in out and "question for you" not in out


@pytest.mark.fr("FR-105")
@pytest.mark.parametrize("delay", [0, 0.01], ids=["idle machine", "busy machine"])
def test_measurements_the_operator_answers_do_not_use_up_a_steps_attempts(home, target, fake_notify, monkeypatch,
                                                                           delay):
    """target_a run 68: a planner that asked once and was sent back once had no attempts left for a fix. On a busy
    machine the question is recorded milliseconds after its step's record ends (run 217's baseline, 2026-12-10)."""
    from factory import records
    record_question = records.ask

    def ask_late(*args, **kwargs):          # the question reaches the record `delay` seconds after its step ends
        time.sleep(delay)
        return record_question(*args, **kwargs)

    monkeypatch.setattr(records, "ask", ask_late)
    run, fake = start(target, [{"envelope": PLAN}, WRITE_TESTS, MEASURE, MEASURE, MEASURE, BUILD, *AFTER_BUILD])
    drive_with(fake)
    run = operations.approve(run.id)
    for answer in ("18.6", "it succeeds", "the index is used"):
        assert run.state == "awaiting_approval", run.reason
        run = operations.answer(run.id, answer)
    assert run.outcome == "accepted", run.reason


@pytest.mark.fr("FR-108")
def test_tests_written_before_a_measurement_still_count_when_the_test_writer_keeps_them(home, target, fake_notify):
    """target_a run 79: the test writer wrote its tests, asked for a measurement and, answered, kept them as they
    were. Each attempt counted only what it changed itself, so `tests_added` failed it until it had no attempts."""
    wrote_then_asked = {**MEASURE, "files": WRITE_TESTS["files"]}
    kept = {"envelope": WRITE_TESTS["envelope"]}                       # changes nothing: the tests are already there
    run, fake = start(target, [{"envelope": PLAN}, wrote_then_asked, kept, BUILD, *AFTER_BUILD])
    drive_with(fake)
    run = operations.approve(run.id)
    run = operations.answer(run.id, "It succeeds. PostgreSQL 18.6.")
    assert run.outcome == "accepted", run.reason
    attempts = [s for s in open_store(home).query("steps", {"run_id": run.id}) if s.name == "write_tests"]
    assert [(s.failure, s.passed) for s in attempts] == [("question", False), (None, True)]


@pytest.mark.fr("FR-108")
def test_work_an_attempt_left_still_counts_when_a_check_sends_the_step_back(home, target, fake_notify):
    """The same, after a check: the tests stand, only the edge cases were missing, and the next attempt adds them."""
    no_edge_cases = {"envelope": {**WRITE_TESTS["envelope"], "edge_cases": []}, "files": WRITE_TESTS["files"]}
    run, fake = start(target, [{"envelope": PLAN}, no_edge_cases, {"envelope": WRITE_TESTS["envelope"]}, BUILD,
                               *AFTER_BUILD])
    drive_with(fake)
    run = operations.approve(run.id)
    assert run.outcome == "accepted", run.reason
    attempts = [s for s in open_store(home).query("steps", {"run_id": run.id}) if s.name == "write_tests"]
    assert [s.passed for s in attempts] == [False, True]


@pytest.mark.fr("FR-108")
def test_a_step_the_run_comes_to_afresh_counts_only_its_own_change(home, target, fake_notify):
    """The build after the test writer is a new step: the tests the test writer left are not the build's."""
    run, fake = start(target, [{"envelope": PLAN}, WRITE_TESTS, BUILD, *AFTER_BUILD])
    drive_with(fake)
    run = operations.approve(run.id)
    assert run.outcome == "accepted", run.reason
    store = open_store(home)
    build = next(s for s in store.query("steps", {"run_id": run.id}) if s.name == "build")
    started = store.query("events", {"run_id": run.id, "step_id": build.id, "kind": "step_start"})[0]
    assert started.payload["dirty_before"] == {} and started.payload["head"]


@pytest.mark.fr("FR-108")
def test_a_finding_about_the_database_comes_back_as_a_measurement_not_a_comment():
    """target_a run 79: the builder found `[2026-01-01,` read as a day and left it in a test comment; amend_plan
    (since FR-119 the planner in the dialogue) left a measurement to the orchestrator; and the plan had measured a cast
    it did not send."""
    prompts = config.PACKAGE_DIR.parent / "prompts"
    for name in ("dialogue_planner", "build", "mend_tests"):
        assert "ask for it to be measured" in (prompts / f"{name}.md").read_text(), name
    assert "measured another statement than the one the plan sends" in (prompts / "dialogue_check.md").read_text()


# ---- a step's questions, not its rejections, count toward "still asking" (FR-183) ----

@pytest.mark.fr("FR-183")
@pytest.mark.parametrize("asked_so_far, attempts, ends", [
    ({"review": 1}, {"review": 3}, False),     # a first question on the last attempt is answered, not refused
    ({"review": 3}, {"review": 1}, True),      # its third question ends it, whatever its attempts
])
def test_only_a_steps_own_questions_end_it_as_still_asking(asked_so_far, attempts, ends):
    review = engine.get("review", workflows.STEPS)
    then = next_step(review, asked("Which build?"), attempts, 3, asked=asked_so_far, sent=())
    if not ends:
        assert then == Ask("Which build?")
    else:
        assert then.outcome == "needs-me" and "review" in then.reason and "Which build?" in then.reason
        assert "waits for an answer" in then.reason and "factory answer" in then.reason


@pytest.mark.fr("FR-183")
@pytest.mark.parametrize("answered_by, before_a_send_back, counts", [
    (None, False, 1),                # still waiting
    ("lead", False, 1),              # the lead's answer counts, so a step that only asks still ends
    ("operator", False, 0),
    ("orchestrator", False, 0),
    ("lead", True, 0),               # asked before the operator last sent the work back
])
def test_which_questions_count_toward_the_limit(home, answered_by, before_a_send_back, counts):
    from factory import records
    gw = open_store(home)
    run = gw.insert("runs", {"request": "r", "target": "/t", "base_commit": "c", "state": "working",
                             "created_at": "2026-12-13T00:00:00.000Z"})
    asked_now = records.ask(gw, run.id, "review", "reviewer", "Which build?")
    if answered_by:
        records.answer(gw, asked_now.id, "this one", answered_by)
    if before_a_send_back:
        time.sleep(0.01)
        batch = records.ask(gw, run.id, "dialogue_planner", "planner", "Which order?", round=1)
        records.answer(gw, batch.id, "this order", "operator")
    assert records.questions_counted(gw, run.id, "review") == counts
