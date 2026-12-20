---
kind: retro
run: "20261220-161916-reopening-the-page"
date: 2026-12-20
outcome: "Converged on converge attempt 2; suite passed (1502 passed, 67 skipped); all 10 breaks caught; awaiting the operator's merge"
cost: "$14.68"
minutes: "70.4"
---

# Retro: reopening the page

Run record: [[20261220-161916-reopening-the-page]]

## What worked

- The build answers the operator's complaint. The operator asked "why do i get an error if I try to refresh the workbench is it that token thing?" After the build, a reload or a bare-address open gets back in, and requests from other ports or other sites are refused (converge, reasons).
- The round-1 cookie measurements gave the plan a sound basis: the cookie name carries the port, HttpOnly keeps it out of `document.cookie`, and the access check keys on Sec-Fetch-Site (round-1 measurements, converge reasons).
- The suite passed (`1502 passed, 67 skipped, 5 deselected, 2 warnings`). The factory caught all 10 of its breaks. Added test lines were 295 against a budget of 300.
- Scope held: scenario 3 still holds, and the token scenario of `reading-a-runs-changes.feature` and its test file are unchanged (converge, reasons).

## What did not

- Scenario 4 was wrong from the ask onward. Its sentence "the browser sends it only with requests that the workbench's own page makes" cannot hold, because browsers send the cookie to every port on 127.0.0.1 (dialogue_analyst, round 2). The operator answered "a" to the reword. The dialogue's speakers cost $8.55 of $14.68, about 58%, and the planner needed five attempts.
- The plan waited for a costs list in scenario 4, step 2. The page loads no costs on opening (`workbench/page.html:1508-1517, 1522, 1526`), so the wait could never pass. The planning points stayed unsettled for two rounds.
- write_tests attempt 1 failed its check: $1.23 and 3.3 minutes. The plan's `served` fixture needed `serve` imported by every importer, and the plan did not say so.
- converge attempt 1 failed its check ($0.59). That cost strengthen_tests ($0.36) and a second full test run (7.8 minutes).
- The test steps (test: 7.5 and 7.8 minutes; try_breaks: 9.0 and 6.6 minutes) took 30.9 of the 70.4 minutes, about 44%.
- Scenario 4's last Then step first checked less than its sentence: it did not reload, open a new tab, or send a cross-site request. check_scenario_breaks passed in both attempts in 0.0 minutes and did not catch it. strengthen_tests closed the gap, per the final review.
- Constitution miss, S9 (a MUST, which outranks the ideals): the build adds a second `REFUSED` in `test_reopening_the_page.py` and a second `address(server)`, though `test_answers.py` already holds the refusal body. The architect logged both in `docs/backlog.md` rather than giving each one home. The final review did not count this as a broken rule, but S9 is a MUST. architecture_review (attempt 2) could have fixed it in this run.
- Constitution miss, S7 (a MUST), predating this run: an App subclass can override the access check and drop it. The plan named the override point but did not stop a drop; the plan step could have caught it.
- Plan smell: two plan lines run past 120 characters (121 and 154). The operator approved them, and plan_lines_within_length flagged them at dialogue_planner attempt 5.

## The refinement

The planning dialogue asked 8 questions: 6 measurements, and 2 questions for a person (the scenario 4 reword, to the operator, in round 2; the scenario 4 costs wait, to the orchestrator, in round 4).

Things refinement could have settled before the run:

- Two rulings disagreed: WB-1 picks the port at random, but scenario 5 needs the workbench back on the same port (dialogue_analyst, round 1). A ruling could have said how scenario 5's glue fixes the port.
- The ask measured cookie scope and HttpOnly, but not SameSite across ports on 127.0.0.1, nor whether Sec-Fetch-Site is sent on a reload or a new tab (dialogue_planner, round 1). Scenario 4's sentence rested on that, and a measurement before the run would have put the operator's reword before the run.
- Standard-library `SimpleCookie` parsing could not be read from `/usr/lib` (dialogue_check). The architect's note and the planner's note pointed opposite ways until a round-2 measurement. This could be measured before the run.
- Whether the port can be re-bound while the old event stream is open (EADDRINUSE) was missing from the ask's list. It is a fact the change depends on.
- The costs wait needed a reading, not a measurement: `workbench/page.html:1508-1526` shows the page loads runs and codebases on opening, not costs.
- The feature-file edit path was missing. Scenario 4's wording lives in `features/`, which no step may write, while the ask said "Expected to move: none known". The planner (attempt 3) found the edit had to go through the orchestrator on main before approval. The record does not say whether that edit was made.

The request's list of dependencies was not complete. The plan had to add the cookie port and SameSite measurement, Sec-Fetch-Site on reload and new tab, `SimpleCookie` behaviour, re-binding after shutdown, the costs-on-open fact, the feature-file edit path, and the scenario 5 port rule. The round-4 answer on the costs wait is not in the record I was given, so I cannot say what was decided.

## Opportunities

- Measure before the run: add to the ask's measured list the Sec-Fetch-Site and Cookie headers on a reload, a new tab, and a cross-port fetch; the `SimpleCookie` parse; and re-binding after shutdown. Where: the request's measured list, set by the orchestrator before the factory run.
- Name the feature-file edit path and the scenario 5 port rule in the request's dependency list: who edits `features/` on main, and whether scenario 5's glue fixes the port. Where: the request itself.
- Plan check: confirm each wait on a page list is backed by code that loads that list on opening. Where: dialogue_check's checklist.
- architecture_review: when a helper repeats one already in the repo, fix it in the run rather than logging it, as S9 requires. Where: architecture_review's instructions.
- check_scenario_breaks: compare each Then step with its sentence, not just whether the scenario breaks. It passed twice in 0.0 minutes while a weak Then step existed. Where: the check_scenario_breaks step.

## Threats

- Only headless Chromium (playwright 1.66.1) was measured. The refusal depends on Sec-Fetch-Site, and other browsers are unmeasured.
- A tab first reached by a link from another site and then reloaded has not been measured (architecture_review). The operator could be refused there.
- The cookie has no Max-Age, so a browser restart locks the operator out again, the same symptom as the operator's complaint. architecture_review offered Max-Age if the operator wants one.
- Under S7, an App subclass can drop the access check. This predates the run.
- `workbench/cli.py` line 52 prints the token without percent-encoding, so `&`, `#` or spaces break the address. It is outside this run's scope, and the tests quote the token when they open the page.
- The refusal body and the test address are spelled in several files, so a change to either must be made in each place.
