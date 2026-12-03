# Run 183: accepted

*A change run, started 2026-12-03 10:32 UTC, took 64m 45s, an estimated $9.52 of agent time.*

## The request

The frictions in the factory's commands and its driver: the items of `specs/001-near-loop-factory/changes/2026-12-02-frictions-from-runs-151-to-168.md` that live there, each built as its item proposes, test first. The items: 4 (`factory watch` with no run follows the run that holds the line, not the newest, so it never waits forever on a queued one; three such watchers sat up to three hours on 2026-12-01); 5 (`factory answer` takes an answer holding `--` once it follows a `--` separator, as `factory answer --by orchestrator -- 176 "<text>"` does today, shown in the README; and `answer --file` takes one waiting question's answer as plain text, not only a batch); 6 (an ended run's status is its outcome: run 166 showed "a question for you" after `factory abandon`); 8 (a document the factory embeds in a prompt, such as the approved plan, has its headings pushed below the embedding section's level, so the prompt's outline holds it: run 170's step 3089 showed "The approved plan" as 22 bytes in the viewer); 9 (`factory resume` of a run that has built nothing restarts it from main's head, as approval does (FR-125): run 180 resumed at its baseline on the old checkout after main gained the fix it needed). Where an item needs a hand-built file changed (tomfactory's `.factory.toml` names them in `hand_built`: `factory/checks.py`, `factory/workflow.py`, `factory/tables.py`, `factory/sandbox.py`, `factory/own_files.py`, `factory/known_good.py`, `.factory.toml`), the plan names exactly what and leaves it to the operator; it does not work around it. A new requirement follows the highest FR in `specs/001-near-loop-factory/spec.md` at the run's start. Not in this run: item 2 (in `tables.py`, the operator's); the prompt frictions (the run before this one); the archetype checks; Gherkin scenarios.

## The dialogue

### Round 1

The analyst:

- nothing to raise

The planner (aligned: yes; how much dialogue this needs: None: each of the five items states what to build, and the one design choice open (what resume does after the codebase moved) is settled by FR-125, which the ask names.):

- nothing to raise

The architect:

