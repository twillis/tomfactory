"""Building one scenario at a time (FR-205): which scenario a run is on, when its steps count from, what each turn
did, and what a step, its commit and the run's record say of it; and Part A's hand-built rules, which it relies on."""
import json
from types import SimpleNamespace

import pytest

from factory import carrier, checks, config, engine, inputs, records, run_record, workflows
from factory.checks import CheckContext
from factory.workspace import Workspace
from tests.drivers.routes import store  # noqa: F401  (its clock moves on at each record)
from tests.drivers.runs import git, make_target, section

A, B, C = (f"features/n.feature: {title}" for title in ("One", "Two", "Three"))
FEATURE = "Feature: N\n" + "".join(f"  Scenario: {t}\n    Then {t.lower()}\n" for t in ("One", "Two", "Three"))
NAMES = {"b": "baseline", "w": "write_tests", "r": "red", "x": "red", "u": "build", "t": "test", "f": "test",
         "m": "mend_tests", "c": "converge"}


@pytest.fixture
def run(store):  # noqa: F811
    return records.new_run(store, "Count to three", "/tmp/target", "abc123")


def walked(store, run_id, script, to_build=(A, B, C), reds=(), greens=()):
    """One finished step for each letter of `script` (NAMES), in order; x, f and c fail. A passing test commits. Each
    test step (t or f) in turn keeps the checks `greens` gives it, and none past its end."""
    rows, reds, greens = [], iter(reds), iter(greens)
    for letter in script:
        name, passed = NAMES[letter], letter not in "xfc"
        kept = ([{"name": "baseline", "passed": True, "to_build": list(to_build)}] if letter == "b"
                else [next(reds, {"name": "tests_fail_first", "passed": True})] if letter == "r"
                else list(next(greens, [])) if name == "test" else [])
        said = {"verdict": "rework"} if letter == "c" else {"summary": f"{name} done"}
        row = records.start_step(store, run_id, name, "agent" if letter in "wumc" else "code", "", "")
        rows.append(records.finish_step(store, row.id, said, kept, passed, None if passed else "check"))
        if letter == "t":
            records.event(store, run_id, "commit", name, {"commit": f"sha{row.id}"}, step_id=row.id)
    return rows


def handed(now):
    return records.Building(to_build=(A, B, C), **now) if now else None


SECOND = {"built": (A,), "now": B, "later": (C,)}
STEPS, SPRINT, TIDY = workflows.STEPS, workflows.SPRINT_STEPS, workflows.TIDY_CODE


@pytest.mark.fr("FR-205")
@pytest.mark.parametrize("script, workflow, to_build, building", [
    ("bw", STEPS, (A, B, C), ((), A, (B, C))),
    ("bwrfut", STEPS, (A, B, C), ((A,), B, (C,))),          # a failing test builds nothing
    ("bttt", STEPS, (A, B, C), ((A, B, C), None, ())),
    ("btttt", STEPS, (A, B, C), ((A, B, C), None, ())),
    ("bt", TIDY, (A, B, C), None),
    ("bt", STEPS, (), None),
    ("wt", STEPS, (A, B, C), None),
    ("bttbw", STEPS, (A, B, C), ((), A, (B, C))),
], ids=["before any green", "after one", "after all", "a test after the last", "a tidy", "none to build",
        "no baseline", "a later baseline counts afresh"])
def test_a_run_is_on_the_scenario_after_those_its_passing_tests_built(store, run, script, workflow, to_build,
                                                                     building):
    walked(store, run.id, script, to_build)
    got = records.building(store, run.id, workflow)
    assert (got if got is None else (got.built, got.now, got.later)) == building


@pytest.mark.fr("FR-205")
@pytest.mark.fr("FR-109")
@pytest.mark.parametrize("workflow, script, name, row, at", [
    (STEPS, "bwrutw", "build", 4, "ended_at"),
    (STEPS, "bwr", "write_tests", 0, "started_at"),
    (STEPS, "btttw", "write_tests", 2, "ended_at"),         # a strengthen_tests or converge loop stays in the last
    (SPRINT, "btc", "build", 2, "started_at"),
    (SPRINT, "bct", "build", 2, "ended_at"),
], ids=["its scenario's start", "the first from the baseline", "after the last, the last's start",
        "new work sent later", "the scenario started later"])
def test_a_scenario_step_counts_from_the_later_of_its_scenarios_start_and_its_new_work(store, run, workflow,
                                                                                      script, name, row, at):
    rows = walked(store, run.id, script)
    assert records.counting_starts(store, run.id, workflow).get(name) == getattr(rows[row], at)


