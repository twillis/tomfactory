"""The shape smell (FR-174): what a step changed that fits none of the codebase's accepted shapes, found by the
codebase's own command and reported to the architect, never a gate. The factory knows no shapes."""
import pytest

from factory import checks, config, workflows
from tests.drivers.runs import BUILD, git, names, record, script

# A stand-in for a codebase's checker, committed in the target: a function whose name starts `odd` fits no shape.
CHECKER = '''\
import ast, json, pathlib, sys

found = []
for path in sorted(pathlib.Path(".").glob("*.py")):
    for node in ast.walk(ast.parse(path.read_text())):
        if isinstance(node, ast.FunctionDef) and node.name.startswith("odd"):
            found.append({"path": str(path), "name": node.name, "line_start": node.lineno,
                          "line_end": node.end_lineno, "note": "reads and writes"})
pathlib.Path(sys.argv[1]).write_text(json.dumps(found))
'''

ODD = "def greet(name=''):\n    return 'hello'\n\n\ndef odd_one():\n    return 1\n"
OLD_ODD = "def odd_old():\n    return 0\n"
CHECKED = 'shape_command = "python shapes.py shapes.json"\nshape_report = "shapes.json"\n'


def checked_files(checker=CHECKER):
    settings = config.DEFAULT_FACTORY_TOML.replace('shape_command = ""', "").replace('shape_report = ""', "")
    return {".factory.toml": settings + CHECKED, "shapes.py": checker, "old.py": OLD_ODD}


def shaped(step):
    return next(c for c in step.checks if c["name"] == "shapes")


@pytest.mark.fr("FR-174")
def test_a_changed_function_that_fits_no_shape_is_a_smell_and_reaches_the_architect(cycle):
    run, fake, store, target = cycle(script(build=dict(BUILD, files={"hello.py": ODD})), files=checked_files())
    assert run.outcome == "accepted" and names(store, run).count("build") == 1       # a flag, never a gate
    found = shaped(record(store, run, "build"))
    assert found["smell"] and not found["passed"]
    assert "hello.py:odd_one (reads and writes)" in found["note"] and "odd_old" not in found["note"]
    assert "hello.py:odd_one (reads and writes)" in fake.calls[4]["prompt"]          # the architect judges it
    assert "shapes.json" not in git(target, "ls-tree", "-r", "--name-only", run.branch).split()


@pytest.mark.fr("FR-174")
@pytest.mark.parametrize("files, words", [
    (None, "shapes are not checked on this codebase"),
    ("checked", "everything this step changed fits an accepted shape"),
    ("unreadable", "the shape command wrote no report the factory can read"),
], ids=["not checked", "all fit", "no readable report"])
def test_what_the_shape_smell_says_otherwise(cycle, files, words):
    given = {None: None, "checked": checked_files(),
             "unreadable": checked_files("import pathlib, sys\npathlib.Path(sys.argv[1]).write_text('[{}]')\n")}[files]
    run, _, store, _ = cycle(script(), files=given)
    assert run.outcome == "accepted" and words in shaped(record(store, run, "build"))["note"]


@pytest.mark.fr("FR-174")
@pytest.mark.parametrize("step", [s for table in workflows.WORKFLOWS for s in table if s.may_change == "not_tests"],
                         ids=lambda s: s.name)
def test_every_step_that_writes_code_checks_shapes(step):
    assert "shapes" in step.smells


@pytest.mark.fr("FR-174")
def test_a_finding_without_its_keys_is_no_report(tmp_path):
    report = tmp_path / "shapes.json"
    report.write_text('[{"path": "a.py", "name": "f"}]')
    assert checks.shape_findings(report) is None
