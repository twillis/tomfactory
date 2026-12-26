"""Scenario glue is read for what of the codebase's own code it imports past its step vocabulary and drivers, and
the vocabulary and drivers for what they offer (FR-206): factory/glue.py, over scratch checkouts built from
tests/drivers/runs.py's layered, and a tidy-tests run held to it."""
import re

import pytest

from factory import config, glue, inputs, workflows
from factory.store import open_store
from factory.workspace import Workspace
from tests.drivers.runs import PLAN, REVIEW, SOUND, git, layered, make_target, names, record, to_the_end
from tests.fake_agent import FakeAgent

X = "tests/test_x.py"
HELPERS = {"tests/helpers.py": "VALUE = 1\n"}


def glue_with(imports, body="    return 1\n"):
    """Scenario glue: these imports first, then one Given step with this body."""
    return imports + "from pytest_bdd import given\n\n\n@given('a number')\ndef _():\n" + body


def put(root, files):
    """These files written under `root`, uncommitted."""
    for name, text in files.items():
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text(text)
    return root


@pytest.fixture
def reached(tmp_path):
    """What glue.reaching_past names after a run wrote `written` on a layered() codebase also holding `committed`."""
    def run(written, committed=None, layers=True):
        target = make_target(tmp_path / "target", {**layered(layers=layers), **(committed or {})})
        checkout = Workspace.create(target, tmp_path / "ws", "factory/1-glue", git(target, "rev-parse", "HEAD"))
        put(checkout.path, written)
        return glue.reaching_past(checkout, config.read_target_config(target, checkout.base_commit))
    return run


@pytest.mark.fr("FR-206")
@pytest.mark.parametrize("written, committed, said", [
    ({X: glue_with("import nums\n")}, {}, "nums (line 1)"),
    ({X: glue_with("from nums import add\n")}, {}, "nums.add (line 1)"),
    ({X: glue_with("from nums import *\n")}, {}, "nums (line 1)"),
    ({X: glue_with("from . import helpers\n")}, HELPERS, "tests.helpers (line 1)"),        # relative, a test module
    ({X: glue_with("import tests.test_other\n")}, {"tests/test_other.py": "VALUE = 2\n"},  # another scenario's glue
     "tests.test_other (line 1)"),
    ({X: glue_with("import helpers\n")}, HELPERS, "helpers (line 1)"),                     # found through test_paths
    ({X: glue_with("import pkg\n")}, {"src/pkg/__init__.py": "VALUE = 3\n"}, "pkg (line 1)"),        # under src/
    ({X: glue_with("from conftest import shared\n")}, {"tests/conftest.py": "shared = 1\n"},  # a shared fixture
     "conftest.shared (line 1)"),
    ({X: glue_with("", "    import nums\n    return nums.add(1, 2)\n")}, {}, "nums (line 6)"),   # inside a step
    ({X: "import nums\nfrom pytest_bdd import scenarios\n\nscenarios('../features/adding.feature')\n"}, {},
     "nums (line 1)"),                                                                     # binds, defines no step
])
def test_glue_importing_the_codebases_own_code_past_its_drivers_is_named(reached, written, committed, said):
    assert reached(written, committed) == [f"{X}: {said}"]


@pytest.mark.fr("FR-206")
@pytest.mark.parametrize("written, committed, layers", [
    ({X: glue_with("import tests.drivers.numbers\nfrom steps.vocabulary import *\n")}, {}, True),
    ({X: glue_with("import os\nimport pytest\nimport pytest_bdd\n")}, {}, True),      # installed and standard
    ({X: glue_with("import nums\n") + "\n\n@given('two')\ndef _b():\n    return 2\n"},  # already there at the base
     {X: glue_with("import nums\n")}, True),
    ({X: glue_with("import os\nimport nums\n")}, {X: glue_with("import nums\n")}, True),   # only pushed down a line
    ({X: "import nums\n\n\ndef test_adds():\n    assert nums.add(1, 2) == 3\n"}, {}, True),  # a unit test
    ({"tests/steps/more.py": glue_with("import nums\n")}, {}, True),                      # in the vocabulary
    ({"tests/drivers/more.py": glue_with("import nums\n")}, {}, True),                    # in the drivers
    ({X: glue_with("import nums\n") + "def broken(:\n"}, {}, True),                       # does not parse
    ({X: glue_with("from nums import add\n")}, {}, False),                                # naming neither
])
def test_glue_through_the_drivers_or_held_to_none_is_not_named(reached, written, committed, layers):
    assert reached(written, committed, layers) == []


