# Run 299: accepted

*A change run, started 2026-12-26 02:02 UTC, took 125m 26s, an estimated $12.19 of agent time.*

## The request

A tidy run beside a signed-off feature that no run has built yet can never pass: scenarios_pass holds it to every operator scenario, and a tidy binds no new scenario. Run 295 stalled on this ($10 of replanning), and the feature had to be taken off main until the tidy merged.

Build what is signed off in features/tidying-beside-an-unbuilt-feature.feature (change record: specs/001-near-loop-factory/changes/2026-12-26-tidying-beside-an-unbuilt-feature.md): a tidy is held to the operator's scenarios that ran before it, its record names those it left for the run that builds them, and a tidy that breaks a scenario that ran before it is still sent back.

Change runs are out of scope. The check is hand-built (factory/checks.py), so the orchestrator writes that part from the plan before approval; the run writes the glue and tests. The architect also records in the backlog that the @wip tag cannot be used as the manual describes: a run may not edit a hand-built feature to take the tag off, and the sign-off covers the file's exact bytes.

## The dialogue

### Round 1

The analyst:

- nothing to raise

The planner (aligned: yes; how much dialogue this needs: None: the change record and the operator's sign-off of features/tidying-beside-an-unbuilt-feature.feature settle what is built, and the backlog's suggestion settles where, so the plan is proposed at once.):

- nothing to raise

The architect:

- Blocking: S7 (a plan that derives a behaviour MUST name where it can be overridden): factory/checks.py's scenarios_pass decides a tidy's scenarios by testing run.run_kind against workflows.TIDIES, so no workflow can choose that rule without editing hand-built checks.py, and checks starts importing workflows. Register a second check (e.g. scenarios_pass_since_baseline) that shares _judged, and have workflows._tidy (factory/workflows.py:277) name it in its replaced test step's checks. The workflow is then the named override point, and a change workflow's override is excused only by naming that check outright. This also drops TIDIES, _a_tidy and the import.
- A note for the planner: factory/checks.py: give _scenarios_before a plain `list | None` return value instead of a `missing=` parameter that changes what it returns; its two existing callers write `or ()`.
- A note for the planner: The check's 'left' list (wanted minus the baseline's scenarios) and records.scenarios_left (the baseline's stored to_build) are one fact computed twice from one baseline. Say why they cannot differ for a tidy, or have one derive from the other, since backlog line 394 already marks to_build as a coupled stored format.
- A note for the planner: factory/run_record.py would be a second place that knows tidies by run_kind. Consider keying the 'left' section on the workflow building no scenario, which is the test records._scenario_greens already makes, so 'builds once' has one home.
- A note for the planner: The rewritten @wip backlog entry should also name the comments at factory/checks.py:682 and :723, which describe the same 'take the tag off' mechanism as the manual and the README.

The plan check:

- Blocking: The new glue file tests/test_tidying_beside_an_unbuilt_feature.py binds both scenarios at once with `scenarios(...)`, but this run is built one scenario at a time. The factory's .factory.toml sets `cycle = "sprint"`, and SPRINT_STEPS' `test` step has `next_scenario` (FR-205), so the baseline keeps both new scenarios in `to_build`. At turn 1's red step, `checks.scenarios_bound` finds scenario 2 in `ctx.later` and already bound, and refuses with 'these scenarios are bound before their turn' (factory/checks.py:693-696). Every retry would be refused the same way. Fix: bind each scenario with `@scenario(FEATURE, "<title>")`, as tests/test_guard_scenarios_at_red.py and the factory's other multi-scenario glue do. Turn 1 holds scenario 1's binding and steps, the FR-207 unit table, the record table and both scenario_requirements rows. Turn 2 adds scenario 2's binding and its steps only, as a guard named in `already_true`.
- A note for the planner: Verified by reading factory/workflows.py:6-9 and factory/run_record.py:11: `workflows` imports only `dataclasses` and `engine`, and checks.py already imports run_record, which imports factory.workflows, so the new `workflows` import in checks.py adds no cycle.
- A note for the planner: Verified from the existing assertion at tests/test_building_one_scenario_at_a_time.py:143: the scratch tidy codebase's pytest-bdd run writes a readable report even with no Gherkin glue. The note says '(not run)', not 'wrote no scenario report'. So the baseline keeps `scenarios=[]`, and `[]` is not None, so the edited `_tidy` passes `scenarios_pass` as the plan expects.
- A note for the planner: Worked from their own setups, the expected values of all five unit-table rows and of new scenarios 1 and 2 match what the planned check returns. Scenario 1 fails before the build because `record_section` finds no 'Scenarios left' heading, since that is the builder's run_record change.
- A note for the planner: S7: the plan says why the tidy is recognised by `run.run_kind` but never says where that behaviour can be overridden. One sentence naming `workflows.TIDIES` as the place a new kind of tidy is added would satisfy the rule. A kind left out of it fails safe: it is held to every scenario.
- A note for the planner: `_scenarios_before` gets a default `()` and the annotation `list | None`, and the tidy branch passes `missing=None`. Calling it `ran_before(ctx)`, returning None, and having the two existing callers write `or ()` would read more plainly than a sentinel parameter.
- A note for the planner: When the baseline ran no scenario, the pass note reads 'each of the 0 scenarios that ran before the tidy passes; left for ...'. That is the case in the edited `_tidy` scenario, so consider wording that reads naturally at zero.
- A note for the planner: The two lists of scenarios left come from different sources. The check computes them from the scenarios wanted now minus the baseline's `scenarios`; the record reads the baseline's `to_build`. They agree only because a tidy cannot edit hand-built feature files. One sentence in the plan saying so, or a shared source, would stop a reader from wondering.
- A note for the planner: The new record section lives inside `render`'s `if ended:` block, so it shows only in the finished record. The record table's rows must end the run (`records.end`) and create it with `run_kind="tidy-code"` (`records.new_run` takes `run_kind`), as `test_the_records_failing_cell_says_how_red_failed_its_scenario` does.
- A note for the planner: The comments at factory/checks.py:681-682 and on `TAG_LATER` (line 723) also say a run takes the @wip tag off. The architect's rewritten backlog entry could name them beside docs/manual.md:976 and README.md:93, so whoever decides it sees every place.

### Round 2

The analyst:

- nothing to raise

The planner (aligned: yes; how much dialogue this needs: None beyond this round: the operator's sign-off of features/tidying-beside-an-unbuilt-feature.feature and its change record settle what is built, and the two blocking points from round 1 each named their fix, which this plan takes.):

- Declined, with its reason: Plan check note (name workflows.TIDIES as the override point): superseded by the architect's blocking point, taken, which drops TIDIES; the override point is now a step's checks in factory/workflows.py, named in the plan.
- Declined, with its reason: Architect note (key the record on the workflow building no scenario, as _scenario_greens does): taken in a stronger form instead, since the record now reads what the tidy's check kept and knows neither run_kind nor the workflow.

The architect:

- A note for the planner: factory/checks.py `scenarios_pass_since_baseline`: write `left = _bound_scenarios(ctx)` and `held = [name for name in wanted if name not in left]`, instead of a new comprehension over `ran_before`; `_bound_scenarios` already names 'the operator's scenarios the baseline did not run' (S9: one home), and the None case has returned before it is reached.
- A note for the planner: factory/records.py `scenarios_left` is a third place that works out 'the run's latest passing test', and `left` is a second key that checks write and records read, so after the build the architect will add both to the existing backlog entry at docs/backlog.md:394 rather than open a new one; the plan needs no new step for this, only no competing entry from another step.

The plan check:

- Blocking: Turn 2's scenario 2 ('A tidy that breaks a scenario which ran before it is still sent back') cannot pass, before or after the build. A step's checks run in order and stop at the first that fails (factory/driver.py:441, `_own_checks`). The tidy's `test` checks run `tests_pass` before `scenarios_pass_since_baseline`. A tidy that writes `VALUE = 2` makes tests/test_one.py fail, so `tests_pass` refuses first and the scenarios check is never run or recorded. `check_said(..., "scenarios_pass_since_baseline", 0)` then raises StopIteration (tests/drivers/runs.py:466) on every try. `tests_pass` itself names no scenario for a tidy: it names only `ctx.built`, which is () when the run builds no scenario (driver.py:358), so its note is just 'the tests fail'. So the operator's 'Then the tidy is sent back naming that scenario' is met neither today nor after this plan. Reordering the checks does not work, because the scenarios check would read the baseline's old report. Fix: in the orchestrator's hand-built part, have `tests_pass`'s failure note (factory/checks.py:1076) also name the scenarios the baseline ran that no longer pass: `broken = _scenarios_not_passing(ctx, [*(_scenarios_before(ctx) or ()), *ctx.built])`. Reword its message to 'this build broke scenarios that passed before it'. Scenario 2's Then reads `check_said(home, run.id, "test", "tests_pass", 0)`: not passed, and its note holds `features/one.feature: One is one (did not pass)`. It remains a guard named in `already_true`. Change runs pass and fail exactly as before; only their failure note names more. FR-207's text should say which check sends a broken tidy back.
- A note for the planner: Verified by reading factory/driver.py:111 and :385: each check's result is stored with `asdict`, so the new `CheckResult.left` field reaches the step's checks, where `records.scenarios_left` reads it.
- A note for the planner: Verified by reading factory/checks.py:814-818 and :942: `_scenarios_before` looks up `_latest_step` as a module global, so the check table's monkeypatch of `checks._latest_step` takes effect, even though the context has `run=None`.
- A note for the planner: Worked from their setups: all six check-table rows (pass or fail, note holds and lacks, `left`) and all three record-table rows give the values the plan states. `left` is also kept on a failing result, which the 'one that ran before broken' row's [C] correctly expects.
- A note for the planner: Worked from its setup: in scenario 1 the baseline runs 'One is one' and keeps both pair scenarios in `to_build`, the new check passes holding one and leaving two, and the run ends accepted, with `_left` inside `if ended:` listing both pair scenarios.
- A note for the planner: Once `tests_pass` runs first, `scenarios_pass_since_baseline` can refuse in a real run only where the tests pass but a scenario the baseline ran is not run or is skipped (for example, a tidy-tests run that deletes its glue). A sentence in its docstring saying so would stop a reader expecting it to catch the ordinary broken tidy.

The factory:

- Asked (Q879): The agents have raised blocking points for 2 rounds without settling them among themselves:
- the plan check: Turn 2's scenario 2 ('A tidy that breaks a scenario which ran before it is still sent back') cannot pass, before or after the build. A step's checks run in order and stop at the first that fails (factory/driver.py:441, `_own_checks`). The tidy's `test` checks run `tests_pass` before `scenarios_pass_since_baseline`. A tidy that writes `VALUE = 2` makes tests/test_one.py fail, so `tests_pass` refuses first and the scenarios check is never run or recorded. `check_said(..., "scenarios_pass_since_baseline", 0)` then raises StopIteration (tests/drivers/runs.py:466) on every try. `tests_pass` itself names no scenario for a tidy: it names only `ctx.built`, which is () when the run builds no scenario (driver.py:358), so its note is just 'the tests fail'. So the operator's 'Then the tidy is sent back naming that scenario' is met neither today nor after this plan. Reordering the checks does not work, because the scenarios check would read the baseline's old report. Fix: in the orchestrator's hand-built part, have `tests_pass`'s failure note (factory/checks.py:1076) also name the scenarios the baseline ran that no longer pass: `broken = _scenarios_not_passing(ctx, [*(_scenarios_before(ctx) or ()), *ctx.built])`. Reword its message to 'this build broke scenarios that passed before it'. Scenario 2's Then reads `check_said(home, run.id, "test", "tests_pass", 0)`: not passed, and its note holds `features/one.feature: One is one (did not pass)`. It remains a guard named in `already_true`. Change runs pass and fail exactly as before; only their failure note names more. FR-207's text should say which check sends a broken tidy back.
What should they do?
  Answered by the operator: a) apply the plan check's fix in the hand-built tests_pass: its failure note also names the scenarios the baseline ran that no longer pass, with the refinement that those baseline scenarios are named only when the whole suite ran (no focused argv). While a change run is still building one scenario at a time only the focused tests run, so the report lacks the other scenarios and would list every one as 'not run'; ctx.built is named as today in both cases. Scenario 2's Then reads tests_pass's note. FR-207 says tests_pass is the check that sends a broken tidy back.

### Round 3

The analyst:

- nothing to raise

The planner (aligned: yes; how much dialogue this needs: None beyond this round: the operator's sign-off and change record settle what is built, and the operator's answer to Q879 settled the one blocking point the agents could not, which this plan applies whole.):

- nothing to raise

The architect:

- A note for the planner: factory/checks.py: after the build, the architect will add one line to the existing stored-formats entry at docs/backlog.md:394: `tests_pass` and `scenarios_pass_since_baseline` now both read the baseline's kept `scenarios`. If that key changes, both change with it. The plan needs no step for this (S9: one home; layers that absorb change).

The plan check:

- A note for the planner: Verified by reading factory/records.py:371-380 and factory/driver.py:358-359: a tidy's `test` step gets `building=None`, because `_scenario_greens` returns None for a workflow that builds no scenario. So `ctx.later` is (), `argv` is None, and the edited `tests_pass` names the baseline's scenarios in scenario 2, as the Q879 refinement means it to.
- A note for the planner: Verified by reading factory/checks.py:601-618: `judge` runs after `_tests_judged` has deleted the old scenario report and run the tests. `_scenarios_not_passing` inside it therefore reads the tidy's own fresh report, not the baseline's, and scenario 2's 'features/one.feature: One is one (did not pass)' comes from the run that broke it.
- A note for the planner: Verified by reading factory/checks.py:942-946: with `run=None`, the real `_latest_step` returns None. So in the widened `tests_pass` table, the four existing rows (before=None) get `ran_before = []` and keep their current results. The existing 'an earlier one broken' row still finds `A (did not pass)` under the reworded message.
- A note for the planner: Worked from their setups: the row 'a tidy's earlier scenario broken' gives a note naming `A (did not pass)` and not `B (`; under today's code its note would be just 'the tests fail'. The row 'focused names only those built' gives `B (did not pass)` and no `A (`; without the refinement it would also say `A (not run)`. Both rows therefore fail if the rule they name is removed.
- A note for the planner: Verified by reading factory/checks.py:667: `to_build` holds only operator scenarios the baseline did not run, and `ctx.built` is a prefix of it. So the plan's claim that `ran_before` and `ctx.built` never overlap holds, and no scenario is named twice.
- A note for the planner: Searched the package: the phrase 'broke scenarios built before it' is used only at factory/checks.py:1077, which the plan rewords. No test pins the old wording.
- A note for the planner: Scenario 2's Then shows the tidy's test failing with the scenario named. To show 'sent back' literally, it could also assert that the run's next step is the tidy again (the test step's `on_fail=Rework`), if `attempts=1` lets the cycle record that step.