@pytest.mark.fr("FR-205")
@pytest.mark.fr("FR-105")
@pytest.mark.parametrize("workflow, script, name, counted", [
    (SPRINT, "ucu", "build", 1),            # new work: counted afresh from it (Q785)
    (STEPS, "bmtm", "mend_tests", 2),       # twice a run, whatever the scenario (FR-150)
    (TIDY, "btt", "test", 2),               # a tidy has no scenario to count from
], ids=["new work", "mend_tests per run", "a tidy"])
def test_a_step_outside_a_scenarios_turn_counts_its_attempts_as_before(store, run, workflow, script, name,
                                                                       counted):
    walked(store, run.id, script)
    carried = carrier.Carried(store, run.id, workflow, *([None] * 5))
    assert carrier._engine_inputs(carried, run, engine.get(name, workflow))["attempts"][name] == counted


@pytest.mark.fr("FR-205")
@pytest.mark.parametrize("workflow, turns", [(STEPS, [(A, 2, 4), (B, 7, 9), (C, -1, -1)]), (TIDY, [])],
                         ids=["a change", "a tidy"])
def test_each_turn_is_its_scenarios_last_passing_red_its_green_and_its_commit(store, run, workflow, turns):
    ids = [row.id for row in walked(store, run.id, "bwrutwxrutw")] + [None]
    got = [(t.scenario, getattr(t.red, "id", None), getattr(t.test, "id", None), t.commit)
           for t in records.scenario_turns(store, run.id, workflow)]
    assert got == [(s, ids[r], ids[t], f"sha{ids[t]}" if t >= 0 else None) for s, r, t in turns]


@pytest.mark.fr("FR-205")
@pytest.mark.parametrize("now, says", [
    (SECOND, ["scenario 2 of 3", f"`{B}`", C, "@scenario(", "`scenarios(...)`", "before its turn"]),
    (None, []),
    ({"built": (A, B, C), "now": None, "later": ()}, []),
], ids=["the second of three", "none handed", "after the last"])
def test_the_scenario_input_is_the_scenario_the_step_is_handed_and_reads_no_records(now, says):
    told = inputs._scenario(inputs.Sources(None, None, None, None, None, scenario=handed(now)))
    assert all(part in told for part in says) and bool(told) is bool(says), told


@pytest.mark.fr("FR-205")
@pytest.mark.fr("FR-103")
@pytest.mark.parametrize("now, subject, body", [
    (SECOND, "Build for scenario 2/3: ", ["Build: build done", f"Scenario: {B}"]),
    (None, "Build: build done", []),
], ids=["a scenario", "none"])
def test_a_scenarios_commit_names_it_and_one_without_is_as_before(store, run, now, subject, body):
    walked(store, run.id, "bu")
    message = run_record.step_message(store, run, engine.get("test", STEPS), None, handed(now))
    first, *rest = message.splitlines()
    assert first.startswith(subject) and [line for line in rest if line in body or "Scenario:" in line] == body


@pytest.mark.fr("FR-205")
@pytest.mark.fr("FR-080")
@pytest.mark.parametrize("scenario, cell", [(A, "failed (3 failing)"), (B, "failed"), (C, "—")],
                         ids=["a count", "no count", "red never reached it"])
def test_the_records_failing_cell_says_how_red_failed_its_scenario(store, tmp_path, scenario, cell):
    target = make_target(tmp_path / "target")
    run = records.new_run(store, "Count to three", str(target), git(target, "rev-parse", "HEAD"))
    checkout = Workspace.create(target, tmp_path / "ws", run.branch, run.base_commit)
    walked(store, run.id, "bwrutwrut", reds=[{"name": "tests_fail_first", "passed": True,
                                              "failing": {"count": 3, "tests": []}}])
    text = run_record.render(store, records.end(store, run.id, "accepted", "done"), checkout, STEPS)
    row = next(line for line in section(text, "## The scenarios, one at a time").splitlines() if scenario in line)
    assert row.split("|")[2].strip() == cell, row


def report(ran):
    """A Cucumber report naming each of `ran`, passed or failed."""
    return json.dumps([{"uri": "features/n.feature", "elements": [
        {"name": name.split(": ")[1], "steps": [{"result": {"status": "passed" if held else "failed"}}]}
        for name, held in ran.items()]}])


