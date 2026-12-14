---
kind: retro
run: "20261214-120110-tests-survive-breaks"
date: 2026-12-14
outcome: "converge passed; test passed (1016 passed, 67 skipped); the figures give no break counts"
cost: "$16.61"
minutes: "49.9"
---

# Retro: tests-survive-breaks

Run record: [[20261214-120110-tests-survive-breaks]]

## What worked

- The plan check caught a real defect before build. `_tried` reused break times on a second pass, so a same-size break could run an earlier break's cached code and report a wrong outcome with nothing to say so. The operator answered "a: take the plan check's fix as written", and the build followed it.
- The build passed on its first attempt ($0.60), and the test step passed on its first attempt (5.5 min, $0). The run added 11 test lines against a budget of 300, as one parametrised test with a row per final-review prompt, which is what S9 asks for.
- Converge caught where the build had drifted from the approved plan (the `propose_breaks` inputs row, `test`'s `on_pass`, the "Tidy" labels) and brought the documents into line with main ($0.32).
- Architecture review gave specific, checkable warnings: the missing whole-step limit on `tests_caught_breaks` and the unguarded `sandbox.Unavailable` in `driver._smells`.

## What did not

- The planning dialogue cost most of the run: $14.27 of $16.61 (86%), and 34.8 of the 49.9 step minutes (the sum of its rows). It reached its $10.00 budget at $10.34 before the question came up. The operator then answered "yes" to $10.00 more, and $3.93 was spent.
- Known rules were broken in the plan. The planner's code had a 121-character line, which the 120-character limit flagged in attempts 2 and 3 ($1.18 and $0.67 for those planner rounds).
- The step-count misses in planner attempts 6 and 7 ($0.48, $0.43), and the README ownership question in `recheck_plan` ($0.59), came from documents the plan did not name. Step 1 also changed the README after the plan was approved, so the approved plan went stale on a document it had given to the builder.
- The backlog still said a surviving test "is sent back", which contradicts the operator's 2026-12-14 ruling. The analyst flagged it in attempt 1, so a reader of the backlog alone would have planned a gate that had been ruled out.
- The build added changes the plan did not ask for (the `propose_breaks` row, `test`'s `on_pass`), and it followed a spec-kit "sprint table" the plan named but the document does not have.
- The figures do not show how the breaks went. `try_breaks` passed in 0.1 min ($0) and `propose_breaks` in 0.2 min ($0.17). No count of breaks proposed, applied, unproven or survived is in the record, and no survivor is named in any final review. The architect's Q698 figure of about 760 s for the break setup is far above 0.1 min. The figures stand, so this is the disagreement: the record cannot say which is right.
- The test count does not reconcile. Main was measured at 1,051 passing tests. This run's test step reports 1016 passed and 67 skipped, and the figures record no tests removed. The record does not explain the gap.
- The smell paragraph was written into both `prompts/review.md` and `prompts/converge.md`, not into one shared fragment. Build attempt 1 also left eight over-length lines in spec documents, recorded as smells, not blocking.

## The refinement

The record lists three planning questions (rounds 1, 3 and 4). Round 2 is not in the record. One of the three was a measurement: round 1 asked for the wall time of one red run and the count of new tests, to size a cap on breaks. The other two were a question on the `_tried` fix (round 3) and a budget question (round 4).

What refinement could have settled before the run:
- Two rulings disagreed: the backlog said a surviving test is sent back, and the operator's 2026-12-14 ruling says it is recorded as a smell. Updating the backlog entry on the day of the ruling would have settled it.
- The round 1 measurement could have been taken on main before the run. The answer reached the planning through the architect (about 760 s against the 1800 s step timeout), but the record shows no ruling on whether a cap is needed in this run, and the architect still raised it as a warning.
- The `_tried` defect is a fact that a test could have shown: running the break mechanism twice on one checkout with an unchanged file. The request named no such test.

The request's list of what the change depends on was not complete. It named `checks.py` and `workflows.py`. The plan had to add `inputs.py` (planner attempt 2), the step-count documents (`README.md`, `plan.md`, `quickstart.md`, `contracts/workflow.md`; planner attempt 7), and the README step table that Step 1 changed after approval (planner attempt 6).

## Opportunities

- Update the backlog entry in the same edit as any operator ruling that changes it (`docs/backlog.md`). This would have removed the "sent back" conflict before planning.
- Add one test that the README step table matches `workflows.STEPS`, and drop the hand-written step counts from the prose (the architect's suggestion, across `README.md`, `plan.md`, `quickstart.md` and `contracts/workflow.md`). This targets the planner's attempts 6 and 7.
- In `checks._judged_break`, count a test skipped under its break as unproven, not caught. Otherwise a skip can read as a survivor or a catch.
- Put the 120-character limit for plan code and the rule "a listed input needs no placeholder" into the planner's prompt. The line-length smell and the `inputs.py` miss both came from the planner.

## Threats

- The break step has no whole-step limit, and the figures do not show how long it takes with more new tests. The architect's 760 s against a 1800 s timeout is the only measure, and it is not in this run's figures.
- The fairness measurement the operator asked for, over a few runs, has no data yet. This run's figures do not count breaks, so the "measure first" ruling cannot be judged from this run.
- `checks.py` and `workflows.py`, the code that judges breaks, are hand-built and were edited on main before approval, so this run's own gates did not cover that change.
- The 1,051 to 1016 gap is unexplained (see What did not). Until it is checked, the suite cannot be called unchanged.

## Friction

- The backlog's "sent back" text contradicted the operator's ruling.
- The plan template does not say a listed input needs no placeholder; finding that `inputs.py` was needed took a read of `driver.validate`.
- The step-count documents are not listed anywhere, so each one was found by hand.
- The plan named a sprint table in `contracts/workflow.md` that the document does not have.
- The standing documents were said to be copied into `.factory-main/`, but only the constitution is there.
- The plan was approved before Step 1 merged, and Step 1 then changed the README table.
- The figures give no count of breaks, so the break step's result could not be reported.