The planner proposed plan version 1; it was agreed with notes taken into the next version.

Re-checked against the codebase at d14256c358, which had moved: accept; found: nothing.

## The approved plan (version 2)

#### A tidy is held to the scenarios that ran before it (FR-207)

Source of truth: `features/tidying-beside-an-unbuilt-feature.feature`, signed off by the operator on 2026-12-25 ("Yes"), and its change record `specs/001-near-loop-factory/changes/2026-12-26-tidying-beside-an-unbuilt-feature.md`. Change runs are out of scope: they are still held to every scenario by `scenarios_pass` (FR-192, FR-205). The only change they see is that `tests_pass`'s failure note can name more scenarios.

**Ruling applied:** the operator's answer to Q879 in this run's dialogue, round 2. It says to apply the plan check's fix in the hand-built `tests_pass`, with one refinement. On failure, its note also names the scenarios the baseline ran that no longer pass, but only where the whole suite ran (no focused argv). `ctx.built` is named as today in both cases. Scenario 2's Then reads `tests_pass`'s note, and FR-207 says that `tests_pass` sends a broken tidy back.

**Depends on, presumed working:**
- the baseline keeps `scenarios` (those its report ran) on its check (FR-192);
- `checks._scenarios_wanted`, `_scenarios_not_passing`, `_bound_scenarios`, `_latest_step` and `_focused_argv`;
- the `cycle` fixture, `tests/drivers/runs.py` and `tests/drivers/breaks.py`;
- red accepts a scenario's turn whose new tests are all guards named in `already_true` (features/guard-scenarios-at-red).

**Where it can be overridden (S7).**
- Which rule holds a `test` step is chosen by the step's `checks` in `factory/workflows.py`: `scenarios_pass` (every scenario) or `scenarios_pass_since_baseline` (those the baseline ran).
- `_tidy` names the second, and the change workflows name the first.
- A project's `[steps.<name>]` cannot set `checks` (`workflows.OVERRIDABLE`), so no project can drop either check by leaving it out.
- A workflow that names the new check on a change's `test` step excuses scenarios only because it names that check outright.
- `tests_pass` names broken scenarios for every workflow. That note is not an override point: it only adds what it names.

##### 1. Hand-built: the orchestrator commits this to main before approval, in one commit

Run the whole suite before committing; main must be green. Without the glue edit at the end of this section, the existing tidy glue fails on main and the run's baseline refuses.

###### `factory/engine.py`: `CheckResult`, after `to_build`

```python
    left: list | None = None        # a tidy's scenarios check: the operator's scenarios its baseline did not run, left
                                    # for the run that builds them, in the order their files give them (FR-207)
```

###### `factory/checks.py`

`_scenarios_before` returns None where the baseline kept no list:

```python
def _scenarios_before(ctx) -> list | None:
    """The operator's scenarios the run's baseline report already ran, as `baseline` kept them; None where it kept
    none."""
    step = _latest_step(ctx, KNOWN_TESTS_FROM)
    return next((check["scenarios"] for check in (step.checks if step else None) or []
                 if check.get("scenarios") is not None), None)
```

Its existing callers write `or ()`:
- `scenarios_bound`: `set(_scenarios_before(ctx) or ())`
- `_bound_scenarios`: `set(_scenarios_before(ctx) or ())`

`scenarios_pass` keeps its behaviour and its notes word for word, and shares `_judged` with the new check:

```python
@register("scenarios_pass")
def scenarios_pass(ctx) -> CheckResult:
    """(docstring as today)"""
    wanted, unread = _scenarios_wanted(ctx)
    if unread:
        return unread
    if ctx.later:       # a focused green names only the scenarios built so far (FR-205)
        built_so_far = [name for name in _bound_scenarios(ctx) if name not in ctx.later]
        return _judged(ctx, built_so_far, f"each of the {len(built_so_far)} scenarios built so far passes")
    return _judged(ctx, wanted, f"each of the operator's {len(wanted)} scenarios passes")


@register("scenarios_pass_since_baseline")
def scenarios_pass_since_baseline(ctx) -> CheckResult:
    """`scenarios_pass` for a step that binds no scenario: a tidy's `test`, whose workflow names this check in its
    place (FR-207). Each of the operator's scenarios the baseline's report ran must still pass; the rest are left,
    named, for the run that builds them. Where the baseline kept no list of those it ran, every scenario is held, as
    `scenarios_pass` holds them. A tidy that breaks a scenario is sent back first by `tests_pass`, which runs before
    this check and names it; in a real run this check refuses only where the tests pass but a scenario that ran
    before is no longer run or is skipped (a tidy that deletes glue, say)."""
    wanted, unread = _scenarios_wanted(ctx)
    if unread:
        return unread
    if _scenarios_before(ctx) is None:          # no list to go by: held to every scenario
        return _judged(ctx, wanted, f"each of the operator's {len(wanted)} scenarios passes")
    left = _bound_scenarios(ctx)                # those the baseline did not run (FR-194)
    held = [name for name in wanted if name not in left]
    if held:
        passing = f"each of the {len(held)} scenarios that ran before passes"
    else:
        passing = "no scenario of the operator's ran before, so none is held"
    if left:
        passing += "; left for the run that builds them: " + "; ".join(left)
    return replace(_judged(ctx, held, passing), left=left or None)


def _judged(ctx, names, passing) -> CheckResult:
    """`names` all pass, saying `passing`; or each that does not, named (FR-192)."""
    wrong = _scenarios_not_passing(ctx, names)
    if wrong:
        return CheckResult(False, "these scenarios of the operator's do not pass: " + "; ".join(wrong[:FAILING_KEPT]))
    return CheckResult(True, passing)
```

`tests_pass` (the operator, Q879). `argv` moves above `judge`:

```python
@register("tests_pass")
def tests_pass(ctx) -> CheckResult:
    """(docstring as today, its last sentence becoming:) A pass keeps the tests it named, for red to read (FR-176); a
    failure names each scenario that passed before this build which the scenario report shows not passing or does
    not show at all: those built before this one and, where the whole suite ran, those the baseline ran, so a tidy
    that breaks one is sent back naming it (FR-207)."""
    argv = _focused_argv(ctx) if ctx.later else None
    # The focused tests leave the baseline's scenarios out of the report, which would call each "not run" (the
    # operator, Q879): they are named only where the whole suite ran.
    ran_before = [] if argv else (_scenarios_before(ctx) or [])

    def judge(code):
        if code == 0:
            return True, ""
        broken = _scenarios_not_passing(ctx, [*ran_before, *ctx.built])
        return False, "the tests fail" + ("; this build broke scenarios that passed before it: "
                                          + "; ".join(broken[:FAILING_KEPT]) if broken else "")

    judged = _tests_judged(ctx, judge, argv)
    if argv:        # part of the suite: its coverage is not the run's (FR-110)
        judged = replace(judged, measured=None)
    return _keeping_known(ctx, judged) if judged.passed else judged
```

- `ran_before` and `ctx.built` never overlap: `built` holds only scenarios the run bound, and those are ones the baseline did not run (FR-194).
- `replace` is already imported.
- The comments above `scenarios_bound` and on `TAG_LATER` are left as they are; the backlog entry in step 4 records them.

###### `factory/workflows.py`: `_tidy`

```python
def _tidy(step: Step, planning=(_plain["plan"],)) -> list[Step]:
    test = _plain["test"]
    # A tidy binds no scenario, so it is held to those its baseline ran (FR-207); its other checks are the change's.
    held_to_baseline = tuple("scenarios_pass_since_baseline" if name == "scenarios_pass" else name
                             for name in test.checks)
    return [*planning, replace(_plain["baseline"], on_pass=step.name), step,
            replace(test, on_pass="architecture_review", on_fail=Rework(step.name), next_scenario=None,
                    checks=held_to_baseline),
            replace(_plain["architecture_review"], on_pass="review"),
            replace(_plain["review"], routes={"reject": Rework(step.name)}),    # a rejection guides another try
            _plain["finish"]]
```

The tidy's checks are derived from the change's `test` step, so a check later added there also holds a tidy.

###### `tests/test_building_one_scenario_at_a_time.py`: the tidy glue ("A run with no scenarios to build is built as before")

- In `_tidy`, the entries become `[{"envelope": PLAN}, TIDIED, SOUND, REVIEW]`. The tidy now passes `test` and goes on to the architect and the review. `SOUND` and `REVIEW` are already imported.
- In `_as_before`, delete the two lines that read `check_said(..., "scenarios_pass", 0)` and assert it failed with both pair scenarios "(not run)". Keep the step-order assertion, which is what "built in one step, as before" says.
- The deleted lines pinned the behaviour the operator's sign-off reverses, and the new feature's first scenario pins its replacement. This is a requirement changing, not a test weakened to pass (S8).

**Where it differs from the backlog suggestion it carries out.**
- The suggestion said to change `scenarios_pass`. This plan leaves it as it is and adds a second check that the tidy workflow names (architect, round 1, S7). The rule is chosen where workflows are defined, not by testing `run_kind` inside a check.
- A tidy whose baseline kept no scenario list is held to every scenario. The suggestion did not name this case; without it, a missing report would excuse every scenario (S7, S9 "within reason").
- The suggestion did not say which check sends a broken tidy back. `tests_pass` runs first and stops the step, so it is the one that names the broken scenario (the operator, Q879).

##### 2. The build (builder)

###### `factory/records.py`

Add, beside `scenario_turns`:

```python
def scenarios_left(gw, run_id) -> tuple:
    """The operator's scenarios the run's last passing test left for the run that builds them, as its scenarios check
    kept them (FR-207); () where it left none."""
    passing = [step for step in gw.query("steps", {"run_id": run_id, "name": GREEN_FROM}, order="-id") if step.passed]
    if not passing:
        return ()
    return tuple(next((check["left"] for check in passing[0].checks or [] if check.get("left")), ()))
```

The list is computed once, by the check. The record only shows what the check kept, so the two cannot differ, and no second place recognises a tidy.

###### `factory/run_record.py`

In `render`, inside `if ended:`, right after the `_scenarios(...)` line, add `lines += _left(records.scenarios_left(store, run.id))`.

`_left(names) -> list` returns `[]` when there are none. Otherwise it returns, in order:
- the heading `## Scenarios left for the run that builds them`;
- the sentence "A tidy binds no scenario: it was held to those that ran before it (FR-207). These had no test on its baseline, and wait for the run that builds them.";
- one bullet `- <file>: <title>` per scenario;
- a blank line.

###### `specs/001-near-loop-factory/spec.md`: add after FR-206

