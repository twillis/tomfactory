---
kind: retro
run: "20261225-013454-signing-off-scenarios-2"
date: 2026-12-24
outcome: built and converged; not yet merged; the orchestrator's merge steps are still open
cost: $19.95
minutes: 74.6
---

# Retro: signing off scenarios

Run: [[20261225-013454-signing-off-scenarios-2]]

## What worked

- The build converged. Every part of the approved plan is built, and each Then step in `features/signing-off-scenarios.feature` asserts its own sentence (converge). The tests after the build passed: `1633 passed, 67 skipped, 5 deselected, 2 warnings`.
- Run 290's lessons were carried in: the scenario table sits in `tests/scenario_requirements.py`, and the refusal glue asserts `Refused` itself.
- Red passed on attempt 2, so the new tests were seen to fail before the code they cover.
- The planning dialogue settled the plan in four passes for $8.81 and 23.4 minutes, and its one question was answered by the orchestrator.

## What did not

- **Tests over budget.** The tests added 386 lines against a 300-line budget. The planner had estimated "about 300 lines" and was already at the budget; write_tests came to about 370 (attempt 1) and 378 (attempt 2). Constitution S9 asks that test volume be proportionate. The two write_tests passes cost $5.80 and 14.8 minutes.
- **A red check with no clear cause.** Red attempt 1 failed a check. The scenarios_bound message named only unbound scenarios and did not say that a load error had emptied the report. Red still passed, because the test report counts a load error as a failure. Write_tests attempt 2 ($2.77, 6.7 min) had to find the cause from the checks' code.
- **A plan row that cannot fail first.** FR-204's "an approval whose new head's .factory.toml cannot be read" passes today through the existing `resolved_workflow` refusal. S8 requires tests seen to fail first, and no step measured the row against the current code. The plan check caught it in round 2.
- **A rule broken to fit a test.** The plan had `cli.py` import `factory/feature_markdown.py`, which `tests/test_cli.py:104` (FR-038) forbids. The builder routed through a new public `operations.as_shown`, which returns Markdown. That breaks S5 ("MUST NOT return output tied to one medium") and makes the operations docstring ("Every operation returns plain data") untrue. It was caught at converge, not at the plan check.
- **A merge step that contradicts a ruling.** The plan accepted that a queued run ends needs-me, against item 4 of the change record. That run cannot be resumed (`operations.py:544`), so its request is lost.
- **Lines over the limit.** Nine added lines in `contracts/cli.md` and `spec.md` exceed 120 characters, the longest 1,633. The three new FR lines follow the spec's one-line convention and are over the limit too. The plan did not say which rule wins.
- **Duplicated code.** Converge and the architect found the remedy string spelled twice, `sign_offs.record_path` respelled in the tests, and FR-203's entry format split between `operations` and `sign_offs`. S9 asks for one home for each.
- **Coverage not measured**, so nothing in the record says whether the new code is covered.
- The documenter had to search for stale passages by hand, and the build had to add a manual section, because `tests/test_docs.py` requires every new module to be mapped.
- 26.7 minutes went to waiting or between steps. The operator approved without comment.

## The refinement

- **Questions:** the planning dialogue asked one question, in round 2, with two blocking points. None was phrased as a measurement, but both could have been measured before the run: whether the FR-204 row passes against the current code, and whether a queued run is lost when the sign-off operations touch the queue. Round 1's architect and round 2's planner also both needed to know whether `workspace.committed` and `proc.capture` return exact text, including the final newline. The docstring does not say, and one scratch measurement would have settled it.
- **Rulings:** two rulings disagreed. Change record item 2 accepts that "a run queued before this is done ends needs-me". Item 4 says features signed off in chat are recorded once, before the gate applies. The operator should have settled the conflict before the request reached the factory.
- **Dependencies:** the request's list was not complete. The plan had to add FR-038 (`tests/test_cli.py:104`), the manual-mapping check in `tests/test_docs.py`, the 120-character limit against spec lines, the 300-line test budget, and the queue's `_catch_up` behaviour (`operations.py:66-78`, `:275`, `:544`). The run 290 record was listed as readable, but no agent could read its branch, so the dialogue worked from carried notes. Also missing: the pytest-bdd test-id rule (`sign-off` or `sign_off`), and any `already_true` list for propose_breaks.

## Opportunities

- **Plan check:** run each new row against the current code and report any that already pass. A passing row is not a red test (S8). This would have caught FR-204 in round 1.
- **Plan check:** test each planned import against the existing import rules in `tests/`. This would have caught the `cli.py` import and avoided `as_shown`.
- **Plan check:** check the plan's merge steps against each ruling in the change record. This would have named the item 2 and item 4 conflict in round 1.
- **Write_tests and planner prompts:** pass the line budget in, count lines before returning, and reduce to parametrised tables (S9). This would have avoided write_tests attempt 2.
- **Analyst step:** measure the disputed facts (exact text from `proc.capture` and `workspace.committed`, pytest-bdd test ids) on a scratch file before the architect runs.
- **Tests:** a test that the sign-off operations open no store and do not call `_catch_up`, so the queue rule is enforced rather than only described.

## Threats

- **Queue loss depends on the merge steps.** The orchestrator must record every older feature with `--before-records` right after the merge, before any other factory command. Nothing enforces this, and a missed step leaves a queued run needs-me and unresumable.
- **The gate is not yet guarded.** Until `factory/sign_offs.py` is added to `hand_built` in `.factory.toml`, a run could change the gate itself.
- **S5 breach stands** until the merge decision. Either FR-038 changes, or `as_shown` becomes private. Until then the operations docstring is false.
- **Unescaped `<name>` placeholders.** Many Markdown viewers hide these as HTML tags, so the operator may sign off steps whose placeholders he never saw. The renderer is factory code, not product code.
- **Unverified FR-204 row.** The record does not say whether the row was moved out of the new rows as the plan check asked. Check it before merge.
- **Budget overrun** (386 against 300) was flagged as a smell and not stopped. A budget the factory reports but does not enforce will be ignored.
