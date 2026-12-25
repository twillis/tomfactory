"""Glue of features/steps-and-drivers.feature (FR-206), bound one scenario at a time (FR-205). Each drives a run by the
fake agent through the carrier, on a scratch codebase that keeps a step vocabulary and drivers (conftest.layered).
Markers: tests/scenario_requirements.py."""
from pytest_bdd import given, scenario, then, when

from tests.conftest import SOUND, WRITE_TESTS, layered, names, record, script, signed_off

FEATURE = "steps-and-drivers.feature"
ADDING = "Feature: Adding\n  Scenario: Adding up\n    Then one and two add up to three\n"
REACHES = ("from pytest_bdd import scenario, then\n\nfrom nums import add\n\n\n"
           "@scenario('../features/adding.feature', 'Adding up')\ndef test_adding():\n    pass\n\n\n"
           "@then('one and two add up to three')\ndef _():\n    assert add(1, 2) == 3\n")


def wrote(glue):
    """The test writer's glue, tests/test_x.py."""
    return {"envelope": {"summary": "adding glue", "test_files": ["tests/test_x.py"], "edge_cases": ["one and two"]},
            "files": {"tests/test_x.py": glue}}


MENDED = {**WRITE_TESTS, "files": {**WRITE_TESTS["files"], "tests/test_x.py": None}}     # the glue taken out


@scenario(FEATURE, "Glue that reaches past the drivers is refused")
def test_glue_that_reaches_past_the_drivers_is_refused():
    pass


@given("a codebase that keeps a step vocabulary and drivers, and refuses glue that reaches past them")
def _refusing(ctx):
    ctx["files"] = layered("refuse")


@when("a run's scenario glue uses the codebase's own code directly")
def _reaching(ctx, cycle):
    files = signed_off({**ctx["files"], "features/adding.feature": ADDING})
    entries = script(write_tests=[wrote(REACHES), MENDED], architecture_review=SOUND)
    ctx["run"], ctx["fake"], ctx["store"], _ = cycle(entries, files=files)


@then("the run's tests are sent back, naming the glue file and what it reached")
def _sent_back(ctx):
    assert names(ctx["store"], ctx["run"])[:5] == ["plan", "baseline", "write_tests", "write_tests", "red"]
    first = record(ctx["store"], ctx["run"], "write_tests", 0)
    said = next(c for c in first.checks if c["name"] == "glue_through_drivers")
    assert not said["passed"], said
    assert "tests/test_x.py: nums.add" in said["note"] and "tests/drivers/" in said["note"], said["note"]
