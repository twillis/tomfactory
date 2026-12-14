# Run 242

*A change run, started 2026-12-14 12:01 UTC.*

## The request

Ask (from the operator, through the orchestrator): after the build, break what each new test claims to prove, and record a test that still passes.

The operator, 2026-12-03, after run 202, chose this as the mechanical answer to FR-177's question (would a test still pass if the behaviour it names were wrong?): the backlog's idea "a mechanical answer to FR-177's question" in `docs/backlog.md`. On 2026-12-14 he ruled two things: a test that survives its break is recorded as a smell and does not send work back yet (his "A": measure how fair the breaks are over a few runs before letting them block), and the factory builds this as a run, its hand-built parts made by the orchestrator on main before approval. The shape he agreed to: an agent proposes the breaks and the factory verifies them, so it works on any language with no mutation tool.

Why: prompts alone did not make the test writer or the review apply FR-177. The run that added FR-177 shipped three of its own FR-177 tests in weak shapes, found only by converge (`docs/retros/20261203-235535-dialogue-trim.md`), and its follow-up is `docs/runs/20261204-002801-fr177-followup.md`. Tests that "would still pass" with the behaviour broken are also named in `docs/runs/20261203-172035-glue-review.md` and `docs/runs/20261211-155945-backlog-tidies.md`; the dialogue's plan check caught some, by reading.

