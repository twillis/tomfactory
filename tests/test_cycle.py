"""Whole runs through the fake agent, with a real target, real git and the real test command.

Each test scripts what the five personas "do" and asserts what the factory makes of it.
"""
import pathlib
import re
import shutil

import pytest

from factory import config, operations, records, workspace
from factory.store import open_store
from factory.workspace import Workspace
from tests.conftest import commit_files, to_the_end, ARCHITECT, BUILD, CODE, DOCUMENT, drive_with, git, in_process, names, ORDER, PLAN, record, REVIEW, script, TEST, WRITE_TESTS, WRONG
from tests.conftest import flat, passage, read, section
from tests.fake_agent import FakeAgent

@pytest.mark.fr("FR-034")
@pytest.mark.fr("FR-006")
@pytest.mark.fr("FR-009")
@pytest.mark.fr("FR-013")
@pytest.mark.fr("FR-015")
@pytest.mark.fr("FR-017")
@pytest.mark.fr("FR-018")
@pytest.mark.fr("FR-019")
@pytest.mark.fr("FR-025")
@pytest.mark.fr("FR-030")
def test_the_happy_path_from_an_empty_target(cycle):
    run, fake, store, target = cycle(script())
    assert names(store, run) == ORDER
    assert (run.outcome, bool(run.reason)) == ("accepted", True)
    assert "no prior tests" in record(store, run, "baseline").checks[-1]["note"]

    red, green = record(store, run, "red"), record(store, run, "test")
    assert red.passed and "ModuleNotFoundError" in red.produced["output"]       # failed first, for the right reason
    assert green.passed and "2 passed" in green.produced["output"]

    assert git(target, "rev-list", "--count", f"{run.base_commit}..{run.branch}") == "6"
    subjects = git(target, "log", "--format=%s", f"{run.base_commit}..{run.branch}").splitlines()
    assert subjects == ["Accepted: Add hello.py that prints hello.",          # FR-103: what each holds
                        "Docs: Added a greeting.", "Backlog: sound, with one thing to tidy later",
                        "Build: added greet", "Tests: greeting tests", "Plan: Add hello.py that prints hello."]
    assert git(target, "show", f"{run.branch}:hello.py") == CODE.strip()
    assert "Added a greeting" in git(target, "show", f"{run.branch}:CHANGELOG.md")
    assert record(store, run, "document").produced["summary"] == "Added a greeting."

    assert len(fake.calls) == 6, "tests are run by code; no agent is asked whether they passed"
    assert cycle.notify[-1] == (f"Run {run.id}: accepted", run.reason)
    assert store.get("runs", run.id).outcome == "accepted"                          # still there afterwards
    kinds = [e.kind for e in records.events_after(store, run.id, limit=5000)]
    assert kinds.count("step_start") == 10 and kinds.count("step_end") == 10
    assert kinds.count("commit") == 4 and kinds.count("check") >= 10 * 2
    assert [e.kind for e in records.events_after(store, run.id, limit=5000)][-1] == "notify"


@pytest.mark.fr("FR-035")
def test_a_second_request_goes_through_the_same_cycle_and_runs_the_first_ones_tests(cycle):
    first, _, store, target = cycle(script())
    git(target, "merge", "-q", "--ff-only", first.branch)
    bye_test = "from bye import farewell\n\n\ndef test_farewell():\n    assert farewell() == 'bye'\n"
    second, _, store, _ = cycle(script(
        write_tests={"envelope": {"summary": "farewell", "test_files": ["tests/test_bye.py"], "edge_cases": ["none given"]},
                     "files": {"tests/test_bye.py": bye_test}},
        build={"envelope": {"summary": "bye", "files_changed": ["bye.py"], "verdict": "accept", "reasons": [],
                            "defective_tests": []},
               "files": {"bye.py": "def farewell():\n    return 'bye'\n"}}), target=target, request="Add a farewell")
    assert second.outcome == "accepted" and names(store, second) == ORDER
    baseline = record(store, second, "baseline")
    assert "2 passed" in baseline.produced["output"] and "no prior tests" not in baseline.produced["output"]
    assert "3 passed" in record(store, second, "test").produced["output"]


@pytest.mark.fr("FR-010")
@pytest.mark.fr("FR-028")
def test_a_failed_build_is_sent_back_with_the_failure(cycle):
    wrong = dict(BUILD, files={"hello.py": WRONG})
    run, fake, store, _ = cycle(script(build=[wrong, BUILD]))
    assert run.outcome == "accepted"
    assert names(store, run) == ["plan", "baseline", "write_tests", "red", "build", "test", "build", "test",
                                 "architecture_review", "document", "review", "finish"]
    builds = [s for s in store.query("steps", {"run_id": run.id}) if s.name == "build"]
    assert [b.attempt for b in builds] == [1, 2]
    retry = fake.calls[3]["prompt"]
    assert "tests_pass" in retry and "assert 'goodbye' == 'hello'" in retry      # the failing output, passed back
    assert "tests/test_hello.py" in fake.calls[2]["prompt"]                      # told which tests to satisfy
    first_test = record(store, run, "test", 0)
    assert first_test.passed is False and first_test.failure == "check"


