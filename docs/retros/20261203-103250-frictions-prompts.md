---
kind: retro
run: "20261203-103250-frictions-prompts"
date: 2026-12-03
outcome: "Built and converged: all planned edits are in the diff and 836 tests pass. Merge waits on two operator decisions: the 'not measured' wording in README and FR-101, and the lines_within_length docstring in hand-built checks.py."
cost: "$6.97"
minutes: "22.8"
---

# Retro: frictions in what agents are told

[[20261203-103250-frictions-prompts]]

## What worked

- All fifteen planned edits are in the diff with the planned wording and placement. No hand-built file was changed.
- Test first held. The three planned tests failed before the build (15 failed) and pass after it (836 passed, test step 3:49).
- Test volume stayed within budget: 79 lines added against a limit of 300, none deleted.
- The architecture review and converge caught the stale wording and duplicates before merge, and named a fix for each.
- The operator approved without comment. There are no operator words to quote.

## What did not

- The build left five lines over 120 characters (one at 176, one spec line at 1692). It also left `close_round` at complexity 20 against a limit of 15. The architect suggested extracting the loop; nothing in converge acted on it.
- The plan said "Left for the operator at merge: Nothing". That is false: the `lines_within_length` docstring in `checks.py` still says documentation is not measured. The plan check's notes on README 708–712 and FR-101 were declined, so those contradictions stand.
- The stuck cap `min(attempt_limit, STUCK_AFTER)` went into `dialogue.py`, not into `workflow.round_outcome`, which is hand-built. The request says to name such a change and leave it to the operator, not work around it.
- Item 7's premise did not hold: `prompts/document.md` already tells the documenter its paths. The record does not show the item was withdrawn. The stray file it describes is from a run not in this codebase, so it could not be checked.
- The architect was given the old "moved whole" sentence while reviewing its own prompt.
- The test run reports 63 skipped and 1 warning. The record does not say what they are.
- Per-row costs sum to $6.96 and the dialogue speakers to $4.72, a cent short of the stated $6.97 and $4.73. This note uses the factory's stated totals, as item 16 asks.

## The refinement

- Questions the planning dialogue asked: 0. Of those, measurements: 0. Nothing was asked, so nothing was settled by a question.
- Frictions the speakers raised that refinement could have settled before the run:
  - Two rulings disagreed. Item 1's "two rounds" conflicts with FR-120's attempt limit. The count is decided by `workflow.round_outcome` against `run.attempt_limit`. Refinement could have named that and ruled whether item 1 amends FR-120 before the run.
  - Something the change depends on was missing from the list: `workflow.round_outcome` and the `lines_within_length` docstring (both hand-built), and the README 708–712 and FR-101 wording. The plan had to add these, and missed the docstring.
  - A fact could have been measured first: `prompts/document.md` already gives the documenter its paths. Reading that file before writing item 7 would have shown it. The stray-file evidence sits in a run not in this codebase; the operator could have supplied that record, or dropped item 7.
- The request's list was not complete. The plan had to add the README and FR-101 wording, and the FR-120 and FR-153 amendment notes, and it missed the docstring.

## Opportunities

- Change record: for any item that changes a count or a limit, name the function and setting that decide it, and the FR it amends. This would have saved the driver-code read the analyst reported and surfaced the FR-120 conflict before planning.
- Planner persona and planner prompt (`personas/planner.md`, `prompts/dialogue_planner.md`): do not write a number the code derives. Say "at the attempt limit". This removes the "two rounds" error the architect flagged.
- Plan check: before accepting "Left for the operator: Nothing", search every hand-built file the plan's words touch. This would have caught the `checks.py` docstring.
- Code-tidy prompt: bring each changed function under the readability limit before converge, or record it as a stated decision. `close_round` reached converge at 20.

## Threats

- Merge ships contradictions. README 708–712, FR-101 and the `checks.py` docstring say documentation is not measured, while `_limits` now measures it. The planner persona says "after two rounds" for an attempt limit of 1, and a test pins that phrase, so the test must change with the text. The operator decides the first and must hand-edit `checks.py`.
- Constitution S9 was missed at build and caught only after. The planner prompt states the rule twice. The stuck cap is split between `dialogue.py` and `workflow.py`. The `readability_limit` condition is written twice (`driver._limits` and `checks.py:543`). `test_tuning.py` carries a duplicate of `test_dialogue.py`'s parametrised stuck test. The plan check raised the duplicate-rule notes and the plan declined them. The build's tests should have been one parametrised test, and the plan check should have caught the rest.
- Coverage gap under S8: no test checks that each dialogue speaker receives the shared fragment. The test reads the file's text only, so an unused fragment would still pass.
- Measurement noise: `lines_within_length` covers `specs/`, so a 1692-character line in `spec.md` is flagged alongside prompt lines. Until the operator decides the exemption, real findings compete with it.
