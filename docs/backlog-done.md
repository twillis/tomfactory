# Backlog: done

Closed entries from `docs/backlog.md`, each with the run or commit that answered it.

## Whole-codebase review, 2026-11-19 (commit `26a7e00`)

*All 44 entries were answered on 2026-11-19 in the commits each one names (change record:
`specs/001-near-loop-factory/changes/2026-11-19-architect-backlog.md`). They were marked done in place and
moved here, unchanged, by run `20261203-021306-generate-command-2`.*

### factory/driver.py

- ~~**Warning**~~ **Done** — `factory/driver.py`: split `run_step` (120 lines, eight jobs) into prompt assembly, execution and verification, and move the decisions it makes out of it — how an adapter reply is classed as timeout/error (126–132), what counts as a question (160–165), which checks a step gets (`envelope_valid`, plus `verdict` when it has routes, 167–168), and which guard is undone how (150) — into `checks.py` or `workflow.py`; the README says the driver "decides nothing" and today it decides all of these. (Layers with explicit interfaces; S1.) *(84c5e24.)*
- ~~**Warning**~~ **Done** — `factory/driver.py`: give the failure kinds one home; `timeout | error | guard | malformed | check | question` are spelled as literals in `workflow.StepResult`'s comment, `next_step`, `run_step` and the `steps.failure` CHECK in `store.py:79`, and because the schema lacks `question` line 198 quietly records a question as `check`, so the record disagrees with what the rules saw. (S9: one home; layers.) *(84c5e24.)*
- ~~**Warning**~~ **Done** — `factory/driver.py`: move the rule "the lead has answered only if it passed and said `confident: yes`" (69) into `workflow.py` as a pure function, and replace the two `step is not workflow.LEAD` tests (100, 161) with a field on the step entry (for example `may_ask`); the question path is the one branch of the cycle whose rule cannot be read in the rules file. (Layers; "the rules live in one file".) *(84c5e24.)*
- ~~**Suggestion**~~ **Done** — `factory/driver.py`: make `gather` a registry of named inputs, as `checks.py` is of named checks, and fold the two spec kit inputs (built separately at 95–98) into it; today an input is added in an if-chain, in each step's `inputs`, and in the README's hand-written list, and every call re-queries plans and steps whether or not the input uses them. (S9; S7: extend without changing the layer.) *(84c5e24.)*
- ~~**Suggestion**~~ **Done** — `factory/driver.py`: add one `validate(table)` that is run by a test over every table — each `on_pass`, `Rework`, `Replan` and route names a step in the same table, each check is registered, each persona and prompt file exists, each prompt's `{{placeholders}}` are in the step's `inputs`; today a wrong name is found mid-run as "the factory itself failed", after paid agent steps. (Discrete under fuzzy, S2; closed defaults.) *(84c5e24.)*
- ~~**Suggestion**~~ **Done** — `factory/driver.py`: give "the run now waits for the operator" one function in `records.py`; `set_state(..., "awaiting_approval", driver_pid=None, driver_started=None, child_pgid=None)` is written out at lines 72 and 266 and the same three fields are cleared again in `records.end`. (S9.) *(84c5e24.)*

### factory/workflow.py

- ~~**Warning**~~ **Done** — `factory/workflow.py`: make one mechanism for a step that judges; `review` uses the envelope kind `"verdict"`, the check `verdict_accept` and `on_fail`, while `converge` uses a tuple of verdicts, `routes`, a `verdict` check the driver adds, and `next_step` recognising it by `failed_check.name == "verdict"` (188) — write `review` as `routes={"reject": End("rejected")}` and delete the first mechanism, so a tidy's "send it back" is a route too. (S9: a repeated thing gets one home.) *(84c5e24.)*
- ~~**Warning**~~ **Done** — `factory/workflow.py`: give the kind of run one name and one table; it is `workflow` in the store, on `operations.request` and on the run, `kind` in `table_for`, `run_kind` as an input, `--tidy` plus `f"tidy-{...}"` in `cli.py:92`, and two near-homonym dicts `KINDS_OF_RUN` and `RUN_KINDS` (one without `change`), all beside `Step.kind` and `KINDS` which mean something else — a new kind of run is edited in five places. (S9: structure that can be read.) *(84c5e24.)*
- ~~**Warning**~~ **Done** — `factory/workflow.py`: drop the `steps or STEPS` defaults in `get` and `after_wait` (158, 218) and require the table; a caller that forgets it gets the plain table on a spec kit or tidy run, which is a wrong answer given silently rather than an error. (Explicit interfaces.) *(84c5e24.)*
- ~~**Suggestion**~~ **Done** — `factory/workflow.py`: let a waiting step say where approval leads; `after_wait` takes "the next entry in the list" (220) while every other transition follows a named `on_pass`, so reordering a table changes what approval does without any entry saying so. (Explicit interfaces.) *(84c5e24.)*
- ~~**Suggestion**~~ **Done** — `factory/workflow.py`: move the `RUN_KINDS` prose (301–308) into `prompts/`; it is prompt text living in the file that is meant to hold only the table and the rules. (Layers.) *(84c5e24.)*
- ~~**Suggestion**~~ **Done** — `factory/workflow.py`: use `KIT_INPUTS` in the plain table instead of spelling `"speckit_instructions", "speckit_context"` three times above its definition (105, 114, 122), or better, stop listing them at all (see `prompts/`). (S9.) *(0d917f8.)*
- ~~**Suggestion**~~ **Done** — `factory/workflow.py`: move `CheckResult` here (it is pure data) so `StepResult.failed_check` can be typed and `next_step` need not reach it through `getattr(..., "note", "")`; and have `End` refuse an outcome outside `accepted | rejected | needs-me`, which today is only caught by the database. (Explicit interfaces.) *(84c5e24.)*
- ~~**Suggestion**~~ **Done** — `factory/workflow.py`: when a fourth table arrives (docs/next.md, "a factory per project"), split tables from rules; three tables, the rules and the lead now share one file whose promise is that it can be read top to bottom. (S9: each piece has one obvious place.) *(Done when its condition was found already met: tidy runs had made the fourth table.)*

### factory/checks.py

- ~~**Warning**~~ **Done** — `factory/checks.py`: take the review's own rule "broken ideals with verdict accept" (116–118) out of `envelope_valid`, which is the general shape check applied to every agent step, and put it with the verdict check; it is domain logic keyed on two magic key names inside a general mechanism. (S1: general layers hold no domain; S4.) *(84c5e24.)*
- ~~**Suggestion**~~ **Done** — `factory/checks.py`: merge `verdict_accept` and `verdict` (216–236), which do the same thing with different lists of keys, as part of the single judging mechanism above. (S9.) *(84c5e24.)*
- ~~**Suggestion**~~ **Done** — `factory/checks.py`: give `baseline`, `tests_fail_first` and `tests_pass` one helper that runs the tests, handles the time limit and attaches `contained`, leaving each check only its judgement of the exit code; and have `register` stamp the name, which each check now repeats in every `CheckResult` it builds (about thirty times in the file). (S9.) *(84c5e24.)*
- ~~**Suggestion**~~ **Done** — `factory/checks.py`: ask `speckit.py` which files spec kit owns instead of hard-coding `specs/` in `_allowed` (86), and keep `under` with the path helpers rather than importing it into `driver.gather` from the checks; `speckit.py` is declared the only module that knows spec kit's layout. (Layers.) *(84c5e24.)*
- ~~**Suggestion**~~ **Done** — `factory/checks.py`: give test output its own field on `CheckResult`; `note` is at once the failure reason, a remark and up to 6,000 characters of output, and `driver.py` (194, 247) depends on which of the three it happens to be. (Explicit interfaces.) *(84c5e24.)*

### factory/operations.py

- ~~**Warning**~~ **Done** — `factory/operations.py`: decide a run's table once and in one function; `workflow.table_for(speckit.available(path), run.workflow)` is written at `operations.py:153`, `operations.py:180` and `driver.py:45`, the first against the operator's working copy and the others against the run's checkout, so a target with uncommitted spec kit files starts at `specify` and then fails in the driver looking for it in the plain table. (S9: one home; "read from the commit, never the disk".) *(84c5e24.)*
- ~~**Warning**~~ **Done** — `factory/operations.py`: pass the base commit to `Workspace.create`; `request` reads HEAD through `config.head_commit` (143), records it as the run's `base_commit`, and `Workspace.create` reads HEAD again (`workspace.py:40`), so a commit landing between the two leaves every later diff and guard measured from the wrong place. (Explicit interfaces.) *(84c5e24.)*
- ~~**Suggestion**~~ **Done** — `factory/operations.py`: give "launch a driver at this step, in the state that step implies" one function; the three lines are repeated in `_carry_on`, `resume` and `answer` (187–189, 251–254, 266–268). (S9.) *(84c5e24.)*
- ~~**Suggestion**~~ **Done** — `factory/operations.py`: add `Workspace.of(run)`; `Workspace(run.workspace, run.target, run.branch, run.base_commit)` is spelled out four times here and in the driver and again in the tests. (S9.) *(84c5e24.)*
- ~~**Suggestion**~~ **Done** — `factory/operations.py`: choose one seam for replacing the launcher; five operations carry a `launcher=None` parameter that exists only for tests (61 `launcher=in_process(...)` call sites) while `test_cli.py` replaces `operations.launch` instead. (S9; explicit interfaces.) *(84c5e24.)*
- ~~**Suggestion**~~ **Done** — `factory/operations.py`: rename `request`'s `workflow` parameter so the module need not be imported twice (`workflow` and `flow`, lines 14–15); and give "how a run is described" (`run.outcome or run.state.replace("_", " ")`) one function, now written at 81, 149, 230, 241 and in `cli.py` 160, 171. (S9.) *(84c5e24.)*

