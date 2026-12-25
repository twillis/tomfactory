"""A break runs only the tests that judge it, and converge's send-back is its own (FR-185, FR-059): the glue of
scenarios 1, 2, 3 and 5 of features/trying-breaks-quickly.feature, made on main before run 270's approval (the
operator's "Do both" to Q788), so the baseline runs them and the run binds scenario 4 alone. Each test carries its
markers here as well as in tests/scenario_requirements.py's SCENARIOS, as tests/test_breaking_a_guard_scenario.py does.

Scenarios 1 to 3 run the break check over a real checkout and a real pytest, as tests/test_breaks.py does, with the
red command watched to see which test files each break ran. Scenario 5 writes step records to a store and asks the
engine what follows converge, with the inputs the carrier reads from them."""
import dataclasses
import itertools

import pytest
from pytest_bdd import given, scenario, then, when

from factory import carrier, checks, config, engine, operations, records, workflows
from factory.checks import CheckContext
from factory.engine import CheckResult, Run, Step, StepResult
from factory.store import Row, open_store
from factory.workspace import Workspace
from tests.conftest import commit_files, git
from tests.test_breaks import NARROWED, SCENARIOS, Records, WithBreaks, a_break

FEATURE = "trying-breaks-quickly.feature"
B, C, GLUE = "tests/test_b.py", "tests/test_c.py", "tests/test_glue.py"
SCENARIO = "features/x.feature: Two doubles to four"
CALC = "def double(x):\n    return x * 2\n\n\ndef triple(x):\n    return x * 3\n"
X_FEATURE = "Feature: Doubling\n\n  Scenario: Two doubles to four\n    Then two doubles to four\n"
FILES = {
    "calc.py": CALC,
    "features/x.feature": X_FEATURE,
    B: "from calc import double\n\n\ndef test_y():\n    assert double(2) == 4\n",
    C: "from calc import triple\n\n\ndef test_z():\n    assert triple(1) == 3\n",
    GLUE: ("from pytest_bdd import scenario, then\n\nfrom calc import double\n\n"
           "FEATURE = \"../features/x.feature\"\n\n\n"
           "@scenario(FEATURE, 'Two doubles to four')\ndef test_doubling():\n    pass\n\n\n"
           "@then('two doubles to four')\ndef _():\n    assert double(2) == 4\n"),
}
BASELINE = Row(checks=[{"name": "baseline", "known": [], "scenarios": []}])    # nothing there before
SETTINGS = {**NARROWED, **SCENARIOS}        # pytest-bdd loaded, and its Cucumber report read


@pytest.mark.fr("FR-185")
@scenario(FEATURE, "A break runs its own test's file and the operator's scenarios, not the run's other test files")
def test_a_break_runs_its_own_tests_file_and_the_operators_scenarios():
    pass


@pytest.mark.fr("FR-185")
@pytest.mark.fr("FR-194")
@scenario(FEATURE, "A scenario that fails under another test's break still counts as fallen under a break")
def test_a_scenario_that_fails_under_another_tests_break_still_counts():
    pass


@pytest.mark.fr("FR-185")
@scenario(FEATURE, "A break whose test cannot be traced to one of the run's test files runs them all, as today")
def test_a_break_whose_test_cannot_be_traced_runs_them_all():
    pass


@pytest.mark.fr("FR-059")
@scenario(FEATURE, "Unbuilt work converge finds a second time is left for the review")
def test_unbuilt_work_found_a_second_time_is_left_for_the_review():
    pass


@pytest.fixture
def ctx():
    return {}


# --- scenarios 1 to 3: which test files a break runs

@pytest.fixture
def tried(tmp_path, monkeypatch):
    """Tries `breaks` over a checkout whose run changed calc.py and the three test files; gives the check's result,
    each break's test files as the red command was given them, and the context the check read."""
    def run(breaks):
        ignored = config.DEFAULT_GITIGNORE + "red-report.xml\nscenarios.json\n"
        target = commit_files(operations.init_target(tmp_path / "target"), {".gitignore": ignored})
        checkout = Workspace.create(target, tmp_path / "ws", "factory/1-quick", git(target, "rev-parse", "HEAD"))
        commit_files(checkout.path, FILES)
        settings = dataclasses.replace(config.read_target_config(target, checkout.base_commit), **SETTINGS)
        store = Records(breaks=breaks)
        store.steps["baseline"] = [BASELINE]
        context = CheckContext(run=store.run, step=Step("try_breaks", "code", on_pass="architecture_review"),
                               checkout=checkout, target_config=settings, changed=set(), envelope=None, before="",
                               stderr_file=open(tmp_path / "stderr.txt", "w"), on_child=lambda group: None,
                               timeout=60, store=store)
        ran, judged = [], checks._tests_judged

        def watched(context, judge, argv):
            ran.append(sorted(arg for arg in argv if arg.startswith("tests/")))
            return judged(context, judge, argv)
        monkeypatch.setattr(checks, "_tests_judged", watched)
        return checks.get("tests_caught_breaks")(context), ran, context
    return run


