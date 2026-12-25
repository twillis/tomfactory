"""Scenario glue is read for what of the codebase's own code it imports past its step vocabulary and drivers
(FR-206): factory/glue.py, over scratch checkouts built from conftest.layered, and a tidy-tests run held to it."""
import pytest

from factory import config, glue
from factory.store import open_store
from factory.workspace import Workspace
from tests.conftest import PLAN, REVIEW, SOUND, git, layered, make_target, names, record, to_the_end
from tests.fake_agent import FakeAgent

X = "tests/test_x.py"
HELPERS = {"tests/helpers.py": "VALUE = 1\n"}


def glue_with(imports, body="    return 1\n"):
    """Scenario glue: these imports first, then one Given step with this body."""
    return imports + "from pytest_bdd import given\n\n\n@given('a number')\ndef _():\n" + body


@pytest.fixture
def reached(tmp_path):
    """What glue.reaching_past names after a run wrote `written` on a layered() codebase also holding `committed`."""
    def run(written, committed=None, layers=True):
        target = make_target(tmp_path / "target", {**layered(layers=layers), **(committed or {})})
        checkout = Workspace.create(target, tmp_path / "ws", "factory/1-glue", git(target, "rev-parse", "HEAD"))
        for name, text in written.items():
            (checkout.path / name).parent.mkdir(parents=True, exist_ok=True)
            (checkout.path / name).write_text(text)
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
