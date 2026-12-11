# Run 222: accepted

*A change run, started 2026-12-11 14:30 UTC, took 78m 04s, an estimated $16.04 of agent time.*

## The request

Ask (from the operator, through the orchestrator): the codebase's generator (FR-171) fails cleanly, on its own time, and is judged in one readable place.

The operator, 2026-12-11: "the bugs are our first priority", and "a" to folding in the split of `verify`. Every entry under "From run 20261203-021306-generate-command-2 (FR-171, a codebase's generate command)" in `docs/backlog.md` is in this run:
- the four warnings: `verify` (complexity 41, one function per stage); a step's next attempt counting the earlier attempt's generated files as its own change; a failed generator leaving what it half-wrote; the generator having no time limit of its own;
- the suggestions under `factory/driver.py`: compute `engine.reply_failure` once; say "could not be contained" one way; the `guard` event's `files` on a `generated_inside` failure; the two `read+edit` fragments in `prompt`;
- the hand-built ones: `factory/checks.py` `run_generator` returning the finished `CheckResult`; `factory/engine.py` `next_step` routing a `generate` failure on a `test_defect` verdict to `mend_tests`, and a check that could not be contained getting its own reason.
Leave out the `factory/config.py` tuple-list suggestion in that section: it is not about the generator.

Hand-built files this touches: `factory/engine.py` and `factory/checks.py`. Say in the plan exactly what each needs, as code; the orchestrator writes those edits by hand on main before approval, for the operator's review, and the build does not change them. `factory/workflows.py` and `.factory.toml` are not to change.

Measured by the orchestrator on main at 1b60510: the generator is used by target_c (`generate_command = "sh scripts/generate.sh"`, inputs `app/declaration.yaml`, outputs `app/migrations/`) and target_b. The tests that pin it today are `tests/test_generate.py` (refusals, when it runs, a write outside its outputs, a failure sent back, containment unavailable, what writers are told). The splitting of `verify` changes no behaviour: the existing tests are the measure for that half, and only the bugs get new tests.

Out of this run: every entry outside that section. The highest requirement number is FR-179.

## The dialogue

### Round 1

The analyst:

- Asked (Q577): The codebase's generator (generate_command, FR-171) is to get a time limit of its own instead of the step's whole limit (step_timeout_seconds, default 900). Which do you want? a) a new per-codebase setting in factory/config.py, default 300 seconds  b) a new per-codebase setting, default 120 seconds  c) a fixed 300 seconds in the factory, with no setting
  Answered by the operator: c
  Checked against the rulings: I read the change record specs/001-near-loop-factory/changes/2026-12-02-generate-command.md (proposed items 1–6 and the operator's 2026-12-02 ruling that generated files may be edited by hand), the run record docs/runs/20261203-021306-generate-command-2.md (line 29: 'a separate limit for the generator is a later tidy'; line 245: 'give it a limit of its own'), the backlog entry ('give the generator a time limit of its own instead of the step's whole doing.timeout'), and factory/config.py (only step_timeout_seconds = 900 exists). Each one says the limit must be separate. None says whether it is a setting or what its default is, and .factory.toml is not to change, so tomfactory runs on whatever default is chosen.
- Asked for a measurement (Q578): On target_c at its main head: run `sh scripts/generate.sh` once from the checkout's root with app/declaration.yaml as committed and app/migrations/ as committed, and record its wall-clock time in seconds. Then delete app/migrations/ and run it again, and record that time too, so the default limit can be set well above the slowest real run.
  Answered by the orchestrator: Measured 2026-12-11 on a fresh clone of target_c at bc19a15, environment set up with `uv sync`, the generator run with the network cut off (bwrap --unshare-net), as a factory run contains it. As committed: 0.87 s the first time, 0.32 s the second (exit 0). With app/migrations/ deleted: 0.31 s, exit 0, 31 files written.
