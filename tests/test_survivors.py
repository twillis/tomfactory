"""A test that still passes with what it claims broken sends the run to the test writer, once, to strengthen it; and
in converge, so does a Then step whose glue asserts less than its sentence (FR-185, FR-175: the operator's "A",
2026-12-18, after seven runs of the breaks as advice). A break that proved nothing never sends a run back."""
import pytest

from factory import checks, engine, workflows
from factory.engine import CheckResult, Rework, Run, StepResult
from factory.store import Row
from tests.conftest import BREAKS, names, record, script

SURVIVOR = {"test": "tests.test_hello::test_greets in hello.py", "break": "'hello' -> 'hullo'",
            "why": "it would greet wrongly"}
STRENGTHENED = {"envelope": {"summary": "test_greets now compares the whole greeting",
                             "strengthened": ["tests/test_hello.py"]}}


def breaks_that_survive(times):
    """The break check as a test that survives its break `times` passes running, then is caught."""
    passes = []

    def tried(ctx):
        passes.append(1)
        if len(passes) <= times:
            return CheckResult(False, "1 breaks tried: 0 caught, 1 survived", name=checks.BREAKS_CHECK,
                               survived=[SURVIVOR])
        return CheckResult(True, "1 breaks tried: 1 caught, 0 survived", name=checks.BREAKS_CHECK, survived=[])
    return tried


@pytest.mark.fr("FR-185")
@pytest.mark.parametrize("times, then", [(1, "caught after strengthening"), (2, "survives again: told, not chased")],
                         ids=["caught the second time", "survives twice"])
def test_a_test_that_survives_its_break_is_strengthened_once_and_the_run_goes_on(cycle, monkeypatch, times, then):
    monkeypatch.setitem(checks.REGISTRY, checks.BREAKS_CHECK, breaks_that_survive(times))
    run, fake, store, _ = cycle(script(propose_breaks=[BREAKS, STRENGTHENED, BREAKS]))
    assert run.outcome == "accepted", run.reason
    assert names(store, run)[5:] == ["test", "propose_breaks", "try_breaks", "check_survivors", "strengthen_tests",
                                     "test", "propose_breaks", "try_breaks", "check_survivors", "check_scenario_breaks",
                                     "architecture_review", "document", "review", "finish"]
    strengthen = next(call for call in fake.calls if call["prompt"].startswith("# Task: strengthen"))
    assert strengthen["persona"].startswith("# Test writer")
    assert all(part in strengthen["prompt"] for part in ("test_greets", "'hello' -> 'hullo'", "it would greet"))
    assert record(store, run, "check_survivors").passed is (times == 1)


class Records:
    """The factory's records as `no_test_survived` reads them: the latest try_breaks step's checks, if any."""

    def __init__(self, *checks_of_try_breaks):
        self.steps = [Row(checks=found) for found in checks_of_try_breaks]

    def query(self, table, where=None, order=None, limit=None):
        assert (table, where["name"], order) == ("steps", "try_breaks", "-id")
        return self.steps[::-1][:limit]


def breaks_check(survived):
    return [{"name": checks.BREAKS_CHECK, "note": "", "survived": survived}]


@pytest.mark.fr("FR-185")
@pytest.mark.parametrize("records, passed, says", [
    (Records(), True, "no test held"),
    (Records(breaks_check([])), True, "no test held"),
    (Records(breaks_check(None)), True, "no test held"),        # a record from before survivors were kept
    (Records(breaks_check([SURVIVOR])), False, "test_greets in hello.py: still passes with 'hello' -> 'hullo'"),
    (Records(breaks_check([SURVIVOR]), breaks_check([])), True, "no test held"),   # the latest pass decides
], ids=["no breaks tried", "none survived", "an older record", "one survived", "caught the second time"])
def test_only_a_test_that_survived_its_latest_break_fails_the_survivor_check(records, passed, says):
    context = checks.CheckContext(run=Row(id=1), step=None, checkout=None, target_config=None, changed=set(),
                                  envelope=None, before="", store=records)
    result = checks.get("no_test_survived")(context)
    assert result.passed is passed and says in result.note, result.note


@pytest.mark.fr("FR-175")
@pytest.mark.fr("FR-185")
@pytest.mark.parametrize("step, verdict, attempts, sent, goes_to", [
    ("check_survivors", None, {}, (), Run("strengthen_tests")),
    ("check_survivors", None, {"strengthen_tests": 1}, (), Run("check_scenario_breaks", left="check_survivors")),
    ("converge", "weak_then", {}, (), Run("strengthen_tests")),
    # break-hunting's strengthening does not use up the final review's own send-back (2026-12-24)
    ("converge", "weak_then", {"strengthen_tests": 1}, (), Run("strengthen_tests")),
    ("converge", "weak_then", {"strengthen_tests": 2}, ("weak_then",), Run("retro", left="converge")),
], ids=["a survivor", "a survivor again", "a weak Then step", "a weak Then step after break-hunting",
        "a weak Then step again"])
def test_a_survivor_or_a_weak_then_step_goes_to_the_test_writer_once_a_run(step, verdict, attempts, sent, goes_to):
    entry = engine.get(step, workflows.SPRINT_STEPS)
    failed = StepResult(False, "check", CheckResult(False, "test_greets is weak", name="verdict"), verdict=verdict)
    assert engine.next_step(entry, failed, attempts, limit=3, asked={}, sent=sent) == goes_to


@pytest.mark.fr("FR-185")
@pytest.mark.parametrize("table", [workflows.STEPS, workflows.SPEC_KIT_STEPS, workflows.SPRINT_STEPS],
                         ids=["change", "spec kit", "sprint"])
def test_the_test_writer_strengthens_only_tests_and_its_work_is_tested_and_broken_again(table):
    strengthen = engine.get("strengthen_tests", table)
    assert (strengthen.persona, strengthen.may_change, strengthen.on_pass) == ("test_writer", "tests", "test")
    assert engine.get("check_survivors", table).on_fail == Rework("strengthen_tests", at_most=1,
                                                                  then="check_scenario_breaks")
    assert "strengthen_tests" not in [entry.name for entry in engine.main_path(table)]     # reached only by a route
