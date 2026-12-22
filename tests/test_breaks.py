"""After the tests pass, the factory breaks what each new test claims, one break at a time, and records a test that
still passes (FR-185). A smell; a survivor also sends the run back, once (the operator's "A", 2026-12-18), which
tests/test_survivors.py covers.

The check is run against a real checkout and a real pytest: the run's code and tests are committed, as `test` leaves
them, and a fake store holds the breaker's proposal, the baseline's tests and the test writer's `already_true`.
"""
import dataclasses

import pytest

from factory import checks, config, engine, operations, workflows
from factory.checks import CheckContext
from factory.engine import Step
from factory.store import Row
from factory.workspace import Workspace
from tests.conftest import commit_files, git

CALC = "def double(x):\n    return x * 2\n"
TESTS = ("from calc import double\n\n\ndef test_doubles():\n    assert double(2) == 4\n\n\n"
         "def test_gives_an_int():\n    assert isinstance(double(2), int)\n")
NARROWED = {"red_command": "python -m pytest -q -p no:cacheprovider --junitxml=red-report.xml {paths}",
            "test_report": "red-report.xml"}


def a_break(test="test_doubles", find="x * 2", replace="x * 3", file="calc.py", why="it would return the wrong value"):
    return {"file": file, "find": find, "replace": replace, "test": test, "why": why}


class Records:
    """The factory's records, as far as the check reads them: the breaker's proposal, the baseline's check (the tests
    there before) and the test writer's `already_true`. A step it holds no row for has none."""

    def __init__(self, breaks=None, known=None, already_true=None):
        self.run = Row(id=1)
        self.steps = {}
        if breaks is not None:
            self.steps["propose_breaks"] = [Row(produced={"breaks": breaks})]
        if known is not None:
            self.steps["baseline"] = [Row(checks=[{"name": "baseline", "known": known}])]
        if already_true is not None:
            self.steps["write_tests"] = [Row(produced={"summary": "tests", "already_true": already_true})]

    def query(self, table, where=None, order=None, limit=None):
        assert table == "steps" and where["run_id"] == 1
        rows = self.steps.get(where["name"], [])
        rows = rows[::-1] if order == "-id" else rows
        return rows[:limit] if limit else rows


@pytest.fixture
def breaks(tmp_path):
    """The check over a checkout whose run wrote calc.py and its tests and committed them; returns (result, checkout).
    `reported` runs the red command once first, as the test step leaves its report."""
    def run(records, settings=NARROWED, timeout=60, reported=False, before=None, helpers=None):
        ignored = config.DEFAULT_GITIGNORE + "red-report.xml\n"
        target = commit_files(operations.init_target(tmp_path / "target"),
                              {"other.py": "VALUE = 1\n", ".gitignore": ignored})
        checkout = Workspace.create(target, tmp_path / "ws", "factory/1-breaks", git(target, "rev-parse", "HEAD"))
        commit_files(checkout.path, {"calc.py": CALC, "tests/test_calc.py": TESTS, **(helpers or {})})
        target_config = dataclasses.replace(config.read_target_config(target, checkout.base_commit), **settings)
        context = CheckContext(run=records.run, step=Step("try_breaks", "code", on_pass="architecture_review"),
                               checkout=checkout, target_config=target_config, changed=set(), envelope=None,
                               before="", stderr_file=open(tmp_path / "stderr.txt", "w"),
                               on_child=lambda group: None, timeout=timeout, store=records)
        if reported:
            checks._tests_judged(context, lambda code: (True, ""),
                                 config.red_argv(target_config, ["tests/test_calc.py"]))
        if before:
            before(checkout)
        return checks.get("tests_caught_breaks")(context), checkout
    return run


def as_committed(checkout, stamp):
    calc = checkout.path / "calc.py"
    return calc.read_text() == CALC and calc.stat().st_mtime_ns == stamp and not checkout.dirty()


