# Changelog

## Unreleased

### Added

- **A tidy is held to the operator's scenarios that ran before it (FR-207).** The change record is `specs/001-near-loop-factory/changes/2026-12-26-tidying-beside-an-unbuilt-feature.md`.
  - **A tidy beside a signed-off feature no run has built yet is no longer stalled.** A tidy's `test` step is held by `scenarios_pass_since_baseline`: each scenario its baseline's report ran must still pass, and the rest are left, named, for the run that builds them. A tidy whose baseline kept no list is still held to every scenario.
  - **A tidy that breaks a scenario that ran before it is still sent back, naming it.** `tests_pass` names each such scenario on a whole-suite run; a focused run does not call the baseline's scenarios "not run". A change run is held as before.
  - **The run's record has a section** "Scenarios left for the run that builds them", listing what a tidy's passing test left. It is shown only where a tidy left some.
  - Hand-built: the checks, the tidy's workflow and `engine.py`'s `CheckResult.left` were written by the orchestrator before approval, not by this run.
  - To see it: `pytest tests/test_tidying_beside_an_unbuilt_feature.py tests/test_building_scenarios.py`.
  - Measured by the run's tests, after the build (test, attempt 5): `1745 passed, 67 skipped, 5 deselected, 2 warnings in 491.33s (0:08:11)`. Coverage is not measured on this codebase.
  - This run adds 163 lines of tests, within the codebase's budget of 300, and removes or rewrites 15; no test file is deleted. The build's first attempt recorded smells: `specs/001-near-loop-factory/spec.md:441` (FR-207) is 1287 characters, over the codebase's line length of 120; `factory/run_record.py`'s `render` is at cognitive complexity 21, over the limit of 15; and of three breaks tried, two were caught and one proved nothing: the break in `factory/checks.py`, tested by `test_a_tidy_that_breaks_a_scenario_which_ran_before_it_is_still_sent_back`.
  - Left for the operator: the `@wip` tag cannot be used as `docs/manual.md` and `README.md` describe, since a run may not edit a hand-built feature to take it off; the sentences and the tag are for you to decide (recorded in the backlog).

- **Red settles on the run's own tests when they all hold as guards (FR-176, FR-152).** The change record is `specs/001-near-loop-factory/changes/2026-12-25-guard-scenarios-at-red.md`.
  - **A scenario whose new tests all pass before the build no longer falls back to the whole suite.** Where the run's test files, run alone, exit passing and name a new test that held, red judges them there: it passes when each is named in the test writer's `already_true`, and otherwise sends back each one not named. The whole suite is still run at the last scenario's `test` (FR-205), which catches a helper that breaks an older test; red no longer does.
  - **Unchanged:** a failing new test still settles red alone; a timeout, no `red_command`, no new test that held, and a non-zero exit with no failing test named still fall back to the whole suite.
  - To see it: `pytest tests/test_guard_scenarios_at_red.py tests/test_narrow_red.py`.
  - Measured by the run's tests, after the build (test, attempt 2): `1732 passed, 67 skipped, 5 deselected, 2 warnings in 489.46s (0:08:09)`. Coverage is not measured on this codebase.
  - This run adds 164 lines of tests, within the codebase's budget of 300, and removes or rewrites 74; no test file is deleted. The build's first attempt recorded smells: three lines over the codebase's line length of 120, in `specs/001-near-loop-factory/contracts/workflow.md:137` and `specs/001-near-loop-factory/spec.md:334` and `:401`.
  - Hand-built: the red check itself (`_run_alone`, `_tests_judged` and the docstring of `tests_fail_first` in `factory/checks.py`) was written by the orchestrator before approval, not by this run.

- **A codebase's scenario glue speaks through a step vocabulary and drivers (FR-206).** The change record is `specs/001-near-loop-factory/changes/2026-12-25-steps-and-drivers.md`.
  - **Three settings in `.factory.toml`:** `step_vocabulary` (the shared scenario steps) and `drivers` (the code that reaches the system), each committed files or folders under `test_paths`, never a whole test path; and `glue_check`, `"warn"` (the default) or `"refuse"`. A codebase naming neither is not checked. Settings are refused when read if an entry lies outside `test_paths`, names a whole test path, is not committed, or `glue_check` is neither value.
  - **Glue that reaches past them is caught.** Scenario glue (a test file under `test_paths`, outside the vocabulary and drivers, that defines steps or binds scenarios) that imports the codebase's own code past them fails `glue_through_drivers` on `write_tests`, `mend_tests`, `strengthen_tests` and `tidy_tests` where `glue_check` is `refuse`, and is sent back to that step. Where it is `warn`, the smell `glue_past_drivers` records it and the run goes on. Only imports the run added are judged.
  - **The test writer is shown what to reuse:** the `glue_layers` input lists the vocabulary's step sentences and the drivers' public functions and classes, on all four steps.
  - **Moving to refuse:** every codebase starts at `warn`. Move its glue over in tests-tidy runs, then set `glue_check = "refuse"` in its `.factory.toml`. Shared fixtures imported from `conftest.py` count as own code, so name their file as a driver.
  - **Not yet covered:** the vocabulary and drivers are not judged themselves; glue placed inside the vocabulary or drivers is not judged; only Python glue; only code under the root, `src/` and the test paths; dynamic imports are not read.
  - To see it: `pytest tests/test_steps_and_drivers.py tests/test_glue.py tests/test_overrides.py`.
  - Measured by the run's tests, after the build (test, attempt 10): `1729 passed, 67 skipped, 5 deselected, 2 warnings in 487.04s (0:08:07)`. Coverage is not measured on this codebase.
  - This run adds 413 lines of tests, over the codebase's budget of 300, and removes or rewrites 2; no test file is deleted. The build's first attempt recorded a smell: `specs/001-near-loop-factory/spec.md:440` (FR-206) is 1049 characters, over the codebase's line length of 120.
  - Left for the operator: this codebase's own `.factory.toml` names no vocabulary or drivers, so it stays unchecked until its tests-tidy runs.

- **A run built one scenario at a time: each of the operator's scenarios is tested, built and committed before the next (FR-205, FR-109).** The change record is `specs/001-near-loop-factory/changes/2026-12-25-building-one-scenario-at-a-time.md`.
  - **One plan a run, then one scenario at a time.** A change run builds the operator's scenarios its baseline did not run, in feature-file order. For each, its glue is written, red must see it fail, the build makes it pass, and `test` passes it and commits the build. Red's tests are committed too. Each commit names its scenario (`Tests for scenario 2/3: …`, `Build for scenario 2/3: …`). The breaks and the reviews still run once, after the last.
  - **A failing build is tried again on its own,** keeping the earlier commits. A build that breaks an earlier scenario is sent back naming it.
  - **The run's record has a table** of each scenario's failing result, passing result and commit.
  - **FR-109 amended:** a step's grade and effort climb afresh when a route sends it new work, in every run (the operator's "b" to Q785, 2026-12-21).
  - A run that binds no scenario, and a tidy, builds once, as before.
  - To see it: `pytest tests/test_building_one_scenario_at_a_time.py tests/test_building_scenarios.py tests/test_model_grades.py`.
  - Measured by the run's tests, after the build (test, attempt 1): `1670 passed, 67 skipped, 5 deselected, 2 warnings in 473.89s (0:07:53)`. Coverage is not measured on this codebase.
  - This run adds 345 lines of tests, over the codebase's budget of 300, and removes or rewrites 1; no test file is deleted. The factory recorded that the tests may not be proportionate to the change.

