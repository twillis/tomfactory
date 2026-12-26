"""The rules, as pure functions: the workflows' properties, next_step and after_wait.

Nothing here runs an agent, a process or a database. The workflows are not copied here: the
tests state what must be true of them, so a change to a workflow is made in one place.
"""
import ast
import pathlib

import pytest

from factory import driver, workflows, engine
from factory.engine import (END_ACCEPTED, WAIT, CheckResult, End, Replan, Rework, Run, Step, StepResult, Wait,
                              after_wait, next_step)

LIMIT = 3
PASSED = StepResult(passed=True)


def failed(check="a_check", note="it failed", verdict=None):
    return StepResult(False, "check", CheckResult(False, note, name=check), verdict=verdict)


def step(name, table=workflows.STEPS):
    return engine.get(name, table)


def path_through(table):
    """The step names a run passes through when every step passes and every wait is approved."""
    names, at = [], table[0]
    while True:
        names.append(at.name)
        following = at.on_approve if at.on_pass == WAIT else at.on_pass
        if following == END_ACCEPTED:
            return names
        at = engine.get(following, table)


# ---- what must be true of every table ----

@pytest.mark.fr("FR-006")
@pytest.mark.fr("FR-037")
@pytest.mark.parametrize("table", workflows.WORKFLOWS, ids=["change", "spec-kit", "sprint", "tidy-tests", "tidy-code",
                                                  "spike", "sprint-tidy-tests", "sprint-tidy-code"])
def test_every_table_names_only_steps_checks_inputs_personas_and_prompts_that_exist(table):
    driver.validate(table)


@pytest.mark.fr("FR-002")
@pytest.mark.fr("FR-015")
@pytest.mark.parametrize("table, path", [
    (workflows.STEPS, ["plan", "baseline", "write_tests", "red", "build", "test", "propose_breaks", "try_breaks",
                       "check_survivors", "check_scenario_breaks",
                       "architecture_review",
                      "document", "review", "finish"]),
    (workflows.TIDY_TESTS, ["plan", "baseline", "tidy_tests", "test", "architecture_review", "review", "finish"]),
    (workflows.TIDY_CODE, ["plan", "baseline", "tidy_code", "test", "architecture_review", "review", "finish"]),
])
@pytest.mark.fr("FR-182")
def test_a_run_that_passes_every_step_goes_this_way(table, path):
    assert path_through(table) == path


@pytest.mark.fr("FR-043")
@pytest.mark.fr("FR-044")
@pytest.mark.fr("FR-050")
@pytest.mark.fr("FR-051")
def test_the_roles_are_kept_apart():
    by_persona = {s.name: s.persona for s in workflows.STEPS}
    assert len({by_persona["write_tests"], by_persona["build"], by_persona["review"]}) == 3
    for table in workflows.WORKFLOWS:
        for judge in (s for s in table if s.routes and s.name != "build"):
            assert (judge.capabilities, judge.may_change) == ("read", "nothing")     # a judge changes nothing
        for build in (s for s in table if s.name == "build"):       # the one step with a verdict that judges nothing:
            assert set(build.routes) == {"test_defect"} and build.routes["test_defect"].step == "mend_tests"  # FR-097
            assert step("mend_tests", table).may_change == "tests" and step("mend_tests", table).on_pass == "test"
    assert [s.name for s in workflows.STEPS if s.advisory] == ["propose_breaks", "architecture_review"]
    assert not any(s.speckit for s in workflows.STEPS)          # the plain cycle names no spec kit command
    assert all(s.inputs == () and s.envelope == {} for t in workflows.WORKFLOWS for s in t if s.kind == "code")


@pytest.mark.fr("FR-066")
@pytest.mark.parametrize("table, tidy, scope", [(workflows.TIDY_TESTS, "tidy_tests", "tests"),
                                                (workflows.TIDY_CODE, "tidy_code", "not_tests")])
def test_a_tidy_needs_no_failing_test_and_holds_one_side_still(table, tidy, scope):
    assert step(tidy, table).may_change == scope
    assert step("architecture_review", table).may_change == "docs"          # it closes backlog entries (FR-182)
    assert step("test", table).on_fail == Rework(tidy)                       # the tests must pass after
    assert step("review", table).routes == {"reject": Rework(tidy)}          # a rejection guides another try
    assert workflows.workflow_for(True, "tidy-tests") is workflows.TIDY_TESTS     # the same on a spec kit codebase
    with pytest.raises(ValueError, match="tidy-tests"):
        workflows.workflow_for(False, "rewrite-everything")


