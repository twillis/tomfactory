# Run 293

*A change run, started 2026-12-25 12:52 UTC.*

## The request

Building one scenario at a time: a run builds the scenarios it binds one at a time, each committed before the next. The second part of the scenario-workflow changes; the change record is specs/001-near-loop-factory/changes/2026-12-25-building-one-scenario-at-a-time.md, with the operator's words of 2026-12-23 and 2026-12-25. A behaviour change with its tests first.

Scenarios: signed off by the operator ("Yes", 2026-12-25, recorded beside the feature) and committed on main: features/building-one-scenario-at-a-time.feature. The run writes their glue, and maps each scenario to its requirement in tests/scenario_requirements.py; it never edits features/.

The problem: today a run writes every test, runs one red, builds everything, then runs green, so a wrong turn in one scenario is found only after the whole feature is built, mixed with the rest, and the operator cannot read the build scenario by scenario.

The operator's decisions: one plan per run, as now (planning is the costly, aligning part and is paid once); then the build goes scenario by scenario, in the order the feature file gives them, each failing before its build and passing after, each a commit of its own naming it; a failing scenario is tried again on its own, keeping the earlier commits; a build that breaks an earlier scenario is sent back naming it; the run's record shows each scenario's failing and passing results and its commit; a run binding no scenarios builds as before; the reviews still look at the whole run once, at its end.

To design with care: what happens to the plan's tests that are not scenario glue (unit and guard tests), how a step's retries and budget are counted per scenario, how the existing checks on red and green (FR-176, FR-192, FR-194) read a run built in slices, and a run whose request names more than one feature. The dialogue settles these with what the factory already does.

What happened before (run 292, rejected, 2026-12-25): Part A, the hand-built rules, is on main (merges ce46d32 and dd9d03c, notes 1, 2, 3, 7, 8 and 9 of that plan), so this run writes Part B only, as run 292's plan version 4 laid it out; run 292's record and code are on its branch factory/20261225-101011-one-scenario-at-a-time, for the dialogue to read. Its build, tests and first breaks (12 of 12 caught) were sound; FR-194 rejected it because the glue of "A run with no scenarios to build is built as before" ran its tidy on a codebase whose scenarios were all bound, so a break removing records.building's next_scenario rule survived. Bind that scenario on a codebase with one operator scenario not yet bound: today a tidy there fails its test step's scenarios_pass, naming that scenario, and with the rule removed it would be excused as a later scenario and pass, so the glue fails under the break. Also from its final review: give the choice of a run's workflow one home (run 292's inputs._workflow copied driver.workflow_of), and let the step's scenario be read once, by the driver, and handed to the inputs rather than read again (S9); each scenario's commit is asserted to be on the run's branch. And, settled by the orchestrator from the operator's "b" to Q785 (attempts counted afresh on new work): FR-109 is amended to say a step's grade and effort climb afresh, as its attempts do, when a route sends it new work, in every run.