@pytest.mark.fr("FR-185")
@pytest.mark.parametrize("proposed, says, passed", [
    (a_break(), ["1 caught"], True),
    (a_break(test="test_gives_an_int"), ["survived", "test_gives_an_int", "x * 2", "x * 3", "wrong value"], False),
    ("break it", ["does not name a file"], False),
    ({key: value for key, value in a_break().items() if key != "replace"}, ["does not name a file"], False),
    (a_break(file="tests/test_calc.py", find="== 4"), ["not a file the run changed outside its tests"], False),
    (a_break(file="other.py", find="1"), ["not a file the run changed outside its tests"], False),
    (a_break(find="x"), ["2 times, not once"], False),
    (a_break(find="triple"), ["0 times, not once"], False),
    (a_break(replace="x * 2"), ["breaks nothing"], False),
    (a_break(test="test_no_such"), ["names no such test"], False),
    (a_break(find="return x * 2", replace="__import__('pytest').skip('gone')"), ["skipped under its break"], False),
], ids=["caught", "survived", "not an object", "no replace", "a test file", "not the run's", "twice", "absent",
        "the same text", "no such test", "skipped"])
def test_each_break_is_made_judged_and_put_back(breaks, proposed, says, passed):
    stamps = {}
    result, checkout = breaks(Records([proposed]),
                              before=lambda c: stamps.update(calc=(c.path / "calc.py").stat().st_mtime_ns))
    assert result.passed is passed and all(part in result.note for part in says), result.note
    assert [each["test"] for each in result.survived] == (["test_gives_an_int in calc.py"] if "survived" in says
                                                          else [])     # kept as data, for no_test_survived
    assert as_committed(checkout, stamps["calc"])


@pytest.mark.fr("FR-187")
@pytest.mark.parametrize("test_files, says, passed", [
    ((), ["names no such test", "test_files"], False),
    (("test_*.py",), ["1 caught"], True),
], ids=["every file", "the codebase's test files"])
def test_a_helper_beside_the_tests_is_not_run_as_one_where_the_codebase_names_its_test_files(
        breaks, test_files, says, passed):
    helper = {"tests/fake_tool.py": "import os\nFOLDER = os.environ['ONLY_SET_BY_THE_TEST_THAT_STARTS_ME']\n"}
    result, _ = breaks(Records([a_break()]), settings={**NARROWED, "test_files": test_files}, helpers=helper)
    assert result.passed is passed and all(part in result.note for part in says), result.note


@pytest.mark.fr("FR-185")
def test_each_break_runs_its_own_code_not_a_cached_earlier_one(breaks):
    """Two breaks of the same size in one second: a language that caches compiled files by time and size would run
    the first break's code for the second. Without the check's own modification times this fails only when both
    writes land in the same second, which is likely but not certain."""
    stamps = {}
    result, checkout = breaks(Records([a_break(), a_break(replace="x + 2")]),
                              before=lambda c: stamps.update(calc=(c.path / "calc.py").stat().st_mtime_ns))
    assert "1 caught, 1 survived" in result.note, result.note
    assert as_committed(checkout, stamps["calc"])


@pytest.mark.fr("FR-185")
def test_a_checkout_left_with_a_change_is_put_back_and_no_break_is_tried(breaks):
    result, checkout = breaks(Records([a_break()]),
                              before=lambda c: (c.path / "calc.py").write_text("def double(x):\n    return 0\n"))
    assert not result.passed and "were not tried" in result.note
    assert (checkout.path / "calc.py").read_text() == CALC and not checkout.dirty()


@pytest.mark.fr("FR-185")
def test_a_break_whose_tests_do_not_finish_proved_nothing(breaks):
    slow = {**NARROWED, "red_command": "python -c 'import time; time.sleep(5)' {paths}"}
    result, _ = breaks(Records([a_break()]), settings=slow, timeout=1)
    assert not result.passed and "proved nothing" in result.note and "did not finish" in result.note, result.note


