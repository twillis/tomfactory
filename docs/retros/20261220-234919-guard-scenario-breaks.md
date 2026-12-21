---
kind: retro
run: "20261220-234919-guard-scenario-breaks"
date: 2026-12-20
outcome: "Converged: the build passed its tests (1504 passed, 67 skipped, 5 deselected) and the review; the operator approved without comment"
cost: "$6.75"
minutes: "31.5"
---

# Retro: guard-scenario breaks

Run record: [[20261220-234919-guard-scenario-breaks]]

## What worked

- Both bound scenarios failed under a planned break, as FR-194 requires. Scenario 2, the guard, held, as the plan expected.
- The new scenario-1 tests failed first, at their Then, before the build. S8 was met.
- The build matched the approved plan. The new propose_breaks.md bullet is the plan's text word for word, and FR-194 is untouched.
- Test volume stayed within budget: 77 lines added against 300, 6 removed or rewritten, no test files deleted.
- The last planning attempt was quick: $0.82 and 1.3 minutes, against $4.04 and 9.9 minutes for attempts 1 and 2.

## What did not

- The contradiction behind runs 263 and 266 was still on main. `propose_breaks.md` says no break for anything in `already_true`, while `write_tests.md` names guard scenarios there. The plan had to override the step's prompt in its own text. The record does not give the cost of the two rejected runs beyond the hand breaks and merges.
- Attempts 1 and 2 of the planning dialogue ($4.04, 9.9 minutes) went to one gap. The ask and the overrides log say the break proposer sees `already_true`, but its inputs are request, plan, diff and test_files (`factory/workflows.py:77`). Prompts are also read from the factory's own copy, not the checkout.
- Waiting took 26.2 of 57.7 minutes (45%), between steps and for the operator.
- The build's line-length check flagged `specs/001-near-loop-factory/spec.md:419`, a spec line, and the record gives no cause. Write-tests also had to wrap a 121-character import in `tests/conftest.py`, over the 120 limit.
- Architecture review found that one planned tidy (let the proposer take any break a plan names) would weaken a safeguard as worded. It was reframed, which the plan had not anticipated.
- Scenario 1's Then and both Givens are general. The proposer is not told which scenarios are guards, and the Givens set an `already_true` that nothing reads.

## The refinement

- The planning dialogue asked 1 question, in round 2: whether the scenario-1 test is marked FR-185, FR-194, or both. 0 of the questions were measurements.
- A ruling already settled it. Constitution S8 says each test MUST name the requirement it covers. The request listed FR-194 but not FR-185 as a requirement the change touches. Naming FR-185 in the request would have settled it before the run.
- Two sources disagreed on a fact. The ask and the overrides log say the break proposer can see `already_true`. Reading `factory/inputs.py` and `factory/workflows.py:77` before the run would have shown it cannot.
- The request's list of what the change depends on was incomplete. It was missing: the proposer's inputs (above); the prompts' location (`factory/config.py`, so a run that changes `propose_breaks.md` is judged by main's copy until it lands); and the FR-marker format, which no planner reads first and which `tests/conftest.py:76` reads only by its first argument.
- The plan had to add the first two itself, through its own override text and the FR-185 mark.

## Opportunities

- Give `propose_breaks` the operator's scenarios named in `already_true`, with their JUnit ids, as an input (`factory/inputs.py` and `factory/workflows.py`, both hand-built, so operator sign-off first). Without it, the Givens in `tests/test_breaking_a_guard_scenario.py` change nothing.
- Add one standing line to `prompts/dialogue_planner.md`: a plan that changes a step's own prompt must override main's copy in its own text. Settle the rule that a plan may add breaks but never waive one.
- Write the FR-marker format (one requirement per `fr` marker) where planners read, and make `tests/conftest.py:76` read every argument or refuse more than one.
- Add the prompts' location and the proposer's inputs to the request template's list of what a change depends on.

## Threats

- Until `propose_breaks.md` changes on main, the new rule is not in force. The override is only text in the plan. A later run could waive a break unless the prompt forbids it.
- The proposer's prompt is general. It asks for one break per named scenario, so it may produce a break that does not bypass the guard. Only FR-194's check catches that.
- `tests/test_narrow_red.py:267` marks two requirements, but the conftest counts it for the first only.
- A guard scenario whose guarded code lies in no changed file outside the tests is still rejected by FR-194. This run does not address that.
- Docs describing which tests need a break (`contracts/workflow.md:54` and `:205`, the `checks.py` messages including line 950, `prompts/write_tests.md`) were judged still true. They describe the rule this change touches, so a re-read against the new wording is worth doing.
