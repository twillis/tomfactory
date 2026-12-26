"""A sprint codebase's planning dialogue, scripted, and the build after it."""
import pytest

from tests.drivers.runs import (ARCHITECT, BREAKS, BUILD, DOCUMENT, WRITE_TESTS, commit_files, planner_says, speaks,
                                sprint_settings, start)

CONVERGE = {"envelope": {"verdict": "accept", "unbuilt": [], "details": [], "requirement_changes": [],
                         "reasons": ["it matches the plan"], "ideals_broken": []}}
RETRO = {"envelope": {"summary": "fine", "worked": [], "did_not": [], "refinement": [], "opportunities": [],
                      "threats": []}}
BUILD_TO_THE_END = [WRITE_TESTS, BUILD, BREAKS, ARCHITECT, DOCUMENT, CONVERGE, RETRO]

NOTES = ("keep the greeting in one constant", "name the test for the empty case", "say why hello is lower case")
TAKEN, NOT_TAKEN = "Notes taken into the plan, when it was agreed", "Notes raised on this plan, not taken into it"


@pytest.fixture
def sprint(target):
    return commit_files(target, sprint_settings())


def noted(sprint, notes=NOTES, after=()):
    """A plan proposed aligned with the architect's first note and the plan check's others beside it."""
    return start(sprint, [speaks(), planner_says(), speaks(blocking=(), notes=list(notes[:1])),
                          speaks(blocking=(), notes=list(notes[1:])), *after])
