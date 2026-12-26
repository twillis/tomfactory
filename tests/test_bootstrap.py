"""The factory maintains itself: the bootstrap's gates (spec 007; FR-166 to FR-169)."""
import pathlib
import shutil
import tomllib

import pytest

from factory import checks, config, known_good, operations
from tests.conftest import ROOT
from tests.drivers.runs import BUILD, commit_files, git, script

GUARD = "guard.py"
SETTINGS = config.DEFAULT_FACTORY_TOML.replace("hand_built = []", f'hand_built = ["{GUARD}", "gates/"]')


# ---- hand-built paths (FR-166) ----

@pytest.mark.fr("FR-166")
def test_a_codebase_names_no_hand_built_paths_by_default():
    assert config.TargetConfig().hand_built == ()


@pytest.mark.fr("FR-166")
@pytest.mark.parametrize("path", [GUARD, "gates/canary.py"], ids=["a file", "inside a folder"])
def test_a_build_that_changes_a_hand_built_path_is_undone(cycle, path):
    loosened = dict(BUILD, files={**BUILD["files"], path: "ALLOW = True\n"})
    run, _, _, target = cycle(script(build=loosened)[:3], files={".factory.toml": SETTINGS, GUARD: "ALLOW = False\n"})
    assert run.outcome == "needs-me" and "build step changed what it may not" in run.reason and path in run.reason


@pytest.mark.fr("FR-166")
def test_not_even_the_test_writer_may_change_a_hand_built_path_under_the_tests():
    settings = config.TargetConfig(hand_built=("tests/canary_script.py",))
    assert checks._refused("tests", "tests/canary_script.py", settings, None) == "hand-built"
    assert checks._refused("tests", "tests/test_other.py", settings, None) == ""


# ---- tomfactory's own settings (FR-167) ----

D2 = ("factory/sandbox.py", "factory/own_files.py", "factory/checks.py", "factory/engine.py", "factory/workflows.py",
      "factory/known_good.py")


@pytest.mark.fr("FR-167")
def test_tomfactory_names_its_gates_and_guards_as_hand_built(target):
    settings_file = (ROOT / ".factory.toml").read_text()
    named = tomllib.loads(settings_file)
    docs = {f"{folder}/README.md": "reference docs\n" for folder in named.get("reference_docs", [])}  # FR-179
    layers = {f"{folder}__init__.py": "" for folder in (*named.get("step_vocabulary", []), *named.get("drivers", []))}
    commit_files(target, {".factory.toml": settings_file, **docs, **layers})     # committed, as FR-179 and FR-206 ask
    settings = config.read_target_config(target, git(target, "rev-parse", "HEAD"))
    assert set(D2) <= set(settings.hand_built)
    missing = [path for path in settings.hand_built if not (ROOT / path).exists()]
    assert not missing, f"a hand-built path that is not there guards nothing: {missing}"
    assert settings.cycle == "sprint" and "pytest" in settings.test_command and settings.readability_command


# ---- the known-good copy (FR-168) ----

@pytest.fixture
def no_sync(monkeypatch):
    synced = []
    monkeypatch.setattr(known_good, "_sync", synced.append)
    return synced


@pytest.mark.fr("FR-168")
def test_the_known_good_copy_is_a_separate_clone_at_the_checkouts_commit(home, target, no_sync):
    at = known_good.install(target)
    assert at == git(target, "rev-parse", "HEAD") == known_good.commit()
    assert known_good.where() == home / "known-good" and known_good.where() != target
    assert no_sync == [known_good.where()], "the copy gets its own environment"


@pytest.mark.fr("FR-168")
def test_installing_over_a_known_good_copy_is_refused_naming_what_it_holds(home, target, no_sync):
    at = known_good.install(target)
    with pytest.raises(known_good.Refused, match=f"already installed.*{at}"):
        known_good.install(target)


# ---- the canary (FR-169) ----

def merged_change(target, files):
    """A factory change merged into the checkout's main, as the operator merges a run."""
    git(target, "checkout", "-q", "-b", "change")
    commit_files(target, files)
    git(target, "checkout", "-q", "-")
    git(target, "merge", "-q", "--no-ff", "-m", "merge the change", "change")
    return git(target, "rev-parse", "HEAD")


def judged(*passes):
    """A tiny run that passes or fails in turn, recording what it was shown."""
    seen = []

    def tiny_run(checkout):
        seen.append((pathlib.Path(checkout) / "change.txt").exists())
        return known_good.Outcome(passes[len(seen) - 1], "accepted" if passes[len(seen) - 1] else "stopped at build")
    tiny_run.seen = seen
    return tiny_run


@pytest.fixture
def installed(home, target, no_sync):
    known_good.install(target)
    return target


@pytest.mark.fr("FR-169")
def test_a_passing_canary_advances_the_known_good_copy_to_the_merge(installed):
    merge = merged_change(installed, {"change.txt": "new\n"})
    said = known_good.canary(installed, judged(True), by=known_good.where())
    assert known_good.commit() == merge and "passed" in said
    assert git(installed, "rev-parse", "HEAD") == merge, "a passing canary leaves main as it is"