- Asked for a measurement (Q579): On target_b at its main head: run its generate_command (as named in its .factory.toml) once from the checkout's root, and record its wall-clock time in seconds.
  Answered by the orchestrator: Measured 2026-12-11 on a fresh clone of target_b at 4305099 (`sh scripts/generate.sh`, which runs target_a's designer twice, the second with an ini copied from app.ini.example), set up with `uv sync`, the network cut off: 1.75 s the first time, 0.94 s the second, exit 0 both; it printed "nothing written: the declaration is as last generated". No database is reached: the designer only writes files.

The planner (aligned: yes; how much dialogue this needs: No dialogue: the operator set the scope on 2026-12-11 (every entry in one backlog section bar one, and "a" to splitting `verify`), the backlog entries name each fix, and the one open choice (the generator's default time limit) is settled as a stated assumption that announces itself if wrong.):

- Declined, with its reason: The backlog's "let the generator's Unavailable reach the same except" is met by one helper, `_uncontained`, called from two places, not one shared `except`: `tests/test_generate.py`'s uncontained test requires that `changes_allowed` still judges the step's own change after the generator could not be contained, so the guards must run between the two.

The architect:

- Blocking: Test 3 in tests/test_generate.py expects run.reason to name the command ("the codebase's generator, `python gen.py`, run after the build step, …"), but the planned hand-built factory/engine.py next_step timeout branch says "the codebase's generator, run after the build step, …" with no command, so the test can never pass and the builder may not change engine.py: build that reason from the check's note (which run_generator already writes with the command and limit), so the sentence has one home in factory/checks.py, or else change test 3's expected text to the engine's.
- A note for the planner: factory/driver.py generate: keep the step's own version of every file in after_agent, not only those under generate_outputs, so put_back means exactly 'as the agent left it' and does not depend on the generated_inside guard undoing everything whenever the generator writes outside its outputs.
- A note for the planner: factory/driver.py verify: the (ran, unrun) pair passed from _generator to _generated always has exactly one of the two set, which is the old contained=None signal under a new name; return one value (the generator's CheckResult, or a StepResult that already says it failed) so the stages read top to bottom.
- A note for the planner: factory/driver.py counted_from now reads the 'left' key of the earlier attempt's 'generated' event as well as step_start's 'dirty_before', so those event shapes are depended on by later attempts; name both keys as constants beside counted_from so renaming them cannot break a next attempt without anyone noticing.
- A note for the planner: factory/store.py's steps.failure CHECK spells out engine.FAILURES a second time; the v9 migration is right for this run, but the duplication belongs in the backlog.

The plan check:

- Blocking: Main stops passing its own test suite, so the run stops at `baseline`. The orchestrator commits the hand-built edits on main before approval, and the run restarts from main's head (FR-125). Its `baseline` step runs the existing suite, and with only the hand-built edits on main two things fail. (1) `tests/test_store.py:242` (`test_the_store_accepts_exactly_the_failure_kinds_the_rules_name`) requires the steps table's failure CHECK to equal `engine.FAILURES`; with 'uncontained' in FAILURES and no migration, it fails. (2) The new `checks.run_generator` reads `settings.generate_timeout_seconds`, which does not exist until the builder adds it, and returns a `CheckResult` that `driver.generate:189` still unpacks as three values. Either way, every whole-run test in `tests/test_generate.py` that reaches the generator raises. `baseline` then fails with 'the existing tests were already failing' and the run ends needs-me. Fix: the orchestrator's commit on main also carries (a) `_v9_uncontained_is_a_failure` in `factory/store.py`, (b) `generate_timeout_seconds` in `factory/config.py`, and (c) the minimal `driver.generate` change: `ran = checks.run_generator(context)`, the event built from `ran.exit_code`, and `ran` returned. The plan states that the full suite passes on main after that commit, takes those pieces off the builder's list and leaves the rest of the driver work to the builder.
- Blocking: Several planned tests pass before the build, and the `red` step will refuse them unless they are named. `red` runs the run's own test files alone (`red_command` in `.factory.toml`), and any new test that holds fails red unless it is in the test writer's `already_true` (FR-176, `checks._run_alone`). Because `engine.py` is changed by hand on main before the build, these pass at red: every row of test 6, including the `generate` + `test_defect` → `Run("build")` row; every row of test 7 (uncontained reason, generator timeout reason, plain timeout reason); test 2(b), which is a guard failure before the build too; and test 8, if the migration is moved to main as above. Fix: the plan names each of these as pinning behaviour already on main through the hand-built edits (or code that already exists, for 2b), and tells the test writer to list them in `already_true` with that reason. Better still, drop test 8: the existing exact-match test at `tests/test_store.py:242` already pins the CHECK against FAILURES.
- Blocking: Test 3 expects reason text that `next_step` never writes. The planned `next_step` timeout branch writes "the codebase's generator, run after the build step, was stopped at its time limit of 1 seconds" (message from `engine.failed(GENERATOR, ran, 1)` → '1 seconds'). Test 3 expects "the codebase's generator, `python gen.py`, run after the build step, …", but the command appears only in `run_generator`'s note, never in `run.reason`. Fix: change test 3's expected prefix to "the codebase's generator, run after the build step, was stopped at its time limit of 1 seconds".
- Blocking: Test 5's check case can never pass. In the case where the build's own test check raises `sandbox.Unavailable`, the generator has already run and passed, and written `out/spec.sql`. Nothing removes it: `put_back` runs only when the generator fails, and `keep_or_discard` discards only for advisory steps. So the existing assertion `git ls-files --others -- out == ''` (tests/test_generate.py:131) fails. Fix: assert nothing under `out/` only in the generator case; in the check case, assert the failure is `uncontained`, the reason says 'could not be contained' and `changes_allowed` was judged.
- Blocking: The `_v9` migration 'shaped like `_v4_question_is_a_failure`' will fail on every home. `_v4` renamed `steps_widened` to `steps`, and SQLite then stores the table's SQL as `CREATE TABLE "steps"` (quoted). `store.py:175` already says this for runs: 'quoted once renamed'. `_v4`'s `.replace("CREATE TABLE steps", …)` would then match nothing, so the migration would run `CREATE TABLE "steps"` again and fail with 'table steps already exists'. Fix: shape it like `_v8_a_request_may_wait_its_turn`. Replace `"'malformed','check','question')"` with `"'malformed','check','question','uncontained')"`, then `re.sub(r'^CREATE TABLE "?steps"?', "CREATE TABLE steps_widened", …)`, then copy, drop, rename, and recreate `steps_by_run`.
- A note for the planner: Test 1(b) holds only if the passing generator ('good') does not write `out/hand.sql`; say so in the test's setup (the existing GEN writes only `out/spec.sql`), or the agent's text is overwritten legitimately and the assertion fails after the build.
- A note for the planner: Test 1(a) and test 3 fail before the build only because the generator writes under `out/` before failing or sleeping; state that the time-limit generator writes `out/partial.sql` before its `sleep(5)`, or 'nothing under out/' is true before the build too.
- A note for the planner: Verified: `workspace.changed` treats a None baseline value and an absent `dirty()` entry as equal (`before.get(name) != after.get(name)`, workspace.py:253), so `left`'s None for a clean file merges into `dirty_before` correctly.
- A note for the planner: Verified: SQLite stores a renamed table's name quoted in `sqlite_master` (the code relies on it at store.py:175); this is the basis of the `_v9` blocking point.
- A note for the planner: Unverified and relied on by test 3: that `proc.run` kills the generator's process group at the time limit before `put_back` runs, so nothing is written after the files are put back; worth one sentence in the plan saying where that is already shown.
- A note for the planner: `specs/001-near-loop-factory/contracts/workflow.md` goes out of date: its rules table (rows 3 and 4, lines 157-158) and its FAILURES list (line 312) need the generator's timeout and the `uncontained` rule; and `contracts/run-store.md:75` needs the CHECK with 'uncontained'. The builder may write both.
- A note for the planner: README rule 7 says 'A judging step's verdict chooses its route'; add that a failed generator goes to the step's `on_fail` whatever its verdict, matching the FR-171 amendment.
- A note for the planner: `_generator` returns a pair, not `StepResult | None` as the plan says every stage does; say so in the plan so the builder does not force it into the common shape.
- A note for the planner: The `generate` docstring (driver.py:174-177) says it returns its outcome 'for verify to judge'; once `verify` calls it, reword it to say who calls it.

### Round 2

The analyst:

- nothing to raise

The planner (aligned: yes; how much dialogue this needs: No further dialogue: the operator set the scope on 2026-12-11 and answered the one open choice (Q577: c, a fixed limit), and every round-1 point names its fix, all taken below.):

- nothing to raise

The architect:

- A note for the planner: factory/driver.py `_generated`: pass the limit that was applied, not `engine.GENERATE_TIMEOUT_SECONDS`, to the timeout StepResult (e.g. `message=ran.note`), so a caller's override (S7; test 3's limit=1) is not recorded as '300 seconds' and the limit is said in one place (S9).
- A note for the planner: factory/engine.py `CheckResult.exit_code`: every `check` event stores `asdict(outcome)` (driver.py:317), so a field used by one check widens every stored check record; decide now, while the edit is hand-built, whether the generator's exit code belongs only in its note and the `generated` event (operator's ideal: explicit interfaces between layers).
- A note for the planner: tests/test_workflow.py test 7: its generator-timeout row pins the same reason text test 3 pins end to end; keep the reason in one of the two (S9: each behaviour tested once, at the level where it lives).

The plan check:

- Blocking: Test 7 breaks constitution S9 ('Each behaviour is tested once … Variations of one rule MUST be one parametrised test'). Its third row, a plain timeout giving 'the build step was stopped at its time limit of …', is already pinned by the `NEXT` row at tests/test_workflow.py:150. Its other two rows are more cases of the same `next_step` rule that `NEXT` already covers, and `NEXT`'s `ended(outcome, *words)` helper already checks the reason's words. Fix: drop test 7 as a separate test. Add its two new cases to `NEXT`, beside test 6's rows: a build that failed `uncontained` gives ended('needs-me', 'build', 'could not be judged'), and a build that timed out on a failed check named `generate` with note N gives ended('needs-me', 'after the build step', N). Keep them in `already_true`. Leave out the plain-timeout row, which line 150 already covers.
- A note for the planner: Verified by reading the source: `checks.CheckContext` is a dataclass (checks.py:27), so `replace(ctx, timeout=limit)` in the hand-built `run_generator` works.
- A note for the planner: Verified by reading the source: `engine.failed` returns a timeout's `StepResult` with `failed_check=outcome`, so the new branch's `_failed_on(result, GENERATOR)` sees the generator's check, and `note` (engine.py:269) is its sentence.
- A note for the planner: Verified by reading the source: with no earlier reports, `_taken` takes `test_defect`'s once-per-test route even when it names no tests, so test 6's second row really does go to `mend_tests` on main, as the plan says.
- A note for the planner: Verified by reading the source: `Workspace.discard` removes a file git does not track and resets a tracked one to HEAD, and `dirty()` lists deleted files. So `put_back` with `kept` from `contents(dirty())` puts an agent's deletion back as a deletion.
- A note for the planner: Test 3 relies on the sandboxed Python writing `out/partial.sql` within the 1-second limit. If a slow machine misses it, the test passes at `red` and red refuses it. Consider `limit=2` with a longer sleep (say 30 s, which is killed anyway) to leave a margin.
- A note for the planner: `_generated` passes `engine.GENERATE_TIMEOUT_SECONDS` to `engine.failed`, so the StepResult's message says '300 seconds' even when test 3 passes `limit=1`. Nothing reads it on this path, but it would be truer to leave the message empty here.
- A note for the planner: When the generator cannot be contained, the new `_generated` returns the `uncontained` StepResult without adding a check named `generate` to `done` or emitting its `check` event, which the current verify (driver.py:333-335) does. Add this to the plan's 'Where this differs' list, or keep the record.
- A note for the planner: `specs/001-near-loop-factory/data-model.md:88` also lists the failure kinds ('the list is `workflow.FAILURES`'). It is not in the builder's document list; add 'uncontained' there too.
- A note for the planner: `README.md:1135` says the sandbox 'has no limit on CPU or memory beyond the step's time limit'. Once the generator has its own limit, this reads better as 'beyond the time limit of what it runs'. It is a wording change only.

### Round 3

The analyst:

- nothing to raise

The planner (aligned: yes; how much dialogue this needs: No further dialogue: the operator set the scope on 2026-12-11 and answered the one open choice (Q577: c, a fixed limit), and every round-2 point names its fix and is taken below.):

- nothing to raise

The architect:

- A note for the planner: factory/driver.py: the `generated` event's kind is written in `generate` and will be read by `counted_from` as a bare string, the same coupling STARTED_FROM and GENERATOR_LEFT now name, so name it beside them (e.g. `GENERATED = "generated"`) and use it in both places, or renaming it silently breaks a next attempt's baseline (operator's ideal: explicit interfaces between layers).
- A note for the planner: factory/records.py `attempts_climbed`: its docstring lists the failures it leaves out in words ('an error of the agent program, a timeout or a question'); when the builder adds 'uncontained' to NOT_THE_WORK, add it to that sentence as well, or say 'any of NOT_THE_WORK', so the prose and the tuple do not drift apart (S9).

The plan check:

- Blocking: tests/test_sandbox.py:229 (`test_without_containment_the_tests_are_not_run_and_the_run_says_why`, FR-074) asserts `record(store, run, "baseline").failure == "error"` when the baseline check raises sandbox.Unavailable. After the build, `_own_checks` returns `_uncontained(...)`, failure 'uncontained', so this existing test fails at the `test` step. The builder may not change it, and the plan does not give tests/test_sandbox.py to the test writer, so the run cannot pass. Fix: the test writer changes line 229 to expect 'uncontained' and adds `"could not be contained" in run.reason`. It fails before the build because main still says 'error'. Add the change to 'Where this differs' (a check that cannot be contained, the baseline's included, is now 'uncontained', not 'error'; FR-074's 'names what is missing' still holds, because the reason ends with the sandbox's message). That test then pins 'a step's own check that cannot be contained fails as uncontained', so test 5's `tests_pass` case tests the same rule a second time, which constitution S9 forbids ('Each behaviour is tested once'). Drop that case: test 5 keeps only the generator case, and the refusals table's row 'A step's own check could not be contained' points to the test_sandbox.py test.
- A note for the planner: pytest numbers each object parameter by its index (e.g. `test_what_follows_a_step[build-result12-attempts12-expected12]`), so new NEXT rows inserted in the middle renumber the existing rows after them. Red would then see those rows as new tests that already pass, and refuse them unless they are listed. Append the four rows at the end of NEXT, or have `already_true` name `test_what_follows_a_step` followed by words, which `checks._unnamed` reads as covering every case.
- A note for the planner: Verified by reading tests/test_dialogue.py:425 and store.py: homes built from BASE with user_version set to 4 or 5 run `_v9` on a table that was never renamed, so its SQL is unquoted `CREATE TABLE steps`. The regex's optional quotes match it, and the `.replace` finds nothing and changes nothing, as `_v6`–`_v8` already do.
- A note for the planner: Verified by reading driver.py:321-324: a `guard` event is written only when a guard fails, so test 2(a)'s 'no guard event' fails before the build (attempt 2 counts tests/generated/spec.sql as its own change) and holds after it.
- A note for the planner: Verified by reading workspace.py:60: `dirty()` uses `--untracked-files=all`, so `contents`/`put_back` see a new file such as out/hand.sql by its own name, not as the folder out/.
- A note for the planner: Verified by reading engine.py and the hand-built branch: on main, test 3's reason and failure already hold, because `next_step` uses the generator's note. Test 3 fails at red only through the uncommitted out/partial.sql, so the plan's statement that the generator writes it before sleeping is what keeps test 3 red.
- A note for the planner: Verified: FR-109's list of failures that count as 'work found wanting' (a failed check, wrong shape, guard, sent back) does not include containment, so adding 'uncontained' to NOT_THE_WORK matches the spec as written.
- A note for the planner: When the test writer makes test 5 a single, non-parametrised generator case again, its test ID matches the old test's. That makes no difference at red: it fails before the build either way, because main records 'error'.

The factory:

- Asked (Q580): The agents have raised blocking points for 2 rounds without settling them among themselves:
- the plan check: tests/test_sandbox.py:229 (`test_without_containment_the_tests_are_not_run_and_the_run_says_why`, FR-074) asserts `record(store, run, "baseline").failure == "error"` when the baseline check raises sandbox.Unavailable. After the build, `_own_checks` returns `_uncontained(...)`, failure 'uncontained', so this existing test fails at the `test` step. The builder may not change it, and the plan does not give tests/test_sandbox.py to the test writer, so the run cannot pass. Fix: the test writer changes line 229 to expect 'uncontained' and adds `"could not be contained" in run.reason`. It fails before the build because main still says 'error'. Add the change to 'Where this differs' (a check that cannot be contained, the baseline's included, is now 'uncontained', not 'error'; FR-074's 'names what is missing' still holds, because the reason ends with the sandbox's message). That test then pins 'a step's own check that cannot be contained fails as uncontained', so test 5's `tests_pass` case tests the same rule a second time, which constitution S9 forbids ('Each behaviour is tested once'). Drop that case: test 5 keeps only the generator case, and the refusals table's row 'A step's own check could not be contained' points to the test_sandbox.py test.
What should they do?
  Answered by the operator: a) take the plan check's points as written

### Round 4

The analyst:

- nothing to raise

The planner (aligned: yes; how much dialogue this needs: No further dialogue: the operator set the scope on 2026-12-11, answered the one open choice (Q577: c, a fixed limit) and settled the one point the agents kept raising (Q580: a, take the plan check's points as written), and every round-3 note is taken below.):

- nothing to raise

The architect:

- A note for the planner: factory/engine.py next_step: the advisory branch (line 276) comes before the new `uncontained` branch, so an advisory step whose check could not be contained goes on to on_pass and the run says nothing about it; today's `error` does the same, so this is not a regression. I will put it in the backlog after the build, so it does not widen this run (operator's ideal: loud over silent).

The plan check:

- A note for the planner: Verified by reading tests/test_sandbox.py:222-230 and engine.py:276-281: the baseline's `tests_pass` raising Unavailable goes to the new `uncontained` branch (after the advisory early return, so an advisory step still goes on), and the reason 'the baseline step's work could not be judged: the tests_pass check could not be contained, so it was not run: <sandbox message>' keeps line 228's 'cannot contain' and 'Permission denied' and holds the new 'could not be contained'.
- A note for the planner: Verified by grep: only tests/test_sandbox.py:229 and tests/test_generate.py:127 expect failure 'error' for a check that could not be contained, and the plan changes both, so no other existing test breaks at the `test` step.
- A note for the planner: Verified by reading engine.py:191-199: `envelope_valid` is one of the step's own checks (`checks_for`), not in `checks.ALWAYS`, so test 2's malformed first attempt fails as `malformed` and is reworked with nothing undone, which is what 2(a) needs.
- A note for the planner: Verified by reading checks.py:79-88 and 115: `PROTECTED`, `under` and `hand_built` are all already in scope in checks.py, so the hand-built `generated_outside` can be lifted from `generated_inside` as written.
- A note for the planner: Verified by reading engine.py:50: `CheckResult.contained` defaults to None, so on main (before the build) the unchanged `verify`'s `ran.contained is None` test still tells the uncontained case apart from the new `run_generator` result, which sets `{"network": False}`.
- A note for the planner: The hand-built engine.py edit should also reword `StepResult.message`'s comment (engine.py:66, 'the agent program's message, for "error"'): after this run it carries the timeout's and the uncontained failure's words too, and the builder may not touch engine.py.
- A note for the planner: Test 3's monkeypatch must capture the real `checks.run_generator` before replacing it (e.g. `real = checks.run_generator; monkeypatch.setattr(checks, 'run_generator', lambda ctx: real(ctx, limit=2))`), or the wrapper calls itself; worth one clause in the test's setup.

The planner proposed plan version 1; it was agreed, and approved.

Re-checked against the codebase at 8ff182d889, which had moved: accept; found: nothing.

## The approved plan (version 1)

### The codebase's generator fails cleanly, on its own time, and is judged in one readable place (FR-171)

#### Rulings applied

- **The operator, 2026-12-11** (this run's ask): "the bugs are our first priority", and "a" to folding in the split of `verify`. This run takes every entry under "From run 20261203-021306-generate-command-2 (FR-171, a codebase's generate command)" in `docs/backlog.md` except the `factory/config.py` tuple-list one.
- **The operator, 2026-12-11, Q577 answered "c"** (this run's dialogue, round 1): the generator gets **a fixed 300 seconds in the factory, with no setting**.
  - It is `engine.GENERATE_TIMEOUT_SECONDS = 300`, a constant, not a `TargetConfig` field.
  - The measured runs take 0.31–1.75 s (Q578, Q579), so 300 s is far above any real one.
  - If the limit is wrong, the failure is loud: the run ends needs-me and says the generator was stopped at its time limit.
  - S7 (room to override): the constant is a keyword default, `checks.run_generator(ctx, limit=GENERATE_TIMEOUT_SECONDS)`, so a caller (test 3 among them) can pass its own limit. By the operator's choice, it cannot be set per codebase.
- **The operator, 2026-12-11, Q580 answered "a"** (this run's dialogue, round 3): the plan check's points are taken as written.
  - A check that cannot be contained, the baseline's included, now fails as `uncontained`.
  - The test writer changes `tests/test_sandbox.py:229` to expect it.
  - Test 5 keeps only the generator case.
- **The operator, 2026-12-02, "a"** (`specs/001-near-loop-factory/changes/2026-12-02-generate-command.md`, "Decided by the operator"): a generated file may still be edited by hand. This ruling applies whole to both fixes that touch generated files:
  - when a failed generator's files are put back, the step's own edits stay exactly as the agent left them;
  - on a next attempt in a row, a file the earlier generator left stops counting as the step's change only while it is exactly as the generator left it. A hand edit is still judged by `changes_allowed` (test 2b).
- **The operator, 2026-11-24 and 2026-11-26** (the planner's brief): ask only questions that would halt the plan, and plan only what is in front of it. Below `driver.py` the plan reads only:
  - `workspace.py`, for two file operations;
  - `store.py`, whose `CHECK` lists every failure kind;
  - `proc.py`, to confirm that a timed-out generator is killed before its files are put back. It is: `proc.run` starts the child with `start_new_session=True` (proc.py:41) and kills its process group with `os.killpg` (proc.py:92) before it returns.

#### Assumption

A generator that hits its time limit still ends the run needs-me, as any timeout does today. Only its limit and its words change; the backlog asks for no new route.

#### On main before approval

The orchestrator writes these by hand, and the build does not change `engine.py`, `checks.py` or `store.py`.

The run restarts from main's head (FR-125), and its `baseline` step runs the existing suite. So this commit carries everything that suite needs to keep passing:

- the two hand-built files;
- the store's migration;
- the minimal change to `driver.generate`.

After this commit the full suite passes on main. The builder does the rest of `driver.py`.

##### `factory/engine.py`

```python
FAILURES = ("timeout", "error", "guard", "malformed", "check", "question", "uncontained")     # how a step can fail
GENERATOR = "generate"              # the check a codebase's generator's outcome is recorded as (FR-171)
GENERATE_TIMEOUT_SECONDS = 300      # the generator's own time limit, apart from the step's (FR-171; the operator, Q577)
```

In `CheckResult`, after `known`:

```python
    exit_code: int | None = None    # a check that runs a command: how it exited; None if it hit its time limit
```

The architect asked in round 2 whether this should be a field. It is, because:

- the existing test at `tests/test_generate.py:115` reads the `generated` event's `exit_code`;
- the backlog asks that `run_generator` return the finished `CheckResult`, so the driver has no other interface to read the exit code from.

The cost is one nullable key in each stored check record. It is None for every check but the generator.

In `next_step`, replace the `timeout` branch, and add an `uncontained` branch before the `error` branch:

```python
    if result.failure == "timeout":
        if _failed_on(result, GENERATOR):       # its note names the command and the limit it was given
            return End("needs-me", f"after the {step.name} step, {note}")
        return End("needs-me", f"the {step.name} step was stopped at its time limit of {result.message}")
    if result.failure == "uncontained":
        return End("needs-me", f"the {step.name} step's work could not be judged: {result.message}")
```

In the `check` branch, replace the `route = ...` line:

```python
        # a judging step's verdict says where; it never judged the codebase's generator, whose failure is the step's own
        verdict = None if _failed_on(result, GENERATOR) else result.verdict
        route = step.routes.get(verdict) or step.on_fail
```

After `_taken`:

```python
def _failed_on(result, check) -> bool:
    """Was it this check whose failure ended the step?"""
    return result.failed_check is not None and result.failed_check.name == check
```

##### `factory/checks.py`

Change the import to `from factory.engine import ACCEPT, ALREADY_TRUE_FROM, GENERATE_TIMEOUT_SECONDS, GENERATOR, KNOWN_TESTS_FROM, CheckResult, verdicts`.

Replace `run_generator` with:

```python
def run_generator(ctx, limit=GENERATE_TIMEOUT_SECONDS) -> CheckResult:
    """Run the codebase's generator in the checkout (FR-171), contained as its tests are: its tools, never the network,
    its home read-only, within its own time limit, not the step's. The environment the run's baseline set up is
    already in the checkout. Returns its outcome, the check named GENERATOR; its note is the one sentence a person
    reads about how it went. Raises sandbox.Unavailable, running nothing, if it cannot be contained."""
    settings = ctx.target_config
    done, output = _contained(replace(ctx, timeout=limit), config.generate_argv(settings), False)
    command = f"the codebase's generator, `{settings.generate_command}`,"
    exit_code = None if done.timed_out else done.exit_code
    if done.timed_out:
        note = f"{command} was stopped at its time limit of {limit:g} seconds"
    elif exit_code != 0:
        note = _said(f"{command} exited {exit_code}", output)
    else:
        note = f"{command} exited 0"
    return CheckResult(exit_code == 0, note, output=output, timed_out=done.timed_out, contained={"network": False},
                       exit_code=exit_code, name=GENERATOR)
```

Give the guard's finding one home, used by the check and by the driver's `guard` event:

```python
def generated_outside(ctx) -> list[str]:
    """The files the codebase's generator changed that it may not: outside its generate_outputs, or ones no step may
    change (FR-170)."""
    settings = ctx.target_config
    return sorted(name for name in ctx.generated
                  if not under(name, settings.generate_outputs) or under(name, settings.hand_built) or name in PROTECTED)
```

In `generated_inside`, replace the `outside = sorted(...)` expression with `outside = generated_outside(ctx)`. Its note and its result stay as they are.

##### `factory/store.py` (on main, so `tests/test_store.py:242` still passes)

Add `_v9_uncontained_is_a_failure` and append it to `MIGRATIONS`. It is shaped like `_v8_a_request_may_wait_its_turn`, not `_v4`, because a renamed table's SQL is stored as `CREATE TABLE "steps"`, quoted.

```python
def _v9_uncontained_is_a_failure(db) -> None:
    """A check or a generator that could not be contained fails its step as such (FR-171)."""
    made = db.execute("SELECT sql FROM sqlite_master WHERE name = 'steps'").fetchone()["sql"]
    widened = made.replace("'malformed','check','question')", "'malformed','check','question','uncontained')")
    widened = re.sub(r'^CREATE TABLE "?steps"?', "CREATE TABLE steps_widened", widened)     # quoted once renamed
    db.execute(widened)
    db.execute("INSERT INTO steps_widened SELECT * FROM steps")
    db.execute("DROP TABLE steps")
    db.execute("ALTER TABLE steps_widened RENAME TO steps")
    db.execute("CREATE INDEX IF NOT EXISTS steps_by_run ON steps (run_id, id)")
```

There is no new store test; the existing tests are the measure:

- `tests/test_store.py:222` brings a version-2 home through every migration;
- `tests/test_store.py:242` pins the CHECK to `engine.FAILURES` exactly.

##### `factory/driver.py`: the minimal `generate` change (on main)

In `generate`, replace everything from `exit_code, output, contained = checks.run_generator(context)` to the end with:

```python
        ran = checks.run_generator(context)
    except sandbox.Unavailable as refused:          # unchanged
        return CheckResult(False, f"the codebase's generator was not run: it could not be contained: {refused}",
                           name="generate")
    context.generated = workspace.changed(after_agent, doing.checkout.dirty())
    files = sorted(context.generated)
    doing.emit("generated", f"{ran.note}; it wrote: {', '.join(files) or 'nothing'}",
               {"exit_code": ran.exit_code, "files": files})
    return ran
```

`verify` is unchanged on main.

#### What the build changes (builder)

##### `factory/records.py`

- Set `NOT_THE_WORK = ("error", "timeout", "question", "uncontained")`. A failure to contain says nothing about the model's work, so no stronger model is tried (FR-109).
- In `attempts_climbed`'s docstring, replace the list in words ("an error of the agent program, a timeout or a question") with "any of `NOT_THE_WORK`", so the prose and the tuple cannot drift apart (S9).

##### `factory/workspace.py`

Add two methods to `Workspace`, next to `discard`:

- `contents(names) -> dict[str, bytes | None]`: each file's bytes, or None where the file does not exist.
- `put_back(names, kept)`: for each name in `kept`, write `kept[name]` back, or delete the file where that is None. For any other name, `discard([name])`.

##### `factory/driver.py`

**Three constants beside `counted_from`.** They name the event kind and the keys that a later attempt depends on, and they are used wherever those events are written or read:

```python
STARTED_FROM = "dirty_before"   # step_start's key: the files as they stood when the step's row began (FR-108)
GENERATED = "generated"         # the event the codebase's generator's run is recorded as (FR-171)
GENERATOR_LEFT = "left"         # GENERATED's key: each file as the generator left it, None where clean (FR-171)
```

`recorded` writes `STARTED_FROM`. `generate` emits `GENERATED` with `GENERATOR_LEFT`. `counted_from` reads all three.

**`run_step`**

- It computes `went = engine.reply_failure(reply, doing.checkout.path, doing.timeout) if reply else StepResult(True)` once.
- It calls `result, done, changed = verify(doing, context, went)`, and no longer calls `generate` itself.

**`generate(doing, went, context) -> CheckResult | None`**

Its docstring becomes "Called by verify, first, so that the guards judge what it wrote …". It raises `sandbox.Unavailable` and does not catch it.

1. **When it runs:** as today, but it reads `went.passed` and `context.envelope` instead of calling `reply_failure`.
2. **Before running:** `after_agent = checkout.dirty()`, then `kept = checkout.contents(after_agent)`. Every file the agent left is kept, so "put back" means exactly "as the agent left it".
3. **Running:** `ran = checks.run_generator(context)`, then `context.generated` is set as today.
4. **If `ran` failed:** `checkout.put_back(context.generated, kept)`. What the generator half-wrote is removed and the step's own edits stay. `context.generated` is left as it was, so FR-170's guard still judges what the generator touched.
5. **The `GENERATED` event:**
   - its summary is `ran.note` followed by "; it wrote: …";
   - its payload is `{"exit_code": ran.exit_code, "files": files, GENERATOR_LEFT: left}`, where `left` maps each generated file to its `dirty()` digest after the generator ran (None where clean);
   - `left` is `{}` when the generator failed and its files were put back.
6. **It returns** `ran`.

**`counted_from`**

When it carries a row on from the earlier attempt, it returns `{**payload[STARTED_FROM], **left}`, where:

- `left` is the `GENERATOR_LEFT` of the earlier attempt's `GENERATED` event, read with `store.query("events", {"run_id": run.id, "step_id": earlier[-1].id, "kind": GENERATED})`, or `{}` when there is none;
- a generated file then counts as the step's change only where it differs from how the generator left it (ruling "a");
- each attempt's `step_start` records the merged baseline, so a longer row carries it on.

**`verify(doing, context, went)`, one function per stage**

Each stage takes `(doing, context, done)` and whatever else it needs, and returns `StepResult | None`, with two exceptions:

- `_generator` returns `CheckResult | StepResult | None`: one value, not a pair;
- `_smells` returns nothing.

```python
def verify(doing, context, went):
    """...Returns (how the step went, every check's result, the files it and the generator changed)."""
    done = []
    ran = _generator(doing, went, context)          # first: the guards judge what it wrote
    guarded = _guards(doing, context, done)         # always: a change that may not stay is undone
    agent_failed = None if went.passed else went
    result = agent_failed or guarded or _question(doing, context, done)
    generated = _generated(doing, ran, done)        # recorded whenever it ran, as today
    result = result or generated or _own_checks(doing, context, done) or StepResult(True)
    if result.passed:
        _smells(doing, context, done)
    if doing.step.routes and isinstance(context.envelope, dict):
        ...                                         # verdict and named, stamped as today
    return result, done, context.changed | context.generated
```

The stages:

1. **`_generator(doing, went, context)`** returns `generate(doing, went, context)`. On `sandbox.Unavailable` it returns `_uncontained("the codebase's generator", refused)`.
2. **`_guards(doing, context, done)`** runs `checks.ALWAYS`, emits each `guard` event, and returns the first guard failure. The event's `files` are `checks.generated_outside(context)` for `generated_inside`, and `sorted(context.changed)` for any other guard.
3. **`_question(doing, context, done)`** is as today.
4. **`_generated(doing, ran, done)`**:
   - if `ran` is not a `CheckResult` (it is None, or the `uncontained` StepResult), it returns `ran`;
   - otherwise it appends `ran` to `done` and emits its `check` event, then returns None if `ran` passed, and otherwise:

   ```python
   failure = "timeout" if ran.timed_out else "check"     # never malformed: the generator is not the reply's shape
   return StepResult(False, failure, ran, message=ran.note)  # the note names the limit it was given (FR-171)
   ```

   This replaces `engine.failed(..., doing.timeout)`, which would put the step's limit in the message even when a caller passed its own.
5. **`_own_checks(doing, context, done)`** is as today, but on `sandbox.Unavailable` it returns `_uncontained(f"the {name} check", refused)`. This covers the baseline's `tests_pass` too.
6. **`_smells(doing, context, done)`** is as today.

**One way to say "could not be contained":**

```python
def _uncontained(what, refused) -> StepResult:
    return StepResult(False, "uncontained", message=f"{what} could not be contained, so it was not run: {refused}")
```

The `contained=None` sentinel goes. Because the guards run between `_generator` and `_generated`, the step's own change is still judged when the generator could not be contained.

**`prompt`**

One `if step.capabilities == "read+edit":` holds the `deleting` fragment. Inside it, `if settings.generate_command:` adds the `generating` fragment.

##### Documents (builder)

**`specs/001-near-loop-factory/spec.md`**: append to FR-171, before its *(Added …)* note:

> A generator that fails or hits its time limit MUST have what it wrote put back, the step's own edits kept as the agent left them. It MUST run within its own time limit, 300 seconds, apart from the step's, and a run it stops MUST say the generator was stopped. Files it left on an earlier attempt in a row MUST NOT count as the step's own change on the next attempt unless the step edits them. A failed generator MUST send the step back by its `on_fail` whatever the step's verdict. A check or a generator that cannot be contained MUST fail the step as `uncontained`, and the run MUST say it could not be contained. *(Amended 2026-12-11, run 20261211-143033-generator-fails-cleanly.)*

**`specs/001-near-loop-factory/contracts/workflow.md`**:

- In the rules table, row 3 becomes "The step, or the codebase's generator after it, timed out", and names the generator's own limit.
- After row 3, add: "A check or the generator could not be contained → `End(\"needs-me\")`, saying so."
- Row 6 adds: "a failed generator → the entry's `on_fail`, whatever its verdict".
- The FAILURES line (line 312) adds `uncontained`.

**`specs/001-near-loop-factory/contracts/run-store.md:75`**: the CHECK gains `'uncontained'`.

**`specs/001-near-loop-factory/data-model.md:88`**: the list of failure kinds gains `uncontained`.

**`README.md`**:

- In "What happens after each step":
  - rule 4 becomes "The step, or the codebase's generator after it, ran past its time limit → **needs-me**.";
  - after it, add "A check, or the generator, could not be contained, so it was not run → **needs-me**.";
  - the rule on a step's own checks adds "A failed generator sends the step back by its entry's `on_fail`, whatever its verdict.";
  - renumber the rules, and "Eight rules" becomes "Nine rules".
- At line 1135, "beyond the step's time limit" becomes "beyond the time limit of what it runs".

**`CHANGELOG.md`** (documenter): one entry for the fixes.

#### Where this differs from what it carries over

- **The generator's time limit** is 300 s, fixed in the factory, instead of the step's `doing.timeout`.
- **The generator's note** is one sentence, written in `checks.run_generator`, that names the command. It no longer lists the files; the `generated` event still does.
- **A run stopped by the generator** reads "after the build step, the codebase's generator, `…`, was stopped at its time limit of 300 seconds". The step's `message` is that same note, so it names the limit actually given.
- **A check that cannot be contained, the baseline's included,** fails as the new failure `uncontained`, no longer `error` with "the agent program failed during…" (Q580).
  - Two existing tests change their expectation because the ask changes this behaviour; no requirement is weakened:
    - `tests/test_sandbox.py::test_without_containment_the_tests_are_not_run_and_the_run_says_why` (line 229);
    - `tests/test_generate.py::test_a_generator_that_cannot_be_contained_is_not_run_and_the_step_fails`.
  - FR-074's "names what is missing" still holds: the reason ends with the sandbox's own message, so line 228's "cannot contain" and "Permission denied" still hold.
- **A generator that could not be contained** is no longer recorded as a failed `generate` check with its own `check` event, because no check ran. The step's failure, `uncontained`, and its message are now the record.
- **A `generate` failure** no longer follows a verdict's route.
- **The `guard` event for `generated_inside`** lists only the files that broke the rule.
- **Unchanged:** splitting `verify` and moving `generate` into it change no order, no result and no event beyond those listed here. The `done` list keeps its order: guards, question, generator, own checks, smells.

#### Tests (test writer)

Each new or changed test is marked `@pytest.mark.fr("FR-171")`; FR-170 is added where it is the guard, and FR-074 stays where it is.

##### `tests/test_generate.py`

Add a failing generator, `HALF`, beside `GEN`:

- on spec `bad`, it writes `out/partial.sql`, overwrites `out/hand.sql` with `-- generated`, prints `bad spec` and exits 1;
- otherwise it does what `GEN` does: it writes only `out/spec.sql`, never `out/hand.sql`.

**1. A failed generator's files are put back, and the step's hand edits are kept.**

- Setup: `codebase(HALF)`.
- Attempt 1: `build({"spec.txt": "bad\n", "out/hand.sql": "-- by hand\n"})`.
- Attempt 2: `build({"spec.txt": "good\n"})`.
- Assert:
  - the run is accepted;
  - `out/partial.sql` is not on the branch;
  - `out/hand.sql` on the branch is `-- by hand`;
  - the first `generated` event's `left` is `{}`.

**2. A step's next attempt does not count the earlier generator's files as its own.**

- Setup: the generator writes `tests/generated/spec.sql`, and `generate_outputs = ["tests/generated/"]`, so the builder may not change those files by hand.
- Attempt 1 changes `spec.txt` and replies with a malformed envelope (`{"summary": "x"}`), so `envelope_valid` sends the build back in a row after the generator has run and passed.
- Attempt 2 gives a valid reply, parametrised:
  - (a) it changes only `hello.py` → the run is accepted, and there is no `guard` event;
  - (b) it also edits `tests/generated/spec.sql` by hand → the build fails `guard` (ruling "a").

**3. The generator has its own time limit.**

- Setup: the generator writes `out/partial.sql`, then sleeps 30 s, and is killed at its limit.
- `checks.run_generator` is monkeypatched to call the real one with `limit=2`, which leaves a margin to write the file first. The step's limit stays large.
- Assert:
  - the build's failure is `timeout`;
  - `"was stopped at its time limit of 2 seconds" in run.reason`;
  - `git ls-files --others -- out` in the checkout is empty.

**4. The existing stray-file test, strengthened:** the `guard` event's `files == ["stray.txt"]`, and the allowed `out/spec.sql` is not listed.

**5. The existing uncontained test, changed** (a single, unparametrised case, as it is today). `checks.run_generator` is monkeypatched to raise `sandbox.Unavailable`. Assert:

- the build fails `uncontained`;
- `"could not be contained" in run.reason` and `"agent program failed" not in run.reason`;
- `changes_allowed` is among the build's checks;
- nothing is under `out/`, on the branch or uncommitted.

##### `tests/test_sandbox.py`

Change `test_without_containment_the_tests_are_not_run_and_the_run_says_why` (FR-074, with FR-171 added):

- line 229 expects `record(store, run, "baseline").failure == "uncontained"`;
- add `assert "could not be contained" in run.reason`.

This is the one test of "a step's own check that cannot be contained fails as `uncontained`" (S9).

##### `tests/test_workflow.py`: four new rows in the parametrised `NEXT` table

Append the rows at the end of `NEXT`, after its last row (before line 158), so the existing rows keep their pytest IDs. Add `@pytest.mark.fr("FR-171")` to `test_what_follows_a_step`. There is no separate test, so each rule of `next_step` is tested once (S9).

1. `("build", StepResult(False, "check", CheckResult(False, "gen exited 1", name="generate"), verdict="test_defect"), {}, Run("build"))`: a failed generator goes to `on_fail`, whatever the verdict.
2. The same row with another check's name → `Run("mend_tests")`, as today.
3. `("build", StepResult(False, "uncontained", message="the tests_pass check could not be contained, …"), {}, ended("needs-me", "build", "could not be judged"))`.
4. `("build", StepResult(False, "timeout", CheckResult(False, N, timed_out=True, name="generate"), message=N), {}, ended("needs-me", "after the build step", N))`, where N is a note string.

The plain timeout is already pinned by the row at `tests/test_workflow.py:150`, so it gets no new row.

##### Already true at `red`

List these in the test writer's `already_true` (FR-176). Each pins behaviour already on main before the build, either through the hand-built `engine.py` or because it holds today:

- the four new `NEXT` rows above;
- test 2(b): a hand edit to a generated file under `tests/` is a guard failure today too.

The `verify` split, the `prompt` change and computing `reply_failure` once change no behaviour. The existing suite, the whole of `tests/test_generate.py` among it, is their measure.

#### Refusals and their tests

| Refusal | Test |
|---|---|
| The generator could not be contained, so it was not run | 5, NEXT row 3 |
| A step's own check could not be contained, so it was not run | `tests/test_sandbox.py::test_without_containment_the_tests_are_not_run_and_the_run_says_why` |
| The generator ran past its own limit | 3, NEXT row 4 |
| The generator wrote outside its outputs | 4 |
| On a next attempt, a hand edit to a generated file the step may not change | 2b |
| A failed generator does not follow a verdict's route | NEXT rows 1–2 |

#### Who writes what

| Who | Files |
|---|---|
| orchestrator, on main before approval | `factory/engine.py`, `factory/checks.py`, `factory/store.py` (`_v9`), `factory/driver.py` (the minimal `generate` change only) |
| test writer | `tests/test_generate.py`, `tests/test_workflow.py`, `tests/test_sandbox.py` |
| builder | `factory/driver.py` (the rest), `factory/records.py`, `factory/workspace.py`, `specs/001-near-loop-factory/spec.md` (FR-171), `specs/001-near-loop-factory/contracts/workflow.md`, `specs/001-near-loop-factory/contracts/run-store.md`, `specs/001-near-loop-factory/data-model.md`, `README.md` |
| documenter | `CHANGELOG.md` |
| architect | `docs/backlog.md` |

No build step changes `factory/engine.py`, `factory/checks.py`, `factory/store.py`, `factory/config.py`, `factory/workflows.py` or `.factory.toml`. Nothing is deleted.

#### Backlog (the architect alone changes it)

The architect closes these entries, moving each to the closed entries with this run named:

- "`factory/driver.py` `verify` (complexity 41): split it into one function per stage (guards, question, generator, own checks, smells), each returning a `StepResult` or None; …"
- "`factory/driver.py` `generate`: when a step may change a generate input but not `generate_outputs`, its next attempt in a row counts the earlier generated files as its own change and fails as a guard; …"
- "`factory/driver.py` `generate`: a failed generator leaves what it half-wrote for the next attempt, which runs over it; …"
- "`factory/driver.py` `generate`: give the generator a time limit of its own instead of the step's whole `doing.timeout`, …"
- "`factory/driver.py`: compute `engine.reply_failure` once in `run_step` and pass it to `generate` and `verify`; …"
- "`factory/driver.py` `generate`/`verify`: say \"could not be contained\" one way; …"
- "`factory/driver.py` `verify`: when `generated_inside` fails, put only the files outside `generate_outputs` in the `guard` event's `files`, …"
- "`factory/driver.py` `prompt`: put the `deleting` and `generating` fragments under one `if step.capabilities == \"read+edit\"`; …"
- "`factory/checks.py` `run_generator`: return the finished `CheckResult` named `generate` …"
- "`factory/engine.py` `next_step`: a `generate` failure on a build whose verdict is `test_defect` follows `build`'s route to `mend_tests`, …"
- "`factory/engine.py` `next_step`: give a check that could not be contained its own reason instead of \"the agent program failed during the X step\", …"

The architect adds one open entry: "`factory/store.py`: the `steps.failure` CHECK spells out `engine.FAILURES` a second time, and each new failure kind needs a migration; derive it, or say why not."

Left open, by the operator's ask: "`factory/config.py` `read_target_config`: derive the tuple-conversion list from the `TargetConfig` fields typed `tuple` …".

#### Left for the operator at merge

Nothing outside the writable paths goes out of date. The change record `specs/001-near-loop-factory/changes/2026-12-02-generate-command.md` describes the first version and stays as history.

## The estimate

Five steps after approval: test writer, red, builder, test/review, and documenter with architect. The change is middling: about 150 lines in driver.py (mostly moved, in the verify split), about 20 in workspace.py and records.py, three test files, and five documents; the hand-built edits are done before the build. About 30–40 minutes of steps and $8–12, between runs 219 ($9.49) and 217 ($16.62), because the driver split and two whole-run tests with real generators take more than run 221's follow-up.

Beside it, from the factory's own records, the last 5 runs of this kind on this codebase that were accepted:

- Run 221 (accepted, 2026-12-11): 23 minutes of steps, $5.31
- Run 219 (accepted, 2026-12-11): 31 minutes of steps, $9.49
- Run 217 (accepted, 2026-12-10): 51 minutes of steps, $16.62
- Run 202 (accepted, 2026-12-04): 21 minutes of steps, $4.08
- Run 201 (accepted, 2026-12-03): 25 minutes of steps, $6.41

## Notes raised on this plan, not taken into it

Notes never hold the dialogue open; the plan above is what is built. Reply with any you want taken.

- the architect: factory/engine.py next_step: the advisory branch (line 276) comes before the new `uncontained` branch, so an advisory step whose check could not be contained goes on to on_pass and the run says nothing about it; today's `error` does the same, so this is not a regression. I will put it in the backlog after the build, so it does not widen this run (operator's ideal: loud over silent).
- the plan check: Verified by reading tests/test_sandbox.py:222-230 and engine.py:276-281: the baseline's `tests_pass` raising Unavailable goes to the new `uncontained` branch (after the advisory early return, so an advisory step still goes on), and the reason 'the baseline step's work could not be judged: the tests_pass check could not be contained, so it was not run: <sandbox message>' keeps line 228's 'cannot contain' and 'Permission denied' and holds the new 'could not be contained'.
- the plan check: Verified by grep: only tests/test_sandbox.py:229 and tests/test_generate.py:127 expect failure 'error' for a check that could not be contained, and the plan changes both, so no other existing test breaks at the `test` step.
- the plan check: Verified by reading engine.py:191-199: `envelope_valid` is one of the step's own checks (`checks_for`), not in `checks.ALWAYS`, so test 2's malformed first attempt fails as `malformed` and is reworked with nothing undone, which is what 2(a) needs.
- the plan check: Verified by reading checks.py:79-88 and 115: `PROTECTED`, `under` and `hand_built` are all already in scope in checks.py, so the hand-built `generated_outside` can be lifted from `generated_inside` as written.
- the plan check: Verified by reading engine.py:50: `CheckResult.contained` defaults to None, so on main (before the build) the unchanged `verify`'s `ran.contained is None` test still tells the uncontained case apart from the new `run_generator` result, which sets `{"network": False}`.
- the plan check: The hand-built engine.py edit should also reword `StepResult.message`'s comment (engine.py:66, 'the agent program's message, for "error"'): after this run it carries the timeout's and the uncontained failure's words too, and the builder may not touch engine.py.
- the plan check: Test 3's monkeypatch must capture the real `checks.run_generator` before replacing it (e.g. `real = checks.run_generator; monkeypatch.setattr(checks, 'run_generator', lambda ctx: real(ctx, limit=2))`), or the wrapper calls itself; worth one clause in the test's setup.

## How it follows the ideals

- Well-defined layers with explicit interfaces: next_step owns the route, run_generator owns the generator's sentence and result, workspace owns putting files back, and the event kind and keys a later attempt reads (GENERATED, STARTED_FROM, GENERATOR_LEFT) are named constants beside counted_from.
- Readable top to bottom: verify becomes a short sequence of named stages that each return one value, with no (ran, unrun) pair or contained=None sentinel to decode.
- Python's own idioms: dataclasses.replace, keyword defaults for the override, and plain functions per stage, with no type machinery added.
- Parametrised tests: the next_step cases are rows appended to the existing NEXT table, test 2 is parametrised over the hand edit, and each refusal is pinned once (the uncontained own check only in test_sandbox.py, by S9).
- Constitution S7: the generator's limit can be overridden by a caller through run_generator's limit keyword, though not per codebase, by the operator's choice (Q577).
- Constitution S8: every new behaviour has a test that fails before the build, and those that hold before it, because of the hand-built edits, are named in already_true.
- Constitution S9: the guard's finding has one home (generated_outside), 'could not be contained' has one home (_uncontained), and reply_failure is computed once.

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
| dialogue_analyst | 4 | passed |
| dialogue_planner | 4 | passed |
| dialogue_architect | 4 | passed |
| dialogue_check | 4 | passed |
| recheck_plan | 1 | passed |
| baseline | 1 | passed |
| write_tests | 1 | passed |
| red | 1 | passed |
| build | 1 | passed |
| test | 1 | passed |
| architecture_review | 1 | passed |
| document | 1 | passed |
| converge | 1 | passed |
| retro | 1 | passed |
| finish | 1 | passed |

**Outcome: accepted.** the tests pass and the review found the result matches the request, the plan and the ideals

## The review: accept

- Everything the plan asked for is built: verify is split into one function per stage, with the generator first; reply_failure is computed once; a failed or timed-out generator's files are put back, the agent's own edits kept; a next attempt does not count the earlier generator's untouched files as its own; the generator has a fixed limit of 300 seconds; 'could not be contained' is one failure kind, uncontained, for checks and the generator alike; the guard event lists only the generator's files that broke the rule; prompt checks read+edit once.
- The hand-built engine.py, checks.py and store.py edits are on main as the plan wrote them, and the build does not change them.
- The operator's rulings are applied whole: Q577 (a fixed 300 seconds, which only a caller can override), Q580 (the baseline's uncontained case, and test 5 keeps only the generator case), and ruling 'a' (a hand edit to a generated file is still judged, as test 2b shows, and put_back restores the agent's bytes).
- CHANGELOG.md's 'Left for you' wrongly says engine.py's comment on StepResult.message still calls it only the agent program's message; it was already reworded in the hand-built edit. Remove that bullet at merge.
- specs/001-near-loop-factory/contracts/workflow.md still describes StepResult.message as 'the agent program's message, for "error"'; the plan did not ask for it to change, but it is now out of date, as message also carries the timeout's and the uncontained failure's words.
- The architect added three backlog entries the plan did not name; they are only records, so keep or drop them as you choose.

## Sprint review

For the operator at merge: what to take into the next request.

### Unbuilt

- none

### Requirement changes proposed

- none

### Ideals reported broken

- none

### Implementation details

- The note 'not taken into it' from the plan check on test 3's monkeypatch was applied anyway: test 3 saves the real checks.run_generator before replacing it.
- The architect's note 'not taken into it' on the advisory branch coming before uncontained was applied: it is now an open entry in docs/backlog.md, as the note said it would be after the build.
- The plan check's note asking to reword StepResult.message's comment had already been applied in the hand-built engine.py on main (lines 69-70), not by the build.
- docs/backlog.md gets three open entries beyond the one the plan named: a _widen helper for store migrations, uncontained before the advisory branch, and letting a timed-out check's note name its own limit.
- In the test_workflow NEXT rows, the plan's first row is written with the existing failed("generate", ..., verdict="test_defect") helper, which builds the same StepResult.
- _own_checks catches sandbox.Unavailable around each check, not around the whole loop; the outcome is the same.
- generate's 'when it runs' test is moved into a helper, _generator_called_for.

### Architect's warnings

- factory/store.py _v4–_v9: give 'remake a table to widen a CHECK' one helper, _widen(db, table, old, new, indexes), that raises when old is not in the table's SQL; six copies already disagree on the quoted name, and a replace that matches nothing leaves the CHECK unwidened until a run fails mid-step.
- factory/engine.py next_step: test 'uncontained' before the advisory branch, so an advisory step whose check could not be contained ends needs-me instead of carrying on with nothing said.

### Architect's suggestions

- factory/engine.py failed/next_step: let a timed-out check's note name its own limit and have next_step read the note for every check timeout, so driver._generated can call engine.failed instead of restating its timeout-or-check rule and next_step loses its _failed_on(result, GENERATOR) special case.
- factory/store.py: the steps.failure CHECK spells out engine.FAILURES a second time and each new failure kind needs a migration; derive it, or say why not.

## What changed

The codebase's generator (FR-171) now fails cleanly, on its own time, and is judged in one place. A generator that fails or hits its time limit has what it wrote put back, and the step's own edits stay as the agent left them. Its time limit is 300 seconds, fixed in the factory, and a run it stops says so. A failed generator sends the step back by its on_fail whatever the verdict, and no longer follows a test_defect route to mend_tests. A check or generator that cannot be contained fails the step as the new failure kind `uncontained`, with the run saying it could not be contained. `verify` is split into one function per stage with no change in behaviour. The factory's record of the tests after the build, attempt 1, passed: 938 passed, 63 skipped, 5 deselected, 1 warning. The run adds 68 lines of tests and removes or rewrites 4, within the budget of 300. Two existing tests now expect the new behaviour, as the operator ruled (Q580). The smells the factory recorded are listed in the changelog, not fixed. Left for the operator: the StepResult.message comment in engine.py, and the advisory-branch ordering, which is in the backlog.

## Smells

Measured by the factory and reported, never a reason a step went back: tidy them at merge or in a later tidy.

- dialogue_planner (attempt 1), plan_lines_within_length: 1 lines of the plan's code are longer than this codebase's 120, counting indentation (length: start): 121: if not under(name, settings.generate_outputs) or under(name,
- dialogue_planner (attempt 2), plan_lines_within_length: 1 lines of the plan's code are longer than this codebase's 120, counting indentation (length: start): 121: if not under(name, settings.generate_outputs) or under(name,
- dialogue_planner (attempt 3), plan_lines_within_length: 1 lines of the plan's code are longer than this codebase's 120, counting indentation (length: start): 121: if not under(name, settings.generate_outputs) or under(name,
- dialogue_planner (attempt 4), plan_lines_within_length: 1 lines of the plan's code are longer than this codebase's 120, counting indentation (length: start): 121: if not under(name, settings.generate_outputs) or under(name,
- build (attempt 1), lines_within_length: these added lines are longer than this codebase's 120, counting indentation: specs/001-near-loop-factory/contracts/workflow.md:157 (171), specs/001-near-loop-factory/contracts/workflow.md:159 (256), specs/001-near-loop-factory/contracts/workflow.md:161 (126), specs/001-near-loop-factory/contracts/workflow.md:261 (196), specs/001-near-loop-factory/contracts/workflow.md:313 (134), specs/001-near-loop-factory/data-model.md:88 (155), specs/001-near-loop-factory/spec.md:352 (1794)

## What the factory measured

- The tests after the build, as the factory ran them (test, attempt 1): passed. The test command's last line: `938 passed, 63 skipped, 5 deselected, 1 warning in 301.78s (0:05:01)`
- Lines of tests this run added: 68; the codebase's budget for one run: 300, so within it.
- Lines of tests this run removed or rewrote: 4; test files deleted: none. A test cut removes lines: none were cut only if this is 0.
- Smells found: dialogue_planner (attempt 1), plan_lines_within_length: 1 lines of the plan's code are longer than this codebase's 120, counting indentation (length: start): 121: if not under(name, settings.generate_outputs) or under(name,; dialogue_planner (attempt 2), plan_lines_within_length: 1 lines of the plan's code are longer than this codebase's 120, counting indentation (length: start): 121: if not under(name, settings.generate_outputs) or under(name,; dialogue_planner (attempt 3), plan_lines_within_length: 1 lines of the plan's code are longer than this codebase's 120, counting indentation (length: start): 121: if not under(name, settings.generate_outputs) or under(name,; dialogue_planner (attempt 4), plan_lines_within_length: 1 lines of the plan's code are longer than this codebase's 120, counting indentation (length: start): 121: if not under(name, settings.generate_outputs) or under(name,; build (attempt 1), lines_within_length: these added lines are longer than this codebase's 120, counting indentation: specs/001-near-loop-factory/contracts/workflow.md:157 (171), specs/001-near-loop-factory/contracts/workflow.md:159 (256), specs/001-near-loop-factory/contracts/workflow.md:161 (126), specs/001-near-loop-factory/contracts/workflow.md:261 (196), specs/001-near-loop-factory/contracts/workflow.md:313 (134), specs/001-near-loop-factory/data-model.md:88 (155), specs/001-near-loop-factory/spec.md:352 (1794)
- Coverage: not measured on this codebase.

## The tests before and after the build

### Before the build

```text
......FFF.F.F..sssssssssssssssssssssssssssssssssss...................... [ 66%]
.....................................                                    [100%]
=================================== FAILURES ===================================
_____ test_a_generator_that_writes_outside_its_outputs_has_the_step_undone _____

cycle = <function cycle.<locals>.go at 0x7762925e1a60>

    @pytest.mark.fr("FR-170")
    @pytest.mark.fr("FR-171")
    def test_a_generator_that_writes_outside_its_outputs_has_the_step_undone(cycle):
        run, _, store, _ = cycle(script(build=build({"spec.txt": "second\n"})), files=codebase(STRAY))
        assert run.outcome == "needs-me" and record(store, run, "build").failure == "guard"
        assert "stray.txt" in run.reason and "may change its generate_outputs only" in run.reason
>       assert [e.payload["files"] for e in events(store, run, "guard")] == [["stray.txt"]]  # not the allowed spec.sql
        ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E       AssertionError: assert [['out/spec.s... 'stray.txt']] == [['stray.txt']]
E         
E         At index 0 diff: ['out/spec.sql', 'stray.txt'] != ['stray.txt']
E         Use -v to get more diff

tests/test_generate.py:119: AssertionError
__ test_a_failed_generators_files_are_put_back_and_the_steps_hand_edits_kept ___

cycle = <function cycle.<locals>.go at 0x7762904f7690>

    @pytest.mark.fr("FR-171")
    def test_a_failed_generators_files_are_put_back_and_the_steps_hand_edits_kept(cycle):
        attempts = [build({"spec.txt": "bad\n", "out/hand.sql": "-- by hand\n"}), build({"spec.txt": "good\n"})]
        run, _, store, target = cycle(script(build=attempts), files=codebase(HALF))
        assert run.outcome == "accepted", run.reason
>       assert "out/partial.sql" not in on_branch(target, run)               # what it half-wrote is gone
        ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E       AssertionError: assert 'out/partial.sql' not in ['.factory.toml', '.gitignore', 'CHANGELOG.md', 'README.md', 'docs/backlog.md', 'docs/runs/20261211-153548-add-a-greeting.md', ...]
E        +  where ['.factory.toml', '.gitignore', 'CHANGELOG.md', 'README.md', 'docs/backlog.md', 'docs/runs/20261211-153548-add-a-greeting.md', ...] = on_branch(PosixPath('/tmp/pytest-of-twillis/pytest-0/test_a_failed_generators_files0/target'), {'id': 1, 'request': 'Add a greeting', 'target': '/tmp/pytest-of-twillis/pytest-0/test_a_failed_generators_files0/targ...ld_pgid': None, 'created_at': '2026-12-11T15:35:48.213Z', 'ended_at': '2026-12-11T15:35:49.464Z', 'run_kind': 'change'})

tests/test_generate.py:128: AssertionError
_ test_a_next_attempt_does_not_count_the_earlier_generators_files_as_its_own[untouched] _

cycle = <function cycle.<locals>.go at 0x776290543110>, edits = {}
outcome = 'accepted'

    @pytest.mark.fr("FR-170")
    @pytest.mark.fr("FR-171")
    @pytest.mark.parametrize("edits, outcome", [
        ({}, "accepted"),                                                   # its files as the generator left them
        ({"tests/generated/spec.sql": "-- by hand\n"}, "needs-me"),         # a hand edit is the step's: ruling "a"
    ], ids=["untouched", "edited_by_hand"])
    def test_a_next_attempt_does_not_count_the_earlier_generators_files_as_its_own(cycle, edits, outcome):
        settings = NAMED.replace('"out/"', '"tests/generated/"')            # the builder may not change tests/ by hand
        malformed = dict(build({"spec.txt": "second\n"}), envelope={"summary": "x"})     # generated, then sent back
        run, _, store, _ = cycle(script(build=[malformed, build(edits)]), files=codebase(INTO_TESTS, settings))
        assert record(store, run, "build", 0).failure == "malformed"
>       assert run.outcome == outcome, run.reason
E       AssertionError: the build step changed what it may not, and the change was undone: this step may change not tests only; it changed: tests/generated/spec.sql
E       assert 'needs-me' == 'accepted'
E         
E         - accepted
E         + needs-me

tests/test_generate.py:144: AssertionError
_ test_the_generator_is_stopped_at_its_own_time_limit_and_what_it_wrote_put_back _

cycle = <function cycle.<locals>.go at 0x776290543ed0>
monkeypatch = <_pytest.monkeypatch.MonkeyPatch object at 0x776292415a90>

    @pytest.mark.fr("FR-171")
    def test_the_generator_is_stopped_at_its_own_time_limit_and_what_it_wrote_put_back(cycle, monkeypatch):
        real = checks.run_generator
        monkeypatch.setattr(checks, "run_generator", lambda ctx: real(ctx, limit=2))     # the step's limit stays large
        run, _, store, _ = cycle(script(build=build({"spec.txt": "second\n"})), files=codebase(SLOW))
        assert run.outcome == "needs-me" and record(store, run, "build").failure == "timeout"
        assert "was stopped at its time limit of 2 seconds" in run.reason
>       assert git(run.workspace, "ls-files", "--others", "--", "out") == ""       # out/partial.sql was put back
        ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E       AssertionError: assert 'out/partial.sql' == ''
E         
E         + out/partial.sql

tests/test_generate.py:158: AssertionError
___ test_a_generator_that_cannot_be_contained_is_not_run_and_the_step_fails ____

cycle = <function cycle.<locals>.go at 0x7762904f6f00>
monkeypatch = <_pytest.monkeypatch.MonkeyPatch object at 0x77629252f890>

    @pytest.mark.fr("FR-171")
    def test_a_generator_that_cannot_be_contained_is_not_run_and_the_step_fails(cycle, monkeypatch):
        def uncontained(ctx):
            raise sandbox.Unavailable("no sandbox on this machine")
        monkeypatch.setattr(checks, "run_generator", uncontained)
        run, _, store, target = cycle(script(build=build({"spec.txt": "second\n"})), files=codebase())
        built = record(store, run, "build")
>       assert run.outcome == "needs-me" and built.failure == "uncontained"
E       AssertionError: assert ('needs-me' == 'needs-me'
E         
E           needs-me and 'error' == 'uncontained'
E         
E         - uncontained
E         + error)

tests/test_generate.py:180: AssertionError
=========================== short test summary info ============================
FAILED tests/test_generate.py::test_a_generator_that_writes_outside_its_outputs_has_the_step_undone
FAILED tests/test_generate.py::test_a_failed_generators_files_are_put_back_and_the_steps_hand_edits_kept
FAILED tests/test_generate.py::test_a_next_attempt_does_not_count_the_earlier_generators_files_as_its_own[untouched]
FAILED tests/test_generate.py::test_the_generator_is_stopped_at_its_own_time_limit_and_what_it_wrote_put_back
FAILED tests/test_generate.py::test_a_generator_that_cannot_be_contained_is_not_run_and_the_step_fails
5 failed, 69 passed, 35 skipped in 14.93s
```

### After the build

```text
........................................................................ [  7%]
........................................................................ [ 14%]
........................................................................ [ 21%]
........................................................................ [ 28%]
........................................................................ [ 35%]
........................................................................ [ 43%]
........................................................................ [ 50%]
......................ssss....................................ssssssssss [ 57%]
sssssssssssssssssssssssss..........ssssssssssssssssssssssss............. [ 64%]
........................................................................ [ 71%]
........................................................................ [ 79%]
........................................................................ [ 86%]
........................................................................ [ 93%]
.................................................................        [100%]
=============================== warnings summary ===============================
tests/test_own_code.py::test_the_factorys_own_code_is_measured_and_reported_never_failed
  /home/twillis/.tomfactory/workspaces/222/tests/test_own_code.py:37: UserWarning: The factory's own code, reported, not judged: 5902 non-blank lines; 12 of its 517 functions have a cognitive complexity over 15, the highest: factory/workflows.py:overridden (42), factory/engine.py:next_step (36), factory/operations.py:stages (32), factory/cli.py:print_run (28), factory/dialogue.py:transcript (22), factory/run_record.py:render (21), factory/dialogue.py:close_round (20), factory/agent.py:run_agent (18), factory/checks.py:envelope_valid (18), factory/run_record.py:step_message (18)
    warnings.warn(f"The factory's own code, reported, not judged: {non_blank_lines()} non-blank lines; "

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
938 passed, 63 skipped, 5 deselected, 1 warning in 301.78s (0:05:01)
```

## Time and cost

| Step | Attempt | Model | Outcome | Minutes | Cost |
|------|---------|-------|---------|---------|------|
| dialogue_analyst | 1 | standard | passed | 0.4 | $0.25 |
| dialogue_planner | 1 | standard | passed | 5.1 | $1.51 |
| dialogue_architect | 1 | standard | passed | 1.5 | $0.61 |
| dialogue_check | 1 | standard | passed | 3.1 | $1.30 |
| dialogue_analyst | 2 | standard | passed | 0.2 | $0.14 |
| dialogue_planner | 2 | standard | passed | 3.5 | $1.14 |
| dialogue_architect | 2 | standard | passed | 1.1 | $0.50 |
| dialogue_check | 2 | standard | passed | 2.5 | $1.07 |
| dialogue_analyst | 3 | standard | passed | 0.1 | $0.14 |
| dialogue_planner | 3 | standard | passed | 2.4 | $0.74 |
| dialogue_architect | 3 | standard | passed | 1.2 | $0.66 |
| dialogue_check | 3 | standard | passed | 4.4 | $1.76 |
| dialogue_analyst | 4 | standard | passed | 0.1 | $0.16 |
| dialogue_planner | 4 | standard | passed | 1.5 | $0.53 |
| dialogue_architect | 4 | standard | passed | 0.4 | $0.32 |
| dialogue_check | 4 | standard | passed | 1.3 | $0.67 |
| recheck_plan | 1 | standard | passed | 0.5 | $0.40 |
| baseline | 1 | - | passed | 4.9 | $0.00 |
| write_tests | 1 | standard | passed | 2.5 | $1.00 |
| red | 1 | - | passed | 0.3 | $0.00 |
| build | 1 | standard | passed | 2.7 | $1.44 |
| test | 1 | - | passed | 5.1 | $0.00 |
| architecture_review | 1 | standard | passed | 1.8 | $1.09 |
| document | 1 | light | passed | 0.5 | $0.01 |
| converge | 1 | standard | passed | 0.8 | $0.57 |
| retro | 1 | light | passed | 1.7 | $0.03 |
| finish | 1 | - | passed | 0.0 | $0.00 |

Total: 49.6 minutes of steps, $16.04.
Waiting for the operator, and between steps: 28.5 minutes.
The dialogue's speakers: $11.50 in all, the sum of their rows above.

## Commits on the run's branch

- `eaf07a2 Plan: The codebase's generator fails cleanly, on its own time, and is…`
- `584de75 Tests: The tests check that a failed or timed-out generator has what…`
- `0dabbce Build: Built the rest of FR-171's fixes in driver.py: verify split…`
- `86f43d9 Backlog: Well shaped: verify now reads as one stage after another, the…`
- `25451ae Docs: The codebase's generator (FR-171) now fails cleanly, on its own…`
- `9ef892a Retro: The generator-fails-cleanly sprint (FR-171) converged with…`
