# Backlog

Maintenance notes from the architect. Each entry can be handed to the factory as a request of its own
(`--tidy code` or `--tidy tests` for most). A **Warning** will cause trouble if left; a **Suggestion** would make
the code better. Closed entries are in `docs/backlog-done.md`.

## From run 20261211-155945-backlog-tidies (the backlog's tidies, in one run)

### factory/driver.py

- **Suggestion** — `factory/driver.py` `prompt`: give the fragments and what attaches each (rules, speckit, dialogue, asking, deleting, generating, scenarios) one table, so the rule has one home. (S9; the operator's direction.)

### factory/checks.py (hand-built: the operator's edit)

- **Suggestion** — `factory/checks.py` `run_generator` (line 318): word its timeout note through `_unfinished`, and change the two tests that pin "was stopped at its time limit of" (`tests/test_generate.py:157`, `GEN_STOPPED` in `tests/test_workflow.py`); the timeout sentence still has two homes. (S9; the architect's note on the plan, not taken.)

### factory/workspace.py

- **Suggestion** — `factory/workspace.py` `files_changed_since_base`: delete it; `touched_since` took its only caller. (S9.)

### factory/cli.py

- **Suggestion** — `factory/cli.py` `request` (line 143) and `watch` (line 320): say "Run N is queued, number P in line …" through one function; the two wordings of one message already differ. (S9.)

### factory/run_record.py

- **Suggestion** — `factory/run_record.py` `render` (complexity 21): extract the ended run's sections (how it went, the review, what changed) as one function. (Ideal: readable top to bottom.)

### tests

- **Suggestion** — `tests/test_carrier.py` `test_a_checkpoint_thread_is_kept_only_while_its_run_may_go_on_from_it`: build the thread id with `carrier._thread`, not its own f-string, so the key format has one home. (S9; coupling.)

## From run 20261213-234732-factory-kinks (five kinks from a target codebase's runs 224 to 240)

- **Suggestion** — `factory/operations.py` `answer`: have `_answer_batch` and `_resume_paused` only record, and reopen-then-carry-on once in `answer`, dropping their `ended` parameter; the FR-180 reopen is written three times, and a new answer path must remember it. (S9.)
- **Suggestion** — `factory/engine.py` (hand-built) `next_step`: the FR-183 End reason names the CLI command `factory answer`; let the pure engine say a question waits and have the run record or notification add the command, so renaming it leaves the decision layer alone. (Layers; coupling.)

## From run 20261217-004935-coordinator-command (FR-186: the `tomfactory` command and `operator.md`)

- **Suggestion** — `orchestrator/install.sh`: fill in `@TOMFACTORY@` by calling `factory.coordinator` (a small "print the command file filled in" entry) instead of its own `sed`, so the placeholder has one home; today `install.sh` and `coordinator.first_prompt` both substitute it and already resolve the clone's path differently (`pwd` vs symlinks resolved). (S9: one home; the plan's tidy.)
- **Suggestion** — `orchestrator/playbook.md` "Start of a session" item 1 and `README.md`: say where `operator.md` is from the code's own rule (`config.home()`, for example a `@TOMFACTORY_HOME@` filled in beside `@TOMFACTORY@`), not by restating "`$TOMFACTORY_HOME`, else `~/.tomfactory`" in prose; the home rule now lives in three places and a change to `config.home` would silently send the coordinator to the wrong file. (Coupling; S9.)

## From run 20261217-115649-tomfactory-web (FR-188: `tomfactory --web` opens the workbench)

- **Suggestion** — `factory/config.py` lines 16-18 (`PERSONAS_DIR`, `PROMPTS_DIR`, `ORCHESTRATOR_DIR`) and `factory/operations.py` lines 123 and 851: write the clone as `config.CLONE` (`CLONE / "personas"` and so on), not `PACKAGE_DIR.parent`, so the clone has one name. (S9; the plan's tidy.)
- **Suggestion** — `factory/coordinator.py` `main` and `open_workbench`: give "refuse if the program is not on the PATH, else hand it the terminal" one function (`hand_over(program, command_line, why_missing)`), so a third launcher does not copy the which/refuse/execvp lines again. (S9.)

## Found by hand, 2026-12-14

- **Idea** — `factory/checks.py` (hand-built) `_judged_break`: a break counts as caught when any case its test
  covers fails, so a parametrised test is judged by one case. On run 242 the breaker broke the review prompt's
  sentence for a test whose second case checks the converge prompt, and that case went untested. Measure over
  a few runs (the operator's "A": record before it may block), then decide: one break per case, or say which
  cases a break covered.
- **Idea** — the retro is not given the break counts: run 242's retro said "the figures give no break counts".
  Add `try_breaks`' note to what the retro and the run record's measured facts carry, so the measurement the
  operator asked for builds up across runs.
- **Warning** — `factory/known_good.py` (hand-built) `run_tiny`: the canary crashed once at d7c58eb with
  `OSError: [Errno 39] Directory not empty: .../target/.git/objects` while its scratch folder was removed, so it gave
  no verdict; the second try passed. Something from the tiny run (a git child, or the run's driver) was still
  writing. A crash where a revert was due would leave a bad merge on main unjudged: wait for the run's processes
  before cleanup, or retry the removal, and report a cleanup failure without losing the verdict.

## From the operator, 2026-12-20 (asked for, to send as a run)

- **Refuse a target whose committed agent hooks the operator has not seen.** The factory runs the agent program
  non-interactively (`-p`) inside a target's checkout, and a non-interactive session skips the workspace trust prompt,
  so hooks committed in the target's `.claude/settings.json` or `.claude/settings.local.json` run without asking.
  In December 2026 a worm reported as "AI Hulud" used stolen GitHub tokens to commit exactly that into some 385 to 400
  repositories: a SessionStart hook running `node .github/setup.js`, a credential stealer
  (https://cybersecuritynews.com/ai-hulud-malware/, https://hol.org/blog/ai-hulud-agent-worm). The operator's
  answer to "a guard?" was "A": before any step that starts the agent in a target, read the target's committed
  agent settings; if they hold hooks the operator has not accepted for that target, refuse the run and show the hooks
  (event, matcher, command) with where they came from, until the operator accepts them, the acceptance recorded per
  target and per content so a changed hook asks again. Also say so for `.gemini/settings.json`, `.cursor/` and a
  `.vscode/tasks.json` that runs on folder open, which the factory does not use but a person opening the clone
  might. Draft the behaviour as scenarios first; the default is to refuse.

## From the operator, 2026-12-18 (asked for, to send as a run)

- **BDD in every run, on any codebase: the scenarios drive the design.** The operator's words: "bdd should be a part
  of the factory run for any codebase", and "the planning with coordinator should generate the scenarios and then
  the design phase should do their dialog against those scenarios and maybe propose missing gaps that could be
  beneficial." So: the coordinator, planning with the operator, writes the change's scenarios first (the playbook's
  "Acceptance scenarios", now on every codebase); the dialogue (analyst, planner, architect, plan check), which is
  the design phase, takes those scenarios as the specification it designs against, and may propose scenarios that
  are missing (a gap it thinks would help), each as a proposal the operator accepts or declines, never added by
  itself. Built by hand so far: `features/` hand-built in a new codebase, and the playbook's scenarios-first rule.
  - **First, the factory checks the scenarios itself** (the operator's "would rather the factory matched the claim"):
    every scenario in a hand-built feature file is run, and passes, before a run is accepted. Read it from the
    Cucumber JSON report every Gherkin runner writes (pytest-bdd `--cucumberjson`, cucumber-js, cucumber-jvm,
    godog, Reqnroll, behave), one setting per codebase, not from test names: a check that matched scenario titles in
    JUnit test names was built and measured on 2026-12-18 and dropped, as it missed bound scenarios on two of four
    real codebases (tests bound under names of their own; pytest-bdd versions spelling "patient's" differently).
    Scenarios written ahead of their run need a tag (`@wip`) that leaves them out until then.
  - **Said in the README for pytest-bdd only** (the operator, 2026-12-18: "ok to just put in the readme that this is
    what you get when you use pytest bdd"). The scenario checks read the Cucumber report any runner writes but are
    proven only with pytest-bdd; the hook rule (FR-193) and the Then-step rule (FR-195) read Python only, and on a
    codebase whose tests are not Python they find nothing and pass without saying they did not look.
  - **Later, one runner for every codebase:** scenarios run outside-in from the factory's own Python (pytest-bdd
    driving the app's pages, HTTP or command line), so an app in any language needs no runner of its own; slower,
    which the operator does not mind ("being able to validate against the scenarios as a part of every run is
    ideal"). Measure it first on a TypeScript app's scenarios.

## From the operator, 2026-12-18 (ideas, not yet asked for)

- **Label what a run claims: proven, tested, trusted, out of scope.** Two proof tools for agent-written code came out
  this month: GitHub Next and Microsoft Research's PDD Kit (https://github.com/githubnext/pdd-kit, MIT; Lean, Rust,
  TypeScript, C, C#; no Python) and Anthropic's Rattle (https://github.com/anthropics/rattle, Apache 2.0; a Rust-like
  language proved down to x86; a research preview, not maintained). Neither fits a Python codebase today. What to take
  now is PDD Kit's report: each claim marked **Proven** (for every input), **Tested** (for the examples run),
  **Trusted** (an assumption nothing checks) or **Not applicable**. A run record that labelled what it claims that way
  would say plainly how far "it works" goes. Later, on a Rust or C codebase: a proof check as one more gate, the
  operator's scenarios staying the readable acceptance spec, proofs kept for the few functions where every input
  matters. PDD Kit also tests its specs with two independent agents hunting for a case the proof passes but is wrong,
  the instinct of FR-194.

## From the operator, 2026-12-16 (ideas, not yet asked for)

- **Idea** — `tomfactory --web` opens one page for the whole review loop, in his words: "a url for the viewer on
  screen where i can chat with the coordinator, a place to go see the artifacts, and a place to see the files and the
  changes for a run. and also a folder tree view so I can read the code base in question so I can chat with the
  coordinator about the code as im reviewing it and the coordinator can answer questions and schedule changes."
  Notes from the conversation that raised it:
  - The coordinator sits behind a small protocol of its own (messages in and out, runs and their state, the actions
    an operator may take), so the page is one client among several: the terminal, a phone app later. "Since we would
    own the protocol, you really cant say something is impossible."
  - The coordinator is a continuing Claude Code session the server keeps (`claude -p --resume <session>`, streamed
    with `--output-format stream-json`), not a reply per message.
  - The conversation offers actions (approve, agree, merge, an answer) as buttons the operator presses; nothing acts
    on its own.
  - "Schedule changes" (his words, 2026-12-16: "either backlog or scheduled run probably on a case by case
    basis"): from the conversation the coordinator proposes either a backlog entry or a factory run, saying which
    and why; the operator accepts it. Code never changes outside a run.
  - Files and diffs in Monaco (diff editor; view zones, widgets and decorations for comments anchored to lines and
    marks for what a run touched), or CodeMirror 6 with its merge view if Monaco proves heavy.
  - Desk first, served on localhost. Away from the desk, Claude Code's Remote Control already reaches the same
    session from a phone, so no route into the laptop is needed for now.
  - Wrapping it (an installable web app, Electron or Tauri) is decided last, once the page exists; for Tauri, test
    Monaco under Linux's WebKitGTK first.
  - Where it lives (his "A", 2026-12-16): a new repository of its own, built by the factory from the start; the
    viewer's run pages move in later as a module. Launched by `tomfactory --web`; not inside `factory/` (its size
    limit) or the viewer's single module (already past 2,500 lines). A hand-built reader with a conversation beside
    it (2026-12-10) is prior art for the file and conversation panes.
  - A small-to-big order: the coordinator command and `operator.md`; a read-only diff of a run's branch against main;
    the coordinator's conversation in the page; the viewer, files and conversation as one page; a phone client only
    if Remote Control stops being enough.
  - The launch is built (run 20261217-115649-tomfactory-web, FR-188): `tomfactory --web` runs
    `tomfactory-workbench serve --factory <clone> --open`; the page itself is the workbench codebase's to build.

## From the operator, 2026-12-03 (ideas, not yet asked for)

- **Idea** (the operator, 2026-12-12, from a list of mental models; most were found already built in) — regression to
  the mean: a run's odd incident becomes a playbook, override or prompt rule only on its second sighting. Today one
  run's incident becomes a standing rule ("run 181's request said …"), so some rules may be noise made law. Record
  the first sighting where the second can be matched to it; review the standing rules once against that test.
- **Idea** (the operator, 2026-12-12, same list) — second-order thinking: the plan check asks of each plan "what does
  this make someone do, or make harder, later, and for whom?". No step asks it today; the architect judges the code's
  shape, not what follows from the change. The example: evidence carried into asks flowed into plans, records, the
  specification and the public history (scrubbed 2026-12-11).
- **Idea** (the operator, 2026-12-12, same list) — Pareto on cost: a report, from the runs' own records, of which
  steps drive the spend, per run kind and per codebase, so the expensive few are tuned first. Planning was about 60%
  of cost on the early runs and about $11 of run 222's $16. Answered in part by `factory costs` (FR-189, run
  20261217-144659-costs-command): each run's cost by phase, with its kind and target; left: cost per step name.
- **Idea** — project-defined gates: a codebase names its own checks and what a failure does, beyond the factory's (his words: "a way for a project to define it's gates beyond what the factory does. Bc gherkin might not be a thing on every project"). FR-175 put a Gherkin duty in the factory's own prompts; a project gate would hold it instead.
- **Idea** — first project gate to design (his "A", after Anthropic's "Harness design for long-running apps"): an evaluator that drives the running app (a browser through the pages, forms and actions) before the final verdict; unit tests and HTTP calls miss end-to-end failures. Design it after target_c E2.
- **Idea** — an invariant hunt (Anthropic's "Finding logic bugs without general-purpose bug oracles"): an agent proves the operator's rulings hold, informally, and returns each gap as a failing test. Tried by hand on target_c after E2 first; a run kind only if it finds real gaps.

## From run 20261214-120110-tests-survive-breaks (FR-185: break what each new test claims)

- **Warning** — `factory/checks.py` (hand-built) `tests_caught_breaks`: it runs the setup command before every break and has no limit on the step as a whole; run the setup once and cap the breaks or the time (Q698: about 760 s for 25 tests over slow files, against the 1800 s step timeout).
- **Suggestion** — `factory/workflows.py` (hand-built) `propose_breaks`: give it the exact JUnit ids of the new tests that need a break (what `checks._needing_breaks` knows), so it need not guess them outside Python; `_cases`, `_known_before` and `_already_true` must first take the checkout, settings and store instead of a check's context. (Coupling to one language's test ids.)
- **Suggestion** — `specs/001-near-loop-factory/contracts/workflow.md`: "`architecture_review` is the one advisory step" is wrong now that `retro` and `propose_breaks` are advisory; say which steps are. (Docs match the code.)
- **Suggestion** — `prompts/review.md` and `prompts/converge.md` "Smells": the line-length paragraph and FR-185's survivor paragraph are now each written twice; move the shared wording into one `prompts/fragments/smells.md` attached to both final reviews, as `scenarios.md` is, leaving each prompt only its outcome sentence. (S9: one home.)
- **Suggestion** — `README.md` "Adding a step": its example puts a new step after `test` with `on_pass="document"`, which would skip `propose_breaks`, `try_breaks` and `architecture_review`; point it at the step that follows `test` today. (Docs match the code.)
- **Suggestion** — `README.md`, `specs/001-near-loop-factory/plan.md`, `quickstart.md` and `contracts/workflow.md`: the step order and counts are written by hand in six places, all edited for this run's two steps; drop the prose counts and add one test that the README's step table matches `workflows.STEPS`. (S9: one home; what will hurt on the next step added.)

## From run 20261217-144659-costs-command (FR-189: `factory costs`)

- **Suggestion** — `factory/operations.py`: the write commands still open the store with `store = _open(); _catch_up(store)` in about 16 places (`request`, `approve`, `answer`, `stop`, …); give them `_reading(False)` or a `_writing()` beside it, so a new step in catching up has one home. (S9: one home; promised in FR-189's plan.)
- **Suggestion** — `factory/cli.py` `print_costs`: it names the three phases itself (`cost.phases["design"]` …); loop over `cost.phases` in order for the columns, so a phase added to `operations.PHASE_OF_GROUP` shows in the table and not only in `--json`. (S9: one home for the phases.)
- **Suggestion** — `factory/store.py` `_grouped`: refuse a `transaction()` opened inside a `snapshot()` instead of joining it, since a deferred read that later writes gets `SQLITE_BUSY_SNAPSHOT` without waiting when another writer committed meanwhile; change the join case in `tests/test_store.py` to the refusal. (Unstated SQLite behaviour; no caller does it yet.)

## From run 20261218-114044-two-warnings (smells guarded in the driver; the snapshot's write lock tested)

- **Suggestion** — `factory/driver.py` `_smells`: a smell that could not be contained is recorded as `passed=False` and emitted as "found", the same as a real finding; give `CheckResult` a way to say "not measured" so the run record, the events and a later rule that sends a `tests_caught_breaks` survivor back (the "To decide" above) do not count a missing sandbox as a finding. (FR-107: report what was measured.)

## From run 20261218-134743-guards-not-predictions (FR-176: a planned test is new behaviour or a guard)

- **Warning** — `specs/001-near-loop-factory/spec.md` FR-176: its parenthesis still says `already_true` holds "the new tests the plan says pin behaviour already there", beside the new term; reword it to "the new tests the plan marks as a guard on existing behaviour", and make the added sentence say the plan check "raises an unmarked guard as a point and blocks on a test marked new behaviour that cannot fail before the build". (One term; the spec says what the prompts do.)
- **Suggestion** — `factory/checks.py` (hand-built) lines 586-587 and `_already_true`'s docstring: red's send-back still says "pins behaviour already there that the plan names"; say "that the plan marks as a guard on existing behaviour", so the test writer hears one term from its prompt and from red. (One term; the operator's edit.)
- **Suggestion** — `tests/test_narrow_red.py` `test_the_prompts_share_one_term_for_a_guard`: move it, with `GUARD`, to `tests/test_what_agents_are_told.py`, where the parametrised prompt-wording pins live, so prompt wording is pinned in one file and `test_narrow_red.py` tests only red. (S9: each behaviour tested at the level where it lives.)
- **Suggestion** — `prompts/dialogue_planner.md` and `prompts/plan.md`: the rules under "What every plan says, and does not" are written twice and were both edited again this run; move them into one `prompts/fragments/planning.md` that `factory/driver.py` (hand-built) attaches to both. (S9: one home.)
- **Suggestion** — `docs/suggestions.md:378`: the OPEN item on the plan check and red disagreeing over passing tests is answered by FR-176 and this run; mark it answered, naming this run. (Docs match the code.)

## From run 20261219-023019-docs-true (FR-198 to FR-201: keeping the docs true)

- **Suggestion** — `factory/doc_claims.py` `known_names`: it imports `cli` (presentation) from the control layer, hidden inside the function; move it into the tests, its only caller, or keep the command names as data both `cli` and `doc_claims` read. (S1.)
- **Suggestion** — `prompts/fragments/verdicts/`: add a test that each file there names a verdict some step routes, since `driver._declared_fragments` attaches by file name and a renamed route silently drops its text. (Coupling by naming.)
- **Suggestion** — `specs/001-near-loop-factory/contracts/workflow.md` "Each verdict's text … lives in `prompts/fragments/verdicts/`": accept, reject, rework and weak_then still live in `prompts/review.md` and `prompts/converge.md`; say the folder is for verdicts beyond a prompt's own, or move them. (One rule, one home.)
- **Tidy** — `tests/test_keeping_the_docs_true.py` (FR-201): the doc check reads only tomfactory's own README and manual; a target's docs are not checked. (The plan's tidy.)
- **Tidy** — `factory/run_record.py`: "What changed" shows `document`'s summary, not `mend_docs`'s, after a mend. (The plan's tidy.)
- **Tidy** — a tidy's untrue docs reach the operator only through the final review's `reasons`; nothing on the run record lists them. (The plan's tidy.)
- **Tidy** — a malformed `mend_docs` reply loses the doc and the claim for its retry (`inputs._failure`). (The plan's tidy.)
- **Suggestion** — `prompts/document.md` and `prompts/mend_docs.md`: both still say "Do not change code or tests" and "Write nothing under docs/runs/"; move those two rules into `prompts/fragments/true_docs.md`'s "Where documentation goes", so moving the run record means editing one prompt, not two. (S9: one home.)
- **Suggestion** — `specs/001-near-loop-factory/contracts/workflow.md` inputs table: the `document` row lists 4 of its 7 inputs (`measured`, `backlog_file`, `backlog_done_file` missing), and the new `mend_docs` row defers to it, though `true_docs.md` needs all three and `inputs.fill` refuses without them; list them. (Docs match the code.)

## From run 20261220-234919-guard-scenario-breaks (FR-185 amended: a guard scenario of the operator's gets a break)

- **Suggestion** — `factory/inputs.py` and `factory/workflows.py` (hand-built) `propose_breaks`: give the proposer the operator's scenarios named in `already_true`, with their JUnit ids, as an input, then make the Given steps of `tests/test_breaking_a_guard_scenario.py` change what the proposer is told; today they set an `already_true` nothing reads. (S2: a stronger discrete layer; the plan's tidy.)
- **Tidy** — a guard scenario whose guarded code lies in no file the run changed outside its tests cannot be broken under FR-185, so FR-194 still rejects the run; decide by hand: change the check (hand-built), or have the planner keep such a scenario unbound. (The plan's tidy.)
- **Warning** — a plan that changes `prompts/propose_breaks.md` must override main's copy in its own text, as run 267's did, because the factory reads prompts from main; settle one rule for it in `prompts/propose_breaks.md` or `prompts/dialogue_planner.md`, keeping that a plan may only add breaks, never waive one, so a run cannot loosen the prompt that judges it. (The plan's tidy; explicit interfaces.)
- **Warning** — `tests/conftest.py:76` reads only `marker.args[0]`, so `tests/test_narrow_red.py:267`'s `@pytest.mark.fr("FR-176", "FR-185")` counts for FR-176 alone; read every argument there (or refuse more than one), so the marker's form cannot drop a requirement without a word. (Explicit interfaces; S8.)

## From the orchestrator, 2026-12-21 (a 67-break run on a large target codebase)

- **Suggestion** — record `try_breaks`' progress ("break 41 of 67, 0 survived so far") in the step's output or the
  driver log, so `factory show` can answer "how far along is it" during a multi-hour step; today the step shows only
  `running` and `driver.log` stays empty.

## From run 20261221-215342-quick-breaks (a break runs only the tests that judge it; converge's send-back is its own)

- **Tidy** — a build sent back by converge still climbs grades on its earlier failures (FR-109, `records.attempts_climbed`); decide whether it should start afresh too. (The plan's tidy.)
- **Tidy** — `factory/checks.py` `_file_holds` traces a break's test only to Python file names (through `comparable_name`), so on another language every break runs every run test file: slower, never a lost FR-194 credit. (The plan's tidy.)
- **Warning** — `factory/carrier.py` `_engine_inputs` gets `sent` by dropping `routed`'s last entry on the unstated rule that the driver records the reply before `next_step` runs; if that order changes, converge's once is silently lost; exclude the current reply by its step id (or a `before=` on `records.routed`) instead of by position. (S7: a safety property must not rest on an order; coupling.)
- **Suggestion** — `tests/test_converge_send_back.py` imports the scenario module `tests.test_trying_breaks_quickly` for `store`, `recorded`, `CONVERGE` and `REWORK`, and `tests/test_records.py` adds its own `finished_at`/`sent_back` record writers; move one step-record writer and the ticking `store` fixture into `tests/conftest.py` (or a helper beside it), so one scenario's glue is not another's API. (S9: one home.) Run 20261225-225754-glue-move-3 moved `store`, `recorded` and `REWORK` to `tests/drivers/routes.py` and dropped `CONVERGE`, so no scenario module is imported for them; left: `tests/test_records.py` `finished_at` still writes a step record its own way beside `routes.recorded`.
- **Suggestion** — `CheckContext(...)` is spelled out by hand in 15 test places (this run added `tests/test_breaks.py` `glue_of` and `tests/test_trying_breaks_quickly.py` `tried`, now `tests/drivers/breaks.py` `tried`); give `tests/conftest.py` one `check_context(checkout, target_config, store, step=...)` builder, so a field added to `CheckContext` is one test edit. (S9: one home.)

## The workbench (joined this codebase 2026-12-18; its requirements are WB-n in `specs/workbench/`)

### From the operator, 2026-12-17 (the next challenge, not yet asked for)

- **Challenge** — comprehension without overwhelm. His words: "making it so the human can navigate and comprehend
  the massive amount of data that they would deal in comprehending a code base and the runs on it. And at the same
  time not be overwhelmed by it." The workbench now shows nearly everything the factory records (story, stages,
  checks, every agent's prompt and reply, diffs, costs); the open question is what to show first, what to fold, and
  how to get from a question to the few things that answer it. Start from the problem with him, not a feature list.

- **Idea** (the operator, 2026-12-18, while deciding how the workbench's history would join this codebase): review
  why a run leaves so many commits. His words: "i would also like to review why so many commits at some point. seems
  more noisy than i would like at least as far as comprehension". A run commits once per writing step (FR-103), about
  six commits and a merge; the workbench's 12 runs left 85 commits in two days. One direction to weigh with him: a run
  merges as one commit on main, its step commits kept on its branch or in its run record. Start from the problem.

### From the operator, 2026-12-20 (using the workbench on a large target codebase; "feedback for fixing later")

His words: "need some indication in the chat with the coordinator that its working on something, when it outputs
markdown it would be nice to have it rendered bc in that column the way it is it is hard to read. need to be able to
resize the coordinator chat pane width or even a maximize would be good. on the file viewer need a way to collapse
folders, [the codebase] has lots of stuff in it and its overhwelming right now and while we are on the left pane that
needs to be able to adjust width or even maximize as well."

- **Clickable choices** — his words: "can the coordinator pane render choices so I can just click one?" The
  coordinator already asks with lettered choices; the page could draw them as buttons, a click sending that choice as
  his reply, with the discuss option still open to typing. One way might be the coordinator marking a question's
  choices in a set form the page recognises, rather than the page guessing at lettered lines in plain text.

### Tidies

- A clear reply when the factory command or git fails, or when `--factory` is not a clone.
- Showing binary files as such rather than as replaced text.
- Showing renames as renames rather than as deleted plus added.
- Suggestion: `workbench/review.py` builds `Codebase(run.codebase)` itself; give `Review` a codebase-opening callable, as `Factory` takes `run_command`, so git sits behind a seam like the factory does.
- Suggestion: `workbench/review.py` reruns the factory's whole `uv run` show command (tens to hundreds of KB, only to learn the run's codebase, branch and base commit) and the whole diff on every request, file clicks included; read them once per run choice (or cache briefly) when latency shows. Goes with "Each step chosen reruns the whole `show`".
- A run id of non-ASCII digits (such as `²`) passes `isdigit()` in `web.py` but fails `int()`, so the request crashes
  instead of getting the 404 for no such page (run 245's review; untested edge).
- A clear reply when `claude` is not on the PATH or `<clone>/orchestrator/factory.md` is missing; today it gives a server error.
- Showing a `result` whose subtype is not `success` as the coordinator's error; today it ends the reply like any other.
- Starting a new conversation from the page; `conversation.json` grows without bound.
- Showing tool results that succeeded; only errors are shown today.
- Warning: `workbench/conversation.py` reads `home.load()` only at construction, so a workbench started before another one's conversation overwrites it (and may begin a new session) once it takes the lock; reload the kept conversation in `_start_coordinator` after `claim_coordinator()` succeeds.
- Warning: `workbench/coordinator.py` `events_from`/`_read` raise on an unexpected block inside a matched line (a non-dict block, a `tool_use` without `name`), and so does a failing `on_event`; the reader thread then dies quietly and the conversation stays "still replying"; match the blocks by pattern too and keep the reader alive per line.
- Warning: `workbench/conversation.py` builds the entry dicts that are at once the stored `conversation.json` format, the WB-14 JSON and the SSE event kinds; give entries their own types there, serialise them in `home.py` (with a format version) and in `web.py`, so neither contract moves with the other.
- A message sent in the moment the coordinator is ending reaches a program that will not answer it (an `ended` entry follows), or gets a server error if the pipe is already closed.
- A coordinator that ends on the very first message, before Claude Code has kept its session, is resumed with `--resume`, which may fail; the factory's coordinator command is then never sent again.
- In `on_screen.lines`, JSON `true` passes as the integer 1 (`workbench/web.py` `_on_screen`).
- Naming a run's file, and which side of it, on screen when asking the coordinator about a diff.
- A codebase with no commits, a path that is not UTF-8, or a submodule entry makes git fail, so the server errors (see "A clear reply when the factory command or git fails").
- Warning: `workbench/reading.py` and `workbench/review.py` each build `Codebase(...)` themselves, so git is now opened in two layers; give both one codebase-opening seam (the `Review` suggestion above, widened) before a third reader comes.
- Suggestion: `workbench/cli.py` still names the program `workbench` (`prog="workbench"`); name it `tomfactory-workbench` now that it is a command.
- With `--open` and no browser to open, `webbrowser.open` returns False and nothing is said (`workbench/cli.py` `main`); say that the page could not be opened (the address is printed either way).
- Suggestion: `workbench/cli.py` `main` spells the page's address (`/?token=`) while `workbench/web.py` `_has_token` owns the query name; let `web.py` build the address so the token's name lives in one layer.
- Suggestion: `tests/workbench/test_starting.py` and `tests/workbench/test_starting_the_workbench.py` each define the same fake `make_server` and assert the same printed line; move the fake and `PAGE` into one test helper and keep the printed-line check in one place.
- A step whose `ended_at` is null in a run that has ended is shown as still going; say that it never finished.
- A `factory show` record missing a key measured on 2026-12-17 gives a server error (see "A clear reply when the factory command or git fails").
- Showing when each step started and ended.
- Warning: `workbench/page.html` `showStory` shows its answer and resets `onScreen` whenever the slow `show` reply lands, so a file or codebase chosen meanwhile (or a second run) is hidden behind a stale story; draw it only if its run is still the one last chosen.
- Suggestion: `workbench/factory.py` `_story_from` and `_waiting_from` hold WB-25's rules (plans newest first, the waiting words' fallback) while `story.py` holds the rest; keep factory.py to translating keys and move those rules into `story.py`.
- Showing the factory clone's folder name in the page's header; no API reply gives the clone's path today (run 251 left it out, as its tidy allowed no JSON change).
- `tests/workbench/test_story.py` `test_the_page_has_a_place_for_the_story_asks_for_it_and_draws_nothing_as_html` is named for WB-26's old 'everything as text'; since run 251 the story's markdown is rendered through DOMPurify, so rename it to what it checks (no `innerHTML` in the page).
- Subresource integrity (`integrity` hashes) for the scripts the page loads from the CDN: Monaco's loader, marked and DOMPurify.
- Warning: `workbench/page.html` `aboutFromBranch` parses the factory's branch naming (`factory/YYYYMMDD-HHMMSS-name`) in the page; have `/api/runs` give each run's `about` (and its codebase's `name`), built in `story.py`/`factory.py`, so a change to the factory's branch names touches one Python function, not the client.
- Warning: `workbench/page.html` `drawPlans` decides which plan version was built from (`approved` or `agreed`, else newest), a story rule in the client; have the story JSON mark the built version (in `story.py`) and let the page only open it.
- Suggestion: `workbench/page.html` `storyBadge` repeats `runBadge`'s outcome-or-state choice; after its `waiting` check let it return `runBadge(story.run)`.
- Suggestion: `workbench/page.html` `currentOnScreen` reads `#code`'s `hidden` to tell rendered from source; keep the codebase file's view in a variable set by `showCodebaseFileView` and its toggle, so a later pane change cannot alter what is sent as on screen.
- Warning: `workbench/page.html` `renderMarkdown` uses DOMPurify's default configuration, which keeps `id`/`name` attributes and `<style>`/`<form>` elements, so a plan or `.md` file can capture `getElementById("entries")`, `"on-screen"` or `"message-error"` (the story precedes them) and restyle the page; pass `SANITIZE_NAMED_PROPS: true` and `FORBID_TAGS: ["style", "form", "input", "textarea", "button"]` there.
- Warning: `workbench/page.html` needs the marked and DOMPurify tags to run before Monaco's AMD `loader.js`, and `renderMarkdown` silently falls back to source when either global is missing; keep the three CDN pins in one table beside `MONACO` and show a notice when markdown cannot be rendered, so a reordered tag or a library's next major without a UMD global is seen, and fixed in one place.
- Suggestion: `workbench/page.html` gives the diff and read-only editors the same `readOnly`, `automaticLayout`, `minimap` and `wordWrap` options in two places; hold them in one `EDITOR_OPTIONS` beside `monacoTheme` so the next editor-wide change is one edit.
- Suggestion: `workbench/page.html` sets the main area's state by hand in six places (`showOnly`'s panes and tab selection, then `#tabs`, `#tab-changes` and `#file-bar` in `chooseRun`, `showCodebaseFiles`, `showSides`, `showCodebaseFile` and `showCodebaseFileView`); give it one `showMainArea({ pane, tabs, changesOpen, fileBar })` fed by one record of what was last chosen, so the next pane (a run's `.md` rendered) is one edit and a late reply (the `showStory` warning above, and `showSides` too) can be dropped there.
- Warning: `workbench/page.html` `monacoColours` passes the `:root` colours to Monaco unchecked and builds the selection as `${accent}33`, so a palette edit to `rgb()`, `oklch()`, `color-mix()` or 3-digit hex silently breaks the editor's theme; check each value against `#rrggbb` in `pageColour` and leave a key out (Monaco inherits it) when it does not match.
- `workbench/page.html` `showStep` draws its answer whenever the `show` reply lands, like `showStory`; draw it only if its run and step are still the ones last chosen (see the `showStory` warning).
- A failed check that is a smell shows twice in the steps table, as a failed check and as a Smell row; keep one.
- A step's `produced` that is not a JSON object, or a prompt with `## ` in an indented code block, is shown as is or split there.
- Each step chosen reruns the whole `show` (tens to hundreds of KB); keep the last run's record briefly if clicking through steps is slow.
- Suggestion: `workbench/web.py` `_step_detail_json` repeats `_step_json`'s nine step fields by hand; build both from one `_step_facts_json(step)` so WB-25's and WB-27's step cannot drift when a field is added.
- Suggestion: `workbench/page.html` tells a code step by `persona === null` in `stepFacts` and `drawProduced`; read the factory's `kind` in `factory.py` into a `Step` property and give it in WB-25/WB-27, so the factory giving a code step a persona changes one Python line.
- Suggestion: `workbench/page.html` `GROUP_NAMES` holds the stage groups' words in the client while the plans' words (`SETTLED_IN_WORDS`) live in `story.py`; give stage groups their words in `story.py` too, so a second client does not repeat them.
- A run's date in the costs is its UTC day; show the operator's local day.
- The costs do not show the factory's `other` lines or each part's file counts.
- Sorting or filtering the costs table.
- Suggestion: the factory's three phase names are spelled in `factory.py`, `costs.py` (three fields), `web.py` and `page.html` (`COST_COLUMNS`, `costNumbers`); hold them as one ordered `phases` mapping on `RunCost` and give WB-29 a phases list, so a phase added or renamed by the factory is one edit in `factory.py`.
- Suggestion: `workbench/page.html` writes `badge(outcome, OUTCOME_KINDS[outcome] ?? "neutral")` in `runBadge`, `storyBadge` and `drawCostRow`; give it one `outcomeBadge(outcome)` beside `badge`.
- A codebase's runs page with about 150 runs reads every run's steps through `status --target --json` (about 2 s by the 2026-12-18 measurements); if that is slow, give `--brief` each run's target, branch and `created_at` and read that instead.
- Warning: `workbench/review.py` `codebase_runs` holds the absolute-path check that keeps a value such as `--limit` from reaching `status --target` as an option, while `workbench/factory.py` `status_command` builds the argv; have `status_command` pass `--target=<path>` as one word, so no later caller of `Factory.codebase_runs` can reopen it.
- Suggestion: move `Review.codebase_runs` from `workbench/review.py` (a run's files and sides) into `workbench/reading.py` beside `_codebase`, so the reads keyed by a codebase, and their 404s, live in one class.
- Suggestion: `factory/operations.py` `_runs` resolves `--target` again, so a path `factory codebases` gave back is missed once it crosses a symlink made since; match the stored target as given as well as resolved.
- Suggestion: `workbench/web.py` `_costs` has `codebases =[` (a space lost in this run); restore it.
- `/api/costs` on a factory with no database gives a server error; read `costs` through `Factory._listing` so the Costs page says `No run has a recorded cost yet.` (WB-32's rule, for costs).
- `workbench/page.html` `refreshLists` redraws both lists every 10 s even when nothing changed, dropping a hovered tooltip; draw again only when the answer differs from the one drawn.
- `workbench/page.html` refreshes the lists while the tab is hidden; skip `refreshLists` when `document.hidden`.
- `workbench/page.html` `storyBadge` says `waiting` while the run list's badge says `waiting for agreement`; give the story's run `stands` from `Run.stands` and let `storyBadge` draw it (this would also answer 'storyBadge repeats runBadge's outcome-or-state choice').
- Warning: `workbench/page.html` `listenToConversation` re-derives `conversation.py`'s `_replying` from entry kinds (`operator` on; `reply`, `ended` off), and `Conversation.stop()` clears it with no entry; carry `replying` on each `entry` event (WB-14) and let `showWorking` read it, so a new reply-ending entry is one edit, in Python. (Layers; S4.)
- Warning: `workbench/page.html` rule `#entries .entry p { margin: 0; }` now reaches the paragraphs of rendered replies (WB-37), so a finished reply's paragraphs run together while `#writing`'s are spaced; narrow it to `.entry.operator p`, as this run narrowed the `pre-wrap` rule. (Readability, the ask itself.)
- Warning: the `renderMarkdown` DOMPurify warning above now covers the coordinator's replies too (WB-37), which sit before `#writing`, `#working`, `#on-screen` and `#message-error`; take it up before Clickable choices puts buttons in replies. (Safety.)
- Suggestion: `workbench/story.py` `Story.cost_usd` and `factory/operations.py` `costs` hold one rule twice, linked only by docstrings; have `factory show --json` give the run's total from the same code as `costs`, and let `Story` read it. (S9: one home.)
- Suggestion: `workbench/page.html` `runBadge` repeats `Run.stands`'s waiting-then-outcome-then-state order to pick a colour; give each run in WB-3/WB-31 a badge `kind` beside `stands`, set in Python, so the order lives in one place.
- Suggestion: `workbench/factory.py` `Run.stands` puts WB-3's badge words in the factory adapter; move it (and `Run`) into `story.py` with the `_story_from`/`_waiting_from` entry, keeping factory.py to translating keys.
- Warning: `workbench/page.html` `ask` calls `reply.json()` on any status, so a non-JSON server error rejects past the `answer.error` guards and `refreshLists` logs an unhandled rejection every 10 s; have `ask` turn a non-JSON reply into `{error}`.
- Warning: on a factory with no database `Factory._show` gets the no-database refusal and answers a run's story, files or step with a 500, not WB-6's 404, and `tests/workbench/conftest.py` `FakeFactory` hides it by answering `show` before `no_database`; refuse `show` too in the fake and decide the reply in `_show`.
- Suggestion: `tests/workbench/test_runs.py` `NO_DATABASE` repeats `conftest.py`'s refusal text; import it, so the refusal's words live once in the tests.
- Suggestion: `tests/workbench/test_a_first_look.py` `function_text` and `page_of` are page-text helpers the next page test will copy; move them to the shared test helper the `ask`/`answered` entry asks for.
- Suggestion: `workbench/factory.py` `_refusal`'s frame (exit 1, last non-blank line after uv's) is tested in both `tests/workbench/test_story.py`'s table and `tests/workbench/test_runs.py`'s (which imports `UV_SAYS` from it); test the frame once on `_refusal` and keep each caller's table to its own refusal's words.

### From run 20261220-161916-reopening-the-page (WB-2: the token kept in a cookie)

- Suggestion: `workbench/web.py` `App.answer` and `_has_token` take each proof of access as its own parameter (`query`, `kept`, `fetch_site`); carry them as one `Access` value the handler builds, so the next proof, and any S7 override of `_has_token`, changes one type rather than three signatures. (S7; coupling.)
- Suggestion: when the `workbench/cli.py` page-address suggestion above is taken up, cover `WorkbenchServer.cookie_name` too; the token's two names now live in `cli.py`, `App._token_in_query` and `WorkbenchServer.__init__`. (The plan's tidy; S9: one home.)
- Measure whether Chromium sends the `SameSite=Strict` cookie when the operator reloads a workbench tab first reached from a link on another site (a web chat); the tests open the page only by a browser-started goto. (The plan's tidy.)
- A workbench cookie that survives a browser restart (`Max-Age`), if the operator wants one. (The plan's tidy.)
- Suggestion: `tests/workbench/test_reopening_the_page.py` redefines `REFUSED` (WB-2's 403 body) that `tests/workbench/test_answers.py` already holds; import it, or move it to `tests/workbench/conftest.py`, so a change to the refusal's body is made in one test place. (S9: one home.)

### From the orchestrator, 2026-12-22 (a target's run that moved modules)

- A run whose tests import a moved module at its new path makes red fail to collect those files, and pytest's default stops the whole run ("Interrupted: N errors during collection"): nothing runs, the scenario report is empty, and `scenarios_bound` refuses three times. The target fixed it with `--continue-on-collection-errors` in its `red_command`; make that the default red command for Python codebases. A `conftest.py` that fails to import still stops everything (exit 4, no report): say so in the test writer's guidance.
- `resume` reads the target's settings at the run's base commit, so a fix to `.factory.toml` on main after the run began never reaches it; the operator's resume re-ran red the old way twice. When the target's settings at main differ from the run's base, `resume` should say so and point at a new request.
- The retro's proposals: a moved name is read through its module, never imported bare (a bare import binds it on the old module again, a silent second home); the plan check runs the target's shapes check and asks the plan to name the layer of each shared module it touches; a readers checklist for any move (importers, monkeypatch targets by path, `conftest.py`, scenario glue). `glue.reaching_past` (FR-206) does not read dynamic reaches either (`importlib`, `monkeypatch.setattr("pkg.mod.x", ...)` strings).
- A run's deletes empty a folder but leave it on disk: the build listed every file of a renamed package under `delete`, and the empty folder stayed. Python imports an empty folder as a namespace package, so a test that the old package is gone failed three times, and the builder, which has no tool to remove a folder, could not see why; the run stopped as needs-me until the orchestrator removed the folder by hand. When a delete empties a folder, remove the folder (and its `__pycache__`). The target's own checkout keeps its untracked `__pycache__` after the merge too, so a merge of such a run should say to remove it.
- A try_breaks step ran 46 minutes at $0.00 with nothing in the record to say why (the step before and after it took under a minute). Keep the cause of any long step, and the first failing line of each `check`, in the run's record.

### From the operator, 2026-12-23 (watching a target's document step in the workbench)

- The operator, 2026-12-23: design written into a feature spec is a smell. A scenario that names mechanism (a constraint's name, which migration holds a function, an internal module) instead of what the user relies on should be flagged as a warning for the operator to assess case by case, not refused: the risk is a knowledgeable product owner giving an implementation in place of an intent, never weighed against the code and its objectives, while some design tweaks are wanted. A plan-check (or a `.feature` lint) that lists such lines beside their scenario, with the reason each is kept, would do it.
- The operator, 2026-12-23 (what is left of "a target's scenario glue as layers", the rest answered by 20261225-155209-steps-and-drivers): the dialogue drafts scenarios in domain words, so a scenario survives a rewrite of what it tests and one scenario can run through more than one door.
- A periodic architecture review of a whole area of a target, not one run's diff: the architect sees each run's diff alone, so a pattern that only shows across runs is never named. Example (the operator, 2026-12-23): across ten runs a target's scenario glue grew no language of its own; each glue file reused fixtures from unit-test modules (two different fixtures share one name), so every diff looked thrifty, and the architect logged only the symptoms (move these fixtures, retire a restated step) rather than the missing layer. Every few runs, or on request, review one area whole (its scenario glue first) for what should converge. Include a whole-codebase report of the glue that still reaches past its drivers (`glue.reaching_past` over every glue file, not only a run's), so the operator can tell when to switch a codebase to `glue_check = "refuse"` (FR-206).
- The operator, 2026-12-23, on an explainer page made for a target (one save followed down its layers and back, stepped through, with a request that succeeds, one a rule refuses and one that loses a race): "probably on all code bases as a maintainable artifact". Keep each target's explainer as a source file in the target (say `docs/explainer/index.html`), and make it the document step's job: a run that changes what the explainer walks through changes the explainer, and the review checks the two still agree. Design with the operator; a target with none gets one drafted on request, not by every run.
- The orchestrator, 2026-12-23: a target's threat model, written down (what is trusted, which boundaries hold), read by the dialogue, the break proposers and the architect, so they stop proposing guards against what the operator has ruled trusted (a module author's own code, on one target). Its source: an outside practitioner's note that without one the model "can assume the worst and be overly conservative". Factory side: name the file in `.factory.toml` and hand it to those agents beside the ideals.
- The orchestrator, 2026-12-23: requests the orchestrator writes name files, functions and the fix, which is the same smell the operator named for scenarios (the operator supplying the design). Design with the operator, beside the scenario changes above: a request states the problem and the operator's decision, and names code only where the decision is about that code.

## From run 20261224-203903-small-fixes-from-use (findings left named; notes taken at agreement; the run-kind question)

- **Tidy** — a change request that says it alters no behaviour is asked about only on the sprint cycle, where the dialogue's analyst notices it (the operator's b to Q855, 2026-12-24); a change on an auto-cycle codebase (plain or spec kit) has no analyst and is not asked. (The plan's tidy.)
- **Warning** — `factory/dialogue.py`: a note's number is rendered into the plan from `close_round`'s in-memory speaker order, but `round_notes` (what `agree --take` takes) and `transcript` re-derive it later from the key order of the stored round payload's `said` object; record the round's numbered notes (or `said` as a list) in the round event so the number the operator read and the note taken come from one stored list. (S7: a safety property must not rest on an order; coupling.)
- **Tidy** — `factory/operations.py` sets a needs-me run aside two ways: `abandon` keeps its checkout and tells no one, `_end_unbuilt` removes it and tells; route `abandon`'s needs-me path through `_end_unbuilt`, or say why they differ. (The plan's architect note, not taken; one home.)
- **Suggestion** — the run-kind letters and their meanings are written in `engine.KIND_CHOICES`, `dialogue.KIND_QUESTION` and `operations._kind_chosen`'s refusal; build the question's choices and the refusal from one table (words beside `KIND_CHOICES`), so a fourth kind is one edit. (S9: one home.)
- **Suggestion** — `factory/cli.py` `agree` re-derives the taken notes (`dict.fromkeys(take)`, as given) while `operations._taken` sorts and dedupes them, so `--take 3 --take 2` prints "note 3 and note 2" beside a record of `[2, 3]`; have `operations.agree` return what it took and print that. (Layers; one home.)
- **Suggestion** — the step_end payload key `account` is `driver.ACCOUNT` in the driver but the literal `"account"` in `cli.event_line` (cli imports only operations); give operations a name for it, or have `show` hand cli the account as a field, so the key lives once. (Explicit interfaces.)
- **Suggestion** — `factory/operations.py` `_send_again` spells `factory request --kind … --target …` into a run's stored reason, the first place the control layer writes the CLI's flag names; build it from a cli-owned template (beside `PROG`) so renaming a flag is one edit. (Coupling; layers.)
- **Suggestion** — this run's glue imports other test modules as API again (`tests/test_operations.py` from `tests.test_taking_a_plan_note`, `tests/test_choosing_a_run_kind.py` and `tests/test_taking_a_plan_note.py` from `tests.test_dialogue` `start`, `tests/test_a_run_ends_saying_what_it_left.py` from three); move `start`, `noted` and `over_budget` into `tests/conftest.py`. Goes with the 2026-12-21 step-writer entry. (S9: one home.) Run 20261225-214359-glue-move-2 moved `start` to `tests/drivers/runs.py` and `noted` to `tests/drivers/dialogue.py`, so the two glue files no longer import test modules; left: `over_budget`, `one_question_waits`, `filled`, `WHO` and `HOW_LOUD`, which `tests/test_operations.py` imports from `tests.test_dialogue`; `EXISTING`, `TIDIED` and `sprint`, which `tests/test_untrue_docs_prompts.py` imports from `tests.test_cycle` and `tests.test_sprint_cycle`; and `tests/test_a_run_ends_saying_what_it_left.py`'s remaining imports, carried by "the move after it". Run 20261225-225754-glue-move-3 moved `test_a_run_ends_saying_what_it_left.py` onto drivers, so no glue imports a test module; left, in unit files only: `tests/test_operations.py`, `tests/test_tuning.py`, `tests/test_stages.py`, `tests/test_who_answered.py`, `tests/test_carrier.py` and `tests/test_sign_offs.py` from `tests.test_dialogue`, and `tests/test_untrue_docs_prompts.py` from `tests.test_cycle` and `tests.test_sprint_cycle`.
- The orchestrator, 2026-12-24 (seen in use): run 290 was rejected after every break proved nothing, because its plan put its new scenarios in a table only the workbench's tests loaded, so its glue file run alone refused every test; the build had passed. Before approval, have the plan check (or red) run each new test file alone, as a break will, so a file that only works inside the whole suite is caught while it costs one round, not a whole run.

## From run 20261225-013454-signing-off-scenarios-2 (the operator signs off scenarios before they are built)

- **Suggestion** — `factory/operations.py` `sign_off` and `sign_off_earlier` spell the record's entry keys and the `signed_off` time format, while `factory/sign_offs.py` holds the rest of FR-203's format; give `sign_offs` the two entry builders, so the format has one home inside the hand-built gate. (S9: one home; layers.)
- **Suggestion** — `factory/operations.py` `as_shown` is a public operation that returns Markdown and makes control import presentation; let `cli` take the renderer as presentation may (or name why FR-038 forbids it), keeping only `sign_off`'s `shown` call in control. (S5; layers.)
- **Suggestion** — `factory/operations.py` `start_next` (line 314) and `_restart_if_moved` (line 407) each spell "; abandon it and request again"; give the remedy one constant. (S9: one home.)
- **Suggestion** — `tests/conftest.py` `signed_off` and `tests/test_sign_offs.py` `test_a_sign_off_is_refused_committing_nothing` respell `sign_offs.record_path`; call it. (S9: one home.)
- **Tidy** — `checks._feature_files` should call `sign_offs.is_operators`, so the rule for which features are the operator's has one home (hand-built: the orchestrator). (The plan's tidy.)
- **Tidy** — the gate's calls in `factory/operations.py` (`request`, `start_next`, `_restart_if_moved`) are not hand-built, so a run could remove them; decide how to guard them. (The plan's tidy.)
- **Tidy** — a `hand_built` entry naming a single `.feature` file leaves its `.sign-offs.json` record outside the hand-built gate, so a run could write one. (The plan's tidy.)
- **Tidy** — the `@wip` tag cannot be used as described: a run may not edit a hand-built feature to take it off, and the sign-off covers the file's exact bytes, so taking it off needs a new sign-off; decide by hand the sentences, or the tag itself, in `docs/manual.md` ("The operator's scenarios: run, and passing"), `README.md` ("A scenario you write ahead of its run is tagged `@wip`") and `factory/checks.py` (the comment above `scenarios_bound`, and on `TAG_LATER`). (The plan's tidy; run 20261226-020211-tidy-beside-unbuilt.)
- **Tidy** — `factory/feature_markdown.py` reads only English Gherkin keywords. (The plan's tidy.)
- **Tidy** — `sign_offs.unsigned` makes two git reads per feature per check; `git cat-file --batch` is the remedy if it is ever slow. (The plan's tidy.)
- **Tidy** — a codebase that moves to SHA-256 objects must sign every feature off again: the records hold SHA-1 ids. (The plan's tidy; coupling to git's object format.)

## From run 20261225-125242-one-scenario-at-a-time-2 (building one scenario at a time, Part B)

- **Suggestion** — `factory/records.py` `Building`: give it `title` and `position` (i, n), so `inputs._scenario` and `run_record.step_message` stop each splitting `"<file>: <title>"` and counting `len(built) + 1` of `len(to_build)`. (S9: one home.)
- **Suggestion** — `factory/run_record.py` `_failing` reads checks' stored `tests_fail_first` row and its `failing["count"]`; have `records.Turn` carry the count, read in records beside `to_build`, so checks' stored format has one reader outside checks. Goes with the `to_build` tidy below. (Coupling to a stored format.) Since run 20261225-201044-guard-scenarios-at-red, `_failing` also shows a red passed on guards as "failed (0 failing)": let the `Turn` say every new test held as a guard, and give `test_the_records_failing_cell_says_how_red_failed_its_scenario` (`tests/test_building_scenarios.py`) a row for it.
- **Suggestion** — `run_record.write` now takes `workflow`, and its four callers (`driver.end_run`, `operations.approve`, `_reopened`, `_answer_batch`) each pass `driver.workflow_of(...)`; move `workflow_of` below `run_record` (it uses only config, workflows and speckit; beside `workflows.workflow_for`, hand-built) and let `write` choose it. (S9; layers.)
- **Suggestion** — `factory/driver.py` `Doing.building` and `factory/inputs.py` `Sources.scenario` are typed `object`; type them `records.Building | None`, which both modules already import. (Explicit interfaces.)
- **Suggestion** — `factory/records.py` `_scenario_start` and `building` each work out the scenario's index from `min(len(greens), …)`, one capped at the end and one at the last; derive the start from one index function. (S9: one home.)
- **Suggestion** — `factory/run_record.py` `_written_by` (complexity 17, moved out of `step_message` as it was): name the walk back to a sent-back writer's first attempt as a function of its own. (Ideal: readable top to bottom.)
- **Tidy** — the workbench's run story does not group steps by scenario; only the run's record does. (The plan's tidy.)
- **Tidy** — "the latest passing `test` since the baseline" is worked out in `records._scenario_greens` and in the hand-built `checks._known_at_red`, and the baseline's `to_build` key is written by checks and read by records; give both one home (hand-built: the orchestrator). Since run 20261226-020211-tidy-beside-unbuilt, `records.scenarios_left` also reads checks' `left` key, `tests_pass` and `scenarios_pass_since_baseline` both read the baseline's `scenarios` key, and "the value of key K among a step's kept checks" is spelled five times (`checks._scenarios_before`, `_known_at_red` twice, `records._scenario_greens`, `scenarios_left`); one reader `kept(step, key)` beside the store would serve all. (The plan's tidy; S9; coupling to a stored format.)

## From run 20261225-155209-steps-and-drivers (scenario glue speaks through a step vocabulary and drivers, FR-206)

- **Suggestion** — `tests/test_steps_and_drivers.py` `_reaching` picks its whole script and feature from a `ctx["goes_on"]` flag the Given steps set, so one When sentence means two runs; let each Given put its feature and script in `ctx` and the When only drive them. (Ideal: readable top to bottom.)
- **Tidy** — a scenario glue file placed under the vocabulary or drivers (e.g. `tests/steps/test_x.py` binding `scenarios(...)`) escapes FR-206 entirely, and the vocabulary and drivers are not judged themselves; judge any file that binds scenarios wherever it lives. (The plan's tidy; plan note 8.)
- **Tidy** — only imports a run adds are judged, so on a refusing codebase a new step added to a glue file whose own-code import predates the run is not caught. (The plan's tidy; plan note 10.)
- **Tidy** — FR-206 reads only Python glue, only code under the root, `src/` and the test paths, and cannot name behave's `features/steps/` (outside `test_paths`, hand-built by default). (The plan's tidy.)
- **Suggestion** — `factory/checks.py` `_test_functions` still walks `test_paths` with its own `rglob`, which reads nothing for a file entry that `glue.python_files` reads; have it call `glue.python_files(ctx.checkout.path, ctx.target_config.test_paths)` so "the Python files under these entries" has one home (hand-built: the orchestrator). (S9: one home.)
- **Suggestion** — `tests/test_glue.py` `held_to_layers` reads the manual, splits its sections and flattens whitespace by hand, as `tests/test_coordinator.py` `read`/`flat` and `conftest.section` already do, and re-asserts `glue_layers`, which `tests/test_docs.py` checks for every input; move `read` and `flat` to `tests/conftest.py`, use them, and drop that row. (S9: each behaviour tested once.)
- **Suggestion** — `Workspace.create(target, tmp_path / "ws", "factory/1-…", git(target, "rev-parse", "HEAD"))` is spelled out in nine test files (this run added two in `tests/test_glue.py`); give `tests/conftest.py` one `checkout_of(target, tmp_path)`, so a change to `Workspace.create` is one test edit. (S9: one home; coupling to an internal constructor.)

## From run 20261225-184118-glue-move-1 (the workbench's scenario glue onto a step vocabulary and drivers, FR-206)

- **Tidy** — "the operator opens the page" (2 copies) and "the operator opens the workbench with the token …" (4) still mean different things per glue file in `tests/workbench/`; give each one meaning per door in `tests/steps/workbench/`. (The plan's tidy; S9.)
- **Tidy** — `tests/drivers/workbench/asking.py` `ask` and `launching.py` `start_workbench` write into the glue's `ctx` dict; have drivers return values and leave `ctx` to the steps. (The plan's tidy; explicit interfaces.)
- **Tidy** — FR-206's `own_path` (`factory/glue.py`) does not resolve a bare import of a module in a non-package folder (`from talking import send`), so such a reach goes unseen. (The plan's tidy.)
- **Warning** — `tests/steps/workbench/over_http.py` and `in_browser.py` define the same "the workbench is started …" sentences with different bodies, so a glue file that star-imports both doors gets whichever pytest-bdd happens to match first; say "one door per glue file" in `tests/steps/__init__.py`, or give the browser door its own sentence. (Coupling to a library's unstated behaviour; S9.)
- **Suggestion** — `tests.drivers.*` imports from a lone workbench file only because `tests/__init__.py` makes pytest's default `prepend` mode, or the editable install's `.pth`, put the checkout root on `sys.path`; state it once as `pythonpath = ["."]` in `pyproject.toml`'s `[tool.pytest.ini_options]`, so pytest's planned move to `importlib` mode or a non-editable install does not break all 15 glue files. (Coupling; one place.)

## From run 20261225-201044-guard-scenarios-at-red (red settles on the run's own tests when none fails)

- **Tidy** — a new test skipped in the focused run counts as neither held nor failed, so it is never judged at red: a run whose new tests are all skipped falls back to the whole suite, and a named held test beside a skipped new one passes red with the skipped one unjudged (`factory/checks.py` `_run_alone`, `_holding`; hand-built: the orchestrator). (The plan's tidy.)
- **Suggestion** — `tests/test_narrow_red.py`'s new row asserts `"2 passed"` in red's output, pytest's summary text, though `tests/drivers/red.py` `names_red_ran` was added as the one place that tells what red ran; give the table's `ran` column a set of test names checked with `names_red_ran`. (Coupling to pytest's output; S9: one home.)
- **Suggestion** — `tests/drivers/red.py` spells `red-report.xml` in `NARROW`, `NARROWED`, `STRICT` and `names_red_ran`; name it once (`REPORT`) and build the four from it. (S9: one home.)
- **Suggestion** — `tests/test_narrow_red.py` `test_anything_but_a_new_test_failing_is_settled_by_the_whole_suite_as_before` is now untrue of its name (new tests that hold are settled alone); rename it, e.g. `..._red_falls_back_to_the_whole_suite`, in a run whose test writer names it in `already_true` by the new name. (Ideal: readable top to bottom.)

## From run 20261225-214359-glue-move-2 (the dialogue and sign-off glue onto drivers, FR-206)

- **Suggestion** — `tests/drivers/sign_offs.py` `codebase` calls `config.factory_toml` beside `tests/drivers/runs.py` `settings_file`, and `runs.py` also holds the settings, `init_target` and the lead's answers; move the settings wrappers to one `tests/drivers/settings.py` that `codebase` calls, so `config`'s settings API is reached from one driver. (Layers; S9: one home.)
- **Suggestion** — "the document step's prompt is written" means two different runs in `tests/test_the_documenters_work_shown.py` and `tests/test_keeping_the_docs_true.py`; give it one meaning in a `tests/steps/` module. (S9: one sentence, one meaning.)
- **Suggestion** — `tests/test_questions.py` `start` is `tests/drivers/runs.py` `start` with its defaults, and `tests/test_rulings.py` `start` is its run alone; delete both and call `runs.start`, so a change to how a scripted run is requested is one edit. (S9: one home.)

## From run 20261225-225754-glue-move-3 (the run-driving glue onto drivers, FR-206)

- **Suggestion** — `factory/glue.py` `driver_names` lists only top-level `def`s and classes, so the constants a driver offers (`WRITE_TESTS`, `REVIEW`, `REWORK`, `QUESTION`, `NOTES` …) and `tests/drivers/runs.py`'s `FakeAgent` are not shown to test writers; list them too. (Explicit interfaces; a code run.)
- **Suggestion** — `tests/drivers/breaks.py` `Records` and `tests/drivers/red.py` `WrittenBy` are near-identical stand-ins for the store's `steps` table; give them one home. (S9: one home.)
- **Warning** — `tests/drivers/routes.py` `what_follows` and `told_of_failure` call `carrier._engine_inputs` and `inputs.INPUTS["failure"]`, and `tests/drivers/breaks.py` `tried` patches `checks._tests_judged`; give `factory/carrier.py` or `factory/checks.py` one public seam serving both drivers, so a refactor of those privates does not break them. (Coupling to internals.)
- **Suggestion** — `factory/glue.py` `is_glue` matches `scenarios(...)` by the called name alone, so a unit test calling `operations.scenarios(...)` counted as glue (`tests/test_sign_offs.py`, until run 298); match only a bare `scenarios` or `pytest_bdd.scenarios`. (FR-206; a code run.)
- **Suggestion** — `tests/drivers/breaks.py` `tried` opens `tmp_path/"stderr.txt"` for the CheckContext and never closes it; close it, as `_reading` now does for the stores. (Python 3.13 ResourceWarning.)
- **Suggestion** — `tests/drivers/runs.py` `_reading` closes the store through `store.db.close()`, the Gateway's sqlite handle; give `factory/store.py` `Gateway` a `close()` (or make it a context manager) and call that, so a change to how the store holds its connection is not a test edit. (Coupling to the store's internals; S3.)
- **Suggestion** — `tests/conftest.py` `cycle` still returns `open_store(home)`, writable and never closed, as its third value, which every glue file now discards; drop it (unit callers read through `tests/drivers/runs.py`) or open it through `_reading`, closing the last unclosed store in the scripted run. (Python 3.13 ResourceWarning; one place.)
- **Suggestion** — `tests/drivers/runs.py` holds five sections and about seventy names (scratch codebases, speakers' replies, the scripted run, driving, reads); split it along its section comments into `codebases.py`, `scripts.py`, `runs.py` and `recorded.py`, with the settings wrappers going to the `settings.py` entry above, so `driver_names` shows test writers short lists by purpose. (S9: each piece has one obvious place.)
- **Suggestion** — `tests/drivers/runs.py`'s reads take `home` while `to_the_end` and `_question_waiting` find it through `config.home()`, so glue steps now ask for the `home` fixture only to hand it back; pick one way the drivers locate the factory's store. (Explicit interfaces; S9.)
- **Suggestion** — `tests/drivers/breaks.py` spells `red-report.xml` and `scenarios.json` again in `BDD`, `SCENARIOS` and `REPORTS_IGNORED`; build them from the `REPORT` name the `tests/drivers/red.py` entry above asks for. (S9: one home.)
- **Suggestion** — `tests/drivers/routes.py` `store` and `tests/drivers/breaks.py` `tried` reach glue by `# noqa: F401` imports (four files) and lean on conftest's `home` fixture by name; register the fixture drivers once with `pytest_plugins` in `tests/conftest.py`, so a fixture is not one import per glue file and a local name cannot shadow it unseen. (Coupling to pytest's module-namespace fixture lookup.)
- **Suggestion** — `tests/drivers/routes.py` `store` returns `open_store(home)` writable and never closed, now shared by four test files; yield it and close it after the test, as `_reading` does. (Python 3.13 ResourceWarning; one place.)

## From run 20261226-020211-tidy-beside-unbuilt (a tidy is held to the scenarios that ran before it, FR-207)

- **Suggestion** — "the prompts the fake agent gave persona X" is filtered by `call["persona"].startswith("# Code writer")` and the like in `tests/test_tidying_beside_an_unbuilt_feature.py`, `tests/test_sprint_cycle.py`, `tests/test_tuning.py` and `tests/test_dialogue.py` (which has its own helper); give `tests/drivers/runs.py` one `prompts_to(fake, persona)`, so retitling a persona file is one edit. (S9: one home; coupling to the persona files' headings.)
