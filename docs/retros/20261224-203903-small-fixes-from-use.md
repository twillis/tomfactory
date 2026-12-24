---
kind: retro
run: "20261224-203903-small-fixes-from-use"
date: 2026-12-24
outcome: "converged: all four fixes built, suite passes (1588 passed); merge not yet recorded"
cost: "$30.96"
minutes: "83.5"
---

# Retro: small fixes from use

Run [[20261224-203903-small-fixes-from-use]]

## What worked

- Tests came first and the gates held. Red refused a new case that already passed, which is how the three cases the plan had wrongly marked new surfaced at round 3. Converge then recorded 21 of 21 breaks caught, and the suite passed on the first test attempt.
- The operator's five notes went into the plan and all five are built. Converge checked every Then step of the four scenario files against its glue, including note 2's position between the two prompt headings.
- The documenter's retry worked: the light attempt came back malformed, and the middle-model retry passed for $0.30.
- Architecture review caught real coupling. It named the note-numbering split (S7) and the abandon path that differs from `_end_unbuilt`, each with a fix to choose.

## What did not

- Both round-1 planner and architect spent their rounds on the same gap. The request says the account should show "in the command line's step view and the workbench alike"; both views already show a step's reply, and only the event log lacks it. The planner's rounds 1 and 2 cost $1.91 and $2.70, and the architect's round 1 cost $1.01, before the gap was settled. The figures stand; the request's description of the views is the disagreement.
- The dialogue reached its $10.00 budget at $13.46 and was asked whether to spend more. Its row costs total $17.41, against the stated $17.39.
- The tests added 546 lines, against a budget of 300. The write-tests step flagged this itself (`tests_within_budget`) and nothing cut it. The plan had about 45 cases across 13 files, four of them new glue files. Under S9 (test volume proportionate, variations as one parametrised test), the plan check and the recheck passed a plan that the budget already said was too big.
- Four notes the plan left "not taken" were applied anyway at converge. Each agrees with the plan's own tests, but the plan's record and the build now disagree.
- The architect's two warnings (note numbering from two places; abandon keeping the checkout and telling no one) are not recorded as fixed. Only the `--take` ordering bug is logged in the backlog.
- The row sums do not match the stated totals: minutes add to 83.6 against 83.5, and cost to $30.99 against $30.96. The stated figures are used here.

## The refinement

The planning dialogue asked four questions, in two rounds. One of the four is a measurement.

- Round 1, planner and architect, same question: what notices a no-behaviour request, and what a tidy answer does. The operator answered b to both. The request says "How it is noticed is the dialogue's to design", so the mechanism was deliberately left open. A ruling on the mechanism and on the tidy branch (end, or carry on) would have settled both questions before the run; two agents asking the same thing in one round is the sign that it was not ruled.
- Round 3, points: whether three cases were new or already passing. This could have been measured on main before planning. Running the three cases there would have shown they pass, and the plan would have marked them as guards from the start.
- Round 3, budget: a spend ceiling. Not a measurement or a ruling gap; it came from the dialogue's $10.00 allowance running out at round 3.

The request's list of what the change depends on is not complete. The change record it names was not in my context, so I checked the list against the reports only. The plan had to add: a required reply field in the hand-built `factory/workflows.py` (which breaks the canary script and the tests' fake analyst, so it needs a set of edits on main); `SCENARIOS` in `tests/workbench/conftest.py`, which a new feature file's glue must join or whole-suite collection refuses; and a note on section A, whose engine code was already on the branch.

## Opportunities

- Check each claim about what the code does today before the request is sent, by running it. Here, one check of `factory show --step` and the workbench would have shown the account already appears; that single fact would have saved the planner and architect their first rounds. Where: the orchestrator's refinement step in `orchestrator/playbook.md`.
- Rule the mechanism and the tidy branch of a no-behaviour request before the run starts. One ruling answers both round-1 questions. Where: the request's rulings list.
- Put a size check in the plan check: the planned case count against the codebase's test budget, with the S9 question of whether variations are parametrised. It would have raised the 546-against-300 question at round 5, not at write-tests. Where: the plan check's prompt.

## Threats

- Note numbering is derived in two places (the order in memory and the key order stored in the round). If they disagree, the operator can take a different note from the one he read. This is the most serious open item: it sits in the path that fix 3 depends on.
- The `--take 3 --take 2` order bug prints "note 3 and note 2" beside a record of [2, 3]. It is in the backlog, not fixed.
- The 546-line test volume over budget stands in the work as merged, unless it is cut before merge; under S9 it is a proportionality question for the operator.
- `orchestrator/playbook.md:141-142` still says to bring the operator a blocking note "as a reply", while line 131 now says `factory agree --take <number>`. The orchestrator should bring the older passage into line at merge.
- Abandon's needs-me path keeps the checkout and tells no one, unlike `_end_unbuilt`. A third way may appear before this is settled.