def step(decorator):
    """A vocabulary file of one function under this decorator."""
    return "from pytest_bdd import given, parsers, then, when\n\n\n" + decorator + "\ndef _(n=1):\n    return n\n"


A, STEPS = "tests/steps/a.py", ("tests/steps/",)


@pytest.mark.fr("FR-206")
@pytest.mark.parametrize("files, vocabulary, sentences", [
    ({A: step("@given('a number')")}, STEPS, [f"Given a number ({A})"]),
    ({A: step("@then(parsers.parse('it is {n:d}'))")}, STEPS, [f"Then it is {{n:d}} ({A})"]),
    ({A: step("@when(SAID)")}, STEPS, []),                                  # no string: skipped
    ({A: step("@pytest.fixture")}, STEPS, []),                              # no step word
    ({"tests/steps/b.py": step("@given('b')"), "tests/steps/deeper/a.py": step("@when('a')"),
      "tests/other.py": step("@given('other')")}, STEPS,                    # a folder: recursive, sorted, its own
     ["Given b (tests/steps/b.py)", "When a (tests/steps/deeper/a.py)"]),
    ({A: step("@given('a')"), "tests/steps/b.py": step("@given('b')")}, (A,), [f"Given a ({A})"]),   # a file named
    ({A: step("@given('a')")}, (), []),                                     # none named
])
def test_the_vocabulary_offers_each_step_sentence_with_its_file(tmp_path, files, vocabulary, sentences):
    root = put(tmp_path, files)
    assert glue.step_sentences(root, config.TargetConfig(step_vocabulary=vocabulary)) == sentences


COUNTING = ('import nums\n\n\ndef count_up():\n    """Counts up.\n\n    At length."""\n\n\n'
            'def _hidden():\n    """Not offered."""\n\n\nclass Counter:\n    """Counts."""\n\n'
            '    def tally(self):\n        """A method, not top-level."""\n')
ADD_UP = "tests/drivers/numbers.py: add_up (Adds the numbers up, through nums.)"


@pytest.mark.fr("FR-206")
@pytest.mark.parametrize("drivers, offered", [
    (("tests/drivers/",), ["tests/drivers/counting.py: count_up (Counts up.), Counter (Counts.)", ADD_UP]),
    (("tests/drivers/numbers.py",), [ADD_UP]),                                           # a file named, not a folder
    ((), []),                                                                            # none named
])
def test_the_drivers_offer_their_public_names_with_their_first_docstring_line(tmp_path, drivers, offered):
    root = put(tmp_path, {**layered(), "tests/drivers/counting.py": COUNTING})
    assert glue.driver_names(root, config.TargetConfig(drivers=drivers)) == offered


VOCABULARY, DRIVERS = ("tests/steps/",), ("tests/drivers/",)
GIVEN = "Given a number (tests/steps/vocabulary.py)"
NOT_HELD = "This codebase keeps no step vocabulary or drivers, so its scenario glue is not held to them."
SENT_BACK = "is sent back at this step"
RECORDED = "is recorded for the operator while this codebase moves its glue over"


