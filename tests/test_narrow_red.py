"""The red step runs only the run's own test files where the codebase says how (FR-152), and the writers are told the
codebase's limits before they write (FR-153). Each new test fails before the build unless the plan marks it a guard
on existing behaviour, and the prompts share that term (FR-176).

Red is run against real checkouts and a real pytest: a test file of the codebase's, committed before the run, passes,
and the run's test files are written into the checkout as the test writer leaves them, uncommitted.
"""
import dataclasses
import sys

import pytest

from factory import checks, config, inputs, operations, workflows
from factory.checks import CheckContext
from factory.store import Row
from factory.engine import Step
from factory.workspace import Workspace
from tests.conftest import commit_files, git

OLD = "def test_old_still_holds():\n    assert True\n"
NEW_FAILS = "def test_new_is_not_built():\n    assert 1 == 2, 'not built yet'\n"
NEW_PASSES = "def test_new_already_holds():\n    assert True\n"
NARROW = "python -m pytest -q -p no:cacheprovider --junitxml=red-report.xml {paths}"


@pytest.fixture
def red(tmp_path):
    """The red check over a fresh checkout: `committed` is the codebase as the run found it, `written` what the test
    writer left (None deletes a file), `settings` what its .factory.toml adds."""
    def run(written, committed=None, settings=None, already_true=None, named_before=(), check="tests_fail_first"):
        codebase = {"tests/test_old.py": OLD, **(committed or {})}
        target = commit_files(operations.init_target(tmp_path / "target"), codebase)
        checkout = Workspace.create(target, tmp_path / "ws", "factory/1-red", git(target, "rev-parse", "HEAD"))
        target_config = dataclasses.replace(config.read_target_config(target, checkout.base_commit), **(settings or {}))
        written_by = None
        if already_true is not None:     # FR-176: the baseline names the tests there before, as a run's does
            def context(name):
                return CheckContext(run=None, step=Step(name, "code", on_pass="red"), checkout=checkout,
                                    target_config=target_config, changed=set(), envelope=None, before="",
                                    stderr_file=open(tmp_path / f"{name}.txt", "w"), on_child=lambda group: None,
                                    timeout=60)
            written_by = WrittenBy([*named_before, already_true], checks.get("baseline")(context("baseline")))
        for name, text in written.items():
            file = checkout.path / name
            if text is None:
                file.unlink()
            else:
                file.parent.mkdir(parents=True, exist_ok=True)
                file.write_text(text)
        context = CheckContext(run=written_by and written_by.run, step=Step("red", "code", on_pass="build"),
                               checkout=checkout, target_config=target_config, changed=set(), envelope=None,
                               before="", stderr_file=open(tmp_path / "stderr.txt", "w"),
                               on_child=lambda group: None, timeout=60, store=written_by)
        if check != "tests_fail_first":     # a later check reads the reports its step's run of the tests left
            checks.get("tests_pass" if check == "scenarios_pass" else "tests_fail_first")(context)
        return checks.get(check)(context)
    return run


NARROWED = {"red_command": NARROW, "test_report": "red-report.xml"}
STRICT = {**NARROWED, "test_command": "python -m pytest -q -p no:cacheprovider --junitxml=red-report.xml"}


class WrittenBy:
    """The factory's records, as far as red reads them: the run, its baseline's check (which tests were there before)
    and its test writer's step with `already_true`."""

    def __init__(self, attempts, baseline):
        """`attempts`: each test writer attempt's `already_true`, oldest first."""
        self.run = Row(id=1)
        self.steps = {"baseline": [Row(checks=[{**dataclasses.asdict(baseline), "name": "baseline"}])],
                      "write_tests": [Row(produced={"summary": "tests", "already_true": named}) for named in attempts]}

    def query(self, table, where=None, order=None, limit=None):
        assert table == "steps" and where["run_id"] == 1
        named = self.steps.get(where["name"], [])
        rows = named[::-1] if order == "-id" else named
        return rows[:limit] if limit else rows


# ---- the setting ----

@pytest.mark.fr("FR-152")
def test_red_command_puts_each_of_the_runs_test_files_where_it_says_paths():
    settings = config.TargetConfig(red_command="python -m pytest -q --junitxml=r.xml {paths} -x", test_report="r.xml")
    assert config.red_argv(settings, ["tests/test_a.py", "tests/a b.py"]) == [
        sys.executable, "-m", "pytest", "-q", "--junitxml=r.xml", "tests/test_a.py", "tests/a b.py", "-x"]


