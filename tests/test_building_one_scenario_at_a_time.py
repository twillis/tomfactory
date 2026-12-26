"""Glue of features/building-one-scenario-at-a-time.feature (FR-205), run by the fake agent through the carrier on a
scratch codebase set as tests/drivers/breaks.py's SCENARIOS (a red_command: every green but the last is focused). Its
fake build never mends a test, so each test step's commit is the build's. Markers: tests/scenario_requirements.py."""
import subprocess

from pytest_bdd import given, parsers, scenarios, then, when

from tests.drivers.breaks import BDD, REPORTS_IGNORED, SCENARIOS
from tests.drivers.runs import (BREAKS, DOCUMENT, PLAN, REVIEW, SOUND, check_said, failing_each, git, passed_each,
                                record_section, run_branch, run_ended, settings_file, signed_off, step_commits,
                                steps_run)

scenarios("building-one-scenario-at-a-time.feature")

F, PAIR = "features/numbers.feature", "features/pair.feature"
TITLES, WORDS = ("One is one", "Two is two", "Three is three"), ("one", "two", "three")
NUMBERS = "Feature: Numbers\n" + "".join(f"  Scenario: {t}\n    Then {w} is {w}\n" for t, w in zip(TITLES, WORDS))
PAIRED = ("Feature: Pair\n  Scenario: First of two\n    Then it is first\n"
          "  Scenario: Second of two\n    Then it is too\n")
SETTINGS = settings_file(**SCENARIOS, test_command="python -m pytest -q -p no:cacheprovider" + BDD)
LOOP = ["write_tests", "red", "build", "test"]
RETRIED = ["baseline", *LOOP, "write_tests", "red", "build", "test", "build", "test", "write_tests"]
TIDIED = {"envelope": {"summary": "tidied", "files_changed": ["ok.py"]}, "files": {"ok.py": "VALUE = 2\n"}}


def codebase(feature, text):
    return {".factory.toml": SETTINGS, ".gitignore": REPORTS_IGNORED,
            "tests/test_ok.py": "def test_ok():\n    pass\n", "ok.py": "VALUE = 1\n", **signed_off({feature: text})}


def wrote(k):
    """The test writer's turn for scenario k: its glue alone, bound with @scenario."""
    word, name = WORDS[k - 1], f"tests/test_s{k}.py"
    glue = (f"from pytest_bdd import scenario, then\n\n\n@scenario('../{F}', '{TITLES[k - 1]}')\n"
            f"def test_{word}():\n    pass\n\n\n@then('{word} is {word}')\ndef _():\n    import nums\n"
            f"    assert nums.{word}() == {k}\n")
    return {"envelope": {"summary": f"scenario {k}", "test_files": [name], "edge_cases": ["its value"]},
            "files": {name: glue}}


def built(*values):
    """A build of nums.py whose one(), two(), ... return these."""
    code = "".join(f"def {word}():\n    return {value}\n\n\n" for word, value in zip(WORDS, values))
    return {"envelope": {"summary": f"nums to {WORDS[len(values) - 1]}", "files_changed": ["nums.py"],
                         "verdict": "accept", "reasons": [], "defective_tests": []}, "files": {"nums.py": code}}


def go(ctx, cycle):
    kind = ctx.get("kind", "change")
    entries = ctx.get("entries") or [{"envelope": PLAN}, wrote(1), built(1), wrote(2), *ctx["second"], built(1, 2),
                                     wrote(3), built(1, 2, 3), BREAKS, SOUND, DOCUMENT, REVIEW]
    ctx["run"], ctx["fake"], _, ctx["target"] = cycle(
        entries, files=ctx["files"], run_kind=kind, attempts=3 if kind == "change" else 1, request="Count to three")


def on_branch(ctx, home, sha):
    asked = ["git", "merge-base", "--is-ancestor", sha, run_branch(home, ctx["run"].id)]
    return subprocess.run(asked, cwd=ctx["target"]).returncode == 0


@given("a run whose request names a feature of three scenarios")
@given("a run that has built its first scenario")
@given("a run that has built its scenarios one at a time")
def _three(ctx):
    ctx["files"], ctx["second"] = codebase(F, NUMBERS), []


