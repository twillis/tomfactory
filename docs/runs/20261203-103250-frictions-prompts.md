# Run 182

*A change run, started 2026-12-03 10:32 UTC.*

## The request

The frictions in what agents are told: the items of `specs/001-near-loop-factory/changes/2026-12-02-frictions-from-runs-151-to-168.md` that live in prompts and personas, each built as its item proposes, test first where a test can hold it (a prompt's words, as the existing prompt tests do). The items: 1 and 12 (a blocking point or a planning note that names its fix is taken in the next round or declined with a reason the plan check can read; a point raised twice unanswered goes to the operator after two rounds, not three); 3 (converge lists every declined note the build applied anyway); 7 (the documenter is told the paths it may write); 10 (the dialogue knows approval restarts an unbuilt run from main's head, FR-125, so no plan asks the operator to merge main into a run's branch); 11 (the plan check marks each claim about a library's behaviour verified, and how, or unverified); 13 (the test writer derives one test per behaviour the plan's docs section states); 14 (the build is told the codebase's `readability_limit` and `line_length`); 15 (the architect appends closed entries to `backlog-done.md` and leaves the rest of the backlog alone); 16 (the retro trusts the factory's measured figures over its own reading of the record). Where an item needs a hand-built file changed (tomfactory's `.factory.toml` names them in `hand_built`: `factory/checks.py`, `factory/workflow.py`, `factory/tables.py`, `factory/sandbox.py`, `factory/own_files.py`, `factory/known_good.py`, `.factory.toml`), the plan names exactly what and leaves it to the operator; it does not work around it. If a new requirement is needed it follows the highest FR in `specs/001-near-loop-factory/spec.md` at the run's start (FR-171 when this was written). Not in this run: items 2, 4, 5, 6, 8 and 9 (commands and the driver, the next run); the archetype checks; Gherkin scenarios.

## The dialogue

### Round 1

The analyst:

- nothing to raise

The planner (aligned: yes; how much dialogue this needs: None: the ask lists each item with what it proposes, and the codebase settles the rest; I state two assumptions, which you can overrule when you agree.):

- nothing to raise

The architect:

- A note for the planner: In factory/driver.py `_limits`, name the complexity limit only where both `readability_command` and `readability_report` are set, the same condition as factory/checks.py:543, so the build is never told of a limit nothing measures; give test 2's first case `readability_report` as well.
- A note for the planner: In test 1, drop `{{docs_paths}}` from the prompts/document.md row and `{{limits}}` from the prompts/build.md row: both are already in those prompts (document.md:29, build.md:26), so they test nothing this run adds; say in the plan that item 7 is already half there.
- A note for the planner: In prompts/document.md, put the new 'Write nothing anywhere else' sentence after the paragraph that excepts the backlog files, not between that paragraph and the `{{docs_paths}}` line, so the prompt never reads 'nowhere else' before it reads 'except these'.
- A note for the planner: In prompts/converge.md, name the two sections the approved plan holds them under, 'Declined by the planner, with its reason' and 'Notes raised on this plan, not taken into it' (factory/dialogue.py:110,112), so converge looks in one known place.

The plan check:

- Blocking: Section 2, test 1 reads its files 'from `config.ROOT`, which is the factory's root', but `factory/config.py` defines no `ROOT` (only `PERSONAS_DIR` and `PROMPTS_DIR`, lines 14-15), so a test written that way raises AttributeError and can never pass. Fix: drop `config.ROOT` and read each file from `config.PROMPTS_DIR` (the prompts and `fragments/dialogue.md`) or `config.PERSONAS_DIR` (`planner.md`). All ten files in the table live under one of the two.
- A note for the planner: `prompts/tidy_code.md:19` still says 'The budget is the test writer's; the longest line is yours too.' The new limits text tells a code tidy to keep within the complexity limit, so the same replacement as in `build.md` would keep the two prompts consistent.
- A note for the planner: Test 3's rows `(2, 2)` and `(1, 1)` already pass before the build; only `(None, 2)` fails first (with the limit at 3 a third round starts and the script has run out), so the plan should name the other two as guarding existing behaviour.
- A note for the planner: `min(attempt_limit, 2)` counts any blocking points in consecutive rounds, not only the same point left unanswered twice as item 1 words it. That is the existing shape of the count, but assumption (a) could say so.
- A note for the planner: After the build, the name of `tests/test_tuning.py::test_points_still_blocking_after_the_attempt_limit_are_put_to_the_asker_as_before` no longer describes the rule; this supports the section 5 backlog note to keep only one of the two tests.

