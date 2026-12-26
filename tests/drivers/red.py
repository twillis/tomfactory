"""The red driver (FR-206): the red check run over a fresh checkout of a scratch codebase, against a real pytest, and
what red ran. A codebase's test file, committed before the run, passes; the run's test files are written into the
checkout as the test writer leaves them, uncommitted."""
import dataclasses
from xml.etree import ElementTree

from factory import checks, config, operations
from factory.checks import CheckContext, CheckResult
from factory.engine import Step
from factory.store import Row
from factory.workspace import Workspace
from tests.drivers.runs import Said, commit_files, git

OLD = "def test_old_still_holds():\n    assert True\n"
NEW_FAILS = "def test_new_is_not_built():\n    assert 1 == 2, 'not built yet'\n"
NEW_PASSES = "def test_new_already_holds():\n    assert True\n"
NARROW = "python -m pytest -q -p no:cacheprovider --junitxml=red-report.xml {paths}"
NARROWED = {"red_command": NARROW, "test_report": "red-report.xml"}
STRICT = {**NARROWED, "test_command": "python -m pytest -q -p no:cacheprovider --junitxml=red-report.xml"}
CHECKOUT = "ws"     # the checkout's directory, under the test's tmp_path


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


def run_red(tmp_path, written, committed=None, settings=None, already_true=None, named_before=(),
            check="tests_fail_first") -> CheckResult:
    """The red check over a fresh checkout: `committed` is the codebase as the run found it, `written` what the test
    writer left (None deletes a file), `settings` what its .factory.toml adds. With `already_true`, the run's
    baseline names the tests there before, and each test writer attempt named `named_before`, then it."""
    codebase = {"tests/test_old.py": OLD, **(committed or {})}
    target = commit_files(operations.init_target(tmp_path / "target"), codebase)
    checkout = Workspace.create(target, tmp_path / CHECKOUT, "factory/1-red", git(target, "rev-parse", "HEAD"))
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


def red_said(*args, **kwargs) -> Said:
    """What the red check said, run as `run_red` runs it: whether it passed, and its note."""
    result = run_red(*args, **kwargs)
    return Said(result.passed, result.note)


def names_red_ran(tmp_path) -> set[str]:
    """The name of each test red ran last, as the checkout's red-report.xml names it: the focused run and the whole
    suite under STRICT both write it, and each run removes the last one's first."""
    report = tmp_path / CHECKOUT / "red-report.xml"
    return {case.get("name") for case in ElementTree.parse(report).getroot().iter("testcase")}