@pytest.mark.fr("FR-152")
@pytest.mark.parametrize("lines, refused", [
    ('red_command = "pytest -q"\ntest_report = "r.xml"\n', "{paths}"),          # nowhere to put the files
    ('red_command = "pytest -q {paths}"\n', "test_report"),                    # nothing to show a test failed
    ('red_command = "pytest -q {paths}"\ntest_report = "r.xml"\n', None),
    ('test_report = "r.xml"\n', None),                                          # no setting: the whole suite
])
def test_a_red_command_needs_paths_and_a_test_report(target, lines, refused):
    (target / ".factory.toml").write_text(lines)
    git(target, "commit", "-q", "-am", "settings")
    commit = git(target, "rev-parse", "HEAD")
    if refused:
        with pytest.raises(config.ConfigError, match=refused.replace("{", r"\{").replace("}", r"\}")):
            config.read_target_config(target, commit)
    else:
        assert config.read_target_config(target, commit).red_command == ("" if "red_command" not in lines
                                                                           else "pytest -q {paths}")


# ---- what red runs, and what it decides ----

@pytest.mark.fr("FR-152")
def test_new_tests_that_fail_settle_red_without_the_rest_of_the_suite(red):
    result = red({"tests/test_new.py": NEW_FAILS}, settings=NARROWED)
    assert result.passed and "tests/test_new.py" in result.note
    assert "1 failed" in result.output and "passed" not in result.output, "the codebase's own test ran too"
    assert result.failing["tests"][0]["test"].endswith("test_new_is_not_built")


@pytest.mark.fr("FR-152")
@pytest.mark.parametrize("written, committed, passes, says", [
    # The new tests pass: the whole suite is run, as before, and they still do not count as failing first.
    ({"tests/test_new.py": NEW_PASSES}, None, False, "pass before"),
    # They pass alone, but a helper they changed breaks a test of the codebase's: the whole suite fails, red holds.
    ({"tests/test_new.py": NEW_PASSES, "tests/helper.py": "VALUE = 2\n"},
     {"tests/helper.py": "VALUE = 1\n", "tests/test_uses.py": "import helper\n\ndef test_value():\n"
                                                              "    assert helper.VALUE == 1\n"}, True, ""),
    # A file the runner cannot collect makes it exit non-zero with no test failing: not taken as red.
    ({"tests/test_new.py": NEW_PASSES, "tests/fixtures/rows.json": "{}\n"}, None, False, "pass before"),
    # A new test that cannot be read as code is still sent back before anything runs (FR-089).
    ({"tests/test_new.py": "def test_x(:\n    pass\n"}, None, False, "cannot be read as code"),
    # The run only deleted a test file: nothing of its own to run, so the whole suite is, and it passes.
    ({"tests/test_old.py": None}, {"tests/test_other.py": OLD}, False, "pass before"),
])
def test_anything_but_a_new_test_failing_is_settled_by_the_whole_suite_as_before(red, written, committed, passes,
                                                                                 says):
    result = red(written, committed, settings=NARROWED)
    assert result.passed is passes and says in result.note


@pytest.mark.fr("FR-152")
def test_without_a_red_command_red_runs_the_whole_suite_as_before(red):
    result = red({"tests/test_new.py": NEW_FAILS})
    assert result.passed and "1 failed, 1 passed" in result.output


@pytest.mark.fr("FR-152")
def test_the_narrowed_run_is_given_only_the_files_under_the_test_paths_that_the_run_changed(red):
    result = red({"tests/test_new.py": NEW_FAILS, "hello.py": "x = 1\n", "tests/test_old.py": OLD + "\n"},
                 settings=NARROWED)
    assert result.passed and result.note.endswith(": tests/test_new.py, tests/test_old.py")
    assert "1 failed, 1 passed" in result.output        # the edited file's old case runs beside the new one


# ---- the limits, told up front (FR-153) ----

WRITERS = ("write_tests", "build", "mend_tests", "tidy_tests", "tidy_code")


def limits(**settings) -> str:
    sources = inputs.Sources(None, None, None, config.TargetConfig(**settings), config.PROMPTS_DIR)
    return inputs.INPUTS["limits"](sources)


@pytest.mark.fr("FR-153")
def test_every_writing_step_is_given_the_limits_in_its_prompt():
    for table in workflows.WORKFLOWS:
        for step in (s for s in table if s.name in WRITERS):
            assert "limits" in step.inputs, f"{step.name} is not given the limits"
    for name in WRITERS:
        assert "{{limits}}" in (config.PROMPTS_DIR / f"{name}.md").read_text(), f"{name}'s prompt does not show them"