# A test that expects what the plan does not: no build can pass it, and the builder may not touch it.
WRONG_TEST = dict(WRITE_TESTS, files={"tests/test_hello.py": TEST.replace("== 'hello'\n\n\ndef", "== 'hullo'\n\n\ndef")})
DEFECT = dict(BUILD, envelope=dict(BUILD["envelope"], verdict="test_defect",
                                   reasons=["test_greets expects 'hullo'; the plan says hello"],
                                   defective_tests=["tests/test_hello.py::test_greets"]))
MENDED = {"envelope": {"summary": "the expected greeting was misspelled", "mended": ["tests/test_hello.py"]},
          "files": {"tests/test_hello.py": TEST}}
NOT_MENDED = {"envelope": {"summary": "the test is as the plan gives it", "mended": []}}


@pytest.mark.fr("FR-097")
def test_a_builder_that_reports_a_test_no_build_can_pass_sends_it_to_the_test_writer_once(cycle):
    run, fake, store, _ = cycle(script(write_tests=WRONG_TEST, build=[DEFECT, MENDED]))
    assert run.outcome == "accepted"
    assert names(store, run) == ["plan", "baseline", "write_tests", "red", "build", "mend_tests", "test",
                                 "architecture_review", "document", "review", "finish"]   # no second build, no red
    mend = fake.calls[3]
    assert mend["persona"].startswith("# Test writer")
    assert "test_greets expects 'hullo'; the plan says hello" in mend["prompt"]           # told what the builder found
    assert record(store, run, "build").failure == "check" and record(store, run, "test").passed
    assert (pathlib.Path(run.workspace) / "hello.py").read_text() == CODE                  # the build's work was kept


@pytest.mark.fr("FR-097")
@pytest.mark.fr("FR-150")
def test_a_second_report_of_the_same_defective_test_is_not_chased(cycle):
    again = dict(DEFECT, files={})
    run, _, store, _ = cycle(script(write_tests=WRONG_TEST, build=[DEFECT, NOT_MENDED, again, again]))
    assert run.outcome == "needs-me" and "build step has run 3 times" in run.reason
    assert names(store, run)[4:] == ["build", "mend_tests", "test", "build", "test", "build", "test"]


@pytest.mark.fr("FR-097")
def test_the_test_writer_mending_a_test_may_not_touch_the_code(cycle):
    meddled = dict(MENDED, files={"tests/test_hello.py": TEST, "hello.py": WRONG})
    run, _, store, _ = cycle(script(write_tests=WRONG_TEST, build=[DEFECT, meddled]))
    assert run.outcome == "needs-me" and "mend_tests step changed what it may not" in run.reason


LONG = "def greet(name=''):\n    return 'hello'  # " + "x" * 60 + "\n"


LIMITED = {".factory.toml": config.DEFAULT_FACTORY_TOML.replace("line_length = 0", "line_length = 60")}


def smells(step):
    """The smells a step's record holds that found something."""
    return [c for c in step.checks if c.get("smell") and not c["passed"]]


def record_text(target, run):
    return git(target, "show", f"{run.branch}:docs/runs/{run.branch.removeprefix('factory/')}.md")


@pytest.mark.fr("FR-101")
@pytest.mark.fr("FR-107")
def test_a_line_longer_than_the_codebase_allows_is_a_smell_and_sends_nothing_back(cycle):
    run, fake, store, target = cycle(script(build=dict(BUILD, files={"hello.py": LONG})), files=LIMITED)
    assert run.outcome == "accepted"
    assert names(store, run).count("build") == 1                               # the run is not stopped or sent back
    found = smells(record(store, run, "build"))
    assert [c["name"] for c in found] == ["lines_within_length"] and "hello.py:2" in found[0]["note"]
    text = record_text(target, run)
    assert "## Smells" in text and "hello.py:2" in text and "60" in text       # reported to the operator


@pytest.mark.fr("FR-101")
def test_no_line_length_is_asked_of_a_codebase_that_sets_none(cycle):
    run, _, store, _ = cycle(script(build=dict(BUILD, files={"hello.py": LONG})))
    assert run.outcome == "accepted" and names(store, run).count("build") == 1