@pytest.mark.fr("FR-037")
@pytest.mark.parametrize("entry, problem", [
    (dict(name="a", kind="code", on_pass=WAIT), "approval leads"),
    (dict(name="a", kind="agent", persona="p", on_pass="b", routes={"no": End("rejected")}), "judging"),
    (dict(name="a", kind="agent", on_pass="b"), "persona"),
    (dict(name="a", kind="code", on_pass="b", may_change="everything"), "may_change"),
])
def test_an_unsound_entry_is_refused_when_it_is_written(entry, problem):
    with pytest.raises(ValueError, match=problem):
        Step(**entry)


@pytest.mark.fr("FR-037")
def test_a_table_naming_what_does_not_exist_is_refused_before_a_run_uses_it():
    broken = [Step("a", "code", on_pass="nowhere", checks=("no_such_check",)),
              Step("b", "agent", persona="nobody", on_pass="a", inputs=("no_such_input",))]
    with pytest.raises(ValueError) as refused:
        driver.validate(broken)
    for named in ("nowhere", "no_such_check", "no_such_input", "nobody", "no prompt file"):
        assert named in str(refused.value)


@pytest.mark.parametrize("make, problem", [(lambda: End("finished"), "accepted"),
                                           (lambda: StepResult(False, "oops"), "question")])
@pytest.mark.fr("FR-016")
def test_an_outcome_or_failure_outside_the_vocabulary_is_refused(make, problem):
    with pytest.raises(ValueError, match=problem):
        make()


# ---- what happens next: one table of cases over next_step ----

def ended(outcome, *words):
    return ("ended", outcome, words)


def follows(got, expected):
    """`got` is `expected`; or, for ended(...), an End with that outcome whose reason has those words."""
    if not isinstance(expected, tuple):
        return got == expected
    _, outcome, words = expected
    return isinstance(got, End) and got.outcome == outcome and bool(got.reason) and all(w in got.reason for w in words)


GEN_STOPPED = "the codebase's generator, `sh gen.sh`, was stopped at its time limit of 300 seconds"
TESTS_STOPPED = "the test command did not finish within 1800 seconds"

NEXT = [
    # (step, how it went, attempts so far, what follows)                                 requirement
    ("plan", PASSED, {}, Wait()),                                                         # FR-002
    ("build", PASSED, {}, Run("test")),                                                   # FR-015
    ("finish", PASSED, {}, ended("accepted")),                                            # FR-015
    ("baseline", failed("baseline", "already failing"), {}, ended("needs-me", "baseline", "already failing")),
    ("write_tests", failed("edge_cases_stated"), {"write_tests": 1}, Run("write_tests")),  # FR-045
    ("red", failed("tests_fail_first"), {"write_tests": 1}, Run("write_tests")),          # FR-007
    ("test", failed("tests_pass"), {"build": 1}, Run("build")),                           # FR-010
    ("test", failed("tests_pass", "test_hello"), {"build": LIMIT},                        # FR-011
     ended("needs-me", "build", "3", "test_hello")),
    ("review", failed("verdict", "no heading", verdict="reject"), {}, ended("rejected", "no heading")),   # FR-012
    ("review", failed("verdict", "accept, but broken", verdict="accept"), {"review": 1}, Run("review")),
    ("plan", StepResult(False, "malformed", CheckResult(False, "no `plan`")), {"plan": 1}, Run("plan")),
    ("plan", StepResult(False, "malformed", CheckResult(False, "no `plan`")), {"plan": LIMIT},
     ended("needs-me", "plan", "no `plan`")),
    ("build", StepResult(False, "timeout", message="900 seconds"), {}, ended("needs-me", "build", "900 seconds")),
    ("build", StepResult(False, "error", message="usage limit"), {}, ended("needs-me", "usage limit")),   # FR-016
    ("build", StepResult(False, "guard", CheckResult(False, "it changed: tests/x.py")), {},                # FR-032
     ended("needs-me", "build", "tests/x.py")),
    ("architecture_review", StepResult(False, "error", message="x"), {}, Run("document")),               # FR-049
    ("architecture_review", failed(), {}, Run("document")),                                             # FR-050
    ("architecture_review", StepResult(False, "guard", CheckResult(False, "it changed: viewer.py")), {},
     ended("needs-me", "viewer.py")),
    ("build", failed("generate", "gen exited 1", verdict="test_defect"), {}, Run("build")),          # FR-171
    ("build", failed("tests_pass", "test_x failed", verdict="test_defect"), {}, Run("mend_tests")),  # FR-097
    ("build", StepResult(False, "uncontained", message="the tests_pass check could not be contained, so it was not"
                         " run: no sandbox"), {}, ended("needs-me", "build", "could not be judged")),  # FR-171
    ("build", StepResult(False, "timeout", CheckResult(False, GEN_STOPPED, timed_out=True, name="generate"),
                         message=GEN_STOPPED), {}, ended("needs-me", "after the build step", GEN_STOPPED)),  # FR-171
    ("architecture_review", StepResult(False, "uncontained", message="the readable check could not be contained,"
                         " so it was not run: no sandbox"), {}, ended("needs-me", "could not be judged")),   # FR-171
    ("test", StepResult(False, "timeout", CheckResult(False, TESTS_STOPPED, timed_out=True, name="tests_pass")),
     {}, ended("needs-me", "after the test step", TESTS_STOPPED)),         # FR-171: the check's note names its limit
]