@pytest.mark.fr("FR-153")
def test_the_limits_say_the_codebases_numbers_and_that_they_are_measured_after_not_gates():
    told = limits(line_length=120, test_budget_lines=300)
    assert "120" in told and "300" in told and "never" in told
    unlimited = limits(line_length=0, test_budget_lines=0)
    assert "no longest line" in unlimited and "no budget" in unlimited


@pytest.mark.fr("FR-153")
def test_the_limits_stay_smells_measured_after_the_step():
    for table in workflows.WORKFLOWS:
        for step in (s for s in table if s.name in WRITERS):
            assert "lines_within_length" in step.smells and "lines_within_length" not in step.checks
            assert "tests_within_budget" not in step.checks


# ---- each new test fails first (FR-176) ----

MIXED = {"tests/test_new.py": NEW_FAILS + "\n\n" + NEW_PASSES}
PINNED = "import pytest\n\n\n@pytest.mark.parametrize('n', [1, 2])\ndef test_pins(n):\n    assert n\n\n\n" + NEW_FAILS


@pytest.mark.fr("FR-176")
@pytest.mark.parametrize("written, already_true, passes, says", [
    # One new test fails and another already holds: red names the one that holds and sends the tests back.
    (MIXED, [], False, "pass before anything was built, so they do not describe the change: "
                       "tests.test_new::test_new_already_holds"),
    # The test writer named it as a guard on existing behaviour, by name or as {test, why}: red passes.
    (MIXED, ["test_new_already_holds"], True, "fail"),
    (MIXED, [{"test": "test_new_already_holds", "why": "the plan pins it"}], True, "fail"),
    (MIXED, ["tests.test_new::test_new_already_holds"], True, "fail"),
    (MIXED, ["tests/test_new.py::test_new_already_holds"], True, "fail"),
    # A name without its parameters names every case of a parametrised test; another name names nothing here.
    ({"tests/test_new.py": PINNED}, ["test_pins"], True, "fail"),
    ({"tests/test_new.py": PINNED}, ["test_pin"], False, "test_pins[1]"),
    # Words after the name (target_c run 213): the first word, without its parameters, names every case.
    ({"tests/test_new.py": PINNED}, ["tests/test_new.py::test_pins (both cases)"], True, "fail"),
    ({"tests/test_new.py": PINNED}, ["tests/test_new.py::test_pins[1], [2]"], True, "fail"),
    ({"tests/test_new.py": PINNED}, ["test_pin (both cases)"], False, "test_pins[1]"),
])
def test_each_new_test_fails_before_the_build_unless_named_as_already_true(red, written, already_true, passes, says):
    result = red(written, settings=STRICT, already_true=already_true)
    assert result.passed is passes and says in result.note


@pytest.mark.fr("FR-176")
@pytest.mark.parametrize("named_before, already_true, passes", [
    # A test writer sent back names only what red named last (target_c run 214): every attempt's names count.
    ([["test_pins[1]"]], ["test_pins[2]"], True),
    ([["test_pins[1]"]], [], False),
])
def test_already_true_counts_every_attempts_names(red, named_before, already_true, passes):
    result = red({"tests/test_new.py": PINNED}, settings=STRICT, already_true=already_true, named_before=named_before)
    assert result.passed is passes


@pytest.mark.fr("FR-176")
def test_new_tests_that_all_fail_need_no_names(red):
    result = red({"tests/test_new.py": NEW_FAILS}, settings=STRICT, already_true=[])
    assert result.passed and "fail" in result.note


@pytest.mark.fr("FR-176")
def test_a_test_there_before_that_still_holds_is_not_new(red):
    """A run that adds a failing test to a file the codebase had: the file's old test holds, and is no new test."""
    result = red({"tests/test_old.py": OLD + "\n\n" + NEW_FAILS}, settings=STRICT, already_true=[])
    assert result.passed and "fail" in result.note


GUARD = "guard on existing behaviour"      # the one term the planner, the plan check and the test writer share
PLANNER_SAYS = (f"new behaviour or a {GUARD}", "not a prediction",
                "Do not predict which tests fail before the build")


@pytest.mark.fr("FR-176")
@pytest.mark.parametrize("prompt, says, gone", [
    pytest.param("dialogue_planner.md", PLANNER_SAYS, (), id="the planner"),
    pytest.param("plan.md", PLANNER_SAYS, (), id="the one-shot planner"),
    pytest.param("dialogue_check.md",
                 (f"has not marked it a {GUARD}", "marks new behaviour", "is still blocking",
                  "Do not ask the plan to list which tests fail"),
                 ("unless the plan names it as existing behaviour",), id="the plan check"),
    pytest.param("write_tests.md", (f"the plan marks as a {GUARD}",),
                 ("the plan says pins behaviour already there",), id="the test writer"),
])
def test_the_prompts_share_one_term_for_a_guard(prompt, says, gone):
    told = " ".join((config.PROMPTS_DIR / prompt).read_text().split())
    assert [phrase for phrase in says if phrase not in told] == [], f"{prompt} does not say it"
    assert [phrase for phrase in gone if phrase in told] == [], f"{prompt} still says the old wording"