- **FR-207**: A tidy's (`tidy-code`, `tidy-tests`) `test` step MUST be held to the operator's scenarios its baseline's report ran, by `scenarios_pass_since_baseline`, which the tidy workflows name on the `test` step in place of `scenarios_pass` (FR-192). A scenario the baseline did not run is left for the run that builds it: the check's note names it, and so does the run's record under "Scenarios left for the run that builds them". A tidy that breaks a scenario the baseline ran MUST still be sent back naming it. `tests_pass` does this: where the whole suite ran, its failure note names each scenario the baseline ran that no longer passes. A scenario the baseline ran that the tests no longer run sends the tidy back through `scenarios_pass_since_baseline`. A tidy whose baseline kept no scenario list is held to every scenario. Change runs are held as before; only `tests_pass`'s failure note names more. The rule is hand-built (`checks.py`, `workflows.py`, `engine.py`). *(Added 2026-12-26: the operator, 2026-12-25, chose "let tidies run beside unbuilt features" and signed off the scenarios with "Yes"; the change record, specs/001-near-loop-factory/changes/2026-12-26-tidying-beside-an-unbuilt-feature.md; which check sends a broken tidy back, the operator's answer to Q879.)*

##### 3. Tests (test writer), each naming FR-207, one scenario at a time

The codebase builds one scenario at a time (`cycle = "sprint"`, FR-205), so the baseline keeps both new scenarios in `to_build`.

###### Turn 1: "A tidy beside a signed-off feature not yet built is accepted"

**`tests/scenario_requirements.py`:** add both rows under `# tidying-beside-an-unbuilt-feature.feature`:
- "A tidy beside a signed-off feature not yet built is accepted": `("FR-207",)`
- "A tidy that breaks a scenario which ran before it is still sent back": `("FR-207", "FR-192")`

**New glue: `tests/test_tidying_beside_an_unbuilt_feature.py`.** It binds scenario 1 alone, with `@scenario("tidying-beside-an-unbuilt-feature.feature", "A tidy beside a signed-off feature not yet built is accepted")`, as `tests/test_guard_scenarios_at_red.py` does. It does not use `scenarios(...)`, which would bind scenario 2 before its turn and be refused by `scenarios_bound`. It reaches the factory only through `tests.drivers` (FR-206).

The scratch codebase, shared by both scenarios:
- Settings: `settings_file(**SCENARIOS, test_command="python -m pytest -q -p no:cacheprovider" + BDD)`.
- `.gitignore`: `REPORTS_IGNORED`.
- `ok.py`: `VALUE = 1`.
- `features/one.feature`: `Feature: One` / `Scenario: One is one` / `Then one is one`.
- `tests/test_one.py`: glue that binds it with `@scenario('../features/one.feature', 'One is one')` and whose Then asserts `ok.VALUE == 1`.
- All of it passed through `signed_off(...)` over the features.

Run it with `cycle(entries, files=..., run_kind="tidy-code", attempts=1)`.

Scenario 1 (new behaviour):
- Given: the codebase also holds the signed-off, unbound `features/pair.feature` ("First of two", "Second of two").
- When: the entries are `{"envelope": PLAN}`, a tidy that rewrites `ok.py` with a comment added and `VALUE = 1` kept, `SOUND` and `REVIEW`.
- Then: `run_ended(...).outcome == "accepted"`.
- And: `record_section(target, home, run.id, "## Scenarios left for the run that builds them")` names `features/pair.feature: First of two` and `features/pair.feature: Second of two`.

**`tests/test_building_scenarios.py`: one parametrised unit test of `scenarios_pass_since_baseline`, beside `scenarios_pass`.**

Use the existing `FEATURE` (A, B, C) and `report(ran)` helpers, built as in `test_red_and_test_excuse_the_scenarios_to_come_and_name_those_broken_before`, with `later=()`. Monkeypatch `checks._latest_step` to return `SimpleNamespace(checks=[{"scenarios": before}])`, or `None` where the baseline kept none.

| id | check | baseline ran | report now | passes | note holds | note lacks | `left` | marking |
|---|---|---|---|---|---|---|---|---|
| left for their run | since_baseline | [A] | {A: pass} | yes | `left for the run that builds them: B; C` | `not run` | [B, C] | guard |
| none ran before | since_baseline | [] | {} | yes | `no scenario of the operator's ran before` | `0 scenarios` | [A, B, C] | guard |
| one that ran before broken | since_baseline | [A, B] | {A: pass, B: fail} | no | `B (did not pass)` | `C (` | [C] | guard |
| one that ran before no longer run | since_baseline | [A] | {} | no | `A (not run)` | `B (` | [B, C] | guard |
| baseline kept none | since_baseline | (none) | {A: pass} | no | `B (not run)` | | None | guard |
| a change is unchanged | scenarios_pass | [A] | {A: pass} | no | `B (not run)` | | None | guard |

- The first five rows cover each pass, refusal and edge case the new check makes. The last pins that `scenarios_pass`, which change runs use, still excuses nothing.
- All rows are guards by design, since the orchestrator's `checks.py` is on main before the build. The test writer names them in `already_true`.

**`tests/test_building_scenarios.py`: widen the existing `test_red_and_test_excuse_the_scenarios_to_come_and_name_those_broken_before` (the operator, Q879).**

- Add the marker `@pytest.mark.fr("FR-207")` and two parameters:
  - `before`: the baseline's kept `scenarios`, or None. Where it is not None, monkeypatch `checks._latest_step` to return `SimpleNamespace(checks=[{"scenarios": before}])`.
  - `focused`: where true, monkeypatch `checks._focused_argv` to `lambda ctx: ["pytest"]`.
- The four existing rows take `before=None, focused=False` and are otherwise unchanged.
- Add two rows, both guards (the hand-built `tests_pass` is on main before the build):

| id | check | ran | built | later | before | focused | passed | said | unsaid |
|---|---|---|---|---|---|---|---|---|---|
| a tidy's earlier scenario broken | tests_pass | {A: False} | () | () | [A] | no | False | `A (did not pass)` | `B (` |
| focused names only those built | tests_pass | {B: False} | (B,) | (C,) | [A] | yes | False | `B (did not pass)` | `A (` |

The first row is the whole-suite tidy case. The second is the refinement: a focused run does not call the baseline's scenarios "not run".

**`tests/test_building_scenarios.py`: one parametrised unit test of the record section.**

Give `walked` a `greens=()` parameter beside `reds`: the checks kept on each `t` step in turn, and `[]` past the end. Then render as `test_the_records_failing_cell_says_how_red_failed_its_scenario` does: `records.new_run`, `Workspace.create`, then `run_record.render(store, records.end(store, run.id, "accepted", "done"), checkout, TIDY_CODE)`, with `walked(..., "bt" or "bf", to_build=())`.

| id | steps | test's check kept | expected | marking |
|---|---|---|---|---|
| left named | b, passing t | `{"name": "scenarios_pass_since_baseline", "passed": True, "left": [B, C]}` | the section lists `- B` and `- C` | new |
| none left | b, passing t | `{"name": "scenarios_pass", "passed": True}` | no section | guard |
| only a failing test | b, failing t (`f`) | `{"name": "scenarios_pass_since_baseline", "passed": False, "left": [B]}` | no section | guard |

###### Turn 2: "A tidy that breaks a scenario which ran before it is still sent back" (a guard on existing behaviour)

Add to `tests/test_tidying_beside_an_unbuilt_feature.py` scenario 2's `@scenario(...)` binding and its steps only. Name it in `already_true`: the hand-built `tests_pass` is on main before the build.
- Given: the scratch codebase with only `one.feature`.
- When: the entries are `{"envelope": PLAN}` and a tidy that writes `ok.py` as `VALUE = 2`.
- Then: `check_said(home, run.id, "test", "tests_pass", 0)` has not passed, and its note holds `features/one.feature: One is one (did not pass)` (the operator, Q879).

##### 4. Architect (docs/backlog.md only)

Close this entry, moving it to the closed entries with run 299 named:

> "**Suggestion** — `factory/workflows.py:72` holds a tidy's `test` step to every signed-off scenario on main (`checks.scenarios_pass`), so a signed-off feature awaiting its build stops every tidy; hold a tidy to the scenarios its baseline ran (`checks._scenarios_before`), as the binding check does (hand-built: the orchestrator). (S7; layers that absorb change.)"

Rewrite in place the entry "**Tidy** — taking off a `@wip` tag changes the file's object id and needs a new sign-off. (The plan's tidy.)" so it says:
- The `@wip` tag cannot be used as the manual and README describe. A run may not edit a hand-built feature to take the tag off, and the sign-off covers the file's exact bytes, so taking it off needs a new sign-off.
- It names every place that describes taking the tag off: `docs/manual.md` ("The operator's scenarios: run, and passing"), `README.md` ("A scenario you write ahead of its run is tagged `@wip`"), and, in `factory/checks.py`, the comment above `scenarios_bound` and the one on `TAG_LATER`.
- The sentences, or the tag itself, are to be decided by hand.

Add `records.scenarios_left` and the `left` key to the existing entry on stored formats that checks write and records read (the one naming `to_build` as a coupled stored format), rather than opening a new entry (architect, round 2). No other step writes a competing entry.

##### 5. Documenter

- `docs/manual.md`, "The operator's scenarios: run, and passing": add one sentence. A tidy is held only to the scenarios that ran before it (`scenarios_pass_since_baseline`); a tidy that breaks one is sent back by `tests_pass`, naming it; and its record names those left for the run that builds them (FR-207). The `@wip` sentence is left as it is: the backlog entry above records it for the operator.
- `CHANGELOG.md`: the entry.

##### Left for the operator at merge

- `README.md`'s `@wip` sentence: recorded in the backlog, not changed by this run.

##### How the tests show it works

- The new glue runs a real tidy on a scratch codebase beside an unbuilt signed-off feature: it is accepted, and its record names what was left. It also runs a tidy that breaks a scenario that ran before it: the tidy is sent back by `tests_pass`, naming that scenario.
- The check table pins every case of the new check, and that `scenarios_pass` is unchanged.
- The widened table pins that `tests_pass` names a broken baseline scenario when the whole suite runs, and not when only the focused tests run.
- The record table pins when the section shows.

### Notes taken into the plan, when it was agreed

- Note 1, the architect: factory/checks.py: after the build, the architect will add one line to the existing stored-formats entry at docs/backlog.md:394: `tests_pass` and `scenarios_pass_since_baseline` now both read the baseline's kept `scenarios`. If that key changes, both change with it. The plan needs no step for this (S9: one home; layers that absorb change).
- Note 8, the plan check: Scenario 2's Then shows the tidy's test failing with the scenario named. To show 'sent back' literally, it could also assert that the run's next step is the tidy again (the test step's `on_fail=Rework`), if `attempts=1` lets the cycle record that step.

