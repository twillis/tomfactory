# Run 267: accepted

*A change run, started 2026-12-20 23:49 UTC, took 58m 35s, an estimated $6.76 of agent time.*

## The request

Ask (from the operator, through the orchestrator): an operator's scenario that guards existing behaviour must be given a break like any other, so FR-194 (`specs/001-near-loop-factory/spec.md`) stops rejecting runs whose guard scenarios check what they say. Twice on 2026-12-20 a run was rejected for FR-194 on a guard scenario: run 263 ("A reply's markdown cannot run anything in the page") and a target codebase's run 266 ("A row the query cannot see cannot be got, updated or removed"). Each time the orchestrator broke the guarded behaviour by hand on the run's checkout and the scenario failed at its Then step; the operator merged both. Both are logged in `orchestrator/overrides.md`, which names this prompt.

Measured on main 2026-12-20: the cause is a contradiction, not a weak scenario. `prompts/propose_breaks.md` says "No break for a test the test writer named in `already_true`: it pins behaviour the run did not change"; `prompts/write_tests.md` has the test writer name in `already_true` each new test the plan marks as a guard on existing behaviour, which includes the glue of a guard scenario; and FR-194 requires every bound scenario (one the baseline did not already run, so a guard scenario's new glue counts) to fail under some break. `factory/checks.py` (`tests_caught_breaks`, `_needing_breaks`) and `factory/workflows.py` are hand-built and stay as they are: FR-194's rule is right. One way might be for `propose_breaks.md` to keep "no break" for the run's own guard tests but always ask, for each of the operator's scenarios named in `already_true`, one break that bypasses the guarded behaviour in the run's code (as the orchestrator's hand breaks did: get reading without the base query; `setMarkdown` drawing unsanitised), naming the scenario as the JUnit report names it.

The operator's scenarios are `features/breaking-a-guard-scenario.feature`, two of them: 1 is the change, 2 holds today and must keep holding. Not in this run, and nothing here should make it harder: FR-194's own wording and the checks. Fix the comments and docs this change makes untrue.

## The dialogue

### Round 1

The analyst:

- nothing to raise