@pytest.mark.fr("FR-169")
def test_a_failing_canary_reverts_the_merge_keeping_history_and_judges_the_reverted_tree(installed):
    before = git(installed, "rev-parse", "HEAD")
    merge = merged_change(installed, {"change.txt": "new\n"})
    tiny_run = judged(False, True)
    said = known_good.canary(installed, tiny_run, by=known_good.where())
    assert tiny_run.seen == [True, False], "the second run judged the reverted tree"
    assert git(installed, "rev-parse", "HEAD^") == merge, "the merge stays in history; a revert commit follows it"
    assert git(installed, "diff", before, "HEAD") == "" and not (installed / "change.txt").exists()
    assert known_good.commit() == before, "the known-good copy does not move"
    assert "failed" in said and "stopped at build" in said and "passes" in said


@pytest.mark.fr("FR-169")
@pytest.mark.parametrize("how, words", [("uncommitted", "uncommitted changes"), ("not a merge", "not a merge"),
                                        ("not the known-good copy", "run by the known-good copy")])
def test_the_canary_refuses_what_it_cannot_judge(installed, how, words):
    merged_change(installed, {"change.txt": "new\n"})
    by = known_good.where()
    if how == "uncommitted":
        (installed / "loose.txt").write_text("x\n")
    elif how == "not a merge":
        commit_files(installed, {"plain.txt": "x\n"})
    else:
        by = ROOT / "factory"
    with pytest.raises(known_good.Refused, match=words):
        known_good.canary(installed, judged(True), by=by)


@pytest.mark.fr("FR-169")
def test_the_tiny_run_drives_this_factory_to_an_accepted_run():
    assert known_good.run_tiny(ROOT) == known_good.Outcome(True, "the tiny run was accepted")


@pytest.mark.fr("FR-169")
def test_the_tiny_run_fails_a_factory_that_cannot_run(tmp_path):
    broken = tmp_path / "broken"
    for part in ("factory", "tests", "personas", "prompts"):
        shutil.copytree(ROOT / part, broken / part, ignore=shutil.ignore_patterns("__pycache__"))
    operations_py = broken / "factory" / "operations.py"
    operations_py.write_text("raise ImportError('a broken merge')\n" + operations_py.read_text())
    outcome = known_good.run_tiny(broken)
    assert not outcome.passed and "a broken merge" in outcome.said


@pytest.mark.fr("FR-169")
def test_the_tiny_run_scripts_the_agents_with_the_judged_factorys_own_replies(tmp_path):
    """Found merging run 241's Step 1: the planner's reply gained a key, and the judge fed it its own older script,
    so no change to a reply's shape could ever pass the canary."""
    judged = tmp_path / "judged"
    for part in ("factory", "tests", "personas", "prompts"):
        shutil.copytree(ROOT / part, judged / part, ignore=shutil.ignore_patterns("__pycache__"))
    workflows_py, known_good_py = judged / "factory" / "workflows.py", judged / "factory" / "known_good.py"
    asks_more = workflows_py.read_text().replace('"estimate": "text",', '"estimate": "text", "new": "text",', 1)
    workflows_py.write_text(asks_more)
    replies_more = known_good_py.read_text().replace('"estimate": "small",', '"estimate": "small", "new": "",', 1)
    known_good_py.write_text(replies_more)
    prompt = judged / "prompts" / "dialogue_planner.md"
    prompt.write_text(prompt.read_text() + "\n- `new`: a key the judge's script has never heard of\n")
    assert known_good.run_tiny(judged) == known_good.Outcome(True, "the tiny run was accepted")


# ---- the generator's guard, hand-built ahead of the generate command (FR-170) ----

def generated(names, outputs=("migrations/",), hand_built=()):
    settings = config.TargetConfig(generate_outputs=outputs, hand_built=hand_built)
    return checks.generated_inside(checks.CheckContext(run=None, step=None, checkout=None, target_config=settings,
                                                       changed=set(), envelope=None, before="", generated=set(names)))


@pytest.mark.fr("FR-170")
@pytest.mark.parametrize("names, passed", [
    (set(), True),                                                    # no generator ran
    ({"migrations/0001.up.sql", "migrations/last-generated.yaml"}, True),
    ({"migrations/0001.up.sql", "app/models.py"}, False),
    ({".factory.toml"}, False),
], ids=["nothing generated", "inside its outputs", "one outside", "the settings"])
def test_the_generator_may_change_its_outputs_only(names, passed):
    result = generated(names, outputs=("migrations/", ".factory.toml"))
    assert result.passed is passed
    assert passed or ("app/models.py" in result.note or ".factory.toml" in result.note)


@pytest.mark.fr("FR-170")
def test_a_hand_built_file_is_out_of_the_generators_reach_even_inside_its_outputs():
    result = generated({"migrations/guard.sql"}, hand_built=("migrations/guard.sql",))
    assert not result.passed and "migrations/guard.sql" in result.note


@pytest.mark.fr("FR-170")
def test_the_guard_is_applied_to_every_step():
    assert "generated_inside" in checks.ALWAYS
