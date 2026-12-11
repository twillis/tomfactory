---
kind: retro
run: "20261211-143033-generator-fails-cleanly"
date: 2026-12-11
outcome: "Converged: every step from baseline to converge passed on its first attempt, and the test step passed (938 passed, 63 skipped, 5 deselected). The record shows no acceptance or merge yet; the hand-built edits on main await the operator's review."
cost: "$16.01"
minutes: "47.8"
---

# Retro: the generator fails cleanly (FR-171)

Run [[20261211-143033-generator-fails-cleanly]]

**What worked**

- Every step after approval passed on its first attempt: baseline, write_tests, red, build, test, architecture_review, document, converge.
- The plan check caught the blocking defects before any build. Round 1 drew six blocking points (five from the plan check, one from the architect): main would fail its own suite at baseline, a `_v9` migration would fail on every home, and several planned tests already passed before the build. Round 2 caught a test that broke S9, and round 3 a contradiction on `tests/test_sandbox.py:229`.
- Converge reports every planned item built, and the operator's rulings (Q577 "c", Q580 "a", ruling "a") applied as written.
- Test volume stayed in budget: 68 test lines added against 300, 4 removed or rewritten, no test file deleted.
- After approval the steps cost $4.11 and 18.6 minutes, against the plan's estimate of $8–12 and 30–40 minutes. The estimate was high.

**What did not**

- The planning dialogue cost $11.50 of $16.01 (72%) and 28.8 of 47.8 step-minutes (60%). It ran four rounds. Rounds 2 and 4 cost $4.53 together, and round 4 ended with the analyst and planner both at "nothing to raise".
- Waiting dominated elapsed time: 28.5 minutes between steps, about 37% of the elapsed time.
- The Q577 answer ("c", no setting) was given in round 1, but the planner's round-1 plan still listed a per-codebase setting as an assumption. The answer reached the planner only in round 2 (dialogue_planner attempt 2; dialogue_analyst attempt 2).
- The planner's plan carried the same smell through all four attempts: one line of 121 characters (`plan_lines_within_length`).
- The build added seven lines longer than 120 characters, one of them `specs/001-near-loop-factory/spec.md:352` at 1794 characters. The record does not say whether converge fixed them.
- The document step had no diff of the hand-built edits and took them from the plan. The changelog's "Left for you" now says engine.py's `StepResult.message` comment is out of date, though it was already reworded; converge says to remove that bullet at merge.

**The refinement**

The planning dialogue asked 4 questions, of which 2 were measurements. Q577 was a question (answered "c"). Q578 and Q579 were measurements of the generator's wall-clock time on target_c and target_b, answered by the orchestrator. Q580 was a question, asked after round 3 (answered "a").

Settleable before the run:

- **Q577, by a ruling.** The rulings said the generator must have "a limit of its own", but not whether that was a setting or what its default was. A ruling of "a fixed limit", or a stated default, before the run would have removed the question.
- **Q578 and Q579, by measuring first.** The runs took 0.31 to 1.75 seconds, far below every option offered. Measuring the two generators before the request would have shown that any option was far above a real run, and the request could have carried the number.
- **Q580, by a ruling.** `tests/test_sandbox.py:229` pins `error` for a check that cannot be contained, and the ask ("say 'could not be contained' one way") implied a new failure kind. The request's list of pinned tests named only `tests/test_generate.py`, and no ruling said whether the baseline's check changes. The agents could not settle it, so it went to the operator. A ruling on whether an uncontainable check becomes `uncontained` would have settled it.

The request's list of what the change depends on was not complete. It named `factory/engine.py` and `factory/checks.py` as the hand-built files. The plan had to add:

- `factory/store.py`: a new failure kind needs a migration, because the `steps.failure` CHECK lists the kinds (`_v9_uncontained_is_a_failure`);
- `factory/driver.py`: the minimal `generate` change, so that main passes its suite at baseline;
- `tests/test_sandbox.py:229`, an existing test pinning `error`;
- the specs and README that describe the failure kinds and the timeout rule.

Also unstated anywhere the agents could find: that a hand-built commit on main must leave main's suite passing (dialogue_check, attempt 1).

**Opportunities**

- **Dialogue stop rule.** Put a point raised in two rounds to the operator at once, instead of running more rounds. Where: the dialogue loop's round rule. Rounds 2 and 4 cost $4.53 for little new.
- **Rulings in the same round.** Give each speaker an operator answer as soon as it arrives, not at the next round. Where: the dialogue's context for each speaker.
- **Request template.** List every file the hand-built edits touch, not only the code files, and state once that main must pass its suite. Where: the request template.
- **Smells carried forward.** Send a reported smell back to the same step until it clears; the 121-character line survived four planner attempts. Where: the planner's feedback loop. For the build, fix over-long lines the step added before converge. Where: the build prompt.
- **Documenter's inputs.** Give the document step the diff of the hand-built edits as well as the plan. Where: the document step's inputs.
- **Plan check against S9.** The hand-built `_v9` migration adds a seventh copy of the table-widening pattern. The plan check should ask whether a new piece repeats an existing one. Where: the plan check's prompt.

**Threats**

- **A silent path, against the operator's ideal "loud over silent".** An advisory step whose check cannot be contained still goes on to `on_pass`, and the run says nothing. The architect deferred this to the backlog (round 4). Today's `error` does the same, so it is not a regression, but the run ships it. No constitution rule decides it: B6 is Part III, which does not apply to this tomfactory work.
- **Duplicate homes, against S9.** After the build, architecture review found three: `_generated` restates the timeout-or-check rule that `next_step` also holds; `engine.FAILURES` is spelled out again in the store's CHECK; and the `_v4` to `_v9` table-widening copies. S9 says a plan must not add code that repeats what exists. The plan added the `_v9` copy, and the plan check did not flag it.
- **Changed tests, read at merge.** `tests/test_sandbox.py:229` and the uncontained test in `tests/test_generate.py` now expect `uncontained` where they expected `error`. S8 forbids weakening a test to make it pass. These changes add an assertion and follow Q580, so they are not weakening, but the diff should be read against the original assertions before merge.
- **Docs out of date or wrong.** The changelog bullet is wrong and must go at merge. `specs/001-near-loop-factory/contracts/workflow.md` still describes `StepResult.message` the old way, although the plan said nothing else goes out of date.
- **Hand-built edits await review.** `factory/engine.py`, `factory/checks.py`, `factory/store.py` and the `generate` change in `factory/driver.py` are on main as the plan wrote them. The operator's review is the only check on them that the build does not make.