### Round 2

The analyst:

- nothing to raise

The planner (aligned: yes; how much dialogue this needs: None beyond this round: the ask lists each item with what it proposes, the codebase settles the rest, and every point from round 1 is taken.):

- nothing to raise

The architect:

- A note for the planner: In personas/planner.md priority 9, drop 'A point left unanswered is raised again, and after two rounds it goes to the operator': the round count already lives in prompts/dialogue_planner.md and dialogue.STUCK_AFTER, and the persona's 'two rounds' is already wrong for a run with an attempt limit of 1, so keep only the tested 'taken in the next round, or declined with a reason the plan check can read'.

The plan check:

- A note for the planner: README.md:708-712 will be out of date after the build: it says 'documentation is not' measured and that the writers are told the limit 'with the test budget', while the new `limits` text names the unmeasured paths (so documentation outside `docs_paths`, such as `specs/`, is measured) and adds the complexity limit; the builder owns README.md, so reword those lines in this run beside the stuck sentence.
- A note for the planner: FR-101 (`specs/001-near-loop-factory/spec.md:282`) still ends 'documentation is not measured', which is the same untrue claim the plan corrects in `_limits`; the FR-153 amendment could be matched by a one-line FR-101 amendment saying the lines under `docs_paths` are what is not measured.
- A note for the planner: The docstring of `lines_within_length` (`factory/checks.py:230-231`) still says 'Documentation is not measured'; `checks.py` is hand-built, so name it under 'Left for the operator at merge' rather than leaving that section as 'Nothing'.
- A note for the planner: The replaced test was marked FR-120 and the new one only FR-172; marking it with both FR-120 and FR-172 would keep the amended FR-120 rule visibly covered where it is tested.

The planner proposed plan version 1; it was agreed, and approved.

## The approved plan (version 1)

# What agents are told: frictions 1, 3, 7 and 10 to 16 (FR-172)

From `specs/001-near-loop-factory/changes/2026-12-02-frictions-from-runs-151-to-168.md`. Items 2, 4, 5, 6, 8 and 9 are not in this run.

## Before approval: nothing for the operator

No hand-built file changes. Every item can be done with prompt text, `factory/driver.py` or `factory/dialogue.py`:

- `factory/tables.py` already gives each step the input it needs:
  - the documenter gets `docs_paths`;
  - converge gets `plan`, and the plan carries the planner's declined points and the notes not taken (`dialogue.proposal`, under the headings 'Declined by the planner, with its reason' and 'Notes raised on this plan, not taken into it', `factory/dialogue.py:110,112`);
  - the build and the code tidy get `limits`;
  - the retro gets `run_facts` and `measured`;
  - the architect gets both backlog files.
- `workflow.round_outcome` already takes the round count as a parameter (`limit`). Its rule does not change, only the number passed to it.
- The plan check's envelope stays `blocking` and `notes` (it is set in `tables.py`, which is hand-built). Item 11 is therefore built with `notes`.
- Item 7 is already half there: `prompts/document.md:29` already gives the documenter `{{docs_paths}}`. This run adds only the sentence saying it writes nothing elsewhere.

Assumptions, stated:
- (a) Item 1's "two rounds" applies only where the run's attempt limit is not already lower: `min(attempt_limit, 2)`. A run made with an attempt limit of 1 keeps going to the operator after one round. The count keeps its existing shape: it counts rounds in a row that end with any blocking points, not the same point raised twice. The planner is told to answer every point (item 12), so a point still blocking in the next round is in practice the same one unanswered.
- (b) Item 11's marks go in `notes`. A note that only marks a claim verified needs no line from the planner.

Rulings this plan follows:
- FR-125: approval restarts an unbuilt run from main's head. Item 10 says this to every speaker.
- FR-144: the architect alone owns the backlog. Item 15 narrows how it closes entries; the documenter is still kept off both backlog files.
- FR-148 / FR-153: the limits go through one input, `limits`, and stay smells, never checks. Item 14 extends that input. It names the complexity limit only where the `readable` check measures it (`factory/checks.py:543`: both `readability_command` and `readability_report` set).
- The operator, 2026-11-26, "a given sprint should plan on the things it depends on working" (recorded in `prompts/fragments/dialogue.md`). Nothing outside these prompts, `_limits` and the stuck count is touched.