The planner (aligned: yes; how much dialogue this needs: None: the ask names the cause, the file to change and the two scenarios that judge it, and the codebase settles everything else (the proposer's inputs, what a break may edit, where scenario glue and markers live), so the plan is proposed in round 1.):

- nothing to raise

The architect:

- A note for the planner: prompts/propose_breaks.md: drop the new bullet's last sentence ('Name the scenario's test in `test` as the JUnit report names it'), which repeats the existing `test` bullet, and drop it from scenario 1's phrases (S9, one home per rule).
- A note for the planner: tests/test_breaking_a_guard_scenario.py: scenario 1 should assert only the two phrases that state the rule ('one break for each of the operator's scenarios', 'even when it is named in `already_true`'); four phrases tie the test to the prompt's wording for no extra proof.
- A note for the planner: tests/test_breaking_a_guard_scenario.py: the Given steps' `already_true` never reaches the proposer's prompt (it is not an input), so say in each Given's docstring that it describes the case and does not change what the prompt holds, so a reader doesn't think the prompt varies.
- A note for the planner: tests/test_breaking_a_guard_scenario.py: move `told` out of tests/test_keeping_the_docs_true.py into tests/conftest.py next to `script` and `WRITE_TESTS`, since a second test module now imports it (S9, one obvious place).

The plan check:

- Blocking: The plan's claim that 'scenario 2, a guard scenario, gets a break under the very rule this run adds' is false for run 267, and the run will be rejected under FR-194 the same way runs 263 and 266 were. The break proposer's prompt is read from the factory's own copy of the code (factory/config.py PROMPTS_DIR = PACKAGE_DIR.parent / 'prompts', read at factory/driver.py:264), not from the run's checkout. So run 267's proposer gets main's propose_breaks.md, which says 'No break' for a test named in already_true. Scenario 2's test is named there, as FR-176 (the operator, 2026-12-18, run 258) requires. It gets no break, is never failed by one, and check_scenario_breaks (factory/workflows.py:85-87) strengthens the steps once and then rejects the run. Fix: the plan is one of the proposer's inputs (inputs=('request', 'plan', 'diff', 'test_files')), so add a short part 'For the break proposer of this run' that names both breaks outright. For scenario 2: file prompts/propose_breaks.md, find the first line of the '- **No break** for a test the test writer named in `already_true`' bullet, replace it with nothing, and give the test as test_a_guard_test_that_is_not_one_of_the_operators_scenarios_still_gets_no_break. For scenario 1: remove the new bullet, with test test_the_break_proposer_is_asked_for_a_break_of_a_guard_scenario. Name the two test functions with exactly these names in the test file's section. Also correct the 'This run checks itself under FR-194' paragraph to say the proposer runs from main's prompt and is asked for the guard scenario's break through the plan. Do not commit the prompt change to main ahead of the run: scenario 1 would then hold at the baseline and could not fail first (S8).
- A note for the planner: Verified by reading factory/checks.py:935-961 and 982-1004: a break proposed for a test named in already_true is still tried, counts toward `made`, and adds the scenarios that fail under it to `fell`. The plan's 'presumed to work' list is correct, and no check changes.
- A note for the planner: Verified by reading factory/workflows.py:76-78: propose_breaks is given only request, plan, diff and test_files, not already_true. So both scenarios' Given steps change nothing the tests check, and scenario 1's Then is met by general wording rather than by naming 'that scenario'. The plan says so openly; expect the final review to read the Then literally.
- A note for the planner: The already_true entries in the planned Given steps name 'test_the_page_says_hello' and 'test_hello'. Neither exists in WRITE_TESTS (tests/conftest.py:269-276 defines test_greets and test_empty_name_still_greets). This is harmless today because nothing reads them, but naming test_greets in scenario 2 would make 'a test of its own' true.
- A note for the planner: Worked through, phrase by phrase: after told() makes the whitespace single spaces, all four phrases in scenario 1 appear in the planned bullet, and scenario 2's phrase appears on line 37 of prompts/propose_breaks.md. Scenario 1 fails before the build because the bullet is missing; scenario 2 holds before it and is marked a guard, so the red check (checks.py:806) accepts it.
- A note for the planner: The SCENARIOS table is loud about a missing entry: tests/workbench/conftest.py:141-148 raises a UsageError for a scenario it does not list.
- A note for the planner: The new bullet's second and third sentences are long. Splitting 'where the run's code reaches it' from the examples would help a reader without changing any phrase the tests check.

### Round 2

The analyst:

- nothing to raise

The planner (aligned: yes; how much dialogue this needs: None beyond this round: the ask names the cause, the file and the two scenarios. Round 1's blocking point named its own fix, which is taken here, and nothing is left that only the asker can answer.):

- Declined, with its reason: Architect note to assert only two phrases in scenario 1: taken in part. Scenario 1's Then says the break 'bypasses, in the run's code, the behaviour it guards', so its step keeps the 'bypass, in a file the run changed, the behaviour the scenario guards' phrase, because a step that skips it would not check what its Then says (the point of FR-194). The JUnit-naming phrase is dropped along with that sentence.

The architect:

- A note for the planner: tests/test_breaking_a_guard_scenario.py and tests/workbench/conftest.py SCENARIOS: mark scenario 1 ('The break proposer is asked for a break of a guard scenario') with ('FR-185', 'FR-194') rather than FR-194 alone, since the plan amends FR-185 and scenario 1 is the only test of that new sentence that fails first (S8: each test names the requirement it covers); the two-FR form already exists at tests/test_narrow_red.py:267.
- A note for the planner: Plan, backlog notes: the architect will not record 'Consider running the proposer from the run's checkout' as written, because the factory reads prompts from its clone of main precisely so a run cannot loosen the prompt that judges it; it will instead record 'a plan that changes the break proposer's own prompt names its breaks, as run 267's does' and, as a tidy, a line in prompts/propose_breaks.md telling the proposer to propose as written any break the approved plan names outright.
- A note for the planner: Verified against prompts/propose_breaks.md: break 2's `find` is line 37 exactly and stays unique after the build (the new bullet reads 'named in `already_true` as a guard'), break 1's `find` is the new bullet's bold lead, which nothing else repeats, and each break fails only its own scenario, so the 'For the break proposer of this run' part holds as written.

The plan check:

- Blocking: tests/test_breaking_a_guard_scenario.py and tests/workbench/conftest.py SCENARIOS: scenario 1 ('The break proposer is asked for a break of a guard scenario') is marked FR-194 only, but the behaviour it checks, the proposer's prompt asking for a break of each of the operator's scenarios even when named in already_true, is the sentence this plan adds to FR-185, which defines propose_breaks. FR-194's check does not change. The constitution's S8 says 'Each test MUST name the requirement it covers', so the amended FR-185 rule is tested by a test that does not name it. Fix: mark scenario 1 FR-185 as well, with `@pytest.mark.fr("FR-185")` beside the FR-194 marker on the test and `("FR-185", "FR-194")` in SCENARIOS.
- A note for the planner: Round 1's blocking point is settled: the plan now names both breaks, and I checked each against checks._unusable and _judged_break. Each find occurs once in prompts/propose_breaks.md as planned, the file is one the run changed outside its tests, and each break fails the test it names, so _tried adds that scenario to `fell` (factory/checks.py:982-1020, 1023-1045).
- A note for the planner: Verified by reading prompts/propose_breaks.md: break 2's find is exactly line 37, and once it is removed scenario 2's phrase '**No break** for a test the test writer named in `already_true`' appears nowhere else in the prompt or the new bullet, so scenario 2 fails under it; scenario 1's three phrases survive break 2, so only scenario 2 falls there.
- A note for the planner: Worked through after told() makes whitespace single spaces: 'one break for each of the operator's scenarios' (from the bold lead), 'even when it is named in `already_true`' (lines 2-3) and 'bypass, in a file the run changed, the behaviour the scenario guards' (lines 4-5) all appear in the planned bullet, and none is in main's prompt today, so scenario 1 fails before the build.
- A note for the planner: Verified by reading factory/checks.py:806 and 870-878: naming a test in already_true that fails at the baseline (scenario 1's test_empty_name_still_greets) is harmless, since the list only excuses tests that hold, so the fake cycle still reaches the proposer in both Given cases.
- A note for the planner: The proposer will read main's prompt ('No break' for a test in already_true) beside the plan's instruction to break scenario 2; one plain sentence in that part saying the plan overrides the prompt for this run makes it less likely to follow the prompt instead.
- A note for the planner: Break 2's find is quoted in the plan inside double backticks; the proposer must copy it without them, ending at 'Every' (line 37 ends there), or the find occurs zero times and the break proves nothing.
- A note for the planner: Searched for text made untrue: the FR-185 sentence on naming new tests given no break 'except those the test writer named in `already_true`', contracts/workflow.md:54 and :205, and the comments of tests_caught_breaks and _needing_breaks stay true, since which tests need a break does not change.
- A note for the planner: docs/manual.md:144 holds 'one small edit to the run's code that should make it fail' exactly, so the documenter's insertion has its anchor; the module docstring of tests/test_keeping_the_docs_true.py stays true after told moves.

The factory:

- Asked (Q750): The agents have raised blocking points for 2 rounds without settling them among themselves:
- the plan check: tests/test_breaking_a_guard_scenario.py and tests/workbench/conftest.py SCENARIOS: scenario 1 ('The break proposer is asked for a break of a guard scenario') is marked FR-194 only, but the behaviour it checks, the proposer's prompt asking for a break of each of the operator's scenarios even when named in already_true, is the sentence this plan adds to FR-185, which defines propose_breaks. FR-194's check does not change. The constitution's S8 says 'Each test MUST name the requirement it covers', so the amended FR-185 rule is tested by a test that does not name it. Fix: mark scenario 1 FR-185 as well, with `@pytest.mark.fr("FR-185")` beside the FR-194 marker on the test and `("FR-185", "FR-194")` in SCENARIOS.
What should they do?
  Answered by the orchestrator: Take the plan check's fix: scenario 1 covers FR-185 as amended and FR-194, so mark it with both (`@pytest.mark.fr("FR-185")` beside FR-194, and ("FR-185", "FR-194") in SCENARIOS), as the constitution's S8 asks. Checked on main 2026-12-20: FR-185 defines propose_breaks (specs/001-near-loop-factory/spec.md line 419); FR-194's check is unchanged by this run.

### Round 3

The analyst:

- nothing to raise

The planner (aligned: yes; how much dialogue this needs: No further dialogue: the one blocking point was settled by the orchestrator's answer to Q750 and is taken here, and no question remains that only the asker can answer.):

- nothing to raise

The architect:

- A note for the planner: Plan, tests/test_breaking_a_guard_scenario.py: keep the two separate markers `@pytest.mark.fr("FR-185")` and `@pytest.mark.fr("FR-194")`, but drop the citation of tests/test_narrow_red.py:267 as their precedent. That line uses one marker with two arguments, and the S8 gate (tests/conftest.py:76, `marker.args[0]`) counts only the first. Say instead that each requirement gets its own marker, as tests/workbench/conftest.py:144-145 adds them.
- A note for the planner: For the architect's backlog after the build, not this run: tests/test_narrow_red.py:267's `@pytest.mark.fr("FR-176", "FR-185")` is counted by the S8 gate only for FR-176. Either split it into two markers, or have tests/conftest.py:76 read every argument and refuse a form it ignores. The second gives the marker's format one home that cannot drop a requirement without a word (operator's ideal: explicit interfaces).

The plan check:

- A note for the planner: Verified by reading tests/workbench/conftest.py:132-148: the hook adds every requirement in a scenario's SCENARIOS entry as an fr marker, so ('FR-185', 'FR-194') on scenario 1 matches the two markers the plan puts on the test, and the red run, which runs the file alone, still sees both.
- A note for the planner: Verified against features/breaking-a-guard-scenario.feature lines 7 and 12: the two scenario names in the plan's @scenario decorators and SCENARIOS entries match the feature file character for character, including the apostrophe in 'operator's'.
- A note for the planner: Verified that break 2's find is still exactly line 37 of prompts/propose_breaks.md on this checkout, ending at 'Every'.

The planner proposed plan version 1; it was agreed, and approved.

## The approved plan (version 1)

#### Plan: an operator's guard scenario is given a break like any other

##### What changes, and why

`prompts/propose_breaks.md` says **No break** for a test named in `already_true`. FR-194 (`checks.scenarios_caught_breaks`) needs every scenario of the operator's that the run bound to fail under some break. A guard scenario's glue is new and is named in `already_true`, so it never gets a break and the run is rejected. That happened to runs 263 and 266 (`orchestrator/overrides.md`, 2026-12-20). FR-194's rule is right, so the fix goes in the prompt. The run's own guard tests keep "no break". Each of the operator's scenarios gets one break.

How far this reaches: the proposer's inputs are `request, plan, diff, test_files` (`factory/workflows.py:76-78`). That file is hand-built and stays unchanged, as the ask says. The proposer is not given `already_true` or the list of the operator's scenarios. It tells guards apart by the plan's markings, and it tells the operator's scenarios by the glue in the diff and the feature files. So the new instruction is the same text in every run. Giving the proposer those lists is left for the backlog (below).

Depends on, presumed to work: `checks.tests_caught_breaks`, `_needing_breaks`, `_tried` and `scenarios_caught_breaks`. A break proposed for a test in `already_true` is still tried. It counts toward `made`, and any scenarios that fail under it are added to `fell`. No check changes.

##### Files

###### `prompts/propose_breaks.md` (builder)
Under "What to propose", keep the existing **No break** bullet word for word. Directly after it, add this bullet, wrapped as shown. The bold lead must stay on the bullet's first line, because the break for scenario 1 finds it there:

```
- **But one break for each of the operator's scenarios among them.** A test that runs one of the operator's
  scenarios (a Gherkin scenario in a feature file the operator wrote, which the run's tests bind) gets one break even
  when it is named in `already_true` as a guard on existing behaviour. The factory rejects the run when a scenario of
  the operator's that it bound fails under no break of its code (FR-194). Make the break bypass, in a file the run
  changed, the behaviour the scenario guards, where the run's code reaches it. For example: a read made without the
  query that hides rows, or markdown drawn without its sanitising.
```

The bullet does not say how to name the test, because the existing `test` bullet already says it (S9, one home per rule). Nothing else in the prompt changes.

###### `specs/001-near-loop-factory/spec.md` (builder)
In FR-185, after "...one break for each test the run added...", add one sentence: "A test the test writer named in `already_true` is given no break, except one that runs a scenario of the operator's, which is given a break that bypasses the behaviour it guards, so FR-194 can be met." Add an amendment note: *(Amended 2026-12-20, by run 267: runs 263 and 266 were rejected for FR-194 on guard scenarios that no break was asked for.)* FR-194's own wording is not touched, as the ask says.

###### `tests/conftest.py` (test writer)
Move `told(fake, task)` here from `tests/test_keeping_the_docs_true.py`, unchanged, next to `script` and `WRITE_TESTS`. A second test module now uses it, so it gets one obvious place (S9).

###### `tests/test_keeping_the_docs_true.py` (test writer)
Delete its `told` definition and import `told` from `tests.conftest`, on the existing `from tests.conftest import ...` line. No test in it changes.

###### `tests/test_breaking_a_guard_scenario.py` (test writer, new)
The glue for `features/breaking-a-guard-scenario.feature`, in the same pattern as `tests/test_keeping_the_docs_true.py`. Use exactly these two test function names, because the break proposer is given them below:
- `test_the_break_proposer_is_asked_for_a_break_of_a_guard_scenario`: `@pytest.mark.fr("FR-185")` and `@pytest.mark.fr("FR-194")`, plus `@scenario("breaking-a-guard-scenario.feature", "The break proposer is asked for a break of a guard scenario")`. It covers FR-185 as amended and FR-194 (S8: each test names the requirement it covers; the orchestrator's answer to Q750, 2026-12-20). Two `fr` markers on one test already appear at `tests/test_narrow_red.py:267`.
- `test_a_guard_test_that_is_not_one_of_the_operators_scenarios_still_gets_no_break`: `@pytest.mark.fr("FR-185")`, plus `@scenario(..., "A guard test that is not one of the operator's scenarios still gets no break")`.
- Each test carries its markers here as well as in the workbench table, because the red run runs this file alone (the reason the module comment in `test_keeping_the_docs_true.py` gives).
- Reuse `cycle`, `script`, `WRITE_TESTS` and `told` from `tests/conftest.py`.
- Given (scenario 1): the write_tests reply is `WRITE_TESTS` with its envelope given `already_true: [{"test": "test_empty_name_still_greets", "why": "guards the operator's scenario features/greeting.feature: An empty name is still greeted"}]`. Docstring: it describes the case and does not change what the proposer's prompt holds, because `already_true` is not one of the proposer's inputs.
- Given (scenario 2): the same, with `already_true: [{"test": "test_greets", "why": "a guard of the run's own"}]` (`test_greets` is one of `WRITE_TESTS`'s own tests). The docstring says the same as scenario 1's.
- When (shared): run `cycle(script(write_tests=...))`, then `told(fake, "# Task: break what each new test claims")`.
- Then (scenario 1): one loop over the three phrases that state what the Then says, each asserted with the phrase as its message: "one break for each of the operator's scenarios", "even when it is named in `already_true`", "bypass, in a file the run changed, the behaviour the scenario guards".
- Then (scenario 2): the prompt contains "**No break** for a test the test writer named in `already_true`".

###### `tests/workbench/conftest.py` (test writer)
Add to `SCENARIOS`, under a `# breaking-a-guard-scenario.feature` comment:
- "The break proposer is asked for a break of a guard scenario": `("FR-185", "FR-194")`
- "A guard test that is not one of the operator's scenarios still gets no break": `("FR-185",)`

This is a table entry, not a runner hook (FR-193). A missing entry is loud: `tests/workbench/conftest.py:141-148` raises a `UsageError`.

###### `docs/manual.md` (documenter)
In the steps table, row 7 (`propose_breaks`), after "one small edit to the run's code that should make it fail", add: "; a guard on existing behaviour gets none, unless it is one of your scenarios, which gets one that bypasses what it guards (FR-194)".

###### `CHANGELOG.md` (documenter)
One entry: the break proposer now asks for a break of each of the operator's guard scenarios, so FR-194 no longer rejects a run whose guard scenarios check what they say (runs 263, 266).

##### For the break proposer of this run

This part is for this run's break proposer, which reads this plan. The factory runs it from main's copy of `prompts/propose_breaks.md` (`factory/config.py` `PROMPTS_DIR`), and that copy does not yet hold this run's change. It still says **No break** for a test in `already_true`. **For this run, this plan overrides that rule:** propose exactly the two breaks below, even though the second one's test is named in `already_true`. This run is the change that lifts that rule for the operator's scenarios, and FR-194 rejects the run unless both of its scenarios fail under some break.

1. `file`: `prompts/propose_breaks.md`. `test`: `tests.test_breaking_a_guard_scenario::test_the_break_proposer_is_asked_for_a_break_of_a_guard_scenario`. `replace`: empty. Why: the prompt no longer asks for one break for each of the operator's scenarios. `find`, copied exactly as the line below, without any surrounding backticks:

```
**But one break for each of the operator's scenarios among them.**
```

2. `file`: `prompts/propose_breaks.md`. `test`: `tests.test_breaking_a_guard_scenario::test_a_guard_test_that_is_not_one_of_the_operators_scenarios_still_gets_no_break`. `replace`: empty. Why: the prompt no longer tells the proposer to give the run's own guard tests no break. `find` is the bullet's whole first line (line 37 today), copied exactly as below, without surrounding backticks, ending at `Every`:

```
- **No break** for a test the test writer named in `already_true`: it pins behaviour the run did not change. Every
```

The orchestrator does not commit the prompt change to main ahead of the run. If it did, scenario 1 would already hold at the baseline and could not fail first (S8).

##### Tests: kind, and what shows it works

| Test | Requirements | Kind | Shows |
|---|---|---|---|
| Scenario 1, "The break proposer is asked for a break of a guard scenario" | FR-185, FR-194 | **New behaviour** | The proposer's prompt asks for one break for each of the operator's scenarios, even one named in `already_true`, and asks that the break bypass the behaviour the scenario guards |
| Scenario 2, "A guard test that is not one of the operator's scenarios still gets no break" | FR-185 | **Guard on existing behaviour**: the test writer names it in `already_true` (FR-176) | The run's own guard tests still get no break |

This run is checked under FR-194 too. Both scenarios are bound, and each fails under one of the two breaks given above. Because the proposer runs from main's prompt, it is asked for scenario 2's break through this plan, not through the new bullet. Scenario 1's Then is met by the prompt's general wording, because the proposer is not told which scenarios are guards. The plan says so openly.

The change makes no refusal, so there is no refusal to test. One case is not handled here: a scenario the run binds whose guarded code lies in no file the run changed. See the backlog notes.

##### Comments and docs this change makes untrue

Checked:
- The comments in `factory/checks.py` (`_needing_breaks`, `tests_caught_breaks`) and `factory/workflows.py` still say what the code does, because which tests *need* a break has not changed. Also unchanged and still true: `contracts/workflow.md:54` and `:205`, and FR-185's existing sentence on new tests given no break "except those the test writer named in `already_true`".
- `orchestrator/playbook.md` ("every scenario a run binds must fail under some break") and `orchestrator/overrides.md` stay true.
- Untrue or incomplete, and fixed above: FR-185 and row 7 of the manual's steps table.

No document is left for the operator at merge.

##### Architect: backlog entries this run answers

None. The nearest entry, "`factory/workflows.py` (hand-built) `propose_breaks`: give it the exact JUnit ids of the new tests that need a break (what `checks._needing_breaks` knows)...", stays open, because this run does not change the proposer's inputs. Only the architect may change the backlog. Add these notes for later small sprints (tidies):
- Give `propose_breaks` the operator's scenarios named in `already_true`, with their JUnit ids, as an input (`factory/inputs.py`, plus the `inputs=` tuple in `factory/workflows.py`, which is hand-built). Then the proposer would not have to infer guards and scenarios from the plan and the glue. (S2: a stronger discrete layer.)
- A guard scenario whose guarded code lies in no file the run changed outside its tests cannot be broken, because FR-185 allows breaks only in those files, so FR-194 still rejects that run. To be decided by hand: change the check (hand-built), or have the planner keep such a scenario unbound.
- A plan that changes the break proposer's own prompt names its breaks, as run 267's does. The factory reads prompts from its clone of main so that a run cannot loosen the prompt that judges it. As a tidy: add a line to `prompts/propose_breaks.md` telling the proposer to propose as written any break the approved plan names outright.

##### Rulings applied

- The operator, 2026-12-18, "A" (FR-194 in `specs/001-near-loop-factory/spec.md`): a bound scenario that fails under no break stops the run. Kept as it is. This run makes the rule satisfiable for guard scenarios, its own scenario 2 included, and does not weaken it.
- The operator, 2026-12-18, run 258 (FR-176): the plan marks each test as new behaviour or a guard, and `already_true` names the guards. Applied in the table above, where scenario 2 is named as a guard.
- The orchestrator, 2026-12-20, answer to Q750 (this dialogue, round 2): scenario 1 covers FR-185 as amended and FR-194, and is marked with both on the test and in `SCENARIOS`, as constitution S8 asks.
- The operator, 2026-11-26 (planner prompt): plan only what the change touches. The checks and the workflow are presumed to work.

### The estimate

Small: five steps (tests, red, build, breaks, docs). Two prompt and spec edits, one new glue module of about 50 lines, one helper moved and two table rows added. Roughly 30–45 minutes of steps and $6–10, between runs 258 and 260.

Beside it, from the factory's own records, the last 5 runs of this kind on this codebase that were accepted:

- Run 265 (accepted, 2026-12-20): 72 minutes of steps, $14.70
- Run 261 (accepted, 2026-12-19): 94 minutes of steps, $25.03
- Run 260 (accepted, 2026-12-18): 44 minutes of steps, $12.38
- Run 259 (accepted, 2026-12-18): 64 minutes of steps, $18.09
- Run 258 (accepted, 2026-12-18): 19 minutes of steps, $2.83

### Notes raised on this plan, not taken into it

Notes never hold the dialogue open; the plan above is what is built. Reply with any you want taken.

- the architect: Plan, tests/test_breaking_a_guard_scenario.py: keep the two separate markers `@pytest.mark.fr("FR-185")` and `@pytest.mark.fr("FR-194")`, but drop the citation of tests/test_narrow_red.py:267 as their precedent. That line uses one marker with two arguments, and the S8 gate (tests/conftest.py:76, `marker.args[0]`) counts only the first. Say instead that each requirement gets its own marker, as tests/workbench/conftest.py:144-145 adds them.
- the architect: For the architect's backlog after the build, not this run: tests/test_narrow_red.py:267's `@pytest.mark.fr("FR-176", "FR-185")` is counted by the S8 gate only for FR-176. Either split it into two markers, or have tests/conftest.py:76 read every argument and refuse a form it ignores. The second gives the marker's format one home that cannot drop a requirement without a word (operator's ideal: explicit interfaces).
- the plan check: Verified by reading tests/workbench/conftest.py:132-148: the hook adds every requirement in a scenario's SCENARIOS entry as an fr marker, so ('FR-185', 'FR-194') on scenario 1 matches the two markers the plan puts on the test, and the red run, which runs the file alone, still sees both.
- the plan check: Verified against features/breaking-a-guard-scenario.feature lines 7 and 12: the two scenario names in the plan's @scenario decorators and SCENARIOS entries match the feature file character for character, including the apostrophe in 'operator's'.
- the plan check: Verified that break 2's find is still exactly line 37 of prompts/propose_breaks.md on this checkout, ending at 'Every'.

## How it follows the ideals

- Well-defined layers: the change stays in the proposer's prompt, its requirement and their tests. The hand-built check and workflow layer keeps its interface, and FR-194 is unchanged.
- Readable code: the new glue follows `test_keeping_the_docs_true.py` step for step. Each Given's docstring says the case it describes does not change the prompt, and each phrase is asserted with itself as the message.
- Language paradigms: the tests are plain pytest-bdd steps with markers, as in the rest of the suite.
- Parametrised tests: scenario 1's three phrases are one loop over a table, not three asserts written out.

## How it went

| Step | Attempt | Result |
|------|---------|--------|
| dialogue_analyst | 1 | passed |
| dialogue_planner | 1 | passed |
| dialogue_architect | 1 | passed |
| dialogue_check | 1 | passed |
| dialogue_analyst | 2 | passed |
| dialogue_planner | 2 | passed |
| dialogue_architect | 2 | passed |
| dialogue_check | 2 | passed |
| dialogue_analyst | 3 | passed |
| dialogue_planner | 3 | passed |
| dialogue_architect | 3 | passed |
| dialogue_check | 3 | passed |
| baseline | 1 | passed |
| write_tests | 1 | passed |
| red | 1 | passed |
| build | 1 | passed |
| test | 1 | passed |
| propose_breaks | 1 | passed |
| try_breaks | 1 | passed |
| check_survivors | 1 | passed |
| check_scenario_breaks | 1 | passed |
| architecture_review | 1 | passed |
| document | 1 | passed |
| converge | 1 | passed |
| retro | 1 | passed |
| finish | 1 | passed |

**Outcome: accepted.** the tests pass and the review found the result matches the request, the plan and the ideals

## The review: accept

- The build matches the approved plan. The new bullet in prompts/propose_breaks.md is the plan's text word for word and sits directly after the unchanged 'No break' bullet. FR-185 gets the planned sentence and amendment note, and FR-194 is untouched. The manual's step 7 row and the CHANGELOG entry are as planned.
- Scenario 1's Then ('it is asked to give that scenario a break that bypasses, in the run's code, the behaviour it guards') is checked against the prompt's general wording ('one break for each of the operator's scenarios'), not against the particular scenario. The proposer is not told which scenarios are guards, and the plan says this openly, so I do not count it as a weak Then. Making it specific needs a new proposer input in factory/workflows.py (hand-built) and factory/inputs.py, which is already in the backlog.
- In both scenarios the Given sets an already_true that the proposer never reads, so its prompt does not depend on the Given. The plan and the step docstrings say so. If you want the scenarios to tell cases apart, the backlog entry about giving propose_breaks those inputs is the way.
- Both planned breaks were caught, so each of the run's two bound scenarios failed under a break, as FR-194 requires. The new tests failed first at scenario 1's Then, as S8 asks. Scenario 2 is a guard and held before the build, as the plan expects.
- I found no doc the change left untrue. contracts/workflow.md:54 and :205, the comments in factory/checks.py (including the 'none was needed' message at line 950) and prompts/write_tests.md still describe which tests need a break, and that has not changed.

## Sprint review

For the operator at merge: what to take into the next request.

### Unbuilt

- none

### Requirement changes proposed

- none

### Ideals reported broken

- none

### Implementation details

- The build applied a note the plan did not take in: the architect's note 'For the architect's backlog after the build, not this run' about tests/conftest.py:76 reading only marker.args[0]. It is added as a Warning in docs/backlog.md under the run's heading.
- The first backlog entry the plan asked for (give propose_breaks the operator's scenarios named in already_true as an input) also asks that the Given steps of tests/test_breaking_a_guard_scenario.py be made to change what the proposer is told. This goes beyond the plan's wording of that tidy.
- In FR-185 the new sentence follows the whole sentence that holds '...one break for each test the run added' (after its ': an object naming ...' clause), not that phrase alone. The meaning is unchanged.
- `told` is placed directly after `script` in tests/conftest.py. The plan said 'next to script and WRITE_TESTS'. Same intent.

### Architect's warnings

- prompts/propose_breaks.md (or prompts/dialogue_planner.md): a plan that changes the break proposer's prompt must override main's copy in its own text, as run 267's did; settle one rule for it that lets a plan add breaks but never waive one, so a run cannot loosen the prompt that judges it.
- tests/conftest.py:76 reads only marker.args[0], so tests/test_narrow_red.py:267's @pytest.mark.fr("FR-176", "FR-185") counts for FR-176 alone; read every argument there or refuse more than one.

### Architect's suggestions

- factory/inputs.py and factory/workflows.py (hand-built): give propose_breaks the operator's scenarios named in already_true, with their JUnit ids, as an input, then make the Given steps of tests/test_breaking_a_guard_scenario.py change what the proposer is told; today they set an already_true nothing reads.
- Tidy: a guard scenario whose guarded code lies in no file the run changed outside its tests cannot be broken under FR-185, so FR-194 still rejects the run; decide by hand whether the check changes or the planner keeps such a scenario unbound.

## What changed

The break proposer now asks for one break of each of the operator's scenarios, even one the test writer named in `already_true` as a guard on existing behaviour, and the break bypasses what that scenario guards in the run's code. The run's own guard tests still get no break. Before this, FR-194 rejected runs 263 and 266 because their guard scenarios were given no break at all. The change is in `prompts/propose_breaks.md` (one new bullet, the existing **No break** bullet kept word for word), in FR-185 of `specs/001-near-loop-factory/spec.md` (one sentence and an amendment note), and in the new glue `tests/test_breaking_a_guard_scenario.py` for the two scenarios in `features/breaking-a-guard-scenario.feature`. `told` moved from the docs test module to `tests/conftest.py`, and two rows went into `SCENARIOS` in `tests/workbench/conftest.py`. The run's tests after the build passed: `1504 passed, 67 skipped, 5 deselected, 2 warnings in 435.76s (0:07:15)`. The run added 77 lines of tests, within the 300-line budget, and cut or rewrote 6 lines with no test files deleted. Smell recorded: `lines_within_length` on `specs/001-near-loop-factory/spec.md:419` (4138 characters), the amended FR-185 line. That file is outside the documentation paths, so I left it for the operator. Coverage is not measured on this codebase. Not done by me: the working tree already holds changes to `docs/backlog.md`, which is the architect's file. I did not touch it, and the factory will undo that change and stop the run, as the instructions say. To see the change working, run `pytest tests/test_breaking_a_guard_scenario.py`.

## Smells

Measured by the factory and reported, never a reason a step went back: tidy them at merge or in a later tidy.

- build (attempt 1), lines_within_length: these added lines are longer than this codebase's 120, counting indentation: specs/001-near-loop-factory/spec.md:419 (4138)

## What the factory measured

- The tests after the build, as the factory ran them (test, attempt 1): passed. The test command's last line: `1504 passed, 67 skipped, 5 deselected, 2 warnings in 435.76s (0:07:15)`
- Lines of tests this run added: 77; the codebase's budget for one run: 300, so within it.
- Lines of tests this run removed or rewrote: 6; test files deleted: none. A test cut removes lines: none were cut only if this is 0.
- Smells found: build (attempt 1), lines_within_length: these added lines are longer than this codebase's 120, counting indentation: specs/001-near-loop-factory/spec.md:419 (4138)
- Coverage: not measured on this codebase.

## The tests before and after the build

### Before the build

```text
F..............                                                          [100%]
=================================== FAILURES ===================================
_______ test_the_break_proposer_is_asked_for_a_break_of_a_guard_scenario _______

fixturefunc = <function _a_break_that_bypasses at 0x789489d95380>
request = <FixtureRequest for <Function test_the_break_proposer_is_asked_for_a_break_of_a_guard_scenario>>
kwargs = {'ctx': {'write_tests': {'envelope': {'summary': 'greeting tests', 'test_files': ['tests/test_hello.py'], 'edge_cases'... unclear, contradictory or slow in what you were given). It goes to the sprint's retro. Leave it out if nothing did."}}

    def call_fixture_func(
        fixturefunc: _FixtureFunc[FixtureValue], request: FixtureRequest, kwargs
    ) -> FixtureValue:
        if inspect.isgeneratorfunction(fixturefunc):
            fixturefunc = cast(Callable[..., Generator[FixtureValue]], fixturefunc)
            generator = fixturefunc(**kwargs)
            try:
                fixture_result = next(generator)
            except StopIteration:
                raise ValueError(f"{request.fixturename} did not yield a value") from None
            finalizer = functools.partial(_teardown_yield_fixture, fixturefunc, generator)
            request.addfinalizer(finalizer)
        else:
            fixturefunc = cast(Callable[..., FixtureValue], fixturefunc)
>           fixture_result = fixturefunc(**kwargs)
                             ^^^^^^^^^^^^^^^^^^^^^

.venv/lib/python3.14/site-packages/_pytest/fixtures.py:1074: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

ctx = {'write_tests': {'envelope': {'summary': 'greeting tests', 'test_files': ['tests/test_hello.py'], 'edge_cases': ['an e..., unclear, contradictory or slow in what you were given). It goes to the sprint's retro. Leave it out if nothing did."}

    @then("it is asked to give that scenario a break that bypasses, in the run's code, the behaviour it guards")
    def _a_break_that_bypasses(ctx):
        for phrase in ("one break for each of the operator's scenarios", "even when it is named in `already_true`",
                       "bypass, in a file the run changed, the behaviour the scenario guards"):
>           assert phrase in ctx["told"], phrase
E           AssertionError: one break for each of the operator's scenarios
E           assert "one break for each of the operator's scenarios" in "# Task: break what each new test claims The tests pass. Would each test this run added fail if the behaviour it claim...g, unclear, contradictory or slow in what you were given). It goes to the sprint's retro. Leave it out if nothing did."

tests/test_breaking_a_guard_scenario.py:62: AssertionError
- generated json file: /home/twillis/.tomfactory/workspaces/267/scenario-report.json -
=========================== short test summary info ============================
FAILED tests/test_breaking_a_guard_scenario.py::test_the_break_proposer_is_asked_for_a_break_of_a_guard_scenario
1 failed, 14 passed in 11.63s
```

### After the build

```text
........................................................................ [  4%]
........................................................................ [  9%]
........................................................................ [ 13%]
........................................................................ [ 18%]
........................................................................ [ 22%]
........................................................................ [ 27%]
........................................................................ [ 32%]
........................................................................ [ 36%]
........................................................................ [ 41%]
........................................................................ [ 45%]
...............ssss....................................sssssssssssssssss [ 50%]
ssssssssssssssssssssss..........ssssssssssssssssssssssss................ [ 54%]
........................................................................ [ 59%]
........................................................................ [ 64%]
........................................................................ [ 68%]
........................................................................ [ 73%]
........................................................................ [ 77%]
........................................................................ [ 82%]
........................................................................ [ 87%]
........................................................................ [ 91%]
........................................................................ [ 96%]
...........................................................              [100%]
=============================== warnings summary ===============================
tests/test_own_code.py::test_the_factorys_own_code_is_measured_and_reported_never_failed
  /home/twillis/.tomfactory/workspaces/267/tests/test_own_code.py:37: UserWarning: The factory's own code, reported, not judged: 6753 non-blank lines; 12 of its 596 functions have a cognitive complexity over 15, the highest: factory/workflows.py:overridden (42), factory/engine.py:next_step (36), factory/operations.py:stages (32), factory/cli.py:print_run (28), factory/dialogue.py:transcript (22), factory/run_record.py:render (21), factory/checks.py:_checks_something (19), factory/agent.py:run_agent (18), factory/checks.py:envelope_valid (18), factory/run_record.py:step_message (18)
    warnings.warn(f"The factory's own code, reported, not judged: {non_blank_lines()} non-blank lines; "

tests/workbench/test_a_runs_cost_at_a_glance.py::test_a_runs_total_cost_is_among_its_first_facts
  /home/twillis/.tomfactory/workspaces/267/.venv/lib/python3.14/site-packages/_pytest/fixtures.py:1392: PytestRemovedIn10Warning: Session-scoped fixtures defined as instance methods are deprecated.
  Instance attributes set in the 'base_url' fixture will NOT be visible to test methods,
  as each test gets a new instance while the fixture runs only once per class.
  Use a @classmethod decorator below @pytest.fixture and set attributes on cls instead.
  See https://docs.pytest.org/en/stable/deprecations.html#class-scoped-fixture-as-instance-method
    fixturefunc = resolve_fixture_function(fixturedef, request)

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
- generated json file: /home/twillis/.tomfactory/workspaces/267/scenario-report.json -
1504 passed, 67 skipped, 5 deselected, 2 warnings in 435.76s (0:07:15)
```

## Time and cost

| Step | Attempt | Model | Outcome | Minutes | Cost |
|------|---------|-------|---------|---------|------|
| dialogue_analyst | 1 | standard | passed | 0.5 | $0.29 |
| dialogue_planner | 1 | standard | passed | 3.0 | $1.15 |
| dialogue_architect | 1 | standard | passed | 0.7 | $0.33 |
| dialogue_check | 1 | standard | passed | 1.4 | $0.59 |
| dialogue_analyst | 2 | standard | passed | 0.2 | $0.14 |
| dialogue_planner | 2 | standard | passed | 1.6 | $0.51 |
| dialogue_architect | 2 | standard | passed | 0.9 | $0.32 |
| dialogue_check | 2 | standard | passed | 1.6 | $0.71 |
| dialogue_analyst | 3 | standard | passed | 0.1 | $0.11 |
| dialogue_planner | 3 | standard | passed | 0.7 | $0.28 |
| dialogue_architect | 3 | standard | passed | 0.3 | $0.22 |
| dialogue_check | 3 | standard | passed | 0.2 | $0.21 |
| baseline | 1 | - | passed | 8.7 | $0.00 |
| write_tests | 1 | standard | passed | 1.1 | $0.57 |
| red | 1 | - | passed | 0.2 | $0.00 |
| build | 1 | standard | passed | 0.5 | $0.31 |
| test | 1 | - | passed | 7.3 | $0.00 |
| propose_breaks | 1 | standard | passed | 0.2 | $0.20 |
| try_breaks | 1 | - | passed | 0.5 | $0.00 |
| check_survivors | 1 | - | passed | 0.0 | $0.00 |
| check_scenario_breaks | 1 | - | passed | 0.0 | $0.00 |
| architecture_review | 1 | standard | passed | 0.8 | $0.48 |
| document | 1 | light | passed | 0.3 | $0.01 |
| converge | 1 | standard | passed | 0.6 | $0.33 |
| retro | 1 | light | passed | 0.9 | $0.01 |
| finish | 1 | - | passed | 0.0 | $0.00 |

Total: 32.3 minutes of steps, $6.76.
Waiting for the operator, and between steps: 26.2 minutes.
The dialogue's speakers: $4.85 in all, the sum of their rows above.

## Commits on the run's branch

- `917fb21 Plan: an operator's guard scenario is given a break like any other`
- `0ed11df Tests: Glue for features/breaking-a-guard-scenario.feature: scenario 1…`
- `7338dfc Build: Added the plan's bullet to prompts/propose_breaks.md, right…`
- `468c17b Backlog: A narrow, well-placed fix: the contradiction is resolved in…`
- `ba73547 Retro: The guard-scenario break rule was built and passed its tests…`
