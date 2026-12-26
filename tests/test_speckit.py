"""Spec kit, where the target uses it: the planner writes spec kit's documents, and the
factory's code — never an agent — runs spec kit's scripts (FR-051 to FR-053).

These tests need the `specify` command, which sets spec kit up in a new codebase.
"""
import json
import shutil

import pytest

from factory import operations, records, speckit, workflows
from factory.store import open_store
from factory.workspace import Workspace
from tests.drivers.runs import (BREAKS, ARCHITECT, BUILD, commit_files, DOCUMENT, drive_with, git, PLAN, script,
                                to_the_end, WRITE_TESTS)
from tests.fake_agent import FakeAgent

pytestmark = pytest.mark.skipif(shutil.which("specify") is None, reason="the specify command is not installed")

WHEN = "20261119-145203"                          # every run in this file is requested at this moment
BRANCH = f"factory/{WHEN}-add-a-greeting-page"
FEATURE = f"specs/{WHEN}-add-a-greeting-page"     # the feature folder carries the branch's name (FR-087)
REQUEST = "Add a greeting page"


@pytest.fixture(autouse=True)
def requested_at_a_known_time(monkeypatch):
    monkeypatch.setattr(records, "stamp", lambda moment: WHEN)


@pytest.fixture
def kit_target(tmp_path):
    return operations.init_target(tmp_path / "kit-target", spec_kit=True)


RETRO = {"envelope": {"summary": "a clean sprint", "worked": ["one approval"], "did_not": [], "refinement": [],
                      "opportunities": [], "threats": []}}
ACCEPT = {"verdict": "accept", "unbuilt": [], "details": ["a dict was used where the plan said a list"],
          "requirement_changes": [], "reasons": ["it matches the approved documents"], "ideals_broken": []}
KIT_ORDER = ["specify", "clarify", "plan", "tasks", "analyze", "write_tests", "build", "propose_breaks",
             "architecture_review", "document", "converge", "retro"]


def kit_script(**changes):
    """What each persona "does" on a spec kit target, in the order they are called. A list gives one entry per call."""
    entries = {
        "specify": {"envelope": {"summary": "the specification is written", "assumptions": ["names are plain text"]},
                    "files": {f"{FEATURE}/spec.md": "# Feature Specification: greeting\n\nFR-001: it greets.\n"}},
        "clarify": {"envelope": {"plan": f"It greets by name. Full text: {FEATURE}/spec.md",
                                 "clarified": ["an empty name greets the world"]},
                    "files": {f"{FEATURE}/spec.md": "# Feature Specification: greeting\n\nFR-001: it greets.\n"
                                                    "\n## Clarifications\n\n- an empty name greets the world\n"}},
        "plan": {"envelope": dict(PLAN, plan=f"One module. Full text: {FEATURE}/plan.md"),
                 "files": {f"{FEATURE}/plan.md": "# Implementation Plan: greeting\n\nOne module.\n"}},
        "tasks": {"envelope": {"summary": "two tasks, the test first"},
                  "files": {f"{FEATURE}/tasks.md": "- [ ] T001 write the failing test\n- [ ] T002 make it pass\n"}},
        "analyze": {"envelope": {"plan": f"Plan and tasks agree with the specification. See {FEATURE}/",
                                 "findings": []}},
        "write_tests": WRITE_TESTS, "build": BUILD, "propose_breaks": BREAKS, "architecture_review": ARCHITECT,
        "document": DOCUMENT,
        "converge": {"envelope": ACCEPT},
        "retro": RETRO,
    }
    entries.update(changes)
    flat = []
    for name in KIT_ORDER:
        flat += entries[name] if isinstance(entries[name], list) else [entries[name]]
    return flat


@pytest.mark.fr("FR-051")
def test_init_target_can_set_spec_kit_up(kit_target, tmp_path):
    assert git(kit_target, "status", "--porcelain") == ""
    tracked = git(kit_target, "ls-files").split()
    assert ".specify/scripts/bash/setup-plan.sh" in tracked and ".factory.toml" in tracked
    assert any(name.startswith(".claude/skills/speckit-plan/") for name in tracked)
    assert speckit.available(kit_target)
    assert not speckit.available(operations.init_target(tmp_path / "plain"))