- Blocking: Item 9 in factory/operations.py: _built uses Workspace.files_changed_since_base(), which is `git diff --name-only <base>` (factory/workspace.py:223) and does not see untracked files, while resume keeps a stopped code step's uncommitted work (operations.py:441), so a run stopped at red or test whose build only added new files counts as built nothing, and move_to's `reset --hard` and `clean -fdq` would delete it; count untracked files in the built check (one home in workspace.py) and add that case to the 'should not restart' test.
- Blocking: Item 5 in the FR-173 text: the plan expects item 5's tests to pass before anything is built, which S8 forbids for a requirement and which red does not catch because another test fails; word item 5 in FR-173 as existing behaviour that this run documents in the README and pins with tests, not as a new MUST, and keep the fallback to change cli.answer if they do fail.
- A note for the planner: Item 8: put section_level, nested and the fence scan in a small module of their own (e.g. factory/outline.py), not in driver.py, so the run_record.render backlog tidy can reuse them without importing the driver.
- A note for the planner: Item 8: close a fence only on the marker that opened it (``` or ~~~), so a ~~~ line inside a ``` block does not flip the fence and rewrite the headings after it.
- A note for the planner: Item 9 in resume: driver.table_of reads the run's base_commit, so work out steps again from the re-read run after a restart, before is_planning decides the state; the event records.reopen writes will also say 'resumed at baseline' when the run starts at recheck_plan.
- A note for the planner: Item 9: update the docstring of records.restart_from, which calls approval 'the one way' a run's base changes, to name resume (FR-173).
- A note for the planner: Item 9: in _moved_since_approval, name the dialogue step something like dialogue_step, not waiting, which is already a function in operations.py.
- A note for the planner: Item 5: whether -- works rests on how argparse in Python 3.13 handles a separator inside a subcommand, which has changed between versions; keep the test at cli.main level as the one guard against an interpreter upgrade, and say so in its docstring.

The plan check:

- Blocking: Item 8, `driver.fill`: four placeholders sit inside a fenced block in the prompt itself: `{{diff}}` in a ```diff block (architecture_review.md:17-19, converge.md:17-19, document.md:15-17, review.md:20-22), `{{test_output}}` and `{{red_output}}` in ```text blocks (converge.md:23-25 and 82-84, review.md:26-28, architecture_review.md:63-65), and `{{shape}}` in a ```json block (fragments/reply.md:6-8). As planned, `section_level(prompt_text[:match.start()])` skips the fence but still returns the heading above it. `nested` would then rewrite any line in that output that starts with `# ` (a target's test runner can print such lines; TAP diagnostics do). Those lines end up inside fenced code in the filled prompt, so this contradicts FR-173's own rule that lines inside fenced code are not headings, and it alters the test output the builder and reviewer read. Fix: in `replace`, use `_outside_fences` on the prompt text before the match; if the placeholder is inside a fence, embed the document unchanged (still `(none)` when empty). Add a case to `test_an_embedded_documents_headings_sit_below_its_section`: the prompt `# T\n\n## Output\n\n```text\n{{plan}}\n```` with the document `# not a heading` keeps `# not a heading`. Say in the FR-173 bullet that a placeholder inside fenced code is left as it is.
- A note for the planner: Verified, item 5: by reading `factory/cli.py:204-218` and `factory/operations.py:475-485`, both behaviours already work. The ask itself says `answer --by orchestrator -- 176 "<text>"` works today, and argparse treats everything after `--` as positional (taken as verified from the ask, not measured). So `test_an_answer_holding_dashes_is_taken_after_a_separator` and `test_answer_file_takes_one_waiting_questions_answer_as_plain_text` cannot fail first. Name them in the Tests section as pinning existing behaviour (S8). The red step still goes red because the other FR-173 tests fail (`tests_fail_first` needs only some test to fail).
- A note for the planner: Item 4: before the build, `cli.main(["watch"])` follows the queued run and loops on `time.sleep(1)` without end, so red only fails it by timeout. Have the test patch `factory.cli.time.sleep` to raise after a few calls, so it fails quickly before the build and cannot hang a later suite.
- A note for the planner: Item 9: the parametrised `test_resume_carries_on_where_it_stopped_when_it_should_not_restart` cases (something built, main not moved, stopped before approval) pass before the build. Name them as guards of existing behaviour. Only the restart test and the 'another table' refusal fail first.
- A note for the planner: Item 9: `_restart_if_moved(store, run, {run.current_step, waiting.on_moved})` checks the step the run stopped at. After the restart, though, the run goes `recheck_plan` → `baseline` (`tables.py:186`), so `baseline` (recheck_plan's `on_pass`) is the step that must exist. The two are the same in the planned test (stopped at `baseline`), so this is a note.
- A note for the planner: README.md:304 says 'Every command that takes a run works on the most recent run unless you give its number'. After item 4 this is false for `watch`; add the exception there, as well as changing the comment on line 292.
- A note for the planner: The `resume` docstring (`operations.py:426`, 'from the step it stopped at') and its CLI help (`cli.py:64`) stop being true for an approved, unbuilt run once main has moved. Reword both, and any README line on resume that says the same.
- A note for the planner: Item 8: `HEADING` does not match a heading indented by one to three spaces, which Markdown still treats as a heading. A fence opened with ``` is also closed by ~~~ under the planned toggle. Both are rare in the documents embedded; mention them in the docstring or leave them.
- A note for the planner: Item 4: `watched()` opens the store with `_open()`, which reconciles and starts the next queued run. That matches `get_run`, so `watch` keeps its current side effects.

### Round 2

The analyst:

- nothing to raise

The planner (aligned: yes; how much dialogue this needs: None: each of the five items says what to build, and the one open design choice (what resume does after the codebase moved) is settled by FR-125, which the ask names; this round only takes the architect's and plan check's points.):

- Declined, with its reason: Plan check note (item 9: check `baseline`, recheck_plan's on_pass, rather than the step the run stopped at): partly taken. `needed` still holds the step the run stopped at, because that is where it carries on if the re-check passes and the plan stays. The note itself says the two are the same in the planned case.
- Declined, with its reason: Plan check note (indented headings): left, and named in outline.py's docstring as not handled, because none of the documents the factory embeds uses them.

The architect:

- nothing to raise

The plan check:

- A note for the planner: Verified by reading factory/workspace.py:131-150 and 55-60: .factory-main/ and .factory-built-on/ each carry a .gitignore of '*', so dirty() (git status --untracked-files=all) does not list them and `clean -fdq` leaves them, so counting untracked files in _built does not make approval or resume see the standing-document mirrors as built.
- A note for the planner: Verified by reading factory/run_record.py:140-145: approval's record file is committed and is subtracted by _built; after move_to it is written again on the new head, as approve does now.
- A note for the planner: Verified by reading factory/operations.py:115-129: launch writes current_step, so the CLI's 'Run N resumed at {run.current_step}' (factory/cli.py:233) will name recheck_plan after a restart with no change.
- A note for the planner: Verified by reading factory/driver.py:694-701: PLACEHOLDER.sub matches against the original template, so `before = prompt_text[:match.start()]` is template text and an earlier-filled document cannot confuse the fence scan.
- A note for the planner: Verified by reading factory/driver.py:256-290: the shared prompt sections (rules, speckit, dialogue, asking, reply) are appended as parts, not embedded through a placeholder, so their own ## headings are not nested; only their inner placeholders (e.g. {{constitution}} under '### 1.') are.
- A note for the planner: Item 9, the 'new untracked file at a code step' case: a run that really reaches `test` has already committed its tests, so _built would be non-empty from committed files and the case would pass even if untracked files were not counted; have the test stop the run at `baseline` (nothing committed but the record) and write the untracked file itself, so only the untracked rule keeps it.
- A note for the planner: Item 9, the 'another table' refusal: no existing test covers this refusal at approval; operations.resolved_table refuses a malformed .factory.toml with a different message, so the test's .factory.toml must be valid, e.g. a cycle other than 'sprint' (tables.table_for), which gives a change run the plain table without recheck_plan.
- A note for the planner: Item 8: only the '# Plan/## Part' and '##### Deep' cases fail before the build; the fence, ~~~, ###-opening, no-heading, no-heading-above, fenced-placeholder and empty cases pass today because fill changes nothing yet, so say in the Tests section that they guard the rule's limits (S8).
- A note for the planner: README.md:1099 ('`factory resume`, which redoes only the step it stopped at') is also untrue for a restarted run; name it beside README.md:296 in the resume rewording.
- A note for the planner: Item 9, edge case: a run stopped at recheck_plan itself after an approval restart, then resumed after main moves again, gets codebase_moved from the last restarted_from event only (driver._codebase_moved uses moved[-1]), so the re-check is told only of the second move; spanning from the first event's 'from' to the last's 'to' would cover it.
- A note for the planner: Item 8: {{failure}} is embedded unfenced in many prompts and carries raw check output (driver._failure, factory/driver.py:495), so '# ' lines a test runner prints there will be rewritten; consistent with FR-173's rule, but worth a line in outline.py's docstring.

The planner proposed plan version 1; it was agreed, and approved.

## The approved plan (version 1)

# FR-173: the frictions in the factory's commands and its driver

From `specs/001-near-loop-factory/changes/2026-12-02-frictions-from-runs-151-to-168.md`, items 4, 5, 6, 8 and 9. For: the operator and the orchestrator, who drive the factory from the command line. After this they can:

- (4) run `factory watch` and have it end;
- (5) answer with text holding `--`, and know from the README that they can;
- (6) read an ended run's real outcome in `factory status`;
- (8) see an embedded plan folded under its own section in the step viewer;
- (9) resume a stopped run on the code main holds now.

No hand-built file is changed. Every change lives in `factory/cli.py`, `factory/operations.py`, `factory/driver.py`, a new `factory/outline.py`, `factory/workspace.py`, `factory/records.py`, `factory/run_record.py`, `factory/speckit.py`, `README.md` or the spec.

The run relies on these working as they do now:

- `records.open_run` and `last_ended`;
- `workspace.Workspace.move_to`, `files_changed_since_base` and `dirty`;
- `records.restart_from`;
- the `recheck_plan` step and its `codebase_moved` input (FR-125);
- `driver.fill` and `driver.table_of`.

One item for the operator, in a hand-built file: `factory/checks.py:498` (`run_test_files`) computes `set(checkout.files_changed_since_base()) | set(checkout.dirty())` itself. The run gives that expression one home, `Workspace.touched_since_base()`. The operator may change that line to `touched = checkout.touched_since_base()`. The run does not change it.

## Requirement (builder, in `specs/001-near-loop-factory/spec.md`)

Add after FR-172, in FR-172's form (one requirement with a bullet per item):

- **FR-173**: The factory's commands and its driver, from the change record `specs/001-near-loop-factory/changes/2026-12-02-frictions-from-runs-151-to-168.md`, items 4, 5, 6, 8 and 9:
  - `factory watch` with no run given MUST follow the run that holds the line (FR-161). Only when no run holds it does it follow the most recent. It never follows a queued run unless one is named.
  - `factory answer` takes an answer holding `--`, or starting with `-`, when the answer follows a `--` separator. `answer --file` takes one waiting question's answer as plain text, as well as a batch. Both are what the command already does. This requirement documents them in the README and pins them with tests; it adds no new duty.
  - `factory status` MUST show an ended run's outcome, whatever questions the run left unanswered.
  - Where the factory fills a prompt with a document (any `{{input}}`), the document's headings MUST be pushed below the level of the prompt's heading above the placeholder. The headings keep their order relative to one another. Lines inside fenced code are not headings. A placeholder that sits inside fenced code in the prompt is filled with the document as it is.
  - `factory resume` of a run whose plan was approved in a dialogue and which has built nothing (nothing committed, changed or newly added since its base) MUST start its checkout again from the codebase's head when the head has moved since the run's base commit. It then re-checks the plan before carrying on, as approval does (FR-125). Resume is refused, as approval is, where the head's settings give the run another table. A run that has built something, or whose plan is not yet approved, resumes as before.

The builder also changes the change record's title line to say that items 4, 5, 6, 8 and 9 were built as FR-173 on the run's date, and "item 2 not built".

## Item 4: `watch` follows the run that holds the line

`factory/operations.py`:

- Split `held_by` into `_holding(store) -> tuple[run | None, str]`. It returns the run that holds the line and the few words saying why, checking in the order `held_by` checks now:
  1. the open run;
  2. else the last-ended run, if it is needs-me;
  3. else the last-ended run, if it is accepted and not merged;
  4. else `(None, "")`.

  `held_by(store)` becomes `return _holding(store)[1]` and keeps its docstring. The rule then has one home, so `watch` and the queue cannot disagree about which run holds the line.
- New `watched(run_id=None) -> dict`. It returns the run given; else the run `_holding` names; else `_find(store, None)`. Its docstring cites FR-173. It opens the store with `_open()`, as `get_run` does, so `watch` keeps its side effects (reconciling, and starting the next queued run). `_open` starts a queued run whenever nothing holds the line, so the most-recent fallback is reached only when nothing is queued.

`factory/cli.py`:

- `watch` calls `operations.watched(args.run_id)` instead of `get_run`.
- `watch` gets its own run argument, not `with_run`'s, with the help text `the run's number; default: the run that holds the line, else the most recent`.

`README.md`:

- Change the comment on the `factory watch` line to "follow the run that holds the line".
- At README.md:304 ("Every command that takes a run works on the most recent run unless you give its number"), add the exception: `factory watch` follows the run that holds the line.

Where this differs from what it carries over: other commands (`show`, `plan`, `resume`, ...) keep "the most recent" as their default. Only `watch` can wait forever, so only `watch` changes.

## Item 5: `answer` after `--`, and `--file` as plain text

The code already does both:

- argparse treats everything after `--` as positional.
- `_answer_batch` (`factory/operations.py`, the `elif len(waiting) == 1 and text.strip()` branch) takes plain text when one question waits.
- A non-dialogue question takes `text.strip()`.

The tests pin both behaviours through `cli.main`. Should either test fail, the builder makes the smallest change in `cli.answer` that makes it pass. Nothing else in the code changes for this item.

`README.md` (builder):

- In the dialogue block, after the `factory answer --by orchestrator` line, add:
  ```
  factory answer --by orchestrator -- 176 "-- a SQL comment"   # after --, the answer may start with - or hold --
  ```
- Change the `--file` line's comment to say it takes the batch, or one waiting question's answer as plain text.

## Item 6: an ended run's status is its outcome

`factory/cli.py`, `status`: move the `run.state == "ended"` branch to the top of the `if` chain, before `view.waiting` and the unanswered-questions branch. Nothing else changes: `dialogue.waiting` is already `None` for an ended run, and `--json` and `--brief` already give `state` and `outcome`.

## Item 8: embedded documents keep the prompt's outline

New `factory/outline.py`. It is a small module for a Markdown outline, so that `driver` and, later, `run_record.render` (see Backlog) can share it without one importing the other. Its docstring cites FR-173 and says what it does not handle: headings indented by one to three spaces, and setext headings, are left as they are.

- `HEADING = re.compile(r"^(#{1,6})(\s)")`.
- `_fences(lines) -> tuple[list[bool], bool]`. It returns, for each line, whether the line is part of fenced code (its opening and closing marker lines included), and whether a fence is still open after the last line.
  - A fence opens on a line whose stripped text starts with ```` ``` ```` or `~~~`.
  - It closes only on a line whose stripped text starts with the same marker that opened it. So a `~~~` line inside a ```` ``` ```` block is code, and does not close the fence.
- `inside_fence(text) -> bool`: whether `text` ends inside fenced code.
- `section_level(text) -> int`: the level of the last heading outside fences in `text`, or 0 if there is none.
- `nested(document, level) -> str`:
  1. Find the smallest heading level, `top`, among the headings outside fences in `document`.
  2. If there is no heading, or `top > level`, return the document unchanged.
  3. Otherwise, rewrite each heading outside fences from `n` hashes to `min(6, n + level + 1 - top)` hashes.

  Use named intermediate values, not a one-liner. Headings that would go deeper than level 6 stop at 6, because Markdown has no level 7. Their order is kept, though two levels may become one.

`factory/driver.py`, `fill`, inside `replace`:

1. Name the text before the match: `before = prompt_text[:match.start()]`.
2. `body = inputs[name].strip()`.
3. If `not outline.inside_fence(before)`, set `body = outline.nested(body, outline.section_level(before))`.
4. Return `body or "(none)"`.

This covers every embedded document (plan, request, dialogue, draft, record, test files), because they all go through `fill`. The `rules` and `speckit` fragments go through `fill` too. The fenced placeholders stay exactly as they are, including test output a runner prints with `# ` lines:

- `{{diff}}` in ```` ```diff ````;
- `{{test_output}}` and `{{red_output}}` in ```` ```text ````;
- `{{shape}}` in ```` ```json ````.

## Item 9: resume restarts an unbuilt, approved run from main's head

`factory/workspace.py`: new `Workspace.touched_since_base() -> set[str]`, which returns `set(self.files_changed_since_base()) | set(self.dirty())`. Its docstring: "Every file the run has committed, changed or newly added since its base, untracked files included."

- `factory/speckit.py:107` uses it in place of its own copy of the expression.
- `checks.py:498` is the hand-built copy, left for the operator (above).

`factory/operations.py`:

- New `_built(run) -> set[str]`: `Workspace.of(run).touched_since_base() - {run_record.name(run)}`. This counts work a stopped code step kept uncommitted (`resume` keeps it, operations.py:441), including new untracked files. `move_to`'s `reset --hard` and `clean -fdq` therefore never run over it.
- `_restart_if_moved(store, run, needed: set[str]) -> bool` behaves as now, with two changes:
  - It uses `_built(run)`.
  - The new head's table must hold every name in `needed`, where it now checks `{step.name, step.on_moved}`.

  Its refusal text is unchanged. `approve` passes `{step.name, step.on_moved}`. Approval's check is now stricter only in that it also counts untracked files, which is FR-125's own "nothing yet built".
- New `_moved_since_approval(store, run, steps) -> str | None`. Its docstring cites FR-125 and FR-173.
  - Let `dialogue_step` be the step in `steps` that has `on_moved`.
  - Return `None` when there is no such step, when the current plan's decision is not `approved`, or when `_built(run)` is not empty.
  - Otherwise call `_restart_if_moved(store, run, {run.current_step, dialogue_step.on_moved})`. Return `dialogue_step.on_moved` (the `recheck_plan` step) if that restarted, else `None`.
- `resume`, after the existing checks and the `undo` of a stopped agent step:
  1. Compute `restarted_at = _moved_since_approval(store, run, steps)`.
  2. If it is not `None`, re-read the run (`run = store.get("runs", run.id)`) and compute `steps = driver.table_of(run)` again, because `table_of` reads the run's new `base_commit`.
  3. Compute `at = restarted_at or run.current_step`.
  4. Compute the state from `workflow.is_planning(at, steps)`, call `records.reopen(store, run.id, state, at)`, write the record (FR-094) with `run_record.resumed_message(reopened, at)`, and call `_launch_at(store, reopened, at)`.

  The `restarted_from` event that `records.restart_from` writes feeds `recheck_plan`'s `codebase_moved` input, as it does after approval. If the re-check finds the plan stale, the run goes back to the dialogue, as FR-125 says.
- `resume`'s docstring: "Carry on a run that stopped as needs-me, from the step it stopped at. Earlier work is kept. An approved run that has built nothing starts again from the codebase's head if the head has moved, and its plan is re-checked first (FR-125, FR-173)." Reword the CLI help for `resume` (`cli.py:64`) and any README line on resume that says "from the step it stopped at" to match.

`factory/records.py`:

- `reopen(gw, run_id, state, at)`: the event text reads `resumed at {at}`, so a restarted run's event names `recheck_plan`, not `baseline`. `resume` is the only caller.
- `restart_from`'s docstring: "A run's starting commit changes only where a run that has built nothing starts again from the codebase's head: a plan approved after the codebase moved (FR-125), or such a run resumed (FR-173)."

`factory/run_record.py`: `resumed_message(run, at)` says "Resumed at {at}".

Ruling applied whole: FR-125 (`specs/001-near-loop-factory/spec.md`, added 2026-11-24 from specification 005, D6 to D8). It requires two things when a run restarts from the head:

- "start the run's checkout again from the head, which nothing yet built on the branch may prevent";
- "the plan MUST be re-checked against the codebase as it is now before the build".

Resume does both: it restarts, then re-checks the plan through `recheck_plan`. It refuses, as approval does, when the head's table lacks the steps.

Where resume differs from approval, and why:

- A run that has built something is not refused. It resumes on its old checkout, as now: the ask restarts only a run "that has built nothing".
- A run that stopped before its plan was approved is not restarted. Approval will restart it (FR-125), so restarting it at resume too would do the same work twice.
- A run whose table has no dialogue step (`on_moved`) is not restarted. Approval never restarts those either, and they have no step to re-check the plan.

## Tests (test writer, under `tests/`, each marked `@pytest.mark.fr("FR-173")`, parametrised where cases vary one rule)

1. `tests/test_queue.py`, `test_watch_with_no_run_follows_the_run_that_holds_the_line`.
   - Parametrised over who holds the line, with a newer request queued behind it in each case: an open run awaiting approval; a run that ended needs-me; an accepted run not yet merged. In each, `operations.watched()` returns the holder, not the queued run.
   - One more case: nothing holds the line and nothing is queued, so it returns the most recent run.
   - Then `cli.main(["watch"])` on the needs-me case returns and prints the holder's ending. This test patches `factory.cli.time.sleep` to raise after a few calls, so it can never hang the suite.
2. `tests/test_dialogue.py`, beside the FR-121 file tests. These pin behaviour the CLI already has (S8 coverage for the FR-173 `answer` bullet):
   - `test_an_answer_holding_dashes_is_taken_after_a_separator`: with one question waiting, `cli.main(["answer", "--by", "orchestrator", "--", str(run.id), "--x -- y"])` returns 0, and the question's answer is `--x -- y`, by `orchestrator`. Its docstring says it is kept at `cli.main` level because it is the one guard against a change in how argparse handles `--` inside a subcommand when the interpreter is upgraded.
   - `test_answer_file_takes_one_waiting_questions_answer_as_plain_text`, parametrised over a dialogue with one waiting question and a non-dialogue step's question. A file holding plain text with no `[Q..]` mark is recorded as that answer.
   - Refusal: a plain-text file with two dialogue questions waiting is refused with "2 questions are waiting" (the existing message).
3. `tests/test_cli.py`, `test_status_shows_an_ended_runs_outcome_over_its_unanswered_question`: a plain run asks a question, and `factory abandon` ends it. The `status` line for that run shows its outcome (`rejected`), not "a question for you".
4. A new file, `tests/test_prompt_outline.py`, `test_an_embedded_documents_headings_sit_below_its_section`, parametrised over `driver.fill` cases with the prompt `# T\n\n## The approved plan\n\n{{plan}}`:
   - `# Plan\n## Part` becomes `### Plan\n#### Part`;
   - a document opening at `###` is unchanged;
   - a placeholder with no heading above it leaves `# Plan` unchanged;
   - `# a comment` inside a ```` ``` ```` fence in the document is unchanged;
   - a `~~~` line inside a ```` ``` ```` fence does not close it, so a `# a comment` after it is unchanged;
   - `##### Deep` under `# Plan` stops at `######`;
   - a document with no headings is unchanged;
   - the prompt `# T\n\n## Output\n\n```text\n{{plan}}\n```` with the document `# not a heading` keeps `# not a heading`, because the placeholder is inside a fence;
   - an empty document still gives `(none)`.
5. `tests/test_dialogue.py`, beside the FR-125 tests.
   - `test_resume_of_an_unbuilt_approved_run_restarts_from_the_moved_head`: a sprint run is agreed and approved, then stops as needs-me at `baseline`. A commit then lands on the target's main. `operations.resume` sets `base_commit` to the new head, records a `restarted_from` event and a `resumed at recheck_plan` event, and carries on at `recheck_plan`.
   - `test_resume_carries_on_where_it_stopped_when_it_should_not_restart`, parametrised, guarding existing behaviour. In every case the base commit is unchanged, the run resumes at the step it stopped at, and any work in the checkout is still there. The cases:
     - something built on the branch (a committed file);
     - a new untracked file left by a build at a code step where the run stopped (for example `test`), nothing committed, and main moved;
     - main not moved;
     - stopped in the dialogue before approval.
   - Refusal: main moves to settings that give the run another table (a `.factory.toml` whose cycle drops `recheck_plan`), and resume is refused with "another table".

## Documents

- Documenter: `CHANGELOG.md` under Unreleased: "Commands and driver (FR-173)", one line per item.
- Builder: `README.md` (items 4, 5 and 9 above) and `specs/001-near-loop-factory/spec.md` (FR-173).
- Left for the operator at merge: `factory/checks.py:498`, as said above (optional; hand-built). `specs/001-near-loop-factory/contracts/workflow.md` lists inputs, not how they are filled, so it stays as it is.

## Backlog (architect)

No existing entry in `docs/backlog.md` is answered by this run, so none is closed. The architect adds two entries, each a tidy for later:

- "`run_record.render` embeds the approved plan under `## The approved plan` with its own `#` title, so the run's record file has the outline break FR-173 fixes in prompts; `factory/outline.py` is there to reuse."
- "`factory watch <id>` on a queued run still waits until it starts and ends; say so, or refuse."

## The estimate

Eight steps on the usual sprint table. The change is small to medium: about 120 lines of code across cli.py, operations.py, a new outline.py (about 40 lines), and one-line changes in workspace.py, records.py, run_record.py and speckit.py; about 150 lines of tests in five files; README and spec text. About 30 to 40 minutes of steps and $8 to $12, a little above run 181 (33 minutes, $9.99) because it has five items and the resume restart.

Beside it, from the factory's own records, the last 5 runs of this kind on this codebase that were accepted:

- Run 182 (accepted, 2026-12-03): 24 minutes of steps, $6.99
- Run 181 (accepted, 2026-12-03): 33 minutes of steps, $9.99

## Declined by the planner, with its reason

- Plan check note (item 9: check `baseline`, recheck_plan's on_pass, rather than the step the run stopped at): partly taken. `needed` still holds the step the run stopped at, because that is where it carries on if the re-check passes and the plan stays. The note itself says the two are the same in the planned case.
- Plan check note (indented headings): left, and named in outline.py's docstring as not handled, because none of the documents the factory embeds uses them.

## Notes raised on this plan, not taken into it

Notes never hold the dialogue open; the plan above is what is built. Reply with any you want taken.

- the plan check: Verified by reading factory/workspace.py:131-150 and 55-60: .factory-main/ and .factory-built-on/ each carry a .gitignore of '*', so dirty() (git status --untracked-files=all) does not list them and `clean -fdq` leaves them, so counting untracked files in _built does not make approval or resume see the standing-document mirrors as built.
- the plan check: Verified by reading factory/run_record.py:140-145: approval's record file is committed and is subtracted by _built; after move_to it is written again on the new head, as approve does now.
- the plan check: Verified by reading factory/operations.py:115-129: launch writes current_step, so the CLI's 'Run N resumed at {run.current_step}' (factory/cli.py:233) will name recheck_plan after a restart with no change.
- the plan check: Verified by reading factory/driver.py:694-701: PLACEHOLDER.sub matches against the original template, so `before = prompt_text[:match.start()]` is template text and an earlier-filled document cannot confuse the fence scan.
- the plan check: Verified by reading factory/driver.py:256-290: the shared prompt sections (rules, speckit, dialogue, asking, reply) are appended as parts, not embedded through a placeholder, so their own ## headings are not nested; only their inner placeholders (e.g. {{constitution}} under '### 1.') are.
- the plan check: Item 9, the 'new untracked file at a code step' case: a run that really reaches `test` has already committed its tests, so _built would be non-empty from committed files and the case would pass even if untracked files were not counted; have the test stop the run at `baseline` (nothing committed but the record) and write the untracked file itself, so only the untracked rule keeps it.
- the plan check: Item 9, the 'another table' refusal: no existing test covers this refusal at approval; operations.resolved_table refuses a malformed .factory.toml with a different message, so the test's .factory.toml must be valid, e.g. a cycle other than 'sprint' (tables.table_for), which gives a change run the plain table without recheck_plan.
- the plan check: Item 8: only the '# Plan/## Part' and '##### Deep' cases fail before the build; the fence, ~~~, ###-opening, no-heading, no-heading-above, fenced-placeholder and empty cases pass today because fill changes nothing yet, so say in the Tests section that they guard the rule's limits (S8).
- the plan check: README.md:1099 ('`factory resume`, which redoes only the step it stopped at') is also untrue for a restarted run; name it beside README.md:296 in the resume rewording.
- the plan check: Item 9, edge case: a run stopped at recheck_plan itself after an approval restart, then resumed after main moves again, gets codebase_moved from the last restarted_from event only (driver._codebase_moved uses moved[-1]), so the re-check is told only of the second move; spanning from the first event's 'from' to the last's 'to' would cover it.
- the plan check: Item 8: {{failure}} is embedded unfenced in many prompts and carries raw check output (driver._failure, factory/driver.py:495), so '# ' lines a test runner prints there will be rewritten; consistent with FR-173's rule, but worth a line in outline.py's docstring.

## How it follows the ideals

- Well-defined layers: the outline rule gets its own module (factory/outline.py) behind three named functions, 'what has been built' gets one home on Workspace, and which run holds the line gets one home in `_holding`, so cli, driver and queue call one interface each.
- Readable code: `nested` and resume's restart use named intermediate values (`before`, `body`, `restarted_at`, `at`, `dialogue_step`), not one-liners, and every new function's docstring cites its requirement.
- Following Python's strengths: plain functions and a compiled regex, sets for the built-files check, and argparse's own `--` handling, with nothing rebuilt.
- Parametrised tests: watch's holders, the outline cases, the --file cases and the 'should not restart' cases are each one parametrised test.

## Where it conflicts with them

- S8 asks each requirement's tests to fail first, but item 5 (answer after `--`, and `--file` as plain text) is behaviour the CLI already has. FR-173 therefore words it as documented behaviour, not a new MUST, and its tests are named as pinning existing behaviour; the requirement as a whole still has tests for its new duties.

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
| baseline | 1 | passed |
| write_tests | 1 | passed |
| red | 1 | passed |
| build | 1 | passed |
| test | 1 | passed |
| architecture_review | 1 | passed |
| document | 1 | passed |
| converge | 1 | passed |
| retro | 1 | passed |
| finish | 1 | passed |

**Outcome: accepted.** the tests pass and the review found the result matches the request, the plan and the ideals

## The review: accept

- All five items, 4, 5, 6, 8 and 9, are built as the approved plan describes, and no hand-built file was changed.
- Every planned test that needed new code failed before the build and passes after it. The answer tests pin behaviour the command already had, as the plan says. The full suite passes: 863 passed, 63 skipped.
- Change README.md:298 at merge or in the next run: for a run restarted from the head, 'from where it stopped' is now untrue, and README.md is not a hand-built file.
- Decide whether the S7 backlog entry is wanted. Today a prompt's input is left unnested only if its placeholder is fenced or has no heading above it, so raw check output in {{failure}} has its '# ' lines moved.
- Optionally change factory/checks.py:498 (hand-built) to checkout.touched_since_base(), as the plan leaves to you.
- Approval now also refuses a restart when untracked files are present. The plan intended this, as FR-125's 'nothing yet built'.

## Sprint review

For the operator at merge: what to take into the next request.

### Unbuilt

- none

### Requirement changes proposed

- none

### Ideals reported broken

- none

### Implementation details

- README.md:298 still reads 'carry on a run that stopped as needs-me, from where it stopped'. For a run restarted from the head that is now untrue. The plan asked to reword README lines that say 'from the step it stopped at', and this line does not use those words, so it is a detail. A paragraph added just below it gives the new behaviour. The builder left the line 'for you' in the CHANGELOG, but README.md is not a hand-built file.
- A note not taken into the plan, applied anyway: README.md:1099 ('redoes only the step it stopped at') was reworded alongside the resume help.
- A note not taken into the plan, applied anyway: factory/outline.py's docstring says a '# ' line a test runner prints into unfenced check output is taken as a heading and moved.
- A note not taken into the plan, applied anyway: the 'untracked file' resume case stops the run at baseline and writes the file itself, so only the untracked rule keeps it.
- A note not taken into the plan, applied anyway: the 'another table' refusal test uses a valid .factory.toml (config.DEFAULT_FACTORY_TOML, cycle auto), not a malformed one.
- A note not taken into the plan, applied anyway: tests/test_prompt_outline.py's docstring says only the cases that push a heading fail before the build and the rest guard the rule's limits (S8).
- tests/test_prompt_outline.py has two cases the plan did not list: a section heading at level 3 ('### 1. The constitution') and '#173 is the card' (no space after '#', so not a heading).
- The CLI-level watch check is its own test, test_watch_with_no_run_ends_with_the_holder_not_waiting_on_the_queued_run, not part of the parametrised test; it patches cli.time.sleep as planned.
- docs/backlog.md has four entries beyond the two the plan names: take resume's route from workflow.after_wait; name '_state_at' once; make _codebase_moved span every restart (a note not taken, recorded rather than applied); let fill leave inputs that are not Markdown as they are.
- The README's watch comment reads 'follow the run that holds the line as it happens', which adds 'as it happens' to the plan's wording.

### Architect's warnings

- factory/operations.py _moved_since_approval: take the carry-on step from workflow.after_wait('approve', dialogue_step, moved=True).step rather than dialogue_step.on_moved, so the moved route keeps its one home in workflow.
- factory/driver.py _codebase_moved: span from the first restarted_from event to the last, since resume can now restart a run approval already restarted.

### Architect's suggestions

- factory/operations.py: name the state a step implies once (_state_at), used by _launch_at and resume, instead of computing it twice and re-reading the table for it.
- factory/driver.py fill: let a step's entry mark inputs that are not Markdown (e.g. {{failure}}) so outline.nested leaves them as they are (S7).
- factory/run_record.py render: nest the approved plan with outline.nested, as fill now does.
- factory/cli.py watch: say, or refuse, when a named run is queued.
- factory/checks.py:498 (hand-built): use checkout.touched_since_base().

## What changed

Adds a FR-173 entry to CHANGELOG.md under Unreleased, Changed, after FR-172. It has one sub-line for each built item: `factory watch` with no run follows the run that holds the line (a queued run only when named); `factory answer` takes an answer holding `--` after a separator, and `answer --file` takes one waiting question's answer as plain text (both already worked, now documented and pinned by tests); `factory status` shows an ended run's outcome; an embedded document's headings are pushed below the prompt's heading above its placeholder, with fenced code left alone (new `factory/outline.py`); and `factory resume` of an approved run that has built nothing restarts from the codebase's head when it has moved, re-checking the plan first (FR-125), and is refused where the head's settings give another table. Item 2 is not built. The operator notes give the factory's test record (863 passed, 63 skipped, 5 deselected, 1 warning in 235.05s), 206 test lines against a budget of 300, and a behaviour change: approval now also counts untracked files as built. Recorded smells are `factory/speckit.py:107` (128 characters), the change record's line 1 (195), and `cli.status` (cognitive complexity 17). Left for the operator: the optional `factory/checks.py:498` change to `touched_since_base()`, the README resume line that still reads "from where it stopped", and item 2 in `factory/tables.py`. Also noted: `{{failure}}` check output has its `# ` lines rewritten as headings, and a run restarted twice tells `recheck_plan` only of its last move; both are in `docs/backlog.md`.

## Smells

Measured by the factory and reported, never a reason a step went back: tidy them at merge or in a later tidy.

- build (attempt 1), lines_within_length: these added lines are longer than this codebase's 120, counting indentation: factory/speckit.py:107 (128), specs/001-near-loop-factory/changes/2026-12-02-frictions-from-runs-151-to-168.md:1 (195)
- build (attempt 1), readable: cognitive complexity over this codebase's 15 in functions this step changed: factory/cli.py:status (17)

## What the factory measured

- The tests after the build, as the factory ran them (test, attempt 1): passed. The test command's last line: `863 passed, 63 skipped, 5 deselected, 1 warning in 235.05s (0:03:55)`
- Lines of tests this run added: 206; the codebase's budget for one run: 300, so within it.
- Lines of tests this run removed or rewrote: 3; test files deleted: none. A test cut removes lines: none were cut only if this is 0.
- Smells found: build (attempt 1), lines_within_length: these added lines are longer than this codebase's 120, counting indentation: factory/speckit.py:107 (128), specs/001-near-loop-factory/changes/2026-12-02-frictions-from-runs-151-to-168.md:1 (195); build (attempt 1), readable: cognitive complexity over this codebase's 15 in functions this step changed: factory/cli.py:status (17)
- Coverage: not measured on this codebase.

## The tests before and after the build

### Before the build

```text
.F.....................................................................F [ 65%]
....F...........F.F.FFFF.........FFFFF                                   [100%]
=================================== FAILURES ===================================
_____ test_status_shows_an_ended_runs_outcome_over_its_unanswered_question _____

capsys = <_pytest.capture.CaptureFixture object at 0x7bc1e80fde50>
home = PosixPath('/tmp/pytest-of-twillis/pytest-0/test_status_shows_an_ended_run0/home')
target = PosixPath('/tmp/pytest-of-twillis/pytest-0/test_status_shows_an_ended_run0/target')
fake_notify = [('Run 1: plan ready — waiting for you', 'Add a greeting'), ('Run 1: a question for you', 'Should the greeting shout?'), ('Run 1: rejected', 'abandoned by operator')]
monkeypatch = <_pytest.monkeypatch.MonkeyPatch object at 0x7bc1e88ef100>

    @pytest.mark.fr("FR-173")
    def test_status_shows_an_ended_runs_outcome_over_its_unanswered_question(capsys, home, target, fake_notify,
                                                                             monkeypatch):
        asks = {"envelope": {"question": "Should the greeting shout?"}}
        unsure = {"envelope": {"answer": "The documents do not say.", "confident": "no"}}
        monkeypatch.setattr(operations, "launch", in_process(FakeAgent([{"envelope": PLAN}, WRITE_TESTS, asks, unsure])))
        run = operations.approve(operations.request("Add a greeting", target).id)
        assert run.state == "awaiting_approval"         # the build's question waits for the operator
        assert run_cli(capsys, "abandon", str(run.id))[0] == 0
        code, out = run_cli(capsys, "status")
        line = next(line for line in out.splitlines() if line.split()[0] == str(run.id))
>       assert code == 0 and "rejected" in line and "a question for you" not in line
E       AssertionError: assert (0 == 0 and 'rejected' in '   1  a question for you                  Add a greeting')

tests/test_cli.py:61: AssertionError
_____ test_resume_of_an_unbuilt_approved_run_restarts_from_the_moved_head ______

home = PosixPath('/tmp/pytest-of-twillis/pytest-0/test_resume_of_an_unbuilt_appr0/home')
sprint = PosixPath('/tmp/pytest-of-twillis/pytest-0/test_resume_of_an_unbuilt_appr0/target')
fake_notify = [('Run 1: your agreement to plan version 1, proposed in round 1', 'Add a greeting'), ('Run 1: needs-me', 'stopped by operator')]
monkeypatch = <_pytest.monkeypatch.MonkeyPatch object at 0x7bc1e81473f0>

    @pytest.mark.fr("FR-173")
    def test_resume_of_an_unbuilt_approved_run_restarts_from_the_moved_head(home, sprint, fake_notify, monkeypatch):
        run = stopped(home, sprint, monkeypatch)
        assert run.current_step == "baseline"
        moved = git(commit_files(sprint, {"NOTES.md": "merged meanwhile\n"}), "rev-parse", "HEAD")
        resumed = operations.resume(run.id)
>       assert (resumed.base_commit, resumed.current_step) == (moved, "recheck_plan")
E       AssertionError: assert ('d6b7c92249a...', 'baseline') == ('f1c32138172...recheck_plan')
E         
E         At index 0 diff: 'd6b7c92249aaf9ad1136877ef45cb7b366710106' != 'f1c321381723f2f1465d37f6f0aa3797439f8371'
E         Use -v to get more diff

tests/test_dialogue.py:600: AssertionError
_ test_resume_is_refused_where_the_moved_heads_settings_give_the_run_another_table _

home = PosixPath('/tmp/pytest-of-twillis/pytest-0/test_resume_is_refused_where_t0/home')
sprint = PosixPath('/tmp/pytest-of-twillis/pytest-0/test_resume_is_refused_where_t0/target')
fake_notify = [('Run 1: your agreement to plan version 1, proposed in round 1', 'Add a greeting'), ('Run 1: needs-me', 'stopped by operator')]
monkeypatch = <_pytest.monkeypatch.MonkeyPatch object at 0x7bc1e853e890>

    @pytest.mark.fr("FR-173")
    def test_resume_is_refused_where_the_moved_heads_settings_give_the_run_another_table(home, sprint, fake_notify,
                                                                                         monkeypatch):
        run = stopped(home, sprint, monkeypatch)
        commit_files(sprint, {".factory.toml": config.DEFAULT_FACTORY_TOML})     # cycle "auto": no recheck_plan
>       with pytest.raises(Refused, match="another table"):
             ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E       Failed: DID NOT RAISE Refused

tests/test_dialogue.py:633: Failed
_ test_an_embedded_documents_headings_sit_below_its_section[# T\n\n## The approved plan\n\n{{plan}}-# Plan\n## Part-### Plan\n#### Part] _

prompt = '# T\n\n## The approved plan\n\n{{plan}}', document = '# Plan\n## Part'
shown = '### Plan\n#### Part'

    @pytest.mark.fr("FR-173")
    @pytest.mark.parametrize("prompt, document, shown", [
        (PROMPT, "# Plan\n## Part", "### Plan\n#### Part"),
        (PROMPT, "### Plan\n#### Part", "### Plan\n#### Part"),                     # already below its section
        ("### 1. The constitution\n\n{{plan}}", "## A\n### B", "#### A\n##### B"),  # its top level is not always 1
        ("{{plan}}", "# Plan", "# Plan"),                                            # no heading above the placeholder
        (PROMPT, "# Plan\n```\n# a comment\n```\n## After", "### Plan\n```\n# a comment\n```\n#### After"),
        (PROMPT, "# Plan\n```\n~~~\n# a comment\n```", "### Plan\n```\n~~~\n# a comment\n```"),   # ~~~ does not close ```
        (PROMPT, "# Plan\n##### Deep", "### Plan\n###### Deep"),                    # Markdown has no level 7
        (PROMPT, "# Plan\n#173 is the card", "### Plan\n#173 is the card"),          # no space: not a heading
        (PROMPT, "Just words, with no headings.", "Just words, with no headings."),
        (FENCED, "# not a heading", "# not a heading"),                              # the placeholder is inside a fence
        (PROMPT, "  \n", "(none)"),
    ])
    def test_an_embedded_documents_headings_sit_below_its_section(prompt, document, shown):
>       assert driver.fill(prompt, {"plan": document}) == prompt.replace("{{plan}}", shown)
E       AssertionError: assert '# T\n\n## Th...Plan\n## Part' == '# T\n\n## Th...an\n#### Part'
E         
E           # T
E           
E           ## The approved plan
E           
E         - ### Plan
E         ?  --...
E         
E         ...Full output truncated, use '-vv' to show

tests/test_prompt_outline.py:29: AssertionError
_ test_an_embedded_documents_headings_sit_below_its_section[### 1. The constitution\n\n{{plan}}-## A\n### B-#### A\n##### B] _

prompt = '### 1. The constitution\n\n{{plan}}', document = '## A\n### B'
shown = '#### A\n##### B'

    @pytest.mark.fr("FR-173")
    @pytest.mark.parametrize("prompt, document, shown", [
        (PROMPT, "# Plan\n## Part", "### Plan\n#### Part"),
        (PROMP
… 93 lines left out …
n\n{{plan}}-# Plan\n##### Deep-### Plan\n###### Deep] _

prompt = '# T\n\n## The approved plan\n\n{{plan}}'
document = '# Plan\n##### Deep', shown = '### Plan\n###### Deep'

    @pytest.mark.fr("FR-173")
    @pytest.mark.parametrize("prompt, document, shown", [
        (PROMPT, "# Plan\n## Part", "### Plan\n#### Part"),
        (PROMPT, "### Plan\n#### Part", "### Plan\n#### Part"),                     # already below its section
        ("### 1. The constitution\n\n{{plan}}", "## A\n### B", "#### A\n##### B"),  # its top level is not always 1
        ("{{plan}}", "# Plan", "# Plan"),                                            # no heading above the placeholder
        (PROMPT, "# Plan\n```\n# a comment\n```\n## After", "### Plan\n```\n# a comment\n```\n#### After"),
        (PROMPT, "# Plan\n```\n~~~\n# a comment\n```", "### Plan\n```\n~~~\n# a comment\n```"),   # ~~~ does not close ```
        (PROMPT, "# Plan\n##### Deep", "### Plan\n###### Deep"),                    # Markdown has no level 7
        (PROMPT, "# Plan\n#173 is the card", "### Plan\n#173 is the card"),          # no space: not a heading
        (PROMPT, "Just words, with no headings.", "Just words, with no headings."),
        (FENCED, "# not a heading", "# not a heading"),                              # the placeholder is inside a fence
        (PROMPT, "  \n", "(none)"),
    ])
    def test_an_embedded_documents_headings_sit_below_its_section(prompt, document, shown):
>       assert driver.fill(prompt, {"plan": document}) == prompt.replace("{{plan}}", shown)
E       AssertionError: assert '# T\n\n## Th...n\n##### Deep' == '# T\n\n## Th...\n###### Deep'
E         
E           # T
E           
E           ## The approved plan
E           
E         - ### Plan
E         ?  --...
E         
E         ...Full output truncated, use '-vv' to show

tests/test_prompt_outline.py:29: AssertionError
_ test_an_embedded_documents_headings_sit_below_its_section[# T\n\n## The approved plan\n\n{{plan}}-# Plan\n#173 is the card-### Plan\n#173 is the card] _

prompt = '# T\n\n## The approved plan\n\n{{plan}}'
document = '# Plan\n#173 is the card', shown = '### Plan\n#173 is the card'

    @pytest.mark.fr("FR-173")
    @pytest.mark.parametrize("prompt, document, shown", [
        (PROMPT, "# Plan\n## Part", "### Plan\n#### Part"),
        (PROMPT, "### Plan\n#### Part", "### Plan\n#### Part"),                     # already below its section
        ("### 1. The constitution\n\n{{plan}}", "## A\n### B", "#### A\n##### B"),  # its top level is not always 1
        ("{{plan}}", "# Plan", "# Plan"),                                            # no heading above the placeholder
        (PROMPT, "# Plan\n```\n# a comment\n```\n## After", "### Plan\n```\n# a comment\n```\n#### After"),
        (PROMPT, "# Plan\n```\n~~~\n# a comment\n```", "### Plan\n```\n~~~\n# a comment\n```"),   # ~~~ does not close ```
        (PROMPT, "# Plan\n##### Deep", "### Plan\n###### Deep"),                    # Markdown has no level 7
        (PROMPT, "# Plan\n#173 is the card", "### Plan\n#173 is the card"),          # no space: not a heading
        (PROMPT, "Just words, with no headings.", "Just words, with no headings."),
        (FENCED, "# not a heading", "# not a heading"),                              # the placeholder is inside a fence
        (PROMPT, "  \n", "(none)"),
    ])
    def test_an_embedded_documents_headings_sit_below_its_section(prompt, document, shown):
>       assert driver.fill(prompt, {"plan": document}) == prompt.replace("{{plan}}", shown)
E       AssertionError: assert '# T\n\n## Th...3 is the card' == '# T\n\n## Th...3 is the card'
E         
E           # T
E           
E           ## The approved plan
E           
E         - ### Plan
E         ?  --
E         + # Plan
E           #173 is the card

tests/test_prompt_outline.py:29: AssertionError
_ test_watch_with_no_run_follows_the_run_that_holds_the_line[open_and_waiting-True] _

home = PosixPath('/tmp/pytest-of-twillis/pytest-0/test_watch_with_no_run_follows0/home')
target = PosixPath('/tmp/pytest-of-twillis/pytest-0/test_watch_with_no_run_follows0/target')
fake_notify = [('Run 1: plan ready — waiting for you', 'Create a hello page')]
holder = <function open_and_waiting at 0x7bc1e873d170>, queued_behind = True

    @pytest.mark.fr("FR-173")
    @pytest.mark.parametrize("holder, queued_behind", [
        (open_and_waiting, True),
        (ended_needing_you, True),
        (accepted_not_merged, True),
        (nothing_holds_the_line, False),        # nothing holds it and nothing waits: the most recent run
    ])
    def test_watch_with_no_run_follows_the_run_that_holds_the_line(home, target, fake_notify, holder, queued_behind):
        expected = holder(home, target)
        if queued_behind:
            assert operations.request("Run 9, newer: queued behind it", target).state == "queued"
>       assert operations.watched().id == expected.id
               ^^^^^^^^^^^^^^^^^^
E       AttributeError: module 'factory.operations' has no attribute 'watched'

tests/test_queue.py:133: AttributeError
_ test_watch_with_no_run_follows_the_run_that_holds_the_line[ended_needing_you-True] _

home = PosixPath('/tmp/pytest-of-twillis/pytest-0/test_watch_with_no_run_follows1/home')
target = PosixPath('/tmp/pytest-of-twillis/pytest-0/test_watch_with_no_run_follows1/target')
fake_notify = [('Run 1: plan ready — waiting for you', 'Create a hello page'), ('Run 1: needs-me', 'interrupted')]
holder = <function ended_needing_you at 0x7bc1e873d220>, queued_behind = True

    @pytest.mark.fr("FR-173")
    @pytest.mark.parametrize("holder, queued_behind", [
        (open_and_waiting, True),
        (ended_needing_you, True),
        (accepted_not_merged, True),
        (nothing_holds_the_line, False),        # nothing holds it and nothing waits: the most recent run
    ])
    def test_watch_with_no_run_follows_the_run_that_holds_the_line(home, target, fake_notify, holder, queued_behind):
        expected = holder(home, target)
        if queued_behind:
            assert operations.request("Run 9, newer: queued behind it", target).state == "queued"
>       assert operations.watched().id == expected.id
               ^^^^^^^^^^^^^^^^^^
E       AttributeError: module 'factory.operations' has no attribute 'watched'

tests/test_queue.py:133: AttributeError
_ test_watch_with_no_run_follows_the_run_that_holds_the_line[accepted_not_merged-True] _

home = PosixPath('/tmp/pytest-of-twillis/pytest-0/test_watch_with_no_run_follows2/home')
target = PosixPath('/tmp/pytest-of-twillis/pytest-0/test_watch_with_no_run_follows2/target')
fake_notify = [('Run 1: plan ready — waiting for you', 'Create a hello page'), ('Run 1: accepted', 'the tests pass and the review found the result matches the request, the plan and the ideals')]
holder = <function accepted_not_merged at 0x7bc1e873d2d0>, queued_behind = True

    @pytest.mark.fr("FR-173")
    @pytest.mark.parametrize("holder, queued_behind", [
        (open_and_waiting, True),
        (ended_needing_you, True),
        (accepted_not_merged, True),
        (nothing_holds_the_line, False),        # nothing holds it and nothing waits: the most recent run
    ])
    def test_watch_with_no_run_follows_the_run_that_holds_the_line(home, target, fake_notify, holder, queued_behind):
        expected = holder(home, target)
        if queued_behind:
            assert operations.request("Run 9, newer: queued behind it", target).state == "queued"
>       assert operations.watched().id == expected.id
               ^^^^^^^^^^^^^^^^^^
E       AttributeError: module 'factory.operations' has no attribute 'watched'

tests/test_queue.py:133: AttributeError
_ test_watch_with_no_run_follows_the_run_that_holds_the_line[nothing_holds_the_line-False] _

home = PosixPath('/tmp/pytest-of-twillis/pytest-0/test_watch_with_no_run_follows3/home')
target = PosixPath('/tmp/pytest-of-twillis/pytest-0/test_watch_with_no_run_follows3/target')
fake_notify = [('Run 1: plan ready — waiting for you', 'Create a hello page'), ('Run 1: rejected', 'abandoned by operator'), ('Run 2: plan ready — waiting for you', 'Run 2, second: another thing'), ('Run 2: rejected', 'abandoned by operator')]
holder = <function nothing_holds_the_line at 0x7bc1e873d380>
queued_behind = False

    @pytest.mark.fr("FR-173")
    @pytest.mark.parametrize("holder, queued_behind", [
        (open_and_waiting, True),
        (ended_needing_you, True),
        (accepted_not_merged, True),
        (nothing_holds_the_line, False),        # nothing holds it and nothing waits: the most recent run
    ])
    def test_watch_with_no_run_follows_the_run_that_holds_the_line(home, target, fake_notify, holder, queued_behind):
        expected = holder(home, target)
        if queued_behind:
            assert operations.request("Run 9, newer: queued behind it", target).state == "queued"
>       assert operations.watched().id == expected.id
               ^^^^^^^^^^^^^^^^^^
E       AttributeError: module 'factory.operations' has no attribute 'watched'

tests/test_queue.py:133: AttributeError
__ test_watch_with_no_run_ends_with_the_holder_not_waiting_on_the_queued_run ___

home = PosixPath('/tmp/pytest-of-twillis/pytest-0/test_watch_with_no_run_ends_wi0/home')
target = PosixPath('/tmp/pytest-of-twillis/pytest-0/test_watch_with_no_run_ends_wi0/target')
fake_notify = [('Run 1: plan ready — waiting for you', 'Create a hello page'), ('Run 1: needs-me', 'interrupted')]
monkeypatch = <_pytest.monkeypatch.MonkeyPatch object at 0x7bc1e8581b00>
capsys = <_pytest.capture.CaptureFixture object at 0x7bc1e83e0aa0>

    @pytest.mark.fr("FR-173")
    def test_watch_with_no_run_ends_with_the_holder_not_waiting_on_the_queued_run(home, target, fake_notify,
                                                                                 monkeypatch, capsys):
        held = ended_needing_you(home, target)
        operations.request("Run 2, second: another thing", target)
        naps = []
    
        def sleep(seconds):     # three hours of watchers on 2026-12-01; here, a few naps and the test fails
            naps.append(seconds)
            if len(naps) > 3:
                raise AssertionError("factory watch is waiting on a run that has not started")
    
        monkeypatch.setattr(cli.time, "sleep", sleep)
        capsys.readouterr()
>       assert cli.main(["watch"]) == 0
               ^^^^^^^^^^^^^^^^^^^

tests/test_queue.py:150: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 
factory/cli.py:27: in main
    return args.run(args) or 0
           ^^^^^^^^^^^^^^
factory/cli.py:323: in watch
    time.sleep(1)
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

seconds = 1

    def sleep(seconds):     # three hours of watchers on 2026-12-01; here, a few naps and the test fails
        naps.append(seconds)
        if len(naps) > 3:
>           raise AssertionError("factory watch is waiting on a run that has not started")
E           AssertionError: factory watch is waiting on a run that has not started

tests/test_queue.py:146: AssertionError
----------------------------- Captured stdout call -----------------------------
11:27:57  run_state   queued
=========================== short test summary info ============================
FAILED tests/test_cli.py::test_status_shows_an_ended_runs_outcome_over_its_unanswered_question
FAILED tests/test_dialogue.py::test_resume_of_an_unbuilt_approved_run_restarts_from_the_moved_head
FAILED tests/test_dialogue.py::test_resume_is_refused_where_the_moved_heads_settings_give_the_run_another_table
FAILED tests/test_prompt_outline.py::test_an_embedded_documents_headings_sit_below_its_section[# T\n\n## The approved plan\n\n{{plan}}-# Plan\n## Part-### Plan\n#### Part]
FAILED tests/test_prompt_outline.py::test_an_embedded_documents_headings_sit_below_its_section[### 1. The constitution\n\n{{plan}}-## A\n### B-#### A\n##### B]
FAILED tests/test_prompt_outline.py::test_an_embedded_documents_headings_sit_below_its_section[# T\n\n## The approved plan\n\n{{plan}}-# Plan\n```\n# a comment\n```\n## After-### Plan\n```\n# a comment\n```\n#### After]
FAILED tests/test_prompt_outline.py::test_an_embedded_documents_headings_sit_below_its_section[# T\n\n## The approved plan\n\n{{plan}}-# Plan\n```\n~~~\n# a comment\n```-### Plan\n```\n~~~\n# a comment\n```]
FAILED tests/test_prompt_outline.py::test_an_embedded_documents_headings_sit_below_its_section[# T\n\n## The approved plan\n\n{{plan}}-# Plan\n##### Deep-### Plan\n###### Deep]
FAILED tests/test_prompt_outline.py::test_an_embedded_documents_headings_sit_below_its_section[# T\n\n## The approved plan\n\n{{plan}}-# Plan\n#173 is the card-### Plan\n#173 is the card]
FAILED tests/test_queue.py::test_watch_with_no_run_follows_the_run_that_holds_the_line[open_and_waiting-True]
FAILED tests/test_queue.py::test_watch_with_no_run_follows_the_run_that_holds_the_line[ended_needing_you-True]
FAILED tests/test_queue.py::test_watch_with_no_run_follows_the_run_that_holds_the_line[accepted_not_merged-True]
FAILED tests/test_queue.py::test_watch_with_no_run_follows_the_run_that_holds_the_line[nothing_holds_the_line-False]
FAILED tests/test_queue.py::test_watch_with_no_run_ends_with_the_holder_not_waiting_on_the_queued_run
14 failed, 96 passed in 31.23s
```

### After the build

```text
........................................................................ [  7%]
........................................................................ [ 15%]
........................................................................ [ 23%]
........................................................................ [ 31%]
........................................................................ [ 38%]
........................................................................ [ 46%]
....................................ssss................................ [ 54%]
....sssssssssssssssssssssssssssssssssssssssssssssssssssssssssss......... [ 62%]
........................................................................ [ 69%]
........................................................................ [ 77%]
........................................................................ [ 85%]
........................................................................ [ 93%]
..............................................................           [100%]
=============================== warnings summary ===============================
tests/test_own_code.py::test_the_factorys_own_code_is_measured_and_reported_never_failed
  /home/twillis/.tomfactory/workspaces/183/tests/test_own_code.py:37: UserWarning: The factory's own code, reported, not judged: 5388 non-blank lines; 16 of its 462 functions have a cognitive complexity over 15, the highest: factory/tables.py:overridden (42), factory/driver.py:verify (41), factory/driver.py:advance (36), factory/operations.py:stages (32), factory/workflow.py:next_step (31), factory/cli.py:show (28), factory/dialogue.py:transcript (22), factory/driver.py:run_step (21), factory/run_record.py:render (21), factory/dialogue.py:close_round (20)
    warnings.warn(f"The factory's own code, reported, not judged: {non_blank_lines()} non-blank lines; "

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
863 passed, 63 skipped, 5 deselected, 1 warning in 235.05s (0:03:55)
```

## Time and cost

| Step | Attempt | Model | Outcome | Minutes | Cost |
|------|---------|-------|---------|---------|------|
| dialogue_analyst | 1 | standard | passed | 0.7 | $0.35 |
| dialogue_planner | 1 | standard | passed | 3.7 | $1.37 |
| dialogue_architect | 1 | standard | passed | 1.6 | $0.58 |
| dialogue_check | 1 | standard | passed | 2.3 | $0.96 |
| dialogue_analyst | 2 | standard | passed | 0.2 | $0.12 |
| dialogue_planner | 2 | standard | passed | 1.8 | $0.54 |
| dialogue_architect | 2 | standard | passed | 1.1 | $0.51 |
| dialogue_check | 2 | standard | passed | 2.6 | $1.03 |
| baseline | 1 | - | passed | 3.8 | $0.00 |
| write_tests | 1 | standard | passed | 4.0 | $1.47 |
| red | 1 | - | passed | 0.5 | $0.00 |
| build | 1 | standard | passed | 2.3 | $1.41 |
| test | 1 | - | passed | 3.9 | $0.00 |
| architecture_review | 1 | standard | passed | 0.8 | $0.62 |
| document | 1 | light | passed | 0.5 | $0.01 |
| converge | 1 | standard | passed | 1.1 | $0.54 |
| retro | 1 | light | passed | 1.0 | $0.01 |
| finish | 1 | - | passed | 0.0 | $0.00 |

Total: 32.0 minutes of steps, $9.52.
Waiting for the operator, and between steps: 0.6 minutes.
The dialogue's speakers: $5.45 in all, the sum of their rows above.

## Commits on the run's branch

- `dca04c3 Plan: FR-173: the frictions in the factory's commands and its driver`
- `168d6dc Tests: Tests for FR-173. `operations.watched()` and `factory watch`…`
- `11112f5 Build: Built FR-173 items 4, 5, 6, 8 and 9. `factory watch` with no…`
- `a000a77 Backlog: A sound change that mostly gives shared rules one home…`
- `5544256 Docs: Adds a FR-173 entry to CHANGELOG.md under Unreleased, Changed…`
- `024e2cd Retro: Five factory-friction items were built as planned and the full…`
