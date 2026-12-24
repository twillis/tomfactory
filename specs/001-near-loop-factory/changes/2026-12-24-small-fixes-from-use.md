# Change record: small fixes from use (proposed 2026-12-24)

Proposed by the orchestrator from the backlog (docs/backlog.md, entries of 2026-12-23), on the operator's "yeah that
all looks good" to doing these first, as one batch, before the scenario-workflow design, and "yes" to the scenarios
(2026-12-24).

**Built by hand (a gate the operator keeps), on a branch for the operator's review:** converge's `weak_then` route
counts its own send-backs (`new_work=True` in `factory/workflows.py`), so break-hunting's strengthening never uses up
the final review's one try. Seen on a target run of 2026-12-23: three Then steps weaker than their sentences reached
the sprint review unfixed. Scenario 1 of `features/a-run-ends-saying-what-it-left.feature` guards it.

**Built by a factory run (the rest of the scenarios):**

1. An accepted run whose findings were left for the merge says so in its end line, naming the step
   (`features/a-run-ends-saying-what-it-left.feature`, scenario 2). The same run of 2026-12-23 read "accepted" with
   its converge verdict failed.
2. The documenter's searches leave the history out from the start, and its account is shown with its step while the
   run goes on (`features/the-documenters-work-shown.feature`). On 2026-12-23 its first search came back "too large
   to use", and its log ended "Here is the account for the operator." with nothing after it.
3. A plan's notes are numbered, and the operator may take chosen notes when agreeing, with no planning round
   (`features/taking-a-plan-note.feature`). Each note taken by a revise cost about $1-4.
4. A request sent as a change that says it alters no behaviour is asked about before any plan
   (`features/choosing-a-run-kind.feature`). On 2026-12-24 a tidy was sent as a change and abandoned at its plan.