@pytest.fixture
def specified(kit_target, tmp_path):
    """A checkout of the spec kit target in which this run has specified, planned and listed its tasks."""
    checkout = Workspace.create(kit_target, tmp_path / "ws", BRANCH, git(kit_target, "rev-parse", "HEAD"))
    speckit.prepare(("specify", "plan", "tasks"), checkout, REQUEST)
    return checkout


@pytest.mark.fr("FR-051")
@pytest.mark.fr("FR-053")
@pytest.mark.parametrize("commands, made, starts, said", [
    (("specify",), "spec.md", "# Feature Specification", ["Specification Quality Validation"]),
    (("plan",), "plan.md", "", ["Constitution Check"]),              # the target's own text for the command
    (("tasks",), "tasks.md", "# Tasks:", ["### /speckit-tasks"]),     # the template, without its own header
    (("analyze", "checklist"), None, "", ["### /speckit-analyze", "### /speckit-checklist"]),
    (("clarify",), None, "", ["### /speckit-clarify"]),
    (("implement",), None, "", ["### /speckit-implement"]),
    (("converge",), None, "", ["### /speckit-converge"]),
])
def test_prepare_runs_each_commands_script_and_gives_its_own_instructions(specified, commands, made, starts, said):
    kit = speckit.prepare(commands, specified, REQUEST)
    assert FEATURE in json.dumps(kit["context"])                            # what the script reported
    if made:
        assert (specified.path / FEATURE / made).read_text().startswith(starts)
    places = [kit["instructions"].find(words) for words in said]
    assert -1 not in places and places == sorted(places), kit["instructions"][:300]
    assert "already been run" in kit["instructions"]                      # the factory's own preface
    assert json.loads((specified.path / ".specify" / "feature.json").read_text()) == {"feature_directory": FEATURE}


@pytest.mark.fr("FR-053")
def test_a_revision_writes_the_same_feature_and_a_new_run_a_new_one(specified, kit_target, tmp_path):
    assert speckit.prepare(("specify", "plan"), specified, REQUEST)["context"]["feature_directory"] == FEATURE
    assert sorted(p.name for p in (specified.path / "specs").iterdir()) == [FEATURE.removeprefix("specs/")]
    specified.commit("first feature")
    later = Workspace.create(kit_target, tmp_path / "ws2", "factory/20261120-090000-another-thing-entirely",
                             git(kit_target, "rev-parse", "HEAD"))
    git(later.path, "merge", "-q", "--ff-only", BRANCH)
    later.base_commit = git(later.path, "rev-parse", "HEAD")
    assert speckit.prepare(("specify",), later, "Another thing entirely")["context"]["feature_directory"] \
        == "specs/20261120-090000-another-thing-entirely"


@pytest.mark.fr("FR-087")
def test_two_people_specifying_at_once_do_not_make_the_same_feature_folder(kit_target, tmp_path):
    """Neither checkout has seen the other's work, as on two machines: a counter would give both 001."""
    base = git(kit_target, "rev-parse", "HEAD")
    folders = [speckit.prepare(("specify",), Workspace.create(kit_target, tmp_path / who, f"factory/{when}-add-a-page", base),
                               "Add a page")["context"]["feature_directory"]
               for who, when in (("hers", "20261120-090000"), ("his", "20261120-090001"))]
    assert folders == ["specs/20261120-090000-add-a-page", "specs/20261120-090001-add-a-page"]


@pytest.mark.fr("FR-056")
def test_each_spec_kit_stage_has_the_persona_that_uses_it():
    from factory import engine
    kit = workflows.workflow_for(True, "change")
    used = {command for s in kit for command in s.speckit}
    assert {"specify", "clarify", "plan", "tasks", "analyze", "implement", "converge"} <= used
    assert all(s.kind == "agent" and s.persona for s in kit if s.speckit)        # a persona follows each one
    assert [s.name for s in kit if s.on_pass == engine.WAIT] == ["analyze"]   # one approval (FR-057)
    names = [s.name for s in kit]
    assert "converge" in names and "review" not in names                       # converge takes the review's place


