---
kind: retro
run: "20261210-171618-langgraph-carrier"
date: 2026-12-10
outcome: "Converged: built, tested (911 passed, 63 skipped) and reviewed. Not yet merged; uv sync and the canary are still to do."
cost: "$16.61"
minutes: "49.9"
---

# Retro: LangGraph carries a run

Run: [[20261210-171618-langgraph-carrier]]

## What worked

- The full suite passed through the new carrier: 911 passed, 63 skipped, in 682s (test, attempt 1). Converge reports the whole existing suite now runs through it.
- Red before green held. All 17 new cases failed before the build (red step, passed), which is what S8 asks for.
- The new tests are within budget: 183 lines added against a budget of 300.
- The design the ask described held. The checkpoint is a cache rebuilt from the records, each wait is its own node, and converge reports that engine.py still chooses every edge.

## What did not

- The spike note and probes were on an unmerged branch that five steps could not read (analyst, planner, architect, check, build). The note reached the run only at planner attempt 3. The planner's first round alone cost 2.5 min and $1.03.
- Waiting for the operator and between steps took 23.5 min, almost half the 49.9 min of steps.
- At recheck attempt 2 ($0.35), the "If your last reply was not accepted" section showed a baseline test failure. The recheck took a comparison with fix/question-timing to see that the failure was not a finding against the plan.
- Architecture review ($1.75) found the "put the run to the operator" sequence written in three places, and `_step` recomputing a value the engine already gives. These breach S9 (one home for each thing) and were left as backlog items, not fixed in the run.
- Three lines of existing tests were removed or rewritten. The figures do not say which, so I cannot tell whether any test was weakened. S8 forbids that.
- The build wrote the LangGraph calls from the plan's measured findings, not from the probes' code, and could not regenerate uv.lock. It relied on setup's `uv sync`.
- The review's diff was mostly uv.lock hashes, which left less room for the code.

## The refinement

- The planning dialogue asked 9 questions over three rounds. 7 were measurements and 2 were questions.
- **Already said by a ruling:** the architect's checkpoint question. The ask already specified option a (a SQLite checkpoint as a cache, rebuilt from the records), and the operator's answer repeated it. The question should not have gone to the dialogue.
- **Missing input:** the planner's spike-note question. The note and probes were on `spike/langgraph`, outside the run's inputs. The fix is to supply the note as a file, which the run did only at attempt 3.
- **Two rulings in tension:** the analyst (attempt 2) found the change record putting the checkpoint in the home database while two reviewers preferred a separate file. The record did not say whether that item was a ruling or only the orchestrator's proposal.
- **Could have been measured before the run:** the SQLite busy-error count (analyst, round 1), `update_state` with `as_node` and resume (planner and check, rounds 1 and 3), the `get_state` next/tasks distinction (check, round 1), and SIGTERM with `Stopped`, exception types and recursion limit (check, round 2). These are library facts the spike's probes could have settled before the run. The answers are not in the record I was given, so I cannot say whether they matched the spike.
- **The list was not complete.** It named no versions, though the spike's versions (1.3.1 and 3.1.3) differ from the lock's (1.3.2 and 3.2.0). It did not name the spike note's access, the driver launch paths, or the signal and exception contract. The plan had to add the note (round 3), show that every driver already starts from a record (attempt 2), and correct the reconcile count.

## Opportunities

- Supply the spike note and probes as files in the run's inputs, as `.factory-main/` is, so no step must run `git show`. Change: the request's intake.
- Pin in the change record's dependency list the versions the spike measured. Change: the dependency list, so measurements and the lock agree.
- Have the build's checklist include an S9 pass for repeated sequences and a single home for each rule. Change: the build prompt, so the repeats are caught at build rather than at review.
- Have the recheck prompt separate "baseline failure" from "recheck rejected." Change: the "If your last reply was not accepted" section of the recheck prompt.
- Give the review a summary of uv.lock (versions and hash count) rather than its body. Change: the architecture_review input.

## Threats

- **S9 was not weighed at the checkpoint question.** S9 asks for the smaller design that does the same job. Option b drops the checkpoint, the second file and the rebuild, and the operator chose a. Only the operator can amend the constitution, so a stands as a departure. The record should say that it was a departure and why.
- **Unreadable checkpoints:** langgraph-checkpoint is an uncapped transitive dependency. A newer version that writes checkpoints an older reader cannot read would end waiting runs as needs-me. This is in the backlog; take it soon after merge.
- **Version drift:** the spike's behaviour facts were measured on 1.3.1 and 3.1.3, but the tests passed on 1.3.2 and 3.2.0. Run `uv sync` and re-check the wait-and-resume behaviour before the canary.
- **Reconcile:** the record's 237-line figure probably overstates what goes, since FR-029 requires reconcile's behaviour. Until checked, the claimed removal is unverified.
- **Behaviour change in advance:** a failure to read the target's settings now ends the run as needs-me with an error event, where it was raised before. The plan allowed it; watch it in the canary.