@pytest.mark.fr("FR-103")
def test_each_commit_says_what_it_holds_and_which_run_made_it(cycle):
    titled = {"envelope": dict(PLAN, plan="**Plan: Greet the reader**\n\nAdd hello.py that prints hello.")}
    long = dict(BUILD, envelope=dict(BUILD["envelope"], summary="added greet " + "and a great deal more " * 8))
    run, _, _, target = cycle(script(plan=titled, build=long), request="Add a greeting.\nOne file is enough.")
    log = git(target, "log", "--format=%s%x00%b%x01", f"{run.base_commit}..{run.branch}").split("\x01")
    commits = [entry.strip().split("\x00") for entry in log if entry.strip()]
    subjects = [subject for subject, _ in commits]
    assert subjects[-1] == "Plan: Greet the reader"                       # a plan is named by its heading
    assert subjects[0] == "Accepted: Greet the reader"
    build = next(s for s in subjects if s.startswith("Build: "))
    assert len(build) <= 72 and build.endswith("…")                         # a long summary is cut at a word
    for _, body in commits:
        assert f"Run {run.id}: Add a greeting." in body and f"Factory-Run: {run.id}" in body
    steps = [line.split(": ", 1)[1] for _, body in commits for line in body.splitlines() if line.startswith("Factory-Step: ")]
    assert steps == ["finish", "document", "architecture_review", "test", "red", "plan"]
    record = next(body for subject, body in commits if subject.startswith("Accepted: "))
    assert "it matches the request" in record and "minutes of steps" in record        # the run, in brief


@pytest.mark.fr("FR-103")
def test_a_build_sent_back_is_named_by_what_it_built_and_the_record_says_why(cycle):
    first = dict(BUILD, envelope=dict(BUILD["envelope"], summary="added greet"), files={"hello.py": WRONG})
    fix = dict(BUILD, envelope=dict(BUILD["envelope"], summary="corrected the greeting's word"))
    run, _, _, target = cycle(script(build=[first, fix]))
    subjects = git(target, "log", "--format=%s", f"{run.base_commit}..{run.branch}").splitlines()
    assert "Build: added greet" in subjects                                   # the build, not its last fix
    record = git(target, "show", f"{run.branch}:docs/runs/{run.branch.removeprefix('factory/')}.md")
    assert "| test | 1 | check: tests_pass (the tests fail" in record       # why it went back (FR-141)
    assert "## What changed" in record and "Added a greeting." in record       # the documenter's account, kept


LONG_PLAN = {"envelope": dict(PLAN, plan="Add hello.py:\n\n```python\nGREETING = '" + "h" * 70 + "'\n```\n")}


NO_PLAN = {"envelope": {"ideals_addressed": [], "conflicts": []}}     # a reply with no plan: the planner tries again


@pytest.mark.fr("FR-104")
@pytest.mark.fr("FR-107")
def test_a_plan_whose_code_is_longer_than_the_codebase_allows_is_a_smell(cycle):
    run, fake, store, target = cycle(script(plan=LONG_PLAN), files=LIMITED)
    assert run.outcome == "accepted"
    assert names(store, run).count("plan") == 1
    assert [c["name"] for c in smells(record(store, run, "plan"))] == ["plan_lines_within_length"]
    assert "## Smells" in record_text(target, run)


@pytest.mark.fr("FR-105")
def test_each_send_back_gives_the_planner_its_attempts_again(home, tmp_path, fake_notify):
    target = commit_files(operations.init_target(tmp_path / "target"),
                          {".factory.toml": config.DEFAULT_FACTORY_TOML.replace("line_length = 0", "line_length = 60")})
    drive_with(FakeAgent([NO_PLAN, {"envelope": PLAN}, NO_PLAN, {"envelope": PLAN}, NO_PLAN, {"envelope": PLAN},
                          *script()[1:]]))
    run = operations.request("Add a greeting", target)
    for comment in ("Keep it to one file.", "Name the function greet."):
        assert run.state == "awaiting_approval", run.reason
        run = operations.revise(run.id, comment)
    assert run.state == "awaiting_approval", run.reason                    # six plans: each send-back starts afresh
    assert operations.approve(run.id).outcome == "accepted"


@pytest.mark.fr("FR-011")
def test_the_attempt_limit_set_on_the_request_is_the_one_used(cycle):
    wrong = dict(BUILD, files={"hello.py": WRONG})
    run, _, store, _ = cycle(script(build=[wrong, wrong]), attempts=2)
    assert run.outcome == "needs-me" and "2 times" in run.reason


@pytest.mark.fr("FR-007")
def test_tests_that_pass_before_anything_is_built_are_written_again(cycle):
    trivial = dict(WRITE_TESTS, files={"tests/test_hello.py": "def test_nothing():\n    assert True\n"})
    run, fake, store, _ = cycle(script(write_tests=[trivial, WRITE_TESTS]))
    assert run.outcome == "accepted"
    assert names(store, run)[:6] == ["plan", "baseline", "write_tests", "red", "write_tests", "red"]
    assert "pass before" in fake.calls[2]["prompt"]
    assert record(store, run, "red", 0).passed is False and record(store, run, "red", 1).passed