@pytest.mark.fr("FR-002")
@pytest.mark.fr("FR-007")
@pytest.mark.fr("FR-010")
@pytest.mark.fr("FR-011")
@pytest.mark.fr("FR-012")
@pytest.mark.fr("FR-014")
@pytest.mark.fr("FR-015")
@pytest.mark.fr("FR-016")
@pytest.mark.fr("FR-032")
@pytest.mark.fr("FR-045")
@pytest.mark.fr("FR-049")
@pytest.mark.fr("FR-050")
@pytest.mark.fr("FR-171")
@pytest.mark.parametrize("name, result, attempts, expected", NEXT)
def test_what_follows_a_step(name, result, attempts, expected):
    got = next_step(step(name), result, attempts, LIMIT, asked={}, sent=())
    assert follows(got, expected), got


@pytest.mark.fr("FR-057")
@pytest.mark.fr("FR-059")
@pytest.mark.fr("FR-105")
@pytest.mark.parametrize("verdict, attempts, sent, overrides, expected", [
    ("rework", {"build": 2}, (), {}, Run("build")),               # the build's own runs do not use up the send-back
    # found again, the work is a deviation
    ("rework", {"build": 1}, ("rework",), {}, Run("retro", left="converge")),
    ("rework", {"build": 1}, ("weak_then",), {}, Run("build")),   # another verdict's send-back does not count
    ("rework", {"build": 1}, ("rework",), {"converge": {"rework_at_most": 2}}, Run("build")),    # the codebase's cap
    ("rework", {"build": 3}, (), {}, ended("needs-me")),          # the limit holds: the fresh count is the carrier's
])
def test_a_judging_steps_verdict_chooses_its_route(verdict, attempts, sent, overrides, expected):
    table = workflows.overridden(workflows.SPEC_KIT_STEPS, overrides)
    got = next_step(step("converge", table), failed("verdict", "why", verdict), attempts, LIMIT, asked={}, sent=sent)
    assert follows(got, expected), got


@pytest.mark.fr("FR-055")
def test_a_codebase_that_uses_spec_kit_gets_a_stage_for_each_spec_kit_command():
    assert workflows.workflow_for(False, "change") is workflows.STEPS
    assert workflows.workflow_for(True, "change") is workflows.SPEC_KIT_STEPS
    assert [s.name for s in workflows.SPEC_KIT_STEPS][:5] == ["specify", "clarify", "plan", "tasks", "analyze"]


@pytest.mark.fr("FR-003")
def test_the_operators_three_decisions():
    plan = step("plan")
    assert after_wait("approve", plan) == Run("baseline")
    assert after_wait("revise", plan) == Run("plan")
    assert after_wait("abandon", plan) == End("rejected", "abandoned by operator")
    with pytest.raises(ValueError):
        after_wait("postpone", plan)


@pytest.mark.fr("FR-038")
def test_the_rules_live_in_one_place_and_do_no_input_or_output():
    package = pathlib.Path(engine.__file__).parent
    for file in package.glob("*.py"):
        defined = {node.name for node in ast.walk(ast.parse(file.read_text())) if isinstance(node, ast.FunctionDef)}
        if file.name != "engine.py":
            assert not defined & {"next_step", "after_wait"}, f"{file.name} defines a rule function"
    for file, allowed in (("engine.py", {"dataclasses", "pathlib"}), ("workflows.py", {"dataclasses", "factory.engine"})):
        tree = ast.parse((package / file).read_text())
        imported = {alias.name for node in ast.walk(tree) if isinstance(node, ast.Import) for alias in node.names}
        imported |= {node.module for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)}
        assert imported <= allowed, f"{file} must import nothing that does input or output: {imported - allowed}"


