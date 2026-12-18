---
kind: retro
run: "20261218-134743-guards-not-predictions"
date: 2026-12-18
outcome: "every step passed on attempt 1; converge passed; awaiting merge"
cost: "$2.82"
minutes: "18.6"
---

# Retro: guards, not predictions

Run record: [[20261218-134743-guards-not-predictions]]

## What worked

- Every step passed on its first attempt, and the planning dialogue took one round per speaker. The dispute that earlier runs paid for in extra rounds (runs 101, 102, 109, 171, 210) did not recur. Dialogue cost was $1.38.
- The planner found the settlement the operator accepted: a planned test is marked new behaviour or a guard on existing behaviour. The change touches only prompts and tests.
- One parametrised test covers the four prompt rows. All four failed before the build and passed after it, and all four breaks were caught (converge).
- Test volume: 24 lines added, against a budget of 300. The test step ended `1100 passed, 67 skipped, 5 deselected, 1 warning`.

## What did not

- The step rows add to 18.8 minutes, but the recorded total is 18.6. The figure stands here; the 0.2-minute gap is in the factory's own totals, not in any agent's report. The cost total ties out at $2.82.
- The shared planning rules are now written twice, in `dialogue_planner.md` and `plan.md`. Rule S9 asks for one home. The architect flagged it, the plan check did not block it, and it went to backlog. The plan step is where it could have been caught.
- The new test sits in `tests/test_narrow_red.py`. The architect's note, to move it beside the prompt-wording pins in `tests/test_what_agents_are_told.py`, did not make it into the plan. Rule S9 says each behaviour is tested once, where it lives.
- The FR-176 line in `specs/001-near-loop-factory/spec.md` is 1261 characters against the codebase's 120. The build found it at attempt 1, and converge left it as it was.
- The record shows one existing test line removed or rewritten and no test file deleted. It does not say which line. Someone should check that diff; rule S8 forbids weakening a test to make it pass.
- The term is still not one term. FR-176 keeps "pin behaviour already there", and `factory/checks.py:586-587` (hand-built) keeps "that the plan names". The request asked for one term across three prompts, and it missed these two places.

## The refinement

- Questions the planning dialogue asked: 0. Of those, measurements: 0. The dialogue cost $1.38 and asked nothing.
- The conflict between the two rulings (the planner's "Do not predict which tests fail" and the check's "name them as existing behaviour") was settled by the operator before the run, in the request. That is the refinement working.
- The change's dependencies were not complete. The request named the three prompts and the test, but not the FR-176 wording in the spec, `factory/checks.py:586-587` (hand-built), or the OPEN item at `docs/suggestions.md:378`. The plan left all three as backlog, and the review flagged the first two as still carrying the old term.

## Opportunities

- Add the FR-176 wording and the `factory/checks.py` send-back wording to the request's dependency list, so the plan carries one term everywhere. Where: the request to the planning dialogue.
- Move the shared planning rules into one `prompts/fragments/planning.md` attached by `driver.py`. Where: `driver.py`, a hand-built file, so this needs the operator's approval. It was not made here.
- Have the plan name the existing module of prompt-wording pins for any new prompt test. Where: `prompts/plan.md`.
- Make the factory's totaliser sum the step rows. Where: the factory's cost record. It would have shown 18.8, not 18.6.

## Threats

- Until the operator applies the FR-176 and `factory/checks.py` changes, the spec, the red check and the test writer use two terms. The test writer reads the spec's words, and red reads the checks file's words.
- A test that passes before the build can now be marked a guard, and red will accept it without a failure. Rule S8 says a requirement's tests must be seen to fail first. The FR-176 rows did, but the constitution does not say whether a guard is exempt, and nothing checks the label beyond the plan check's blocking rule for new-behaviour tests.
- Wrapping a prompt line can break an existing raw-text pin. The check's "wrapping cannot break it" note holds only for the new test, so a later rewrap of the planner prompts can break an old pin without warning.

## Friction

- The planner had no shell to diff `.factory-main/` against the checkout, so it relied on the constitution text in its prompt.
- Some existing prompt pins read raw text and others collapse whitespace, so a rewrap can fail one pin while the new test passes.
- Two plan-check notes and one architect note were not taken into the plan, so they came back as backlog entries a later run must pick up.