@pytest.mark.fr("FR-206")
@pytest.mark.parametrize("chosen, present, absent", [
    ({}, [NOT_HELD], [SENT_BACK, RECORDED, GIVEN]),
    ({"step_vocabulary": VOCABULARY, "drivers": DRIVERS, "glue_check": "refuse"},
     [SENT_BACK, GIVEN, ADD_UP, "tests/steps/", "tests/drivers/"], [RECORDED, NOT_HELD, "none yet"]),
    ({"step_vocabulary": VOCABULARY, "drivers": DRIVERS, "glue_check": "warn"},
     [RECORDED, GIVEN, ADD_UP], [SENT_BACK, NOT_HELD]),
    ({"drivers": DRIVERS, "glue_check": "warn"}, [RECORDED, ADD_UP, "none yet"], [GIVEN, NOT_HELD]),
    ({"step_vocabulary": VOCABULARY, "glue_check": "refuse"}, [SENT_BACK, GIVEN, "none yet"], [ADD_UP, NOT_HELD]),
], ids=["naming neither", "refusing", "still moving over", "drivers only", "vocabulary only"])
def test_the_test_writer_is_told_the_vocabulary_drivers_and_what_befalls_glue_past_them(tmp_path, chosen, present,
                                                                                         absent):
    target = make_target(tmp_path / "target", layered())
    checkout = Workspace.create(target, tmp_path / "ws", "factory/1-glue", git(target, "rev-parse", "HEAD"))
    said = inputs.INPUTS["glue_layers"](inputs.Sources(None, None, checkout, config.TargetConfig(**chosen), None))
    said = " ".join(said.split())
    assert [phrase for phrase in present if phrase not in said] == [], said
    assert [phrase for phrase in absent if phrase in said] == [], said


@pytest.mark.fr("FR-206")
@pytest.mark.parametrize("name", ["write_tests", "mend_tests", "strengthen_tests", "tidy_tests"])
def test_each_test_writer_step_is_given_the_vocabulary_and_drivers_and_held_to_them(name):
    steps = [step for table in workflows.WORKFLOWS for step in table if step.name == name]
    assert steps, f"no workflow has {name}"
    for step in steps:
        assert "glue_layers" in step.inputs, f"{name} is not given the vocabulary and drivers"
        assert "glue_through_drivers" in step.checks and "glue_past_drivers" in step.smells, step
    assert "{{glue_layers}}" in (config.PROMPTS_DIR / f"{name}.md").read_text(), f"{name}'s prompt"


def tidied(imports, call):
    return {"envelope": {"summary": "moved the glue", "removed": [], "kept": ["test_adds"]},
            "files": {X: glue_with(imports, f"    return {call}(1, 2)\n")}}


@pytest.mark.fr("FR-206")
def test_a_tidy_tests_run_on_a_refusing_codebase_is_sent_back_to_tidy_tests(home, tmp_path, fake_notify):
    unit = {"tests/test_nums.py": "import nums\n\n\ndef test_adds():\n    assert nums.add(1, 2) == 3\n"}
    target = make_target(tmp_path / "target", {**layered("refuse"), **unit})
    fake = FakeAgent([{"envelope": PLAN}, tidied("from nums import add\n", "add"),
                      tidied("from drivers.numbers import add_up\n", "add_up"), SOUND, REVIEW])
    run, _ = to_the_end(target, fake, "Move the glue", run_kind="tidy-tests")
    store = open_store(home)
    assert names(store, run)[:5] == ["plan", "baseline", "tidy_tests", "tidy_tests", "test"]
    said = next(c for c in record(store, run, "tidy_tests", 0).checks if c["name"] == "glue_through_drivers")
    assert not said["passed"] and f"{X}: nums.add" in said["note"], said


def held_to_layers() -> str:
    """The manual's sections that name `step_vocabulary`, joined, with every run of whitespace made one space."""
    manual = (config.PACKAGE_DIR.parent / "docs" / "manual.md").read_text()
    parts = [part for part in re.split(r"^#{2,3} ", manual, flags=re.M) if "`step_vocabulary`" in part]
    return " ".join(" ".join(parts).split())


@pytest.mark.fr("FR-206")
@pytest.mark.parametrize("stated", [
    ("`step_vocabulary`", "`drivers`", "`glue_check`"),
    ("warn", "refuse", ".factory.toml"),                         # warn first, then refuse once the glue has moved
    ("src/", "conftest.py"),                                     # own code, and shared fixtures counting as it
    ("`glue_layers`",),
    ("`glue_through_drivers`", "`glue_past_drivers`"),
    ("`write_tests`", "`mend_tests`", "`strengthen_tests`", "`tidy_tests`"),
], ids=["the three settings", "warn until moved, then refuse", "what counts as own code", "the test writer's input",
        "the check and the smell", "on every test-writer step"])
def test_the_manual_says_how_a_codebases_glue_is_held_to_its_vocabulary_and_drivers(stated):
    said = held_to_layers()
    assert said, "the manual has no section naming `step_vocabulary`"
    assert [phrase for phrase in stated if phrase not in said] == [], said