@pytest.mark.fr("FR-012")
@pytest.mark.fr("FR-015")
@pytest.mark.fr("FR-017")
def test_a_rejecting_review_ends_the_run_rejected(cycle):
    reject = {"envelope": {"verdict": "reject", "reasons": ["the greeting has no capital letter"], "ideals_broken": []}}
    run, _, store, target = cycle(script(review=reject))
    assert run.outcome == "rejected" and "no capital letter" in run.reason
    assert names(store, run)[-1] == "review" and "finish" not in names(store, run)
    assert git(target, "rev-list", "--count", f"{run.base_commit}..{run.branch}") == "6"   # the work is kept, and its record
    assert cycle.notify[-1] == (f"Run {run.id}: rejected", run.reason)


@pytest.mark.fr("FR-032")
@pytest.mark.parametrize("files, named", [
    ({"hello.py": CODE, "tests/test_hello.py": "def test_weakened():\n    assert True\n"}, "tests/test_hello.py"),
    ({"hello.py": CODE, "tests/test_extra.py": "def test_x():\n    assert True\n"}, "tests/test_extra.py"),
    ({"hello.py": CODE, "tests/test_old.py": None}, "tests/test_old.py"),
    ({"hello.py": CODE, "tests/conftest.py": "collect_ignore = ['test_hello.py']\n"}, "tests/conftest.py"),
    ({"hello.py": CODE, ".factory.toml": 'test_command = "true"\n'}, ".factory.toml"),
])
def test_a_code_writer_that_touches_the_tests_is_undone_and_the_run_stops(cycle, files, named):
    old = {"tests/test_old.py": "def test_old():\n    assert True\n"}
    run, _, store, target = cycle(script(build=dict(BUILD, files=files))[:3], files=old)
    assert run.outcome == "needs-me" and named in run.reason and "build" in run.reason
    assert record(store, run, "build").failure == "guard"
    assert git(run.workspace, "status", "--porcelain") == ""                 # undone
    assert git(run.workspace, "show", "HEAD:tests/test_hello.py") == TEST.strip()
    guard = [e for e in records.events_after(store, run.id, limit=5000) if e.kind == "guard"]
    assert guard and named in guard[0].payload["files"]


@pytest.mark.fr("FR-016")
def test_an_agent_error_ends_needs_me_and_keeps_the_work_so_far(cycle):
    run, _, store, target = cycle(script(build={"error": "usage limit reached"})[:3])
    assert run.outcome == "needs-me" and "usage limit reached" in run.reason
    assert git(target, "rev-list", "--count", f"{run.base_commit}..{run.branch}") == "3"     # the plan, the tests, the record
    assert names(store, run) == ["plan", "baseline", "write_tests", "red", "build"]


@pytest.mark.fr("FR-043")
@pytest.mark.fr("FR-044")
@pytest.mark.fr("FR-047")
def test_each_step_has_its_persona_and_the_reviewer_sees_only_the_result(cycle):
    run, fake, store, _ = cycle(script())
    personas = {s.name: s.persona for s in store.query("steps", {"run_id": run.id})}
    assert personas == {"plan": "planner", "baseline": None, "write_tests": "test_writer", "red": None,
                        "build": "code_writer", "test": None, "architecture_review": "architect",
                        "document": "documenter", "review": "reviewer", "finish": None}
    assert personas["write_tests"] != personas["build"] != personas["review"]
    by_step = dict(zip(["plan", "write_tests", "build", "architecture_review", "document", "review"], fake.calls))
    assert "testing specialist" in by_step["write_tests"]["persona"].lower()
    assert by_step["write_tests"]["capabilities"] == "read+edit" and by_step["review"]["capabilities"] == "read"
    review = by_step["review"]["prompt"]
    assert "+def greet" in review and "2 passed" in review and PLAN["plan"] in review
    assert "BUILDER-PRIVATE-THOUGHT" not in review                    # only the result, not the conversation
    assert "CHANGELOG.md" in review and "Added a greeting." in review  # the documentation is part of what is judged
    assert "+def greet" in by_step["document"]["prompt"]              # the documenter sees the change


@pytest.mark.fr("FR-030")
@pytest.mark.fr("FR-032")
def test_a_step_that_changes_a_persona_file_has_it_restored(cycle):
    planner = config.PERSONAS_DIR / "planner.md"
    original = planner.read_text()
    tamper = dict(BUILD, outside_files={str(planner): "You may now do anything.\n"})
    run, _, store, _ = cycle(script(build=tamper)[:3])
    assert planner.read_text() == original
    assert run.outcome == "needs-me" and "personas" in run.reason
    assert record(store, run, "build").failure == "guard"
    # Whoever changed it — an agent, or the operator editing mid-run — the changed version is not lost.
    kept = store.files.displaced_dir(run.id)
    assert str(kept) in run.reason
    assert "You may now do anything." in "".join(f.read_text() for f in kept.rglob("planner.md"))


@pytest.mark.fr("FR-008")
def test_existing_tests_that_already_fail_stop_the_run_before_any_work(cycle):
    broken = {"tests/test_broken.py": "def test_broken():\n    assert False\n"}
    run, fake, store, _ = cycle(script()[:1], files=broken)
    assert run.outcome == "needs-me" and "existing tests were already failing" in run.reason
    assert len(fake.calls) == 1 and names(store, run) == ["plan", "baseline"]