@pytest.mark.fr("FR-055")
@pytest.mark.fr("FR-056")
@pytest.mark.fr("FR-057")
@pytest.mark.fr("FR-079")
def test_a_whole_run_on_a_spec_kit_target_follows_spec_kits_stages(home, kit_target, fake_notify):
    fake = FakeAgent(kit_script())
    drive_with(fake)
    run = operations.request(REQUEST, kit_target)

    assert (run.state, run.current_step) == ("awaiting_approval", "analyze")    # the one approval: spec, plan, tasks
    assert FEATURE in operations.plan(run.id).text
    on_branch = git(kit_target, "ls-tree", "-r", "--name-only", run.branch).split()
    assert {f"{FEATURE}/spec.md", f"{FEATURE}/plan.md", f"{FEATURE}/tasks.md"} <= set(on_branch)
    assert not [name for name in on_branch if name.startswith("docs/runs/")]      # FR-079: spec kit wrote its own
    assert "Clarifications" in git(kit_target, "show", f"{run.branch}:{FEATURE}/spec.md")
    assert "agree with the specification" in operations.plan(run.id).text

    run = operations.approve(run.id)
    assert run.outcome == "accepted", run.reason
    steps = open_store(home).query("steps", {"run_id": run.id})
    assert [s.name for s in steps] == ["specify", "clarify", "plan", "tasks", "analyze", "baseline", "write_tests",
                                       "red", "build", "test", "propose_breaks", "try_breaks", "check_survivors",
                                       "check_scenario_breaks",
                                       "architecture_review",
                                       "document", "converge", "retro", "finish"]
    assert [s.persona for s in steps if s.persona] == ["analyst", "analyst", "planner", "planner", "reviewer",
                                                       "test_writer", "code_writer", "reviewer", "architect",
                                                       "documenter",
                                                       "reviewer", "facilitator"]
    by_step = dict(zip(KIT_ORDER, fake.calls))
    for name, commands in {"specify": ["specify"], "clarify": ["clarify"], "plan": ["plan"], "tasks": ["tasks"],
                           "analyze": ["analyze", "checklist"], "write_tests": ["implement"], "build": ["implement"],
                           "converge": ["converge"]}.items():
        for command in commands:
            assert f"### /speckit-{command}" in by_step[name]["prompt"], f"{name} was not given /speckit-{command}"
        assert FEATURE in by_step[name]["prompt"] and "already been run" in by_step[name]["prompt"]
    assert "### /speckit-" not in by_step["document"]["prompt"]                             # no stage for these two
    assert "### /speckit-" not in by_step["architecture_review"]["prompt"]
    assert by_step["analyze"]["capabilities"] == "read" and by_step["converge"]["capabilities"] == "read"
    assert by_step["specify"]["capabilities"] == "read+edit"
    assert "Expertise" in by_step["specify"]["persona"] and "specification" in by_step["specify"]["persona"].lower()


@pytest.mark.fr("FR-057")
@pytest.mark.fr("FR-053")
def test_sending_back_returns_to_the_start_of_the_stage_that_is_waiting(home, kit_target, fake_notify):
    script = kit_script()
    spec, clar, plan, tasks, analyze = script[:5]
    fake = FakeAgent([spec, clar, plan, tasks, analyze, plan, tasks, analyze])
    drive_with(fake)
    run = operations.request(REQUEST, kit_target)
    run = operations.revise(run.id, "Fewer tasks.")
    assert (run.state, run.current_step) == ("awaiting_approval", "analyze")
    names = [s.name for s in open_store(home).query("steps", {"run_id": run.id})]
    assert names == ["specify", "clarify", "plan", "tasks", "analyze", "plan", "tasks", "analyze"]
    assert "Fewer tasks." in fake.calls[5]["prompt"]                                        # the planner, not the analyst
    assert git(kit_target, "ls-tree", "--name-only", f"{run.branch}:specs").split() == [FEATURE.removeprefix("specs/")]


@pytest.mark.fr("FR-058")
@pytest.mark.fr("FR-059")
def test_converge_sorts_differences_and_only_unbuilt_work_returns_to_the_build(home, kit_target, fake_notify):
    unbuilt = {"envelope": dict(ACCEPT, verdict="rework", unbuilt=["T002 is not done: no farewell"], reasons=[])}
    fake = FakeAgent(kit_script(converge=[unbuilt], retro=[]) + [BUILD, BREAKS, ARCHITECT, DOCUMENT,
                                          {"envelope": ACCEPT},
                                                                 RETRO])
    run, waits = to_the_end(kit_target, fake, REQUEST)
    assert run.outcome == "accepted" and waits == 1                 # a detail and unbuilt work never return to the operator
    names = [s.name for s in open_store(home).query("steps", {"run_id": run.id})]
    assert names[-12:] == ["converge", "build", "test", "propose_breaks", "try_breaks", "check_survivors",
                           "check_scenario_breaks", "architecture_review",
                           "document", "converge", "retro", "finish"]
    assert names.count("converge") == 2 and names.count("build") == 2 and names.count("specify") == 1
    assert "T002 is not done: no farewell" in fake.calls[11]["prompt"]          # the code writer is told what is unbuilt
    first = [s for s in open_store(home).query("steps", {"run_id": run.id}) if s.name == "converge"][0]
    assert first.produced["details"] == ["a dict was used where the plan said a list"]      # the detail is on record