## 1. Steps and who writes what

| Step | Writes |
|---|---|
| test writer | `tests/test_what_agents_are_told.py` (new); `tests/test_dialogue.py` (one test made parametrised) |
| builder | the prompts and the persona in section 3; `factory/driver.py` (`_limits`); `factory/dialogue.py` (one constant); `specs/001-near-loop-factory/spec.md` (FR-172, two amendment notes); `specs/001-near-loop-factory/contracts/workflow.md` (the `limits` row); `README.md` (the stuck sentence); the change record's first line |
| documenter | `CHANGELOG.md` |
| architect | `docs/backlog.md` (the two notes in section 5) |

## 2. Tests first

Every test is marked `@pytest.mark.fr("FR-172")`. FR-172 is new, so the marker names a requirement the build adds. A test names what it covers, so no test is spent on FR-120 or FR-153 separately.

### `tests/test_what_agents_are_told.py` (new)

**Test 1: one parametrised test, `test_each_agent_is_told_what_its_friction_taught`, over `(path, phrases)`.**

Each `path` is a `pathlib.Path` built from `config.PROMPTS_DIR` (the prompts and `fragments/dialogue.md`) or `config.PERSONAS_DIR` (`planner.md`), the two directories `factory/config.py:14-15` defines. Its whitespace is collapsed with `" ".join(text.split())`, as `tests/test_tuning.py` does. Every phrase must be in the collapsed text.

| Item | Path | Phrases (exact) |
|---|---|---|
| 1, 12 | `PROMPTS_DIR / "dialogue_planner.md"` | `A blocking point that names its fix is taken in this round, or declined`; `Every blocking point and every note from the last round is taken or declined in one line`; `still raised two rounds in a row goes to the operator` |
| 1 | `PERSONAS_DIR / "planner.md"` | `taken in the next round, or declined with a reason the plan check can read` |
| 3 | `PROMPTS_DIR / "converge.md"` | `that the build applied anyway`; `Declined by the planner, with its reason`; `Notes raised on this plan, not taken into it` |
| 7 | `PROMPTS_DIR / "document.md"` | `not at the codebase's root` |
| 10 | `PROMPTS_DIR / "fragments" / "dialogue.md"` | `restarts a run that has built nothing from the head of main (FR-125)`; `never asks the operator to merge main into the run's branch` |
| 11 | `PROMPTS_DIR / "dialogue_check.md"` | `mark it in `notes` as verified, saying how`; `or as unverified` |
| 13 | `PROMPTS_DIR / "write_tests.md"` | `the documentation will state gets one test of its own` |
| 14 | `PROMPTS_DIR / "build.md"` | `the complexity limit` |
| 14 | `PROMPTS_DIR / "tidy_code.md"` | `the complexity limit` |
| 15 | `PROMPTS_DIR / "architecture_review.md"` | `append it to the end of `{{backlog_done_file}}``; `Never rewrite either file whole` |
| 16 | `PROMPTS_DIR / "retro.md"` | `the figures stand` |

**Test 2: parametrised `test_the_limits_name_the_complexity_limit_and_what_the_longest_line_does_not_measure`, over `(settings, present, absent)`.**

It calls the `limits` input the way `tests/test_narrow_red.py`'s `limits` helper does: `driver.INPUTS["limits"](driver.Sources(None, None, None, config.TargetConfig(**settings), config.PROMPTS_DIR))`. It is written out in this file, not imported from another test file. The cases:

- Measured: `{"readability_command": "complexipy factory", "readability_report": "complexity.json", "readability_limit": 17}`:
  - present: `Cognitive complexity: 17 at most`;
  - absent: `measures no cognitive complexity`.
- A command but no report, which the `readable` check does not measure: `{"readability_command": "complexipy factory", "readability_report": "", "readability_limit": 17}`:
  - present: `this codebase measures no cognitive complexity`;
  - absent: `17`.
- `{"line_length": 120}` (`docs_paths` at its default, `("docs/", "CHANGELOG.md")`):
  - present: `120 characters` and `lines under docs/, CHANGELOG.md are not measured`;
  - absent: `documentation is not measured`.

### `tests/test_dialogue.py`