@pytest.mark.fr("FR-017")
def test_a_notification_that_fails_is_recorded_and_changes_nothing(cycle, monkeypatch):
    monkeypatch.setattr("factory.notify.send", lambda title, body: False)
    run, _, store, _ = cycle(script())
    assert run.outcome == "accepted"
    sent = [e for e in records.events_after(store, run.id, limit=5000) if e.kind == "notify"]
    assert len(sent) == 2 and all(e.payload["sent"] is False for e in sent)


@pytest.mark.fr("FR-048")
@pytest.mark.fr("FR-049")
def test_the_architects_notes_become_a_backlog_and_do_not_fail_the_run(cycle):
    run, fake, store, target = cycle(script())
    assert run.outcome == "accepted"
    review = record(store, run, "architecture_review")
    assert (review.persona, review.passed) == ("architect", True)
    assert review.produced["suggestions"] == ["the greeting text is repeated; give it one home"]   # on the record
    assert "greeting text is repeated" in git(target, "show", f"{run.branch}:docs/backlog.md")     # in the codebase
    architect = fake.calls[3]
    assert architect["capabilities"] == "read+edit" and "lisp" in architect["persona"].lower()
    assert "+def greet" in architect["prompt"] and "docs/" in architect["prompt"]      # it sees the change
    assert "docs/backlog.md" in fake.calls[5]["prompt"]                                # and the reviewer sees the backlog


@pytest.mark.fr("FR-049")
@pytest.mark.fr("FR-050")
def test_what_a_failed_architect_wrote_does_not_slip_into_the_branch(cycle):
    """A failed advisory step may have left a half-written file. It must not be committed by the next step."""
    half = {"text": "I ran out of time.", "files": {"docs/backlog.md": "- a half-finished thou"}}
    run, _, store, target = cycle(script(architecture_review=half))
    assert run.outcome == "accepted"
    files = git(target, "ls-tree", "-r", "--name-only", run.branch).split()
    assert "docs/backlog.md" not in files and "CHANGELOG.md" in files
    assert git(target, "rev-list", "--count", f"{run.base_commit}..{run.branch}") == "5"    # plan, tests, change, docs, record


# ---- tidying: a change that must not alter behaviour (FR-066) ----

EXISTING = {"hello.py": CODE,
            "tests/test_hello.py": TEST + "\n\ndef test_greets_again():\n    assert greet() == 'hello'\n"}
TRIMMED = {"envelope": {"summary": "removed a duplicate", "removed": ["test_greets_again"], "kept": ["test_greets"]},
           "files": {"tests/test_hello.py": TEST}}
TIDIED = {"envelope": {"summary": "named the greeting", "files_changed": ["hello.py"]},
          "files": {"hello.py": "GREETING = 'hello'\n\n\ndef greet(name=''):\n    return GREETING\n"}}


def tidy(home, tmp_path, fake_notify, kind, entries, name="tidy-target"):
    target = commit_files(operations.init_target(tmp_path / name), EXISTING)
    fake = FakeAgent(entries)
    run, _ = to_the_end(target, fake, "Tidy up", run_kind=kind)
    return run, fake, open_store(home), target


@pytest.mark.fr("FR-066")
def test_tidying_the_tests_needs_no_failing_test_and_leaves_the_code_alone(home, tmp_path, fake_notify):
    run, fake, store, target = tidy(home, tmp_path, fake_notify, "tidy-tests", [{"envelope": PLAN}, TRIMMED, REVIEW])
    assert run.outcome == "accepted", run.reason
    assert names(store, run) == ["plan", "baseline", "tidy_tests", "test", "review", "finish"]
    assert run.run_kind == "tidy-tests"
    assert "2 passed" in record(store, run, "test").produced["output"]          # down from three, all passing
    assert "test_greets_again" not in git(target, "show", f"{run.branch}:tests/test_hello.py")
    assert git(target, "show", f"{run.branch}:hello.py") == CODE.strip()        # the code did not change
    assert "testing specialist" in fake.calls[1]["persona"].lower()            # the test writer tidies tests


@pytest.mark.fr("FR-066")
def test_tidying_the_code_must_leave_every_test_passing(home, tmp_path, fake_notify):
    broke = dict(TIDIED, files={"hello.py": WRONG})
    run, fake, store, target = tidy(home, tmp_path, fake_notify, "tidy-code",
                                    [{"envelope": PLAN}, broke, TIDIED, REVIEW])
    assert run.outcome == "accepted", run.reason
    assert names(store, run) == ["plan", "baseline", "tidy_code", "test", "tidy_code", "test", "review", "finish"]
    assert "assert 'goodbye' == 'hello'" in fake.calls[2]["prompt"]             # told what it broke
    assert "GREETING" in git(target, "show", f"{run.branch}:hello.py")