@pytest.mark.fr("FR-014")
@pytest.mark.fr("FR-016")
@pytest.mark.fr("FR-032")
@pytest.mark.parametrize("reply, failure, said", [
    (dict(timed_out=True), "timeout", "900 seconds"),
    (dict(ok=False, error="usage limit reached"), "error", "usage limit reached"),
    (dict(denials=[{"path": "/work/run/app.py"}]), "error", "/work/run/app.py"),   # retrying cannot help
    (dict(denials=[{"path": "/home/op/.ssh/id"}]), None, ""),     # outside the checkout: the guard working
    (dict(), None, ""),
])
def test_how_the_agent_programs_reply_went(reply, failure, said):
    from types import SimpleNamespace
    reply = SimpleNamespace(**{"timed_out": False, "ok": True, "error": None, "denials": [], **reply})
    result = engine.reply_failure(reply, "/work/run", 900)
    assert result.failure == failure and said in result.message


@pytest.mark.fr("FR-066")
@pytest.mark.parametrize("run_kind, told", [("change", "fail before it is built"),
                                            ("tidy-tests", "The code is held still"),
                                            ("tidy-code", "The tests are held still")])
def test_the_planner_and_reviewer_are_told_what_kind_of_run_it_is(run_kind, told):
    from factory import config
    assert told in (config.PROMPTS_DIR / "run_kinds" / f"{run_kind}.md").read_text()
    for table in workflows.RUN_KINDS[run_kind]:
        for step in (s for s in table if s.name in ("plan", "review")):
            assert "run_kind" in step.inputs, f"{run_kind}: {step.name} is not told"



@pytest.mark.fr("FR-050")
@pytest.mark.parametrize("result, expected", [
    (StepResult(False, "question", failed_check=CheckResult(False, "run the checker", name="measure")),
     engine.Ask("run the checker", measure=True)),
    (StepResult(False, "question", failed_check=CheckResult(False, "which layer?", name="question")),
     engine.Ask("which layer?")),
    (StepResult(False, "malformed", failed_check=CheckResult(False, "no envelope", name="envelope_valid")),
     Run("document")),
], ids=["a measurement is asked", "a question is asked", "any other failure goes on"])
def test_an_advisory_step_that_asks_is_asked_like_any_step(result, expected):
    """Run 184's architect asked for a measurement and was passed over: the run went on without its work."""
    assert engine.next_step(step("architecture_review"), result, {}, 3, asked={}, sent=()) == expected


# ---- a doc the change made untrue goes back to the documenter once, then the run is rejected (FR-197) ----

@pytest.mark.fr("FR-197")
@pytest.mark.parametrize("workflow, final", [(workflows.STEPS, "review"), (workflows.SPEC_KIT_STEPS, "converge"),
                                             (workflows.SPRINT_STEPS, "converge")],
                         ids=["plain", "spec kit", "sprint"])
def test_a_final_review_sends_an_untrue_doc_to_the_documenter_once_then_rejects(workflow, final):
    route = step(final, workflow).routes["untrue_doc"]
    assert isinstance(route, Rework) and route.step == "mend_docs" and route.at_most == 1
    assert isinstance(route.then, End) and route.then.outcome == "rejected"
    mend = step("mend_docs", workflow)
    assert mend.on_pass == final
    assert mend.inputs == (*step("document", workflow).inputs, "failure")
    assert "docs_paths" in step(final, workflow).inputs


@pytest.mark.fr("FR-197")
@pytest.mark.parametrize("workflow", [workflows.TIDY_TESTS, workflows.TIDY_CODE], ids=["tidy-tests", "tidy-code"])
def test_a_tidy_has_no_documenter_to_send_an_untrue_doc_to(workflow):
    assert "mend_docs" not in {entry.name for entry in workflow}
    assert "untrue_doc" not in step("review", workflow).routes


@pytest.mark.fr("FR-197")
@pytest.mark.parametrize("workflow, overrides, expected", [
    (workflows.SPRINT_STEPS, {"converge": {"rework_at_most": 3}}, {"rework": 3, "weak_then": 3, "untrue_doc": 1}),
    (workflows.STEPS, {"review": {"rework_at_most": 3}}, "needs a capped rework route"),
], ids=["converge: the setting leaves the untrue-doc route at once", "review: nothing else to cap, refused"])
def test_a_codebase_cannot_change_the_untrue_doc_routes_once(workflow, overrides, expected):
    if isinstance(expected, str):
        with pytest.raises(ValueError, match=expected):
            workflows.overridden(workflow, overrides)
        return
    converge = step("converge", workflows.overridden(workflow, overrides))
    assert {verdict: route.at_most for verdict, route in converge.routes.items()} == expected