**Test 3.** Replace `test_points_still_raised_after_the_attempt_limit_of_rounds_are_put_to_the_asker` with one parametrised test, `test_points_still_raised_two_rounds_in_a_row_are_put_to_the_asker`, marked FR-172.

It runs over `(attempts, rounds)`:
- `(None, 2)`: the default attempt limit, 3. This is the new rule: two rounds, not three.
- `(2, 2)` and `(1, 1)`: an attempt limit at or under two still decides. These carry the old test's behaviour over: `(2, 2)` is its case, kept as a row, not lost, and `(1, 1)` is the edge case of assumption (a).

The script is the existing `stubborn` round × `rounds`: `[speaks(), planner_says(), speaks(blocking=[point]), speaks(blocking=())]`. `start(sprint, script, **({"attempts": attempts} if attempts else {}))`.

Assertions:
- `names(home, run) == SPEAKERS * rounds`;
- exactly one question is waiting, `asked_by == "factory"`, holding `point`.

**Refusals.** The change adds none. The one new outcome, a dialogue going to the operator, is test 3, including its edge case (an attempt limit of 1).

## 3. The build

Word the new text so each phrase in test 1 appears exactly. Keep added prompt lines within 120 characters, as the prompts already are.

- **`prompts/dialogue_planner.md`, under "What to do"**, replace the sentence "Address every point the architect and the plan check raised in the last round." with:

  > Every blocking point and every note from the last round is taken or declined in one line: one you take shows in the plan; one you decline is a line in `declined`, with its reason from the codebase, the ask or an answer, which the plan check can read. A blocking point that names its fix is taken in this round, or declined: never left for a later round. A blocking point still raised two rounds in a row goes to the operator. A note that only marks a library claim verified needs no line.

  Leave the rest of that paragraph as it is.
- **`personas/planner.md`**, add priority 9:

  > 9. A blocking point from the architect or the plan check that names its fix is taken in the next round, or declined with a reason the plan check can read. A point left unanswered is raised again, and after two rounds it goes to the operator.
- **`prompts/fragments/dialogue.md`**, add one bullet after the backlog bullet:

  > - Approval restarts a run that has built nothing from the head of main (FR-125): what is committed to main before approval is in the build. So a plan never asks the operator to merge main into the run's branch: that is work on the branch, and approval then refuses.
- **`prompts/dialogue_check.md`, under "What to look for"**, replace the bullet "A claim about how a tool or the database behaves that is likely to be wrong. Say why." with:

  > - Each claim the plan makes about how a library, a tool or the database behaves: mark it in `notes` as verified, saying how (its source read in the environment, a measurement answered in the dialogue, a test in the codebase), or as unverified. One likely to be wrong is blocking: say why. One unverified that a test or a step rests on: ask for it in `measure`. Mark each claim once, in the round it first appears.
- **`prompts/converge.md`**: in the bullet "**An implementation detail**", add:

  > Among these, list every note the plan holds under 'Declined by the planner, with its reason' or 'Notes raised on this plan, not taken into it' that the build applied anyway, naming the note.
- **`prompts/document.md`, under "Where documentation goes"**: after the paragraph that excepts the backlog files (the one ending "the factory undoes a change to them and stops the run."), not between it and the `{{docs_paths}}` line, add:

  > Outside those paths, write nothing: not at the codebase's root, not a scratch or summary file. A file outside them is undone and stops the run; your `summary` is the place for what you would put in one.
- **`prompts/write_tests.md`, under "What to produce"**, add:

  > Every behaviour the plan says the documentation will state gets one test of its own: a documented claim with no test is a claim nobody checked.
- **`prompts/build.md` and `prompts/tidy_code.md`, under "Limits to write within"**: in both, replace "The budget is the test writer's; the longest line is yours too." (`build.md:28`, `tidy_code.md:19`) with:

  > The budget is the test writer's; the longest line and the complexity limit are yours: keep each function you add or change within it, splitting it into named steps where it is not.
- **`prompts/architecture_review.md`**, replace "is moved whole to `{{backlog_done_file}}`, with the run that answered it (this run is `{{run_name}}`);" with:

  > is closed: delete its line from `{{backlog_file}}` and append it to the end of `{{backlog_done_file}}`, with the run that answered it (this run is `{{run_name}}`). Leave every other line of both files as it is: do not reorder, reword or reformat them. Never rewrite either file whole;

  Keep the rest of the sentence, and the phrase "names as answered" (tested by `tests/test_who_answered.py`).