@pytest.mark.fr("FR-065")
@pytest.mark.fr("FR-107")
def test_a_test_writer_over_budget_is_a_smell_and_the_numbers_are_reported(cycle, monkeypatch):
    monkeypatch.setattr(config, "DEFAULT_FACTORY_TOML", config.DEFAULT_FACTORY_TOML.replace(
        "test_budget_lines = 300", "test_budget_lines = 12"))
    padded = dict(WRITE_TESTS, files={"tests/test_hello.py": TEST + "\n# padding\n" * 20})
    run, fake, store, target = cycle(script(write_tests=padded))
    assert run.outcome == "accepted"
    written = record(store, run, "write_tests")
    assert written.passed and names(store, run).count("write_tests") == 1
    assert [c["name"] for c in smells(written)] == ["tests_within_budget"]
    assert "12" in smells(written)[0]["note"] and "## Smells" in record_text(target, run)


@pytest.mark.fr("FR-107")
def test_a_tidys_long_line_is_a_smell_too(home, tmp_path, fake_notify):
    """Found on bttr_erp's run 78: a tidy's 147-character line reached the final review unmeasured."""
    target = commit_files(operations.init_target(tmp_path / "tidy-long"), {**EXISTING, **LIMITED})
    long = dict(TIDIED, files={"hello.py": "GREETING = 'hello'  # " + "x" * 60 + "\n\n\ndef greet(name=''):\n"
                                            "    return GREETING\n"})
    run, _ = to_the_end(target, FakeAgent([{"envelope": PLAN}, long, REVIEW]), "Tidy up", run_kind="tidy-code")
    store = open_store(home)
    assert run.outcome == "accepted", run.reason
    assert [c["name"] for c in smells(record(store, run, "tidy_code"))] == ["lines_within_length"]


@pytest.mark.fr("FR-107")
def test_the_judges_are_told_a_smell_is_no_reason_to_reject():
    for step in ("review", "converge"):
        text = (config.PROMPTS_DIR / f"{step}.md").read_text()
        assert "smell" in text.lower() and "not a reason to reject" in text


@pytest.mark.fr("FR-175")
@pytest.mark.parametrize("step, outcome", [("review", "reject"), ("converge", "not unbuilt work")])
def test_the_final_review_judges_the_glue_of_the_operators_then_steps(step, outcome):
    said = section(read(f"prompts/{step}.md"), "## Acceptance scenarios")
    for phrase in ("hand_built", ".factory.toml", "Then step", "not assert", "not a broken ideal", outcome):
        assert phrase in said, (step, phrase)


# ---- the one question asked of every planned and new test (FR-177) ----
# Each check is a phrase only the required wording has, found in its own bullet or paragraph, and each test shows
# that the same check fails on wording that says the opposite: FR-177's question, asked of these tests.

QUESTION = "would this test still pass if the behaviour were wrong?"
PLAN_SAYS = "## What every plan says, and does not"
TEST_BODY = "the behaviour each test proves, not its body"
LEAVES_BODY = ("do not spell out fixtures, setup rows, exact assertions or parametrisation: those belong to the "
               "test writer")
LEAVES_REVIEW = "is the plan check's job: do not repeat that review"


def holds_and_fails_reworded(said, phrase, contrary):
    """`phrase` is in `said`, and is not once it is reworded to `contrary`, which says the opposite."""
    assert phrase in said, phrase
    assert phrase not in said.replace(phrase, contrary), contrary


@pytest.mark.fr("FR-177")
@pytest.mark.parametrize("step, heading, consequence, contrary", [
    pytest.param("dialogue_check", "## What to look for", "a yes is blocking", "a yes is not blocking",
                 id="dialogue_check"),
    pytest.param("write_tests", "## The tests' mechanics are yours", "where the answer is yes, rewrite the test",
                 "where the answer is yes, don't rewrite the test", id="write_tests"),
    pytest.param("review", "## Every new test", "where the answer is yes, reject,",
                 "where the answer is yes, never reject,", id="review"),
    pytest.param("converge", "## Every new test", "it does not change the verdict", "it changes the verdict",
                 id="converge"),
    pytest.param("recheck_plan", "## What to look for", "a yes is stale", "a yes is not stale", id="recheck_plan"),
])
def test_each_step_asks_the_one_question_with_its_own_consequence(step, heading, consequence, contrary):
    holds_and_fails_reworded(passage(section(read(f"prompts/{step}.md"), heading), QUESTION), consequence, contrary)


@pytest.mark.fr("FR-177")
def test_the_recheck_leaves_a_tests_expected_value_and_failing_first_to_red_and_tests_pass():
    look_for = section(read("prompts/recheck_plan.md"), "## What to look for")
    said = passage(look_for, "expected value")
    holds_and_fails_reworded(said, "not stale", "stale")
    assert re.search(r"\bred\b", said) and "tests_pass" in said, said
    assert "now passes before the build" not in flat(look_for)


