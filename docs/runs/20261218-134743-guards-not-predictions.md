# Run 258: accepted

*A change run, started 2026-12-18 13:47 UTC, took 42m 43s, an estimated $2.83 of agent time.*

## The request

Ask (from the operator, through the orchestrator): settle a standing disagreement between the planner's and the plan
check's prompts about tests that pass before the build. The operator chose this on 2026-12-18, after a cost review.

Measured 2026-12-18 from the factory's records (the orchestrator read a sample of 20 of the rounds after a blocking
plan check): the most frequent recurring dispute in the planning dialogue is this one, in runs 101, 102, 109, 171 and
210 among others. The plan check blocks with "these planned tests pass before the build; name them as existing
behaviour" (prompts/dialogue_check.md, "What to look for": "one that guards behaviour already true is a point unless
the plan names it as existing behaviour"). The planner declines, citing its own rule "Do not predict which tests fail
before the build" (prompts/dialogue_planner.md, "What every plan says, and does not"; the same rule in
prompts/plan.md). Each time it usually costs one more dialogue round (about $2). Meanwhile prompts/write_tests.md
already depends on the plan saying it: `already_true` names "each new test the plan says pins behaviour already there"
(FR-176), and the red check sends back any new test that passes before the build unless it is named there.

Run 102's planner found the settlement, which the operator takes: the plan marks each planned test as one of two
kinds, **new behaviour** (it fails before the build) or **a guard on existing behaviour** (it passes before the build,
and pins what the change must not break). Marking a test's kind is not predicting a failure: the rule against a
predicted list of failing tests stays, and says the difference.