### factory/store.py

- ~~**Warning**~~ **Done** — `factory/store.py`: settle on one way the schema changes; there are three now — a `VERSION` that refuses older homes, an `ADDED_SINCE` list whose column must also be written identically in `SCHEMA` (52 and 110), and a `DROP INDEX` statement left inside `SCHEMA` (67) — and none can widen a CHECK, which is why a new failure kind could not be recorded. A numbered list of migrations would be the one home. (S9; S3.) *(84c5e24.)*

### factory/workspace.py and factory/config.py

- ~~**Suggestion**~~ **Done** — `factory/workspace.py`: separate the two jobs its docstring admits to — the run's git checkout, and fingerprint/snapshot/restore of the factory's own files — and state the cache rule once (it is `CACHES` at line 14 and again by hand in `_files` at 137). (One job per module.) *(4a6810a.)*
- ~~**Suggestion**~~ **Done** — `factory/config.py`: write each target default once; `TargetConfig`'s field defaults and `DEFAULT_FACTORY_TOML` state the same seven values, and a test exists only to check that two of them still agree. (S9.) *(4a6810a.)*
- ~~**Suggestion**~~ **Done** — `factory/config.py`: move `head_commit` and `read_target_config`'s `git show` behind `workspace.py`; the data layer shells out to git while another module is named as the one that knows git. (Layers.) *(4a6810a.)*

### factory/speckit.py and factory/records.py

- ~~**Suggestion**~~ **Done** — `factory/speckit.py`: share one slug function with `records.slug`; `_specify` (100–101) repeats the same lower-case, hyphenate, trim-to-40 rule with four words instead of five, and the "drop the front matter" split is likewise written in both `speckit.py:128` and `agent.py:180`. (S9.) *(4a6810a.)*

### factory/cli.py

- ~~**Suggestion**~~ **Done** — `factory/cli.py`: share the `[run] words` parsing between `revise` and `answer` (115–116, 122–123) and the "Run N ended: outcome — reason" line printed in four places (130, 138, 144, 227). (S9.) *(4a6810a.)*

### prompts/

- ~~**Warning**~~ **Done** — `prompts/*.md`: generate the closing "End your reply with one JSON object…" block from each step's `envelope` instead of writing it by hand in all fourteen prompts; the shape is stated in the table, again in the prompt and again in `test_workflow.py`, and when the first two drift the agent is failed as malformed and a paid attempt is spent. (S9; S2: a stronger discrete layer.) *(0d917f8.)*
- ~~**Suggestion**~~ **Done** — `prompts/*.md`: make the repeated blocks fragments the driver appends, as it already does with `asking.md` — the "rules, in order of precedence" block (eleven prompts) and the "Spec kit, if this codebase uses it" block (eight) — keyed on the step having those inputs or a `speckit` entry; changing the precedence wording is an eleven-file edit today. (S9.) *(0d917f8.)*
- ~~**Suggestion**~~ **Done** — `prompts/write_tests.md`: state the proportion rule once; "each behaviour once, at the level where it lives; parametrise; reuse helpers" is written here, in `personas/test_writer.md` priorities 6–7 and in the refusal note in `checks.py:176–178`, in three wordings. (S9.) *(0d917f8.)*

### README.md

- ~~**Warning**~~ **Done** — `README.md`: bring the map back in line with the code, and test the parts that can be derived — the file table omits `sandbox.py`; the list of prompt inputs omits `run_kind`, `question`, `speckit_instructions` and `speckit_context`; "Seven rules" omits the question rule that `next_step` applies third; `test_docs.py` takes the command list from the contract rather than the parser, so a new command can be undocumented and pass. (S9: a reader can tell where a thing lives before opening a file.) *(this commit.)*

### tests/

- ~~**Warning**~~ **Done** — `tests/test_cycle.py`: move `script`, the `cycle` fixture, `record`, `names` and the scripted entries into `conftest.py` or a helpers module; eight other test files import them from this test module (the fixture by a `# noqa` import) and two import `tree` from `test_workspace.py`, so splitting or trimming this file breaks its neighbours. (Layers with explicit interfaces, applied to tests.) *(84c5e24.)*
- ~~**Warning**~~ **Done** — `tests/`: test each rule once, at the level where it lives; the routing rules (rework, attempt limit, timeout, agent error, guard) are asserted as pure functions in `test_workflow.py` and again as whole runs in `test_cycle.py` and again in `test_operations.py` (170–197); the test-running checks in `test_checks.py` and again in `test_cycle.py` (179–194, 247, 300); `changes_allowed` as a ten-row table in `test_step_shape.py` and again as five whole runs in `test_cycle.py:210` plus the tidy, spec kit and extending files. Keep one whole-run test per route to show the layers join. The tests are 4,600 lines to the factory's 3,100. (S9: once, at its level; proportionate.) *(5e7d5df.)*
- ~~**Warning**~~ **Done** — `tests/test_workflow.py`: stop restating the table; `TABLE` (28–40) and the inputs/envelopes dicts (53–70) are a second copy of `STEPS`, the persona map is copied again in `test_cycle.py:269` and twice in `test_speckit.py` (125–136, 163–167), so every table change is made in up to five places and the tests prove only that the copies agree — assert properties instead (different personas for tests, code and review; the reviewer may change nothing; every route resolves). (S9.) *(84c5e24.)*
- ~~**Suggestion**~~ **Done** — `tests/test_workflow.py`: make the single-case `next_step` tests one table of `(step, result, attempts) -> expected`; about ten tests here (85–181) and four in `test_engine.py` are variations of that one call. (S9; parametrised tests.) *(84c5e24.)*
- ~~**Suggestion**~~ **Done** — `tests/conftest.py`: give "write these files into the target and commit" and "request, then approve until it ends" one helper each; the first is rebuilt in `test_cycle.go`, `tidy`, `test_checks.make` and `test_speckit.with_constitution` although `make_target(extra_files=...)` exists, and the second in `cycle`, `tidy`, `to_the_end`, `finished` and `start`. (S9: reuse the helpers already there.) *(5e7d5df.)*
- ~~**Suggestion**~~ **Done** — `tests/test_cycle.py`: remove the assertions that cannot fail — `calls[1]["persona"] == calls[1]["persona"]` (424), a list compared with itself (497), `[...] * 0 +` in `test_operations.py:176` and `[:-0 or None]` in `test_speckit.py:207`; each reads as a check and checks nothing. (S9: brevity without obscurity.) *(5e7d5df.)*
- ~~**Suggestion**~~ **Done** — `tests/test_speckit.py`: split `test_prepare_runs_the_scripts…` (82–118, eight behaviours in one body) into a table over the commands plus the two revision cases; and likewise the multi-refusal tests in `test_operations.py:34` and `test_cycle.py:506`, where the first failure hides the rest. (Parametrised tests.) *(5e7d5df.)*
- ~~**Suggestion**~~ **Done** — `tests/test_extending.py`: replace the regex over source text (103–114), which already needs hand-written exceptions for `plan`, `baseline` and `test`, with a check that will not need a new exception for each step whose name is an ordinary word. (S9.) *(84c5e24.)*

### scripts/traceability.py

- ~~**Suggestion**~~ **Done** — `scripts/traceability.py`: make the S8 gate one mechanism; `conftest.py` enforces "every test has a marker" from collected tests while this script enforces "every requirement has a marker" by a regex over source text, which a marker in a comment or an uncollected file satisfies — a single pytest check over collected markers would do both. (S8; S9.) *(5e7d5df.)*

### Overall (2026-11-19)

The shape is sound and worth keeping: a table of steps, pure rules that read it, checks
registered by name, a general store, one adapter for the agent program, and effect modules
that decide nothing. Where it has worn is where features arrived quickly on top of that
shape — spec kit, questions, tidy runs, containment. Each added a second way of doing
something the design already had one way to do: two verdict mechanisms, three tables chosen
by an expression written three times, a question path whose rule sits in the driver, three
schema-change mechanisms, prompt blocks copied into each new prompt. The driver's
`run_step` is where most of this collected, and it is now the one place that contradicts
the README's claim that the rules live in one file. The tests carry the same history: they
are larger than the code, they restate the step table several times, and they assert most
rules at two or three levels. None of this is urgent, and none of it needs a redesign. The
order I would take it in: the single judging mechanism and failure-kind vocabulary first
(they unblock the rest), then `run_step`, then the generated prompt footer, then the tests.

## Closed 2026-12-10

- **Warning** — `tests/test_questions.py::test_measurements_the_operator_answers_do_not_use_up_a_steps_attempts` failed
  once in the whole suite (2026-12-04, 953 passed) and passes alone and with its file, with and without that day's
  `checks.py` change: a flaky test, likely timing under load. Find what it waits on.
  **Closed** by 914e26a (merged 7e2d8cd): an answered question was matched to its step by "no later than the step's end", milliseconds too early on a busy machine; now by the next step's start. Reproduced with a 10 ms delay; the test runs on an idle and a busy machine.
