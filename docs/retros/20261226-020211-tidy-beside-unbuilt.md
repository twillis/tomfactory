---
kind: retro
run: "20261226-020211-tidy-beside-unbuilt"
date: 2026-12-25
outcome: "converged (architecture_review, document and converge passed); not yet merged. The @wip sentences in docs/manual.md and README.md await the operator."
cost: "$12.17"
minutes: 67.4
---

# Retro: tidy beside an unbuilt feature

Run [[20261226-020211-tidy-beside-unbuilt]]

## What worked

- The record meets the sign-off. converge's reasons say each `Then` step checks its own sentence. The tidy is accepted, its record names both pair.feature scenarios, and tests_pass failed naming `features/one.feature: One is one (did not pass)`, after which the tidy ran again and was told.
- The operator's ruling was applied in full, including the whole-suite-only refinement. The fix sits in the hand-built check, so the discrete layer names the failure (S2 asks for a stronger discrete layer first).
- Red came before green. write_tests' red passed on attempts 1 and 2 ($0.00 each), so the order S8 asks for was kept.
- The breaks converged. check_scenario_breaks passed on attempt 2 after propose_breaks 2 ($0.36). The final breaks report shows 3 caught, 0 survived.
- Size stayed within budget: 163 test lines against 300, 15 lines removed or rewritten, no test files deleted.

## What did not

- The plan was blocked for two rounds. Scenario 2's `Then` could not pass: a tidy that breaks a test fails `tests_pass` first, so the scenarios check was never recorded. The planning dialogue cost $6.81 across three rounds and ended in a question to the operator.
- Full-suite runs took 32.8 of the 67.4 step minutes: four runs of 8.2 minutes each (test attempts 2, 3, 4 and 5). Two of them failed (attempts 2 and 4, 16.4 minutes).
- Build attempt 4 failed with `check`. The builder's friction note blames a cleanup race in the tiny run's scratch folder on "attempt 3". The figures say attempt 3 passed and attempt 4 failed. The figures stand. The record does not say whether mend_tests ($0.21) was needed for that race.
- Scenario 2's break had to go in records.finish_step, which stores only the check's note, because the sending-back lives in hand-built checks.py that this run did not change. try_breaks: 1 of 3 breaks "proved nothing", the scenario 2 test in tests/test_tidying_beside_an_unbuilt_feature.py. propose_breaks 1 ($0.24), propose_breaks 2 ($0.36) and strengthen_tests ($0.46) were spent getting here.
- First-try smells were not shown fixed in the record: spec.md:441 is a 1287-character line (limit 120), and factory/run_record.py:render has cognitive complexity 21 (limit 15). A newcomer reading render has to work harder than the ideals allow.
- Rule missed: S7. The plan cited S7 for the case it added but did not name an override point. The architect caught it at attempt 1 of the dialogue, not the planner.
- Scenario 2's glue goes beyond the plan's minimum: two tries, and extra checks on tidy_code and the prompt. S9 asks for the least code that does the job. It is within the budget, but the plan did not ask for it.
- Waiting took 56.8 minutes, about 46% of the 124 minutes elapsed.

## The refinement

- The planning dialogue asked one question, in round 2, after two rounds of blocking points. It was a measurement-type question. Its premises (which check's note names what, that the scenarios check is never recorded when tests_pass fails first, that `check_said` raises StopIteration) were readings of the code, not measurements. One scratch run of a tidy that writes `VALUE = 2` would have settled them before the plan.
- Settleable before the run, by a ruling or a measurement:
  - A ruling said it, and the factory could not meet it. The operator's words were "Then the tidy is sent back naming that scenario". tests_pass's note names only `ctx.built`, which is empty for a tidy. A measured note would have shown this.
  - Two rulings disagreed. The manual's @wip instruction (take the tag off the file) conflicts with the sign-off's exact bytes and the rule that a run may not edit a hand-built feature. The architect recorded this in the backlog.
- Missing from the request's list of what the change depends on: the order of checks (a step's checks stop at the first failure, driver.py:441, `_own_checks`), the fact that this run's cycle builds scenarios one at a time (focused argv), and the already_true list, which was not given to propose_breaks. The plan had to add the first two, and the operator's whole-suite-only refinement came only with his ruling.
- The list was not complete.

## Opportunities

- Planning dialogue, the check persona (dialogue_check): before a `Then` names a check, require a scratch run of the case. Premises about check behaviour get measured, not read.
- Request template, the dependency list: add "checks stop at the first failure", "this cycle builds scenarios one at a time" and "the already_true list", so the planner does not have to rediscover them.
- Scenario-break step (propose_breaks) and the rule that reads changed files: allow a break in a hand-built file when the scenario guards it, and pass the already_true list in as input. This would have saved $0.24 + $0.36 + $0.46 here.
- Tiny-run harness, scratch cleanup: tolerate the OSError on `.git/objects` (retry, or ignore it on removal), and report a cleanup failure apart from a build failure, so a flake does not look like a defect.

## Threats

- checks.py is hand-built and now carries the scenario-naming note. Any later edit to it needs the operator, and the sign-off covers its exact bytes. Change runs read the same failure note, so that note is shared surface.
- The rule "the value of key K among a step's kept checks" is written five times across checks.py and records.py. records.scenarios_left, tests_pass and scenarios_pass_since_baseline read different keys from the same store. The architect's kept(step, key) reader is not built. Drift is likely.
- A scenario-break rule that reads only changed files cannot reach hand-built guards. The next run that guards hand-built behaviour will repeat this cost.
- The @wip sentences in docs/manual.md, README.md and the checks.py comments still say "left out until that run takes the tag off". This run cannot do that. Until the operator decides, they stay untrue. converge's reasons say they are "no less true than they were", which does not fix them.
- Each full suite run takes 8.2 minutes and the suite grows. Four such runs cost 32.8 minutes here.