- **`prompts/retro.md`, under "What the factory measured"**, after "These figures come from the factory's own records, not from any agent.", add:

  > Where these figures and your own reading of the record (the diff, an agent's words, a finding) disagree, the figures stand: report the figure, and the disagreement as a point under **What did not**.
- **`factory/driver.py`, `_limits`** (line 466):
  - Name the unmeasured paths in the longest-line text, from `src.settings.docs_paths`, joined with ", ", as a named local `unmeasured`. Replace "(documentation is not measured)" with `(lines under {unmeasured} are not measured)`. `checks.lines_within_length` measures every changed file outside `docs_paths`, `specs/` included; it is not changed.
  - Add a third bullet, `- Cognitive complexity: {complexity}.`, after the tests bullet. `complexity` is a named local:
    - where `settings.readability_command` and `settings.readability_report` are both set (the condition of `factory/checks.py:543`, held in a named local such as `measured`): `f"{settings.readability_limit} at most for each function the build or a code tidy adds or changes"`;
    - otherwise: `"this codebase measures no cognitive complexity"`.
  - Docstring: `(FR-153, FR-172)`.
  - The closing sentence about smells is unchanged.
- **`factory/dialogue.py`**:
  - Add `STUCK_AFTER = 2` beside `SIMILAR`, commented `# rounds in a row of blocking points before the asker is shown them (FR-172)`.
  - In `close_round`, pass `min(run.attempt_limit, STUCK_AFTER)` to `workflow.round_outcome` in place of `run.attempt_limit`.
- **`specs/001-near-loop-factory/spec.md`**:
  - After FR-171, add FR-172. Its first line opens `- **FR-172**:`; wrap continuation lines at 120, indented two spaces, so the line-length smell is not raised again (the convention test in `tests/conftest.py` reads only the first line). The text:

    > What agents are told, from the change record `specs/001-near-loop-factory/changes/2026-12-02-frictions-from-runs-151-to-168.md`, items 1, 3, 7 and 10 to 16:
    > - The dialogue's planner MUST be told that a blocking point naming its fix is taken in the next round or declined with a reason the plan check can read, and that every point and note is taken or declined in one line.
    > - Where blocking points are still raised two rounds in a row, or as many as the run's attempt limit if fewer, they MUST be put to the asker.
    > - Every dialogue speaker MUST be told that approval restarts a run that has built nothing from main's head (FR-125), so no plan asks for main to be merged into a run's branch.
    > - The dialogue's plan check MUST be told to mark each claim the plan makes about how a library, a tool or the database behaves as verified, saying how, or as unverified.
    > - The test writer MUST be told to write one test for each behaviour the plan says the documentation will state.
    > - `limits` MUST also name the codebase's `readability_limit` where its readability is measured (a `readability_command` and a `readability_report` both named), and the paths the longest line does not measure; the build and a code tidy MUST be told the complexity limit is theirs.
    > - The documenter MUST be told that it writes nothing outside the paths it may write, the codebase's root included.
    > - Converge MUST be told to list among its details every note the plan declined or did not take that the build applied anyway.
    > - The architect MUST be told to close an entry by appending it to the closed entries and to leave every other line of both files as it is.
    > - The retro MUST be told that where the factory's figures and its own reading disagree, the figures stand.
    >
    > *(Added 2026-12-03, from the change record: bttr_erp's runs 151 to 163, bttr_realestate's runs 164 to 168, and runs 178 to 181 and their retros.)*
  - Add after FR-120: `*(Amended 2026-12-03 by FR-172: after two rounds in a row, or the run's attempt limit if fewer.)*`
  - Add after FR-153: `*(Amended 2026-12-03 by FR-172: and `readability_limit`, where readability is measured, and the paths the longest line does not measure.)*`
- **`specs/001-near-loop-factory/contracts/workflow.md`**, the `limits` row: name `readability_limit` (where measured) beside `line_length` and `test_budget_lines`, and FR-172.
- **`README.md`**, the sentence "After as many rounds in a row as the run's attempt limit, the blocking points are put to you as a question.": change it to "After two rounds in a row (or the run's attempt limit, if lower), the blocking points are put to you as a question."
- **The change record**, first line: `(proposed 2026-12-02; items 1, 3, 7 and 10 to 16 built as FR-172, 2026-12-03; the rest not built)`.

### Where it differs from what it carries over

- **The stuck count** used to equal the run's attempt limit. It is now two, or the limit if lower, because item 1 asks for two rounds.
- **The limits text** said documentation is not measured. That was untrue for documents outside `docs_paths`, such as `spec.md`. It now names the unmeasured paths, as `checks.lines_within_length` already decides them.
- **The code tidy's limits sentence** follows the build's, so the two writers of code are told the same limits.
- **The architect's closing** was "moved whole". It is now a delete-and-append that leaves every other line alone, because run 181 rewrote the file.

## 4. Documenter

One `CHANGELOG.md` entry naming FR-172 and the ten items. It states figures only from what the factory measured.

## 5. Architect

No backlog entry is answered by this run: `docs/backlog.md` has none on these frictions.

Add two notes for a later tidy:
- `tests/test_tuning.py`'s `test_points_still_blocking_after_the_attempt_limit_are_put_to_the_asker_as_before` repeats the stuck test in `tests/test_dialogue.py` (it runs with an attempt limit of 2, so it still holds), and after this run its name no longer describes the rule; keep one.
- `lines_within_length` measures `specs/` (its FR lines run long by convention). Whether `specs/` should be unmeasured is for the operator, through `.factory.toml` (hand-built).

## Left for the operator at merge

Nothing outside the steps' paths goes out of date: `README.md` and the specification are the builder's.

## Similar runs, from the factory's records

- Run 181 (accepted, 2026-12-03): 33 minutes of steps, $9.99

## The estimate

Four steps (tests, build, docs, architect), a small change: about ten prompt edits of a sentence or two, two short code edits (`_limits`, one constant) and three short tests; about 30 to 40 minutes of steps and $8 to $12, near run 181's 33 minutes and $9.99.

Beside it, from the factory's own records, the last 5 runs of this kind on this codebase that were accepted:

- Run 181 (accepted, 2026-12-03): 33 minutes of steps, $9.99

## Notes raised on this plan, not taken into it

Notes never hold the dialogue open; the plan above is what is built. Reply with any you want taken.

- the architect: In personas/planner.md priority 9, drop 'A point left unanswered is raised again, and after two rounds it goes to the operator': the round count already lives in prompts/dialogue_planner.md and dialogue.STUCK_AFTER, and the persona's 'two rounds' is already wrong for a run with an attempt limit of 1, so keep only the tested 'taken in the next round, or declined with a reason the plan check can read'.
- the plan check: README.md:708-712 will be out of date after the build: it says 'documentation is not' measured and that the writers are told the limit 'with the test budget', while the new `limits` text names the unmeasured paths (so documentation outside `docs_paths`, such as `specs/`, is measured) and adds the complexity limit; the builder owns README.md, so reword those lines in this run beside the stuck sentence.
- the plan check: FR-101 (`specs/001-near-loop-factory/spec.md:282`) still ends 'documentation is not measured', which is the same untrue claim the plan corrects in `_limits`; the FR-153 amendment could be matched by a one-line FR-101 amendment saying the lines under `docs_paths` are what is not measured.
- the plan check: The docstring of `lines_within_length` (`factory/checks.py:230-231`) still says 'Documentation is not measured'; `checks.py` is hand-built, so name it under 'Left for the operator at merge' rather than leaving that section as 'Nothing'.
- the plan check: The replaced test was marked FR-120 and the new one only FR-172; marking it with both FR-120 and FR-172 would keep the amended FR-120 rule visibly covered where it is tested.

## How it follows the ideals

- Well-defined layers: limits stay one input built in `driver._limits`, the stuck count is one named constant passed to the unchanged `workflow.round_outcome`, and the complexity condition repeats the `readable` check's own so the two layers agree.
- Readable code: `_limits` gains named locals (`unmeasured`, `measured`, `complexity`) rather than a compressed expression, and `STUCK_AFTER` is named with a comment.
- Language paradigms: plain Python f-strings and `min`, as the surrounding code already writes them.
- Parametrised tests: the prompt phrases are one test with a table, the limits are one test with three cases, and the stuck rule is one test with three rows replacing a single-case test.
- Constitution S8: FR-172's tests are written first and name FR-172; S9: the smallest change, reusing the existing inputs and `round_outcome`, with no test repeated.