@pytest.mark.fr("FR-059")
@pytest.mark.fr("FR-090")
def test_after_approval_nothing_returns_to_planning_and_every_deviation_is_in_the_sprint_review(home, kit_target, fake_notify):
    found = {"envelope": dict(ACCEPT, requirement_changes=["it also greets in French"],
                              ideals_broken=["two modules say the same thing"], reasons=["matches the plan otherwise"])}
    fake = FakeAgent(kit_script(converge=[found]))
    run, waits = to_the_end(kit_target, fake, REQUEST)
    assert run.outcome == "accepted" and waits == 1                       # a broken ideal is reported, not a stop
    names = [s.name for s in open_store(home).query("steps", {"run_id": run.id})]
    assert names.count("specify") == 1 and names.count("converge") == 1
    record = git(kit_target, "show", f"{run.branch}:docs/runs/{run.branch.removeprefix('factory/')}.md")
    review = record[record.index("## Sprint review"):]
    for said in ("it also greets in French", "two modules say the same thing", "a dict was used where the plan said a list",
                 "the greeting text is repeated; give it one home"):      # the architect's advice is in it too
        assert said in review, said


@pytest.mark.fr("FR-059")
@pytest.mark.fr("FR-090")
def test_unbuilt_work_returns_to_the_build_once_and_is_then_a_deviation(home, kit_target, fake_notify):
    unbuilt = {"envelope": dict(ACCEPT, verdict="rework", unbuilt=["T002 is not done: no farewell"], reasons=[])}
    fake = FakeAgent(kit_script(converge=[unbuilt], retro=[]) + [BUILD, BREAKS, ARCHITECT, DOCUMENT, unbuilt, RETRO])
    run, _ = to_the_end(kit_target, fake, REQUEST)
    assert run.outcome == "accepted"
    record = git(kit_target, "show", f"{run.branch}:docs/runs/{run.branch.removeprefix('factory/')}.md")
    assert "T002 is not done: no farewell" in record[record.index("## Sprint review"):]
    names = [s.name for s in open_store(home).query("steps", {"run_id": run.id})]
    assert names.count("build") == 2 and names.count("converge") == 2


def to_the_end_of_first_build(target, fake):
    drive_with(fake)
    run = operations.request(REQUEST, target)
    return operations.approve(run.id), 1


@pytest.mark.fr("FR-053")
def test_an_analyst_that_writes_outside_the_specification_folder_is_undone(home, kit_target, fake_notify):
    sneaky = kit_script()[0]
    fake = FakeAgent([dict(sneaky, files={**sneaky["files"], "app.py": "print('sneaky')\n"})])
    drive_with(fake)
    run = operations.request(REQUEST, kit_target)
    assert run.outcome == "needs-me" and "app.py" in run.reason
    assert git(run.workspace, "status", "--porcelain") == ""


@pytest.mark.fr("FR-052")
def test_without_spec_kit_the_plain_cycle_runs_and_the_planner_may_change_nothing(home, target, fake_notify):
    plan = kit_script()[2]                              # tries to write under specs/ in a plain target
    fake = FakeAgent([plan])
    drive_with(fake)
    run = operations.request(REQUEST, target)
    assert open_store(home).query("steps", {"run_id": run.id})[0].name == "plan"
    assert run.outcome == "needs-me" and "specs/" in run.reason
    assert "(none)" in fake.calls[0]["prompt"] and "### /speckit-" not in fake.calls[0]["prompt"]


LOCAL_RULE = "LOCAL-RULE: indent with tabs in this codebase."
FACTORY_IDEAL = "FACTORY-IDEAL: well-defined layers with explicit interfaces."