### The estimate

Two turns plus the usual steps: about 6 steps, a small change. The orchestrator writes about 50 lines of hand-built code before approval. The builder writes about 30 lines (records, run_record, spec). The test writer writes one new glue file and three table edits. About 40-60 minutes and $8-13, near run 296 ($7.81, 36 minutes) and well below runs 291-294.

Beside it, from the factory's own records, the last 5 runs of this kind on this codebase that were accepted:

- Run 296 (accepted, 2026-12-25): 36 minutes of steps, $7.81
- Run 294 (accepted, 2026-12-25): 129 minutes of steps, $25.88
- Run 293 (accepted, 2026-12-25): 61 minutes of steps, $18.69
- Run 291 (accepted, 2026-12-25): 76 minutes of steps, $19.97
- Run 289 (accepted, 2026-12-24): 85 minutes of steps, $30.97

### Notes raised on this plan, not taken into it

Notes never hold the dialogue open; the plan above is what is built. Take any into the plan by its number when you agree: factory agree --take <number>.

- Note 2, the plan check: Verified by reading factory/records.py:371-380 and factory/driver.py:358-359: a tidy's `test` step gets `building=None`, because `_scenario_greens` returns None for a workflow that builds no scenario. So `ctx.later` is (), `argv` is None, and the edited `tests_pass` names the baseline's scenarios in scenario 2, as the Q879 refinement means it to.
- Note 3, the plan check: Verified by reading factory/checks.py:601-618: `judge` runs after `_tests_judged` has deleted the old scenario report and run the tests. `_scenarios_not_passing` inside it therefore reads the tidy's own fresh report, not the baseline's, and scenario 2's 'features/one.feature: One is one (did not pass)' comes from the run that broke it.
- Note 4, the plan check: Verified by reading factory/checks.py:942-946: with `run=None`, the real `_latest_step` returns None. So in the widened `tests_pass` table, the four existing rows (before=None) get `ran_before = []` and keep their current results. The existing 'an earlier one broken' row still finds `A (did not pass)` under the reworded message.
- Note 5, the plan check: Worked from their setups: the row 'a tidy's earlier scenario broken' gives a note naming `A (did not pass)` and not `B (`; under today's code its note would be just 'the tests fail'. The row 'focused names only those built' gives `B (did not pass)` and no `A (`; without the refinement it would also say `A (not run)`. Both rows therefore fail if the rule they name is removed.
- Note 6, the plan check: Verified by reading factory/checks.py:667: `to_build` holds only operator scenarios the baseline did not run, and `ctx.built` is a prefix of it. So the plan's claim that `ran_before` and `ctx.built` never overlap holds, and no scenario is named twice.
- Note 7, the plan check: Searched the package: the phrase 'broke scenarios built before it' is used only at factory/checks.py:1077, which the plan rewords. No test pins the old wording.

## How it follows the ideals