@given("a run that changed three test files: one binding the operator's scenarios, and two others")
def _three_files(ctx):
    ctx["files"] = (B, C, GLUE)


@given("a break proposed for a test in one of the two others")
def _a_break_in_b(ctx):
    ctx["breaks"] = [a_break(test="tests.test_b::test_y")]


@given("a run whose bound scenario fails only under a break proposed for a test in another file")
def _fails_only_under_bs_break(ctx):
    ctx["breaks"] = [a_break(test="tests.test_c::test_z", find="x * 3", replace="x * 4"),
                     a_break(test="tests.test_b::test_y")]


@given("a break proposed for a test the factory cannot trace to one of the run's test files")
def _a_bare_name(ctx):
    ctx["breaks"] = [a_break(test="test_y")]


@when("the break is tried")
@when("the breaks are tried")
def _try(ctx, tried):
    ctx["result"], ctx["ran"], ctx["context"] = tried(ctx["breaks"])


@then("the tests run under it are that test's file and the file binding the operator's scenarios, not the third")
def _its_file_and_the_glue(ctx):
    assert ctx["ran"] == [[B, GLUE]], ctx["ran"]


@then("the scenario is counted as having failed under a break")
def _counted(ctx):
    assert ctx["ran"] == [[C, GLUE], [B, GLUE]], ctx["ran"]
    assert ctx["result"].scenarios == [SCENARIO], ctx["result"].note
    store = WithBreaks(ctx["result"])
    judging = dataclasses.replace(ctx["context"], store=store, step=Step("check_scenario_breaks", "code",
                                                                         on_pass="architecture_review"))
    assert checks.get("scenarios_caught_breaks")(judging).passed


@then("every test file of the run runs under it")
def _all_of_them(ctx):
    assert ctx["ran"] == [[B, C, GLUE]], ctx["ran"]


# --- scenario 5: converge's send-back, counted on its own

@pytest.fixture
def store(home, monkeypatch):
    """The factory's store, with a clock that moves on a millisecond at each record, so no two start together."""
    ticks = itertools.count()
    monkeypatch.setattr(records, "now", lambda: f"2026-12-21T10:00:00.{next(ticks):03d}Z")
    return open_store(home)


def recorded(store, run_id, name, produced=None, failure=None):
    """One finished step on the run's record, as the driver leaves it."""
    step = records.start_step(store, run_id, name, "agent", "", "asked")
    checks_said = [{"name": "verdict", "passed": failure is None, "note": "unbuilt work"}]
    return records.finish_step(store, step.id, produced or {}, checks_said, failure is None, failure)


CONVERGE = engine.get("converge", workflows.SPRINT_STEPS)
REWORK = {"verdict": "rework", "unbuilt": ["the form section's filter is not read the new way"]}


@given("a run converge has already sent back to the build once")
def _sent_back_once(ctx, store):
    run = records.new_run(store, request="Build it", target="/tmp/target", base_commit="abc123")
    recorded(store, run.id, "build")
    recorded(store, run.id, "converge", REWORK, failure="check")
    recorded(store, run.id, "build")
    ctx["store"], ctx["run"] = store, run


@when("converge finds work unbuilt again")
def _found_again(ctx):
    store, run = ctx["store"], ctx["run"]
    recorded(store, run.id, "converge", REWORK, failure="check")
    carried = carrier.Carried(store, run.id, workflows.SPRINT_STEPS, *([None] * 5))
    result = StepResult(False, "check", CheckResult(False, "unbuilt work", name="verdict"), verdict="rework")
    ctx["then"] = engine.next_step(CONVERGE, result, **carrier._engine_inputs(carried, run, CONVERGE))


@then("the run goes on to the retro with the finding recorded, and the build does not run again")
def _left_for_the_review(ctx):
    assert ctx["then"] == Run("retro", left="converge"), ctx["then"]
    latest = ctx["store"].query("steps", {"run_id": ctx["run"].id, "name": "converge"})[-1]
    assert latest.produced["unbuilt"] == REWORK["unbuilt"]
