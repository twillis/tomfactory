"""Glue of features/steps-and-drivers.feature (FR-206), bound one scenario at a time (FR-205). Each drives a run by the
fake agent through the carrier, on a scratch codebase that keeps a step vocabulary and drivers (conftest.layered).
Markers: tests/scenario_requirements.py."""
from pytest_bdd import given, scenario, then, when

from factory import run_record
from tests.conftest import (BUILD, ORDER, SOUND, WRITE_TESTS, git, layered, names, record, script, section,
                            signed_off, told)

FEATURE = "steps-and-drivers.feature"
PLUGIN = {"pytest.ini": "[pytest]\naddopts = -p pytest_bdd.plugin\n"}      # no plugin loads unasked
ADDING = "Feature: Adding\n  Scenario: Adding up\n    Then one and two add up to three\n"
REACHES = ("from pytest_bdd import scenario, then\n\nfrom nums import add\n\n\n"
           "@scenario('../features/adding.feature', 'Adding up')\ndef test_adding():\n    pass\n\n\n"
           "@then('one and two add up to three')\ndef _():\n    assert add(1, 2) == 3\n")


def wrote(glue, more=None):
    """The test writer's glue, tests/test_x.py, and any other files it adds (a driver)."""
    return {"envelope": {"summary": "adding glue", "test_files": ["tests/test_x.py", *(more or {})],
                         "edge_cases": ["one and two"]},
            "files": {"tests/test_x.py": glue, **(more or {})}}


MENDED = {**WRITE_TESTS, "files": {**WRITE_TESTS["files"], "tests/test_x.py": None}}     # the glue taken out


@scenario(FEATURE, "Glue that reaches past the drivers is refused")
def test_glue_that_reaches_past_the_drivers_is_refused():
    pass


@given("a codebase that keeps a step vocabulary and drivers, and refuses glue that reaches past them")
@given("a codebase that keeps a step vocabulary and drivers")
def _refusing(ctx):
    ctx["files"] = layered("refuse")


@when("a run's scenario glue uses the codebase's own code directly")
def _reaching(ctx, cycle):
    if ctx.get("goes_on"):      # nothing sends the glue back: it fails before the build, which mends nums (below)
        files = signed_off({**ctx["files"], **PLUGIN, "features/adding.feature": THREE})
        entries = script(write_tests=wrote(ADDS_THREE), build=SUMS, architecture_review=SOUND)
    else:
        files = signed_off({**ctx["files"], "features/adding.feature": ADDING})
        entries = script(write_tests=[wrote(REACHES), MENDED], architecture_review=SOUND)
    ctx["run"], ctx["fake"], ctx["store"], ctx["target"] = cycle(entries, files=files)


@then("the run's tests are sent back, naming the glue file and what it reached")
def _sent_back(ctx):
    assert names(ctx["store"], ctx["run"])[:5] == ["plan", "baseline", "write_tests", "write_tests", "red"]
    first = record(ctx["store"], ctx["run"], "write_tests", 0)
    said = next(c for c in first.checks if c["name"] == "glue_through_drivers")
    assert not said["passed"], said
    assert "tests/test_x.py: nums.add" in said["note"] and "tests/drivers/" in said["note"], said["note"]


# The glue reuses the vocabulary's Given (star-imported, so pytest-bdd finds it) and reaches nums only through
# a driver the run adds; the scratch pytest puts tests/ on the path, so both are imported from there. Before the
# build nums has no double(), so the scenario fails for that reason; the build adds it.
DOUBLING = "Feature: Doubling\n  Scenario: Doubling a number\n    Given a number\n    Then doubled it is two\n"
DRIVER = ('"""Reaches nums\' doubling for the scenarios."""\nimport nums\n\n\n'
          'def doubled(value):\n    """A number doubled, through nums."""\n    return nums.double(value)\n')
THROUGH = ("from pytest_bdd import scenario, then\n\nfrom drivers.doubling import doubled\n"
           "from steps.vocabulary import *  # noqa: F403\n\n\n"
           "@scenario('../features/doubling.feature', 'Doubling a number')\ndef test_doubling():\n    pass\n\n\n"
           "@then('doubled it is two')\ndef _():\n    assert doubled(1) == 2\n")
DOUBLES = {**BUILD, "envelope": {**BUILD["envelope"], "files_changed": ["nums.py"]},
           "files": {"nums.py": "def add(a, b):\n    return a + b\n\n\ndef double(a):\n    return a * 2\n"}}


