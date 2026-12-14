"""No step may change a hand-built or protected file, and the factory says so before a build tries (FR-184): the
dialogue planner names the files its plan gives a later step, and the guard's note says why it refused each file."""
from types import SimpleNamespace

import pytest

from factory import checks, config, engine, workflows
from factory.engine import Step

HAND_BUILT = ("factory/checks.py", "features/")


def planned(edits):
    settings = config.TargetConfig(hand_built=HAND_BUILT)
    context = checks.CheckContext(run=None, step=None, checkout=None, target_config=settings, changed=set(),
                                  envelope={"edits": edits}, before="")
    return checks.get("plan_edits_allowed")(context)


@pytest.mark.fr("FR-184")
@pytest.mark.parametrize("edits, named", [
    ([], None),
    (["factory/operations.py"], None),
    (["factory/checks.py"], "factory/checks.py"),                   # a hand-built file
    (["features/greeting.feature"], "features/greeting.feature"),   # inside a hand-built folder
    (["`./factory/checks.py`"], "factory/checks.py"),               # as a path is written in prose
    ([".factory.toml"], ".factory.toml"),                           # protected
])
def test_a_plan_that_gives_a_later_step_a_file_no_step_may_change_is_sent_back(edits, named):
    result = planned(edits)
    assert result.passed == (named is None)
    if named:
        assert named in result.note and "before approval" in result.note


def refused(scope, changed, **settings):
    step = Step("x", "agent", persona="code_writer", on_pass="y", may_change=scope)
    context = checks.CheckContext(run=None, step=step, checkout=None,
                                  target_config=config.TargetConfig(**settings), changed=set(changed),
                                  envelope=None, before="")
    return checks.get("changes_allowed")(context)


HAND_BUILT_NOTE = "hand-built, and no step may change them: tests/canary.py"


@pytest.mark.fr("FR-184")
@pytest.mark.parametrize("scope, changed, settings, says", [
    ("tests", ["tests/canary.py"], {"hand_built": ("tests/canary.py",)}, [HAND_BUILT_NOTE]),
    ("tests", [".factory.toml"], {}, ["how a run is judged", ".factory.toml"]),
    ("tests", ["tests/canary.py", "app.py"], {"hand_built": ("tests/canary.py",)},
     [HAND_BUILT_NOTE, "tests only; it changed: app.py"]),
    ("docs", [config.IDEALS_FILE], {"docs_paths": ("docs/", config.IDEALS_FILE)},     # allowed today: no longer
     ["how a run is judged", config.IDEALS_FILE]),
])
def test_the_guard_says_why_it_refused_each_file(scope, changed, settings, says):
    result = refused(scope, changed, **settings)
    assert not result.passed and all(part in result.note for part in says), result.note


@pytest.mark.fr("FR-184")
@pytest.mark.parametrize("table, planner", [
    (workflows.STEPS, "plan"),                          # a change or tidy run's plain planner
    (workflows.SPRINT_STEPS, "dialogue_planner"),
], ids=["plain", "dialogue"])
def test_every_planner_is_told_what_no_step_may_change_and_is_checked_for_it(table, planner):
    step = engine.get(planner, table)
    assert "plan_edits_allowed" in step.checks and step.envelope["edits"] == "list"
    assert "untouchable" in step.inputs                 # told up front, not by being sent back


@pytest.mark.fr("FR-184")
def test_the_untouchable_input_lists_the_hand_built_paths_and_the_protected_files():
    from factory import inputs
    settings = config.TargetConfig(hand_built=("factory/checks.py", "features/"))
    told = inputs.INPUTS["untouchable"](SimpleNamespace(settings=settings))
    assert all(f"`{path}`" in told for path in (*settings.hand_built, *checks.PROTECTED))