@pytest.mark.fr("FR-054")
def test_a_constitution_is_the_targets_own_text_and_a_blank_template_is_none(kit_target, target):
    assert "[PROJECT_NAME]" in (kit_target / ".specify" / "memory" / "constitution.md").read_text()
    assert speckit.constitution(kit_target) == ""               # spec kit's unfilled template
    assert speckit.constitution(target) == ""                   # no spec kit at all
    commit_files(kit_target, {".specify/memory/constitution.md": f"# Greeter Constitution\n\n{LOCAL_RULE}\n"})
    assert LOCAL_RULE in speckit.constitution(kit_target)


@pytest.mark.fr("FR-054")
def test_the_targets_constitution_comes_first_then_the_operators_ideals_then_spec_kit(home, kit_target, fake_notify):
    commit_files(kit_target, {".specify/memory/constitution.md": f"# Greeter Constitution\n\n{LOCAL_RULE}\n"})
    (home / "ideals.md").write_text(FACTORY_IDEAL + "\n")
    fake = FakeAgent(kit_script())
    run, _ = to_the_end(kit_target, fake, REQUEST)
    assert run.outcome == "accepted", run.reason
    by_step = dict(zip(KIT_ORDER, (call["prompt"] for call in fake.calls)))
    for name in ("specify", "clarify", "plan", "tasks", "analyze", "build", "architecture_review", "converge"):
        prompt = by_step[name]
        assert LOCAL_RULE in prompt and FACTORY_IDEAL in prompt, f"the {name} step lacks one of them"
        assert prompt.index(LOCAL_RULE) < prompt.index(FACTORY_IDEAL), f"{name}: the codebase's rules come first"
        assert "order of precedence" in prompt
    assert by_step["plan"].index(FACTORY_IDEAL) < by_step["plan"].index("### /speckit-plan"), "spec kit comes last"
    assert LOCAL_RULE not in by_step["document"]


@pytest.mark.fr("FR-054")
def test_with_no_constitution_the_ideals_stand_alone(home, target, fake_notify):
    (home / "ideals.md").write_text(FACTORY_IDEAL + "\n")
    fake = FakeAgent([{"envelope": PLAN}])
    drive_with(fake)
    operations.request(REQUEST, target)
    prompt = fake.calls[0]["prompt"]
    assert FACTORY_IDEAL in prompt and "This codebase has no constitution of its own." in prompt


@pytest.mark.fr("FR-111")
def test_the_constitution_a_run_is_judged_by_is_the_committed_one(target):
    """The audit of 2026-11-23 (F1): the constitution was read from the run's checkout, where a step could rewrite it."""
    commit_files(target, {speckit.CONSTITUTION_FILE: f"# Greeter Constitution\n\n{LOCAL_RULE}\n"})
    base = git(target, "rev-parse", "HEAD").strip()
    (target / speckit.CONSTITUTION_FILE).write_text("# Greeter Constitution\n\nAnything goes.\n")   # not committed
    assert LOCAL_RULE in speckit.constitution_at(target, base)
    assert "Anything goes" not in speckit.constitution_at(target, base)


@pytest.mark.fr("FR-111")
def test_a_build_that_rewrites_the_constitution_is_undone(cycle):
    files = {speckit.CONSTITUTION_FILE: f"# Greeter Constitution\n\n{LOCAL_RULE}\n"}
    rewrote = dict(BUILD, files={**BUILD["files"], speckit.CONSTITUTION_FILE: "# Greeter Constitution\n\nAnything goes.\n"})
    run, _, _, _ = cycle(script(build=rewrote), files=files)
    assert run.outcome == "needs-me" and "build step changed what it may not" in run.reason


@pytest.mark.fr("FR-111")
def test_whether_a_codebase_uses_spec_kit_is_decided_by_its_starting_commit(kit_target, target):
    """The audit's F2: decided from the checkout, a step that wrote spec kit's scripts would change the table."""
    assert speckit.available_at(kit_target, git(kit_target, "rev-parse", "HEAD").strip())
    script_path = target / speckit.SCRIPTS / "setup-plan.sh"
    script_path.parent.mkdir(parents=True)
    script_path.write_text("#!/bin/sh\n")                                                # there, but not committed
    assert speckit.available(target) and not speckit.available_at(target, git(target, "rev-parse", "HEAD").strip())