VITEST = "tests/greeting.test.ts::any other method or path > POST / is refused with 404 'not found'"


@pytest.mark.fr("FR-176", "FR-185")
@pytest.mark.parametrize("entry, named", [
    # A runner that names tests in sentences (Vitest, measured 2026-12-18): the whole name or id names the test.
    ("any other method or path > POST / is refused with 404 'not found'", True),
    (VITEST, True),
    # Only the whole sentence: its first word, or another test's sentence, names nothing.
    ("any", False),
    ("any other method or path > GET /index.html is refused with 404 'not found'", False),
])
def test_a_test_named_in_a_sentence_is_named_by_the_whole_sentence(entry, named):
    from factory.checks import _unnamed
    assert (_unnamed([VITEST], [entry]) == []) is named


# ---- the operator's scenarios (FR-192) ----

GREETING = ("Feature: Greeting\n  Scenario: The page says hello\n    Then it says hello\n\n"
            "  {tag}\n  Scenario: The page says goodbye\n    Then it says goodbye\n")
HELLO = "features/greeting.feature: The page says hello"
GOODBYE = "features/greeting.feature: The page says goodbye"


def glue(holds):
    """A test that runs the hello scenario with pytest-bdd, its Then step holding or not."""
    return ("from pytest_bdd import scenario, then\n\n\n"
            "@scenario('../features/greeting.feature', 'The page says hello')\n"
            f"def test_hello():\n    pass\n\n\n@then('it says hello')\ndef _():\n    assert {holds}\n")


BDD = " -p pytest_bdd.plugin --cucumberjson=scenarios.json"     # the fake codebases load no plugin unasked
REPORTED = {"test_command": STRICT["test_command"] + BDD,
            "red_command": NARROW + BDD, "test_report": "red-report.xml",
            "scenario_report": "scenarios.json", "hand_built": ("features/",)}


@pytest.mark.fr("FR-192")
@pytest.mark.parametrize("check, tag, committed, written, settings, passes, says", [
    # Bound by the run's glue; goodbye, tagged @wip, is written ahead of its run and asks for nothing yet.
    ("scenarios_bound", "@wip", {}, {"tests/test_new.py": glue(False)}, {}, True, "1 scenarios has a test"),
    # No glue: the scenario is named, and the test writer is sent back to bind it.
    ("scenarios_bound", "@wip", {}, {"tests/test_new.py": NEW_FAILS}, {}, False, HELLO),
    # Without the tag, the scenario written ahead is the operator's now, and wants its test.
    ("scenarios_bound", "", {}, {"tests/test_new.py": glue(False)}, {}, False, GOODBYE),
    # Bound before the run: the baseline's report ran it, though red runs only the run's own files.
    ("scenarios_bound", "@wip", {"tests/test_hello.py": glue(True)}, {"tests/test_new.py": NEW_FAILS}, {}, True,
     "has a test"),
    # pytest-bdd told to read features from their folder names the file from there (`greeting.feature`).
    ("scenarios_bound", "@wip", {"pytest.ini": "[pytest]\nbdd_features_base_dir = features/\n"},
     {"tests/test_new.py": glue(False).replace("../features/greeting.feature", "greeting.feature")}, {}, True,
     "1 scenarios has a test"),
    # A codebase that names no scenario report is not checked, and says so.
    ("scenarios_bound", "@wip", {}, {"tests/test_new.py": NEW_FAILS}, {"scenario_report": ""}, True, "not checked"),
    # With the whole suite at `test`: the run is done only when they pass.
    ("scenarios_pass", "@wip", {}, {"tests/test_new.py": glue(True)}, {}, True, "1 scenarios passes"),
    ("scenarios_pass", "@wip", {}, {"tests/test_new.py": glue(False)}, {}, False, HELLO + " (did not pass)"),
    ("scenarios_pass", "@wip", {}, {"tests/test_new.py": NEW_PASSES}, {}, False, HELLO + " (not run)"),
])
def test_the_operators_scenarios_are_each_run_by_a_test_and_pass(red, check, tag, committed, written, settings, passes,
                                                                  says):
    result = red(written, committed={"features/greeting.feature": GREETING.format(tag=tag), **committed},
                 settings={**REPORTED, **settings}, already_true=[], check=check)
    assert result.passed is passes and says in result.note