The shape, for the dialogue to settle in detail:
1. After `test` passes, a read-only agent step proposes, for each test the run added, one small edit to the run's own changed lines that should make that test fail: a file, the exact text to find, its replacement, the test's id as the JUnit report names it, and why it should fail.
2. A code step then applies each break in turn: the found text must occur exactly once in a file the run changed (else that break is unproven, not survived); it runs the run's test files alone with the codebase's red command (`config.red_argv`, `checks.run_test_files`, as `checks._run_alone` does), reads the report (`checks._cases` gives each test's id and whether it held), and restores the file before the next.
3. A named test that still holds under its break is a smell (FR-107's kind: recorded, never sends work back), and the final reviews are told which tests survived and what broke. A break that could not be applied, a test the report does not name, or a timeout is said as such, not as a survivor.
4. Change, spec kit and sprint runs only, wherever `test` follows a red that ran new tests; tidies and spikes add no tests.

Measured on main at d7c58eb: 1,051 tests pass; the highest requirement is FR-184, so this is FR-185. `factory/checks.py` and `factory/workflows.py` are hand-built (`.factory.toml`); write each change to them in the plan as code, for the orchestrator to make on main before approval, and leave them out of `edits`. Settle with the build anything those edits need elsewhere to keep main's suite passing.

## The dialogue

### Round 1

The analyst:

- Asked for a measurement (Q698): On main at d7c58eb, run `config.red_argv` over the test files a recent change run added (run 241's, or the latest change run's), and record two things: the wall time of that one run, and how many new tests its JUnit report names. Wall time × new tests is what one break per test costs. Compare it with the `test` step's timeout, so the plan can say whether a cap on breaks is needed in this run or can wait for the backlog.
  Answered by the orchestrator: Measured on main at d7c58eb, outside the sandbox, with the red command's own arguments (`.venv/bin/python -m pytest -q -p no:cacheprovider --junitxml=... {paths}`). Run 241's build added 8 test cases (two parametrised tests in tests/test_operations.py); red over that one file runs 33 cases in 8.1 s wall time, and run 241's own red step, in the sandbox with setup (`uv sync`, 0.02 s when nothing changed), took 11 s. One break per new test: 8 x 11 s = about 90 s. A larger case, run 241's hand-written Step 1: 25 new cases across tests/test_plan_edits.py, test_questions.py and test_sandbox.py; red over those three files runs 77 cases in 30.4 s, so 25 x 30 s = about 760 s, 42% of the test step's 1800 s timeout (step_timeout_seconds). For comparison, run 241's whole-suite test step took 314 s. So a cap is not needed for runs of run 241's size, but a run adding about 60 tests over slow files would reach the timeout; a cap, or one run of the red command per break with a per-break time limit, belongs in this run if it is cheap, else the backlog.

The planner (aligned: yes; how much dialogue this needs: Little: the operator has already ruled on the shape (an agent proposes the breaks and the factory verifies them), on what a survivor means (a smell, not sent back), and on who builds what (hand-built parts by the orchestrator on main), so the plan can be proposed in round 1.):

- nothing to raise

The architect:

- A note for the planner: factory/checks.py `_tried`: restore each broken file from the commit `test` already made (checkout.undo() or git), not from bytes held in memory, and refuse to start on a dirty tree, so a factory that dies mid-break cannot leave a broken file for architecture_review's commit_after to commit; pin it with one case in tests/test_breaks.py.
- A note for the planner: factory/known_good.py: the canary's codebase comes from init_target, whose default .factory.toml has an empty red_command and test_report, so tests_caught_breaks returns 'not tried' and the new SCRIPT reply tries no break; set both in the canary driver's settings as it already rewrites cycle, or drop the claim that the canary tries a real break.
- A note for the planner: factory/checks.py `tests_caught_breaks`: a run whose only new tests are named in already_true is told by the breaker prompt to propose no break, yet gets 'no break was proposed' as a found smell; say it as a passed note when every new test is in already_true (or count only the tests not named there), so the measurement the operator's 'A' asks for has no noise from runs that did as told.
- A note for the planner: factory/checks.py: `_proposed_breaks` writes the 'latest step of this name in this run' lookup that `_known_before` already has; give it one home, e.g. `_latest_produced(ctx, name)`, and use it in both.
- A note for the planner: factory/inputs.py: rather than appending the breaks to `_test_output` by the bare check name, add a `breaks_found` input beside `test_output` (as `_readability` sits beside it) for review and converge, with the check name in one constant that checks.py and inputs.py share, as ALREADY_TRUE_FROM is shared.
- A note for the planner: factory/checks.py: the local sandbox.Unavailable guard in tests_caught_breaks patches, in one smell, a gap that belongs to driver._smells (readable and shapes run contained commands unguarded too); keep it for this run, and the architect will put the general fix in the backlog after the build.
- A note for the planner: factory/checks.py `_unusable`: compute the run's code files once in tests_caught_breaks and pass them in, rather than asking git again for each break.

The plan check:

- Blocking: checks.py `_tried`: Python reuses a file's cached bytecode when its modification time (to the second) and size are unchanged. A break written, tested and put back within one second (likely where the codebase has no setup command; this codebase and the default target settings both let Python write bytecode) can leave the next same-size break, or a later `tests_pass` in a rework loop, running an earlier break's code. That breaks the ask's 'applies each break in turn … restores the file before the next'. The planned 'two breaks, each caught' test passes either way. Fix: stat the file before the break, give each break a modification time of its own (the original's plus its number, in seconds, via os.utime), and put the original's times back with os.utime(..., ns=...) after writing its bytes back. Test: two breaks on test_doubles, `x * 2`→`x * 3` then `x * 2`→`x + 2`; the note says '1 caught, 1 survived', and calc.py's bytes and modification time are as before.
- Blocking: checks.py `_breaks_said`: the ask says the final reviews are told 'which tests survived and what broke', but each survivor is given only as test, file and the proposer's own `why`, never the edit. Fix: each survivor line also shows the found text → its replacement, each cut short (about 80 characters); the table's 'survived' row asserts that 'x * 2' and 'x * 3' both appear in the note.
- A note for the planner: Unverified, likely wrong: 'With it, the canary tries a real break'. The canary target comes from operations.init_target with the default settings (red_command and test_report empty, read in config.py), so tests_caught_breaks returns 'not tried' and the scripted break is never made. Either add red_command and test_report to the canary's settings, or drop the claim.
- A note for the planner: A new test the proposer gives no break is never mentioned, so a proposer that skips the weak tests reports 'all caught'. The report from each break run, compared with baseline's list of known tests (`_known_before`), could name the new tests that were given no break.
- A note for the planner: Each break gets the step's per-command time limit and runs the setup command again, with no limit on the step as a whole. On this codebase (uv sync, 1800 s) a run with 20 new tests can take a long time; count it in the estimate as well as in the backlog tidy.
- A note for the planner: specs/001-near-loop-factory/quickstart.md:61 and specs/001-near-loop-factory/plan.md:212 list the step order and are given to no step. Give them to the builder, or name them under 'Left for the operator at merge', which now says none.
- A note for the planner: contracts/workflow.md's 'architecture_review is the one advisory step' was already wrong (retro is advisory too). Word the new sentence so it does not say 'the two advisory steps'.
- A note for the planner: Limiting breaks to files the run changed outside its tests narrows the ask's 'a file the run changed'. It is sound; FR-185 should give the reason: breaking a test file proves nothing about the code.
- A note for the planner: Verified by reading driver.produced and engine.CheckResult (contained defaults to None): try_breaks's record is empty, so _test_output keeps showing the test step's output.
- A note for the planner: Verified by reading driver._smells: a smell is not guarded against sandbox.Unavailable, so catching it inside the check is needed. Verified in engine.next_step: a failed advisory step goes on to its on_pass.
- A note for the planner: Verified: validate requires prompts/propose_breaks.md; _tidy sets test's on_pass to architecture_review; run_record._smells_found carries a found smell's note; _cases counts a skipped case as not held; engine, checks, workflows and known_good are hand_built in .factory.toml and inputs.py is not.
- A note for the planner: Expected values worked out from the fixture: 'x' occurs twice in calc.py and 'triple' none; `x * 3` is caught on test_doubles and survives on test_gives_an_int; the timeout note reads 'the test command did not finish within 1 seconds'.

### Round 2

The analyst:

- nothing to raise

The planner (aligned: yes; how much dialogue this needs: Little: the operator has ruled on the shape, on what a survivor means and on who builds what, and round 2 only takes the architect's and the plan check's points.):

- nothing to raise

The architect:

- A note for the planner: factory/checks.py `_breaks_said`: a new test whose only break proved nothing is as untried as one given no break, yet with one break caught elsewhere the smell passes; count such tests with `unbroken` (or fail `passed` when any break proved nothing), so the measurement the operator's 'A' of 2026-12-14 asks for is not flattered by unusable proposals.
- A note for the planner: factory/inputs.py: `_breaks_found` repeats `_readability`'s 'latest note of a named check across src.finished' lookup; give it one helper, e.g. `_latest_checks(src, names)`, and use it in both, or leave it with the reason that two uses do not yet make a pattern.
- A note for the planner: factory/workflows.py `propose_breaks`: the breaker must guess each test's JUnit id, while `checks._needing_breaks` already knows the exact ids; on a codebase that is not Python, guessed ids will be the commonest cause of 'names no such test'. Give the breaker those ids as an input in this run if it is cheap, or name it as a backlog tidy.

The plan check:

- Blocking: tests/test_breaks.py, test 5 (which new tests need a break): the fixture runs the red command once to leave its report and does not commit it. red-report.xml is not covered by the fixture codebase's .gitignore (operations.init_target writes config.DEFAULT_GITIGNORE: __pycache__/, .pytest_cache/, *.pyc, .venv/), so Workspace.dirty() lists it. tests_caught_breaks checks for a dirty checkout first, so it puts the checkout back (git clean -fdq deletes the report) and says 'the breaks were not tried' in all four rows, not the four outcomes the plan expects. In a real run the report is ignored (this codebase's .gitignore and the canary's new line), so only the fixture is wrong. Fix: the fixture's committed codebase carries a .gitignore that also lists red-report.xml, as the codebases the check runs on do. Tests 1 to 4 start clean, and git clean removes each break's report, so they are unaffected.
- A note for the planner: Verified by reading workspace.py: undo() is `git reset --hard HEAD` plus `git clean -fdq` (without -x), so ignored __pycache__ survives it. That is why the os.utime restore after undo() is still needed, and the plan has it in the right order (undo first, then utime).
- A note for the planner: Verified by reading config.DEFAULT_FACTORY_TOML: each setting is written as `name = value` padded, with a comment after it, so the canary's .replace('red_command = ""', …) and .replace('test_report = ""', …) match by substring and keep the comment.
- A note for the planner: The canary's test_command (the default, with no --junitxml) writes no test_report, and _tests_judged deletes red's report before running it. So on the canary _needing_breaks is None and 'given no break' is never measured there. That is sound, but the claim is only that the canary tries a break, not that it names the tests given none.
- A note for the planner: Test 2 (two same-size breaks) fails reliably before the build only because the check does not exist yet. With the os.utime lines removed, it fails only when both writes land in the same second, which is likely but not certain, so it guards the fix with some flakiness. Say so in its docstring, or accept it.
- A note for the planner: The fake store must return [] for a step name it has no rows for ('baseline' by default, 'write_tests'). tests/test_narrow_red.py's WrittenBy indexes self.steps[name] and would raise KeyError, so copy its shape, not its lookup.
- A note for the planner: Expected values worked out from the fixture: x*3 gives double(2)=6, so test_doubles is caught and test_gives_an_int survives. x+2 gives 4, so the second break in test 2 survives: '1 caught, 1 survived'. In test 5's first row both tests are new (known is []), so test_gives_an_int is named as given no break. In its third row needing == [] with no proposal, so it passes with 'none was needed'.
- A note for the planner: Verified: inputs.py already imports checks, so checks.BREAKS_CHECK has one home and inputs reads it, as the architect asked.

### Round 3

The analyst:

- nothing to raise

The planner (aligned: yes; how much dialogue this needs: Little: the operator has ruled on the shape, on what a survivor means and on who builds what; round 3 only takes the architect's and the plan check's round-2 points.):

- Declined, with its reason: Architect, giving propose_breaks the exact JUnit ids in this run: taken as a backlog tidy, the option the architect named. In this run it would mean changing three hand-built functions that red and test share (_cases, _known_before and _already_true read a CheckContext, not inputs.Sources), and _unnamed already matches pytest's short names.

The architect:

- A note for the planner: factory/known_good.py DRIVER: line 150 already reads and edits the canary's .factory.toml and line 151 writes it; chain the two red_command/test_report .replace calls onto line 150's expression and keep its one write_text, rather than adding a second write after it.
- A note for the planner: factory/checks.py `_judged_break`: each break's run deletes and replaces the test step's report, so after try_breaks the report on disk is the last break's, not test's; nothing reads it afterwards today (only baseline, red and tests_pass call `_cases`/`_failing`), but say so in its docstring and in FR-185, so that a later step reading test_report from disk after `test` is not quietly handed a partial report.

The plan check:

- Blocking: factory/checks.py `_tried`: when work is sent back and the run passes through `test` a second time, `number` starts again at 1. If the builder did not touch the code file, the file keeps the same modification time as in the first pass, and Python's compiled cache survives `undo()` (`__pycache__` is ignored, and `git clean` runs without -x). So the second pass's break 1 gets the same time as the first pass's break 1, and a same-size break that says something different runs the earlier break's code. The outcome is wrong and nothing reports it; the docstring's 'never runs an earlier break's code' is wrong for this case, and the ask's 'applies each break in turn' is not met. Fix: in `tests_caught_breaks` take `since = time.time_ns()` once and pass it to `_tried`, which gives each break `max(since, before.st_mtime_ns) + number * A_SECOND` in place of `before.st_mtime_ns + number * A_SECOND`; the original's times are still put back after `undo()`. Test 2 is unchanged.
- A note for the planner: Verified by reading `_unnamed`: `unbroken = _unnamed(needing, made)` names `tests.test_calc::test_gives_an_int` in test 5's rows 1 and 2, and row 3 passes with `unbroken == []`.
- A note for the planner: Verified by reading `_known_before` as it is now: the rewrite on `_latest_step` returns None for no step, for no `known`, and for no store, as before.
- A note for the planner: Verified by reading inputs.py: `_checks_named` gives `_failing_tests` the same `ran` list and `_readability` the same `latest` mapping, so their existing tests cover the refactor.
- A note for the planner: Verified by reading driver.produced: a failed `propose_breaks` reply is recorded as {text, error} with no `breaks`, and `_proposed_breaks` reads only the latest attempt, so a failed second pass is never credited with the first pass's breaks.
- A note for the planner: Verified by reading driver.py at lines 336-338: a code step with no checks of its own reaches `_smells`, so `try_breaks` runs `tests_caught_breaks`.
- A note for the planner: Verified by reading engine.Step: its defaults are capabilities='read' and may_change='nothing', so test 9's 'read-only' is asserted by those two fields.

The factory:

- Asked (Q699): The agents have raised blocking points for 2 rounds without settling them among themselves:
- the plan check: factory/checks.py `_tried`: when work is sent back and the run passes through `test` a second time, `number` starts again at 1. If the builder did not touch the code file, the file keeps the same modification time as in the first pass, and Python's compiled cache survives `undo()` (`__pycache__` is ignored, and `git clean` runs without -x). So the second pass's break 1 gets the same time as the first pass's break 1, and a same-size break that says something different runs the earlier break's code. The outcome is wrong and nothing reports it; the docstring's 'never runs an earlier break's code' is wrong for this case, and the ask's 'applies each break in turn' is not met. Fix: in `tests_caught_breaks` take `since = time.time_ns()` once and pass it to `_tried`, which gives each break `max(since, before.st_mtime_ns) + number * A_SECOND` in place of `before.st_mtime_ns + number * A_SECOND`; the original's times are still put back after `undo()`. Test 2 is unchanged.
What should they do?
  Answered by the operator: a: take the plan check's fix as written: `since = time.time_ns()` once in `tests_caught_breaks`, passed to `_tried`, each break at `max(since, before.st_mtime_ns) + number * A_SECOND`, the original's times put back after `undo()`.

### Round 4

The analyst:

- nothing to raise

The planner (aligned: yes; how much dialogue this needs: Little: the operator has ruled on the shape, on what a survivor means, on who builds what and (Q699, 2026-12-14) on the break-time fix, so round 4 only takes those points and the architect's two round-3 notes.):

- nothing to raise

The architect:

- nothing to raise

The plan check:

- Blocking: factory/known_good.py DRIVER: the planned line `ignored.write("test-report.xml\n")` sits inside DRIVER, an ordinary (not raw) triple-quoted string passed to `python -c` at line 186. Python turns the `\n` into a real line break before the script runs, so the canary's driver has an unterminated string and fails to load. Fix: write it in the plan's code as `ignored.write("test-report.xml\\n")` (a doubled backslash in the source of known_good.py).
- A note for the planner: Verified by reading checks.py lines 8-20: neither os nor time is imported today, so the plan is right to add both. under, sandbox, config, FAILING_KEPT, _short, _unnamed and _tests_judged already exist there.
- A note for the planner: Verified by reading checks._tests_judged (lines 471-487): a timeout comes back as a failed result whose note comes from _unfinished, so _judged_break taking the note's first line gives test 4 its expected 'did not finish' text.
- A note for the planner: Verified by reading known_good.py lines 150-154 and operations.init_target lines 174-177: DRIVER is never passed through .format, so the `{paths}` in red_command is safe; .gitignore is committed by init_target, so `commit -qam` picks up the appended line.
- A note for the planner: Verified: the Q699 fix is in the plan whole, as the operator answered: since is read once, each break gets max(since, before.st_mtime_ns) + number * A_SECOND, and the original times are put back after undo() in the finally block.

The factory:

- Asked (Q700): The dialogue has cost $10.34, at its budget of $10.00. Spend up to $10.00 more? yes / no
  Answered by the operator: yes

### Round 5

The analyst:

- nothing to raise

The planner (aligned: yes; how much dialogue this needs: Little: the operator has ruled on the shape, on what a survivor means, on who builds what and (Q699, 2026-12-14) on the break-time fix, so round 5 only takes the plan check's round-4 point about the escaped newline in the canary's driver.):

- nothing to raise

The architect:

- nothing to raise

The plan check:

- A note for the planner: Verified by reading factory/known_good.py:143-167: DRIVER is a """-quoted string, and the planned .replace arguments ('red_command = ""', 'test_report = ""' and the two quoted values) never put three double quotes in a row, so the string still closes where it should; with the doubled backslash the driver script receives \n.
- A note for the planner: Verified by reading factory/known_good.py:110 and 130: the canary's test is test_greets and the build writes hello.py with 'hello' exactly once, so the scripted break should be made and caught; the settings change is committed by line 153 before operations.request, so .factory.toml and .gitignore are not among the files the run changed, and only hello.py can be broken.
- A note for the planner: Verified by reading factory/config.py:190-197: the canary's new red_command has {paths} as a word of its own and test_report is set, so _check_red_command accepts it.
- A note for the planner: Setting red_command on the canary also changes its red step: it now runs only the run's test files (tests/test_hello.py) instead of the default test_command; that file fails before the build (greet is not defined), so red should still pass, and the existing known-good test confirms it when it runs the canary.

The planner proposed plan version 1; it was agreed, and approved.

## The approved plan (version 1)

#### FR-185: break what each new test claims, and record the tests that survive

##### Rulings applied

- **The operator, 2026-12-03, after run 202** (`docs/backlog.md`, the idea "a mechanical answer to FR-177's question: after the build, the factory breaks the behaviour a new test claims to prove …"): after the build, the factory breaks what each new test claims to prove.
- **The operator, 2026-12-14** (this run's ask; it will be in the run's record under `docs/runs/`):
  - **"A".** A test that survives its break is recorded as a smell and does not send work back yet. This applies everywhere:
    - the step that proposes breaks is advisory;
    - the step that tries them has only a smell;
    - the review is told a survivor is not a reason to reject;
    - converge is told it is not unbuilt work.
  - **Who builds it.** The factory builds this as a run, and the orchestrator makes its hand-built parts on main before approval (Step 1).
  - **The shape.** An agent proposes the breaks and the factory verifies them, so no mutation tool is needed.
- **The operator, 2026-12-14, answering Q699 in this dialogue (round 3):** "a: take the plan check's fix as written". `tests_caught_breaks` reads the clock once (`since = time.time_ns()`) and passes it to `_tried`. Each break's file gets the modification time `max(since, before.st_mtime_ns) + number * A_SECOND`, and the original's times are put back after `undo()`. A second pass through `test` therefore never reuses an earlier pass's break time.
- **FR-107:** a smell is measured on work that passed and is reported. It never fails the step.
- **FR-152 and FR-176:** the run's test files are run alone with `red_command`, and the JUnit report names each test.
- **FR-184:** no hand-built file is in `edits`. Edits to hand-built files are written below as code.

##### Who it is for

The operator, reading a run's final review and record. Today a test that would still pass with its behaviour broken is found only by reading (runs 202, 203, 223 and 241). After this change, the record says:
- which new tests survived a concrete break, and what the break was;
- which new tests were given no break that proved anything.

##### How the work is split

**Step 1: one commit on main before approval, made by the orchestrator for the operator's review.**

The orchestrator:
1. writes Step 1's FR-185 tests first;
2. runs them on main, sees them fail (S8) and quotes the failures in the commit message;
3. runs the whole suite before committing: the 1,051 tests and the new ones must all pass.

Approval then restarts the run from main's head (FR-125).

The commit holds:
- the hand-built edits below: `factory/engine.py`, `factory/checks.py`, `factory/workflows.py` and `factory/known_good.py`;
- what those edits need elsewhere to keep main's factory and suite working:
  - `factory/inputs.py`'s new input `breaks_found` (`driver.validate` refuses a step input that is not defined), and one helper it shares with two existing inputs;
  - `prompts/propose_breaks.md` (`validate` requires a prompt for each agent step);
  - `tests/conftest.py` and the scripted runs listed under "Suite ripple";
- `tests/test_breaks.py`, with the tests of the check, the input and the wiring.

**Step 2: the build, test-first.**
- The prompts of the two final reviews.
- FR-185 in the spec, and the documents that list the step order.
- The CHANGELOG, written by the documenter.
- The backlog, changed by the architect only.

No step changes a hand-built file.

##### Step 1: the hand-built edits, as code

###### `factory/engine.py`

After `ALREADY_TRUE_FROM`, add:
```python
BREAKS_FROM = "propose_breaks"   # the step whose reply proposes, in `breaks`, an edit each new test should fail under
```

###### `factory/checks.py`

Take `BREAKS_FROM` from `factory.engine` in the existing import. Add `import os` and `import time` (neither is imported today).

**One home for "the files the run changed".** `run_test_files` becomes:
```python
def run_files(checkout) -> list[str]:
    """The files the run has added or changed, and not deleted, since it started."""
    return sorted(name for name in checkout.touched_since_base() if (checkout.path / name).is_file())


def run_test_files(checkout, settings) -> list[str]:
    """The files under the test paths the run has added or changed, and not deleted, since it started."""
    return [name for name in run_files(checkout) if under(name, settings.test_paths)]
```

**One home for "the latest step of this name in this run".** `_known_before` then uses it:
```python
def _latest_step(ctx, name):
    """The latest step of this name in this run, or None."""
    if ctx.store is None or ctx.run is None:
        return None
    return next(iter(ctx.store.query("steps", {"run_id": ctx.run.id, "name": name}, order="-id", limit=1)), None)


def _known_before(ctx) -> set | None:
    """The tests the run's baseline named, as `baseline` kept them, or None where it kept none."""
    step = _latest_step(ctx, KNOWN_TESTS_FROM)
    checks = step.checks if step is not None else None
    found = next((check["known"] for check in checks or [] if check.get("known") is not None), None)
    return set(found) if found is not None else None
```

**A new section after `tests_pass`:**
```python
# ---- breaks: would each new test fail if what it claims were broken? (FR-185) ----

BREAKS_CHECK = "tests_caught_breaks"     # its note is what the final reviews are told (inputs.breaks_found)
BREAK_KEYS = ("file", "find", "replace", "test")    # what a break names; `why` is for the person who reads it
BREAK_SHOWN = 80                                    # how much of a break's text a note shows
A_SECOND = 1_000_000_000                           # in nanoseconds


@register(BREAKS_CHECK)
def tests_caught_breaks(ctx) -> CheckResult:
    """Each break the run's breaker proposed is made in turn, the run's test files run alone with the codebase's red
    command, and the checkout put back at its last commit before the next (FR-185). A smell (FR-107): found when a
    test held under its break, a break proved nothing, a new test was given no break that did, or none was caught.
    The operator's "A", 2026-12-14: measured before it may send work back."""
    settings = ctx.target_config
    if not (settings.red_command and settings.test_report):
        return CheckResult(True, "breaks are not tried on this codebase: it names no red_command and test_report")
    if ctx.checkout.dirty():        # only a break left by a factory that stopped mid-way can be here: `test` committed
        ctx.checkout.undo()
        return CheckResult(False, "the breaks were not tried: the checkout held changes its last commit does not;"
                                  " they were put back")
    needing = _needing_breaks(ctx)      # read from the test step's report, before a break replaces it
    proposed = _proposed_breaks(ctx)
    if not proposed and needing == []:
        return CheckResult(True, "no break was proposed, and none was needed: the test writer named every new test"
                                 " in already_true")
    if not proposed:
        return CheckResult(False, "no break was proposed, so no new test was tried")
    code = [name for name in run_files(ctx.checkout) if not under(name, settings.test_paths)]
    since = time.time_ns()      # later than any break an earlier pass through `test` made (Q699, 2026-12-14)
    try:
        tried = [(entry, *_tried(ctx, entry, code, since, number))
                 for number, entry in enumerate(proposed, start=1)]
    except sandbox.Unavailable as refused:     # a smell is not guarded by the driver as a check is
        return CheckResult(False, f"the breaks were not tried: the tests could not be contained: {refused}")
    made = [entry["test"] for entry, how, _ in tried if how != "unproven"]     # a break that proved nothing tried none
    unbroken = _unnamed(needing, made) if needing is not None else []
    return _breaks_said(tried, unbroken, needing)


def _needing_breaks(ctx) -> list[str] | None:
    """The new tests that should each be given a break: those the test step's report names and the baseline did not,
    less those the test writer named in already_true (FR-176). None where either report is missing."""
    known, cases = _known_before(ctx), _cases(ctx)
    if known is None or cases is None:
        return None
    new = [test for test, _ in cases if _short(test) not in known]
    return _unnamed(new, _already_true(ctx))


def _proposed_breaks(ctx) -> list:
    """What the latest reply of the run's breaker proposed in `breaks` (FR-185); [] where it proposed no list."""
    step = _latest_step(ctx, BREAKS_FROM)
    said = step.produced if step is not None and isinstance(step.produced, dict) else {}
    breaks = said.get("breaks")
    return breaks if isinstance(breaks, list) else []


def _tried(ctx, entry, code, since, number) -> tuple[str, str]:
    """One break, made, judged and put back: ("caught" | "survived" | "unproven", why it proved nothing).

    Each break gets a modification time of its own, later than `since` and than the file's own, and the file gets
    its original one back. So a language that caches compiled files by time and size (Python does, to the second)
    never runs an earlier break's code, from this pass through `test` or an earlier one."""
    unusable = _unusable(ctx, entry, code)
    if unusable:
        return "unproven", unusable
    file = ctx.checkout.path / entry["file"]
    before = file.stat()
    broken = file.read_bytes().replace(entry["find"].encode(), entry["replace"].encode())
    its_time = max(since, before.st_mtime_ns) + number * A_SECOND
    try:
        file.write_bytes(broken)
        os.utime(file, ns=(before.st_atime_ns, its_time))
        return _judged_break(ctx, entry["test"])
    finally:
        ctx.checkout.undo()     # from the commit `test` made, not from memory: a factory that stops here loses nothing
        os.utime(file, ns=(before.st_atime_ns, before.st_mtime_ns))


def _unusable(ctx, entry, code) -> str:
    """Why a proposed break cannot be made as given; "" when it can (FR-185). `code`: the run's changed files outside
    its tests, as breaking a test file proves nothing about the code."""
    named = isinstance(entry, dict) and all(isinstance(entry.get(key), str) for key in BREAK_KEYS)
    if not named or not all(entry[key].strip() for key in ("file", "find", "test")):
        return "it does not name a file, the text to find, its replacement and a test"
    if entry["file"] not in code:
        return f"{entry['file']} is not a file the run changed outside its tests"
    found = (ctx.checkout.path / entry["file"]).read_bytes().count(entry["find"].encode())
    if found != 1:
        return f"the text to find is in {entry['file']} {found} times, not once"
    if entry["find"] == entry["replace"]:
        return "its replacement is the text it finds, so it breaks nothing"
    return ""


def _judged_break(ctx, test) -> tuple[str, str]:
    """The run's test files run alone with a break made, and how the test it names went: caught when a case the
    name covers failed, erred or was skipped; survived when every one held (FR-185).

    Each run deletes and replaces the test step's report, so after `try_breaks` the report on disk is the last
    break's, not `test`'s. Nothing after `test` reads it today; a step that does must not rely on it."""
    paths = run_test_files(ctx.checkout, ctx.target_config)
    ran = _tests_judged(ctx, lambda code: (True, ""), config.red_argv(ctx.target_config, paths))
    if not ran.passed:      # its setup failed, or it did not finish in time
        return "unproven", ran.note.splitlines()[0]
    cases = _cases(ctx)
    if cases is None:
        return "unproven", "the tests wrote no report the factory can read"
    covered = [held for case, held in cases if not _unnamed([case], [test])]
    if not covered:
        return "unproven", "the test report names no such test"
    return ("survived", "") if all(covered) else ("caught", "")


def _breaks_said(tried, unbroken, needing) -> CheckResult:
    """What a person reads of the breaks:
    - how many were caught;
    - each test that survived, with the break that left it standing;
    - each break that proved nothing, and why;
    - each new test given no break that proved anything.

    It passes when none survived, every break proved something, every new test was given one, and one was caught or
    none was needed (FR-185)."""
    def named(entry):
        return f"{entry.get('test')} in {entry.get('file')}" if isinstance(entry, dict) else repr(entry)[:BREAK_SHOWN]

    def broken(entry):
        return f"{entry['find'][:BREAK_SHOWN]!r} -> {entry['replace'][:BREAK_SHOWN]!r}"

    survived = [f"{named(entry)}, broken by {broken(entry)} ({entry.get('why') or 'no reason given'})"
                for entry, how, _ in tried if how == "survived"]
    unproven = [f"{named(entry)} ({why})" for entry, how, why in tried if how == "unproven"]
    caught = sum(how == "caught" for _, how, _ in tried)
    said = [f"{len(tried)} breaks tried: {caught} caught, {len(survived)} survived, {len(unproven)} proved nothing"]
    if survived:
        said.append("these tests still pass with what they claim broken: " + "; ".join(survived))
    if unproven:
        said.append("these breaks proved nothing: " + "; ".join(unproven))
    if unbroken:
        said.append("these new tests were given no break that proved anything: "
                    + ", ".join(unbroken[:FAILING_KEPT]))
    passed = not survived and not unproven and not unbroken and (caught > 0 or needing == [])
    return CheckResult(passed, ". ".join(said))
```

The result has `contained=None` and no `output`, so `driver.produced` gives `try_breaks` an empty record. `_test_output` keeps showing the `test` step's output.

###### `factory/workflows.py`

In `STEPS`, `test` now leads to `on_pass="propose_breaks"`; the rest of its entry is unchanged. After it, add:
```python
    # Would each new test fail if what it claims were broken? A reviewer proposes one break of the run's own lines
    # for each; the factory makes them one at a time and puts the checkout back after each (FR-185). Advice, never a
    # gate: a test that survives its break is a smell, told to the final reviews (the operator's "A", 2026-12-14).
    Step("propose_breaks", "agent", persona="reviewer", on_pass="try_breaks", advisory=True, may_ask=False,
         inputs=("request", "plan", "diff", "test_files"),
         envelope={"breaks": "list"}),
    Step("try_breaks", "code", on_pass="architecture_review", smells=("tests_caught_breaks",)),
```

The other changes:
- `review`'s inputs gain `"breaks_found"` after `"test_output"`. So do `converge`'s, in `SPEC_KIT_STEPS`, which the sprint takes through `_converge`.
- In `SPEC_KIT_STEPS` and `SPRINT_STEPS`, put `_plain["propose_breaks"], _plain["try_breaks"]` right after `_plain["test"]`.
- Tidies and spikes do not change. `_tidy` already sets `test`'s `on_pass="architecture_review"`, and spikes have no `test` step (ask, point 4). A tidy's review is told "No break was tried …".
- In `STAGE_GROUPS["reviewing"]`, add `"propose_breaks", "try_breaks"`.

###### `factory/inputs.py` (Step 1, because `validate` needs it)

**One home for "each check of these names in the run's finished steps".** Three inputs read it: `_failing_tests`, `_readability` and the new `_breaks_found`. Add:
```python
def _checks_named(src, names):
    """Each check of these names in the run's finished steps, oldest first, with the step that ran it."""
    return [(s, c) for s in src.finished for c in s.checks or [] if c["name"] in names]
```
- `_failing_tests`: `ran = _checks_named(src, checks.TEST_RUNS)`.
- `_readability`: `latest = {(s.name, c["name"]): c for s, c in _checks_named(src, ("readable", "shapes"))}`.

What each of them returns does not change.

Add this function, and add `"breaks_found": _breaks_found` to `INPUTS`:
```python
def _breaks_found(src):
    """What the factory found when it broke what each new test claims (FR-185): the latest note of its check."""
    found = _checks_named(src, (checks.BREAKS_CHECK,))
    return found[-1][1]["note"] if found else ("No break was tried: this run added no tests, or this codebase names"
                                                " no red_command.")
```

###### `factory/known_good.py`

In `SCRIPT`, add the breaker's reply after the build's:
```python
    {"envelope": {"breaks": [{"file": "hello.py", "find": "'hello'", "replace": "'goodbye'", "test": "test_greets",
                              "why": "greet would return another word"}]}},
```

In `DRIVER`, line 150's expression gains two chained `.replace` calls, and line 151's single `write_text` is kept. The canary's codebase then names a red command and a report, and ignores the report. `DRIVER` is an ordinary (not raw) triple-quoted string passed to `python -c`, so the newline is written with a doubled backslash in the source of `known_good.py`, and the driver script receives `\n`:
```python
settings = ((target / ".factory.toml").read_text()
            .replace('cycle = "auto"', 'cycle = "sprint"')
            .replace('red_command = ""',
                     'red_command = "python -m pytest -q -p no:cacheprovider --junitxml=test-report.xml {paths}"')
            .replace('test_report = ""', 'test_report = "test-report.xml"'))
(target / ".factory.toml").write_text(settings)
with open(target / ".gitignore", "a") as ignored:
    ignored.write("test-report.xml\\n")
```
The existing `commit -qam` commits both files. With this, the canary tries a real break: `'hello'` occurs once in `hello.py`, and `test_greets` fails under it. The canary's own `test_command` writes no report, so the canary never measures which tests were given no break. It only shows that a break is made and caught.

###### `prompts/propose_breaks.md` (new; Step 1 creates it because `validate` requires it)

Its heading is "Task: break what each new test claims". It holds sections for `{{request}}`, `{{plan}}`, `{{diff}}` and `{{test_files}}`, and says:
- **The edit.** For each test the run added in those files, propose one small edit to a file the run changed outside its tests. The edit breaks exactly the behaviour that test claims to prove, so the test should fail. Where the behaviour lives in a prompt's required wording, break the wording.
- **Keep it small.** Prefer the smallest edit that keeps the code loading: invert a condition, change a returned value, drop a refusal's branch, or move a bound by one. An edit that stops every test proves nothing about one.
- **`find`** must occur exactly once in that file as it is now. Include enough of the surrounding text to make it unique. `replace` may be empty.
- **`test`** is the test's id as the JUnit report names it. For pytest that is `tests.test_x::test_y`, or just `test_y`. A name without its parameters covers every case of a parametrised test.
- **No break** for a test the test writer named in `already_true`: it pins behaviour the run did not change. Every other new test gets one; the factory names any that does not, and any whose break proved nothing.
- **Change no file and run nothing.** The factory makes each break, runs the tests and puts the checkout back.
- **The reply** is `breaks`: a list of objects, each `{"file", "find", "replace", "test", "why"}`.

###### Where Step 1 differs from what it carries over

- **From `_run_alone`.** It uses the same command (`config.red_argv` over `run_test_files`) and the same `_tests_judged`, with the setup run before each break as there. The differences:
  - The exit code judges nothing, because a break is meant to make tests fail.
  - Only the test the break names is read, not every new test.
  - Each run replaces the `test` step's report on disk. This is said in `_judged_break`'s docstring and in FR-185.
- **From `_holding`.** The same "new = named by the report and not by the baseline" rule. It is read from the `test` step's report instead of red's, and is not filtered to tests that held.
- **From `_already_true`.** Proposals are read the same way, but only from the latest attempt (`_latest_step`), because the step runs once per pass through `test`.
- **From `_unnamed`.** Reused to match the named test as red matches `already_true`. A break is caught if any case it covers fails. It survived only if every case held. A test counts as given a break only by a break that was made (caught or survived).
- **From `_cases`.** It counts a skipped case as not held, so a test skipped under its break counts as caught. This is left as a tidy (backlog, below).

###### Suite ripple (Step 1; the orchestrator confirms it by running the whole suite)

An agent step after `test` adds one reply to every scripted change, sprint and spec kit run.
- `tests/conftest.py`:
  - add `BREAKS = {"envelope": {"breaks": []}}`;
  - `script()` places it after `build`;
  - `ORDER` gains `"propose_breaks", "try_breaks"` after `"test"`.
  - With an empty list, scripted runs start no extra pytest. Their `try_breaks` reports a smell, found or passed, and neither ends a run.
- The hand-written lists that pass `test`:
  - `tests/test_dialogue.py`: `BUILD_TO_THE_END`;
  - `tests/test_model_grades.py`: two lists;
  - `tests/test_overrides.py`: two lists;
  - `tests/test_questions.py`: `AFTER_BUILD`;
  - `tests/test_speckit.py`: `kit_script`, and the lists at its two rework tests;
  - `tests/test_sprint_cycle.py`: its entries;
  - `tests/test_cycle.py`: the list beginning `[ARCHITECT, DOCUMENT, REVIEW]`, and its own build reply's run;
  - `tests/test_retro.py`.
- `tests/test_workflow.py`:
  - the `STEPS` path gains `"propose_breaks", "try_breaks"` after `"test"`;
  - the advisory steps become `["propose_breaks", "architecture_review"]`.
- Any other failure the whole suite shows is fixed the same way, never by weakening a test.

###### Step 1's tests: `tests/test_breaks.py` (FR-185), written and seen failing first

The fixture follows `tests/test_narrow_red.py`'s `red`, with a real checkout and a real pytest:
- `NARROWED` red settings (`test_report = "red-report.xml"`);
- committed before the run:
  - `other.py`;
  - a `.gitignore` holding `config.DEFAULT_GITIGNORE` plus `red-report.xml`, as the codebases the check runs on ignore their report. Without it, a report left by the fixture would make the checkout dirty.
- the run writes `calc.py` (`def double(x):\n    return x * 2\n`) and `tests/test_calc.py`, then commits them, as `test` does. The tests are `test_doubles` (`double(2) == 4`) and `test_gives_an_int` (`isinstance(double(2), int)`);
- a fake store, shaped like `WrittenBy`, returns a `propose_breaks` row whose `produced` is `{"breaks": [...]}`.
  - It returns `[]` for a step name it has no rows for (`baseline` by default, `write_tests`). It does not index `self.steps[name]` as `WrittenBy` does.
  - With no `baseline` row, `needing` is None.

**1. One parametrised table, one break per row.** Each row gives what the note says and whether the smell passed. The test also asserts that `calc.py`'s bytes and modification time are as committed afterwards.

| break | says |
|---|---|
| `x * 2` -> `x * 3`, `test_doubles` | `1 caught`; passed |
| `x * 2` -> `x * 3`, `test_gives_an_int` | survived; names the test, `x * 2`, `x * 3` and its why; found |
| `"break it"` (not an object) | does not name a file…; found |
| no `replace` key | does not name a file…; found |
| file `tests/test_calc.py` | not a file the run changed outside its tests; found |
| file `other.py` (committed before the run) | not a file the run changed outside its tests; found |
| find `x` (twice) | 2 times, not once; found |
| find `triple` | 0 times, not once; found |
| replace equal to find | breaks nothing; found |
| test `test_no_such` | names no such test; found |

**2. Two same-size breaks in one reply on `test_doubles`:** `x * 2` -> `x * 3`, then `x * 2` -> `x + 2`. The note says `1 caught, 1 survived`, and `calc.py`'s bytes and modification time are as before. This pins that each break is run on its own code, not a cached earlier one. Its docstring says the test cannot always catch a missing fix: without the `os.utime` lines it fails only when both writes land in the same second, which is likely but not certain.

**3. A checkout with an uncommitted edit to `calc.py`:** found, "were not tried", and `calc.py` is as committed afterwards.

**4. Tests that do not finish:** `timeout=1`, with a red command that sleeps. The break proved nothing, and the note says it did not finish.

**5. Parametrised: which new tests need a break.** The fake store adds a `baseline` row with `known: []`. The fixture runs the red command once over the run's test files, as the `test` step would, to leave its report; the fixture's `.gitignore` keeps the checkout clean.

| proposal | already_true | says |
|---|---|---|
| one break, on `test_doubles` | none | found; "given no break that proved anything: …test_gives_an_int" |
| one break on `test_doubles`, and one on `test_gives_an_int` whose find is `triple` | none | found; "proved nothing", and "given no break that proved anything: …test_gives_an_int" |
| one break, on `test_doubles` | `test_gives_an_int` | passed |
| none | both tests | passed, "none was needed" |
| none | none | found, "no break was proposed" |

**6. No proposal and no baseline row** (no row, or `breaks` not a list): found, "no break was proposed".

**7. A codebase with no `red_command`:** passed, "not tried".

**8. `inputs.INPUTS["breaks_found"]`:** with two finished steps whose check `tests_caught_breaks` has a note, it returns the later note. With none, it returns "No break was tried".

**9. Wiring, parametrised over `STEPS`, `SPEC_KIT_STEPS` and `SPRINT_STEPS`:**
- `test` leads to `propose_breaks`, which leads to `try_breaks`, which leads to `architecture_review`;
- `propose_breaks` is advisory and read-only (`capabilities == "read"`, `may_change == "nothing"`), may not ask, and has the envelope `{"breaks": "list"}`;
- `try_breaks` has the smell `tests_caught_breaks`;
- `review` and `converge` have `breaks_found` among their inputs.

Tidies are covered by their existing path rows. The `_checks_named` refactor is covered by the existing tests of `failing_tests` and `readability`, which must still pass unchanged. The canary's driver is covered by the existing known-good test, which runs it: a driver that fails to load fails that test.

##### Step 2: the build

###### The prompts: the ruling applied in both final reviews (builder)

**`prompts/review.md`:**
- After its test output section, add a section headed `## What the breaks found (FR-185)` holding `{{breaks_found}}`.
- Append to its "Smells" paragraph:

> A test that still passes under the break the factory made to what it claims (FR-185), shown under "What the breaks found", is a smell too: name it in `reasons` for the operator at merge. It is not a reason to reject.

**`prompts/converge.md`:**
- Add the same section.
- Append to its "Smells" paragraph:

> A test that still passes under the break the factory made to what it claims (FR-185), shown under "What the breaks found", is a smell too: name it in `reasons` for the operator at merge. It is not unbuilt work, and it does not change the verdict.

The run record's smells line already carries the note, through `run_record._smells_found`.

###### Documents (builder)

**`specs/001-near-loop-factory/spec.md`:** add FR-185 after FR-184. It states:
- the two steps, and the shape of a break;
- that only files the run changed outside its tests may be broken, because breaking a test file proves nothing about the code;
- each reason a break proves nothing (the table above);
- caught versus survived;
- that new tests given no break that proved anything are named, with `already_true` tests excepted;
- when the smell is found: a survivor, a break that proved nothing, a new test without a made break, or no catch;
- that the checkout is put back from its last commit after each break, with the file's modification time. Each break is given a modification time later than any earlier break's, in this pass or an earlier one;
- that each break's run replaces the `test` step's report on disk, so a later step must not read that report as `test`'s;
- that the final reviews are told, and that a survivor is neither a reason to reject nor unbuilt work;
- that a codebase without `red_command` and `test_report` is not tried;
- that it is hand-built with its check (spec 007; the operator's "A", 2026-12-03 and 2026-12-14).

**`specs/001-near-loop-factory/contracts/workflow.md`:**
- add the two rows after `test` in the plain table, and in the spec kit and sprint tables;
- after the sentence "`architecture_review` is the one advisory step …", add: "`propose_breaks` is advisory too: a failed or malformed reply leaves `try_breaks` to say no break was proposed (FR-185)." The existing sentence is left as it is; a tidy fixes it (backlog, below).
- add `breaks_found` to the inputs of `review` and `converge` in its inputs table.

**`specs/001-near-loop-factory/plan.md`** (the step list at "`factory approve` launches the driver again"): add `propose_breaks` and `try_breaks` after `test`.

**`specs/001-near-loop-factory/quickstart.md`:** in the line that lists the step order, add `propose_breaks` and `try_breaks` after `test`.

**`README.md`:** add the two rows to the step table after `test`.

###### Step 2's tests (test writer: `tests/test_breaks.py`, beside Step 1's)

One parametrised prompt test:
- `review.md` holds `{{breaks_found}}`, "still passes under the break the factory made" and "It is not a reason to reject";
- `converge.md` holds `{{breaks_found}}`, the same first phrase and "It is not unbuilt work".

These are phrases only the required wording has (the lesson of run 202's retro).

###### Documenter

`CHANGELOG.md`: one entry for FR-185.

###### Architect: the backlog entries this run answers (it alone closes them, naming this run)

**Close** this entry, answered by FR-185 as a smell under the operator's "A" of 2026-12-14: "a mechanical answer to FR-177's question: after the build, the factory breaks the behaviour a new test claims to prove (a mutation of the change's own lines, or of a prompt's required wording) and requires that test to fail; a test that still passes is sent back."

**Add** these entries:
- **To decide** (the operator's "A", 2026-12-14): after a few runs of FR-185, judge how fair the breaks are and whether a survivor should send work back.
- **Tidy:** a test skipped under its break counts as caught (`_cases` treats a skip as not held).
- **Tidy:** `try_breaks` runs the setup command before every break, and has no limit on the step as a whole. Run the setup once, and cap the breaks or the time.
- **Tidy:** give `propose_breaks` the exact JUnit ids of the new tests that need a break (what `checks._needing_breaks` knows), so it need not guess them on a codebase that is not Python. `_cases`, `_known_before` and `_already_true` read a check's context, not an input's sources, so this needs them to take the checkout, settings and store instead.
- **Tidy:** `contracts/workflow.md` says "`architecture_review` is the one advisory step", but `retro` was advisory already.
- **Tidy:** the architect's general fix for smells run unguarded against `sandbox.Unavailable` in `driver._smells`. FR-185's check guards itself for now.

##### Settled from the artifacts, not asked

- **The persona:** the reviewer, read-only, so a different eye from the test writer's and the builder's.
- **No proposal:** found when a new test needed a break, or when that is unknown. Passed when every new test is in `already_true`.
- **A break that proved nothing:** counts as no break for its test, and makes the smell found, so the measurement the operator's "A" asks for is not flattered by unusable proposals.
- **A failed proposer:** `propose_breaks` is advisory, so a failed or malformed reply never stops the run (the ruling applied whole). `try_breaks` then says no break was proposed.
- **What a break may touch:** only files the run changed outside the test paths. Hand-built files are never in the run's diff.
- **Putting the checkout back:** after `test`'s commit, and with `propose_breaks` read-only, an uncommitted change can only be a leftover break. Putting it back is safe.

##### Left for the operator at merge

None: every document this change makes out of date is given to a step above.

### The estimate

Step 1 (the orchestrator, on main): about 250 lines of hand-built code and prompt, tests/test_breaks.py with 9 tests (two of them parametrised tables), and the suite ripple across about ten scripted-run files; the whole suite (about 5 minutes) run at least twice. Step 2 (the build): a small change run of two prompt edits, five documents, one parametrised prompt test, the CHANGELOG and the backlog, plus the new propose_breaks and try_breaks steps on its own run (about 1-2 minutes for a few breaks). That is about 40-55 minutes of steps and $14-19, between runs 222 and 241, because the build itself is small and the weight is in Step 1.

Beside it, from the factory's own records, the last 5 runs of this kind on this codebase that were accepted:

- Run 241 (accepted, 2026-12-13): 62 minutes of steps, $21.51
- Run 223 (accepted, 2026-12-11): 72 minutes of steps, $22.26
- Run 222 (accepted, 2026-12-11): 50 minutes of steps, $16.04
- Run 221 (accepted, 2026-12-11): 23 minutes of steps, $5.31
- Run 219 (accepted, 2026-12-11): 31 minutes of steps, $9.49

### Notes raised on this plan, not taken into it

Notes never hold the dialogue open; the plan above is what is built. Reply with any you want taken.

- the plan check: Verified by reading factory/known_good.py:143-167: DRIVER is a """-quoted string, and the planned .replace arguments ('red_command = ""', 'test_report = ""' and the two quoted values) never put three double quotes in a row, so the string still closes where it should; with the doubled backslash the driver script receives \n.
- the plan check: Verified by reading factory/known_good.py:110 and 130: the canary's test is test_greets and the build writes hello.py with 'hello' exactly once, so the scripted break should be made and caught; the settings change is committed by line 153 before operations.request, so .factory.toml and .gitignore are not among the files the run changed, and only hello.py can be broken.
- the plan check: Verified by reading factory/config.py:190-197: the canary's new red_command has {paths} as a word of its own and test_report is set, so _check_red_command accepts it.
- the plan check: Setting red_command on the canary also changes its red step: it now runs only the run's test files (tests/test_hello.py) instead of the default test_command; that file fails before the build (greet is not defined), so red should still pass, and the existing known-good test confirms it when it runs the canary.

## How it follows the ideals

- Well-defined layers: the proposal (fuzzy, read-only agent) acts only through the discrete check that makes, judges and undoes each break (S2), and the final reviews read it through one named input, breaks_found.
- Readable code: each part of the check is a small named function (_needing_breaks, _proposed_breaks, _tried, _unusable, _judged_break, _breaks_said) with named intermediate values and a docstring saying why.
- Least code, one home (S9): run_files, _latest_step and _checks_named each give a repeated lookup one home, and the check reuses _tests_judged, red_argv, _cases and _unnamed instead of copying them.
- Follows Python's paradigms: plain functions, tuples and list comprehensions in the codebase's existing style; the bytecode-cache hazard is handled with os.utime, as Python's own caching rule requires.
- Parametrised tests: the outcomes of a single break, the 'which tests need a break' cases, the wiring across the three workflows and the two prompts are each one table.
- S8: Step 1's tests are written and seen failing on main before its code, and Step 2's prompt test before the prompt edits; each names FR-185.
- S7: a codebase opts out by leaving red_command or test_report empty, and the breaker's guidance lives in a prompt that can be changed without touching the check.