What to change, in the prompts only:
1. prompts/dialogue_planner.md and prompts/plan.md: beside "Do not predict which tests fail before the build", require
   every planned test to be marked new behaviour or guard, and say why that is not a prediction (it is the plan's
   design, which the test writer's `already_true` reads).
2. prompts/dialogue_check.md: a planned test that guards behaviour already true is a point only when the plan has not
   marked it a guard; a test marked new behaviour that cannot fail before the build is still blocking. The check does
   not ask the planner to list which tests fail.
3. prompts/write_tests.md: `already_true` names the tests the plan marks as guards (the same words as the plan's), so
   the three prompts use one term.

Tests: this codebase checks prompt wording in its tests; follow that pattern, one parametrised test over the prompts
that must carry the shared term, rather than one test per prompt. Change no hand-built file and no code: this is
wording. If a hand-built file seems to need a change, say so in the plan for the operator instead.

## The dialogue

### Round 1

The analyst:

- nothing to raise

The planner (aligned: yes; how much dialogue this needs: None: the ask states the operator's settlement and names every file, and the codebase settles the rest (the shared term, where the test lives, which requirement it names).):

- nothing to raise

The architect:

- A note for the planner: Put `test_the_prompts_share_one_term_for_a_guard` in tests/test_what_agents_are_told.py, which already holds the parametrised prompt-wording pins (FR-172) and defines PROMPTS, instead of tests/test_narrow_red.py, which tests the red check's behaviour; this is the pattern the ask names and S9's 'each behaviour tested once, at the level where it lives'.
- A note for the planner: In the new test, hold the shared term 'guard on existing behaviour' in one module-level constant that the rows build their phrases from, so renaming the term later changes one line, not four (operator's ideal: one home for a repeated thing).
- A note for the planner: In specs/001-near-loop-factory/spec.md FR-176, reword the added sentence so it parses, e.g. 'the plan check raises a guard the plan has not marked, and a test marked new behaviour that cannot fail before the build'.
- A note for the planner: The planner's rule is now written twice, in prompts/dialogue_planner.md and prompts/plan.md; leave the copy for this run (the new test catches drift), and I will add a backlog entry to move the shared planning rules into one fragment that factory/driver.py (hand-built) puts into both prompts.

The plan check:

- A note for the planner: Verified by reading the files: none of dialogue_planner.md, plan.md, dialogue_check.md or write_tests.md contains 'guard on existing behaviour' today; 'unless the plan names it as existing behaviour' (dialogue_check.md:78-79) and 'the plan says pins behaviour already there' (write_tests.md:72) are present once whitespace is collapsed, so every row of the new test fails before the build.
- A note for the planner: Verified: the new dialogue_check.md bullet still contains 'what makes it fail before the build', which tests/test_sprint_cycle.py:254 pins, and the planner bullets keep 'Do not predict which tests', which tests/test_sprint_cycle.py:166 pins.
- A note for the planner: FR-176's existing parenthesis still says already_true holds 'the new tests the plan says pin behaviour already there'; since the plan edits FR-176 anyway, reword that parenthesis to 'the new tests the plan marks as a guard on existing behaviour', so the spec does not keep the old term beside the new one.
- A note for the planner: In the sentence added to FR-176, 'the plan check raises an unmarked guard, and a test marked new behaviour that cannot fail before the build' leaves unsaid that the second case blocks, as the ask says; consider 'raises an unmarked guard as a point and blocks on a test marked new behaviour that cannot fail before the build'.
- A note for the planner: tests/test_narrow_red.py's module docstring names only FR-152 and FR-153; a prompt-wording test there makes it less true, so update the docstring to name FR-176's prompt wording, or put the test in tests/test_what_agents_are_told.py, where prompt wording is already tested this way.
- A note for the planner: docs/suggestions.md:378 has an OPEN item quoting 'unless the plan names it as existing behaviour' and asking that the plan check and red 'never disagree'; this run largely answers it, so the documenter or architect might mark it, but it is not in docs/backlog.md and nothing requires it.
- A note for the planner: The new prompt bullets must be wrapped to the codebase's line_length of 120; the test collapses whitespace, so wrapping cannot break it.

The planner proposed plan version 1; it was agreed, and approved.

## The approved plan (version 1)

### Plan: a test is marked new behaviour or a guard on existing behaviour

**The ruling it applies:** the operator's choice on 2026-12-18, after the cost review, recorded in this run's ask. It takes run 102's settlement: each planned test is marked **new behaviour** (fails before the build) or **a guard on existing behaviour** (passes before it and pins what the change must not break). The rule against predicting which tests fail stays. The shared term in all three roles is **"guard on existing behaviour"**.

#### 1. Test first (test writer): `tests/test_narrow_red.py`
- Add one parametrised test, `test_the_prompts_share_one_term_for_a_guard`, marked `@pytest.mark.fr("FR-176")`. It goes in the file that already holds FR-176's red tests and uses the `config` it already imports.
- Each case reads `config.PROMPTS_DIR / prompt` with whitespace collapsed (`" ".join(text.split())`, as `tests/test_what_agents_are_told.py` does). It asserts every phrase in `says` is present and every phrase in `gone` is absent.

| id | prompt | says | gone |
|---|---|---|---|
| the planner | `dialogue_planner.md` | "new behaviour or a guard on existing behaviour"; "not a prediction"; "Do not predict which tests fail before the build" | — |
| the one-shot planner | `plan.md` | the same three | — |
| the plan check | `dialogue_check.md` | "has not marked it a guard on existing behaviour"; "marks new behaviour"; "is still blocking"; "Do not ask the plan to list which tests fail" | "unless the plan names it as existing behaviour" |
| the test writer | `write_tests.md` | "the plan marks as a guard on existing behaviour" | "the plan says pins behaviour already there" |

Every case should fail today: none of the four prompts contains "guard on existing behaviour", and both `gone` phrases are still there. This is the case's design, not a prediction.

The kind of each planned test is:
- **New behaviour:** every row of this test.
- **Guards on existing behaviour:** none are planned. The existing pins `("plan.md", "Do not predict which tests")` in `tests/test_sprint_cycle.py` and the FR-172 phrases in `tests/test_what_agents_are_told.py` stay unchanged, and the new wording must keep them true.

#### 2. Prompts (builder)
- **`prompts/dialogue_planner.md`**, under "What every plan says, and does not": replace the "Do not predict" bullet with:
  > - **Mark each planned test new behaviour or a guard on existing behaviour.** New behaviour fails before the build; a guard on existing behaviour passes before it and pins what the change must not break. Marking a test's kind is not a prediction: it is the plan's design, which the test writer's `already_true` reads.
  > - **Do not predict which tests fail before the build.** The factory runs them and records what failed.
- **`prompts/plan.md`**: the same two bullets in its matching section. Keep its existing tail: "a predicted list has been wrong every time it was tried."
- **`prompts/dialogue_check.md`**, "What to look for": replace the bullet "A planned test that cannot fail before the build…" with:
  > - A planned test that cannot fail before the build. For each test the plan marks new behaviour, say what makes it fail before the build; one that cannot is still blocking. A planned test that guards behaviour already true is a point only when the plan has not marked it a guard on existing behaviour. Do not ask the plan to list which tests fail before the build.
- **`prompts/write_tests.md`**, the `already_true` key: change it to "each new test the plan marks as a guard on existing behaviour, so it passes before anything is built, as `{\"test\": its name, \"why\": where the plan says so}`".

#### 3. Requirement (builder): `specs/001-near-loop-factory/spec.md`
Add one sentence to **FR-176**, after "with why)":
> The plan marks each planned test as new behaviour or as a guard on existing behaviour, and `already_true` names the guards; the plan check raises an unmarked guard, and a test marked new behaviour that cannot fail before the build (the operator's choice, 2026-12-18, run 258).

Constitution S8 requires the new test to name the requirement it covers, so FR-176 must state this. It is the only change outside the prompts. It is wording, not code or a hand-built file.

#### 4. CHANGELOG.md (documenter)
One entry: "A planned test is marked new behaviour or a guard on existing behaviour (FR-176)". Say that the planner, the plan check and the test writer now share the term, and that the rule against predicting failures stands.

#### 5. Architect
No backlog entry answers this run. I searched `docs/backlog.md` for "predict", "already_true", "pass before" and "guard". The architect closes none.

#### Where this differs from the ask
- It also adds one sentence to FR-176, for the S8 reason above.
- `prompts/propose_breaks.md` says "a test the test writer named in `already_true`: it pins behaviour the run did not change." That is still true, so it is left alone.

#### Left for the operator at merge
`factory/checks.py:586-587` (hand-built) sends a passing test back with "where it pins behaviour already there that the plan names, list it in already_true with why". It stays true, but to match the shared term the operator may reword it to "that the plan marks as a guard on existing behaviour". No step may make that edit.

#### How tests show it works
- Before the build, the new test's four rows fail on the missing term and the old wording that is still there.
- After the build, they pass.
- The FR-096 and FR-172 wording pins still pass.

### The estimate

Small, about the size of run 249 or run 257 (one parametrised test, four prompt edits, one sentence in the spec, one CHANGELOG entry): test writer, builder, documenter, architect and review, about 20 minutes of steps and about $3 to $4.

Beside it, from the factory's own records, the last 5 runs of this kind on this codebase that were accepted:

- Run 257 (accepted, 2026-12-18): 23 minutes of steps, $4.12
- Run 255 (accepted, 2026-12-17): 32 minutes of steps, $8.52
- Run 249 (accepted, 2026-12-17): 19 minutes of steps, $3.50
- Run 244 (accepted, 2026-12-17): 30 minutes of steps, $6.17
- Run 242 (accepted, 2026-12-14): 51 minutes of steps, $16.63

### Notes raised on this plan, not taken into it

Notes never hold the dialogue open; the plan above is what is built. Reply with any you want taken.

- the architect: Put `test_the_prompts_share_one_term_for_a_guard` in tests/test_what_agents_are_told.py, which already holds the parametrised prompt-wording pins (FR-172) and defines PROMPTS, instead of tests/test_narrow_red.py, which tests the red check's behaviour; this is the pattern the ask names and S9's 'each behaviour tested once, at the level where it lives'.
- the architect: In the new test, hold the shared term 'guard on existing behaviour' in one module-level constant that the rows build their phrases from, so renaming the term later changes one line, not four (operator's ideal: one home for a repeated thing).
- the architect: In specs/001-near-loop-factory/spec.md FR-176, reword the added sentence so it parses, e.g. 'the plan check raises a guard the plan has not marked, and a test marked new behaviour that cannot fail before the build'.
- the architect: The planner's rule is now written twice, in prompts/dialogue_planner.md and prompts/plan.md; leave the copy for this run (the new test catches drift), and I will add a backlog entry to move the shared planning rules into one fragment that factory/driver.py (hand-built) puts into both prompts.
- the plan check: Verified by reading the files: none of dialogue_planner.md, plan.md, dialogue_check.md or write_tests.md contains 'guard on existing behaviour' today; 'unless the plan names it as existing behaviour' (dialogue_check.md:78-79) and 'the plan says pins behaviour already there' (write_tests.md:72) are present once whitespace is collapsed, so every row of the new test fails before the build.
- the plan check: Verified: the new dialogue_check.md bullet still contains 'what makes it fail before the build', which tests/test_sprint_cycle.py:254 pins, and the planner bullets keep 'Do not predict which tests', which tests/test_sprint_cycle.py:166 pins.
- the plan check: FR-176's existing parenthesis still says already_true holds 'the new tests the plan says pin behaviour already there'; since the plan edits FR-176 anyway, reword that parenthesis to 'the new tests the plan marks as a guard on existing behaviour', so the spec does not keep the old term beside the new one.
- the plan check: In the sentence added to FR-176, 'the plan check raises an unmarked guard, and a test marked new behaviour that cannot fail before the build' leaves unsaid that the second case blocks, as the ask says; consider 'raises an unmarked guard as a point and blocks on a test marked new behaviour that cannot fail before the build'.
- the plan check: tests/test_narrow_red.py's module docstring names only FR-152 and FR-153; a prompt-wording test there makes it less true, so update the docstring to name FR-176's prompt wording, or put the test in tests/test_what_agents_are_told.py, where prompt wording is already tested this way.
- the plan check: docs/suggestions.md:378 has an OPEN item quoting 'unless the plan names it as existing behaviour' and asking that the plan check and red 'never disagree'; this run largely answers it, so the documenter or architect might mark it, but it is not in docs/backlog.md and nothing requires it.
- the plan check: The new prompt bullets must be wrapped to the codebase's line_length of 120; the test collapses whitespace, so wrapping cannot break it.

## How it follows the ideals

- Well-defined layers with explicit interfaces: the plan's marking is now the stated interface between the planner, the plan check and the test writer's `already_true`, in one term.
- Readable by a newcomer: each prompt says the rule in plain sentences and says why a marked kind is not a prediction.
- Follow the language's paradigms: the test is plain pytest, in the repo's existing whitespace-collapsing phrase-check style.
- Parametrised tests: one test with a table of four prompt cases, as the ask and S9 require.

## Where it conflicts with them

- The ask says 'in the prompts only', but constitution S8 requires the new test to name a requirement it covers, so the plan adds one sentence to FR-176 in the spec (not a hand-built file and not code); the constitution wins.

## How it went

| Step | Attempt | Result |
|------|---------|--------|
| dialogue_analyst | 1 | passed |
| dialogue_planner | 1 | passed |
| dialogue_architect | 1 | passed |
| dialogue_check | 1 | passed |
| baseline | 1 | passed |
| write_tests | 1 | passed |
| red | 1 | passed |
| build | 1 | passed |
| test | 1 | passed |
| propose_breaks | 1 | passed |
| try_breaks | 1 | passed |
| check_survivors | 1 | passed |
| architecture_review | 1 | passed |
| document | 1 | passed |
| converge | 1 | passed |
| retro | 1 | passed |
| finish | 1 | passed |

**Outcome: accepted.** the tests pass and the review found the result matches the request, the plan and the ideals

## The review: accept

- All four prompts now carry the wording the request and plan asked for: both planner prompts require marking each test as new behaviour or a guard on existing behaviour and explain why that is not a prediction, the plan check blocks on a new-behaviour test that cannot fail and raises only unmarked guards, and the test writer's already_true names the tests the plan marks as a guard on existing behaviour.
- The rule 'Do not predict which tests fail before the build' is kept in both planner prompts, and plan.md keeps its tail sentence.
- The one parametrised test is the one the plan designed; all four rows failed before the build and pass after it, and all four breaks were caught.
- No hand-built file and no code was changed; the one change outside the prompts and tests is the planned sentence in FR-176.
- At merge, consider rewording FR-176's parenthesis ('the plan says pin behaviour already there') to the shared term and making its added sentence say the plan check blocks on a new-behaviour test that cannot fail; the plan left both as they are and the backlog records them.
- At merge, consider rewording factory/checks.py:586-587 (hand-built) from 'that the plan names' to 'that the plan marks as a guard on existing behaviour'.
- Smell: the FR-176 line in specs/001-near-loop-factory/spec.md is 1261 characters, over the 120-character limit.

## Sprint review

For the operator at merge: what to take into the next request.

### Unbuilt

- none

### Requirement changes proposed

- none

### Ideals reported broken

- none

### Implementation details

- The new test holds the shared term in a module-level constant GUARD that the rows build their phrases from; this applies the architect's note 'hold the shared term in one module-level constant', which was not taken into the plan.
- The module docstring of tests/test_narrow_red.py was extended to name FR-176's prompt wording; this applies the plan check's note about the docstring, which was not taken into the plan.
- The architect added a backlog entry to move the planning rules shared by dialogue_planner.md and plan.md into one fragment; this applies the architect's note saying it would do so, which was not taken into the plan.
- The architect added four further backlog entries (FR-176 wording, factory/checks.py's send-back wording, the test's placement, docs/suggestions.md:378); the plan said only that the architect closes none, which still holds.
- The CHANGELOG entry carries more than the plan named ('Where it lives', 'To see it', 'Not done here', the measured test result); its headline and content match the plan.

### Architect's warnings

- In specs/001-near-loop-factory/spec.md FR-176, reword the parenthesis 'the new tests the plan says pin behaviour already there' to the new term, and make the added sentence say the plan check raises an unmarked guard as a point and blocks on a test marked new behaviour that cannot fail before the build; as written the spec carries two terms and omits the blocking rule.

### Architect's suggestions

- In factory/checks.py (hand-built) lines 586-587 and the _already_true docstring, change 'pins behaviour already there that the plan names' to 'that the plan marks as a guard on existing behaviour', so red and the test writer's prompt use one term (operator's edit).
- Move test_the_prompts_share_one_term_for_a_guard and GUARD from tests/test_narrow_red.py to tests/test_what_agents_are_told.py, where the parametrised prompt-wording pins live (S9: tested once, at the level where it lives).
- Move the shared rules under 'What every plan says, and does not' in prompts/dialogue_planner.md and prompts/plan.md into one prompts/fragments/planning.md that factory/driver.py (hand-built) attaches to both (S9: one home).
- Mark the OPEN item at docs/suggestions.md:378 (plan check and red disagreeing over passing tests) answered by FR-176 and run 20261218-134743-guards-not-predictions.

## What changed

Added a 'Changed' entry to CHANGELOG.md (FR-176) saying the planner, the plan check and the test writer now share one term, 'guard on existing behaviour'. A planned test is marked new behaviour (fails before the build) or a guard on existing behaviour (passes before it), and the test writer's already_true names the guards. The plan check raises an unmarked guard as a point and still blocks on a new-behaviour test that cannot fail before the build. The rule against predicting failing tests stands. The entry records the factory's measured test result (1100 passed, 67 skipped, 5 deselected, 1 warning), the 24 added lines against the budget of 300, and the spec line at :400 that is over 120 characters. It notes two things left open: factory/checks.py (hand-built) lines 586-587 still say 'that the plan names', and FR-176's parenthesis in the spec still uses the old wording. No code, tests, prompts or spec were changed, and docs/backlog.md was not touched.

## Smells

Measured by the factory and reported, never a reason a step went back: tidy them at merge or in a later tidy.

- build (attempt 1), lines_within_length: these added lines are longer than this codebase's 120, counting indentation: specs/001-near-loop-factory/spec.md:400 (1261)

## What the factory measured

- The tests after the build, as the factory ran them (test, attempt 1): passed. The test command's last line: `1100 passed, 67 skipped, 5 deselected, 1 warning in 339.34s (0:05:39)`
- Lines of tests this run added: 24; the codebase's budget for one run: 300, so within it.
- Lines of tests this run removed or rewrote: 1; test files deleted: none. A test cut removes lines: none were cut only if this is 0.
- Smells found: build (attempt 1), lines_within_length: these added lines are longer than this codebase's 120, counting indentation: specs/001-near-loop-factory/spec.md:400 (1261)
- Coverage: not measured on this codebase.

## The tests before and after the build

### Before the build

```text
..............................FFFF                                       [100%]
=================================== FAILURES ===================================
___________ test_the_prompts_share_one_term_for_a_guard[the planner] ___________

prompt = 'dialogue_planner.md'
says = ('new behaviour or a guard on existing behaviour', 'not a prediction', 'Do not predict which tests fail before the build')
gone = ()

    @pytest.mark.fr("FR-176")
    @pytest.mark.parametrize("prompt, says, gone", [
        pytest.param("dialogue_planner.md", PLANNER_SAYS, (), id="the planner"),
        pytest.param("plan.md", PLANNER_SAYS, (), id="the one-shot planner"),
        pytest.param("dialogue_check.md",
                     (f"has not marked it a {GUARD}", "marks new behaviour", "is still blocking",
                      "Do not ask the plan to list which tests fail"),
                     ("unless the plan names it as existing behaviour",), id="the plan check"),
        pytest.param("write_tests.md", (f"the plan marks as a {GUARD}",),
                     ("the plan says pins behaviour already there",), id="the test writer"),
    ])
    def test_the_prompts_share_one_term_for_a_guard(prompt, says, gone):
        told = " ".join((config.PROMPTS_DIR / prompt).read_text().split())
>       assert [phrase for phrase in says if phrase not in told] == [], f"{prompt} does not say it"
E       AssertionError: dialogue_planner.md does not say it
E       assert ['new behavio...a prediction'] == []
E         
E         Left contains 2 more items, first extra item: 'new behaviour or a guard on existing behaviour'
E         Use -v to get more diff

tests/test_narrow_red.py:257: AssertionError
______ test_the_prompts_share_one_term_for_a_guard[the one-shot planner] _______

prompt = 'plan.md'
says = ('new behaviour or a guard on existing behaviour', 'not a prediction', 'Do not predict which tests fail before the build')
gone = ()

    @pytest.mark.fr("FR-176")
    @pytest.mark.parametrize("prompt, says, gone", [
        pytest.param("dialogue_planner.md", PLANNER_SAYS, (), id="the planner"),
        pytest.param("plan.md", PLANNER_SAYS, (), id="the one-shot planner"),
        pytest.param("dialogue_check.md",
                     (f"has not marked it a {GUARD}", "marks new behaviour", "is still blocking",
                      "Do not ask the plan to list which tests fail"),
                     ("unless the plan names it as existing behaviour",), id="the plan check"),
        pytest.param("write_tests.md", (f"the plan marks as a {GUARD}",),
                     ("the plan says pins behaviour already there",), id="the test writer"),
    ])
    def test_the_prompts_share_one_term_for_a_guard(prompt, says, gone):
        told = " ".join((config.PROMPTS_DIR / prompt).read_text().split())
>       assert [phrase for phrase in says if phrase not in told] == [], f"{prompt} does not say it"
E       AssertionError: plan.md does not say it
E       assert ['new behavio...a prediction'] == []
E         
E         Left contains 2 more items, first extra item: 'new behaviour or a guard on existing behaviour'
E         Use -v to get more diff

tests/test_narrow_red.py:257: AssertionError
_________ test_the_prompts_share_one_term_for_a_guard[the plan check] __________

prompt = 'dialogue_check.md'
says = ('has not marked it a guard on existing behaviour', 'marks new behaviour', 'is still blocking', 'Do not ask the plan to list which tests fail')
gone = ('unless the plan names it as existing behaviour',)

    @pytest.mark.fr("FR-176")
    @pytest.mark.parametrize("prompt, says, gone", [
        pytest.param("dialogue_planner.md", PLANNER_SAYS, (), id="the planner"),
        pytest.param("plan.md", PLANNER_SAYS, (), id="the one-shot planner"),
        pytest.param("dialogue_check.md",
                     (f"has not marked it a {GUARD}", "marks new behaviour", "is still blocking",
                      "Do not ask the plan to list which tests fail"),
                     ("unless the plan names it as existing behaviour",), id="the plan check"),
        pytest.param("write_tests.md", (f"the plan marks as a {GUARD}",),
                     ("the plan says pins behaviour already there",), id="the test writer"),
    ])
    def test_the_prompts_share_one_term_for_a_guard(prompt, says, gone):
        told = " ".join((config.PROMPTS_DIR / prompt).read_text().split())
>       assert [phrase for phrase in says if phrase not in told] == [], f"{prompt} does not say it"
E       AssertionError: dialogue_check.md does not say it
E       assert ['has not mar...h tests fail'] == []
E         
E         Left contains 4 more items, first extra item: 'has not marked it a guard on existing behaviour'
E         Use -v to get more diff

tests/test_narrow_red.py:257: AssertionError
_________ test_the_prompts_share_one_term_for_a_guard[the test writer] _________

prompt = 'write_tests.md'
says = ('the plan marks as a guard on existing behaviour',)
gone = ('the plan says pins behaviour already there',)

    @pytest.mark.fr("FR-176")
    @pytest.mark.parametrize("prompt, says, gone", [
        pytest.param("dialogue_planner.md", PLANNER_SAYS, (), id="the planner"),
        pytest.param("plan.md", PLANNER_SAYS, (), id="the one-shot planner"),
        pytest.param("dialogue_check.md",
                     (f"has not marked it a {GUARD}", "marks new behaviour", "is still blocking",
                      "Do not ask the plan to list which tests fail"),
                     ("unless the plan names it as existing behaviour",), id="the plan check"),
        pytest.param("write_tests.md", (f"the plan marks as a {GUARD}",),
                     ("the plan says pins behaviour already there",), id="the test writer"),
    ])
    def test_the_prompts_share_one_term_for_a_guard(prompt, says, gone):
        told = " ".join((config.PROMPTS_DIR / prompt).read_text().split())
>       assert [phrase for phrase in says if phrase not in told] == [], f"{prompt} does not say it"
E       AssertionError: write_tests.md does not say it
E       assert ['the plan ma...ng behaviour'] == []
E         
E         Left contains one more item: 'the plan marks as a guard on existing behaviour'
E         Use -v to get more diff

tests/test_narrow_red.py:257: AssertionError
=========================== short test summary info ============================
FAILED tests/test_narrow_red.py::test_the_prompts_share_one_term_for_a_guard[the planner]
FAILED tests/test_narrow_red.py::test_the_prompts_share_one_term_for_a_guard[the one-shot planner]
FAILED tests/test_narrow_red.py::test_the_prompts_share_one_term_for_a_guard[the plan check]
FAILED tests/test_narrow_red.py::test_the_prompts_share_one_term_for_a_guard[the test writer]
4 failed, 30 passed in 12.08s
```

### After the build

```text
........................................................................ [  6%]
........................................................................ [ 12%]
........................................................................ [ 18%]
........................................................................ [ 24%]
........................................................................ [ 30%]
........................................................................ [ 37%]
........................................................................ [ 43%]
........................................................................ [ 49%]
......................................................................ss [ 55%]
ss....................................ssssssssssssssssssssssssssssssssss [ 61%]
sssss..........ssssssssssssssssssssssss................................. [ 67%]
........................................................................ [ 74%]
........................................................................ [ 80%]
........................................................................ [ 86%]
........................................................................ [ 92%]
........................................................................ [ 98%]
...............                                                          [100%]
=============================== warnings summary ===============================
tests/test_own_code.py::test_the_factorys_own_code_is_measured_and_reported_never_failed
  /home/twillis/.tomfactory/workspaces/258/tests/test_own_code.py:37: UserWarning: The factory's own code, reported, not judged: 6347 non-blank lines; 11 of its 559 functions have a cognitive complexity over 15, the highest: factory/workflows.py:overridden (42), factory/engine.py:next_step (36), factory/operations.py:stages (32), factory/cli.py:print_run (28), factory/dialogue.py:transcript (22), factory/run_record.py:render (21), factory/agent.py:run_agent (18), factory/checks.py:envelope_valid (18), factory/run_record.py:step_message (18), factory/dialogue.py:close_round (17)
    warnings.warn(f"The factory's own code, reported, not judged: {non_blank_lines()} non-blank lines; "

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
1100 passed, 67 skipped, 5 deselected, 1 warning in 339.34s (0:05:39)
```

## Time and cost

| Step | Attempt | Model | Outcome | Minutes | Cost |
|------|---------|-------|---------|---------|------|
| dialogue_analyst | 1 | standard | passed | 0.2 | $0.16 |
| dialogue_planner | 1 | standard | passed | 1.5 | $0.51 |
| dialogue_architect | 1 | standard | passed | 0.5 | $0.23 |
| dialogue_check | 1 | standard | passed | 1.1 | $0.48 |
| baseline | 1 | - | passed | 5.7 | $0.00 |
| write_tests | 1 | standard | passed | 0.5 | $0.23 |
| red | 1 | - | passed | 0.2 | $0.00 |
| build | 1 | standard | passed | 0.7 | $0.43 |
| test | 1 | - | passed | 5.7 | $0.00 |
| propose_breaks | 1 | standard | passed | 0.3 | $0.16 |
| try_breaks | 1 | - | passed | 0.9 | $0.00 |
| check_survivors | 1 | - | passed | 0.0 | $0.00 |
| architecture_review | 1 | standard | passed | 0.6 | $0.33 |
| document | 1 | light | passed | 0.3 | $0.01 |
| converge | 1 | standard | passed | 0.6 | $0.28 |
| retro | 1 | light | passed | 0.9 | $0.01 |
| finish | 1 | - | passed | 0.0 | $0.00 |

Total: 19.5 minutes of steps, $2.83.
Waiting for the operator, and between steps: 23.2 minutes.
The dialogue's speakers: $1.38 in all, the sum of their rows above.

## Commits on the run's branch

- `edc7612 Plan: a test is marked new behaviour or a guard on existing behaviour`
- `580604b Tests: One parametrised FR-176 test over the four prompts, in…`
- `0df0abb Build: The planner prompts (dialogue_planner.md, plan.md) now require…`
- `8c95105 Backlog: Sound wording change: one shared term across planner, plan…`
- `537af4b Docs: Added a 'Changed' entry to CHANGELOG.md (FR-176) saying the…`
- `a7924ca Retro: Every step passed first time for $2.82 and 18.6 recorded…`