def judged_by(tmp_path, monkeypatch, check, ran, built=(), later=(), before=None, focused=False):
    """What `check` says of a codebase holding FEATURE whose tests fail and report `ran`: the run's baseline kept
    `before` as the scenarios it ran (None: it kept no list), and where `focused` only the focused tests ran."""
    (tmp_path / "features").mkdir()
    (tmp_path / "features" / "n.feature").write_text(FEATURE)
    (tmp_path / "scenarios.json").write_text(report(ran))
    (tmp_path / "coverage.json").write_text(json.dumps({"totals": {"percent_covered": 10.0}, "files": {}}))
    monkeypatch.setattr(checks, "_set_up_then",       # the tests, as run: they fail and write this report
                        lambda ctx, argv: ((tmp_path / "scenarios.json").write_text(report(ran)), (1, "", {}))[1])
    monkeypatch.setattr(checks, "_latest_step", lambda ctx, name:
                        None if before is None else SimpleNamespace(checks=[{"scenarios": before}]))
    if focused:
        monkeypatch.setattr(checks, "_focused_argv", lambda ctx: ["pytest"])
    settings = config.TargetConfig(hand_built=("features/",), scenario_report="scenarios.json",
                                   coverage_report="coverage.json", coverage_floor=90.0)
    return checks.get(check)(CheckContext(
        run=None, step=None, checkout=SimpleNamespace(path=tmp_path, target=str(tmp_path)), target_config=settings,
        changed=set(), envelope=None, before="", built=built, later=later))


@pytest.mark.fr("FR-205")
@pytest.mark.fr("FR-192")
@pytest.mark.fr("FR-207")
@pytest.mark.parametrize("check, ran, built, later, before, focused, passed, said, unsaid", [
    ("scenarios_bound", {A: True, C: False}, (), (B, C), None, False, False, C, B),
    ("scenarios_pass", {A: True, B: False}, (A,), (C,), None, False, False, f"{B} (did not pass)", C),
    ("tests_pass", {A: False, B: True}, (A,), (), None, False, False, f"{A} (did not pass)", B),
    ("coverage_holds", {}, (), (C,), None, False, True, "last scenario", "%"),
    ("tests_pass", {A: False}, (), (), [A], False, False, f"{A} (did not pass)", f"{B} ("),
    ("tests_pass", {B: False}, (B,), (C,), [A], True, False, f"{B} (did not pass)", f"{A} ("),
], ids=["bound before its turn", "only those built so far", "an earlier one broken", "coverage at the last",
        "a tidy's earlier scenario broken", "focused names only those built"])
def test_red_and_test_excuse_the_scenarios_to_come_and_name_those_broken_before(tmp_path, monkeypatch, check, ran,
                                                                                 built, later, before, focused,
                                                                                 passed, said, unsaid):
    result = judged_by(tmp_path, monkeypatch, check, ran, built, later, before, focused)
    assert result.passed is passed and said in result.note and unsaid not in result.note, result.note


SINCE = "scenarios_pass_since_baseline"


@pytest.mark.fr("FR-207")
@pytest.mark.parametrize("check, before, ran, passed, said, unsaid, left", [
    (SINCE, [A], {A: True}, True, f"left for the run that builds them: {B}; {C}", "not run", [B, C]),
    (SINCE, [], {}, True, "no scenario of the operator's ran before", "0 scenarios", [A, B, C]),
    (SINCE, [A, B], {A: True, B: False}, False, f"{B} (did not pass)", f"{C} (", [C]),
    (SINCE, [A], {}, False, f"{A} (not run)", f"{B} (", [B, C]),
    (SINCE, None, {A: True}, False, f"{B} (not run)", None, None),
    ("scenarios_pass", [A], {A: True}, False, f"{B} (not run)", None, None),
], ids=["left for their run", "none ran before", "one that ran before broken", "one that ran before no longer run",
        "baseline kept none", "a change is unchanged"])
def test_a_tidy_is_held_to_the_scenarios_its_baseline_ran_and_leaves_the_rest_named(tmp_path, monkeypatch, check,
                                                                                    before, ran, passed, said,
                                                                                    unsaid, left):
    result = judged_by(tmp_path, monkeypatch, check, ran, before=before)
    assert result.passed is passed and said in result.note, result.note
    assert unsaid is None or unsaid not in result.note, result.note
    assert result.left == left


LEFT = "## Scenarios left for the run that builds them"


@pytest.mark.fr("FR-207")
@pytest.mark.parametrize("script, kept, shown", [
    ("bt", {"name": SINCE, "passed": True, "left": [B, C]}, [f"- {B}", f"- {C}"]),
    ("bt", {"name": "scenarios_pass", "passed": True}, None),
    ("bf", {"name": SINCE, "passed": False, "left": [B]}, None),
], ids=["left named", "none left", "only a failing test"])
def test_the_record_names_the_scenarios_a_tidys_passing_test_left(store, tmp_path, script, kept, shown):
    target = make_target(tmp_path / "target")
    run = records.new_run(store, "Tidy the code", str(target), git(target, "rev-parse", "HEAD"))
    checkout = Workspace.create(target, tmp_path / "ws", run.branch, run.base_commit)
    walked(store, run.id, script, to_build=(), greens=[[kept]])
    text = run_record.render(store, records.end(store, run.id, "accepted", "done"), checkout, workflows.TIDY_CODE)
    if shown is None:
        assert LEFT not in text, text
    else:
        assert [line for line in section(text, LEFT).splitlines() if line.startswith("- ")] == shown, text