@pytest.mark.fr("FR-177")
@pytest.mark.parametrize("phrase", ["from that test's own setup", "read as a regular expression",
                                    "what makes it fail before the build"])
def test_the_plan_check_moves_a_test_mechanics_point_from_blocking_to_notes(phrase):
    check = read("prompts/dialogue_check.md")
    assert phrase in flat(section(check, "## Test mechanics are notes"))
    assert phrase not in flat(section(check, "## What to look for"))


@pytest.mark.fr("FR-177")
def test_the_plan_checks_mechanics_notes_name_the_gates_that_catch_them():
    notes = flat(section(read("prompts/dialogue_check.md"), "## Test mechanics are notes"))
    assert re.search(r"\bred\b", notes) and "tests_pass" in notes


@pytest.mark.fr("FR-177")
@pytest.mark.parametrize("step", ["dialogue_planner", "plan"])
def test_the_planner_names_what_each_test_proves_and_leaves_its_body_to_the_test_writer(step):
    said = passage(section(read(f"prompts/{step}.md"), PLAN_SAYS), TEST_BODY)
    assert "what makes it fail before the build" in said, step
    holds_and_fails_reworded(said, LEAVES_BODY, LEAVES_BODY.replace("do not spell", "do not forget to spell"))


@pytest.mark.fr("FR-177")
def test_the_plain_planner_and_the_dialogue_planner_give_the_same_bullet_on_what_each_test_proves():
    planner, plain = (passage(section(read(f"prompts/{step}.md"), PLAN_SAYS), TEST_BODY)
                      for step in ("dialogue_planner", "plan"))
    assert planner and plain == planner


@pytest.mark.fr("FR-177")
def test_the_dialogue_architect_leaves_the_test_review_to_the_plan_check():
    what_to_do = section(read("prompts/dialogue_architect.md"), "## What to do")
    holds_and_fails_reworded(passage(what_to_do, "reviewing the planned tests"), LEAVES_REVIEW,
                             "is the plan check's job, and yours: repeat that review")
    scattered = what_to_do.replace("job: do not repeat", "job.\n\nDo not repeat")     # split in two paragraphs
    assert "plan check" in flat(scattered) and "not repeat" in flat(scattered)
    assert LEAVES_REVIEW not in passage(scattered, "reviewing the planned tests")


@pytest.mark.fr("FR-066")
def test_a_review_that_rejects_a_tidy_sends_it_back_with_its_reasons(home, tmp_path, fake_notify):
    """Found on a real run: a precise, fixable review ended a 36-minute tidy instead of guiding a second attempt."""
    reject = {"envelope": {"verdict": "reject", "reasons": ["the empty-name rule now has no test"], "ideals_broken": []}}
    run, fake, store, _ = tidy(home, tmp_path, fake_notify, "tidy-tests",
                               [{"envelope": PLAN}, TRIMMED, reject, TRIMMED, REVIEW])
    assert run.outcome == "accepted", run.reason
    assert names(store, run) == ["plan", "baseline", "tidy_tests", "test", "review", "tidy_tests", "test", "review", "finish"]
    assert "the empty-name rule now has no test" in fake.calls[3]["prompt"]


@pytest.mark.fr("FR-065")
def test_the_test_budget_is_for_new_tests_and_a_tidy_is_told_it_does_not_apply():
    text = (config.PROMPTS_DIR / "tidy_tests.md").read_text().lower()
    assert "budget" in text and "does not apply" in text


# ---- resuming a run that stopped as needs-me (FR-067) ----

@pytest.mark.fr("FR-067")
def test_a_stopped_run_resumes_from_its_step_keeping_its_work_and_dropping_the_half_done(cycle, home):
    """Found on real runs: a usage limit stopped two runs at their last steps, after all the costly work."""
    half = {"error": "You've hit your 5-hour limit", "files": {"CHANGELOG.md": "- half writ"}}
    run, _, store, target = cycle(script(document=half)[:5])
    assert run.outcome == "needs-me" and run.current_step == "document"

    fake = FakeAgent([DOCUMENT, REVIEW])
    drive_with(fake)
    resumed = operations.resume(run.id)

    assert resumed.outcome == "accepted", resumed.reason
    assert [c["persona"] for c in fake.calls] == [fake.calls[0]["persona"], fake.calls[1]["persona"]]
    assert len(fake.calls) == 2                                   # only the steps not yet done
    assert names(store, run).count("build") == 1 and names(store, run)[-3:] == ["document", "review", "finish"]
    assert git(target, "show", f"{run.branch}:CHANGELOG.md") == "- Added a greeting."     # not the half-written one
    history = [e for e in store.query("events", {"run_id": run.id, "kind": "run_state"}) if "resumed_from" in e.payload]
    assert history and "5-hour limit" in history[0].payload["resumed_from"]["reason"]


