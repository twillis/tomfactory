# Run 296: accepted

*A change run, started 2026-12-25 20:10 UTC, took 76m 27s, an estimated $7.81 of agent time.*

## The request

A scenario whose new tests all guard behaviour already there cannot pass red. When the run's own test files, run alone, have no failing test, red falls back to the whole suite (about eight minutes here), which passes, so red fails with "the new tests pass before anything was built", even when the test writer named every one of them in already_true. Building one scenario at a time makes this common: run 294 lost three reds to it, about 25 minutes, and its test writer invented a failing test to get through.

Build what is signed off in features/guard-scenarios-at-red.feature (change record: specs/001-near-loop-factory/changes/2026-12-25-guard-scenarios-at-red.md): when the run's tests run alone and none fails, red settles there, without the whole suite, passing when every passing new test is named as a guard and sending the tests back naming each one that is not.

Operator decision (2026-12-25): focused tests for each scenario for quickness, the whole suite at review time. The red check is hand-built (factory/checks.py), so the orchestrator writes that part from the plan before approval; the run writes the glue and tests.

## The dialogue

### Round 1

The analyst:

- nothing to raise

The planner (aligned: yes; how much dialogue this needs: No dialogue: the operator's decision of 2026-12-25 ("focused tests for each scenario for quickness, the whole suite at review time", in the change record) and the signed-off feature settle the behaviour, and runs 294 and 295 already show how to plan a hand-built Part A, so the plan is proposed at once.):

- nothing to raise

The architect:

- A note for the planner: Drop case (b) of the new unit test: a focused run that exits non-zero with no failing test named returns None before _holding is read, which the existing row `({"tests/test_new.py": NEW_PASSES, "tests/fixtures/rows.json": "{}\n"}, None, False, "pass before")` of test_anything_but_a_new_test_failing_is_settled_by_the_whole_suite_as_before (tests/test_narrow_red.py:128) already tests; make case (a) (the run edits only tests/test_old.py) a row of that existing parametrised test, adding a settings/already_true column, not a new test (S9: one behaviour, tested once, in one table).
- A note for the planner: In tests/test_narrow_red.py:121 the comment 'The new tests pass: the whole suite is run, as before' becomes untrue after Part A; reword it to say the fallback happens because NARROWED keeps no baseline names, and keep the test's name unchanged, since a renamed test looks new to the baseline and red would then hold it to already_true (ideal: code a newcomer can read without running it).
- A note for the planner: The Then steps in tests/test_guard_scenarios_at_red.py check pytest's summary wording ('2 passed' against '4 passed'); have tests/drivers/red.py expose which tests red ran (for example read from red-report.xml) behind a name it owns, so a change in pytest's output means one fix in the driver, not edits to the glue (FR-206; ideal: layers with explicit interfaces).
- A note for the planner: In Part A's _run_alone, some_failed reads the judge's verdict (alone.passed) while none_failed reads the raw exit code; deriving both from alone.exit_code and the failing count would make the three outcomes (failed, held, anything else) readable without knowing what _judged_red returns.

The plan check:

- Asked for a measurement (Q871): Before scenario 1's red, check that the factory process that will drive this run is running main's `factory/checks.py` with Part A, for example that its `_run_alone` contains `none_failed = alone.exit_code == 0`. Scenario 1's new tests all hold before the build. A factory still running the old `_run_alone` would fall back to the whole suite and fail red with 'pass before': the very loss this run fixes.
  Answered by the orchestrator: Measured: the driver is a fresh process that `factory approve` spawns (operations.launch: `sys.executable -m factory _drive`, cwd = the package's checkout, src/tomfactory on main). The orchestrator runs approve from that checkout, after Part A is merged on main and the canary has passed, so red runs main's checks.py with Part A. Before approving, the orchestrator will check main's `_run_alone` holds Part A's change and that no older driver for this run is alive.
- Blocking: FR-152 in specs/001-near-loop-factory/spec.md would contradict the built behaviour and the amended FR-176. The plan's Builder step changes only the phrase 'the files pass'. FR-152 would still say the focused run 'MUST settle red as passed only when it exits as failing and its test report names at least one failing test', and that in every other case the whole suite runs 'so what red decides does not change'. After Part A both are false: red now passes on the focused run when it exits passing and every new test that held is named. Red also no longer sees a helper that breaks an older test. The plan says 'every document this makes untrue is given to a step', so it also contradicts itself. Fix it in the Builder's FR-152 edit: change 'only when it exits as failing and its test report names at least one failing test' to add ', or where it exits passing and its report names a new test that held, as FR-176 says'. Replace 'so what red decides does not change' with: a break of an older test is caught by the whole suite at `test` (FR-205). Add an amendment note citing the operator, 2026-12-25, and the change record.
- A note for the planner: Verified by reading checks.py:488 and :617-618: `CheckResult.exit_code` exists, and `_tests_judged` does not set it today, so Part A's change 1 is needed and enough.
- A note for the planner: Verified by grep under factory/: no code reads `exit_code` from a stored check. Recording it on baseline, tests_pass and red results changes nothing else.
- A note for the planner: Verified by reading `_latest_step` and `_known_before`: with NARROWED and no already_true, the existing row for new tests that pass has no store, so `_holding` is [] and it still falls back to the whole suite, as the plan says.
- A note for the planner: Verified against FR-206 and .factory.toml (`drivers = ["tests/drivers/"]`): glue importing `tests.drivers.red` is allowed. tests/drivers/__init__.py exists, so `tests/drivers/red.py` imports as a package module when the focused run names it explicitly.
- A note for the planner: I worked out the scenario counts from the plan's setup. The whole suite holds test_old (1), test_other (1) and test_new (2), so '4 passed'. The focused run is tests/test_new.py only, so '2 passed'. Both expected values are right.
- A note for the planner: Scenario 2: the second test's name must not contain 'test_new_already_holds' (for example not `test_new_already_holds_too`). Otherwise the assertion that the note does not name `test_new_already_holds` fails as a substring check, even though `_unnamed` works. Name it something like `test_new_also_holds`.
- A note for the planner: Unit test cases (a) and (b): 'red fails with "pass before"' does not separate the whole-suite fallback from the new send-back, because the send-back note also says 'pass before'. Pin each case's exact whole-suite summary instead: (a) '2 passed' (test_old and test_other); (b) '3 passed' (test_old, test_other and test_new).
- A note for the planner: factory/run_record.py `_failing` would show a scenario whose red passed on guards as 'failed (0 failing)'. FR-205 says the run's record shows each scenario's failing result, and this change is what makes that line false. A three-line fix by the builder in this run is cheaper than a backlog entry.
- A note for the planner: The plan's backlog tidy names only a run whose new tests are all skipped. A mixed run is also let through on the new path: one named held test plus one skipped new test passes red, and the skipped test is never judged. That matches today's failing path, but the tidy's wording should cover it.
- A note for the planner: After Part A, `_holding`'s docstring ('none is judged, so red decides as before') is still true. config.py:71 ('"" runs the whole suite') is still true. The old 2026-11-25 change record is history and stays as it is.
- A note for the planner: I made no correction to the plan's list of what it depends on: FR-152, FR-176, FR-205 and FR-206 are named rightly.

### Round 2

The analyst:

- nothing to raise

The planner (aligned: yes; how much dialogue this needs: No further dialogue: the operator's decision of 2026-12-25 and the signed-off feature settle the behaviour, and this round only takes or declines the points from round 1.):

- Declined, with its reason: The plan check's note to fix factory/run_record.py `_failing` in this run: S8 requires a test that fails first, and `test_the_records_failing_cell_says_how_red_failed_its_scenario` walks two reds with fixed check rows, so it needs a new shape, which is more than three lines. The ask and the ruling are about red, so it stays a named tidy for the architect.
- Declined, with its reason: The plan check's note to pin '3 passed' for unit case (b): case (b) is dropped on the architect's note, because the existing row `({"tests/test_new.py": NEW_PASSES, "tests/fixtures/rows.json": "{}\n"}, None, False, "pass before")` already tests that path, which returns None before `_holding` is read.

The architect:

- A note for the planner: In the Architect step, fold the `factory/run_record.py` `_failing` 'failed (0 failing)' tidy into the existing docs/backlog.md:390 Suggestion about `_failing` (one entry per function, not two): `records.Turn` carrying red's outcome is where the 'every new test held as a guard' case would be told apart, so both are one change.

The plan check:

- A note for the planner: Verified by reading checks.py:601-607: _tests_judged deletes the test_report before every run, so red-report.xml holds only the run red made last (the focused run or the whole suite), and tests_red_ran reads what the plan says it does.
- A note for the planner: Verified by working the new row of test_anything_but_a_new_test_failing_is_settled_by_the_whole_suite_as_before from its setup: already_true=[] makes the baseline name tests.test_old::test_old_still_holds and tests.test_other::test_old_still_holds; the focused run of tests/test_old.py holds with no new test, so _holding is [] and red falls back to the whole suite, which says '2 passed' (the focused run alone would say '1 passed'), so the result is False with 'pass before'.
- A note for the planner: The Documenter's quoted sentence 'So what red decides is what it decided before' is not how docs/manual.md:830-831 reads: it says 'So what red decides is what it decided before; it is quicker only when the new tests fail, which is the usual case'; drop the second clause too, as it is untrue after Part A.
- A note for the planner: docs/manual.md:823's comment ('needed: red is settled by a test the report names as failing') should also say the report names the new tests that held, which red now judges as guards.
- A note for the planner: tests/test_narrow_red.py:123's comment on the helper row ('the whole suite fails, red holds') is now true only because NARROWED keeps no baseline names; reword it like the first row's comment so a reader does not think red still catches a broken older test when names are kept.
- A note for the planner: The plan's quoted FR-152 phrases and contracts/workflow.md:137's tests_fail_first row match the checkout's text, so each Builder edit has something to replace.

The planner proposed plan version 1; it was agreed with notes taken into the next version.

Re-checked against the codebase at 4b6a6f8e06, which had moved: accept; found: nothing.

## The approved plan (version 2)

#### Guard scenarios at red: red settles on the run's own tests when none fails

##### Why

With a `red_command`, red runs the run's own test files alone (FR-152). Today it settles there only when one of them fails. When none fails, `tests_fail_first` falls back to the whole suite, about 8 minutes here. That suite passes, so red fails with "the new tests pass before anything was built", even when the test writer named every new test in `already_true`. Building one scenario at a time (FR-205) makes this common. Run 294 lost three reds to it.

**Ruling applied whole.** The operator, 2026-12-25, recorded in `specs/001-near-loop-factory/changes/2026-12-25-guard-scenarios-at-red.md` ("**The operator.**"): "Let's add just focused test for each scenario for quickness and the whole suite at review time". The scenarios in `features/guard-scenarios-at-red.feature` were signed off 2026-12-25. When the run's tests run alone and none fails, red settles there in both of the feature's cases:

- every passing new test is named as a guard: red passes;
- some are not named: red sends the tests back, naming each one that is not.

The whole suite is left for the last scenario's `test` step (FR-205), which already runs it.

##### What this depends on, presumed to work

These are on main and are not re-verified here:

- FR-152's focused run (`_focused_argv`, `_tests_judged`);
- FR-176's guard naming (`_holding`, `_known_at_red`, `_already_true`, `_unnamed`);
- FR-205's one-scenario-at-a-time loop, and its last green over the whole suite;
- FR-206's drivers (`drivers = ["tests/drivers/"]`, `glue_check = "warn"`).

##### Part A: hand-built, written by the orchestrator on main before approval

All of it is in `factory/checks.py`.

**1. `_tests_judged`: keep the exit code.** `CheckResult.exit_code` already exists. Add `exit_code=code` to the final return:

```python
    passed, note = judge(code)
    return CheckResult(passed, note if passed else _said(note, output), output=output, contained=contained,
                       measured=_coverage(ctx), failing=_failing(ctx), exit_code=code)
```

**2. `_run_alone`: settle red when none fails.** Both outcomes are read from the exit code and the report's failing count, not from the judge's verdict. The send-back keeps one home for both cases:

```python
def _run_alone(ctx, judge) -> CheckResult | None:
    """The run's own test files, run alone with the codebase's red command (FR-152): what they did, where it settles
    red; else None, for the whole suite. It settles red on a timeout; where a test among them fails, as the test
    report names; and where none fails and the report names a new test that held, so each can be judged as a guard
    (FR-176). The operator, 2026-12-25: focused tests for each scenario, the whole suite at review time."""
    argv = _focused_argv(ctx)
    if argv is None:
        return None
    paths = run_test_files(ctx.checkout, ctx.target_config)
    alone = _tests_judged(ctx, judge, argv)
    if alone.timed_out:
        return alone
    failing_count = (alone.failing or {}).get("count") or 0
    some_failed = alone.exit_code != 0 and failing_count > 0
    none_failed = alone.exit_code == 0
    if not (some_failed or none_failed):     # nothing collected, or failing with no failing test named
        return None
    holding = _holding(ctx)
    if none_failed and not holding:      # no new test the factory can tell: the whole suite, as before
        return None
    unnamed = _unnamed(holding, _already_true(ctx))
    if unnamed:      # FR-176: each new test fails, unless the test writer named it as a guard
        return replace(alone, passed=False, note=(
            "these new tests pass before anything was built, so they do not describe the change: "
            + ", ".join(unnamed[:FAILING_KEPT]) + ". Make each fail before the build, or, where the plan marks "
            "it as a guard on existing behaviour, list it in already_true with why"))
    said = "fail" if some_failed else "hold, each new test among them named as a guard on existing behaviour"
    return replace(alone, passed=True, note=f"the run's test files, run alone, {said}: " + ", ".join(paths))
```

`some_failed` matches today's `alone.passed and count`. A non-zero exit with a failing test named is never the runner's "no tests" code, because a run that collects nothing names no failing test.

**3. `tests_fail_first`'s docstring.** Its last paragraph becomes:

> Where the codebase names a `red_command`, the run's own test files are run alone first (FR-152). Red settles there when a test among them fails, as the test report names. It also settles there when none fails and the report names a new test that held. Either way, no new test among them may hold unless the test writer named it in `already_true` (FR-176). Anything else is settled by the whole suite, as before: they find nothing to run, exit failing with no failing test named, or hold with no new test the factory can tell (the baseline kept no names, or the report names none).

The comment on its last line becomes `# anything else is settled by the whole suite`.

###### How this differs from what it carries over

- **New tests that all hold, with the baseline's names kept.** Today the whole suite judges them and red fails. Now red judges them alone: it passes when every one is named in `already_true`, and otherwise sends back each one not named, as the failing path already does. The ruling requires this.
- **A helper the run changed breaks an older test.** Today red runs the whole suite, sees the older test fail, and takes the break as red. Now a run whose new tests all hold is judged alone, so red no longer sees the broken older test. The last scenario's whole-suite `test` step catches it instead (FR-205). This is the operator's "the whole suite at review time".
- **Unchanged:**
  - a timeout;
  - the failing path and its notes;
  - no `red_command`;
  - no run test files;
  - the no-tests exit code;
  - a non-zero exit with no failing test named;
  - a baseline that kept no names;
  - a run with no new test that held.

##### The run's steps

The feature's two scenarios are built one at a time (FR-205). Bind each with `@scenario` in its own turn, never `scenarios(...)`, because red refuses a scenario bound before its turn.

###### Test writer, scenario 1

1. **`tests/drivers/red.py`, new: the red driver (FR-206).**
   - Move into it, unchanged in behaviour, from `tests/test_narrow_red.py`:
     - the `red` fixture's inner `run`, as `run_red(tmp_path, written, committed=None, settings=None, already_true=None, named_before=(), check="tests_fail_first") -> CheckResult`;
     - `WrittenBy`;
     - `OLD`, `NEW_FAILS`, `NEW_PASSES`, `NARROW`, `NARROWED`, `STRICT`.
   - Name the checkout's directory once, as `CHECKOUT = "ws"`. `run_red` creates the checkout at `tmp_path / CHECKOUT`, as it does today.
   - Add `tests_red_ran(tmp_path) -> set[str]`. It returns the name of each `<testcase>` in the checkout's `red-report.xml` (`tmp_path / CHECKOUT / "red-report.xml"`), read with `xml.etree.ElementTree`. That file is written both by the focused run and by the whole suite under `STRICT`, so it holds whichever red ran last. This is the one place that knows how to tell what red ran. A change in the runner's output then means one fix here, not edits to the glue.
   - It may import `factory` and `tests.conftest` (`commit_files`, `git`). That is a driver's job.
2. **`tests/test_narrow_red.py`.**
   - The `red` fixture becomes `return functools.partial(run_red, tmp_path)`.
   - The moved names are imported from `tests.drivers.red`.
   - On `test_anything_but_a_new_test_failing_is_settled_by_the_whole_suite_as_before`, keep the name, which the baseline knows:
     - Add `@pytest.mark.fr("FR-176")` beside its FR-152 mark.
     - Add three columns, `settings, already_true, ran`. The existing rows get `NARROWED, None, ""`.
     - The body becomes `result = red(written, committed, settings=settings, already_true=already_true)`, then `assert result.passed is passes and says in result.note and ran in result.output`.
   - Reword the comment on the first row (`# The new tests pass: the whole suite is run, as before, …`) to: `# The new tests pass, but with no baseline names (NARROWED) none can be told as new: the whole suite judges them.`
   - Add one row, preceded by the comment `# The run edits an old test file and adds no test: nothing new held, so the whole suite judges it.`:
     - `({"tests/test_old.py": OLD + "\n"}, {"tests/test_other.py": OLD}, STRICT, [], False, "pass before", "2 passed")`
     - `2 passed` is the whole suite: `tests/test_old.py` and `tests/test_other.py`. The focused run alone would say `1 passed`.
   - Every other existing test stays as it is.
3. **`tests/scenario_requirements.py`.** Add under `# guard-scenarios-at-red.feature`:
   - `"A scenario whose new tests are all guards passes red": ("FR-176", "FR-152")`
   - `"A passing test not named as a guard is sent back without the whole suite": ("FR-176", "FR-152")`
4. **`tests/test_guard_scenarios_at_red.py`, new: the glue.**
   - It imports only `pytest_bdd` and `tests.drivers.red`.
   - Scratch codebase: commit `tests/test_old.py` (the driver's default) and `tests/test_other.py`.
   - The run writes `tests/test_new.py` with two passing tests, `test_new_already_holds` and `test_new_also_holds`. The second name must not contain the first.
   - Settings: `STRICT`.
   - Given "a run building a scenario whose new tests all pass before the build": put those files in `ctx`.
   - Given "the test writer named each of them as a guard on existing behaviour": `already_true` names both.
   - When "red runs the scenario's tests": `run_red(tmp_path, ...)` with `ctx`'s files, `STRICT` and `already_true`.
   - Then "red passes without running the whole suite": the result passed, and `tests_red_ran(tmp_path) == {"test_new_already_holds", "test_new_also_holds"}`.

###### Test writer, scenario 2

Add to `tests/test_guard_scenarios_at_red.py`:

- Bind the second scenario with `@scenario`.
- Given "the test writer named only some of them as guards": `already_true` names only `test_new_already_holds`.
- Then "the tests are sent back, naming each passing test not named as a guard": not passed; the note names `test_new_also_holds` and does not name `test_new_already_holds`.
- And "the whole suite is not run": `tests_red_ran(tmp_path)` is only the two new tests, without `test_old_still_holds`.

###### Builder (scenario 1's build)

Scenario 1's build does the following. Scenario 2's build has nothing left to change, and says so.

- **`specs/001-near-loop-factory/spec.md`, FR-152:**
  - Change "that run MUST settle red as passed only when it exits as failing and its test report names at least one failing test" to "that run MUST settle red when it exits as failing and its test report names at least one failing test, or where it exits passing and its report names a new test that held, as FR-176 says".
  - In "In every other case (the files pass, nothing is collected, …)", change "the files pass" to "the files pass with no new test FR-176 can judge".
  - Replace "so what red decides does not change" with "and a break of an older test is caught by the whole suite at `test` (FR-205)".
  - Append: *(Amended 2026-12-25: the operator, "Let's add just focused test for each scenario for quickness and the whole suite at review time"; the change record `specs/001-near-loop-factory/changes/2026-12-25-guard-scenarios-at-red.md`.)*
- **`specs/001-near-loop-factory/spec.md`, FR-176.** Append:

  > Where the run's test files, run alone, exit passing and the report names at least one new test that held, red MUST settle there without the whole suite. It passes when each such test is named in `already_true`, and otherwise sends the tests back naming each that is not. The whole suite is judged at the last scenario's `test` (FR-205). *(Amended 2026-12-25: the operator, "Let's add just focused test for each scenario for quickness and the whole suite at review time"; the change record `specs/001-near-loop-factory/changes/2026-12-25-guard-scenarios-at-red.md`. Run 294 lost three reds when a scenario's tests all guarded what was there.)*

- **`specs/001-near-loop-factory/contracts/workflow.md`, the `tests_fail_first` row.** It now reads: "…and settles the check when it exits so **and** its test report names a failing test, or when it exits passing and the report names a new test that held, each then judged against `already_true` (FR-176); anything else but a timeout is settled by the whole suite (FR-152)".

###### Documenter

- **`docs/manual.md`**, the red_command paragraph ("A test among them failing, as the test report names, settles red. Anything else is settled by the whole suite…"):
  - Say that the run's tests holding, with a new test among them, also settle red there: red passes when each new test is named as a guard and sends back those that are not.
  - Drop "the files passing" from the whole-suite cases, and drop "So what red decides is what it decided before".
  - Say that a helper breaking an older test is now caught by the last scenario's whole-suite `test`.
- **`CHANGELOG.md`**: one entry.

###### Architect

**Closes**, moving it from `docs/backlog.md` to `docs/backlog-done.md` with this run named: the Warning that begins "the orchestrator, from run 294's record: a scenario whose new tests are all guards (each named in `already_true`) cannot pass red."

**Adds, as tidies left for a later small sprint:**

- `factory/run_record.py` `_failing` shows a scenario whose red passed on guards as "failed (0 failing)". It should say that every new test held as a guard. `test_the_records_failing_cell_says_how_red_failed_its_scenario` in `tests/test_building_scenarios.py` gains a row for it.
- A new test skipped in the focused run counts as neither held nor failed, so it is never judged at red. A run whose new tests are all skipped falls back to the whole suite. A run with a named held test beside a skipped new test passes red without the skipped one judged, as the failing path already does.

##### Tests: kind of each (FR-176's `already_true`)

Part A is on main before approval, so every test of this run is a **guard on existing behaviour**. The test writer lists each in `already_true`, with this plan's Part A as the reason. This is the precedent of runs 294 and 295.

- Scenario 1's glue test (FR-176, FR-152): guard.
- Scenario 2's glue test (FR-176, FR-152): guard.
- `test_anything_but_a_new_test_failing_is_settled_by_the_whole_suite_as_before`, every row, the new one included (FR-152, FR-176): guard.
  - Its new columns change each case's id, so the test writer names it by its bare name, which names every case (FR-176).
- Every other existing test in `tests/test_narrow_red.py`: unchanged guard.

Because every new test is a guard, `_needing_breaks` is empty and no break is needed (FR-185). `scenarios_caught_breaks` then reports "not checked" (FR-194).

**The refusals red makes, each tested:**

- a passing new test that is not named (scenario 2);
- no new test to judge, so the whole suite runs (the new row: `2 passed`);
- a non-zero exit with nothing named, so the whole suite runs (existing row, `tests/fixtures/rows.json`);
- a baseline that kept no names (existing first row);
- a test file that cannot be read (existing row).

##### Left for the operator at merge

None: every document this makes untrue is given to a step above.

### Notes taken into the plan, when it was agreed

- Note 1, the architect: In the Architect step, fold the `factory/run_record.py` `_failing` 'failed (0 failing)' tidy into the existing docs/backlog.md:390 Suggestion about `_failing` (one entry per function, not two): `records.Turn` carrying red's outcome is where the 'every new test held as a guard' case would be told apart, so both are one change.
- Note 4, the plan check: The Documenter's quoted sentence 'So what red decides is what it decided before' is not how docs/manual.md:830-831 reads: it says 'So what red decides is what it decided before; it is quicker only when the new tests fail, which is the usual case'; drop the second clause too, as it is untrue after Part A.
- Note 5, the plan check: docs/manual.md:823's comment ('needed: red is settled by a test the report names as failing') should also say the report names the new tests that held, which red now judges as guards.
- Note 6, the plan check: tests/test_narrow_red.py:123's comment on the helper row ('the whole suite fails, red holds') is now true only because NARROWED keeps no baseline names; reword it like the first row's comment so a reader does not think red still catches a broken older test when names are kept.

### The estimate

Part A is about 25 lines in factory/checks.py, written by the orchestrator. The run is two scenario turns (each: write tests, red, build, test), with a small driver moved out, one table row, two glue scenarios, three spec edits, a manual paragraph and a backlog move. Every test is a guard, so no break step runs. That is about 60-75 minutes of steps and about $18-22, in line with runs 293 and 270 and lighter than 294.

Beside it, from the factory's own records, the last 5 runs of this kind on this codebase that were accepted:

- Run 294 (accepted, 2026-12-25): 129 minutes of steps, $25.88
- Run 293 (accepted, 2026-12-25): 61 minutes of steps, $18.69
- Run 291 (accepted, 2026-12-25): 76 minutes of steps, $19.97
- Run 289 (accepted, 2026-12-24): 85 minutes of steps, $30.97
- Run 270 (accepted, 2026-12-21): 68 minutes of steps, $19.84

### Declined by the planner, with its reason

- The plan check's note to fix factory/run_record.py `_failing` in this run: S8 requires a test that fails first, and `test_the_records_failing_cell_says_how_red_failed_its_scenario` walks two reds with fixed check rows, so it needs a new shape, which is more than three lines. The ask and the ruling are about red, so it stays a named tidy for the architect.
- The plan check's note to pin '3 passed' for unit case (b): case (b) is dropped on the architect's note, because the existing row `({"tests/test_new.py": NEW_PASSES, "tests/fixtures/rows.json": "{}\n"}, None, False, "pass before")` already tests that path, which returns None before `_holding` is read.

### Notes raised on this plan, not taken into it

Notes never hold the dialogue open; the plan above is what is built. Take any into the plan by its number when you agree: factory agree --take <number>.

- Note 2, the plan check: Verified by reading checks.py:601-607: _tests_judged deletes the test_report before every run, so red-report.xml holds only the run red made last (the focused run or the whole suite), and tests_red_ran reads what the plan says it does.
- Note 3, the plan check: Verified by working the new row of test_anything_but_a_new_test_failing_is_settled_by_the_whole_suite_as_before from its setup: already_true=[] makes the baseline name tests.test_old::test_old_still_holds and tests.test_other::test_old_still_holds; the focused run of tests/test_old.py holds with no new test, so _holding is [] and red falls back to the whole suite, which says '2 passed' (the focused run alone would say '1 passed'), so the result is False with 'pass before'.
- Note 7, the plan check: The plan's quoted FR-152 phrases and contracts/workflow.md:137's tests_fail_first row match the checkout's text, so each Builder edit has something to replace.

## How it follows the ideals

- Layers with explicit interfaces: the glue reaches red only through tests/drivers/red.py (`run_red`, `tests_red_ran`), so a change in the runner's output is one fix in the driver (FR-206).
- Code a newcomer can read: `_run_alone` names `failing_count`, `some_failed` and `none_failed` from the exit code and the report, with a comment on each fallback, and the reworded table comment says why the first row falls back.
- Follow the language: plain Python functions, functools.partial for the fixture, ElementTree for the report; nothing foreign.
- Parametrised tests: the 'nothing new held' case is one more row of the existing whole-suite table, not a new test (S9: one behaviour, tested once).

## Where it conflicts with them

- The operator's ruling deliberately moves the catch of a helper that breaks an older test from red to the last scenario's whole-suite `test` (FR-205). S8 still holds, because the new tests are guards named as such, but red no longer sees that break. FR-152, FR-176, the contract and the manual are amended to say so.

## How it went

| Step | Attempt | Result |
|------|---------|--------|
| dialogue_analyst | 1 | passed |
| dialogue_planner | 1 | passed |
| dialogue_architect | 1 | passed |
| dialogue_check | 1 | passed |
| dialogue_analyst | 2 | passed |
| dialogue_planner | 2 | passed |
| dialogue_architect | 2 | passed |
| dialogue_check | 2 | passed |
| recheck_plan | 1 | passed |
| baseline | 1 | passed |
| write_tests | 1 | passed |
| red | 1 | passed |
| build | 1 | passed |
| test | 1 | passed |
| write_tests | 2 | passed |
| red | 2 | passed |
| build | 2 | passed |
| test | 2 | passed |
| propose_breaks | 1 | passed |
| try_breaks | 1 | passed |
| check_survivors | 1 | passed |
| check_scenario_breaks | 1 | passed |
| architecture_review | 1 | passed |
| document | 1 | passed |
| converge | 1 | passed |
| retro | 1 | passed |
| finish | 1 | passed |

**Outcome: accepted.** the tests pass and the review found the result matches the request, the plan and the ideals

## The scenarios, one at a time

| Scenario | Failing (red) | Passing (test) | Commit |
|----------|---------------|----------------|--------|
| features/guard-scenarios-at-red.feature: A scenario whose new tests are all guards passes red | failed (0 failing) | passed | `955c723838` |
| features/guard-scenarios-at-red.feature: A passing test not named as a guard is sent back without the whole suite | failed (0 failing) | passed | — |

## The review: accept

- Part A is on main: factory/checks.py keeps the exit code at line 618 and _run_alone settles red when none fails (lines 864-882), so the request's behaviour is in place, and both scenarios of features/guard-scenarios-at-red.feature are bound one at a time with @scenario.
- Each Then step's function asserts what its sentence says. 'red passes without running the whole suite' checks the pass and that red ran exactly the two new tests. 'the tests are sent back, naming each passing test not named as a guard' checks a failure whose note names test_new_also_holds and not test_new_already_holds. 'the whole suite is not run' checks the same exact two-test set, without test_old_still_holds.
- Every step of the plan is built: the driver move with CHECKOUT and tests_red_ran, the table test's new mark, columns and row, the reworded comments (Note 6 included), the scenario_requirements entries, the FR-152 and FR-176 amendments, the contract row, the manual paragraph (Notes 4 and 5 included), the changelog entry, and the backlog move with the _failing tidy folded into its existing entry (Note 1).
- specs/001-near-loop-factory/spec.md:439 (FR-205) says that for each scenario 'red fails them'; a scenario whose new tests are all guards now passes red without a test failing. It should say red fails them, or passes them alone when each one that holds is named in already_true (FR-176). This is outside the documenter's paths, for the orchestrator at merge.
- test_anything_but_a_new_test_failing_is_settled_by_the_whole_suite_as_before in tests/test_narrow_red.py is now untrue of its name; the plan kept the name on purpose and the backlog carries the rename.
- No test covers a run that keeps baseline names, whose new tests all hold while a helper it changed breaks an older test; that case is now caught only by the last scenario's whole-suite test step, as the plan and the operator's ruling accept.
- No break step ran because every new test was named in already_true, as the plan said; scenarios_caught_breaks reports 'not checked'.

## Sprint review

For the operator at merge: what to take into the next request.

### Unbuilt

- none

### Requirement changes proposed

- none

### Ideals reported broken

- none

### Implementation details

- tests/drivers/red.py sets tests_red_ran.__test__ = False, which the plan did not mention; red runs the driver file by name and pytest would otherwise collect it as a test. Logged by the architect for a rename.
- The architect added four backlog entries beyond the plan's two tidies: one home for red-report.xml, renaming the table test, checking the table's 'ran' column with tests_red_ran, and no driver name beginning with 'test'.
- No note the planner declined or left out of the plan was applied by the build.

### Architect's warnings

- tests/drivers/red.py names a driver function tests_red_ran and needs `__test__ = False` because pytest collects any `test*` function in a file it is given by path; rename it names_red_ran and say in tests/drivers/__init__.py that no driver name begins with `test`, or the next driver a run changes will be collected as a test by red's focused run (coupling to pytest's collection rule).

### Architect's suggestions

- tests/test_narrow_red.py: the new row asserts "2 passed" in red's output, which is pytest's summary text; check a set of test names with tests_red_ran instead, the one reader the driver added for this (operator's ideal: layers with explicit interfaces; coupling to pytest's output).
- tests/drivers/red.py: `red-report.xml` is spelled in NARROW, NARROWED, STRICT and tests_red_ran; name it once as REPORT and build the four from it (S9: one home).
- tests/test_narrow_red.py: test_anything_but_a_new_test_failing_is_settled_by_the_whole_suite_as_before no longer matches its name, because new tests that hold are now settled alone; rename it in a later run whose test writer lists the new name in already_true (ideal: readable top to bottom).
- factory/run_record.py `_failing` shows a red that passed on guards as "failed (0 failing)"; this is folded into the existing `_failing`/records.Turn entry, with a row for it in test_the_records_failing_cell_says_how_red_failed_its_scenario (S9: one home).
- factory/checks.py `_run_alone`/`_holding`: a new test skipped in the focused run is never judged at red; left as the plan's tidy (hand-built: the orchestrator).

## What changed

Red now settles on the run's own test files when they run alone, pass, and name a new test that held, instead of falling back to the whole suite (about 8 minutes). Red passes when every such test is named in the test writer's already_true as a guard on existing behaviour, and otherwise sends back each one not named. A failing new test still settles red alone; a timeout, no red_command, no new test that held, and a non-zero exit with no failing test named still fall back to the whole suite. The whole suite now runs only at the last scenario's test step, so a helper change that breaks an older test is caught there rather than at red. The manual's red_command section and its test_report comment were updated to say this, and the changelog gained one entry under Unreleased. The red check in factory/checks.py was hand-built by the orchestrator before approval, not by this run. The run's tests passed after the build (1732 passed, 67 skipped, 5 deselected, 2 warnings in 489.46s). This run added 164 test lines, within the budget of 300, and removed or rewrote 74; no test file was deleted. Coverage is not measured on this codebase. The build's first attempt recorded three lines over the 120-character limit, in specs/001-near-loop-factory/contracts/workflow.md:137 and specs/001-near-loop-factory/spec.md:334 and :401; those are outside the documentation paths, so I did not touch them.

## Smells

Measured by the factory and reported, never a reason a step went back: tidy them at merge or in a later tidy.

- build (attempt 1), lines_within_length: these added lines are longer than this codebase's 120, counting indentation: specs/001-near-loop-factory/contracts/workflow.md:137 (500), specs/001-near-loop-factory/spec.md:334 (1889), specs/001-near-loop-factory/spec.md:401 (1945)

## What the factory measured

- The tests after the build, as the factory ran them (test, attempt 2): passed. The test command's last line: `1732 passed, 67 skipped, 5 deselected, 2 warnings in 489.46s (0:08:09)`
- Lines of tests this run added: 164; the codebase's budget for one run: 300, so within it.
- Lines of tests this run removed or rewrote: 74; test files deleted: none. A test cut removes lines: none were cut only if this is 0.
- Smells found: build (attempt 1), lines_within_length: these added lines are longer than this codebase's 120, counting indentation: specs/001-near-loop-factory/contracts/workflow.md:137 (500), specs/001-near-loop-factory/spec.md:334 (1889), specs/001-near-loop-factory/spec.md:401 (1945)
- Coverage: not measured on this codebase.

## The tests before and after the build

### Before the build

```text
.......................................................................  [100%]
- generated json file: /home/twillis/.tomfactory/workspaces/296/scenario-report.json -
71 passed in 29.46s
```

### After the build

```text
........................................................................ [  4%]
........................................................................ [  8%]
........................................................................ [ 12%]
........................................................................ [ 16%]
........................................................................ [ 20%]
........................................................................ [ 24%]
........................................................................ [ 28%]
........................................................................ [ 32%]
........................................................................ [ 36%]
........................................................................ [ 40%]
........................................................................ [ 44%]
........................................................................ [ 48%]
..................................ssss.................................. [ 52%]
..sssssssssssssssssssssssssssssssssssssss............................... [ 56%]
.........................ssssssssssssssssssssssss....................... [ 60%]
........................................................................ [ 64%]
........................................................................ [ 68%]
........................................................................ [ 72%]
........................................................................ [ 76%]
........................................................................ [ 80%]
........................................................................ [ 84%]
........................................................................ [ 88%]
........................................................................ [ 92%]
........................................................................ [ 96%]
.......................................................................  [100%]
=============================== warnings summary ===============================
tests/test_own_code.py::test_the_factorys_own_code_is_measured_and_reported_never_failed
  /home/twillis/.tomfactory/workspaces/296/tests/test_own_code.py:37: UserWarning: The factory's own code, reported, not judged: 7816 non-blank lines; 10 of its 696 functions have a cognitive complexity over 15, the highest: factory/engine.py:next_step (42), factory/workflows.py:overridden (42), factory/operations.py:stages (32), factory/cli.py:print_run (28), factory/run_record.py:render (21), factory/checks.py:_checks_something (19), factory/agent.py:run_agent (18), factory/checks.py:envelope_valid (18), factory/run_record.py:_written_by (17), factory/driver.py:validate (16)
    warnings.warn(f"The factory's own code, reported, not judged: {non_blank_lines()} non-blank lines; "

tests/workbench/test_a_runs_cost_at_a_glance.py::test_a_runs_total_cost_is_among_its_first_facts
  /home/twillis/.tomfactory/workspaces/296/.venv/lib/python3.14/site-packages/_pytest/fixtures.py:1392: PytestRemovedIn10Warning: Session-scoped fixtures defined as instance methods are deprecated.
  Instance attributes set in the 'base_url' fixture will NOT be visible to test methods,
  as each test gets a new instance while the fixture runs only once per class.
  Use a @classmethod decorator below @pytest.fixture and set attributes on cls instead.
  See https://docs.pytest.org/en/stable/deprecations.html#class-scoped-fixture-as-instance-method
    fixturefunc = resolve_fixture_function(fixturedef, request)

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
- generated json file: /home/twillis/.tomfactory/workspaces/296/scenario-report.json -
1732 passed, 67 skipped, 5 deselected, 2 warnings in 489.46s (0:08:09)
```

## Time and cost

| Step | Attempt | Model | Outcome | Minutes | Cost |
|------|---------|-------|---------|---------|------|
| dialogue_analyst | 1 | standard | passed | 0.4 | $0.23 |
| dialogue_planner | 1 | standard | passed | 4.1 | $1.57 |
| dialogue_architect | 1 | standard | passed | 1.3 | $0.54 |
| dialogue_check | 1 | standard | passed | 2.2 | $0.85 |
| dialogue_analyst | 2 | standard | passed | 0.1 | $0.10 |
| dialogue_planner | 2 | standard | passed | 1.9 | $0.64 |
| dialogue_architect | 2 | standard | passed | 0.4 | $0.24 |
| dialogue_check | 2 | standard | passed | 1.1 | $0.54 |
| recheck_plan | 1 | standard | passed | 0.2 | $0.18 |
| baseline | 1 | - | passed | 8.2 | $0.00 |
| write_tests | 1 | standard | passed | 2.0 | $0.92 |
| red | 1 | - | passed | 0.5 | $0.00 |
| build | 1 | standard | passed | 0.4 | $0.30 |
| test | 1 | - | passed | 0.5 | $0.00 |
| write_tests | 2 | standard | passed | 0.3 | $0.20 |
| red | 2 | - | passed | 0.5 | $0.00 |
| build | 2 | standard | passed | 0.1 | $0.15 |
| test | 2 | - | passed | 8.2 | $0.00 |
| propose_breaks | 1 | standard | passed | 0.3 | $0.28 |
| try_breaks | 1 | - | passed | 0.0 | $0.00 |
| check_survivors | 1 | - | passed | 0.0 | $0.00 |
| check_scenario_breaks | 1 | - | passed | 0.0 | $0.00 |
| architecture_review | 1 | standard | passed | 0.9 | $0.55 |
| document | 1 | light | passed | 0.3 | $0.01 |
| converge | 1 | standard | passed | 0.6 | $0.50 |
| retro | 1 | light | passed | 1.4 | $0.02 |
| finish | 1 | - | passed | 0.0 | $0.00 |

Total: 36.1 minutes of steps, $7.81.
Waiting for the operator, and between steps: 40.3 minutes.
The dialogue's speakers: $4.71 in all, the sum of their rows above.

## Commits on the run's branch

- `257a2da Plan: Guard scenarios at red: red settles on the run's own tests when…`
- `ff6423d Tests for scenario 1/2: A scenario whose new tests are all guards…`
- `955c723 Build for scenario 1/2: A scenario whose new tests are all guards…`
- `f2439fc Tests for scenario 2/2: A passing test not named as a guard is sent…`
- `fadcc98 Backlog: A sound, small change: the hand-built `_run_alone` keeps one…`
- `bac38ed Docs: Red now settles on the run's own test files when they run alone…`
- `f66f25a Retro: Red now settles on the run's own focused tests when none fails…`
