"""Breaks tried over a real checkout and a real pytest, with the factory's records as the break checks read them
(FR-185, FR-194)."""
import dataclasses
from dataclasses import dataclass, field

import pytest

from factory import checks, config, operations
from factory.checks import CheckContext
from factory.engine import Step
from factory.store import Row
from factory.workspace import Workspace
from tests.drivers.red import NARROWED
from tests.drivers.runs import commit_files, git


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


class WithBreaks(Records):
    """The records as `check_scenario_breaks` reads them: the break check's result, and the baseline's scenarios."""

    def __init__(self, tried, before=()):
        super().__init__()
        self.steps["try_breaks"] = [Row(checks=[{**dataclasses.asdict(tried), "name": checks.BREAKS_CHECK}])]
        self.steps["baseline"] = [Row(checks=[{"name": "baseline", "scenarios": list(before)}])]


BDD = " -p pytest_bdd.plugin --cucumberjson=scenarios.json"      # the fake codebases load no plugin unasked
SCENARIOS = {"red_command": NARROWED["red_command"] + BDD, "test_report": "red-report.xml",
             "scenario_report": "scenarios.json", "hand_built": ("features/",)}
REPORTS_IGNORED = config.DEFAULT_GITIGNORE + "red-report.xml\nscenarios.json\n"

# ---- a run that changed calc.py and three test files, one binding the operator's scenario ----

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


@dataclass(frozen=True)
class Tried:
    """What trying the breaks did: each break's test files as the red command was given them, the scenarios counted as
    failing under a break, and the check's note."""
    ran: list[list[str]]
    scenarios: list[str]
    note: str
    _result: object = field(repr=False, compare=False)
    _context: object = field(repr=False, compare=False)

    def scenarios_caught(self) -> bool:
        """Whether `check_scenario_breaks`, reading what was tried, finds each scenario the run bound fell under a
        break."""
        judging = dataclasses.replace(self._context, store=WithBreaks(self._result),
                                      step=Step("check_scenario_breaks", "code", on_pass="architecture_review"))
        return checks.get("scenarios_caught_breaks")(judging).passed


@pytest.fixture
def tried(tmp_path, monkeypatch):
    """Tries `breaks` over a checkout whose run changed calc.py and the three test files; gives what was tried."""
    def run(breaks):
        ignored = REPORTS_IGNORED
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
        result = checks.get("tests_caught_breaks")(context)
        return Tried(ran, result.scenarios, result.note, result, context)
    return run