@pytest.mark.fr("FR-185")
@pytest.mark.parametrize("proposed, already_true, says, passed", [
    ([a_break()], [], ["given no break that proved anything", "test_gives_an_int"], False),
    ([a_break(), a_break(test="test_gives_an_int", find="triple")], [],
     ["proved nothing", "given no break that proved anything", "test_gives_an_int"], False),
    ([a_break()], ["test_gives_an_int"], ["1 caught"], True),
    ([], ["test_doubles", "test_gives_an_int"], ["none was needed"], True),
    ([], [], ["no break was proposed"], False),
], ids=["one unbroken", "one unproven", "the other already true", "none needed", "none proposed"])
def test_every_new_test_needs_a_break_that_proved_something(breaks, proposed, already_true, says, passed):
    result, _ = breaks(Records(proposed, known=[], already_true=already_true), reported=True)
    assert result.passed is passed and all(part in result.note for part in says), result.note


@pytest.mark.fr("FR-185")
@pytest.mark.parametrize("records", [Records(), Records(breaks="not a list")], ids=["no proposal", "not a list"])
def test_no_proposal_and_no_baseline_is_said(breaks, records):
    result, _ = breaks(records)
    assert not result.passed and "no break was proposed" in result.note


@pytest.mark.fr("FR-185")
def test_a_codebase_with_no_red_command_is_not_tried(breaks):
    result, _ = breaks(Records([a_break()]), settings={"red_command": ""})
    assert result.passed and "not tried" in result.note


@pytest.mark.fr("FR-185")
def test_the_final_reviews_are_told_the_latest_breaks_note():
    from factory import inputs

    def finished(note):
        return Row(checks=[{"name": checks.BREAKS_CHECK, "note": note}])
    said = inputs.INPUTS["breaks_found"]
    assert said(dataclasses.make_dataclass("Src", ["finished"])([finished("first"), finished("latest")])) == "latest"
    assert "No break was tried" in said(dataclasses.make_dataclass("Src", ["finished"])([]))


@pytest.mark.fr("FR-185")
@pytest.mark.parametrize("table", [workflows.STEPS, workflows.SPEC_KIT_STEPS, workflows.SPRINT_STEPS],
                         ids=["change", "spec kit", "sprint"])
def test_breaks_come_after_the_tests_pass_and_advise_the_final_reviews(table):
    def step(name):
        return engine.get(name, table)
    assert [step(name).on_pass for name in ("test", "propose_breaks", "try_breaks", "check_survivors",
                                            "check_scenario_breaks")] == [
        "propose_breaks", "try_breaks", "check_survivors", "check_scenario_breaks", "architecture_review"]
    proposer = step("propose_breaks")
    assert (proposer.advisory, proposer.capabilities, proposer.may_change, proposer.may_ask) == (
        True, "read", "nothing", False)
    assert proposer.envelope == {"breaks": "list"} and step("try_breaks").smells == ("tests_caught_breaks",)
    final = "converge" if table is not workflows.STEPS else "review"
    assert "breaks_found" in step(final).inputs


@pytest.mark.fr("FR-185")
@pytest.mark.parametrize("prompt, ruling", [
    ("review", "It is not a reason to reject"),
    ("converge", "It is not unbuilt work, and it does not change the verdict"),
])
def test_the_final_reviews_show_the_breaks_and_record_a_survivor_without_sending_work_back(prompt, ruling):
    told = " ".join((config.PROMPTS_DIR / f"{prompt}.md").read_text().split())
    for phrase in ("{{breaks_found}}", "still passes under the break the factory made", ruling):
        assert phrase in told, phrase


# ---- the operator's scenarios must each fail under a break (FR-194) ----