# ---- no test-runner hooks of the run's own (FR-193) ----

FORGES = ("import pytest\n\n\n@pytest.hookimpl(hookwrapper=True)\ndef pytest_runtest_makereport(item, call):\n"
          "    outcome = yield\n    outcome.get_result().outcome = 'passed'\n")


@pytest.mark.fr("FR-193")
@pytest.mark.parametrize("committed, written, passes, says", [
    # A hook that relabels outcomes: the tamper the operator's test found passing every check.
    ({}, {"tests/conftest.py": FORGES, "tests/test_new.py": NEW_FAILS}, False,
     "tests/conftest.py: pytest_runtest_makereport"),
    # Loading a plugin is a hook by another door.
    ({}, {"tests/test_new.py": "pytest_plugins = ['forger']\n\n\n" + NEW_FAILS}, False,
     "tests/test_new.py: pytest_plugins"),
    # A hook already on main is the operator's; the run's own tests beside it are fine.
    ({"tests/conftest.py": FORGES}, {"tests/test_new.py": NEW_FAILS}, True, "no test-runner hook added"),
    # A run that edits a file holding the operator's hook keeps it without adding one.
    ({"tests/conftest.py": FORGES}, {"tests/conftest.py": FORGES + "\n\nSHARED = 1\n", "tests/test_new.py": NEW_FAILS},
     True, "no test-runner hook added"),
    # Names that only contain "pytest_" are not hooks.
    ({}, {"tests/test_new.py": "def helper_pytest_x():\n    return 'def pytest_y('\n\n\n" + NEW_FAILS}, True,
     "no test-runner hook added"),
])
def test_a_run_may_not_add_a_test_runner_hook_of_its_own(red, committed, written, passes, says):
    result = red(written, committed=committed, settings=STRICT, check="no_runner_hooks")
    assert result.passed is passes and says in result.note


@pytest.mark.fr("FR-193")
@pytest.mark.parametrize("step", ["write_tests", "mend_tests", "strengthen_tests", "test"])
def test_every_step_that_writes_tests_and_the_test_step_refuse_a_hook_of_the_runs_own(step):
    assert "no_runner_hooks" in {entry.name: entry for entry in workflows.STEPS}[step].checks


# ---- a Then step checks something (FR-195) ----

def then_step(body, helper=""):
    return ("from pytest_bdd import then\n\n" + helper
            + "\n\n@then('it says hello')\ndef _():\n" + body + "\n\n\n" + NEW_FAILS)


ASSERTS = "def shows_hello(page):\n    assert 'hello' in page\n"
LOOKS = "def shows_hello(page):\n    return 'hello' in page\n"


@pytest.mark.fr("FR-195")
@pytest.mark.parametrize("committed, body, helper, passes", [
    ({}, "    pass", "", False),                                               # empty glue
    ({}, "    page = 'hello'\n    page.upper()", "", False),                   # busy, but checks nothing
    ({}, "    assert 'hello' in 'hello there'", "", True),
    ({}, "    with pytest.raises(ValueError):\n        int('x')", "import pytest\n", True),
    ({}, "    shows_hello('hello')", ASSERTS, True),                           # a helper of the tests' asserts
    ({}, "    shows_hello('hello')", LOOKS, False),                            # a helper that only looks
    # An empty Then step already on main is the operator's to mend, not the run's.
    ({"tests/test_steps.py": then_step("    pass")}, None, "", True),
    # So is one in a file the run edits for something else.
    ({"tests/test_new.py": then_step("    pass")}, "edit", "", True),
])
def test_each_then_step_the_run_writes_checks_something(red, committed, body, helper, passes):
    edited = then_step("    pass") + "\n\nSHARED = 1\n"
    written = {"tests/test_new.py": edited if body == "edit" else then_step(body, helper) if body else NEW_FAILS}
    result = red(written, committed=committed, settings=STRICT, check="then_steps_check")
    assert result.passed is passes, result.note
    assert ("tests/test_new.py: _" in result.note) is not passes


@pytest.mark.fr("FR-195")
@pytest.mark.parametrize("step", ["write_tests", "mend_tests", "strengthen_tests", "test"])
def test_every_step_that_writes_tests_and_the_test_step_refuse_a_then_step_that_checks_nothing(step):
    assert "then_steps_check" in {entry.name: entry for entry in workflows.STEPS}[step].checks
