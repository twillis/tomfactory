---
kind: retro
run: "20261203-103251-frictions-commands"
date: 2026-12-03
outcome: "Converged: items 4, 5, 6, 8 and 9 built as the plan describes; full suite passes (863 passed, 63 skipped); not yet merged, with README.md:298 still to reword"
cost: "$9.51"
minutes: "31.0"
---

# Retro: frictions in the factory's commands and its driver

Run [[20261203-103251-frictions-commands]]

## What worked

- All five items (4, 5, 6, 8, 9) were built as the approved plan describes, and no hand-built file was changed (converge, reasons).
- Every planned test that needed new code failed before the build and passes after it. The suite passes at 863 passed, 63 skipped (converge, reasons).
- The change stayed within the test budget: 206 lines of tests added against 300, with 3 lines removed or rewritten and no test file deleted (measured).
- The architect's reading of `workspace.py:223` caught that `files_changed_since_base` does not see untracked files, so resume now refuses a restart when untracked files are present (architecture review; converge, reasons).

## What did not

- The planning dialogue ran twice: $5.45 and 14.0 minutes across both attempts, 57% of the run's cost. The planner's second attempt still missed the untracked-file gap that the architect caught in the first.
- Architecture review left two warnings unapplied, both logged to the backlog instead. The moved route in `operations.py` repeats `dialogue_step.on_moved` rather than using `workflow.after_wait`, against S9's "one home" rule. `_codebase_moved` in `driver.py` spans only the first to last restart, which is wrong once resume restarts a run that approval already restarted. S9 was the rule the build should have caught.
- The build passed attempt 1 with smells outstanding: a 128-character line at `factory/speckit.py:107`, a 195-character line in the change record, and `cli.py:status` at cognitive complexity 17 against a limit of 15.
- The answer tests pin behaviour the command already had and passed before the build. S8 asks that every requirement's tests fail first. The plan says why these cannot, but the red step did not flag it.
- `write_tests` cost $1.47 and 4.0 minutes partly because no test helper stops a run as needs-me at a chosen step; the tests were built by hand from approve, a launcher and `driver.end_run`.
- The document step created a stray placeholder at the workspace root. It is listed under delete and removed by the factory.
- `README.md:298` still says a resumed run carries on "from where it stopped", which is untrue for a run restarted from the head. The plan quoted wording that the README does not contain.

## The refinement

- The planning dialogue asked 0 questions, of which 0 were measurements. The planning dialogue asked nothing.
- Settled before the run, the following could have been (none of them asked):
  - The `answer --by orchestrator -- 176` form is "shown in the README". It is not, in the README or the playbook; a grep before the run would have shown it, and the plan had to add the text.
  - Item 5's `answer --file` plain-text case: `_answer_batch` already does this for one question. The change record does not say which case failed in run 176, so the plan could not name it; a check of run 176's record would have.
  - `files_changed_since_base` is named as a dependency, but it cannot see untracked files. A measurement (create an untracked file, then call it) would have shown the blind spot before the run.
  - The plan's quoted README words ("from the step it stopped at") do not appear in `README.md:298`. A grep would have shown it.
- The request's dependency list was not complete. The plan had to add the untracked-file rule for resume, and the README `--` section. The build also found that `tests/test_docs.py` requires a module-map row for every factory module, which neither the request nor the plan named, so `outline.py` needed a README row.

## Opportunities

- Check the request's claims against the repository before the run: grep for each file or wording it cites, and record which case a named failure came from. That one check would have removed the `--` README gap, the item 5 ambiguity, and the README wording mismatch. The refinement step is where it belongs.
- Have the planner read the body of each function the request lists as a dependency, and name what it cannot see. The architect found the untracked-file gap by reading `workspace.py`; the planner's second attempt did not.
- Give the test suite one helper that stops a run as needs-me at a chosen step. It would replace the hand-built approve, launcher and `end_run` setup that cost $1.47 and 4.0 minutes.
- Put the S9 check into the build step: before adding a route or a repeated computation, look for the existing home, and fix smells on its own added lines before passing.

## Threats

- `README.md:298` will mislead a reader about resume until it is reworded. It is not a hand-built file, so the operator or the next run must change it.
- Two architecture warnings are in the backlog, not in the code. The `_codebase_moved` span is a correctness gap for any run restarted more than once.
- Architecture suggests `run_record.py render` should nest the approved plan with `outline.nested`, as `fill` now does. The record does not say this was applied, so the run-170 viewer symptom may not be fully fixed.
- `factory/checks.py:498` (hand-built) still uses the old method. The plan left this to the operator, and it remains open.
- The watch case of a named run that is queued was not handled; architecture suggested saying or refusing. Run 176's and 180's cases are covered, but this one is not.
- The item 5 tests have no red proof, so the answer behaviour is pinned rather than shown to fail first.