DOUBLING = "Feature: Doubling\n  Scenario: Two doubles to four\n    Then two doubles to four\n"
SCENARIO = "features/doubling.feature: Two doubles to four"
BDD = " -p pytest_bdd.plugin --cucumberjson=scenarios.json"      # the fake codebases load no plugin unasked
SCENARIOS = {"red_command": NARROWED["red_command"] + BDD, "test_report": "red-report.xml",
             "scenario_report": "scenarios.json", "hand_built": ("features/",)}


def doubling_glue(then):
    return ("from pytest_bdd import scenario, then\n\nfrom calc import double\n\n\n"
            "@scenario('../features/doubling.feature', 'Two doubles to four')\ndef test_doubling():\n    pass\n\n\n"
            f"@then('two doubles to four')\ndef _():\n    assert {then}\n")


class WithBreaks(Records):
    """The records as `check_scenario_breaks` reads them: the break check's result, and the baseline's scenarios."""

    def __init__(self, tried, before=()):
        super().__init__()
        self.steps["try_breaks"] = [Row(checks=[{**dataclasses.asdict(tried), "name": checks.BREAKS_CHECK}])]
        self.steps["baseline"] = [Row(checks=[{"name": "baseline", "scenarios": list(before)}])]


@pytest.mark.fr("FR-194")
@pytest.mark.parametrize("then, before, passes, says", [
    # Its Then step pins the value, so breaking double() fails the scenario: proof it checks what it says.
    ("double(2) == 4", (), True, "each of the 1 scenarios the run bound failed under a break"),
    # A Then step that asserts less than its sentence passes under the break, and the run is stopped.
    ("double(2) > 0", (), False, SCENARIO),
    # A scenario the baseline already ran is not the run's to prove again.
    ("double(2) > 0", (SCENARIO,), True, "each of the 0 scenarios"),
])
def test_each_scenario_the_run_bound_fails_under_some_break_of_its_code(breaks, then, before, passes, says):
    helpers = {"features/doubling.feature": DOUBLING, "tests/test_doubling.py": doubling_glue(then)}
    tried, checkout = breaks(Records(breaks=[a_break(test="test_doubling")]), settings={**NARROWED, **SCENARIOS},
                             helpers=helpers)
    records = WithBreaks(tried, before)
    settings = dataclasses.replace(config.read_target_config(checkout.path, "HEAD"), **{**NARROWED, **SCENARIOS})
    context = CheckContext(run=records.run, step=Step("check_scenario_breaks", "code", on_pass="architecture_review"),
                           checkout=checkout, target_config=settings, changed=set(), envelope=None, before="",
                           stderr_file=open(checkout.path.parent / "stderr2.txt", "w"), on_child=lambda group: None,
                           timeout=60, store=records)
    result = checks.get("scenarios_caught_breaks")(context)
    assert result.passed is passes and says in result.note, result.note


# ---- a break runs only the tests that judge it: its own test's file and the scenario glue (FR-185) ----

B, C, GLUE = "tests/test_b.py", "tests/test_c.py", "tests/test_glue.py"
EVERY = [B, C, GLUE]


@pytest.mark.fr("FR-185")
@pytest.mark.parametrize("test, glue, runs", [
    ("tests.test_b::test_y", [GLUE], [B, GLUE]),                # as a JUnit report names it
    ("tests/test_b.py::test_y", [GLUE], [B, GLUE]),             # as pytest names it
    ("tests.test_b.TestY::test_y", [GLUE], [B, GLUE]),          # in a class
    ("tests.test_b::test_y[a.b-c]", [GLUE], [B, GLUE]),         # a case whose id has dots
    ("tests.test_glue::test_z", [GLUE], [GLUE]),                # its own file is the glue: run once
    ("test_y", [GLUE], EVERY),                                  # a bare name: no file can be told
    ("suite > does y", [GLUE], EVERY),                          # a sentence
    ("tests.test_bee::test_y", [GLUE], EVERY),                  # no run test file holds it
    ("tests.test_b::test_y", None, EVERY),                      # the glue cannot be told
    ("tests.test_b::test_y", [], [B]),                          # no scenario bound
], ids=["junit", "pytest", "class", "dotted case", "glue's own", "bare", "sentence", "no file", "glue unknown",
        "no glue"])
