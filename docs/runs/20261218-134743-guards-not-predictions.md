# Run 258

*A change run, started 2026-12-18 13:47 UTC.*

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