@given("a tidy run, which binds no scenarios")
def _tidy(ctx):
    ctx["files"], ctx["kind"], ctx["entries"] = codebase(PAIR, PAIRED), "tidy-code", [{"envelope": PLAN}, TIDIED]


@when("the run is built")
@when("the operator reads the run's record")
def _built(ctx, cycle):
    go(ctx, cycle)


@when(parsers.re(r"the build of its second scenario (?P<how>leaves that scenario failing|makes the first .* fail)"))
def _second_wrong(ctx, cycle, how):
    ctx["second"] = [built(1, 0) if how.startswith("leaves") else built(0, 2)]
    go(ctx, cycle)


@then("each scenario in turn fails before its build and passes after it, in the order the feature gives them")
def _in_turn(ctx, home):
    run_id = ctx["run"].id
    ended = run_ended(home, run_id)
    assert ended.outcome == "accepted", ended.reason
    assert steps_run(home, run_id)[1:15] == ["baseline", *LOOP * 3, "propose_breaks"]
    assert "scenario 3 of 3" in " ".join(ctx["fake"].calls[5]["prompt"].split())     # the third test writer's
    each = zip(passed_each(home, run_id, "red"), passed_each(home, run_id, "test"),
               failing_each(home, run_id, "red", "tests_fail_first"))
    for k, (red, test, failing) in enumerate(each, 1):
        assert red and test and failing and all(f"test_s{k}" in t for t in failing), failing


@then("each scenario's build is a commit of its own on the run's branch, naming the scenario")
def _committed(ctx, home):
    for k, sha in enumerate(step_commits(home, ctx["run"].id, "test"), 1):
        message = git(ctx["target"], "log", "-1", "--format=%B", sha)
        assert message.startswith(f"Build for scenario {k}/3") and f"Scenario: {F}: {TITLES[k - 1]}" in message
        assert on_branch(ctx, home, sha), sha


@then("only the second scenario's build is tried again")
def _retried(ctx, home):
    run_id = ctx["run"].id
    ended = run_ended(home, run_id)
    assert ended.outcome == "accepted", ended.reason
    assert steps_run(home, run_id)[1:13] == RETRIED and not passed_each(home, run_id, "test")[1]
    told = " ".join(ctx["fake"].calls[5]["prompt"].split())      # plan, W1, B1, W2, the failing B2, then this
    assert "scenario 2 of 3" in told and f"`{F}: {TITLES[1]}`" in told


@then("the first scenario's commit is kept as it was")
def _kept(ctx, home):
    sha = step_commits(home, ctx["run"].id, "test")[0]
    assert git(ctx["target"], "log", "-1", "--format=%s", sha).startswith("Build for scenario 1/3")
    assert on_branch(ctx, home, sha), sha


@then("the second scenario's build is sent back, naming the first scenario")
def _sent_back(ctx, home):
    assert steps_run(home, ctx["run"].id)[1:13] == RETRIED
    note = check_said(home, ctx["run"].id, "test", "tests_pass", 1).note
    assert f"{F}: {TITLES[0]} (did not pass)" in note, note


@then("each scenario is shown with its failing result, its passing result and its commit")
def _shown(ctx, home):
    table = record_section(ctx["target"], home, ctx["run"].id, "## The scenarios, one at a time").splitlines()
    for title, sha in zip(TITLES, step_commits(home, ctx["run"].id, "test")):
        row = next(line for line in table if title in line)
        assert "failed (1 failing)" in row and " passed " in row and sha[:7] in row, row


@then("it is built in one step, as before")
def _as_before(ctx, home):
    built_as = steps_run(home, ctx["run"].id)
    assert built_as[1:4] == ["baseline", "tidy_code", "test"] and not {"write_tests", "red"} & set(built_as)
    said = check_said(home, ctx["run"].id, "test", "scenarios_pass", 0)
    assert not said.passed and all(f"{PAIR}: {t} of two (not run)" in said.note for t in ("First", "Second"))