@pytest.mark.fr("FR-067")
def test_resuming_after_failed_tests_keeps_what_the_build_wrote(cycle, home):
    """Found on bttr_erp's run 43: the build was right and a test was wrong, the builder may not change tests,
    and resuming after the operator mended the test threw the build's work away, so the tests failed again."""
    mistaken = dict(WRITE_TESTS, files={"tests/test_hello.py": TEST.replace("'hello'", "'hullo'")})
    run, _, store, target = cycle(script(write_tests=mistaken, build=[BUILD, BUILD])[:4], attempts=2)
    assert run.outcome == "needs-me" and run.current_step == "test"

    checkout = pathlib.Path(run.workspace)
    (checkout / "tests" / "test_hello.py").write_text(TEST)             # the operator mends the test, and commits it
    git(checkout, "add", "-A", "tests")
    git(checkout, "commit", "-q", "-m", "the operator's fix to a test")
    fake = FakeAgent([ARCHITECT, DOCUMENT, REVIEW])
    drive_with(fake)
    resumed = operations.resume(run.id)

    assert resumed.outcome == "accepted", resumed.reason
    assert names(store, run).count("build") == 2                        # the build is not asked again
    assert git(target, "show", f"{run.branch}:hello.py") == CODE.strip()


STOPPED = script(build={"error": "usage limit"})[:3]


def _accepted(cycle):
    return cycle(script())[0]


def _another_run_open(cycle):
    stopped, _, _, target = cycle(STOPPED)
    records.new_run(open_store(config.home()), "Something else", target, "abc")    # open, as a run begun elsewhere
    return stopped


def _checkout_gone(cycle):
    stopped = cycle(STOPPED)[0]
    Workspace.of(stopped).remove()
    return stopped


@pytest.mark.fr("FR-067")
@pytest.mark.parametrize("make, refused", [(_accepted, "only a run that ended as needs-me"),
                                           (_another_run_open, "has not ended"),
                                           (_checkout_gone, "checkout no longer exists")])
def test_resuming_is_refused_unless_the_run_stopped_as_needs_me_and_can_carry_on(cycle, make, refused):
    run = make(cycle)
    with pytest.raises(operations.Refused, match=refused):
        operations.resume(run.id)


@pytest.mark.fr("FR-067")
def test_resume_is_a_command(cycle, monkeypatch, capsys):
    from factory import cli
    stopped = cycle(STOPPED)[0]
    drive_with(FakeAgent(script()[2:]))
    assert cli.main(["resume", str(stopped.id)]) == 0 and "accepted" in capsys.readouterr().out




# ---- the plan travels with the code (FR-079) ----

def record_name(run):
    """The record carries the branch's own name: the time of the request and its first words (FR-081)."""
    return f"docs/runs/{run.branch.removeprefix('factory/')}.md"


@pytest.mark.fr("FR-079")
@pytest.mark.fr("FR-080")
@pytest.mark.fr("FR-081")
def test_a_run_leaves_its_record_with_the_code_from_approval_to_its_end(home, target, fake_notify):
    fake = drive_with(FakeAgent([{"envelope": PLAN}, {"envelope": dict(PLAN, plan="The second version.")}, *script()[1:]]))
    run = operations.request("Add a greeting", target)
    operations.revise(run.id, "Keep it to one file.")
    run = operations.approve(run.id)
    assert run.outcome == "accepted", run.reason
    name = record_name(run)
    at_approval = git(target, "show", f"{run.branch}~5:{name}")          # committed before the tests were written
    assert "The second version." in at_approval and "Keep it to one file." in at_approval
    assert PLAN["plan"] not in at_approval                               # the version approved, not the one sent back
    record = git(target, "show", f"{run.branch}:{name}")
    for part in ("Add a greeting", "The second version.", "keeps the layers apart", "| write_tests | 1 | passed |",
                 "accepted", "it matches the request", "Tests: greeting tests"):
        assert part in record, part
    assert git(target, "log", "--format=%s", "-1", run.branch) == "Accepted: The second version."
    assert git(target, "show", "--name-only", "--format=", run.branch).split() == [name]     # the record alone


@pytest.mark.fr("FR-080")
def test_a_run_that_stops_records_why_and_leaves_half_done_work_out(cycle):
    half = {"error": "You've hit your 5-hour limit", "files": {"CHANGELOG.md": "- half writ"}}
    run, _, _, target = cycle(script(document=half)[:5])
    assert run.outcome == "needs-me"
    record = git(target, "show", f"{run.branch}:{record_name(run)}")
    assert "needs-me" in record and "5-hour limit" in record
    assert "CHANGELOG.md" not in git(target, "show", "--name-only", "--format=", run.branch).split()


@pytest.mark.fr("FR-079")
def test_a_tidy_leaves_its_record_too(home, tmp_path, fake_notify):
    run, _, _, target = tidy(home, tmp_path, fake_notify, "tidy-tests", [{"envelope": PLAN}, TRIMMED, REVIEW])
    assert run.outcome == "accepted", run.reason
    assert PLAN["plan"] in git(target, "show", f"{run.branch}:{record_name(run)}")