- **Warning** — `README.md` "A codebase that needs things installed" (about line 601): add `generate_command`, `generate_inputs` and `generate_outputs` beside `setup_command`; the plan check's note to give it to the builder was not taken, and the documenter cannot reach README.md. (S9: a reader can tell where a thing lives.)
  **Closed** by run `20261211-012620-dependency-docs`: README now lists the three generate settings beside setup.
- **Idea** (the operator, 2026-12-10: "Since there's new dependencies the docs for those should be made available";
  "would be a nice fix long term") — a codebase names reference docs for its dependencies in `.factory.toml`, and
  every step is given them. Agents cannot reach the web, and a dependency a run adds is not installed in its checkout
  until setup runs again, so run 217 had a hand-made `docs/reference/langgraph.md`, which its plan never named.
  **Closed** by run `20261211-012620-dependency-docs` (FR-179): `reference_docs` and `installed_path`, and setup run once before planning. Q573 a narrowed "every step" to the steps given `built_on` (the four dialogue steps, `write_tests`, `build`). This repo's own `.factory.toml` naming them is the operator's edit (hand-built).

## Closed 2026-12-11

- **Suggestion** — `factory/config.py` `read_target_config` (complexity 17): move the generate, `climbs_to`/`effort_climbs_to` and `readable_docs` checks into `_check_*` functions beside `_check_reference_paths` and `_check_red_command`, so it reads as read, convert, check; today half its checks are inline and half named. (Ideal: readable top to bottom.)
  **Done** by run 220 (`20261211-031645-tidy-after-219`): `_check_generate`, `_check_climbs` and `_check_readable_docs` hold the three checks, called in the same order; every message is unchanged.
- **Warning** — `factory/driver.py` `set_up_before_planning`: a lock file setup rewrites before planning stays uncommitted and lands in the next committing step's commit (write_tests'), contradicting README's "committed with the step that ran it"; commit it on its own after the `set_up` event, or say so in README. (Explicit interfaces: a commit says whose work it is.)
  **Done** by hand, 2026-12-11, at the operator's word ("Well finish the lock file then"): `set_up_before_planning` commits what setup wrote on its own, and README says so.
- **Suggestion** — `factory/workflows.py` and `factory/inputs.py`: rename the `built_on` input (e.g. `what_it_uses`) and register `_built_on` + `_dependencies` as a named function, not a lambda; the input now carries the codebase's own dependency docs too, so its name misleads every prompt that cites it. (Plan's entry; S9: a reader can tell where a thing lives.)
  **Done** by hand, 2026-12-11, at the operator's word ("Keep going"): renamed `what_it_uses` in `workflows.py` (by hand, hand-built), the six prompts and README; `_what_it_uses` is a named function.
- **Suggestion** — `factory/checks.py` `_set_up_then`: raise `SetupFailed` when `set_up`'s note is not empty instead of re-testing `done.timed_out or done.exit_code != 0`; "setup passed" is now decided in `set_up`, here, and by the driver reading `note == ""`. (S9: one home per rule.)
  **Done** by hand, 2026-12-11, at the operator's word ("Keep going"): `_set_up_then` raises on `set_up`'s note, so whether setup passed has one home.
- **Suggestion** — `tests/test_dependency_docs.py`: move the `framework` fixture from `tests/test_built_on.py` into `tests/conftest.py` instead of importing it from a test module with `# noqa`; the same pattern was closed once for `test_cycle.py`. (Layers with explicit interfaces, applied to tests.)
  **Done** by hand, 2026-12-11, at the operator's word ("Keep going"): renamed `what_it_uses` in `workflows.py` (by hand, hand-built), the six prompts and README; `_what_it_uses` is a named function.
- **Suggestion** — `factory/carrier.py`: give "put the run to the operator" one helper returning `WAIT` (`records.await_operator`, then `driver.tell`); the pair is written in `_following`'s measurement branch, `_lead` and `_waiting_for_answers`, beside `driver.wait_for_operator`. (S9.)
  **Closed** 2026-12-11, found already done when the orchestrator checked the backlog against the code: run 218 made `_put_to_operator`, and 2026-12-11's hand tidy gave `driver.tell` the title; `_waiting_for_answers` keeps its own wait-then-tell, as run 218's plan said.
- **Suggestion** — `factory/checks.py:498` `run_test_files`: use `checkout.touched_since_base()` in place of its own `files_changed_since_base() | dirty()`, the last copy of that expression. (S9; left by the plan.)
  **Closed** 2026-12-11, found already done when the orchestrator checked the backlog against the code: no copy of `files_changed_since_base() | dirty()` is left; `checks.py` uses `touched_since_base()` (lines 214, 588).
- **Suggestion** — `factory/checks.py` `lines_within_length` docstring (about line 230): "Documentation is not measured" is untrue for `specs/`; say the lines under `docs_paths` are not measured, as `_limits` now does.
  **Closed** 2026-12-11, found already done when the orchestrator checked the backlog against the code: the docstring now says what is under `docs_paths` is not measured, a specification included.
