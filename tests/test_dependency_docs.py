"""FR-179: a codebase's agents are told where its dependencies' reference docs and installed source are, and its
setup command runs once before the planning dialogue, so the planners can read what is already installed."""
import json
import pathlib

import pytest

from factory import config, operations
from factory.store import open_store
from tests.conftest import commit_files, drive_with, git, planner_says, speaks, sprint_settings
from tests.fake_agent import FakeAgent
from tests.test_built_on import framework  # noqa: F401  (the codebase the target is built on, as FR-164 sets it up)

ADDED_LIBRARY = ("first test run", "measurement")      # the paragraph on a library the run adds, in every prompt
LIB = {"docs/reference/lib.md": "# lib\n\nCall lib.go().\n"}


def settings_with(**values):
    """The sprint settings, with each named setting set to its value: replaced where the file names it, else added."""
    toml = sprint_settings()[".factory.toml"]
    kept = [line for line in toml.splitlines() if not line.startswith(tuple(f"{name} =" for name in values))]
    return {".factory.toml": "\n".join([*kept, *(f"{name} = {json.dumps(v)}" for name, v in values.items())]) + "\n"}


def one_round(target, values, files=None):
    """Commit the settings and files, drive one dialogue round, and return what the analyst saw, and the fake."""
    seen = {}

    def analyst(call):
        seen["prompt"], cwd = call["prompt"], pathlib.Path(call["cwd"])
        seen["marker"] = (cwd / ".venv" / "marker").exists()
        seen["uncommitted"] = git(cwd, "status", "--porcelain").strip()
        seen["last_commit"] = git(cwd, "log", "-1", "--format=%s").strip()
        return speaks()

    commit_files(target, {**(files or {}), **settings_with(**values)})
    fake = drive_with(FakeAgent([analyst, planner_says(), speaks(blocking=()), speaks(blocking=())]))
    seen["run"] = operations.request("Add a greeting", target)
    return seen, fake


@pytest.mark.fr("FR-179")
@pytest.mark.parametrize("values, files, built_on, present, absent", [
    ({}, {}, False, ["names no reference docs for its dependencies"], []),
    ({"reference_docs": ["docs/reference"]}, LIB, False, ["\n- `docs/reference`\n"], ["`docs/reference/`"]),
    ({"installed_path": "site"}, {"site/lib.py": "x = 1\n"}, False, ["`site/`", "never change"],
     ["Nothing is installed there yet"]),
    ({"installed_path": "site"}, {}, False, ["`site/`", "Nothing is installed there yet"], []),
    ({"installed_path": "site"}, {}, True, ["`site/`", "except `framework`"], []),
], ids=["neither", "reference docs", "installed", "nothing installed yet", "built on another"])
def test_the_agents_are_told_where_their_dependencies_docs_and_installed_source_are(
        home, target, framework, fake_notify, values, files, built_on, present, absent):  # noqa: F811
    if built_on:
        values = {**values, "readable_docs": [f"{framework}:docs"]}
    prompt = one_round(target, values, files)[0]["prompt"]
    for text in [*ADDED_LIBRARY, *present]:
        assert text in prompt, text
    for text in absent:
        assert text not in prompt, text
    if built_on:        # FR-164's rule comes first, and the invitation to read installed source leaves it out
        assert prompt.index("never from its source") < prompt.index("`site/`")
    else:
        assert "except `" not in prompt


@pytest.mark.fr("FR-179")
@pytest.mark.parametrize("values, files, refused, says", [
    ({"reference_docs": ["docs/missing.md"]}, {}, "reference_docs", "commit it"),
    ({"reference_docs": ["/abs/docs"]}, {}, "reference_docs", "inside the codebase"),
    ({"reference_docs": ["../other/docs"]}, {}, "reference_docs", "inside the codebase"),
    ({"installed_path": "/usr/lib"}, {}, "installed_path", "inside the codebase"),
    ({"installed_path": "../x"}, {}, "installed_path", "inside the codebase"),
    ({"reference_docs": ["docs/reference"]}, LIB, None, None),
], ids=["not committed", "absolute docs", "docs outside", "absolute installed", "installed outside", "accepted"])
def test_reference_docs_and_installed_path_outside_the_codebase_or_uncommitted_are_refused(
        target, values, files, refused, says):
    commit_files(target, {**files, **settings_with(**values)})
    head = git(target, "rev-parse", "HEAD")
    if refused is None:
        assert config.read_target_config(target, head).reference_docs == ("docs/reference",)
        return
    with pytest.raises(config.ConfigError, match=refused) as error:
        config.read_target_config(target, head)
    assert says in str(error.value)


MAKES_VENV = ("python -c \"import pathlib; pathlib.Path('.venv').mkdir(exist_ok=True);"
              " pathlib.Path('.venv/marker').write_text('x'); pathlib.Path('uv.lock').write_text('locked')\"")
FAILS = "python -c 'import sys; print(\"no such package\"); sys.exit(3)'"


@pytest.mark.fr("FR-179")
@pytest.mark.parametrize("values, passed, note_says", [
    ({"setup_command": MAKES_VENV}, True, None),
    ({"setup_command": FAILS}, False, "no such package"),
    ({"setup_command": MAKES_VENV, "tools": ["a-program-nobody-has"]}, False, "a-program-nobody-has"),
], ids=["passed", "failed", "unavailable"])
def test_setup_runs_once_before_planning_and_never_stops_the_dialogue(home, target, fake_notify, values, passed,
                                                                      note_says):
    seen, fake = one_round(target, values)
    ran = open_store(home).query("events", {"run_id": seen["run"].id, "kind": "set_up"})
    assert len(ran) == 1
    assert ran[0].payload["passed"] is passed
    if passed:
        assert seen["marker"] and ran[0].payload["note"] == ""      # installed before the analyst read the checkout
        assert seen["uncommitted"] == "" and seen["last_commit"].startswith("Set up before planning")  # its own commit
    else:
        assert note_says in ran[0].payload["note"]
    assert len(fake.calls) == 4 and fake.script == []               # all four speakers ran