Standing: the factory's own gates and guards are hand_built in .factory.toml (the workflows and the engine among them); a plan that needs one changed names exactly what, for the orchestrator to write by hand on a branch for the operator's review before approval. The architect does its usual backlog bookkeeping for the entry this run answers (docs/backlog.md, the operator's of 2026-12-23 on sign-off and one-scenario steps; its remaining half).

## The dialogue

### Round 1

The analyst:

- nothing to raise

The planner (aligned: yes; how much dialogue this needs: No dialogue: the operator's decisions (2026-12-23, 2026-12-25, recorded in the change record) and Part A's rules on main (merges ce46d32 and dd9d03c) settle every design point the ask lists, so the plan is proposed at once.):

- nothing to raise

The architect:

- Blocking: tests/test_building_one_scenario_at_a_time.py, scenario 5 ('A run with no scenarios to build is built as before'): with one unbound operator scenario, records.building without its next_scenario rule makes that scenario `now` with `later` empty, so scenarios_pass (checks.py:687 excuses only ctx.later) still fails naming it and the glue passes under the break, the same survivor that got run 292 rejected under FR-194. Give the scratch codebase two signed-off unbound scenarios, and assert that the first test step's scenarios_pass note names both. With the rule removed the second becomes `later` and goes unnamed. 'It fails' alone is not enough, because the first is still named '(not run)' by _scenarios_not_passing.
- A note for the planner: factory/run_record.py: render(store, run, checkout) has no steps, so records.scenario_turns would either drop the next_scenario rule (a tidy with unbound scenarios, scenario 5's own setup, would get a table it never built) or re-derive the steps. Have it take the steps from driver.workflow_of(run) and gate through the same function as records.building, so the rule has one home (S9, the operator's ideal of one obvious place).
- A note for the planner: factory/records.py: the plan's records.counted_from shares a name with driver.counted_from (driver.py:229, called in driver.run_step itself), which means something else (the checkout's head and files at the step's start). Name the new one by what it gives, e.g. records.counting_starts, so the driver doesn't read two counted_froms side by side (operator's ideal: readable top to bottom).
- A note for the planner: factory/carrier.py: _engine_inputs reads records.building a second time, after the step, to get scenarios_left, but the engine reads scenarios_left only on a passing step that has next_scenario, where it equals len(later) from the Building the driver already read before the step. Carry that value back from driver.run_step instead, or say in the plan why the second read is kept (S9, read once).
- A note for the planner: Backlog after the build, not this run: 'the latest passing test since the baseline' would be computed both in records.building/counted_from and in the hand-built checks._known_at_red (checks.py:919), and the baseline's stored 'to_build' key is written by checks and read by records. Both depend on the same stored format in two places until the driver hands red the known tests it already knows (priority 5, coupling to a stored format).

The plan check:

- Blocking: Scenario 5's glue ('A run with no scenarios to build is built as before', tests/test_building_one_scenario_at_a_time.py) still passes under the break it exists to catch, so FR-194 rejects the run again, as it rejected run 292. Here is the trace with ONE unbound operator scenario X and records.building's next_scenario rule removed. building returns to_build=(X,), built=(), now=X, later=(): with nothing built, X is `now`, not later. driver.context_for hands the checks later=(). checks.scenarios_pass (checks.py:687) sees later empty, judges every operator scenario and fails 'do not pass: X (not run)', the same as with the rule in place. tests_pass also runs the whole suite either way: a tidy has no test files of its own, so _focused_argv gives None. The tidy's test has next_scenario=None, so scenarios_left changes nothing, and tidy_code's prompt has no {{scenario}}. The ask's claim that X 'would be excused as a later scenario and pass' is wrong for one scenario, and the plan copied it. Fix: give the scratch codebase TWO signed-off operator scenarios that no test binds, X then Y in feature order. Assert that the first test step's scenarios_pass note names BOTH X and Y. With the rule removed, later=(Y,), so wanted = bound scenarios not in later = [X] and the note names X only: the glue fails under the break.
- A note for the planner: The plan's dependency list is right as stated; I read engine.next_step/scenario_steps, workflows' test/next_scenario, and checks' scenarios_bound/scenarios_pass/tests_pass/coverage_holds/_known_at_red on this checkout, and they match.
- A note for the planner: inputs._scenario's prompt text should tell the test writer to bind only this scenario with the runner's one-scenario binding (pytest-bdd's @scenario(feature, title), as Part A's _scenario docstring already assumes). With the usual scenarios('x.feature'), which this plan's own glue uses, every scenario in the file is bound on scenario 1's turn, and scenarios_bound refuses it as 'bound before their turn'. The refusal's remedy does lead out, so this costs a retry and does not get stuck.
- A note for the planner: Unverified: that pytest-bdd's cucumber report names a scenario bound by scenarios(...) whose steps are undefined. The early-binding refusal in the note above rests on it; the planned tests do not.
- A note for the planner: driver.run_step(..., steps=()) is a silent default (B6): a caller that leaves out steps quietly builds a scenario run in one pass, with nothing failing. Make steps a required keyword; the merge (driver.py:219) and the lead (carrier.py:279) can pass () or the run's steps explicitly.
- A note for the planner: driver.py:77 already has a function counted_from(store, run, step, checkout) that gives the head and dirty files. Adding records.counted_from, meaning when attempts count from, gives one name two meanings in the code the driver reads. Name the new one by what it gives, e.g. records.counting_starts.
- A note for the planner: Scenario 4 ('The run's record shows each scenario's steps') maps to FR-079. FR-079 covers the approved plan's record; each step and how it went is FR-080, which fits better.
- A note for the planner: Unverified: that a passing red step keeps a failing-test count the record can read ('Red is its passing red step's failing-test count'). Name the field run_record reads, or read it from red's tests_fail_first 'failing' list.
- A note for the planner: The new commit subject 'Scenario <i>/<n>: <title>' goes through run_record._message, which keeps subjects within SUBJECT_LENGTH=72. Scenario 1's glue asserts the subject names its scenario, so keep the scratch titles short or assert on the body's 'Scenario: <full name>' line.
- A note for the planner: Scenario 5 expects 'the steps are baseline, tidy_code, test', but a tidy run begins with plan, or with the dialogue on a sprint codebase. Say the glue compares the steps after approval.
- A note for the planner: inputs.py's module docstring says each input 'reads the run's records, its checkout or its codebase's settings'. After this change _scenario reads none of them; it is handed the scenario. Amend the docstring along with it.
- A note for the planner: Run record's step_message docstring (run_record.py:27) describes the subject as the agent's summary; once a scenario is given, the subject is 'Scenario i/n: title' and the summary moves to the body, so amend the docstring with it.

### Round 2

The analyst:

- nothing to raise

The planner (aligned: yes; how much dialogue this needs: No further dialogue: round 2 takes both blocking points (which named the same fix) and every note. The operator's decisions of 2026-12-23 and 2026-12-25 in the change record, and Part A on main, settle the rest.):

- nothing to raise

The architect:

- Blocking: factory/carrier.py: changing _engine_inputs(carried, run, step) to take `building` breaks its three existing callers in tests (tests/test_a_run_ends_saying_what_it_left.py:49, tests/test_converge_send_back.py:47, tests/test_trying_breaks_quickly.py:183), which the builder may not edit and which first run at the last scenario's whole-suite green, leaving only the capped mend_tests route: keep _engine_inputs's signature and pass `scenarios_left=len(building.later) if building else 0` as its own keyword from _step to engine.next_step (it is the value read before the step, not one read from the records after it, as _engine_inputs's docstring says it gives), or list those three call sites for the test writer.
- A note for the planner: factory/run_record.py: render already has a local `steps` (run_record.py:152, the run's step records), so a parameter named `steps` for the workflow's Step definitions shadows it or sits beside it; name the parameter `workflow` there and in records.building, counting_starts and scenario_turns, where `steps` otherwise means step rows (operator's ideal: readable top to bottom).
- A note for the planner: factory/inputs.py: _scenario's binding hint should say that pytest-bdd's @scenario path is relative to the test module (or bdd_features_base_dir), while the baseline's to_build names are relative to the codebase root (`features/x.feature`, where the glue uses `../features/...`), so the first binding does not cost a retry.

The plan check:

- Blocking: Existing tests break on a signature the builder may not fix: tests/test_a_run_ends_saying_what_it_left.py:49, tests/test_converge_send_back.py:47 and tests/test_trying_breaks_quickly.py:183 call carrier._engine_inputs(carried, run, step) with three arguments, and the plan makes building a required fourth, so all three raise TypeError once the build lands, and the builder may not touch tests/. Fix: the plan's test section lists these three call sites for the test writer to update, each passing None as building (they drive SPRINT_STEPS at converge, where None means no scenarios left).
- Blocking: Scenario 5's glue never reaches scenarios_pass on the codebase the plan describes: driver._own_checks stops at the first failing check (driver.py:430-439) and test's checks are tests_pass then scenarios_pass (workflows.py:70). A scratch codebase whose only operator scenarios are the two unbound ones has no tests, so pytest exits 5, tests_pass fails ('the tests fail'), and no scenarios_pass note is recorded. The glue then fails with the rule in place as well as without it. Fix: the scratch codebase has one plain passing test (e.g. tests/test_ok.py), the fake tidy_code leaves it passing, and the glue reads the first test step's recorded scenarios_pass check, asserting it failed and names both X and Y.
- Blocking: The record's Failing column applies the operator's decision ('the run's record shows each scenario's failing and passing results and its commit', the ask, 2026-12-25) only in part: the count is kept only where the codebase names a test_report (checks._failing returns None otherwise, checks.py:553-559, 591), so on such a codebase every row shows '—' though each red did fail. Fix: the Failing cell reads 'failed', adding '(<count> failing)' where tests_fail_first kept failing['count']; '—' only for a scenario red never reached.
- A note for the planner: Verified: pytest-bdd's cucumber plugin writes its report at session end even when nothing ran (.venv/.../pytest_bdd/cucumber_json.py:202-204, it writes '[]'), so the tidy's baseline keeps to_build on scenario 5's codebase.
- A note for the planner: Verified: scenario 5's two-scenario trace holds against checks.py:687-689 and 794-797: with the rule removed, later=(Y,) and the note names X alone.
- A note for the planner: Verified (round 1's unverified point): red's passing tests_fail_first keeps failing={'count','tests'} from _tests_judged (checks.py:571, 591), but only where test_report is set; see blocking point 3.
- A note for the planner: The record's 'passed (attempt <a>)' reads the step's attempt, which records.start_step numbers run-wide (records.py:312), so scenario 3's first green shows 'attempt 3'; count attempts within the turn, or leave the number out.
- A note for the planner: Scenario 4's scratch codebase must set test_report (JUnit), as tests/test_breaks.py:215's SCENARIOS settings do, or its red count cannot be asserted.
- A note for the planner: FR-205's draft says that while scenarios remain, test runs only the run's own test files; that holds only where the codebase names a red_command (checks.py:856-861, 1033), so add that clause.
- A note for the planner: carrier._engine_inputs' docstring ('What engine.next_step reads from the records') goes out of date once scenarios_left is handed in; amend it.
- A note for the planner: records.attempts_climbed's docstring ('since the operator last sent the work back') must mention the new `after` argument.
- A note for the planner: inputs._scenario's text names pytest-bdd's @scenario and scenarios(...) as the rule; the factory serves other Gherkin runners (checks.py:652-655), so give pytest-bdd as an example of the runner's one-scenario binding.

The factory:

- Asked (Q867): The agents have raised blocking points for 2 rounds without settling them among themselves:
- the architect: factory/carrier.py: changing _engine_inputs(carried, run, step) to take `building` breaks its three existing callers in tests (tests/test_a_run_ends_saying_what_it_left.py:49, tests/test_converge_send_back.py:47, tests/test_trying_breaks_quickly.py:183), which the builder may not edit and which first run at the last scenario's whole-suite green, leaving only the capped mend_tests route: keep _engine_inputs's signature and pass `scenarios_left=len(building.later) if building else 0` as its own keyword from _step to engine.next_step (it is the value read before the step, not one read from the records after it, as _engine_inputs's docstring says it gives), or list those three call sites for the test writer.
- the plan check: Existing tests break on a signature the builder may not fix: tests/test_a_run_ends_saying_what_it_left.py:49, tests/test_converge_send_back.py:47 and tests/test_trying_breaks_quickly.py:183 call carrier._engine_inputs(carried, run, step) with three arguments, and the plan makes building a required fourth, so all three raise TypeError once the build lands, and the builder may not touch tests/. Fix: the plan's test section lists these three call sites for the test writer to update, each passing None as building (they drive SPRINT_STEPS at converge, where None means no scenarios left).
- the plan check: Scenario 5's glue never reaches scenarios_pass on the codebase the plan describes: driver._own_checks stops at the first failing check (driver.py:430-439) and test's checks are tests_pass then scenarios_pass (workflows.py:70). A scratch codebase whose only operator scenarios are the two unbound ones has no tests, so pytest exits 5, tests_pass fails ('the tests fail'), and no scenarios_pass note is recorded. The glue then fails with the rule in place as well as without it. Fix: the scratch codebase has one plain passing test (e.g. tests/test_ok.py), the fake tidy_code leaves it passing, and the glue reads the first test step's recorded scenarios_pass check, asserting it failed and names both X and Y.
- the plan check: The record's Failing column applies the operator's decision ('the run's record shows each scenario's failing and passing results and its commit', the ask, 2026-12-25) only in part: the count is kept only where the codebase names a test_report (checks._failing returns None otherwise, checks.py:553-559, 591), so on such a codebase every row shows '—' though each red did fail. Fix: the Failing cell reads 'failed', adding '(<count> failing)' where tests_fail_first kept failing['count']; '—' only for a scenario red never reached.
What should they do?
  Answered by the orchestrator: Take these. (1) Keep carrier._engine_inputs(carried, run, step) as it is, so no existing test changes: _step passes `scenarios_left=len(building.later) if building else 0` to engine.next_step as its own keyword, from the `building` read at the step's start, which is exactly next_step's meaning (the scenarios still to build once this step is recorded; main's engine docstring). Say so in a comment where it is passed. (2) Scenario 5's scratch codebase has one plain passing test (for example tests/test_ok.py), the fake tidy_code leaves it passing, and the glue reads the first test step's recorded scenarios_pass check, asserting it failed and names both unbound scenarios; under the break that removes the next_scenario rule they would be excused as later ones and it would pass. (3) The record's Failing cell reads 'failed', with '(<count> failing)' added where tests_fail_first kept failing['count']; '—' only for a scenario red never reached.

### Round 3

The analyst:

- nothing to raise

The planner (aligned: yes; how much dialogue this needs: No further dialogue: round 3 takes the orchestrator's three answers to Q867 and every note from round 2 but one, which is declined below; the operator's decisions of 2026-12-23 and 2026-12-25 in the change record, and Part A on main, settle the rest.):

- Declined, with its reason: Plan check, round 2, the note on carrier._engine_inputs' docstring: under the orchestrator's answer to Q867, _engine_inputs keeps its signature and still gives only what it reads from the records, so its docstring stays true; scenarios_left is passed beside it, with a comment where it is passed.

The architect:

- A note for the planner: specs/001-near-loop-factory/spec.md FR-205 and docs/manual.md: a scenario gets two commits, the tests at red ('Tests for scenario i/n: …') and the build at test ('Build for scenario i/n: …'), since driver.keep_or_discard commits after each (run_record.py:27-28); say that both name the scenario and that the record's Commit column shows the build's, instead of 'a commit of its own'.
- A note for the planner: factory/carrier.py _step: records.counting_starts is read once before the step (for the climb) and again after it in _engine_inputs (for attempts, since the reply may have sent new work); add a comment where it is read before the step saying why there are two reads, so a later tidy applying 'read once' (S9) does not merge them and lose the new-work send.

The plan check:

- A note for the planner: Verified (checks.py:686-688, 777-797): on scenario 5's tidy codebase, with the rule in place, later=() and scenarios_pass names X and Y, both '(not run)'; with records.building's rule removed, later=(Y,), wanted is X alone, and the glue fails as the plan says.
- A note for the planner: Verified (workflows.py:69-73, run_record.py:29-41): only red and test commit (commit_after); a test step's message takes its label from the last agent step that wrote, the build, so 'Build for scenario <i>/3' holds. Red's commit will read 'Tests for scenario <i>/3', and a test reached through mend_tests will read 'Tests mended for scenario …'. Scenario 1's assertion holds only because its fake agent never mends; say that in the glue, or assert on the body's 'Scenario:' line.
- A note for the planner: Verified (driver.py:161): the commit event is emitted with step_id set to the committing step's record, so scenario_turns' events query by the test step's id finds that scenario's commit.
- A note for the planner: Verified (engine.py:348, 358): scenarios_left is read only on a passing step that has next_scenario, and capped non-new-work routes (mend_tests at_most=2, check_survivors' strengthen_tests at_most=1) count attempts by their own step name, which the plan keeps per run, so per-scenario counting does not loosen FR-150's cap.
- A note for the planner: Verified (driver.py:43-58, tests/test_carrier.py:260): Doing's fields after timeout all have defaults, so adding building and climbs_since with defaults keeps the existing six-argument Doing(...) call working. Put them after built_on, not before timeout.
- A note for the planner: inputs._scenario's docstring (inputs.py:130-131, 'filled in by its run. It assumes a Gherkin runner that binds one scenario alone, as pytest-bdd's @scenario does') goes out of date once _scenario is handed the scenario and names pytest-bdd only as an example; amend it with the module docstring.
- A note for the planner: records.py's module docstring lists the rules its functions state; add the new one (a run with scenarios builds them in to_build's order, and its scenario steps count from their scenario's start), so a reader finds the next_scenario rule there.
- A note for the planner: The plan does not say whether scenario 2's scratch codebase names a red_command. Without one, every green but the last runs the whole suite (tests_pass), so scenario 3's still-unbound glue is not run and nothing changes; say which the glue sets, so FR-205's focused-test clause is exercised by at least one scenario.

The planner proposed plan version 1; it was agreed with notes taken into the next version.

## The approved plan (version 2)

### Plan: building one scenario at a time, Part B (the wiring, the record, the spec)

- **Change record:** `specs/001-near-loop-factory/changes/2026-12-25-building-one-scenario-at-a-time.md`.
- **Scenarios:** `features/building-one-scenario-at-a-time.feature`, signed off "Yes" 2026-12-25 (`features/building-one-scenario-at-a-time.sign-offs.json`).
- **Hand-built files:** no hand-built file changes.

#### What is on main and presumed to work (Part A, hand-built)

This run plans on these as they are:

- **`engine`:**
  - `Step.next_scenario`.
  - `next_step(..., scenarios_left=)`: goes to `next_scenario` while scenarios are left.
  - `scenario_steps(workflow)`: `write_tests`, `red`, `build`, `test`.
  - `new_work_routes(workflow)`.
  - The constants `KNOWN_TESTS_FROM = "baseline"` and `GREEN_FROM = "test"`.
- **`workflows`:**
  - The change workflows' `test` has `next_scenario="write_tests"`; a tidy's has `None`.
  - `write_tests` and `build` declare the `scenario` input.
- **`checks`:**
  - `CheckContext.built` and `.later`.
  - The baseline keeps `to_build`, ordered by feature-file path, then by order within the file.
  - `scenarios_bound` excuses later scenarios and refuses one bound early.
  - `scenarios_pass` judges only the scenarios built so far; `tests_pass` runs the focused tests (`_focused_argv`, where the codebase names a `red_command`) while `later` is not empty.
  - `tests_pass` names the earlier scenarios a build broke.
  - `coverage_holds` is judged only at the last scenario.
  - Red reads the tests the previous green named (`_known_at_red`).
  - Red's passing `tests_fail_first` keeps `failing = {"count", "tests"}`, but only where the codebase names a `test_report`.
- **`inputs`:** `_scenario` exists and returns `""`.

Nothing calls these yet, so today every run builds in one pass. This run gives them their inputs.

#### The design points, settled

1. **Tests that are not scenario glue (unit and guard tests).**
   - Each is written in the turn of the scenario whose build makes it pass.
   - A test that serves no scenario goes with the first scenario.
   - Part A's `tests_pass` runs them as the run's own tests placed so far.
   - The `scenario` input tells the test writer and the builder so.
2. **Retries and budget.**
   - The steps `engine.scenario_steps` names count their attempts, and climb grade and effort, from their scenario's start.
   - The first scenario starts at the baseline's start. Scenario k starts at the end of the (k-1)th passing `test` since the latest baseline.
   - After the last scenario, they keep counting from the last scenario's start, so a `strengthen_tests` or converge loop stays in the last turn.
   - `mend_tests` (twice a run, FR-150) and `strengthen_tests` (once) stay counted per run.
   - A change run has no money cap.
   - **FR-109 is amended:** in every run, grade and effort climb afresh when a route sends a step new work. This was settled by the orchestrator from the operator's "b" to Q785, 2026-12-21, as cited in `engine.Rework`'s docstring and in the ask.
3. **FR-176, FR-192 and FR-194 on a run built in slices.** These are Part A's rules, unchanged:
   - Red judges as new only the tests the previous green did not name.
   - Each green but the last runs the focused tests. The last runs the whole suite, judges FR-192 over every scenario and measures coverage.
   - FR-194's breaks run once, after the last scenario.
4. **A request naming more than one feature.**
   - The baseline's `to_build` holds every operator scenario the baseline's report did not run, across every feature file, by path and then by order within the file.
   - The run builds them all, in that order.

#### Changes (builder)

In every new function here, `workflow` means the run's step definitions (`engine.Step`). Step rows keep the name `steps`.

##### `factory/records.py`

**`Building`**: a frozen dataclass with `to_build`, `built` and `later` (tuples of `"<file>: <title>"`) and `now` (str or None).

**`_scenario_greens(gw, run_id, workflow)`** returns `(baseline, greens, to_build)` or None. It is the one home for the next_scenario rule and the counting:

- It returns None where no step in `workflow` has `next_scenario` (a tidy or a spike: the next_scenario rule).
- It returns None where there is no `KNOWN_TESTS_FROM` step, or its checks kept no `to_build`, or an empty one.
- Otherwise, `greens` are the passing `GREEN_FROM` steps after that baseline, in order.

**`building(gw, run_id, workflow) -> Building | None`**:

- It returns None where `_scenario_greens` is None, meaning the run builds as before.
- `n` is `min(len(greens), len(to_build))`.
- `built` is `to_build[:n]`. `now` is `to_build[n]`, or None after the last. `later` is `to_build[n+1:]`.

**`counting_starts(gw, run_id, workflow) -> dict[str, str]`** gives, for each step name, the time its attempts and climb count from. It replaces `carrier._new_work_at`, which moves here.

- For a receiver of a new-work route (`engine.new_work_routes`), it is the latest time that route sent work (Q785).
- For each step in `engine.scenario_steps(workflow)`, it is the scenario's start (design point 2), only where `_scenario_greens` is not None.
- Where both apply, it is the later of the two.
- It is named for what it gives, so it is not confused with `driver.counted_from`, which gives the head and files.

**`attempts_climbed(gw, run_id, name, after="")`** gains `after`, used as `attempts_counted` uses it: `since = max(sent_back_at, after)`.

- Its docstring says that it counts since the operator last sent the work back, or since `after`, whichever is later.

**`Turn`**: a frozen dataclass with `scenario`, `red` (step or None), `test` (step or None) and `commit` (str or None).

**`scenario_turns(gw, run_id, workflow) -> list[Turn]`** gives one turn per scenario in `to_build`, or `[]` where `_scenario_greens` is None.

- Scenario k's `test` is the k-th green.
- Its `red` is the last passing `red` after the previous green and before this one.
- Its `commit` is the payload's `"commit"` of `gw.query("events", {"run_id": run_id, "step_id": test.id, "kind": "commit"})`.

##### `factory/carrier.py`

**`_step`** reads the scenario once, before the step:

```python
building = records.building(store, run_id, carried.steps)
climbs_since = records.counting_starts(store, run_id, carried.steps).get(step.name, "")
result, envelope = carried.run_step(run, step, building=building, climbs_since=climbs_since)
...
# the scenarios still to build once this step is recorded: read before the step, since the engine reads it only
# after a passing test of scenario `now`, when exactly `later` remain
scenarios_left = len(building.later) if building else 0
then = engine.next_step(step, result, **_engine_inputs(carried, run, step), scenarios_left=scenarios_left)
```

**`_engine_inputs(carried, run, step)`** keeps its signature, its docstring and its existing callers in tests.

- Its `attempts` read `records.counting_starts(store, run_id, carried.steps)` in place of `_new_work_at(carried)`, after the step as today, because this reply may itself have sent new work.
- Delete `_new_work_at`.

**`Carried.run_step(self, run, step, *, building, climbs_since)`** takes both as required keywords.

- `_lead` passes `building=None, climbs_since=""`.

##### `factory/driver.py`

**`run_step(store, run, step, checkout, settings, adapter, personas_dir, prompts_dir, *, building, climbs_since)`** takes both as required keywords, with no silent default (B6).

- `merge_questions` passes `building=None, climbs_since=""`.
- `Doing` gains `building: object = None` and `climbs_since: str = ""`.

The four functions that use them:

- **`choose_model`:** `records.attempts_climbed(store, run.id, step.name, after=doing.climbs_since)` (FR-109 amended, FR-205).
- **`context_for`:** `built=doing.building.built if doing.building else ()`, and `later` the same way.
- **`prompt`:** `inputs.Sources(..., doing.built_on, scenario=doing.building)`.
- **`keep_or_discard`:** `run_record.step_message(store, run, step, envelope, doing.building)`.

**`end_run`'s record:** `run_record.write(..., workflow_of(ended))`.

`workflow_of` stays the one place a run's workflow is chosen. Nothing reads the scenario a second time.

##### `factory/operations.py`

The three `run_record.write` calls (approved, resumed, paused) pass `driver.workflow_of(run)` as the new `workflow` argument.

##### `factory/inputs.py`

- **`Sources`** gains `scenario: object = None`, after `built_on`. This follows the existing optional fields; tests build `Sources` with five arguments.
- **`_scenario(src)`** returns `""` where `src.scenario` is None or its `now` is None. Otherwise it returns: "This step works on scenario <i> of <n> of the operator's, `<now>`. Write or build only for it, and for the plan's tests its build makes pass (a test that serves no scenario goes with the first). Bind it alone, with your runner's one-scenario binding (with pytest-bdd, for example, `@scenario("<feature path>", "<title>")`, never `scenarios(...)` over the whole file). The feature path above is from the codebase's root; the binding's path is usually relative to the test module (with pytest-bdd, or to `bdd_features_base_dir`). The scenarios after it are not yet yours, and red refuses one bound before its turn: <later>."
- `_scenario` reads no records.
- **The module docstring** is amended: each input reads the run's records, its checkout, its codebase's settings, or what the driver handed it (the scenario).

##### `factory/run_record.py`

**`step_message(store, run, step, envelope, building)`** takes `building` as a required argument.

- Where `building` and its `now` are given, the subject is `<label> for scenario <i>/<n>: <title>`, for example `Build for scenario 1/3: …`. It is kept within `SUBJECT_LENGTH` by `_message` as today.
- The body is the usual `<label>: <summary>` line, then `Scenario: <file>: <title>`.
- Otherwise the message is as now.
- Its docstring is amended to say so.

**`write(store, run, checkout, message, workflow)`** and **`render(store, run, checkout, workflow)`** gain `workflow`:

- Where the run has ended and `records.scenario_turns(store, run.id, workflow)` is not empty, `render` adds `## The scenarios, one at a time` after "How it went".
- The table is `| Scenario | Failing (red) | Passing (test) | Commit |`, one row per turn:
  - **Failing** is `failed`, with ` (<count> failing)` added where the red step's `tests_fail_first` check kept `failing["count"]`, and `—` where red never reached that scenario (the orchestrator's answer to Q867, 2026-12-25).
  - **Passing** is `passed` where its test step passed, and `—` otherwise. It shows no attempt number, because attempts are numbered run-wide.
  - **Commit** is the short sha, or `—`.

##### `prompts/write_tests.md`, `prompts/build.md`

Add `{{scenario}}` where the step is told what to work on.

##### `specs/001-near-loop-factory/spec.md`

Add **FR-205** after FR-204:

> A run whose workflow ends a scenario's build with `next_scenario` (a change, never a tidy or a spike) MUST build, one at a time, the operator's scenarios its baseline's report did not run, in order by feature-file path and then by order within each file. For each scenario: its glue, and the plan's tests its build makes pass, are written; red fails them; it is built; `test` passes it; and its build is committed as a commit of its own that names it. Only then is the next started.
>
> While scenarios remain after the one being built, red excuses them and refuses one bound before its turn. Where the codebase names a `red_command`, `test` runs only the run's own test files; otherwise it runs the whole suite. After the last scenario, the whole suite, coverage and FR-192 are judged as before.
>
> A failing `test` names each earlier scenario that no longer passes and goes back to this scenario's build, keeping the earlier commits. `write_tests` through `test` count their attempts, and climb grade and effort, from the scenario's start.
>
> The run's record shows each scenario with its failing result, its passing result and its commit. A run that binds no scenario builds once, as before. The breaks (FR-194), the architect and the final reviews run once, after the last scenario.
>
> The rules are hand-built (`engine.py`, `workflows.py`, `checks.py`). *(Added 2026-12-25: the operator, 2026-12-23, "one scenario per run. small steps that can be confirmed matching the executable spec"; 2026-12-25, "a"; the change record.)*

Append to **FR-109**:

> A step's grade and effort MUST climb afresh, as its attempts are counted afresh, when a route sends it new work (the operator's "b" to Q785, 2026-12-21), and, in a run built one scenario at a time, when a scenario's build starts (FR-205).

#### Tests (test writer), written first

##### `tests/test_building_one_scenario_at_a_time.py`

The glue binds `scenarios("../features/building-one-scenario-at-a-time.feature")` and drives each run in process with the fake agent through the carrier.

- Each scratch codebase has pytest-bdd and its cucumber report, as the trying-breaks glue's do.
- Each is signed off with `conftest.signed_off`.
- Scratch scenario titles stay under 40 characters.

The scenarios:

1. **Each scenario is built and committed before the next is started** (new behaviour). The scratch feature has three unbound scenarios.
   - The steps after approval run `write_tests, red, build, test` three times, then go on to the breaks.
   - Each red passes having failed its scenario, and each test passes it, in feature order.
   - Each test step's commit subject begins `Build for scenario <i>/3`, and its body has `Scenario: <file>: <title>`.
   - Each scenario's commit is on the run's branch: `git merge-base --is-ancestor <sha> <branch>` exits 0.
2. **A scenario whose build fails is sent back on its own** (new behaviour).
   - The second build leaves scenario 2 failing. The next step is `build`, with no `write_tests` between.
   - The retried build's prompt names scenario 2.
   - Scenario 1's commit sha is unchanged and still on the branch.
3. **A scenario's build that breaks an earlier scenario is sent back** (new behaviour). The second build breaks scenario 1. That test step's `tests_pass` note names scenario 1, and the next step is `build`.
4. **The run's record shows each scenario's steps** (new behaviour).
   - The scratch codebase sets `test_report` (JUnit), as the `SCENARIOS` settings at `tests/test_breaks.py:215` do, so red keeps a count.
   - The ended run's record has `## The scenarios, one at a time` with the three scenarios. Each row has `failed (<n> failing)`, `passed` and its commit's short sha.
5. **A run with no scenarios to build is built as before** (a guard on existing behaviour: list it in `already_true`).
   - It is a tidy-code run on a codebase with one plain passing test (`tests/test_ok.py`) and two signed-off operator scenarios that no test binds, X then Y in feature order.
   - The fake `tidy_code` leaves `tests/test_ok.py` passing.
   - The steps after approval, up to the first `test`, are `baseline, tidy_code, test`, and no `write_tests` or `red` runs.
   - That first `test` step's recorded `scenarios_pass` check failed, and its note names both X and Y.
   - If `records.building`'s next_scenario rule were removed, Y would be `later`, `scenarios_pass` would judge X alone, and this glue would fail. That is the survivor that rejected run 292 under FR-194, here caught (the orchestrator's answer to Q867, 2026-12-25).

##### `tests/scenario_requirements.py`

Add the five titles, each mapped to `("FR-205",)`, except scenario 4, which maps to `("FR-205", "FR-080")`.

##### `tests/test_building_scenarios.py`

Unit tests, each rule one parametrised table:

- **`records.building`** (new behaviour):
  - before any green: now is the 1st, later the 2nd and 3rd;
  - after one green: built is the 1st, now the 2nd;
  - after all greens: now None, later ();
  - a passing test after the last stays at the end;
  - a tidy workflow gives None;
  - an empty `to_build` gives None;
  - no baseline gives None;
  - a later baseline counts afresh.
- **`records.counting_starts`:**
  - a scenario step counts from its scenario's start (new behaviour);
  - the first scenario counts from the baseline (new behaviour);
  - where both apply, the later of the two counts (new behaviour);
  - a new-work receiver counts from its send-back (guard, `already_true`: Q785 already holds for attempts);
  - `mend_tests` counts per run (guard);
  - a tidy workflow gives scenario starts for no step (guard).
- **`records.scenario_turns`** (new behaviour): it pairs each scenario with its red, its test and its commit, and gives `[]` for a tidy.
- **`inputs._scenario`** (new behaviour):
  - it gives the scenario it is handed, with i of n, the later ones and the binding hint;
  - it gives `""` where it is handed none, or after the last scenario;
  - it reads no records: it is given `Sources(None, None, None, None, None, scenario=...)`.
- **`run_record.step_message`:** with a scenario, the subject is `<label> for scenario i/n: <title>` and the body holds the summary and `Scenario:` (new behaviour); without one, the message is as before (guard).
- **`run_record.render`'s Failing cell** (new behaviour): `failed (3 failing)` with a count, `failed` without one, `—` where red never reached the scenario.
- **Part A's refusals, now FR-205's** (guards, `already_true`), one table over `CheckContext(built=, later=)`:
  - `scenarios_bound` refuses a later scenario bound early, naming it;
  - `scenarios_pass` names only the scenarios built so far;
  - `tests_pass` names an earlier scenario the build broke;
  - `coverage_holds` is not judged while scenarios are left.

##### `tests/test_model_grades.py`

FR-109 (new behaviour): converge sends the build new work after the build's grade and effort had climbed. The sent build runs at its first attempt's grade and effort again.

No existing test changes: `carrier._engine_inputs` keeps its three-argument signature.

#### What differs from run 292's code (on its branch), and why

- **The scenario is read once,** by the carrier's step node. It is handed to the driver (prompt, checks, commit), and to the engine as `scenarios_left` beside `_engine_inputs`. Run 292 had `inputs._workflow` copy `driver.workflow_of` and read the scenario again. Reason: S9, run 292's final review, and the orchestrator's answer to Q867. This is one layer above "by the driver", because the engine needs the same value.
- **The tidy glue's codebase has one passing test and two unbound operator scenarios,** and the glue asserts that both are named. Reason: FR-194 rejected run 292, and the orchestrator's answer to Q867.
- **Each scenario's commit is asserted to be on the branch.** Reason: run 292's final review.
- **The record's table gates through the same rule,** with `workflow` handed in by `write`'s callers. Reason: `run_record` cannot import `driver`, which imports it.
- **FR-109 is amended** (Q785).

#### Docs (documenter)

- `docs/manual.md`: how a change run builds, one scenario at a time; the `scenario` input; the commit subjects; the record's new section; FR-109's fresh climb.
- `CHANGELOG.md`.

#### Backlog (architect only)

This run answers one entry: the entry under "From the operator, 2026-12-23" that begins "The operator, 2026-12-23: \"one scenario per run. small steps that can be confirmed matching the executable spec\", and \"the operator needs to sign off on the scenario/feature\"."

- Run 291 answered its sign-off half. This run answers the remaining half.
- Move it to `docs/backlog-done.md`, naming this run.

#### Left for the backlog (later tidies)

- The workbench's run story does not group steps by scenario; only the run's record does.
- "The latest passing `test` since the baseline" is worked out both in `records._scenario_greens` and in the hand-built `checks._known_at_red`. The baseline's `to_build` key is written by `checks` and read by `records`. Give it one home (S9; the architect, round 1).

### Notes taken into the plan, when it was agreed

- Note 1, the architect: specs/001-near-loop-factory/spec.md FR-205 and docs/manual.md: a scenario gets two commits, the tests at red ('Tests for scenario i/n: …') and the build at test ('Build for scenario i/n: …'), since driver.keep_or_discard commits after each (run_record.py:27-28); say that both name the scenario and that the record's Commit column shows the build's, instead of 'a commit of its own'.
- Note 2, the architect: factory/carrier.py _step: records.counting_starts is read once before the step (for the climb) and again after it in _engine_inputs (for attempts, since the reply may have sent new work); add a comment where it is read before the step saying why there are two reads, so a later tidy applying 'read once' (S9) does not merge them and lose the new-work send.
- Note 7, the plan check: Verified (driver.py:43-58, tests/test_carrier.py:260): Doing's fields after timeout all have defaults, so adding building and climbs_since with defaults keeps the existing six-argument Doing(...) call working. Put them after built_on, not before timeout.
- Note 8, the plan check: inputs._scenario's docstring (inputs.py:130-131, 'filled in by its run. It assumes a Gherkin runner that binds one scenario alone, as pytest-bdd's @scenario does') goes out of date once _scenario is handed the scenario and names pytest-bdd only as an example; amend it with the module docstring.
- Note 9, the plan check: records.py's module docstring lists the rules its functions state; add the new one (a run with scenarios builds them in to_build's order, and its scenario steps count from their scenario's start), so a reader finds the next_scenario rule there.
- Note 10, the plan check: The plan does not say whether scenario 2's scratch codebase names a red_command. Without one, every green but the last runs the whole suite (tests_pass), so scenario 3's still-unbound glue is not run and nothing changes; say which the glue sets, so FR-205's focused-test clause is exercised by at least one scenario.

### The estimate

About 12 steps, with a four-step loop for each of the five scenarios before the breaks and reviews. It is a medium change: 5 factory modules, 2 prompts, the spec and about 3 test files, some 250 lines of code and 300 of tests. It should take about 80 to 100 minutes of steps and $20 to $30, near runs 289 and 291. Building in slices adds a few red and green turns, which puts it at the upper end.

Beside it, from the factory's own records, the last 5 runs of this kind on this codebase that were accepted:

- Run 291 (accepted, 2026-12-25): 76 minutes of steps, $19.97
- Run 289 (accepted, 2026-12-24): 85 minutes of steps, $30.97
- Run 270 (accepted, 2026-12-21): 68 minutes of steps, $19.84
- Run 267 (accepted, 2026-12-20): 32 minutes of steps, $6.76
- Run 265 (accepted, 2026-12-20): 72 minutes of steps, $14.70

### Declined by the planner, with its reason

- Plan check, round 2, the note on carrier._engine_inputs' docstring: under the orchestrator's answer to Q867, _engine_inputs keeps its signature and still gives only what it reads from the records, so its docstring stays true; scenarios_left is passed beside it, with a comment where it is passed.

### Notes raised on this plan, not taken into it

Notes never hold the dialogue open; the plan above is what is built. Take any into the plan by its number when you agree: factory agree --take <number>.

- Note 3, the plan check: Verified (checks.py:686-688, 777-797): on scenario 5's tidy codebase, with the rule in place, later=() and scenarios_pass names X and Y, both '(not run)'; with records.building's rule removed, later=(Y,), wanted is X alone, and the glue fails as the plan says.
- Note 4, the plan check: Verified (workflows.py:69-73, run_record.py:29-41): only red and test commit (commit_after); a test step's message takes its label from the last agent step that wrote, the build, so 'Build for scenario <i>/3' holds. Red's commit will read 'Tests for scenario <i>/3', and a test reached through mend_tests will read 'Tests mended for scenario …'. Scenario 1's assertion holds only because its fake agent never mends; say that in the glue, or assert on the body's 'Scenario:' line.
- Note 5, the plan check: Verified (driver.py:161): the commit event is emitted with step_id set to the committing step's record, so scenario_turns' events query by the test step's id finds that scenario's commit.
- Note 6, the plan check: Verified (engine.py:348, 358): scenarios_left is read only on a passing step that has next_scenario, and capped non-new-work routes (mend_tests at_most=2, check_survivors' strengthen_tests at_most=1) count attempts by their own step name, which the plan keeps per run, so per-scenario counting does not loosen FR-150's cap.

## How it follows the ideals

- Well-defined layers: the hand-built engine and checks keep the rules; records derives which scenario is in progress in one place (_scenario_greens); the carrier reads it once and hands it down, so no layer reaches around another.
- Readable top to bottom: names say what they give (counting_starts, scenario_turns, workflow as distinct from steps), and _step names scenarios_left as a value with a comment saying why it is read before the step.
- Python's paradigms: frozen dataclasses for Building and Turn, required keyword arguments in place of silent defaults, plain functions over the store.
- Parametrised tests: each rule in records, inputs, run_record and Part A's refusals is one table of cases.
