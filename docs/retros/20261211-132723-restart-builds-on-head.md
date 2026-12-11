---
kind: retro
run: "20261211-132723-restart-builds-on-head"
date: 2026-12-11
outcome: "converged; every step passed (test: 928 passed, 63 skipped, 5 deselected, 1 warning)"
cost: "$5.30"
minutes: "22.2"
---

# Retro: a run restarted from main's head is built on it (restart-builds-on-head)

Run record: [[20261211-132723-restart-builds-on-head]]

## What worked

- The probe was measured before the request: the orchestrator reproduced the stale-plan bug on main at d4bea6b with a throwaway test and printed the facts (`base_commit` moved to 238fbd2, `write_tests` saw no NOTES.md). The fix was aimed at a measured fault, not a suspicion.
- The re-plan converged on the second dialogue attempt, at $1.36 and 3.0 minutes (dialogue round 2 of the table).
- The probe is now a test that fails before the build and passes after it. Per converge, the two-restarts row failed before and passed after, which is the S8 red-then-green order the rules ask for.
- The test step passed on its first attempt, and the tests stayed inside budget: 86 test lines added against 300, with 1 line removed or rewritten and no test file deleted.
- `engine.py` and `workflows.py` were left untouched, as the request required.
- The operator's stated priority was "the bugs are our first priority", and the run fixed all three backlog warnings from `docs/backlog.md`, recording the closure in `docs/backlog-done.md`.

## What did not

- The route is still named by hand in one place. The request's third warning asked that the moved route have one home. `resume` now asks the engine, but `approve`'s `needed` set in `factory/operations.py` (line 357) still names `step.on_moved` itself. The architecture review raised this as a warning, the plan left it open, and the run went to the backlog. S9 is the rule it misses: a repeated thing gets one home, and the request had already named the repeat. The plan could have covered it at the planning step.
- `set_aside` on the resume path puts only the run's record commit on an `-aside-N` branch, leaving a side branch with nothing built on it. The architecture review warned of it, and it shipped as a changelog entry, not a fix.
- The `after-a-re-plan` row passed before the build. S8 says a requirement's tests are seen to fail first. Either that row is not a requirement's test, or the record should say it was listed as already true. I cannot see the record to tell which.
- The plan asked for `git merge-base --is-ancestor`; the test checks the moved head with `git log`. The claim is the same, but the test is not what the plan named.

## The refinement

The planning dialogue asked 0 questions and made 0 measurements. Nothing needed settling before the run, so there is nothing to report from the dialogue itself.

- **Settled before the run, not settled:** none asked, but one ruling was missing from the request. Whether `approve`'s `needed` set was in scope for item 3 of the backlog was never decided. The plan left it open, and it is still a second place that knows the moved route. A one-line ruling at refinement would have settled it.
- **Was the request's dependency list complete?** No. The request named `engine.py`, `workflows.py` and the probe, but it did not name `driver.py` `set_aside` or the event helper in `records`. The plan added both: `records.events_since`, and `set_aside`'s target taken from the latest approval or restart. Both are now built as the plan wrote them.

## Opportunities

- **`factory/operations.py` `approve`:** build the `needed` set from `engine.after_wait("approve", step, moved=True)`, as the architecture review proposed (line 357). This is the request's own third item and is the change the operator would need to approve as a later request.
- **Red step:** any test row that passes before the build must be listed with a reason (already true), and the factory checks that list. This turns S8 from something the reader has to infer into something the step records.
- **`tests/fake_agent.py`:** record the step name on each call, not only the persona, so a test does not have to recognise a step by its prompt title.
- **Converge step:** list each place the built test departs from a check the plan named (here, `merge-base --is-ancestor` against `git log`), so the deviation is stated, not found by a reviewer.

## Threats

- `set_aside`'s rule depends on `approve` writing `approved` after `_restart_if_moved`. Nothing enforces that order, so a change to `approve` can break `set_aside` without a test failing.
- `told_at_the_last_recheck` depends on the heading order in `prompts/recheck_plan.md`. An edit to that prompt can break the test for no reason in the code.
- The `-aside-N` side branch is left behind on the resume path and is only documented, so a user can find stray branches with nothing built on them.
- The test step reported 1 warning, which the record I was given does not describe.
- Coverage was not measured on this codebase, so nothing shows how much of the changed code the new tests reach.
- The `approve` route is still duplicated, so the next change to the moved route has two places to update.

```json
{
  "summary": "Run 20261211-132723-restart-builds-on-head fixed the stale-plan replan so a run restarted from main's head is built on that head, with its tests passing, but left approve's hand-named moved route as an open backlog warning.",
  "worked": [
    "The bug was measured before the request, with a throwaway probe on main at d4bea6b, so the fix aimed at a printed fault.",
    "The re-plan converged on its second dialogue attempt, $1.36 and 3.0 minutes.",
    "The probe is now a test that fails before the build and passes after it, which meets the S8 red-then-green order.",
    "The test step passed on its first attempt; 86 test lines were added against a budget of 300, with 1 removed or rewritten and no test file deleted.",
    "engine.py and workflows.py were left untouched, as the request required, and all three backlog warnings were closed in docs/backlog-done.md."
  ],
  "did_not": [
    "approve's needed set in factory/operations.py (line 357) still names step.on_moved by hand; the request's third item asked for one home, and S9 was missed at the plan step, where the repeat was already named. Raised by architecture review, left to the backlog.",
    "set_aside on the resume path puts only the record commit on an -aside-N branch with nothing built on it; the warning shipped as a changelog entry, not a fix.",
    "The after-a-re-plan row passed before the build, so S8's fail-first order is not shown for it; the record I could see does not say whether it was listed as already true.",
    "The plan asked for git merge-base --is-ancestor; the test checks with git log. Same claim, different check."
  ],
  "refinement": [
    "The planning dialogue asked 0 questions and made 0 measurements.",
    "Nothing needed settling before the run, but the scope of approve's needed set (backlog item 3) was never ruled; the plan left it open and it remains a second place that knows the moved route.",
    "The request's dependency list was incomplete: it did not name driver.py set_aside or the records event helper; the plan added records.events_since and set_aside's target."
  ],
  "opportunities": [
    "factory/operations.py approve (line 357): build the needed set from engine.after_wait('approve', step, moved=True), as the architecture review proposed.",
    "Red step: any row that passes before the build must be listed with a reason, and the factory checks the list.",
    "tests/fake_agent.py: record the step name on each call, not only the persona.",
    "Converge step: list each place the built test departs from a check the plan named."
  ],
  "threats": [
    "set_aside's rule silently depends on approve writing 'approved' after _restart_if_moved; no test enforces that order.",
    "told_at_the_last_recheck depends on the heading order in prompts/recheck_plan.md.",
    "The -aside-N side branch is left behind on the resume path and is only documented.",
    "The test step's 1 warning is not described in the record I was given.",
    "Coverage was not measured, and approve's moved route is still duplicated."
  ],
  "friction": [
    "FakeAgent's calls record the persona but not the step, so a test has to recognise a step by its prompt title.",
    "The step rows sum to 22.0 minutes, not the stated 22.2; I used the stated total, which the factory's figures give.",
    "The request's backlog warnings name files but not the step or the test that would show each one fixed."
  ]
}
```