@scenario(FEATURE, "Glue that speaks only through the drivers is accepted")
def test_glue_that_speaks_only_through_the_drivers_is_accepted():
    pass


@when("a run's scenario glue uses only the vocabulary and the drivers")
@when("a run's test writer is asked for a scenario's glue")
def _through(ctx, cycle):
    files = signed_off({**ctx["files"], **PLUGIN, "features/doubling.feature": DOUBLING})
    entries = script(write_tests=wrote(THROUGH, {"tests/drivers/doubling.py": DRIVER}), build=DOUBLES,
                     architecture_review=SOUND)
    ctx["run"], ctx["fake"], ctx["store"], _ = cycle(entries, files=files)


@then("the run's tests go on to fail before the build, as before")
def _as_before(ctx):
    store, run = ctx["store"], ctx["run"]
    assert names(store, run) == ORDER
    said = next(c for c in record(store, run, "write_tests").checks if c["name"] == "glue_through_drivers")
    assert said["passed"], said
    red = record(store, run, "red")
    assert red.passed and "has no attribute 'double'" in red.produced["output"], red.produced
    assert (run.outcome, record(store, run, "test").passed) == ("accepted", True)


# Warned, the glue's own reach (`from nums import add`, line 3) is kept, so it must fail before the build on its
# own: nums.add takes two numbers, and the build lets it take any number of them.
THREE = "Feature: Adding\n  Scenario: Adding three\n    Then one, two and three add up to six\n"
ADDS_THREE = ("from pytest_bdd import scenario, then\n\nfrom nums import add\n\n\n"
              "@scenario('../features/adding.feature', 'Adding three')\ndef test_adding_three():\n    pass\n\n\n"
              "@then('one, two and three add up to six')\ndef _():\n    assert add(1, 2, 3) == 6\n")
SUMS = {**BUILD, "envelope": {**BUILD["envelope"], "files_changed": ["nums.py"]},
        "files": {"nums.py": "def add(*values):\n    return sum(values)\n"}}


@scenario(FEATURE, "A codebase still moving over is only warned")
def test_a_codebase_still_moving_over_is_only_warned():
    pass


@given("a codebase that keeps a step vocabulary and drivers, and only warns about glue that reaches past them")
def _warning(ctx):
    ctx["files"], ctx["goes_on"] = layered("warn"), True


@then("the run goes on, and its record names the glue file and what it reached")
def _recorded(ctx):
    store, run = ctx["store"], ctx["run"]
    assert names(store, run) == ORDER        # write_tests once, never sent back
    assert run.outcome == "accepted", run.reason
    smells = section(git(ctx["target"], "show", f"{run.branch}:{run_record.name(run)}"), "## Smells")
    assert "glue_past_drivers" in smells and "tests/test_x.py: nums.add" in smells, smells


@scenario(FEATURE, "The test writer is shown the vocabulary to reuse")
def test_the_test_writer_is_shown_the_vocabulary_to_reuse():
    pass


@then("it is given the vocabulary's step sentences and the drivers, to reuse before it writes new ones")
def _shown(ctx):
    prompt = told(ctx["fake"], "# Task: write the tests")
    for shown in ("Given a number (tests/steps/vocabulary.py)", "tests/drivers/numbers.py", "add_up"):
        assert shown in prompt, shown
    # ...and told to reuse them before writing new ones, the instruction standing before what it lists.
    reuse = "Reuse a step sentence below before writing a new one"
    assert reuse in prompt, prompt
    assert prompt.index(reuse) < prompt.index("Given a number (tests/steps/vocabulary.py)"), prompt


# Naming neither, the codebase is refusing (glue_check), so only the empty layers keep its reaching glue unchecked.
@scenario(FEATURE, "A codebase that keeps no drivers is not checked")
def test_a_codebase_that_keeps_no_drivers_is_not_checked():
    pass


@given("a codebase that keeps no step vocabulary or drivers")
def _unlayered(ctx):
    ctx["files"], ctx["goes_on"] = layered("refuse", layers=False), True


@then("the run's tests go on as before")
def _unchecked(ctx):
    store, run = ctx["store"], ctx["run"]
    assert names(store, run) == ORDER        # write_tests once, never sent back
    said = next(c for c in record(store, run, "write_tests").checks if c["name"] == "glue_through_drivers")
    assert said["passed"], said
    red = record(store, run, "red")
    assert red.passed and "add() takes 2 positional arguments" in red.produced["output"], red.produced
