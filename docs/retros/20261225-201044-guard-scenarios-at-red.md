---
kind: retro
run: "20261225-201044-guard-scenarios-at-red"
date: 2026-12-25
outcome: "converged: every plan step built, tests after the build passed; FR-205 in spec.md left for the orchestrator at merge"
cost: "$7.79"
minutes: "34.7"
---

# Retro: guard scenarios at red

Run: [[20261225-201044-guard-scenarios-at-red]]

## What worked

- Red settled on the run's own tests. Both red steps passed in 0.5 minutes each, against the eight-minute whole-suite fallback the request describes.
- Every new test was named in already_true, so no test was sent back for a "pass before" failure, the loss this change fixes.
- The tests after the build passed: `1732 passed, 67 skipped, 5 deselected, 2 warnings in 489.46s`. The run added 164 lines of tests, within the budget of 300.
- The converge step found every plan step built, and each Then step's function asserts what its sentence says. The operator approved without comment.

## What did not

- The whole suite still ran twice, at baseline and at test (8.2 minutes each): 16.4 of the 34.7 step minutes, 47%.
- The dialogue ran twice, 11.5 minutes and $4.71 in all. Its planner and architect disagreed on unit case (b): the plan check pinned its summary and the architect dropped it, so one note was declined against the other.
- write_tests (attempt 1) named its driver `tests_red_ran`. Red passes the driver file to pytest by name, so pytest collected it as a test. It needed `__test__ = False` to get past the S8 marker gate. The architecture review flagged it as a warning, and the rename went to the backlog, not the build.
- propose_breaks passed ($0.28, 0.3 minutes) but counted no break, because the behaviour lives in the hand-built Part A of `factory/checks.py`. `scenarios_caught_breaks` now reads "not checked", and the prompt says nothing about this case.
- The architecture review found `red-report.xml` spelled in four places, against S9's MUST that a repeated thing has one home. The plan did not name it, and the review logged it to the backlog rather than the build. The table test also asserts pytest's "2 passed" text, though `tests_red_ran` was added to read the names.
- Build attempt 1 flagged three added lines over 120 characters, all in spec documents (up to 1945 characters). The record does not show that attempt 2 cleared them.

## The refinement

- The planning dialogue asked 1 question. It was a measurement, answered by the orchestrator, so 1 of 1 questions was a measurement.
- Could have been settled before the run: whether the factory that drives the run carries main's `checks.py` with Part A (`_run_alone` containing `none_failed = alone.exit_code == 0`). This is a measurement: check the factory before the run starts. A factory without it falls back to the whole suite and fails red with "pass before", the very loss this change fixes.
- Not a question, but a disagreement a ruling could have settled: whether unit case (b) must pin its summary. A ruling on that before the dialogue would have left one fewer note to decline.
- The request as given carries no list of what the change depends on. By the record, the plan had to add two dependencies: the exit-code path (`CheckResult.exit_code` exists, but `_tests_judged` never sets it, so a Part A edit outside the changed function was needed; the record does not say when that edit was made), and the S8 fail-first precedent for hand-built changes, which every plan of this kind must argue again.

## Opportunities

- Check the factory's Part A before the run starts, as a start-up check, so a stale process cannot silently fall back to the whole suite. Where: the run start, in the orchestrator's pre-run check.
- Tell write_tests that driver functions must not begin with `test`, because red passes driver files to pytest by name. Where: the write_tests prompt. Rename `tests_red_ran` to `names_red_ran` in the next run that touches it, as the backlog holds.
- Tell propose_breaks what to record when a scenario's behaviour is hand-built outside the run's diff: a stated "not applicable" with its reason, so `scenarios_caught_breaks` reads as decided. Where: the propose_breaks prompt.
- Have architecture_review send breaches of a constitution MUST (S9's one home) back to the build, not to the backlog. Where: the review step's disposition. This is the one finding of this review the constitution itself requires to be fixed.

## Threats

- A stale factory process reverts to the whole-suite fallback without any warning, and red then fails with "pass before" as before.
- FR-205 at `specs/001-near-loop-factory/spec.md:439` still says red fails each scenario's new tests, which is now false for scenarios whose new tests all hold. It is outside the documenter's paths, so the orchestrator fixes it at merge.
- The S8 rule says tests must be seen to fail first. The guard tests pass before the build by design, and the plan met the rule by precedent, not by amendment. Whether the constitution needs a clause for guard tests is for the operator to decide.
- Red's focused run now depends on pytest's collection rule and on its summary text. The table test `test_anything_but_a_new_test_failing_is_settled_by_the_whole_suite_as_before` no longer matches what it checks.
- No test covers a run with baseline names where a changed helper breaks an older test; only the last scenario's whole-suite step catches that. A new test skipped in the focused run is never judged at red.
- The record does not show that the 74 test lines removed or rewritten were checked for weakening, which S8 forbids.
- The figures do not add. The step rows sum to 34.5 minutes and $7.80, against the recorded 34.7 and $7.79, probably rounding. The recorded totals stand.
