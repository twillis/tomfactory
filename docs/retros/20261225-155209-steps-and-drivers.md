---
kind: retro
run: "20261225-155209-steps-and-drivers"
date: 2026-12-25
outcome: "Built and converged (converge passed on attempt 2); all five scenarios bound; operator approved without comment; awaiting merge."
cost: "$25.87"
minutes: 128.3
---

# Retro: steps and drivers

Run record: [[20261225-155209-steps-and-drivers]]

## What worked

- Converge passed on its second attempt ($0.78). Every item of the approved plan is in place: the gate and workflow entries, the glue readers, the settings checks, the four prompt sections, FR-206, the manual, the changelog and the backlog moves (converge, reasons).
- All five of the operator's scenarios are bound, and each Then step asserts what its sentence says (converge, reasons).
- The planning dialogue settled in two rounds, at $8.62 for its speakers.
- Review did not hide its findings. Architecture review and converge each named the S9 breaks and the readability problem, with a fix, and logged them in the backlog.
- No doc was made untrue by the change (converge, reasons).

## What did not

- write_tests took 8 attempts ($8.06 in all) and build took 9 ($4.42). Red failed at attempts 2, 3 and 7. The test step failed at attempts 2, 4, 7 and 8.
- Red and test run the full suite, which takes about 487 s per run. The 8.2 to 8.5 minute rows are three red checks (25.0 minutes) and four test runs (32.8 minutes): about 58 of the 128.3 minutes.
- The scenario split did not hold. Scenario 1's build wrote reaching_past, own_path and _check_glue whole (write_tests, attempt 4), so later scenarios had little left to fail on. Scenario 3 had nothing left to build (attempt 5). The guard-only scenarios could not pass red, because red consults already_true only when a new test fails (attempts 4 and 8).
- Test volume: 413 lines were added against a 300-line budget. Nothing stopped the run, and S9 asks that test volume be proportionate to the code.
- S9 was broken by design. The plan asked for the warn-versus-refuse decision, and the "none named" text, to be made in both checks and inputs. The decorator-name read appears three times in glue.py. held_to_layers repeats manual-reading helpers that already exist. Each was logged for a tidy, none was fixed.
- The operator's readability ideal was broken. The When step _reaching chooses its run from a ctx['goes_on'] flag set by the Given steps (converge, reasons).
- A requirement's wording has no test. The scenario 4 Then step checks that the prompt holds the vocabulary names, not the instruction to reuse them before writing new ones (converge, reasons).
- The build's first smell was lines_within_length at specs/001-near-loop-factory/spec.md:440, a line of 1049 characters against the 120 limit. The figures do not say it was cleared.
- Warn mode is shown end to end only at write_tests. No warning smell is driven through mend_tests, strengthen_tests or tidy_tests (converge, reasons).
- The planner's round 1 cited backlog entries by line number, which the plan rules forbid. The planner had to read the file to find the text (dialogue_planner, attempt 2).
- Planner notes 2 and 13 were not taken into the plan, but Part A applied them anyway, so the build could not be held to them either way (converge, attempt 1).

## The refinement

- The planning dialogue asked 0 questions. 0 of them were measurements.
- Nothing needed settling by a ruling beforehand. The operator's rulings (warn first, refuse after the move, moves kept separate, "All 3") did not disagree. The open choices (location, setting shape, what counts as own code) were left to planning, which settled them in plan notes 3, 4 and 12.
- Two facts the run had to discover could have been measured before the run:
  - Scratch codebases load no pytest-bdd plugin, so real scenario glue cannot run through to acceptance. This shaped the second try of scenario 1 and the whole-run tests.
  - The factory's editable install puts its own tests package on every subprocess's sys.path, so `tests.drivers.numbers` cannot be imported in a scratch codebase. The agent found this by reading the .pth file (write_tests, attempt 2).
- Red's guard rule (already_true consulted only when a test fails) was a fact about the factory's own step. It could have been checked against the plan's guard rows before the scenario split was fixed.
- The request's list of what the change depends on was not complete. The plan had to add the pytest-bdd loading question for scratch codebases, the driver import path, and the guard-scenario behaviour of red. Nothing in the request's list named them.
- No two rulings disagreed.

## Opportunities

- Have the planning step measure the two environment facts (pytest-bdd loading in scratch codebases, and the tests package shadowing) before it writes the plan. Change the analyst or planner prompt to require the measurement.
- Make red accept a scenario whose new tests are all listed in already_true, or make the planner name the tests that go with each guard scenario. Change the red check.
- Have red run only the scenario's own tests, and keep the full suite for the test step. That would have saved about 25 of the 128 minutes in this run. Change the red step's test selection.
- Have the planner's prompt check that any decision made in two places gets one home, since S9 is in the constitution. Change the planner persona.
- Have write_tests show its line budget and stop at it, so the 413-against-300 overrun is caught while writing.
- Run a tidy before the warn-to-refuse flip to take the S9 fixes (config.glue_refuses, glue.layers and where, the _called_name helper) and the _reaching flag. Make it the operator's call when the flip happens.

## Threats

- Until the S9 fixes land, a change to the fail-safe or the addition of a third mode could leave the prompt and the gate disagreeing about what is enforced.
- Real pytest-bdd glue never ran through to acceptance. Scratch codebases used fakes, and the sent-back scenario's second try swapped the glue for a unit test. The refuse path's real behaviour is unmeasured.
- Warn mode is exercised end to end only at write_tests.
- The factory's own .factory.toml names no vocabulary or drivers, so FR-206 does not yet apply to the factory's own glue. That is the operator's decision.
- The operator approved without comment. The record holds no view on the warn-then-refuse trigger or on the 413-line overrun.
- Coverage was not measured, and the test-line budget was exceeded.