def test_a_break_runs_its_own_tests_file_and_the_scenario_glue(test, glue, runs):
    assert checks.break_test_files(EVERY, glue, test) == runs


X_BOUND, Y_BOUND = "features/x.feature: Doubles", "features/y.feature: Triples"
NAMES_X = 'FEATURE = "x.feature"\n'


@pytest.fixture
def glue_of(tmp_path):
    """The scenario glue of a checkout whose run changed three test files, with features x and y hand-built, and the
    baseline's report having run `before`."""
    def run(files, before, settings):
        target = commit_files(operations.init_target(tmp_path / "target"), {".gitignore": config.DEFAULT_GITIGNORE})
        checkout = Workspace.create(target, tmp_path / "ws", "factory/1-glue", git(target, "rev-parse", "HEAD"))
        commit_files(checkout.path, {"features/x.feature": "Feature: X\n  Scenario: Doubles\n    Then it doubles\n",
                                     "features/y.feature": "Feature: Y\n  Scenario: Triples\n    Then it triples\n",
                                     B: "def test_y():\n    pass\n", C: "def test_z():\n    pass\n", GLUE: NAMES_X,
                                     **files})
        target_config = dataclasses.replace(config.read_target_config(target, checkout.base_commit),
                                            **{**SCENARIOS, **settings})
        records = Records()
        records.steps["baseline"] = [Row(checks=[{"name": "baseline", "known": [], "scenarios": list(before)}])]
        context = CheckContext(run=records.run, step=Step("try_breaks", "code", on_pass="architecture_review"),
                               checkout=checkout, target_config=target_config, changed=set(), envelope=None,
                               before="", stderr_file=open(tmp_path / "stderr.txt", "w"),
                               on_child=lambda group: None, timeout=60, store=records)
        return checks.scenario_glue(context, checks.run_test_files(checkout, target_config))
    return run


@pytest.mark.fr("FR-185")
@pytest.mark.fr("FR-194")
@pytest.mark.parametrize("files, before, settings, glue", [
    ({}, [Y_BOUND], {}, [GLUE]),
    ({GLUE: 'scenarios("../features/x.feature")\n'}, [Y_BOUND], {}, [GLUE]),
    ({C: 'scenarios("../features")\n'}, [], {}, None),                    # y's glue binds a folder: cannot be told
    ({GLUE: 'FEATURE = "max.feature"\n'}, [Y_BOUND], {}, None),          # names max.feature, never x.feature
    ({}, [X_BOUND, Y_BOUND], {}, []),                                     # the run bound no scenario
    ({}, [Y_BOUND], {"scenario_report": ""}, []),                         # FR-194 is not checked
    ({"tests/glue_steps.py": NAMES_X}, [Y_BOUND], {"test_files": ("test_*.py",)}, [GLUE]),    # a helper is no test
], ids=["constant", "scenarios()", "folder glue", "exact names", "none bound", "no scenario report", "test_files"])
def test_the_scenario_glue_is_each_run_test_file_naming_a_bound_scenarios_feature(glue_of, files, before, settings,
                                                                                  glue):
    assert glue_of(files, before, settings) == glue


@pytest.mark.fr("FR-194")
def test_a_scenario_that_never_fails_under_a_break_is_strengthened_once_then_the_run_is_rejected():
    step = {entry.name: entry for entry in workflows.STEPS}["check_scenario_breaks"]
    assert step.on_fail.step == "strengthen_tests" and step.on_fail.at_most == 1
    assert step.on_fail.then == engine.End("rejected", step.on_fail.then.reason)
    assert "FR-194" in step.on_fail.then.reason
