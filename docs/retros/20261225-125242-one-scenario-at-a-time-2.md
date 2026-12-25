---
kind: retro
run: "20261225-125242-one-scenario-at-a-time-2"
date: 2026-12-25
outcome: "Converged; every step after the planning dialogue passed on its first attempt; the operator approved without comment"
cost: "$18.67"
minutes: "60.1"
---

# Retro: building one scenario at a time

Run record: [[20261225-125242-one-scenario-at-a-time-2]]

## What worked

- Build, test and breaks passed on their first attempt. Build: $2.31, 4.3 min. Test: 1670 passed, 67 skipped, 473.89s. try_breaks passed in 4.1 min. No build or test step was retried.
- The round-2 points caught two faults before any code: the `_engine_inputs` signature break, and a scenario 5 glue that would never have reached `scenarios_pass`. Both were settled by the orchestrator's answer and carried into the plan.
- The run 292 failure is answered in the code: the tidy glue now asserts that the first test step's `scenarios_pass` failed and names both unbound scenarios (converge, reasons).
- Docs match the code (converge): `docs/manual.md`, `CHANGELOG.md`, FR-109 and FR-205.

## What did not

- The planning dialogue cost $9.48 of $18.67 (51%) and 21.0 of 60.1 minutes (35%) over three rounds: $3.70, $3.83 and $1.95.
- The test list ran over budget. The tests added 345 lines against a budget of 300, and write_tests cost $4.75 over 11.0 minutes. Constitution S9 says test volume MUST be proportionate; the plan listed the set that overran, and converge passed it as "a smell, not a reason to reject".
- Constitution S9 (repeated code MUST be given one home) was broken twice. The scenario's title and place are worked out in `inputs._scenario` and `run_record.step_message`, and the current index in `records._scenario_start` and `records.building`. Build passed it; architecture_review flagged it; converge's own reasons call it "broken" and still passed.
- Readability limits were passed by the build. `run_record.py` `render` is at complexity 21 and `_written_by` at 17, against a limit of 15. Three added lines are over the 120-character limit: `tests/test_building_one_scenario_at_a_time.py:17` (121) and `specs/001-near-loop-factory/spec.md:291` and `:439` (1611 and 1781 by the factory's count).
- S8 was at risk in the plan. The plan marked the `counting_starts` guard cases as already true, but they test a function the build creates, so they could not be seen to fail first. write_tests had to move them one layer up.
- Round 3's planner worked from the round-1 draft, not the revised plan, so round 2's decisions were worked out again. Round 3 cost $1.95.
- The dialogue agents could not read run 292's branch (no shell, outside their permissions). Plan version 4 was rebuilt from main and the request. The record the change answers was not read by the planning step.

## The refinement

- Two questions appear in the record: Q785 (the FR-109 attempt counting, settled by the operator's "b") and Q867 (round 2, four blocking points, answered by the orchestrator). None asked for a measurement.
- Could have been settled before the run:
  - The request said one unbound scenario would catch run 292's survivor. `checks.py:687` needs two. A fact that could have been read from the code before the ask was written.
  - The `_engine_inputs` signature change breaks three tests the builder may not edit (`tests/test_a_run_ends_saying_what_it_left.py:49`, `tests/test_converge_send_back.py:47`, `tests/test_trying_breaks_quickly.py:183`). A grep before the run would have listed them.
  - The Failing column depends on whether the codebase names a `test_report` (`checks.py:553-559`, `591`). The ask's "failing and passing results" rule was only partly met on such a codebase until the answer fixed it.
  - FR-109 (attempts on new work) was open until the operator's "b". It needed a ruling before the run, not during the dialogue.
- The request's list of dependencies was incomplete. The plan had to add: the three test call sites; FR-205's text (cited by Part A, absent from `spec.md`); a plain passing test for the scratch codebase; and a note that run 292's branch had to be pasted in, since no agent could read it. The `FAILING_FROM` constant landed in `records.py` because `engine.py` is hand-built, and no hand-built change was named for it.

## Opportunities

1. The planner's prompt (`dialogue_planner`): count the plan's test list against the codebase's 300-line budget before the plan is shown. That keeps write_tests from starting over budget.
2. Converge's prompt: a Part II MUST that is known broken (S9 duplicates) is a reject, not a note. Converge passed one this run.
3. Workspace setup (hand-built, the orchestrator writes it): copy the named prior run's record into the workspace, as `.factory-main/` holds main, so the planner reads the record it is asked to follow.
4. The request template: when a request changes a function's signature, list its callers in tests; when it cites an FR, include the FR's text in `spec.md`.

## Threats

- The per-scenario build is not yet run by the factory. This run's figures show the old whole-run flow: one write_tests, one red, one build, one test. The new flow is proven only by the glue's fake build until a real run uses it.
- check_scenario_breaks passed in 0.0 minutes. The record does not say which breaks it tried, so the fix for run 292 (the tidy glue fails when the rule is removed) rests on reading the glue, not on a break measured here.
- The test run shows 67 skipped and 5 deselected, with no earlier count to compare. Coverage was not measured.
- Two readability warnings were passed by the build. If they stay warnings, complexity grows unseen.
- `red`'s constant still lives outside `engine.py`. Renaming that step is two edits until the orchestrator writes the move by hand.