- Well-defined layers: a workflow chooses its rule by naming a check, so checks.py does not learn run kinds, and the record only shows what the check kept.
- Readable code: the new check names its intermediate values (left, held, passing), and tests_pass names ran_before with a comment citing the operator's refinement.
- Python's paradigms: a registered function, dataclasses.replace and plain list comprehensions, as the module already does.
- Parametrised tests: the new check, the tests_pass note and the record section are each one table of cases; tests_pass's new cases are rows in its existing table, not a new test.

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
| dialogue_analyst | 3 | passed |
| dialogue_planner | 3 | passed |
| dialogue_architect | 3 | passed |
| dialogue_check | 3 | passed |
| recheck_plan | 1 | passed |
| baseline | 1 | passed |
| write_tests | 1 | passed |
| red | 1 | passed |
| build | 1 | passed |
| test | 1 | passed |
| write_tests | 2 | passed |
| red | 2 | passed |
| build | 2 | passed |
| test | 2 | check: tests_pass (failed: tests.test_bootstrap::test_the_tiny_run_drives_this_factory_to_an_accepted_run) |
| build | 3 | passed |
| test | 3 | passed |
| propose_breaks | 1 | passed |
| try_breaks | 1 | passed |
| check_survivors | 1 | passed |
| check_scenario_breaks | 1 | check: scenarios_caught_breaks (no break of the run's code made these scenarios of the operator's fail, so nothing shows their steps check what they say…) |
| strengthen_tests | 1 | passed |
| test | 4 | check: tests_pass (failed: tests.test_tidying_beside_an_unbuilt_feature::test_a_tidy_that_breaks_a_scenario_which_ran_before_it_is_still_sent_back) |
| build | 4 | check: verdict (test_a_tidy_that_breaks_a_scenario_which_ran_before_it_is_still_sent_back expects to find the tidy's prompts with `call["persona"] == "code_writer"`…) |
| mend_tests | 1 | passed |
| test | 5 | passed |
| propose_breaks | 2 | passed |
| try_breaks | 2 | passed |
| check_survivors | 2 | passed |
| check_scenario_breaks | 2 | passed |
| architecture_review | 1 | passed |
| document | 1 | passed |
| converge | 1 | passed |
| retro | 1 | passed |
| finish | 1 | passed |

**Outcome: accepted.** the tests pass and the review found the result matches the request, the plan and the ideals

## The scenarios, one at a time

| Scenario | Failing (red) | Passing (test) | Commit |
|----------|---------------|----------------|--------|
| features/tidying-beside-an-unbuilt-feature.feature: A tidy beside a signed-off feature not yet built is accepted | failed (2 failing) | passed | `87dc72cef7` |
| features/tidying-beside-an-unbuilt-feature.feature: A tidy that breaks a scenario which ran before it is still sent back | failed (0 failing) | passed | — |

## The review: accept

- The request is met: a tidy's test step is now held by scenarios_pass_since_baseline (hand-built, on main), the run's record lists the scenarios a passing tidy left, and a tidy that breaks a scenario that ran before it is sent back by tests_pass naming it, as the operator ruled in Q879, applied in full including the whole-suite-only refinement.
- Each Then step of features/tidying-beside-an-unbuilt-feature.feature checks what its sentence says: the outcome is accepted; the record's section names both pair.feature scenarios; and tests_pass failed naming 'features/one.feature: One is one (did not pass)', after which the tidy ran again and was told.
- The backlog suggestion is closed into docs/backlog-done.md with this run named, the @wip entry is rewritten to name the manual, the README and both checks.py comments, and the stored-formats entry now records the left key and that tests_pass and scenarios_pass_since_baseline both read the baseline's scenarios key, as Note 1 asked.
- At merge, as the plan says, the @wip sentences in docs/manual.md and README.md ('left out until that run takes the tag off') are yours to decide; this run made them no less true than they were.

## Sprint review

For the operator at merge: what to take into the next request.

### Unbuilt

- none

### Requirement changes proposed

- none

### Ideals reported broken

- none

### Implementation details

- Scenario 2's glue gives the tidy two tries (attempts=2, two tidy entries) and also checks that tidy_code runs again after test, that the run is not accepted, and that the second tidy's prompt names the broken scenario. This goes beyond the plan's minimum and is what Note 8 (taken into the plan) suggested.
- tests/test_building_scenarios.py pulls the shared setup into one helper, judged_by, used by both the widened tests_pass table and the new scenarios_pass_since_baseline table; the rows and what they check are the ones the plan listed.
- The architect added a new backlog suggestion, a prompts_to(fake, persona) helper in tests/drivers/runs.py, on a different subject from the plan's entries, so it does not compete with them.
- CHANGELOG.md reports the build's first-try smells, including 'one proved nothing', although the final breaks report shows 3 caught; the entry labels them as the first try's.

### Architect's warnings

- none

### Architect's suggestions

- docs/backlog.md stored-formats entry (widened, not new): records.scenarios_left now reads the checks' `left` key, tests_pass and scenarios_pass_since_baseline both read the baseline's `scenarios`, and 'the value of key K among a step's kept checks' is written five times across factory/checks.py and factory/records.py; give it one reader, kept(step, key), beside the store.
- tests/drivers/runs.py: add prompts_to(fake, persona) and use it where test_tidying_beside_an_unbuilt_feature.py, test_sprint_cycle.py, test_tuning.py and test_dialogue.py match `call["persona"].startswith("# ...")`, so renaming a persona file is one edit.
- docs/backlog.md @wip entry (rewritten in place, as the plan asked): the tag cannot be used as the manual describes, because a run may not edit a hand-built feature and the sign-off covers its exact bytes; the manual, README and checks.py sentences, or the tag itself, are to be decided by hand.

## What changed

A tidy is now held only to the operator's scenarios that ran before it, so a signed-off feature that no run has built yet no longer stalls every tidy (FR-207). The tidy's test step uses the new check `scenarios_pass_since_baseline`. Scenarios the baseline did not run are left, named, for the run that builds them, and the run's record shows them under "Scenarios left for the run that builds them" where a tidy left any. A tidy that breaks a scenario that ran before it is still sent back by `tests_pass`, which names it on a whole-suite run; a focused run does not call the baseline's scenarios "not run". Change runs are held as before. The checks, the tidy workflow and `CheckResult.left` were written by the orchestrator before approval. The `manual.md` scenarios section gained one sentence on this, and the CHANGELOG has the entry. To see it, run `pytest tests/test_tidying_beside_an_unbuilt_feature.py tests/test_building_scenarios.py`. The factory measured 1745 passed, 67 skipped, 5 deselected, 2 warnings after the build (test, attempt 5); 163 lines of tests added (budget 300) and 15 removed or rewritten, with no test file deleted. Smells recorded: spec.md:441 is 1287 characters, `run_record.py` `render` is at complexity 21 (limit 15), and one of three breaks proved nothing. The operator should know that the `@wip` description in `README.md` ("A scenario you write ahead of its run is tagged `@wip`") and in the manual's scenarios section cannot be carried out as written, because a run may not edit a hand-built feature to take the tag off. The architect's backlog records this, and the wording and the tag are for the operator to decide by hand, so `README.md` was not changed here.

## Smells

Measured by the factory and reported, never a reason a step went back: tidy them at merge or in a later tidy.

- build (attempt 1), lines_within_length: these added lines are longer than this codebase's 120, counting indentation: specs/001-near-loop-factory/spec.md:441 (1287)
- build (attempt 1), readable: cognitive complexity over this codebase's 15 in functions this step changed: factory/run_record.py:render (21)
- try_breaks (attempt 1), tests_caught_breaks: 3 breaks tried: 2 caught, 0 survived, 1 proved nothing. these breaks proved nothing: tests.test_tidying_beside_an_unbuilt_feature::test_a_tidy_that_breaks_a_scenario_which_ran_before_it_is_still_sent_back in factory/checks.py (factory/checks.py is not a file the run changed outside its tests)

## What the factory measured

- The tests after the build, as the factory ran them (test, attempt 5): passed. The test command's last line: `1745 passed, 67 skipped, 5 deselected, 2 warnings in 491.33s (0:08:11)`
- Lines of tests this run added: 163; the codebase's budget for one run: 300, so within it.
- Lines of tests this run removed or rewrote: 15; test files deleted: none. A test cut removes lines: none were cut only if this is 0.
- Smells found: build (attempt 1), lines_within_length: these added lines are longer than this codebase's 120, counting indentation: specs/001-near-loop-factory/spec.md:441 (1287); build (attempt 1), readable: cognitive complexity over this codebase's 15 in functions this step changed: factory/run_record.py:render (21); try_breaks (attempt 1), tests_caught_breaks: 3 breaks tried: 2 caught, 0 survived, 1 proved nothing. these breaks proved nothing: tests.test_tidying_beside_an_unbuilt_feature::test_a_tidy_that_breaks_a_scenario_which_ran_before_it_is_still_sent_back in factory/checks.py (factory/checks.py is not a file the run changed outside its tests)
- Coverage: not measured on this codebase.

## The tests before and after the build

### Before the build

```text
...........................................                              [100%]
- generated json file: /home/twillis/.tomfactory/workspaces/299/scenario-report.json -
43 passed in 3.18s
```

### After the build

```text
........................................................................ [  3%]
........................................................................ [  7%]
........................................................................ [ 11%]
........................................................................ [ 15%]
........................................................................ [ 19%]
........................................................................ [ 23%]
........................................................................ [ 27%]
........................................................................ [ 31%]
........................................................................ [ 35%]
........................................................................ [ 39%]
........................................................................ [ 43%]
........................................................................ [ 47%]
.........................................ssss........................... [ 51%]
.........sssssssssssssssssssssssssssssssssssssss........................ [ 55%]
................................ssssssssssssssssssssssss................ [ 59%]
........................................................................ [ 63%]
........................................................................ [ 67%]
........................................................................ [ 71%]
........................................................................ [ 75%]
........................................................................ [ 79%]
........................................................................ [ 83%]
........................................................................ [ 87%]
........................................................................ [ 91%]
........................................................................ [ 95%]
........................................................................ [ 99%]
............                                                             [100%]
=============================== warnings summary ===============================
tests/test_own_code.py::test_the_factorys_own_code_is_measured_and_reported_never_failed
  /home/twillis/.tomfactory/workspaces/299/tests/test_own_code.py:37: UserWarning: The factory's own code, reported, not judged: 7869 non-blank lines; 10 of its 700 functions have a cognitive complexity over 15, the highest: factory/engine.py:next_step (42), factory/workflows.py:overridden (42), factory/operations.py:stages (32), factory/cli.py:print_run (28), factory/run_record.py:render (21), factory/checks.py:_checks_something (19), factory/agent.py:run_agent (18), factory/checks.py:envelope_valid (18), factory/run_record.py:_written_by (17), factory/driver.py:validate (16)
    warnings.warn(f"The factory's own code, reported, not judged: {non_blank_lines()} non-blank lines; "

tests/workbench/test_a_runs_cost_at_a_glance.py::test_a_runs_total_cost_is_among_its_first_facts
  /home/twillis/.tomfactory/workspaces/299/.venv/lib/python3.14/site-packages/_pytest/fixtures.py:1392: PytestRemovedIn10Warning: Session-scoped fixtures defined as instance methods are deprecated.
  Instance attributes set in the 'base_url' fixture will NOT be visible to test methods,
  as each test gets a new instance while the fixture runs only once per class.
  Use a @classmethod decorator below @pytest.fixture and set attributes on cls instead.
  See https://docs.pytest.org/en/stable/deprecations.html#class-scoped-fixture-as-instance-method
    fixturefunc = resolve_fixture_function(fixturedef, request)

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
- generated json file: /home/twillis/.tomfactory/workspaces/299/scenario-report.json -
1745 passed, 67 skipped, 5 deselected, 2 warnings in 491.33s (0:08:11)
```

## Time and cost

| Step | Attempt | Model | Outcome | Minutes | Cost |
|------|---------|-------|---------|---------|------|
| dialogue_analyst | 1 | standard | passed | 0.4 | $0.26 |
| dialogue_planner | 1 | standard | passed | 3.6 | $1.25 |
| dialogue_architect | 1 | standard | passed | 1.0 | $0.41 |
| dialogue_check | 1 | standard | passed | 2.2 | $1.01 |
| dialogue_analyst | 2 | standard | passed | 0.1 | $0.09 |
| dialogue_planner | 2 | standard | passed | 2.8 | $0.98 |
| dialogue_architect | 2 | standard | passed | 0.8 | $0.39 |
| dialogue_check | 2 | standard | passed | 2.1 | $0.94 |
| dialogue_analyst | 3 | standard | passed | 0.1 | $0.11 |
| dialogue_planner | 3 | standard | passed | 1.8 | $0.59 |
| dialogue_architect | 3 | standard | passed | 0.3 | $0.24 |
| dialogue_check | 3 | standard | passed | 1.0 | $0.53 |
| recheck_plan | 1 | standard | passed | 0.5 | $0.34 |
| baseline | 1 | - | passed | 8.2 | $0.00 |
| write_tests | 1 | standard | passed | 2.7 | $1.14 |
| red | 1 | - | passed | 0.1 | $0.00 |
| build | 1 | standard | passed | 0.7 | $0.45 |
| test | 1 | - | passed | 0.1 | $0.00 |
| write_tests | 2 | standard | passed | 0.4 | $0.27 |
| red | 2 | - | passed | 0.1 | $0.00 |
| build | 2 | standard | passed | 0.1 | $0.19 |
| test | 2 | - | check | 8.2 | $0.00 |
| build | 3 | standard | passed | 0.4 | $0.29 |
| test | 3 | - | passed | 8.2 | $0.00 |
| propose_breaks | 1 | standard | passed | 0.4 | $0.24 |
| try_breaks | 1 | - | passed | 0.2 | $0.00 |
| check_survivors | 1 | - | passed | 0.0 | $0.00 |
| check_scenario_breaks | 1 | - | check | 0.0 | $0.00 |
| strengthen_tests | 1 | standard | passed | 0.9 | $0.46 |
| test | 4 | - | check | 8.2 | $0.00 |
| build | 4 | standard | check | 0.5 | $0.35 |
| mend_tests | 1 | standard | passed | 0.2 | $0.21 |
| test | 5 | - | passed | 8.2 | $0.00 |
| propose_breaks | 2 | standard | passed | 0.7 | $0.36 |
| try_breaks | 2 | - | passed | 0.3 | $0.00 |
| check_survivors | 2 | - | passed | 0.0 | $0.00 |
| check_scenario_breaks | 2 | - | passed | 0.0 | $0.00 |
| architecture_review | 1 | standard | passed | 0.8 | $0.60 |
| document | 1 | light | passed | 0.5 | $0.01 |
| converge | 1 | standard | passed | 0.5 | $0.45 |
| retro | 1 | light | passed | 1.2 | $0.02 |
| finish | 1 | - | passed | 0.0 | $0.00 |

Total: 68.6 minutes of steps, $12.19.
Waiting for the operator, and between steps: 56.8 minutes.
The dialogue's speakers: $6.81 in all, the sum of their rows above.

## Commits on the run's branch

- `3f7b3f4 Plan: A tidy is held to the scenarios that ran before it (FR-207)`
- `1e851c1 Tests for scenario 1/2: A tidy beside a signed-off feature not yet…`
- `87dc72c Build for scenario 1/2: A tidy beside a signed-off feature not yet…`
- `9508a95 Tests for scenario 2/2: A tidy that breaks a scenario which ran before…`
- `ab97904 Tests mended: The builder is right.…`
- `2b96547 Backlog: A well-placed change. The choice of rule lives in the…`
- `e59ad79 Docs: A tidy is now held only to the operator's scenarios that ran…`
- `80db827 Retro: The tidy beside an unbuilt feature converged and meets the…`