- **Warning** — a restart from main's head is recorded but the checkout does not move. Run 212 ended needs-me at
  `baseline`; the target's head had moved (25eeccf to ae99625); `factory resume` logged `restarted_from` 25eeccf →
  ae99625 and set `runs.base_commit` to ae99625, yet the run's branch afterwards (b121f2a, 476dad5, 4d110fa) has
  25eeccf as its parent and lacks ae99625. `recheck_plan` then found the plan stale and the dialogue wrote plan 2
  against ae99625 (copied into `.factory-main/`), but `baseline` ran on 25eeccf's code and failed the same way. Likely
  place: `Workspace.move_to` resets the checkout, and a later step (the re-plan's record commit, or `undo`) puts the
  branch back on its old tip. Pin with a test: resume a needs-me run that built nothing after the head moves; assert
  the checkout's HEAD contains the new head, and that `base_commit` and the checkout agree after the re-plan. The run
  was abandoned and requested again (the operator's "a"); fix between runs, never mid-run.
  *Seen 2026-12-11:* run 220 resumed after main moved, and its baseline ran on the new head (it passed, where the
  old head failed), so `move_to` holds when the plan is still current. The path in this warning, a stale plan that
  is re-planned, was not exercised; the warning stands until a test pins it.
  **Closed** by run `20261211-132723-restart-builds-on-head`: the cause was `driver.set_aside`, which put a re-planned checkout back to the last approval's commit, on the old head; it now goes back to the later of the last approval and the last restart. `move_to` was right.
- **Warning** — `factory/inputs.py` `_codebase_moved`: span from the first `restarted_from` event's `from` to the last one's `to`; now that resume can restart a run approval already restarted, `recheck_plan` is told only of the second move. (The plan check's note, not taken; FR-125.)
  **Closed** by run `20261211-132723-restart-builds-on-head`, with one difference: the span runs over the restarts since the last `agreed` event (`records.events_since`), not since the first restart, so a re-planned run is not told again of a move its new plan already read.
- **Warning** — `factory/operations.py` `_moved_since_approval`: take the step a moved run carries on at from `engine.after_wait("approve", dialogue_step, moved=True).step`, not `dialogue_step.on_moved` by hand; today approval routes through `engine` and resume restates the rule, so a change to it there leaves resume behind. (Layers: the route's one home is the engine.)
  **Closed** by run `20261211-132723-restart-builds-on-head`: done as written. `approve`'s `needed` set still names `step.on_moved`; that is a new entry in `docs/backlog.md`.
- **Warning** — `factory/carrier.py` `_entering`: a checkpoint a newer `langgraph-checkpoint` (uncapped, transitive) cannot read makes `get_state` raise, and every waiting run ends needs-me instead of being rebuilt; treat an unreadable checkpoint as missing, or have README say to delete `checkpoints.db` (and `-wal`, `-shm`) after any langgraph upgrade. (Coupling: a version bump must not break waiting runs.)
  **Done** by hand, 2026-12-11, at the operator's word ("a": checkpoints first): `_entering` treats a checkpoint it cannot read as missing, deletes the thread and rebuilds it from the records. Measured on langgraph 1.3.2 / langgraph-checkpoint 4.3.2: an unknown format raises `NotImplementedError`, damaged bytes `TypeError`, so any exception is caught. Pinned by two rows of `test_a_wait_never_runs_paid_work_again_with_its_checkpoint_kept_or_lost`.
- **Warning** — `factory/driver.py` `verify` (complexity 41): split it into one function per stage (guards, question, generator, own checks, smells), each returning a `StepResult` or None; `result` is reassigned in six places, and which failure wins depends on the order of the `if result.passed` blocks. (Ideal: readable top to bottom.)
  **Closed** by run `20261211-143033-generator-fails-cleanly`: `_generator`, `_guards`, `_question`, `_generated`, `_own_checks`, `_smells`; `verify` chains them with `or`.
- **Warning** — `factory/driver.py` `generate`: when a step may change a generate input but not `generate_outputs`, its next attempt in a row counts the earlier generated files as its own change and fails as a guard; take the generated files out of the step's own change. (Tidy left by the plan.)
  **Closed** by run `20261211-143033-generator-fails-cleanly`: `counted_from` merges the earlier attempt's `generated` event's `left` into the row's baseline; a hand edit still counts (ruling "a").
- **Warning** — `factory/driver.py` `generate`: a failed generator leaves what it half-wrote for the next attempt, which runs over it; undo the generator's own files when it fails. (Tidy left by the plan.)
  **Closed** by run `20261211-143033-generator-fails-cleanly`: `Workspace.contents`/`put_back`, the step's own edits kept as the agent left them.
- **Warning** — `factory/driver.py` `generate`: give the generator a time limit of its own instead of the step's whole `doing.timeout`, and have its timeout say "the generator" rather than `next_step`'s "the build step was stopped at its time limit". (Tidy left by the plan.)
  **Closed** by run `20261211-143033-generator-fails-cleanly`: `engine.GENERATE_TIMEOUT_SECONDS = 300` (Q577 "c"), a keyword default of `checks.run_generator`.
- **Suggestion** — `factory/driver.py`: compute `engine.reply_failure` once in `run_step` and pass it to `generate` and `verify`; today both call it, and `generate` re-derives "the step failed or asked" that `verify` also decides. (S9.)
  **Closed** by run `20261211-143033-generator-fails-cleanly`.
- **Suggestion** — `factory/driver.py` `generate`/`verify`: say "could not be contained" one way; the generator returns a `CheckResult` with `contained=None` that `verify` reads as a sentinel, while every other check raises `sandbox.Unavailable` caught in `verify`; let the generator's `Unavailable` reach the same `except`. (Explicit interfaces.)
  **Closed** by run `20261211-143033-generator-fails-cleanly`: `_uncontained`, the new failure kind `uncontained`.
- **Suggestion** — `factory/driver.py` `verify`: when `generated_inside` fails, put only the files outside `generate_outputs` in the `guard` event's `files`, as the check's note does; today it also lists files the generator was allowed to write. (Explicit interfaces.)
  **Closed** by run `20261211-143033-generator-fails-cleanly`: `checks.generated_outside`, shared by the check and the event.
- **Suggestion** — `factory/driver.py` `prompt`: put the `deleting` and `generating` fragments under one `if step.capabilities == "read+edit"`; the test is written twice, and a third writer-only fragment would add a third copy. (S9.)
  **Closed** by run `20261211-143033-generator-fails-cleanly`.
- **Suggestion** — `factory/checks.py` `run_generator`: return the finished `CheckResult` named `generate` (pass on exit 0, time-limit note, `_said` on failure), so turning a command into an outcome has its one home in checks.py and `driver.generate` keeps only when it runs and `context.generated`. (S9; layers.)
  **Closed** by run `20261211-143033-generator-fails-cleanly` (hand-built, on main before approval).
- **Warning** — `factory/engine.py` `next_step`: a `generate` failure on a build whose verdict is `test_defect` follows `build`'s route to `mend_tests`, handing the test writer a generator failure it cannot fix; do not apply the verdict route when the failed check is `generate`. (Layers.)
  **Closed** by run `20261211-143033-generator-fails-cleanly` (hand-built, on main before approval).
- **Suggestion** — `factory/engine.py` `next_step`: give a check that could not be contained its own reason instead of "the agent program failed during the X step", which both the generator and verify's existing check-unavailable path get. (Explicit interfaces.)
  **Closed** by run `20261211-143033-generator-fails-cleanly` (hand-built, on main before approval): the `uncontained` branch.
- **Suggestion** — `factory/config.py` `read_target_config`: derive the tuple-conversion list from the `TargetConfig` fields typed `tuple` instead of a hand-kept list of names; each new list setting must be added in two places, and a missing one is silently left a list. (S9.)
  **Closed** by run `20261211-155945-backlog-tidies`: `config.TUPLES`, matched on `typing.get_origin(s.type) or s.type`.
- **Warning** — `prompts/dialogue_planner.md` and `personas/planner.md` priority 9: say "goes to the operator" without the number "two rounds"; the count lives in `dialogue.STUCK_AFTER` (and is one for an attempt limit of 1), so changing it means editing two prose files and the phrase pinned in `tests/test_what_agents_are_told.py`. (Explicit interfaces; the architect's note in the dialogue, not taken.)
  **Closed** by run `20261211-155945-backlog-tidies`: "one the agents keep raising goes to the operator"; the count is now `engine.STUCK_AFTER`.
- **Suggestion** — `prompts/dialogue_planner.md` "What to do": delete the old "A blocking point you settle: take it, or decline it … A note you may take or leave; one you leave, decline …" sentences, which the new "taken or declined in one line" sentence now says, and rewrap the line, which runs past 120. (S9.)
  **Closed** by run `20261211-155945-backlog-tidies`.
- **Suggestion** — `factory/dialogue.py` `close_round` (complexity 20): extract the rounds-in-a-row loop as a named function and name `stuck_after = min(run.attempt_limit, STUCK_AFTER)` (line 57 is now over 120); the rest is a flat sequence and reads fine. (Ideal: readable top to bottom.)
  **Closed** by run `20261211-155945-backlog-tidies`: `_points_in_a_row`; the cap moved into `engine.round_outcome`. It scores 17, a flat sequence, left as is.
- **Suggestion** — `factory/config.py` `TargetConfig`: give "readability is measured" (a `readability_command` and a `readability_report`) one home as a property, used by `inputs.py`'s limits (line 79) and, at the operator's edit, `checks.py:633`; today the condition is written in both, so the prompt can name a limit the check does not measure. (S9.)
  **Closed** by run `20261211-155945-backlog-tidies`: `TargetConfig.readability_measured`.
- **Suggestion** — `factory/engine.py` `round_outcome`: take the stuck cap (`min(attempt_limit, 2)`) into the rule itself, so `dialogue.close_round` passes the attempt limit and the stuck rule has one home; today half of it is in `dialogue.py`. (Layers.)
  **Closed** by run `20261211-155945-backlog-tidies` (hand-built, on main before approval).
- **Suggestion** — `.factory.toml` (hand-built): decide whether `specs/` (whose FR lines run long by convention) should be unmeasured by `lines_within_length`; today every FR line is a line-length smell. (Plan's note.)
  **Closed** by run `20261211-155945-backlog-tidies` with no change: the operator's "a", 2026-12-11, keep measuring; the noise stays.
- **Warning** — `README.md` line 744 and FR-101 (`specs/001-near-loop-factory/spec.md:282`): replace "documentation is not" measured with "lines under the documentation paths are not", and add the complexity limit to what `limits` tells the writers; both now contradict `_limits` (the plan check's notes, not taken). (S9.)
  **Closed** by run `20261211-155945-backlog-tidies`.
- **Suggestion** — `tests/test_tuning.py` `test_points_still_blocking_after_the_attempt_limit_are_put_to_the_asker_as_before`: delete it; its case (attempt limit 2) is a row of `tests/test_dialogue.py`'s parametrised stuck test, and its name no longer describes the rule. (S9: each behaviour tested once.)
  **Closed** by run `20261211-155945-backlog-tidies`.
- **Suggestion** — `factory/operations.py`: name "the state a step implies" once (`_state_at(step, steps)`), used by `_launch_at` and `resume`; `resume` re-reads the table after a restart only to compute the state `_launch_at` then computes again. (S9.)
  **Closed** by run `20261211-155945-backlog-tidies`: `_state_at(run, step)`, both callers holding a run.
- **Suggestion** — `factory/inputs.py` `fill`: let a step's entry name inputs that are not Markdown (raw check output such as `{{failure}}`) so `outline.nested` leaves them as they are; today every unfenced input is rewritten and nothing can opt out. (S7: name where a derived behaviour is overridden.)
  **Closed** by run `20261211-155945-backlog-tidies`, named by input rather than by step: `inputs.VERBATIM` (`failure`, `probe_output`, `diff`), which a caller extends with `fill(..., verbatim=(*VERBATIM, ...))`.
- **Suggestion** — `factory/run_record.py` `render`: nest the approved plan under `## The approved plan` with `outline.nested`, as `inputs.fill` now does; the run's record file still has the outline break FR-173 fixed in prompts. (S9; tidy left by the plan.)
  **Closed** by run `20261211-155945-backlog-tidies`.
- **Suggestion** — `factory/cli.py` `watch`: say, or refuse, when `factory watch <id>` names a queued run, which still waits until it starts and ends. (Tidy left by the plan.)
  **Closed** by run `20261211-155945-backlog-tidies`: it says so, with its place in line and what holds it (FR-173 amended).
- **Warning** — `prompts/review.md` and `prompts/converge.md` "Acceptance scenarios": the four reading rules are written twice and nothing checks they match; when converge routes a weak Then step to mend_tests (the orchestrator's follow-up), move them into one fragment, `prompts/scenarios.md`, attached by `driver.prompt` to both final reviews, leaving each prompt only its outcome. (S9: one home.)
  **Closed** by run `20261211-155945-backlog-tidies`: `prompts/fragments/scenarios.md`, attached to a step whose entry lists `hand_built`.
- **Suggestion** — `prompts/review.md` and `prompts/converge.md` "Acceptance scenarios": pass the hand-built list as an input filled from `TargetConfig.hand_built` instead of telling the reviewer to read the `hand_built` key of `.factory.toml`, so the setting's name and file live only in `factory/config.py` and drop "If there is no `.factory.toml`", a case `read_target_config` already refuses. (Coupling; the operator chose reading the file, Q492 "a", so for the operator to take or leave.)
  **Closed** by run `20261211-155945-backlog-tidies`: the operator's "b", 2026-12-11, reversing Q492 "a"; the `hand_built` input (FR-175 amended).
- **Suggestion** — `factory/carrier.py` `_step`: record the question with `measure=result.failed_check.name == "measure"`, the value `engine.next_step` reads, instead of calling `engine.asks_to_measure(envelope)` a second time after `driver.verify` did. (S9: one home per rule; the architect's note on the plan, not taken.)
  **Closed** by run `20261211-155945-backlog-tidies`.
- **Suggestion** — `factory/carrier.py` `carry`: delete the run's checkpoint thread from `checkpoints.db` when its graph reaches END (and the old thread when a restart changes `base_commit`), so the cache holds only live runs; measure LangGraph's thread deletion first. (Tidy left by the plan.)
  **Closed** by run `20261211-155945-backlog-tidies`: both deleted (FR-178 amended); a stopped or abandoned run ends outside the graph, so its thread stays.
- **Suggestion** — `factory/cli.py:256-257`: tell a measurement from a question by the open question's recorded `measure` flag, not by re-reading the last step's checks, now that the carrier records the flag. (S9: one home; left by the plan.)
  **Closed** by run `20261211-155945-backlog-tidies`.
- **Warning** — `factory/operations.py` `approve` (line 357): build `needed` as `{step.name, engine.after_wait("approve", step, moved=True).step}` instead of naming `step.on_moved` by hand, so the engine is the only place that knows the moved route; `_moved_since_approval` now asks the engine and approve still does not. (Layers: the route's one home; the architect's note on the plan, not taken.)
  **Closed** by run `20261211-155945-backlog-tidies` with no change: already done, merged as 6b12265 (2026-12-11).
- **Suggestion** — `factory/driver.py` `set_aside`: take `back_to` from the latest `approved` or `restarted_from` event (its `commit` or `to`), one rule in place of a two-query conditional and a comment about a case that cannot happen; today it silently depends on `approve` writing `approved` after `_restart_if_moved`. (Ideal: readable top to bottom; S9.)
  **Closed** by run `20261211-155945-backlog-tidies`.
- **Warning** — `factory/driver.py` `set_aside`: on the resume path it moves only the run's own record commit onto an `-aside-N` branch, leaving a side branch with nothing built on it; skip the side branch when nothing but the record was committed since `back_to`. (Tidy left by the plan.)
  **Closed** by run `20261211-155945-backlog-tidies`: `Workspace.touched_since`.
- **Suggestion** — `tests/conftest.py`: add one `section(text, heading)` helper (up to the next `## `) and use it in `tests/test_dialogue.py` `told_at_the_last_recheck` and `tests/test_cycle.py:436`; the new helper names the heading that follows in `prompts/recheck_plan.md`, so reordering the prompt changes what the test reads. (S9: one home.)
  **Closed** by run `20261211-155945-backlog-tidies`.
- **Suggestion** — `factory/store.py`: the `steps.failure` CHECK spells out `engine.FAILURES` a second time, and each new failure kind needs a migration; derive it, or say why not. (S9: one home; the plan's entry.)
  **Closed** by run `20261211-155945-backlog-tidies`: said why not, above `_v9` (a migration is the schema at its version; `tests/test_store.py` checks the two match).
- **Warning** — `factory/store.py` `_v4`–`_v9`: give "remake a table to widen a CHECK" one helper, `_widen(db, table, old, new, indexes)`, that raises when `old` is not in the table's SQL; the recipe is copied six times, the copies already disagree on the quoted name (`_v4`–`_v7` vs `_v8`–`_v9`), and a `replace` that matches nothing leaves the CHECK unwidened silently, to fail mid-run at the first record of the new value. (S9; ideal: loud over silent.)
  **Closed** by run `20261211-155945-backlog-tidies`.
- **Warning** — `factory/engine.py` `next_step`: test `uncontained` before the advisory branch (line 280), so an advisory step whose check could not be contained ends needs-me instead of going on with nothing said. (The architect's note on the plan; ideal: loud over silent.)
  **Closed** by run `20261211-155945-backlog-tidies` (hand-built, on main before approval).
- **Suggestion** — `factory/engine.py` `failed`/`next_step`: let a timed-out check's note name its own limit and have `next_step` read the note for every check timeout, so `driver._generated` can call `engine.failed` instead of restating its timeout-or-check rule, and `next_step` loses its `_failed_on(result, GENERATOR)` special case. (S9: one home per rule.)
  **Closed** by run `20261211-155945-backlog-tidies` (hand-built, on main before approval): `checks._unfinished`; the generator keeps its own wording, a new entry in `docs/backlog.md`.
- **Suggestion** — `factory/driver.py` `prompt` docstring (line 254): rewrap it, now past 120 characters. (Line length.)
  **Closed** by hand at merge, 2026-12-11 (the operator's "Yes" to rewrapping it).
- **Idea** (the operator, 2026-12-11) — a setting for where a codebase's factory artifacts are kept (its run records,
  retros and backlog), which may be outside the codebase, so a public repository need not carry them; today run
  records are fixed at `docs/runs/` (`run_record.py`) and travel on the run's branch. Then one change moves this
  codebase's `docs/` working files there and points the setting at it (his words: "then we can make one change
  where we move the folder and configure it to look at that").
  **Declined** by the operator, 2026-12-14: steps write the retro and the backlog inside the sandbox, and the guard, undo and commits all work through git on the
  checkout; mounting a folder outside it would need its own undo. His words: "Seems more trouble than it's worth I
  think we should keep the docs where they are then". The leak it guarded against is checked at merge instead (orchestrator/playbook.md).
- **Warning** — `factory/workflows.py` (hand-built) `plan`: the plain planner of change and tidy runs has no `edits` key or `plan_edits_allowed` check, so a plan without a dialogue can still give the build a hand-built file that its guard undoes (run 240's kink). (S2; FR-184.)
  **Closed** by hand, 2026-12-14 (the operator's "Do b by hand"): both planners carry `edits`, are checked by `plan_edits_allowed`, and are told the `untouchable` files up front.
- **Suggestion** — `factory/workflows.py` (hand-built) `dialogue_planner`: give it the `hand_built` paths as an input, so it does not learn them by spending a round sent back by `plan_edits_allowed` (mind driver.py:262's scenarios fragment). (S2.)
  **Closed** by hand, 2026-12-14 (the operator's "Do b by hand"): both planners carry `edits`, are checked by `plan_edits_allowed`, and are told the `untouchable` files up front.
- **Idea** (the operator's "A", 2026-12-03, after run 202) — a mechanical answer to FR-177's question: after the build, the factory breaks the behaviour a new test claims to prove (a mutation of the change's own lines, or of a prompt's required wording) and requires that test to fail; a test that still passes is sent back. FR-177's prompts alone did not make the writer or the review apply the question (run 202's retro). Design after run 203, on real work.
  **Closed** by run `20261214-120110-tests-survive-breaks` (FR-185), as a smell under the operator's "A" of 2026-12-14: a survivor is recorded, not sent back; whether it should is a new "To decide" entry.
- **Idea** — `tomfactory` with no arguments opens Claude Code as the coordinator, with `/factory` and the playbook
  loaded (`claude --plugin-dir orchestrator --agent coordinator`, or `--append-system-prompt-file`), on the
  subscription, no API key. The playbook keeps only what holds for any operator and says: if
  `~/.tomfactory/operator.md` exists, read it too, and it wins. An operator's own rules (how to talk to them, names
  that must never reach a public repo) live there, outside the repository; the "How to talk to him" section moves
  out of the playbook into it. Fits several operators sharing one factory.
  **Closed** by run `20261217-004935-coordinator-command` (FR-186): a first prompt (`claude -- <prompt>`), not a plugin or system prompt, per the ask.

## Closed by hand, 2026-12-17

- **Warning** — closed by FR-187 (`test_files`): the cause was a helper the run's tests start, given to the red
  command by name. `factory/checks.py` (hand-built) `try_breaks`: on run 246 (a target's second slice; its tests are
  pytest-bdd scenarios and plain parametrised tests, its report JUnit XML) all 16 breaks "proved nothing", each "the
  test report names no such test", including plain functions such as a parametrised table test; the step took 0.2
  minutes. On the same target's run 245 the same kind of tests were named and 13 of 13 breaks were caught. So the
  report was read but held none of the tests asked for: find which (the red command's `{paths}`, the report's path
  or its test names), make a report that names none of the asked tests a failure of the step rather than a smell
  of "proved nothing", and add the case to its tests.

- **Suggestion** — `tests/test_coordinator.py`: drop its own `flat`/`between` and use `tests/conftest.py` `section(text, heading)` for the playbook and README sections, as the 2026-12-11 tidy did for the other tests; `between` names the heading that follows, so reordering the playbook changes what the test reads. (S9: one home; the 2026-12-11 tidy.)
  **Closed** by hand on `hand/one-section-helper`, after run 244's merge: the playbook and README checks use
  `section`, and `flat` only evens out whitespace. Each still fails on the text before run 244.

## Closed by run 20261218-114044-two-warnings

- **Warning** — `factory/driver.py` `_smells`: smells run unguarded against `sandbox.Unavailable` (`readable` and `shapes` too); guard them in one place, as FR-185's check now does for itself only. (Layers: one home for the guard.)
  **Closed** by run `20261218-114044-two-warnings`: `_smells` reports a refused smell as not run, through `_not_run`, and the rest still run; taking out `tests_caught_breaks`'s own guard is left for the operator at merge (a new entry).
- **Warning** — `tests/test_store.py` `test_reads_in_a_snapshot_see_one_moment_even_read_only_and_a_snapshot_and_a_transaction_join`:
  run 255's break check found it still passes with `snapshot()` opening `BEGIN IMMEDIATE` (a write lock) instead of
  `BEGIN`; make it fail then, e.g. a second connection that writes while a snapshot is open must not be blocked.
  **Closed** by run `20261218-114044-two-warnings`: split into `test_a_snapshot_sees_one_moment_and_takes_no_write_lock_read_only_or_not` (parametrised; the writable holder blocks `gw.update` under `BEGIN IMMEDIATE`) and `test_a_snapshot_and_a_transaction_join`.

## Closed by hand, 2026-12-18

- ~~**Warning**~~ **Done** — `factory/checks.py` (hand-built) `tests_caught_breaks`: take out its `try/except sandbox.Unavailable` and the comment "a smell is not guarded by the driver as a check is", leaving only `tried = [...]`; `driver._smells` now guards every smell, so the comment is false and the guard is a second home. (S9: one home.)
  **Done** by hand after run 257's merge, at the operator's word ("Merge"): the guard and its comment are gone;
  a smell whose sandbox is unavailable is now reported by `driver._smells` (FR-107).

- **To do (his "A")** — converge sends a weak Then step (FR-175) to `mend_tests` instead of only reporting it; a hand-built change to `factory/engine.py` and `factory/workflows.py`, and FR-059 amended to name the route.
  **Done** by hand on `hand/survivors-send-back`, at the operator's "A" (2026-12-18): a survivor goes to `strengthen_tests` once, a weak Then step in converge too (`weak_then`), and a skip proves nothing.

- **To decide** (the operator's "A", 2026-12-14) — after a few runs of FR-185, judge how fair the breaks are and whether a survivor of `tests_caught_breaks` should send work back.
  **Done** by hand on `hand/survivors-send-back`, at the operator's "A" (2026-12-18): a survivor goes to `strengthen_tests` once, a weak Then step in converge too (`weak_then`), and a skip proves nothing.

- **Suggestion** — `factory/checks.py` (hand-built) `_judged_break`: a test skipped under its break counts as caught, because `_cases` treats a skip as not held; count a skip as unproven instead. (FR-107: the smell should not be flattered.)
  **Done** by hand on `hand/survivors-send-back`, at the operator's "A" (2026-12-18): a survivor goes to `strengthen_tests` once, a weak Then step in converge too (`weak_then`), and a skip proves nothing.

## The workbench's, before it joined this codebase (2026-12-18)

Entries moved from `docs/backlog.md`, each with the run that answered it.

- Warning: `workbench/web.py` `_files` sends `dataclasses.asdict(folder)`, so `review.Folder`/`TreeFile` field names (and `Change` being a `StrEnum`) are the API; build the tree's JSON explicitly in `web.py`, as `_runs` does. (Answered by 20261217-031611-talking-to-the-coordinator.)
- Suggestion: write the JSON API (routes, keys, error shape) into `requirements/specification.md`; today it lives only in `web.py` and `page.html`, and a second client is planned. (Answered by 20261217-031611-talking-to-the-coordinator: WB-16.)
- Suggestion: when the codebase-reading slice comes, lift `folder_tree` out of `workbench/review.py` into its own module keyed by path, so the run's tree and the codebase's tree share one builder and one JSON shape. (Answered by 20261217-110559-reading-the-codebase: `workbench/tree.py`.)
- When the coordinator ends before its reply's `result` (a crash or a kill), the conversation stays "still replying" until the workbench restarts; say so on the page and let the next message start a coordinator again. (Answered by 20261217-110559-reading-the-codebase: WB-22.)
- Suggestion: `workbench/page.html` `drawEntry` draws any unknown `kind` as a reply; name `case "reply"` and skip unknown kinds, so a new entry kind (tool results, coordinator errors) does not show as `undefined`. (Answered by 20261217-110559-reading-the-codebase.)
- Rendering a plan's markdown as markdown, safely, rather than as text. (Answered by 20261217-125438-styling: marked, cleaned by DOMPurify into DOM nodes, with a Source toggle.)
- Suggestion: `workbench/page.html` `#message button` hard-codes `color: #fff`, which is faint on the dark theme's `#60a5fa`; add an `--on-accent` colour to both themes. (Answered by 20261217-132224-viewer-palette: `--on-accent` in both themes.)
- Showing when a run and each step started and ended. (Answered in part by 20261217-134603-run-details: the run's start and length; "Showing when each step started and ended" stays.)
- Suggestion: `workbench/factory.py` `_story_from`, `_smells_found` and `_waiting_from` hold WB-25's rules (newest first, which checks are smells, the words' fallback) while `story.py` holds the rest; keep factory.py to translating keys and move the rules into `story.py`. (Answered in part by 20261217-134603-run-details: the smell rule is `Step.smells`; newest-first and the waiting words' fallback stay.)
- Suggestion: `workbench/page.html` shows a run's length with `duration` ("3m 05s") but a step's with `stepSeconds` ("30.0", no unit), in the table and the Step tab's Took; use `duration` for both. (Answered by 20261217-143449-polish: `stepDuration` calls `duration`.)
- Suggestion: `workbench/page.html` formats a cost as `$${x.toFixed(2)}` in both `stepCost` and `drawEntry`'s reply; give WB-15's money format one `dollars(amount)` helper. (Answered by 20261217-163221-costs-page: `dollars`.)

## Closed by hand, 2026-12-18 (the workbench joins)

- ~~**Future, not now**~~ **Done** — "somehow merge the workbench and factory into one so it can be installed as one." Today they
  are two codebases joined by `tomfactory --web` and the factory's read-only commands (`status`, `show`, `costs`).
  **Done** by hand on `hand/workbench-in`, at the operator's "a" four times (2026-12-18): one commit, the old
  repository kept as the archive; its requirements renamed WB-n; the workbench still reads the factory through its
  `--json --read-only` commands; one `uv tool install --editable .` installs both commands.

## Closed by run 20261218-160207-codebase-runs

- Choosing runs older than the factory's default 10 (`--limit`). (Answered by 20261218-160207-codebase-runs: each codebase's Runs page lists every run on it (WB-31, FR-190), and any run opens by its id through `show`.)
- `workbench/story.py` `Stories.story` repeats `Review._run`'s lookup among the recent runs; give `Factory` one `recent_run(id)` that both use. (Answered by 20261218-160207-codebase-runs: both use `Factory.run(id)`, through `show`; `_require_recent` is gone.)
- A run in the costs table older than the factory's recent runs opens to WB-6's 404 in the story; goes with "Choosing runs older than the factory's default 10 (`--limit`)". (Answered by 20261218-160207-codebase-runs: WB-6 now refuses only a run the factory does not hold.)
- Warning: `workbench/web.py` `_run_cost_json` takes `created_at.date()`, which is the UTC day only because the factory writes a trailing `Z`; give `RunCost` a `day` property in `costs.py` that converts to UTC first, so WB-29's rule lives in the domain and survives an offset in the factory's timestamps. (Answered by 20261218-160207-codebase-runs: `web.py` `_day_json` converts to UTC first and is the one home of a run's day for WB-29 and WB-31; the plan kept it in the web layer as formatting.)

## Closed by run 20261218-182936-first-look

- A run in the run list shows its state as a 'still going' badge; telling a run that waits for the operator apart there needs `/api/runs` to say so (the story already does, from `waiting`). (Answered by 20261218-182936-first-look: `/api/runs` gives `waiting` and `stands`, and the badge says what the run waits for (WB-3).)

## Closed by run 20261220-131144-workbench-read-and-arrange

- **Working indicator** — the conversation shows nothing while the coordinator works on a reply; show that it is. (Answered by 20261220-131144-workbench-read-and-arrange: `#working`, WB-36.)
- **Markdown in the conversation** — the coordinator's replies show as raw text in a narrow column. (Answered by 20261220-131144-workbench-read-and-arrange: replies and the reply being written are rendered with a Source toggle, WB-37.)
- **Pane states** (replaces his first "resize the width" wording; clarified the same day) — side panes normal, maximised or collapsed; the centre normal or maximised; rails with names; remembered; no dragging. (Answered by 20261220-131144-workbench-read-and-arrange: WB-33, WB-34.)
- **File tree** — folders collapse; a large codebase's tree is overwhelming open in full. (Answered by 20261220-131144-workbench-read-and-arrange: `<details>` folders, a codebase's folded, WB-35.)
- **Total cost first** — his words: "when viewing a run the first section should include total cost". (Answered by 20261220-131144-workbench-read-and-arrange: `run.cost_usd` in the story, shown first as `Cost` or `Cost so far`, WB-38.)

## Closed by run 20261221-215342-quick-breaks

- **Bug** — converge's rework route never ran: `Rework("build", at_most=2, then="retro")` counts every build attempt (`engine._taken` reads `attempts["build"]`), and the build had already run three times, so converge's verdict `rework` with real unbuilt work went straight to retro and the run ended accepted. (Answered by 20261221-215342-quick-breaks: `Rework(..., at_most=1, new_work=True)` counts converge's own send-backs, and the build's attempts count afresh from it, FR-059, FR-105.)
- **Suggestion** — `try_breaks` runs every test file of the run for each break, to keep FR-194's credit: 67 breaks took 261 minutes, then 29 more took 112. (Answered by 20261221-215342-quick-breaks: a break runs its own test's file and the scenario glue, every run test file where either cannot be told, `checks.break_test_files`, FR-185.)

## Closed by run 20261224-203903-small-fixes-from-use

- **Tidy** — converge's `weak_then` (`Rework("strengthen_tests", at_most=1)`, `factory/workflows.py`) is not taken when `check_survivors` already sent the run to `strengthen_tests`; decide whether it should be `new_work`. (The plan's tidy.) (Answered by the hand-built part at a2ed6e0: both converge routes count their own send-backs; guarded by 20261224-203903-small-fixes-from-use.)
- **Tidy** — `rework_at_most` on converge sets two caps with different counts (send-backs for `rework`, runs for `weak_then`, `workflows.overridden`); decide whether to set them apart. (The plan's tidy; explicit interfaces.) (Answered by the hand-built part at a2ed6e0: both caps now count send-backs; closed by 20261224-203903-small-fixes-from-use.)
- The documenter's first search over the whole repo came back "too large to use", because the changelog and the run records name everything; it then narrowed to current-state docs, and the step passed, but the operator read the line as the step giving up. Give the document step's searches the history files to leave out from the start (the changelog's released entries, `docs/runs/`, `docs/retros/`, backlog-done), so its first search is usable. (Answered by 20261224-203903-small-fixes-from-use: "### Searching" in `prompts/fragments/true_docs.md`.)
- The documenter ends its log with "Here is the account for the operator." and nothing follows in the step's view: the account goes into the run record's "Sprint review", written only when the run ends, so mid-run it reads as a sentence cut off. Show the account in the step's view (and the workbench), or have the agent not announce it. (Answered by 20261224-203903-small-fixes-from-use: step_end carries the `account`, printed by `cli.event_line`; the workbench already showed `produced.summary`.)
- The orchestrator, 2026-12-23 (seen in use): a plan's "notes raised, not taken" can only reach the build through another dialogue round, since `factory note` reaches only planning speakers. A small correctness note (a test precision, a label clash) then costs a full revise (about $2-4 each time). Let an agreed plan carry the operator's chosen notes into the build without re-planning, e.g. `factory agree --take <note ids>`, appended to the plan as taken notes the test writer and builder read. (Answered by 20261224-203903-small-fixes-from-use: `factory agree --take <number>`; the version read is `superseded`.)
- The orchestrator, 2026-12-23 (seen in use): converge's `weak_then` route is `Rework("strengthen_tests", at_most=1)`, and `at_most` counts the step's runs, not the route's own send-backs. A run whose break-hunting had already sent one survivor to `strengthen_tests` reached converge with three Then steps that asserted less than their sentences, and none was strengthened: the findings went to the sprint review for the orchestrator to fix by hand. Count converge's send-back on its own (as `new_work` does for the build's), so each route gets its once. (Answered by the hand-built part at a2ed6e0; guarded by scenario 1 of `a-run-ends-saying-what-it-left.feature` in 20261224-203903-small-fixes-from-use.)
- The orchestrator, 2026-12-23: a run reported "accepted" while its converge step's verdict was "failed": a route ran out (the case above) and the findings went to the review, but the status line reads as if nothing was found. Name it in the end line ("accepted, with converge's findings left for the merge") so the operator does not take it as clean. (Answered by 20261224-203903-small-fixes-from-use: `Run.left`, the `left` event, and `engine._accepted_reason`.)

## Done by hand, 2026-12-24 (after run 290 was rejected by it)

- **Warning** — `tests/workbench/conftest.py` `SCENARIOS` and its collection hook: move them to `tests/conftest.py`, beside the S8 marker check, then drop the second `@pytest.mark.fr` on the six scenario tests in `tests/test_keeping_the_docs_true.py`; the factory's own FR markers now live in the workbench's conftest, so separating the two breaks them. (Layers; S9: one home.) Done: the table and its hook moved to `tests/scenario_requirements.py`, which `tests/conftest.py`'s S8 gate calls first, so a glue file run alone (as a break is tried on it) is marked; run 290's breaks all proved nothing for want of it. The second markers were left as they are.

## Closed by run 20261225-013454-signing-off-scenarios-2

- The operator, 2026-12-23: "the operator needs to sign off on the scenario/feature": (1) scenarios a dialogue drafts are shown to the operator on their own and wait for sign-off before they are committed and the plan approved (today the orchestrator relays them). (Answered in part by 20261225-013454-signing-off-scenarios-2: `factory scenarios` and `factory sign-off`, records beside each feature, and the gate at request, queued start and restart, FR-202 to FR-204; change (2), building scenario by scenario, stays in the backlog.)

## Done by hand at run 291's merge, 2026-12-25

- **Warning** — `factory/feature_markdown.py`: an outline's `<name>` placeholders are passed into the Markdown raw, and a CommonMark viewer reads them as HTML tags and hides them, so the operator can sign off a step whose placeholders they never saw; escape `<`, `>` (and `*`, `_`) in step, row and description text, or set steps in code spans. (Constitution II: what was shown must be what was read.) Done: placeholders are set in code spans (`feature_markdown.PLACEHOLDER`), with a renderer row; `*` and `_` are left as they are.

## Closed by run 20261225-125242-one-scenario-at-a-time-2

- The operator, 2026-12-23: "one scenario per run. small steps that can be confirmed matching the executable spec", and "the operator needs to sign off on the scenario/feature". Today a run writes every test, runs one red, builds everything, then runs green. Left to design with the operator (the sign-off half, change (1), was answered by 20261225-013454-signing-off-scenarios-2): (2) the build works scenario by scenario: the plan stays one per feature (planning is the costly, aligning part), then for each scenario in order its tests, its red, its build, its green and a commit, so a step that goes wrong is found while it is small. The reviews (breaks, architect, review) may stay once per run. (Change (2) answered by 20261225-125242-one-scenario-at-a-time-2, on Part A's hand-built rules (merges ce46d32, dd9d03c): FR-205, `records.building`, `counting_starts` and `scenario_turns`, the `scenario` input, per-scenario commits and the record's table; FR-109 amended.)

## Done by hand at run 293's merge, 2026-12-25

- **Warning** — `factory/records.py` `FAILING_FROM = "red"` names a step outside the engine, beside its siblings `engine.KNOWN_TESTS_FROM` and `GREEN_FROM`; move it there (hand-built: the orchestrator), so renaming a step stays one edit. (Coupling; one home.) Done: `FAILING_FROM` is in `factory/engine.py` beside `GREEN_FROM`; records imports it.

## Closed by run 20261225-155209-steps-and-drivers

- The operator, 2026-12-23, with the two changes above (not later): a target's scenario glue as layers (scenarios in domain words; a shared step vocabulary; drivers that reach the system through the library or over HTTP), so a scenario survives a rewrite of what it tests and one scenario can run through more than one door. Factory side: the dialogue drafts scenarios in domain words, the test writer writes steps through the target's step vocabulary and drivers (adding to them, never around them), and the architect flags a step that reaches the system directly. (The test-writer and checking part answered by 20261225-155209-steps-and-drivers: FR-206, `step_vocabulary`, `drivers`, `glue_check`, the `glue_layers` input, the `glue_through_drivers` check and the `glue_past_drivers` smell. "The dialogue drafts scenarios in domain words" stays in `docs/backlog.md` as its own entry.)

## Closed by hand after run 20261225-155209-steps-and-drivers (2026-12-25)

One home each: `config.TargetConfig.glue_mode` decides warn or refuse for the gate and the test writer; `glue.layers` and `glue.layers_named` say whether and where; `glue._called_name` reads a decorator's or call's name.

- **Warning** — warn-versus-refuse is decided twice: `checks._glue_reached` (anything but warn refuses) and `inputs._glue_layers` (`== GLUE_WARN` else "sent back"); give `config` one `glue_refuses(settings)` both call, so a third mode or a changed fail-safe cannot leave the prompt promising what the gate does not do (hand-built half: the orchestrator). (S9: one home; S7.)
- **Suggestion** — `checks._glue_said` and `inputs._glue_layers` each spell `", ".join(settings.step_vocabulary) or "none named"` for both settings, and `glue.reaching_past` and `inputs._glue_layers` each work out "names either"; give `glue` `layers(settings)` and `where(settings)` and call them from all three. (S9: one home.)
- **Suggestion** — `factory/glue.py` reads "the name a decorator or call names" three times (`decorated_by`, `_step_word`, `is_glue`'s call test); one `_called_name(node)` helper keeps pytest-bdd's decorator shapes in one place. (S9: one home; coupling to pytest-bdd.)

## Closed by run 20261225-184118-glue-move-1

- Suggestion: `tests/workbench/test_reading_the_codebase.py` imports `ask`, `answered`, `shown_paths` and `snapshot` from the test module `test_reading_a_runs_changes.py`; move them into a helper beside `tests/talking.py` so one scenario module's glue is not another's API. (Answered by 20261225-184118-glue-move-1: `ask`, `answered` and `shown_paths` are in `tests/drivers/workbench/asking.py`, `snapshot` in `tests/drivers/workbench/codebase.py`.)
- Suggestion: `tests/workbench/test_*` browser modules each import the `served` fixture by name (`# noqa: F401`) and repeat the `the workbench is started … "s3cret"` and `opens it in a browser` steps; put `served` and those two steps in `tests/workbench/conftest.py` (or `pytest_plugins`), so the next browser feature adds neither. (S9.) (Answered by 20261225-184118-glue-move-1: the two steps are in `tests/steps/workbench/in_browser.py`; `served` comes in through `tests/workbench/conftest.py`.)
- Suggestion: `tests/workbench/test_reopening_the_page.py` `address(server)` respells the `http://127.0.0.1:<port>` that `page_in_browser.py` `served` builds; move `address` into `page_in_browser.py` and let `served` use it. (S9: one home.) (Answered by 20261225-184118-glue-move-1: `address` is in `tests/drivers/workbench/page_in_browser.py`, and `served` uses it.)

## Closed by run 20261225-201044-guard-scenarios-at-red

- **Warning** — the orchestrator, from run 294's record: a scenario whose new tests are all guards (each named in `already_true`) cannot pass red. `checks._run_alone` settles red only when a focused test fails; when none does, `tests_fail_first` falls back to the whole suite (about 8 minutes here), which passes, so red fails "the new tests pass before anything was built". Run 294 lost three reds this way (about 25 minutes) and had its test writer invent a failing test to get through. Under FR-205, a focused run in which every passing new test is named in `already_true`, and none fails, should pass red without the whole suite (hand-built: `checks.py`; a behaviour change, so scenarios for the operator first). (Answered by 20261225-201044-guard-scenarios-at-red: `checks._run_alone` settles red on the focused run when none fails and a new test held, passing when each is named in `already_true`; features/guard-scenarios-at-red.feature.)

## Closed by run 20261225-214359-glue-move-2

- **Suggestion** — next tests-tidy move: move `tests/test_choosing_a_run_kind.py`, `test_taking_a_plan_note.py`, `test_signing_off_scenarios.py`, `test_the_documenters_work_shown.py` and `test_keeping_the_docs_true.py` onto drivers under `tests/drivers/` for a sprint dialogue (`start`, `sprint`, `noted` from `tests/test_dialogue.py`) and for sign-offs (from `tests/test_sign_offs.py`); goes with the "imports other test modules as API again" entry. (FR-206; S9: one home.) (Answered by 20261225-214359-glue-move-2: the five glue files import only `tests.drivers.*` — `runs.py`, `dialogue.py`, `sign_offs.py`, `docs.py` — and read the store only through named driver reads.)
- **Suggestion** — `tests/test_signing_off_scenarios.py` imports `codebase`, `written`, `signed` and the texts from `tests.test_sign_offs`; move them to `tests/conftest.py` with the `start` move above. (S9: one home.) (Answered by 20261225-214359-glue-move-2: they went to `tests/drivers/sign_offs.py`, the home FR-206 gives since.)
- **Suggestion** — `tests/drivers/runs.py` `run_of`, `plans_of` and `current_plan` still hand glue the store's rows, so `tests/test_signing_off_scenarios.py` reads `.state`, `.base_commit`, `.decision` and `tests/test_taking_a_plan_note.py` `.version`, `.decision`, `.text`; return named values as `agreed_choices` does (plan note 1, applied only in part). (Ruling 2026-12-25 "All 3": glue reaching internals.) (Answered by 20261225-214359-glue-move-2: the reads became `run_standing`, `plan_decisions`, `plan_recorded`, `current_decision`, `steps_recorded` and `runs_recorded`, and `checkout_head` takes `home` and the run id, so no glue reads a column.)

## Closed by run 20261225-225754-glue-move-3

- **Suggestion** — the move after it: move `tests/test_a_run_ends_saying_what_it_left.py`, `test_breaking_a_guard_scenario.py`, `test_building_one_scenario_at_a_time.py`, `test_converge_send_back.py`, `test_trying_breaks_quickly.py`, `test_untrue_doc_route.py` and `test_steps_and_drivers.py` onto one driver for running the factory in process with the fake agent (`script`, `to_the_end`, `make_target`, `store`, the record writers); then set `glue_check = "refuse"` and drop the "from run 295 / later runs" clause in `tests/drivers/__init__.py`. Until the operator sets `glue_check = "warn"` by hand, glue added by feature runs (guard-scenarios-at-red's build) reaches past the drivers unwarned; fold it into this move. (FR-206.) (Answered by 20261225-225754-glue-move-3: three drivers, one per way these scenarios reach the factory (`runs.py`, `routes.py`, `breaks.py`), per the 2026-12-23 ruling; the `__init__.py` clause is dropped; `glue_check = "refuse"` is the orchestrator's to set after the merge.)
- **Suggestion** — the run-driving move makes `tests/drivers/runs.py` the home of the names it brings in from `tests/conftest.py` and `tests/fake_agent.py` (and of conftest's `cycle`, `home`, `target`, `fake_notify`); give the two `RETRO` replies (`tests/drivers/dialogue.py`'s and `tests/test_sprint_cycle.py`'s, used by `tests/test_model_grades.py`) and the two `sprint`s (dialogue's codebase fixture, `test_sprint_cycle`'s script, used by `tests/test_untrue_docs_prompts.py`) a name each; and note that `factory/glue.py` `driver_names` lists only top-level `def`s and classes, so bridged names and constants (`QUESTION`, `CONVERGE`, `NOTES` …) are not shown to test writers. Goes with "the move after it". (FR-206; S9: one home.) (Answered by 20261225-225754-glue-move-3: conftest's scripted-run names moved to `runs.py`; `FakeAgent` stays in `tests/fake_agent.py`, which `factory/known_good.py`'s canary loads by path; `cycle`, `home`, `target` and `fake_notify` stay in conftest as shared fixtures; the clashes became `ONE_APPROVAL_RETRO` and `sprint_script`; the `driver_names` note is a new entry.)
- **Suggestion** — `tests/test_building_scenarios.py` imports the `store` fixture from `tests.test_trying_breaks_quickly`, and `tests/test_building_one_scenario_at_a_time.py` imports `BDD` and `SCENARIOS` from `tests.test_breaks`; move them to `tests/conftest.py` with the `start` move above. (S9: one home.) (Answered by 20261225-225754-glue-move-3: `store` went to `tests/drivers/routes.py`, `BDD` and `SCENARIOS` to `tests/drivers/breaks.py`.)
- **Warning** — `tests/drivers/red.py` names a driver function `tests_red_ran` and sets `__test__ = False` because pytest collects any `test*` function in a file red names by path; rename it `names_red_ran` (and its two callers in `tests/test_guard_scenarios_at_red.py`), and say in `tests/drivers/__init__.py` that no driver name begins with `test`, so the next driver a run changes is not collected as a test. (Coupling to pytest's collection rule.) (Answered by 20261225-225754-glue-move-3: renamed, the `__test__` line deleted, and `__init__.py` says so.)
- **Suggestion** — `tests/drivers/runs.py`'s six reads each call `open_store(home)` writable and never close it (Python 3.13's sqlite3 warns on an unclosed connection); route them through one private helper that opens `read_only=True` and closes, now that the reads have one home. (Coupling to a language version; one place.) (Answered by 20261225-225754-glue-move-3: every read goes through `_reading`, read-only and closed, `to_the_end`'s included, and the `names` copies in `test_spikes.py`, `test_dialogue.py` and `test_tuning.py` are gone.)
- **Suggestion** — `tests/test_converge_send_back.py` and `tests/test_trying_breaks_quickly.py` each build `carrier.Carried(store, run.id, SPRINT_STEPS, *([None] * 5))` and call the private `carrier._engine_inputs`; give one test helper `what_follows(store, run, step, result)` (or a public `carrier.engine_inputs`), so a field added to `Carried` or a rename is one edit. (S9: one home; coupling.) (Answered by 20261225-225754-glue-move-3: `tests/drivers/routes.py` `what_follows` is the one home; its call of the private `_engine_inputs` is a new entry.)

## Closed by run 20261226-020211-tidy-beside-unbuilt

- **Suggestion** — `factory/workflows.py:72` holds a tidy's `test` step to every signed-off scenario on main (`checks.scenarios_pass`), so a signed-off feature awaiting its build stops every tidy; hold a tidy to the scenarios its baseline ran (`checks._scenarios_before`), as the binding check does (hand-built: the orchestrator). (S7; layers that absorb change.) (Answered by 20261226-020211-tidy-beside-unbuilt: `_tidy` names `scenarios_pass_since_baseline` in place of `scenarios_pass`, FR-207.)