- **The operator signs off a codebase's scenarios before they are built (FR-202, FR-203, FR-204).** The change record is
  `specs/001-near-loop-factory/changes/2026-12-24-signing-off-scenarios.md`.
  - **`factory scenarios <feature>` shows a feature as Markdown, and `factory sign-off` records the answer.** The
    Markdown is made from the feature file, for the operator to read on a phone. The sign-off is kept beside the feature
    as `x.sign-offs.json`, with what was shown, the operator's words and the time, and committed with it, as tomfactory.
    Run both from the codebase's main checkout.
  - **A run is refused while a feature is not signed off as it stands.** It is refused at a request, at a queued
    request's start (which ends needing you; abandon it and request again), and when an approval or a resume starts it
    again from a moved head. A codebase with no feature files under its `hand_built` is not gated.
  - **Features agreed before records were kept are recorded once**, with `factory sign-off <feature> --before-records
    YYYY-MM-DD [--ruling TEXT]`. Neither command moves the queue.
  - To see it: `pytest tests/test_signing_off_scenarios.py tests/test_sign_offs.py`.
  - Measured by the run's tests, after the build (test, attempt 2): `1633 passed, 67 skipped, 5 deselected, 2 warnings
    in 452.50s (0:07:32)`. Coverage is not measured on this codebase.
  - This run adds 386 lines of tests, over the codebase's budget of 300, and removes or rewrites 3; no test file is
    deleted. The factory recorded that the tests may not be proportionate to the change.

- **Four small fixes from use: what a run left is named, the documenter's searches and account, notes taken at
  agreement, and a change that alters no behaviour is asked about (FR-018, FR-026, FR-066, FR-130, FR-198).** The
  change record is `specs/001-near-loop-factory/changes/2026-12-24-small-fixes-from-use.md`.
  - **An accepted run that left findings says so.** When a step's findings were left for the merge, its tries used
    (a capped route that passed the run on, such as converge's `weak_then`), the run still ends accepted, but its end
    line names the step: "accepted — with findings left for the merge, from the converge step". Before, it read as
    clean. The factory records a `left` event for each such step; a run with nothing left ends as before.
  - **The documenter searches without the history, and its account is shown with its step.** Its prompt now says to
    leave out `docs/runs/`, `docs/retros/` and the backlog's closed entries, and to read only the top of the changelog,
    where this change's entry goes. A passed step's account (its summary) is printed under its end line in
    `factory show --step` and `factory watch` while the run goes on, instead of appearing only in the run record at the
    end.
  - **A plan's notes can be taken into it at agreement.** `factory agree --take <number>` takes a note the plan shows,
    by its number, into the agreed plan, with no planning round. Notes are numbered ("Note 2, the plan check: …") in
    the plan and in a paused dialogue's transcript. The version read is recorded as `superseded`, never sent back, and
    the test writer and the builder read the taken notes as part of the plan. Refused, with nothing recorded, for a
    number that names no note.
  - **A change that says it alters no behaviour is asked about first.** On the sprint cycle, the analyst reports
    `no_behaviour_change`; on a change run that says yes, the factory asks before any plan whether it should be a tidy
    of the code (`a`), a tidy of the tests (`b`), or a change after all (`c`). A tidy ends the run as rejected, its
    reason giving the `factory request --kind …` command to send it again. The auto cycle has no analyst and is not
    asked.
  - Store: the plans table gains `superseded` at version 10; an older home is brought up to date when it is opened.
  - To see it: `pytest tests/test_a_run_ends_saying_what_it_left.py tests/test_the_documenters_work_shown.py
    tests/test_taking_a_plan_note.py tests/test_choosing_a_run_kind.py`.
  - Measured by the run's tests, after the build (test, attempt 1): `1588 passed, 67 skipped, 5 deselected, 2 warnings
    in 437.61s (0:07:17)`. Coverage is not measured on this codebase.
  - This run adds 546 lines of tests, over the codebase's budget of 300, and removes or rewrites 8; no test file is
    deleted. The factory recorded that the tests may not be proportionate to the change.

- **A break runs only the tests that judge it, and converge's send-back of unbuilt work is its own (FR-185, FR-059,
  FR-105).** Before, each break in `try_breaks` ran every test file the run changed, so a 67-break run on a target
  took 261 minutes, and a second round of 29 took 112 more. A break now runs alone with the red command the file
  holding its own test and the files binding your bound scenarios; where it cannot tell which file holds the test
  (a bare name, a sentence) or which files bind the scenarios, it runs every run test file, as before. One break fell
  from 251 s to about 15 s on that target (measured 2026-12-21). Converge's send-back is a second change: before, its
  `rework` route (`at_most=2`) counted every run of the build, so the build's own retries (a malformed reply, refused
  checks) used up converge's send-back, and a run could end accepted with its work unbuilt. Now converge sends unbuilt
  work back to the build once, and the build's attempts count afresh from that send-back; a build that then fails three
  more times ends the run needs-me. For a codebase setting `rework_at_most` on converge, the number now counts converge's
  send-backs: 2 used to mean one send-back, and now allows two.
  - Where it lives: `checks.break_test_files`, `checks.scenario_glue` and `_file_holds` in `factory/checks.py`;
    `Rework(..., new_work=True)`, `engine.new_work_routes` and `_taken` in `factory/engine.py`; `converge`'s route in
    `factory/workflows.py`; `records.routed` and `attempts_counted(after=)` in `factory/records.py`; and
    `carrier._engine_inputs`. The prompt `prompts/propose_breaks.md`; FR-185 and FR-059 in
    `specs/001-near-loop-factory/spec.md`.
  - To see it: `pytest tests/test_breaks.py tests/test_converge_send_back.py tests/test_trying_breaks_quickly.py`.
  - Measured by the run's tests, after the build (test, attempt 2): `1534 passed, 67 skipped, 5 deselected, 2 warnings
    in 437.86s (0:07:17)`. Coverage is not measured on this codebase.
  - This run adds 205 lines of tests, within the codebase's budget of 300, and removes or rewrites 6; no test file is
    deleted.

- **A guard scenario of yours is given a break like any other (FR-185, FR-194).** The break proposer now asks for one
  break of each of your scenarios, even one the test writer named in `already_true` as a guard on existing behaviour,
  bypassing what it guards in the run's code. FR-194 no longer rejects a run whose guard scenarios check what they say
  (runs 263, 266). The run's own guard tests still get no break.
  - Where it lives: `prompts/propose_breaks.md`, FR-185 in `specs/001-near-loop-factory/spec.md`, row 7 of the
    manual's steps table.
- **The docs stay true in every merge (FR-197 to FR-201).** The documenter finds what the change made untrue in the docs
  under `docs_paths` and fixes it where it stands, not only writes the changelog entry. Each final review names a doc
  the change made untrue, with its claim. A doc under `docs_paths` sends the work back to the documenter once
  (`mend_docs`); if the review names one again the run is rejected, saying which doc. A tidy's review, and a doc outside
  `docs_paths`, name it for the orchestrator to fix at merge (FR-200, Q725). The suite checks that the README and the manual name only the
  `factory` commands, `.factory.toml` settings and steps the factory has. It reads code blocks and the table of steps,
  never prose (FR-201). The orchestrator's playbook makes the same check before it asks you to merge a change made by
  hand. The default `docs_paths` is now `docs/`, `CHANGELOG.md` and `README.md` (FR-199), so a new codebase's
  documenter may write its README, and so may every codebase that sets none; a codebase whose `.factory.toml` sets its
  own list keeps it. Two things follow: `lines_within_length` no longer measures lines in README.md, and the run record
  counts a README change as docs.
  - Where it lives: `factory/doc_claims.py` (new, control), `factory/driver.py` (`_declared_fragments`),
    `factory/cli.py` (`command_names`), `factory/config.py` (`SETTINGS` and the `docs_paths` default),
    `specs/001-near-loop-factory/data-model.md`, the fragments `prompts/fragments/true_docs.md`, `untrue_docs.md` and
    `verdicts/untrue_doc.md`, and the `review` and `converge` prompts.
  - To see it: `pytest tests/test_keeping_the_docs_true.py tests/test_doc_claims.py`.
  - Measured by the run's tests, after the build (test, attempt 2): `1447 passed, 67 skipped, 5 deselected, 1 warning in
    401.18s (0:06:41)`. Coverage is not measured on this codebase.
  - This run adds 261 lines of tests, within the codebase's budget of 300, and removes or rewrites 13; no test file is
    deleted.
  - Smells the factory recorded, not fixed: `tests/test_what_agents_are_told.py:64` is 121 characters long; and no break
    proved anything for `tests/test_change_size.py`'s `test_each_file_is_counted_under_one_kind[README.md-docs]`.

- **`./install.sh`: the whole setup, one step at a time (FR-196).** It checks what it cannot install (and names the
  command for each), then, asking first with what and why for each step: puts `tomfactory`, `tomfactory-workbench`
  and the new `factory` command on the PATH, adds `/factory` to Claude Code, makes a rules file from a template, and
  runs `factory doctor`. `a` answers yes to the rest; `-y` or `--yes` asks nothing. It never runs `sudo`.

- **The operator's scenarios must prove they check something (FR-194, FR-195).** Every Then step a run writes must
  hold a real check (an `assert`, `raise`, `pytest.raises`, `pytest.fail`, or a helper that does); and every
  scenario a run binds must fail under at least one break of the run's code, or the tests are strengthened once and
  then the run is rejected. A new step, `check_scenario_breaks`, follows `check_survivors`. Found by the tamper
  test: a Then step whose body was `pass` passed every other check.
  - Where it lives: `then_steps_check` and `scenarios_caught_breaks` in `factory/checks.py`, the new step in
    `factory/workflows.py` (hand-built).

- **A run may not add a test-runner hook (FR-193).** A `def pytest_<name>(` or `pytest_plugins` the run added, in
  any file it touched, sends the step back: every step that writes tests, and the test step after the build. A
  tamper test found that a few lines in `conftest.py` relabelling failures as passes made the suite and the scenario
  report both say a failing scenario passed. Hooks already on main are the operator's.
  - Where it lives: `no_runner_hooks` in `factory/checks.py`, on four steps in `factory/workflows.py` (hand-built).

- **A run is done only when the operator's scenarios pass (FR-192).** Every scenario in a hand-built feature file
  must be run by a test and pass: red sends the tests back while one has no test, and the test step after the build
  sends the build back until each passes. It reads the Cucumber JSON report every Gherkin runner writes, named by
  the new `scenario_report` setting, so it holds for any language. Scenarios tagged `@wip` are written ahead of
  their run and left out until then. Before, a feature file with no glue was never collected, and a run could end
  accepted with a scenario never run.
  - Where it lives: `scenarios_bound` and `scenarios_pass` in `factory/checks.py`, on `red` and `test` in
    `factory/workflows.py` (hand-built).

### Changed

- **The README says how it works today, and starts with `tomfactory --web`.** It is now a short start: Linux only,
  what to install, `tomfactory --web` from the folder your code lives in, and what happens in a run, in plain words.
  Everything else (the commands, every step, the settings, how it is built and kept) moved, as it was, to
  `docs/manual.md`, which the coordinator now reads for the commands. A new codebase starts on the sprint cycle
  (FR-093 amended): `factory init-target` writes `cycle = "sprint"` unless spec kit is set up, and lists `features/`
  in `hand_built`. Gherkin is the default: every change starts with its scenarios, drafted by the coordinator and
  kept as the operator's (the playbook's "Acceptance scenarios").

### Fixed

- **A test named in a sentence is found by its whole name (FR-176, FR-185).** Red's `already_true` and the breaks
  matched a name by its first word, which holds for pytest but not for a runner that names tests in sentences: on a
  TypeScript codebase with Vitest (`suite > does x`), measured 2026-12-18, no guard could be named, so red sent the
  tests back until the run stopped, and every break proved nothing (8 of 8, then 6 of 6). The whole name or id now
  names the test first; run 1's eight break names, matched again against Vitest's report, went from 0 found to 8.
  - Where it lives: `_unnamed` in `factory/checks.py` (hand-built, changed by hand); `prompts/propose_breaks.md`
    asks for the whole name.

### Added

- **`factory status --target <path>` and `factory codebases` (FR-190, FR-191).** `status --target` gives every run
  whose target is that path, newest first, with no default limit unless `--limit` is also given. Its filter is in the
  store's query, so only those runs' steps and questions are read. Without `--target`, `status` still gives the newest
  10. `codebases` gives every target the factory holds a run on, each once, in the order of its newest run. Both take
  `--json` and `--read-only`. They serve the workbench's page of a codebase's runs (WB-31) and its left column (WB-17).
  - Where it lives: `_runs` and `codebases` in `factory/operations.py`, `target_key` in `factory/config.py`,
    `print_status` and `print_codebases` in `factory/cli.py`, and FR-190 and FR-191 in
    `specs/001-near-loop-factory/spec.md`.
  - To see it: `pytest tests/test_read_only.py -k "with_a_target or codebases"`.
  - Measured by the run's tests, after the build (attempt 2): `1335 passed, 67 skipped, 5 deselected, 1 warning in
    356.00s (0:05:56)`. Coverage is not measured on this codebase.
  - This run adds 364 lines of tests and removes or rewrites 28; no test file is deleted. The codebase's budget for
    lines added is 300, so the tests are over it, and the factory recorded that as a smell (`tests_within_budget`).
  - Smells the factory recorded, not fixed in this change: lines over 120 characters in
    `specs/001-near-loop-factory/spec.md`, at lines 327 (701 characters, FR-146), 423 (647, FR-190) and 424 (384, FR-191).

- **The workbench joined this codebase (by hand, 2026-12-18, the operator's choices).** The operator's page for
  reviewing runs, built by the factory in its own repository on 2026-12-16 and 17, now lives here: its code in
  `workbench/`, its tests in `tests/workbench/`, its Gherkin scenarios in `features/` (hand-built), its specification
  and rulings in `specs/workbench/`, its run records in `docs/runs/`, its README in `docs/workbench.md` and its own
  changelog until today in `docs/workbench-changelog.md`. One `uv tool install --editable .` installs both commands,
  `tomfactory` and `tomfactory-workbench`; `tomfactory --web` opens it as before (FR-188, amended).
  - It came over as one commit; the old repository is kept unchanged as the archive of its 85 step commits.
  - Its requirements are renamed WB-1 to WB-30, so they cannot be mistaken for the factory's FR-n; its run records
    from before today still say FR-n, as written.
  - It still reads the factory only through its `--json --read-only` commands, and the factory imports none of it.
  - Constitution S8 holds for it too: each plain test carries its WB marker, and each scenario's marker comes from one
    table in `tests/workbench/conftest.py`, so the operator's feature files stay as written. The whole suite refuses a
    WB requirement no test names, as it does an FR.
  - Its backlog is merged into `docs/backlog.md` under "The workbench", with the operator's new idea of 2026-12-18:
    review why a run leaves so many commits.

- **`factory costs`: what every run cost, for other programs (FR-189).** One line per run that has at least one priced
  step, newest first: its id, target, kind, state, outcome and times; its cost by phase (design, tests and build,
  review and docs) and in total; its newest `change_size` (code, tests, docs and other, each with lines added, lines
  removed and files), or null; and how many of its questions the operator answered. `--json` gives the same for
  programs, and `--read-only` changes nothing. A step is placed by its stage group (FR-145); a step no group places
  counts as review and docs. There are no medians or trends: a reader computes those.
  - It reads four tables in one snapshot and only the columns it needs. Its speed test asserts under a second over 250
    runs (Q708). A new stage group must get a line in `PHASE_OF_GROUP` (`factory/operations.py`), or `costs` raises a
    KeyError, by design.
  - The store gains `query(..., columns=...)` and `snapshot()`, both general: `columns` refuses an unknown name, and
    `snapshot()` is a deferred read that works on a read-only store. `_reading(read_only)` now holds the "catch up
    unless read-only" step for `brief`, `status`, `show` and `costs`.
  - Where it lives: `costs`, `Cost` and `PHASE_OF_GROUP` in `factory/operations.py`, `print_costs` in `factory/cli.py`,
    FR-189 in `specs/001-near-loop-factory/spec.md`, and the README's command list.
  - To see it: `pytest tests/test_costs.py`, and `factory costs --json --read-only` on a home with runs. The read-only
    refusals are in `tests/test_read_only.py`; the store's new behaviour is in `tests/test_store.py`.
  - Measured by the run's tests: 1073 passed, 67 skipped, 5 deselected, 1 warning. The new tests add 228 lines, within
    the run's 300-line budget.
  - Left open by the run's own checks: one break survived. Changing `snapshot()`'s `BEGIN` to `BEGIN IMMEDIATE` was
    not caught by the store test. Five added lines are longer than the codebase's 120 characters and were not wrapped:
    `tests/test_read_only.py:3`, `README.md:360`, and `specs/001-near-loop-factory/spec.md` at lines 326, 327 and 422.
  - Not done here: the workbench's costs page is its codebase's to build.

- **`tomfactory --web` opens the workbench (FR-188).** Typing `tomfactory --web` starts the operator's workbench for
  this factory and opens its page in the browser, instead of opening Claude Code. Words after `--web` are passed on
  unchanged, so `tomfactory --web --token T` works.
  - It refuses, exit 1, when `tomfactory-workbench` is not on the PATH. Install the workbench once, from the workbench's
    own clone, with `uv tool install --editable .`. The factory installs nothing and imports none of the workbench's code.
  - It does not need `claude` or `orchestrator/factory.md`. Without `--web`, `tomfactory` is as before (FR-186); `--web`
    anywhere but first is a word for the coordinator.
  - Where it lives: `open_workbench` and `main` in `factory/coordinator.py`, `CLONE` in `factory/config.py`, and FR-188
    in `specs/001-near-loop-factory/spec.md`.
  - To see it: `pytest tests/test_coordinator.py -k "web or workbench"`. No test starts the workbench.
  - Not done here: the workbench's own page is its codebase's to build. The backlog entry for `tomfactory --web` stays open.

- **A codebase may name its test files (FR-187).** `test_files = ["test_*.py"]` in `.factory.toml`: only the run's
  files whose names match are given to `red_command`, by red and by the breaks. A helper written beside the tests (a
  script a test starts) was given too, failed on its own, and so settled red and left every break proving nothing.

- **`tomfactory` opens Claude Code as the coordinator (FR-186).** Typing `tomfactory` in a codebase starts an
  interactive Claude Code session whose first prompt is the `/factory` command's text, with this clone's path filled
  in and nothing installed into Claude Code. Words after it become "What I want": `tomfactory status` works as
  `/factory status` does. It runs on your Claude Code subscription, with no API key.
  - It refuses, exit 1, naming why, when `claude` is not on the PATH or `orchestrator/factory.md` is not beside the
    factory. It does not change directory: Claude Code starts where it was run.
  - Install it once from the clone with `uv tool install --editable .`; the editable install is what finds
    `orchestrator/`. `orchestrator/install.sh` stays, for `/factory` inside a session already open.
  - Your own rules go in `~/.tomfactory/operator.md` (or `$TOMFACTORY_HOME/operator.md`). The playbook's start of a
    session reads that file first and says it wins where it disagrees. It is never copied into the repository, a run's
    inputs or a test, and no code reads it.
  - Where it lives: `factory/coordinator.py` (new; presentation, no rules), `config.ORCHESTRATOR_DIR`,
    `agent.interactive` (the command line `claude -- <prompt>`, with `--` so a prompt is never read as an option), the
    `[project.scripts]` entry in `pyproject.toml`, and the README's "Driving it from Claude Code" section.
  - To see it: `pytest tests/test_coordinator.py`. No test starts Claude Code; they check the command line it would run.
- **Reference docs for a codebase's dependencies (FR-179).** A codebase may name, in its committed `.factory.toml`,
  `reference_docs` (its own files or folders documenting its dependencies) and `installed_path` (where its setup
  command installs them, e.g. `.venv/lib`). Each agent step given FR-164's docs is also told where both are, the named
  docs first, and that installed source is read and never changed, except for the codebases it is built on. It is
  told whether anything is installed yet.
  - Setup runs once, contained with the network, before a run's first planning-dialogue step, so the planners can read
    what is already installed. Its outcome is recorded as a `set_up` event. A failure, or containment being
    unavailable, does not stop the dialogue.
  - A library the run itself adds is installed only at the build's first test run. Before then the planners ask, as a
    measurement, for its reference doc to be written and committed on main before approval, and the plan names it.
  - Refused when the settings are read: a `reference_docs` entry not committed at the run's commit, and any
    `reference_docs` entry or `installed_path` that is absolute or outside the codebase.
  - Only the steps that get `built_on` are told: the four dialogue steps, `write_tests` and `build`.
  - Where it lives: `factory/config.py` (the settings and `_check_reference_paths`), `factory/inputs.py`
    (`_dependencies`), `factory/driver.py` (`set_up_before_planning`), `factory/checks.py` (`set_up`), and
    `records.happened`. The setting is not on in this repository until its own `.factory.toml` names it (hand-built).
  - To see it: `pytest tests/test_dependency_docs.py`.
- **A codebase's own generate command (FR-171).** A codebase may name, in its committed `.factory.toml`, a
  `generate_command` with `generate_inputs` and `generate_outputs`. After an agent step whose own change touched an
  input, the factory runs the command, contained as the tests are (its tools, no network, its home read-only), judges
  what it wrote with the guard from FR-170, and commits it with the step's work. A non-zero exit fails the step as a
  check, and the next attempt is told what the generator printed.
  - Set all three or none. A command without inputs or outputs is refused when the settings are read, naming the
    missing one.
  - Every step that can write files is told, by `prompts/fragments/generating.md`, not to write by hand what the
    generator writes. A generated file may still be edited by hand afterwards (the operator's ruling "a", 2026-12-02).
  - Where it lives: the settings and `generate_argv` in `factory/config.py`; the generator step, `context_for` and
    `verify` in `factory/driver.py`; `run_generator` in `factory/checks.py`.
  - To see it: `pytest tests/test_generate.py`. The tests use a scratch generator, never a named codebase.
- **Each new test is broken to see whether it proves anything (FR-185).** In a change, spec kit or sprint run, after
  `test` passes, `propose_breaks` (an advisory, read-only step with the reviewer's persona) proposes one small edit to
  the run's own changed lines for each test the run added. `try_breaks`, a code step, makes each break in turn, runs
  the run's test files alone with the codebase's red command, and reads the report. A new test that still passes under
  its break is a smell: it is recorded, and the final reviews are told of it through `breaks_found`. It does not send
  work back. The two steps follow `test`; the step tables and counts in the README and the specs show them.
  - A break that proves nothing is said as such, never counted as a survivor: its text is not found exactly once, its
    file is not one the run changed outside its tests, or the report does not name its test. A new test given no break
    that proved anything is named, unless the test writer listed it in `already_true`.
  - After each break the checkout is restored from its last commit, and each break's file gets a later modification
    time than any earlier break's, so a language that caches compiled files by time does not run an earlier break. Each
    break's run replaces the `test` step's report on disk, so a later step must not read that report as `test`'s.
  - Tidies and spikes add no tests and have neither step. A codebase without `red_command` and `test_report` is not
    tried.
  - Where it lives: `tests_caught_breaks` and `_judged_break` in `factory/checks.py`; the two steps in `factory/workflows.py`
    (`STEPS`, `SPEC_KIT_STEPS`, `SPRINT_STEPS`); `breaks_found` in `factory/inputs.py`; `prompts/propose_breaks.md`;
    the Smells paragraphs and `breaks_found` sections of `prompts/review.md` and `prompts/converge.md`; FR-185 in the spec.
  - To see it: `pytest tests/test_breaks.py`. A survivor appears in the run record's smells, and in `breaks_found` for
    the final reviews.
  - Known limits, from the backlog (`docs/backlog.md`): a test skipped under its break counts as caught; the setup
    command runs before every break, and the step has no cap, so a large set of slow tests can approach the 1800 s
    step timeout. Whether a survivor should send work back is to be decided after a few runs (the operator's "A",
    2026-12-14).

### Changed

- **`show` names its refusal (FR-146, amended).** `factory show <id>` for an id the factory holds no run of exits 1, and
  the last line it writes to stderr is exactly `factory: there is no run <id>`. The code already did this; the workbench
  depends on it, so it is now a stated contract. Its test is `tests/test_read_only.py -k does_not_hold`.

- **A planned test is marked new behaviour or a guard on existing behaviour (FR-176).** The planner, the plan check
  and the test writer now share one term, "guard on existing behaviour". The plan marks each planned test as new
  behaviour (it fails before the build) or a guard on existing behaviour (it passes before the build and pins what
  the change must not break). The test writer's `already_true` names the guards. The plan check raises an unmarked
  guard as a point, and still blocks on a test marked new behaviour that cannot fail before the build. The rule
  against predicting which tests fail stands: marking a test's kind is the plan's design, not a prediction.
  - Where it lives: `prompts/dialogue_planner.md`, `prompts/plan.md`, `prompts/dialogue_check.md`,
    `prompts/write_tests.md`, and FR-176 in `specs/001-near-loop-factory/spec.md`.
  - To see it: `pytest tests/test_narrow_red.py -k share_one_term`.
  - Not done here: `factory/checks.py` (hand-built), lines 586-587, still says "that the plan names"; the operator
    may reword it to the shared term at merge. FR-176's parenthesis in the spec still says "the new tests the plan
    says pin behaviour already there".
  - Measured by the run's tests, after the build (attempt 1): `1100 passed, 67 skipped, 5 deselected, 1 warning in
    339.34s`. The new test adds 24 lines, within the budget of 300. One smell: `specs/001-near-loop-factory/spec.md:400`,
    the FR-176 line, is 1261 characters, over the 120-character limit.

- **A test that survives its break is strengthened, once (FR-185, FR-175, FR-059; by hand, the operator's "A",
  2026-12-18).** After seven runs of the breaks as advice (66 of 69 caught; the one survivor, run 255's snapshot test,
  a real gap), a survivor now sends the run back. After `try_breaks`, the new code step `check_survivors` sends a run
  whose latest pass left a test standing to `strengthen_tests` (the test writer, tests only, told each survivor and
  its break), then `test` and the breaks again. Once a run: found again, it goes on and the review is told. A break
  that proved nothing never sends a run back. In converge, a Then step whose glue asserts less than its sentence
  gives the new verdict `weak_then`, to the same step, once.
  - A test skipped under its break now proved nothing, where it counted as caught.
  - The break check keeps its survivors as data (`CheckResult.survived`), which `no_test_survived` reads.
  - Where it lives: `check_survivors` and `strengthen_tests` in `factory/workflows.py`, `no_test_survived` and
    `_case_outcomes` in `factory/checks.py`, `prompts/strengthen_tests.md`, `prompts/converge.md`, and
    `tests/test_survivors.py`.

- **A smell that cannot be contained is reported as not run, and the other smells still run (FR-107).** Before, a smell
  whose sandbox was unavailable (`readable`, `shapes`, or any smell that runs a program) raised out of the step. Now
  `driver._smells` guards each smell: one that cannot be contained is recorded as a smell whose note says it could not
  be contained, so it was not run, and why. The step is not failed or ended, and the remaining smells run. The sentence
  is `_not_run`, shared with `_uncontained`.
  - `factory/checks.py` (hand-built) still has its own guard in `tests_caught_breaks`, now a second home for it. The
    operator takes it out at merge; it is harmless until then.
  - Where it lives: `_smells` and `_not_run` in `factory/driver.py`.
  - To see it: `pytest tests/test_cycle.py -k cannot_be_contained`.
- **A snapshot's "takes no write lock" has a test that another connection's write can reach (FR-189).**
  `test_reads_in_a_snapshot_...` is split into `test_a_snapshot_sees_one_moment_and_takes_no_write_lock_read_only_or_not`,
  parametrised over a read-only and a writable holder, and `test_a_snapshot_and_a_transaction_join`. Every assertion the
  old test had is kept.
  - Not yet shown to fail: the break check reported both new tests as proving nothing, because the break against
    `BEGIN IMMEDIATE` is in `factory/store.py`, which this run did not change. So no run has yet seen the test fail on
    that break. To see the test's reach, change `snapshot()` to `BEGIN IMMEDIATE` by hand and run
    `pytest tests/test_store.py -k snapshot`.
  - Where it lives: `tests/test_store.py`.
- Measured by the run's tests, after the build (attempt 1): `1076 passed, 67 skipped, 5 deselected, 1 warning in 331.67s`.
  The new tests add 32 lines and remove or rewrite 8; no test file is deleted. That is within the budget of 300 lines.
  The break check tried 3 breaks: 1 caught, 0 survived, 2 proved nothing (see above).

- **The playbook speaks of "the operator" (FR-186).** Its "How to talk to him" section is now a pointer to
  `operator.md`, and each he/him/his that meant the operator is now "the operator" or they/them/their, so the playbook
  holds for several operators sharing one factory. The short-messages-from-a-phone habit moved out with the section.
  - Where it lives: `orchestrator/playbook.md`. `tests/test_coordinator.py` pins the pointer and the absence of a whole
    word "him"; `tests/test_who_answered.py` now pins "as theirs" in place of "as his".
- **The `built_on` prompt input also carries the codebase's own dependency docs (FR-179).** Its name no longer says all
  it holds. Renaming it is a hand edit to `factory/workflows.py` (hand-built), not yet done.
- **LangGraph carries a run (FR-178).** The loop that moved a run from step to step is now a graph, compiled from the
  run's workflow in the new `factory/carrier.py` and carried by LangGraph. Each step, the lead and each wait is a node.
  The workflows and `engine.py` choose every edge, as before.
  - The records stay the one source of truth. Every node writes its move, any question and the run's state before it
    returns. LangGraph's checkpoint is a cache: where it is missing or disagrees with the records, it is rebuilt from
    them, and no finished paid step runs again.
  - A wait is a node of its own and does no paid work. A driver that died after a step asked a question and before the
    lead answered now runs the lead on resume, not the step that asked again.
  - A measurement question is recorded with its `measure` flag, so the record says what the engine decided.
  - New dependencies: `langgraph` (`>=1.3.1,<2`) and `langgraph-checkpoint-sqlite` (`>=3.1.3,<4`), in `pyproject.toml`
    and `uv.lock`.
  - The checkpoint is `<home>/checkpoints.db`, a file of its own, so `factory.db` never sees LangGraph's tables. To drop
    the cache, delete `checkpoints.db`, `checkpoints.db-wal` and `checkpoints.db-shm` while no driver runs. The records
    are untouched, and the next launch rebuilds the checkpoint from them.
  - A run's checkpoint thread is deleted when its graph reaches its end, and a thread at a base the run was restarted
    from is deleted when the run is next carried. A run stopped by the operator, or abandoned at a wait, ends outside
    its graph, so its thread stays: until the run is next carried, and for an abandoned run, always (FR-178, amended
    2026-12-11).
  - `advance`, `drive` and `Stopped` moved from `driver.py` to `carrier.py`. `reconcile`, `resume`, `launch` and the
    restart code in `operations.py` and `records.py` stay as they were: `launch` writes a run's state, step and driver
    together, and only `operations` knows whether the codebase has moved.
  - Where it lives: `factory/carrier.py` (new), `factory/driver.py`, `factory/operations.py`, `Files.checkpoints` in
    `factory/store.py`, FR-178 in `specs/001-near-loop-factory/spec.md`, and `tests/test_carrier.py` (new).
  - To see it: `pytest tests/test_carrier.py`.

- **What agents are told (FR-172).** Ten frictions from the change record of 2026-12-02 are answered in the prompts and
  personas. Each is a sentence the agents read; none changes a check.
  - The planner takes a blocking point that names its fix in the next round, or declines it with a reason the plan
    check can read. Every point and note is taken or declined in one line.
  - A point still blocking after two rounds in a row, or the run's attempt limit if lower, goes to the operator. The
    count is `engine.STUCK_AFTER`, and `engine.round_outcome` takes the attempt limit where it is lower. The prompts
    no longer name the number.
  - Every dialogue speaker is told that approval restarts an unbuilt run from main's head (FR-125), so no plan asks
    for main to be merged into a run's branch.
  - The plan check marks each claim about a library, a tool or the database as verified, saying how, or unverified.
  - The test writer writes one test for each behaviour the plan says the documentation will state.
  - The build and a code tidy are told the complexity limit is theirs. `limits` names `readability_limit` where
    readability is measured, and the paths the longest line does not measure.
  - The documenter is told it writes nothing outside its paths, the codebase's root included.
  - Converge lists every declined or untaken note that the build applied anyway.
  - The architect closes an entry by deleting its line from the backlog and appending it to `backlog-done.md`, leaving
    every other line of both files as it is.
  - The retro is told that where the factory's figures and its own reading disagree, the figures stand.
  - Where it lives: `prompts/`, `personas/planner.md`, `_limits` in `factory/driver.py`, and `STUCK_AFTER` and
    `round_outcome` in `factory/engine.py`.
  - To see it: `pytest tests/test_what_agents_are_told.py tests/test_dialogue.py`.

- **Commands and driver (FR-173).** Five frictions from the change record of 2026-12-02 are built, each test first.
  Item 2 is not built.
  - `factory watch` with no run follows the run that holds the line, not the newest, so it never waits on a queued
    run. A queued run is followed only when you name it.
  - `factory answer` takes an answer holding `--`, or starting with `-`, after a `--` separator. `answer --file` takes
    one waiting question's answer as plain text, as well as a batch. The README shows both; the code is unchanged.
  - `factory status` shows an ended run's outcome, whatever questions it left unanswered, not "a question for you".
  - A document the factory embeds in a prompt has its headings pushed below the prompt's heading above the placeholder.
    Lines inside fenced code are not headings, and a placeholder inside fenced code is filled as it is. Raw output
    (`failure`, `probe_output` and `diff`, the inputs named in `inputs.VERBATIM`) is given exactly as it is, even
    unfenced; a caller that adds a raw input extends `VERBATIM`.
  - `factory resume` of an approved run that has built nothing starts again from the codebase's head if the head has
    moved, and re-checks its plan first, as approval does (FR-125). It is refused where the head's settings give the
    run another table.
  - Where it lives: `factory/cli.py`, `factory/operations.py`, `factory/driver.py`, `factory/outline.py` (new),
    `factory/workspace.py`, `factory/records.py`, `factory/run_record.py`, `factory/speckit.py`, `README.md`, and
    FR-173 in `specs/001-near-loop-factory/spec.md`.
  - To see it: `pytest tests/test_queue.py tests/test_dialogue.py tests/test_cli.py tests/test_prompt_outline.py`.

- **A restarted run is built on main's head (FR-125, FR-173).** A run resumed after main moved, whose plan is then found
  stale, is now built on the moved head, so its build contains what main gained. Before, its checkout went back to the
  head its plan was approved on.
  - The plan check is told of every move since the plan was agreed, not only the last one. A run restarted twice tells
    `recheck_plan` of both moves. A move its re-planned dialogue already read is not reported again.
  - Where it lives: `set_aside` in `factory/driver.py` (back to the later of the last approval and the last restart),
    `events_since` in `factory/records.py` (new), `_codebase_moved` in `factory/inputs.py`, and
    `_moved_since_approval` in `factory/operations.py`, which now takes its step from the engine's route.
  - Side effect: on the resume path, the record commit that `resume` writes on the new head goes onto an `-aside-N`
    branch, as step records already do when a plan is found stale. That branch has nothing built on it.
  - To see it: `pytest tests/test_dialogue.py -k "stale_is_built_on_the_moved_head or every_move_since"`.

- **The final review judges a Then step's glue (FR-175).** Where a change adds or changes the glue binding a scenario in
  a hand-built feature file, the final review reads each Then step's function and checks that it asserts what the
  sentence says. A plain or tidy run rejects a step that asserts less, naming the step. A sprint or spec kit run
  reports it in its reasons, as a finding for the operator at merge.
  - The final reviews are given the hand-built list as an input, filled from the codebase's `hand_built` setting, and
    find the hand-built files in it. The reading rules are in one fragment, `prompts/fragments/scenarios.md`, which
    `driver.prompt` attaches to each step whose entry lists `hand_built`. A codebase that lists none has nothing
    judged. The factory parses no Gherkin; Given and When steps are not judged. (The operator's "b", 2026-12-11,
    reversing "a" to Q492: the review no longer reads `.factory.toml`.)
  - Converge does not yet send a weak Then step to mend_tests. That follows as a hand-built change by the orchestrator,
    after this run.
  - Where it lives: `prompts/fragments/scenarios.md`, `_hand_built` in `factory/inputs.py`, the "Acceptance scenarios"
    sections of `prompts/review.md` and `prompts/converge.md`, FR-175 in
    `specs/001-near-loop-factory/spec.md`, and the playbook's "Acceptance scenarios (Gherkin)" section.
  - To see it: `pytest tests/test_cycle.py -k glue`.

- **A codebase's generator fails cleanly, on its own time, and is judged in one place (FR-171).** The generator's
  fixes from the backlog, and the split of `verify` they needed.
  - A generator that fails or hits its time limit has what it wrote put back. The step's own edits stay as the agent
    left them. A file the generator left on an earlier attempt in a row counts as the step's own change only if the
    step edits it; a hand edit still counts (the operator's ruling "a", 2026-12-02).
  - The generator has its own time limit, 300 seconds, fixed in the factory and not set per codebase. A run it stops
    says the generator was stopped, at that limit.
  - A failed generator sends the step back by its entry's `on_fail`, whatever the verdict. It no longer follows a
    `test_defect` route to `mend_tests`.
  - A check, or the generator, that cannot be contained fails the step as `uncontained`, a new failure kind, and the
    run says it could not be contained. Before, it failed as `error` with the agent program's wording. An advisory
    step that fails this way now ends the run too, where it used to go on with nothing said.
  - `verify` is one function per stage: guards, question, generator, own checks, smells. Its behaviour is unchanged.
  - Where it lives: `verify`, `generate` and `counted_from` in `factory/driver.py`; `run_generator` and
    `generated_outside` in `factory/checks.py`; `next_step` in `factory/engine.py`; `_v9_uncontained_is_a_failure` in
    `factory/store.py`; `contents` and `put_back` in `factory/workspace.py`; `NOT_THE_WORK` in `factory/records.py`.
    The engine, checks and store edits, and the minimal change to `generate`, were made by hand on main before
    approval.
  - To see it: `pytest tests/test_generate.py tests/test_workflow.py tests/test_sandbox.py`.

- **The backlog's tidies, in one run (run `20261211-155945-backlog-tidies`).** Twenty-six open entries of
  `docs/backlog.md` are answered, and the five ideas stay open. Four changes alter behaviour; each has a test that
  failed first, or, where the edit was made on main before the build, a test that pins it. The rest change no
  behaviour, and the existing suite is their measure.
  - A watch that names a queued run says it is queued, its place in line and what holds the line, before it follows
    the run (FR-173, amended).
  - The planner's prompt and persona say "the agents keep raising" a blocking point, not "two rounds" (FR-172).
  - A run restarted on a moved head and found stale with nothing built leaves no `-aside-N` branch: `set_aside` keeps
    what was built since the later of the last approval and the last restart, and nothing else (FR-173).
  - A check stopped at its time limit names that limit in its own note, and the run's reason is that note. An
    advisory step whose check could not be contained ends the run (FR-171).
  - A run record nests its approved plan under `## The approved plan (version N)`, as prompts nest documents.
  - `store.py` widens a table's CHECK through one helper, `_widen`, which raises, having changed nothing, where the
    text to widen is not in the table's SQL. The failure kinds in the `steps` CHECK are written out, not derived, for
    the reason given above `_v9`.
  - Smaller: `config.TUPLES` is found by type, so a `tuple[str, ...]` setting is read as a tuple;
    `TargetConfig.readability_measured` is the one home of "readability is measured"; `engine.failed` is the one rule for a failed
    check, the generator's included; `Workspace.touched_since` replaces `files_changed_since_base`; `tests/conftest.py`
    has one `section(text, heading)` helper.
  - Spec amendments, each dated: FR-101 (lines under the documentation paths, not "documentation", are unmeasured),
    FR-173, FR-175 and FR-178 (see the Changed entries above). `.factory.toml` does not change: `specs/` stays measured
    for line length, the operator's "a", 2026-12-11.
  - Where it lives: `factory/config.py`, `factory/dialogue.py`, `factory/engine.py`, `factory/checks.py`,
    `factory/carrier.py`, `factory/cli.py`, `factory/driver.py`, `factory/inputs.py`, `factory/operations.py`,
    `factory/run_record.py`, `factory/store.py`, `factory/workspace.py`, the prompts and personas named above, and the
    tests they pin.
  - To see it: `pytest tests/test_carrier.py tests/test_queue.py tests/test_prompt_outline.py tests/test_store.py`.

- **Five kinks from runs 224 to 240 (FR-180 to FR-184).** Found on a target codebase's runs 224 to 240, all
  answered by the operator on 2026-12-13.
  - **An answer reopens an ended run (FR-180, built in this run).** An answer to a run that ended as needs-me, whether a
    single question, a dialogue batch or a dialogue paused at its budget, reopens the run as `factory resume` does
    before carrying it on. Before, the answer was kept and the run was not relaunched (run 239). Where `resume` would
    refuse the run, the answer is refused before anything is recorded.
  - **Asking ends a run only after the limit's questions (FR-183, hand-built).** A step ends the run as needs-me for
    asking only once it has asked as many questions as the attempt limit. Its rejections and other attempts do not
    count. The End reason says the last question waits and that `factory answer` carries the run on.
  - **A plan's edit to a hand-built file is caught in the dialogue (FR-184, hand-built).** The dialogue planner's reply
    carries `edits`. A hand-built or protected file there sends the planner back, naming the file, and the plan writes
    that edit as code for the orchestrator to make on main. The guard now refuses a hand-built or protected file
    whatever the step's scope, and says, of each file it refuses, why.
  - **A failed setup's output reaches the agents (FR-181, hand-built).** The factory writes a setup's whole output,
    standard error included and uncut, to `.factory-logs/setup.log` in the checkout, kept out of git. A failed or
    timed-out setup's note names that path. Glob and Grep skip it, so the agents are told the exact path.
  - **A tidy has an architect (FR-182, hand-built).** After its tests pass again and before review, a tidy runs the
    architect, who may change docs only and closes the backlog entries the tidy answers (FR-144).
  - Where it lives: `factory/operations.py` (`answer`, `resume`, `_resumable`, `_reopened`), `factory/engine.py`
    (`next_step`), `factory/records.py` (`questions_counted`), `factory/carrier.py`, `factory/checks.py` (`set_up`,
    `plan_edits_allowed`, `untouchable`, `_refused`, `_in_scope`), `factory/workspace.py` (`keep_out_of_git`, `LOGS`),
    `factory/workflows.py` (`_tidy`, the dialogue planner), `prompts/dialogue_planner.md`, `prompts/run_kinds/tidy-tests.md`,
    `prompts/architecture_review.md`, and FR-180 to FR-184 in `specs/001-near-loop-factory/spec.md`.
  - To see it: `pytest tests/test_operations.py -k "ended_needs_me or resume_would_refuse"` for FR-180;
    `pytest tests/test_questions.py tests/test_plan_edits.py tests/test_sandbox.py tests/test_workflow.py` for the rest.
  - **Both planners know what no step may change (FR-184, hand-built, by the orchestrator, 2026-12-14).** The
    plain planner of change and tidy runs now carries `edits` and is checked as the dialogue planner is, and
    both are told the hand-built and protected files up front (the `untouchable` input), instead of learning
    them by being sent back. To see it: `pytest tests/test_plan_edits.py`.
  - **The canary scripts the agents with the judged factory's own replies (FR-169, hand-built, by the orchestrator).**
    Found merging this run's hand-built half: the planner's reply gained `edits`, and the known-good copy fed the judged
    factory its own older script, so the merge reverted. The tiny run now writes the judged checkout's
    `known_good.SCRIPT`. To see it: `pytest tests/test_bootstrap.py -k judged_factorys`.
  - Not done here: `factory/engine.py`'s End reason names the command `factory answer`; `docs/backlog.md` holds it, with
    four other ideas from this run.

### Notes for the operator

- For FR-186, the factory's record of the tests after the build, attempt 1, passed: `1030 passed, 67 skipped, 5 deselected,
  1 warning in 328.21s (0:05:28)`. Coverage is not measured on this codebase. The plan recorded 1,083 tests passing on
  main at c7954c0; this account does not reconcile the two.
- This run adds 120 lines of tests and rewrites 2, one test's name and its assertion in `tests/test_who_answered.py`;
  no test file is deleted. That is within the codebase's budget of 300 for lines added.
- Smells the factory recorded, not fixed in this change:
  - Over 120 characters: one line of the plan's code, the refusal for a missing command file in
    `factory/coordinator.py`, which the record gives as 149; and `specs/001-near-loop-factory/spec.md:419`, the FR-186
    line, 910 characters.
  - At the dialogue planner's attempt 1, a smell is recorded; the record gives nothing beyond its name.
- Left for you:
  - Run `uv tool install --editable .` in the clone to put `tomfactory` on your PATH. The run did not do this.
  - `~/.tomfactory/operator.md` already exists (your answer, Q704). Add any names that must never reach the repository
    there. Never commit it.
  - Three architect's suggestions for `install.sh`, the home rule, and `tests/test_coordinator.py` are in `docs/backlog.md`,
    not done.

- The factory's record of the tests after the build, attempt 2, passed: `981 passed, 67 skipped, 5 deselected, 1 warning
  in 312.60s (0:05:12)`. Coverage is not measured on this codebase.
- This run adds 101 lines of tests and removes or rewrites 1; no test file is deleted. That is within the codebase's
  budget of 300 for lines added.
- The plan recorded 1,014 tests passing on main at 920f7fb. The run's record above is 981 passed; this account does not
  reconcile the two.
- Smells the factory recorded:
  - During the dialogue, one line of the plan's code, the FR-183 End reason at 123 characters, over the 120 limit,
    recorded at dialogue attempts 4 to 7.
  - At the build's first attempt, lines over 120 characters in `prompts/run_kinds/tidy-tests.md`, `specs/.../contracts/workflow.md`
    (lines 102, 103, 149) and `specs/.../spec.md` (lines 259, 286, 413 to 417, 460). The spec lines are the spec's
    row form. Whether they were shortened after that attempt is not in the record.

### Notes for the operator (earlier runs)

- The factory's record of the tests after the build: `820 passed, 63 skipped, 5 deselected, 1 warning in 228.19s`.
- `tests/test_generate.py` adds 146 lines, within the codebase's budget of 300.
- Smells the factory recorded, not fixed in this change:
  - `specs/001-near-loop-factory/spec.md:352`: the FR-171 line is longer than the 120-character limit.
  - Cognitive complexity over 15: `config.read_target_config` (17), `driver.run_step` (21), `driver.verify` (41).
- Not done here, and left for you:
  - `README.md`'s "A codebase that needs things installed" section does not yet list the three settings. The
    architect's backlog holds this as a Warning.
  - The orchestrator's playbook, if it describes the settings a codebase may name.
- Known gaps, in `docs/backlog.md`: a generator that cannot be contained ends the run with the agent-failure wording;
  a failed generator leaves its half-written files for the next attempt; a generator shares the step's whole time limit.
- For FR-172, the factory's record of the tests after the build: `836 passed, 63 skipped, 5 deselected, 1 warning in
  229.37s (0:03:49)`. Coverage is not measured on this codebase.
- This run adds 79 lines of tests, within the codebase's budget of 300.
- Smells the factory recorded for FR-172, not fixed in this change:
  - Lines longer than 120 characters: `prompts/dialogue_planner.md:50` (176), `specs/001-near-loop-factory/changes/2026-12-02-frictions-from-runs-151-to-168.md:1` (145), `specs/001-near-loop-factory/contracts/workflow.md:188` (259), `specs/001-near-loop-factory/spec.md:301` (1692) and `:334` (697).
  - Cognitive complexity over 15: `dialogue.close_round` (20).
- Not done here, and left for you:
  - `README.md` lines 708 to 712 still say documentation is not measured, and that the writers are told the limit
    with the test budget only. The change does not reword them, and the code now names the unmeasured paths and the
    complexity limit. `specs/001-near-loop-factory/spec.md`'s FR-101 says the same. Both are in `docs/backlog.md`.
  - `factory/checks.py`'s `lines_within_length` docstring, which is hand-built, still says documentation is not
    measured. The plan check's note names it; this run did not check it.
  - Whether `specs/` should be unmeasured by `lines_within_length`: a choice in `.factory.toml`, which is hand-built.
- For FR-173, the factory's record of the tests after the build: `863 passed, 63 skipped, 5 deselected, 1 warning in
  235.05s (0:03:55)`. Coverage is not measured on this codebase.
- This run adds 206 lines of tests, within the codebase's budget of 300.
- Approval now refuses a restart where untracked files were left as well as committed or changed ones, since those
  count as built.
- Smells the factory recorded for FR-173, not fixed in this change:
  - Lines longer than 120 characters: `factory/speckit.py:107` (128), `specs/001-near-loop-factory/changes/2026-12-02-frictions-from-runs-151-to-168.md:1` (195).
  - Cognitive complexity over 15: `cli.status` (17).
- Not done here, and left for you:
  - `factory/checks.py:498` (hand-built): optionally change its `files_changed_since_base() | dirty()` to
    `checkout.touched_since_base()`, the last copy of that expression.
  - `README.md`'s `factory resume` line still reads "from where it stopped". For a run restarted from the head, it
    carries on at `recheck_plan`.
  - Item 2 (in `factory/tables.py`, yours).
- Unanticipated, and in `docs/backlog.md`: a document's `# ` lines are rewritten wherever it is embedded, including
  unfenced check output such as `{{failure}}`, where a test runner's `# ` lines are taken as headings. A run restarted
  twice tells `recheck_plan` only of its last move.
- For FR-175, the factory's record of the tests after the build: `878 passed, 63 skipped, 5 deselected, 1 warning in
  240.23s (0:04:00)`.
- This run adds 10 lines of tests, within the codebase's budget of 300.
- Smell the factory recorded for FR-175, not fixed in this change: `specs/001-near-loop-factory/spec.md:397`, the FR-175
  line, is 1023 characters, over the 120-character limit.
- For FR-178, the factory's record of the tests after the build: `911 passed, 63 skipped, 5 deselected, 1 warning in
  682.20s (0:11:22)`. Coverage is not measured on this codebase.
- This run adds 183 lines of tests and removes or rewrites 3, within the codebase's budget of 300 for lines added.
- Smells the factory recorded for FR-178, not fixed in this change:
  - Lines longer than 120 characters: `README.md:1075` (141), the new `carrier.py` row, and `specs/001-near-loop-factory/spec.md:399` (762), the FR-178 line.
- Left for you at merge: run `uv sync` in the main checkout and in the known-good copy before the canary. The run's own
  environment gets the dependencies from `.factory.toml`'s `setup_command`.
- Left in `docs/layering-proposal.md`: it still calls `driver.py` "the loop". It is a dated proposal, so it is not changed.
- For FR-125 and FR-173, the factory's record of the tests after the build: `928 passed, 63 skipped, 5 deselected, 1 warning
  in 312.00s (0:05:11)`. Coverage is not measured on this codebase.
- This run adds 86 lines of tests and removes or rewrites 1; no test file is deleted. That is within the codebase's budget
  of 300 for lines added.
- Smells the factory recorded for FR-125 and FR-173: none.
- Left for you, in `docs/backlog.md`: `approve`'s `needed` set in `factory/operations.py` still names `step.on_moved` by
  hand, and `set_aside`'s `-aside-N` branch on the resume path has nothing built on it.
- For FR-171 (the generator fails cleanly), the factory's record of the tests after the build, attempt 1, passed:
  `938 passed, 63 skipped, 5 deselected, 1 warning in 301.78s (0:05:01)`. Coverage is not measured on this codebase.
- This run adds 68 lines of tests and removes or rewrites 4; no test file is deleted. That is within the codebase's
  budget of 300 for lines added.
- Two existing tests now expect the new behaviour, as the operator ruled (Q580): `tests/test_sandbox.py` line 229
  expects `uncontained`, and the uncontained test in `tests/test_generate.py` expects it and the words "could not be
  contained". No requirement is weakened.
- Smells the factory recorded, not fixed in this change:
  - `specs/001-near-loop-factory/spec.md:352`, the FR-171 line, is 1794 characters.
  - `specs/001-near-loop-factory/contracts/workflow.md` lines 157 (171), 159 (256), 161 (126), 261 (196) and 313 (134),
    and `specs/001-near-loop-factory/data-model.md:88` (155), are over the 120-character limit.
  - A line of the plan's code, `if not under(name, settings.generate_outputs) or under(name, ...`, is 121 characters.
- Left for you:
  - `factory/engine.py`'s comment on `StepResult.message` still says it is the agent program's message, for `error`.
    The plan's note asked for it to be reworded; the builder may not touch `engine.py`.
  - The advisory branch in `next_step` still comes before the `uncontained` branch, so an advisory step whose check
    could not be contained goes on with nothing said. It is in `docs/backlog.md`.
- Known gaps from the last run's notes are closed: a generator that cannot be contained no longer ends with the
  agent-failure wording, a failed generator no longer leaves its half-written files, and a generator has its own
  time limit.
- For the backlog's tidies (run `20261211-155945-backlog-tidies`), the factory's record of the tests after the build,
  attempt 2, passed: `951 passed, 63 skipped, 5 deselected, 1 warning in 720.31s (0:12:00)`. Coverage is not measured
  on this codebase.
- This run adds 153 lines of tests and removes or rewrites 24; no test file is deleted. That is within the codebase's
  budget of 300 for lines added. One test is deleted from `tests/test_tuning.py`: its case is a row of
  `tests/test_dialogue.py`'s parametrised stuck test.
- Smells the factory recorded, not fixed in this change:
  - Lines longer than 120 characters: `factory/driver.py:254` (163), the `driver.prompt` docstring, which the backlog
    holds to rewrap; `specs/001-near-loop-factory/spec.md:282` (697), the FR-101 line;
    `specs/001-near-loop-factory/spec.md:399` (1287) and `:401` (1336), the FR-178 and FR-179 lines. The plan's own code
    has one line of 125 characters.
  - Cognitive complexity over 15: `dialogue.close_round` (17), now a flat sequence with `_points_in_a_row` beside it;
    and `run_record.render` (21), which the backlog holds for extraction.
- Left for you, in `docs/backlog.md`: the architect's entries for the five ideas, the prompt docstring, and the
  generator's timeout wording, which keeps its own sentence (the timeout note's one home is `checks._unfinished`, for
  the other checks). The hand-built edits in `engine.py`, `checks.py` and `workflows.py` are on this branch already,
  as the plan put them on main before approval; this run's diff does not carry them.
