# Run 289: accepted

*A change run, started 2026-12-24 20:39 UTC, took 154m 56s, an estimated $30.97 of agent time.*

## The request

Small fixes from use: four problems seen while running the factory on 2026-12-23 and 24, decided by the operator on 2026-12-24 ("yeah that all looks good" to doing them as one batch; "yes" to the scenarios). The change record is specs/001-near-loop-factory/changes/2026-12-24-small-fixes-from-use.md. Each is a behaviour change with its tests first.

Scenarios: signed off by the operator and committed on main: features/a-run-ends-saying-what-it-left.feature, features/the-documenters-work-shown.feature, features/taking-a-plan-note.feature and features/choosing-a-run-kind.feature. The run writes their glue; it never edits features/. The first scenario of a-run-ends-saying-what-it-left.feature (the final review's own try at strengthening) was built by hand in a gate the operator keeps (merged at a2ed6e0); it holds already, so its glue is a guard.

The problems:
1. A run ended "accepted" while a step's findings had been recorded and left, its tries used (the final review's, in that case), and nothing in the end line said so; the operator would take it as clean. An accepted run whose findings were left says so, naming the step.
2. The documenter's first search over a whole codebase came back too large to use, because the history files (run records, retros, the changelog's earlier entries) name everything; it narrowed and passed, but the operator read it as giving up. And its log ended "Here is the account for the operator." with nothing after it, because the account is shown only in the run record written at the end. The documenter starts with the history left out of its searches, and its account is shown with its step while the run goes on, in the command line's step view and the workbench alike.
3. A note raised on a plan and not taken reaches the build only through another round of planning, about $1-4 each time, even for a one-line correction. The operator can take chosen notes when agreeing to the plan, naming each by a number the plan shows, and no planning round runs; the test writer and builder get the taken notes as part of the plan.
4. A request that said it changed no behaviour was sent as a change run, which must start from a failing test; it was caught only at the plan and abandoned. Before any plan, such a request gets the operator asked whether it should be a tidy of the code or of the tests. How it is noticed is the dialogue's to design; a question the operator answers is the outcome, not a refusal.

Standing: the factory's own gates and guards are hand_built in .factory.toml; a plan that needs one changed names it for the orchestrator to write by hand. The architect does its usual backlog bookkeeping for the entries this run answers (docs/backlog.md, the operator's and the orchestrator's entries of 2026-12-23 on these).

## Sent back with

- Take these notes into the plan (the orchestrator, 2026-12-24): (1) the plan check's driver note: the account lookup in recorded guards reply is not None and isinstance(reply.envelope, dict), and a passed code step joins the [guard] case with no account. (2) the plan check's scenario-2 glue note for fix 3: check that note 2 appears in the write_tests and build prompts after the 'Notes taken into the plan' heading and before the not-taken heading. (3) the architect's and the plan check's _reopened note for fix 4: a tidy answer on a run that ended needs-me is ended straight through _end_unbuilt after _resumable, never through _reopened, so no resume is recorded that never happened. (4) the architect's _numbered note: one helper renders 'Note {n}, {note}' for proposal() and so_far. (5) the plan check's estimate note: take the estimate from the planner reply alone, as now, and say so. Section A stays as it is unless a note needs it; the orchestrator writes it by hand after the plan is agreed. FR-130 is added to the merge list.

## The dialogue

### Round 1

The analyst:

- nothing to raise

The planner (aligned: no; how much dialogue this needs: One round of questions: the code settles three of the four problems, and the fourth turns on who notices a request that changes no behaviour, which affects your hand edits and what the fix costs, so only you can choose.):

- Asked (Q855): A change request whose text says it alters no behaviour must be noticed before the factory asks you whether it should be a tidy of the code or of the tests. What notices it? a) the factory, matching the request's words when it is made, at no agent cost (misses a paraphrase) — recommended  b) the dialogue's analyst, reading the ask in round 1 (catches a paraphrase; needs a field added to its reply in factory/workflows.py, which you would write by hand on main before approval)
  Answered by the operator: b
  Checked against the rulings: Read the constitution on main (S2 says fuzzy work goes only through declared discrete operations, with a stronger discrete layer as the first remedy, but it does not choose between a fragile word match and an agent reading through a declared field), the change record (it leaves the noticing to the dialogue), the backlog's 2026-12-23 and 24 entries (none covers this case), and the manual's "Tidying" and "Planning is a dialogue"; none of them decides who notices.

The architect:

- Asked (Q856): Before planning, a request sent as a change run that says it alters no behaviour gets asked: should it be a tidy of the code or of the tests? If you answer 'tidy', what should the run do? a) become that tidy and carry on planning it, same run  b) end, telling you the factory request command to send it as a tidy
  Answered by the operator: b
  Checked against the rulings: I read the change record (specs/001-near-loop-factory/changes/2026-12-24-small-fixes-from-use.md, item 4: 'asked about before any plan'), features/choosing-a-run-kind.feature (it stops at the question), the constitution on main (.factory-main/.specify/memory/constitution.md; S8 says a change starts from a failing test but not what a tidy answer does), the backlog on main and contracts/workflow.md (a run's kind is stored on the run, and driver.workflow_of decides its workflow from it). None says whether a run's kind can change after it is requested, and the ask says only that the question is the outcome, not a refusal. Both shapes fit that, at different costs.
- Blocking: Item 1: the rule for when a step's findings are left (factory/engine.py:315-317, where a capped Rework route passes the run on to its `then` step) and the accepted end line (factory/engine.py:330) are both in factory/engine.py, which .factory.toml lists as hand_built. The plan must name that engine change for the orchestrator to write by hand: for example, Run carries the step whose findings were left, or next_step takes a `left` input from the records, and the End reason names it. The build must not re-derive `_taken`'s rule in carrier.py or run_record.py to get around the guard.
- Blocking: Item 4: on the auto cycle, a question the `plan` step asks goes to the lead (workflows.LEAD, `answer_question`), which answers from documents and could settle 'tidy or change?' itself. The scenario needs the operator asked before any plan, so the plan must say how this question reaches the operator on both cycles. If that needs factory/workflows.py, which is hand_built, the plan must name that change for the orchestrator.
- A note for the planner: Item 1: keep `accepted` as the outcome and put the left findings in the End reason, so store.py's CHECK on outcome, OUTCOMES and every reader of run.outcome stay as they are; cli.py:227, cli.py:300 and run_record.py:175 already print the reason.
- A note for the planner: Item 1: say in the plan that 'left' means only a capped route that passed the run on to another step (converge's `rework` and `weak_then`, check_scenario_breaks' found-again route). An advisory step's failure (engine.py:298) is not counted, because its findings go to the backlog by design.
- A note for the planner: Item 2: since `factory show --step` and the workbench's step page already render the step's output, the fix that will fail first is in the log: let the `step_end` event (factory/driver.py:110) carry a reply's `summary` for any step that gives one, rather than add a documenter-only view in each front end. The CLI and workbench then show it from one place.
- A note for the planner: Item 2: in prompts/document.md, name the history to leave out from where the factory already defines it (the run records' folder that run_record writes, the retros' folder, docs/backlog-done.md) rather than as a fresh literal list. Also note that a search tool cannot skip part of a file, so 'the changelog's earlier entries' can only be advice to read the top of CHANGELOG.md.
- A note for the planner: Item 3: keep notes as data, not text. One function in factory/dialogue.py should give a round's notes in order, from the speakers' replies that the round event already names in `said`. proposal() then numbers them from that function, and agree's --take picks from the same function, so the number shown and the number taken cannot drift apart. Never parse the plan's markdown.
- A note for the planner: Item 3: agree's paused-draft path (factory/operations.py:428) calls dialogue.proposal without notes. Route it through the same notes function, so a paused plan shows numbered notes too.
- A note for the planner: Item 3: record taken notes as a new plan version, rendered by proposal() with a 'Notes taken into it' section that replaces their entries in the not-taken list. The test writer and builder then get them through the existing {{plan}} input, with no new input, and the plan history shows what was taken.
- A note for the planner: Item 4: put the instruction in prompts/run_kinds/change.md, the one home for what each kind of run is told (contracts/workflow.md), rather than in each planning speaker's prompt.
- A note for the planner: Backlog: the plan should name, for the architect to close, these docs/backlog.md entries of 2026-12-23: the documenter's search ('The documenter's first search over the whole repo came back "too large to use"…'), its unseen account ('The documenter ends its log with "Here is the account for the operator."…'), taking notes ('a plan's "notes raised, not taken" can only reach the build through another dialogue round…'), the end line ('a run reported "accepted" while its converge step's verdict was "failed"…'), and converge's shared once ('converge's `weak_then` route is `Rework("strengthen_tests", at_most=1)`…'), which was built by hand at a2ed6e0 and is guarded by this run's first scenario.

The plan check:

- A note for the planner: The glue for scenario 1 of features/a-run-ends-saying-what-it-left.feature (the final review's own try at strengthening) should be marked as a guard on existing behaviour, since the hand-built change at a2ed6e0 already makes it hold; it cannot fail before the build.
- A note for the planner: For fix 3, the plan should say where the note numbers come from and that they stay the same between the plan the operator reads and the approval that names them, so that 'take note 2' cannot quietly pick up a different note after a later round renumbers them; a number that names no note should be refused out loud.
- A note for the planner: For fix 3, the plan should say how taken notes reach the test writer's and builder's prompts as part of the plan, and give the scenario's last Then a test that checks those prompts, not only that a note is stored as taken.
- A note for the planner: For fix 2, the account must show in the command line's step view and the workbench alike, as the ask says; the plan should test both views, or the one data operation both are shown to read from, so neither view is left uncovered.
- A note for the planner: For fix 4, the plan should say which step asks the question and what happens to the operator's answer (the run kind changes to a code tidy or a test tidy), so that a request sent as a change that says it alters no behaviour never reaches a plan before the question is answered.
- A note for the planner: If any fix needs a gate or guard that .factory.toml marks hand_built, the plan should name it for the orchestrator to write by hand rather than give it to the builder.
- A note for the planner: The plan should quote the docs/backlog.md entries of 2026-12-23 (the operator's and the orchestrator's) on these four problems for the architect to close after the build.

### Round 2

The analyst:

- nothing to raise

The planner (aligned: yes; how much dialogue this needs: Round 2 ends it: the operator's two answers (b to Q855: the analyst notices; b to Q856: a tidy answer ends the run with the request command) settle the one open choice, and the code settles the rest.):

- Declined, with its reason: Architect, blocking (item 4, both cycles), declined for the auto cycle only: the operator's b to Q855 puts the noticing in the dialogue's analyst, which only the sprint cycle has. On that cycle the question is the factory's own, asked in the batch, and never goes to the lead. No ruling covers the auto-cycle gap, so it is listed for the backlog.
- Declined, with its reason: Architect note (put the instruction in prompts/run_kinds/change.md): declined, because only the analyst notices (Q855 b), and driver.validate requires its reply field to be described in its own prompt. The analyst's prompt is that one home, and the factory's question, not a prompt, does the asking.
- Declined, with its reason: Architect note (name the history from where the factory defines it), declined in part: no code constant holds docs/retros/, and adding an input would need a workflows.py change. So the fragment writes docs/runs/ and docs/retros/ as document.md:23 and retro.md:60 already do, and takes backlog-done from its existing {{backlog_done_file}} input. The changelog advice is taken.
- Declined, with its reason: Plan check note (the run kind changes to a code tidy or a test tidy): declined, because the operator answered b to Q856: the run ends and tells the factory request command to send it as a tidy.

The architect:

- Blocking: Fix 3, factory/operations.py agree: recording the agreed version as `revised` with the comment 'notes 2, 3 taken into version V+1' breaks what `revised` means (the operator sent the plan back). inputs._request (inputs.py:41) would add that comment to the request the test writer and builder read as 'The operator added, when sending an earlier plan back', inputs._operator_feedback and run_record.py:154 would list it as 'Sent back with', records.sent_back_at would count it as a send-back, and dialogue._fate would show 'replied to, not agreed'. Mark the earlier version with a decision of its own, `superseded`, added through store._widen as `agreed` and `stale` were (store.py:160) with a FATES entry, and keep the taken numbers only in the `agreed` event's payload.
- A note for the planner: Fix 3, factory/dialogue.py round_notes: tie the numbers to the plan, not to 'the last closed round'. Take the notes from the round whose event payload's `plan` equals the pending version, or for a paused draft from the round whose `said` holds the draft's step id. A paused dialogue whose last round wrote no plan would otherwise number a later round's notes against an earlier draft.
- A note for the planner: Fix 4, factory/operations.py _answer_batch: ending the run on a tidy answer skips Workspace.of(run).remove(), which abandon does (operations.py:471) before end_run and start_next. Put that tail in one helper both paths call, so a tidy answer leaves no orphaned checkout.
- A note for the planner: Fix 4: put the rule for when the run-kind question is asked (a change run, the analyst says yes, not yet asked) and kind_chosen in the A1 engine change, beside engine.spend_more. dialogue.py's docstring says what a round's end means is decided in engine.py, and it puts this rule under the hand-built guard with the budget rule it copies.
- A note for the planner: Fix 1: the build's test_defect route (workflows.py:51) also passes on at line 317 for a repeat report that was never capped, and then the test step decides the matter. If the operator finds 'left from the build step' a false alarm in the end line, the place to narrow it is a flag on Rework, in engine.py, rather than special-casing in the carrier.

The plan check:

- Blocking: Section A says the suite stays green on main, but A1's `return Run(route.then, left=step.name)` makes these existing expectations unequal (Run is a frozen dataclass compared by every field): tests/test_mend_per_defect.py:39-44 (Run("test")), tests/test_survivors.py:80 (Run("check_scenario_breaks")) and :84 (Run("retro")), tests/test_trying_breaks_quickly.py:188 and tests/test_workflow.py:202 (Run("retro")). The builder may not edit tests/, so the build's test step would fail. Fix: in A3, have the orchestrator update those expectations to carry `left=` (e.g. Run("retro", left="converge")) in the same hand-built commit, and say so in the plan.
- Blocking: Fix 3 marks the old plan version `revised` with a factory-written comment ("notes 2, 3 taken into version V+1…"). Every reader of a `revised` plan takes its comment as the operator's: inputs._request (factory/inputs.py:41) would add "The operator added, when sending an earlier plan back: - notes 2, 3 taken…" to the request every later step reads, the test writer and builder included; inputs._operator_feedback (inputs.py:152) and the run record's "Sent back with" (run_record.py:154) would show it as a send-back; records.sent_back_at counts it; dialogue._fate calls it "replied to, not agreed". Fix: decide the old version `revised` with no comment (comment=None), so _request, _operator_feedback and run_record skip it, and record what was taken only in the `agreed` event's `took` and the new version's "Notes taken into the plan" section. Add a test that driver.prompt for `build` after `agree --take` holds no "sent back" text.
- A note for the planner: The plain cycle (the default for a codebase that names no cycle, manual.md:487) has no analyst, so a change there still reaches a plan without the question; the plan should state plainly that it reads the operator's b to Q855 as narrowing item 4 to the sprint cycle, or the final review may read the backlog entry as item 4 applied in part.
- A note for the planner: A1's `Run(route.then, left=step.name)` also fires when `_taken` refuses the build's test_defect route because the report names only tests already reported (once_per_test), not only after its two mends as the plan says; say which is meant, or tell the two apart.
- A note for the planner: dialogue.close_round's docstring lists the factory's own questions as 'where the agents are stuck or the budget is spent'; add the run-kind question, and update proposal()'s docstring for taken notes.
- A note for the planner: The sentence 'Reply with any you want taken.' being replaced should also be searched for in docs/manual.md, for the documenter.
- A note for the planner: A tidy answer ends the run `rejected`, which can read as the refusal the ask rules out; the reason text carries the meaning, so make sure it opens with what to do rather than with the outcome.
- A note for the planner: Verified by reading the source: engine.py:312-318 (capped route), records.events_since, store.py:160 (plan decisions allowed), inputs._plan (the last approved plan's text), and close_round naming its speakers' records in the round event's `said`; fix 1 scenario 2 (weak_then twice, then on to retro) is consistent with workflows.py:187 and _taken's count of the route's own send-backs.
- A note for the planner: Unverified: that driver.validate requires every reply field to be described in the analyst's prompt (A3 rests on it).

### Round 3

The analyst:

- nothing to raise

The planner (aligned: yes; how much dialogue this needs: Round 3 ends it: the operator's two answers (b to Q855, b to Q856) settled the only open choices, and every round-2 point is taken or declined against the code, so nothing is left for the asker.):

- Declined, with its reason: Plan check, blocking (decide the old version `revised` with comment=None): declined for the architect's `superseded` decision, which meets the same aim. records.sent_back_at (records.py:206) counts every `revised` plan whatever its comment, so it would reset attempt counting as if the operator had sent the plan back, and dialogue._fate would read 'replied to, not agreed: None'. The point's test (no 'sent back' text in the build's prompt after agree --take) is taken.
- Declined, with its reason: Architect note (narrow 'left from the build step' by a new flag on Rework): declined in favour of the existing `once_per_test` field. The build's test_defect is the only once-per-test route, and FR-150 already has its `then` step decide the matter, so no workflows.py change and no edit to tests/test_mend_per_defect.py are needed.

The architect:

- A note for the planner: Fix 3, factory/dialogue.py `_notes_of`: close_round adds the plan before it records the round event whose `said` names the speakers' records, so `_notes_of` cannot take that event; have it take the speakers' records (name to step record) in speaking order, and have `round_notes` look those records up from the event's `said`, so close_round and agree share one function.
- A note for the planner: Fix 3, factory/dialogue.py: 'the round that wrote plan version V' is looked up twice, once by `round_notes` and once by agree for the planner reply it renders again; give it one home (e.g. `_round_of(store, run_id, version)`, falling back to the latest draft's round) that returns the closed round, and take both the notes and the planner reply from it.
- A note for the planner: Fix 3, factory/dialogue.py `so_far`: the transcript above it already lists the draft round's notes as unnumbered 'A note for the planner' lines, so a numbered list after the draft shows every note twice in two forms; number those transcript lines from the same `_notes_of` order instead, so the paused view shows each note once, with the number `agree --take` uses.
- A note for the planner: Fix 1, factory/engine.py `_accepted_reason`: cli.ended prints `{outcome} — {reason}`, so a reason that starts with 'accepted with findings…' reads 'accepted — accepted with findings left…'; start the reason with 'with findings left for the merge, from the converge step; …' so the line reads once and still matches the scenario's wording.
- A note for the planner: Section D: the hand-built change at a2ed6e0 (both converge routes now `new_work`, each counting its own send-backs) also answers two older entries; name them for the architect to close: docs/backlog.md:224 ('converge's `weak_then` … is not taken when `check_survivors` already sent the run to `strengthen_tests`; decide whether it should be `new_work`') and :226 ('`rework_at_most` on converge sets two caps with different counts …').

The plan check:

- Blocking: Section C marks three cases as new that pass before anything is built, and red refuses a new case that passes unless the test writer lists it in already_true, which it may do only where the plan marks a guard (factory/checks.py:811-817, FR-176). (1) tests/test_carrier.py 'a run with nothing left ends with ACCEPTED_CLEAN and no left event': A1 is on main, so next_step with the default left=() already gives ACCEPTED_CLEAN, and nothing records a 'left' event yet. (2) tests/test_cli.py, the event_line case 'one without prints one line as before': that is today's output. (3) tests/test_carrier.py, the step_end case 'a failed step, or a reply without a summary, has none': no step_end payload has an account today. Fix: mark these three cases [guard] in section C, so the test writer names them in already_true.
- A note for the planner: Fix 2 scenario 1 glue: 'docs/runs/' is already in the documenter's prompt (prompts/document.md:23) and the backlog_done_file value already is too (prompts/fragments/true_docs.md:21), so those two checks would pass with the new Searching section missing; take the text from '### Searching' to the next heading and check all four names there.
- A note for the planner: Fix 2 scenario 2 glue: factory show --step already prints the summary X under '--- what it produced ---' (cli.py:356); check for X only in the text after '--- what happened ---', or it passes before the build.
- A note for the planner: Fix 4, tests/test_dialogue.py 'in round 2, after c, an analyst saying yes again asks nothing': reach round 2 by answering c to the run_kind question round 1 really asked, and check that question exists; a store seeded with a literal 'run_kind' question would pass before the build, because asking nothing is today's behaviour.
- A note for the planner: workbench/story.py SETTLED_IN_WORDS has no 'superseded', so the workbench falls back to the raw word without complaint; add plain words for it (e.g. 'agreed, with notes taken into the next version') and a case in tests/workbench/test_story.py's parametrised table.
- A note for the planner: specs/001-near-loop-factory/contracts/run-store.md:59 lists the plans CHECK values ('stale' at version 6); add it to the 'left for the operator at merge' list for 'superseded' at version 10.
- A note for the planner: dialogue.waiting's 'next' for agreement ('factory plan, then factory agree, or reply with factory revise') and orchestrator/playbook.md:140 (bring a note as a reply) could mention factory agree --take; operations.agree's docstring should say it can take notes.
- A note for the planner: Fix 4's end reason says 'as the operator answered' even when the orchestrator gave the answer (FR-139); use the answer's `by`. It also quotes the whole request, which may be several paragraphs, in the one end line and the notification.
- A note for the planner: Verified by reading the source: driver.validate refuses a reply key not named in backticks in the step's own prompt file, not in its fragments (driver.py:508-509), so A3's line in prompts/dialogue_analyst.md is required (last round's unverified claim).
- A note for the planner: Verified: after the v6 migration the plans CHECK holds 'approved','stale' (store.py:160), so _widen's old-text check finds it and _v10's replacement works.
- A note for the planner: Verified: the A3 list of Run expectations to update is complete; grep of tests/ finds no other == against a Run from a capped non-once-per-test route, and test_mend_per_defect.py:39-44 come from once_per_test routes.
- A note for the planner: Verified: true_docs is attached only to steps with may_change 'docs_but_backlog' (driver.py:294), which are document and mend_docs, and both list backlog_done_file; inputs.fill raises LookupError for a missing input, so a mistake there would be loud.
- A note for the planner: Unverified, resting only on a guard: that the workbench step page shows produced.summary for a finished step while the run is still working; if it does not, the guard fails at red and the builder can fix it in workbench/.

The factory:

- Asked (Q857): The agents have raised blocking points for 2 rounds without settling them among themselves:
- the plan check: Section C marks three cases as new that pass before anything is built, and red refuses a new case that passes unless the test writer lists it in already_true, which it may do only where the plan marks a guard (factory/checks.py:811-817, FR-176). (1) tests/test_carrier.py 'a run with nothing left ends with ACCEPTED_CLEAN and no left event': A1 is on main, so next_step with the default left=() already gives ACCEPTED_CLEAN, and nothing records a 'left' event yet. (2) tests/test_cli.py, the event_line case 'one without prints one line as before': that is today's output. (3) tests/test_carrier.py, the step_end case 'a failed step, or a reply without a summary, has none': no step_end payload has an account today. Fix: mark these three cases [guard] in section C, so the test writer names them in already_true.
What should they do?
  Answered by the orchestrator: Take the plan check's fix: mark those three cases [guard] in section C (the ACCEPTED_CLEAN case with no left event, the event_line case printing one line as before, and the step_end case with no account), so the test writer names them in already_true; each passes before the build, so it is a guard, not new behaviour.
- Asked (Q858): The dialogue has cost $13.46, at its budget of $10.00. Spend up to $10.00 more? yes / no
  Answered by the orchestrator: yes

### Round 4

The analyst:

- nothing to raise

The planner (aligned: yes; how much dialogue this needs: Round 4 ends it: the operator's b to Q855 and b to Q856 settled the only choices that were the asker's, the orchestrator's answer to Q857 settled the one point the agents kept raising, and every other round-3 point is taken here or declined below.):

- Declined, with its reason: Plan check note (fix 4's end reason quotes the whole request): declined for the quoting only (the answer's `by` is taken), because the operator's b to Q856 asks the run to tell the `factory request` command that sends it as a tidy, and `factory request` takes the request's text as its required argument (cli.py:67), so a command without it could not be run.

The architect:

- A note for the planner: Fix 4, factory/operations.py _answer_batch: when the batch waits on a run that ended needs-me, do not call _reopened only to end the run, because it undoes the checkout, takes a snapshot of the factory's own files, commits a 'resumed' message to the run record and may restart from main's head; have _end_unbuilt end it directly.
- A note for the planner: Fix 3, factory/dialogue.py: proposal() and so_far both render 'Note {n}, {note}'; give that line one helper (e.g. _numbered(notes)) so the number shown in the plan and in the paused transcript is written in one place.

The plan check:

- A note for the planner: Fix 2, factory/driver.py recorded: a passed code step has reply None, and a reply's envelope may be absent or not a dict (driver.produced, driver.py:467-474), so the `account` lookup must guard `reply is not None and isinstance(reply.envelope, dict)` rather than read `reply.envelope["summary"]`; add a passed code step to the [guard] case 'a failed step, or a reply without a summary, has none'.
- A note for the planner: Fix 3 scenario 2 glue: the agreed plan's text holds notes 1 and 3 in its not-taken list and would hold note 2 there too if taking failed, so 'driver.prompt for write_tests and build each contain note 2's text' passes with the rule broken; check that note 2 appears in the prompt after the 'Notes taken into the plan, when it was agreed' heading and before the not-taken heading.
- A note for the planner: Fix 3, operations.agree: re-rendering with dialogue.proposal recomputes similar_runs, so the agreed version's estimate may list different past runs from the version the operator read; accept it and say so in the plan, or take the estimate from the planner reply alone as now and note it.
- A note for the planner: Fix 3: spec.md FR-130 says notes beside an aligned plan 'MUST be shown to the asker ... as not taken into it'; add FR-130 to section D's 'Left for the operator at merge' list, since a taken note now sits in its own section.
- A note for the planner: Fix 4, _answer_batch on a run that ended needs-me: `_reopened` undoes the workspace, snapshots the factory and writes a 'resumed' run record only to end the run at once; consider ending it straight through _end_unbuilt after _resumable, so the record does not show a resume that never happened.
- A note for the planner: Verified by reading the source: records.events_since(gw, run_id, kind, since_kind) gives the kind events after the last since_kind event (records.py:342), and operations.approve records an 'approved' event (operations.py:377), so left_for_merge's 'since the last approval' works as planned.
- A note for the planner: Verified: dialogue.allowances already queries questions by {'step': BUDGET} (dialogue.py:98), and records.ask's signature is (gw, run_id, step, asked_by, question, round, measure) (records.py:351), so the plan's KIND query and ask call match.
- A note for the planner: Verified: records.decide acts on the current (latest) plan version and add_plan inserts the next version as pending (records.py:169-182), so agree's order (superseded, then add_plan, then agreed) decides the right rows.
- A note for the planner: Verified: the workbench step detail returns the step's produced object whole (workbench/factory.py:264) and page.html's drawProduced shows each field under its name, so the workbench guard for the account rests on existing behaviour.

The planner proposed plan version 1; it was replied to, not agreed: Take these notes into the plan (the orchestrator, 2026-12-24): (1) the plan check's driver note: the account lookup in recorded guards reply is not None and isinstance(reply.envelope, dict), and a passed code step joins the [guard] case with no account. (2) the plan check's scenario-2 glue note for fix 3: check that note 2 appears in the write_tests and build prompts after the 'Notes taken into the plan' heading and before the not-taken heading. (3) the architect's and the plan check's _reopened note for fix 4: a tidy answer on a run that ended needs-me is ended straight through _end_unbuilt after _resumable, never through _reopened, so no resume is recorded that never happened. (4) the architect's _numbered note: one helper renders 'Note {n}, {note}' for proposal() and so_far. (5) the plan check's estimate note: take the estimate from the planner reply alone, as now, and say so. Section A stays as it is unless a note needs it; the orchestrator writes it by hand after the plan is agreed. FR-130 is added to the merge list..

### Round 5

The analyst:

- nothing to raise

The planner (aligned: yes; how much dialogue this needs: Round 5 ends it: the operator's b to Q855 and b to Q856, the orchestrator's answer to Q857 and the five notes the orchestrator added on 2026-12-24 settle every open point, and all five notes are taken here.):

- nothing to raise

The architect:

- A note for the planner: Fix 4, factory/operations.py _end_unbuilt: its branch for a run that ended needs-me (remove the checkout, set_aside with a reason, tell) and abandon's own needs-me path (operations.py:462-465, which keeps the checkout and tells no one) would set a stuck run aside two different ways; say the difference is deliberate, or list routing abandon's needs-me path through _end_unbuilt as a backlog tidy, since that changes abandon's behaviour.
- A note for the planner: Fix 4, factory/operations.py _answer_batch: the reason's code `f"... as {by} answered ..."` gives 'as operator answered', since `by` is engine.ANSWERERS' bare word, while section C expects 'as the operator answered'; write the article where the reason is built so the code and its tests agree.

The plan check:

- A note for the planner: Verified by reading the source: _answer_batch is reached only after answer() has called _resumable on an ended run (operations.py:547-551), and the 'resumed at …' run_state event comes only from records.reopen through _reopened (records.py:156), so note 3's test (no such event after a tidy answer on a needs-me run) fails before the build, when the run would be reopened, and passes after it.
- A note for the planner: Verified: driver.end_run returns early for an ended run (driver.py:551) and records.set_aside takes no reason today (records.py:127-134), so _end_unbuilt's needs-me branch (set_aside with the reason, then driver.tell) and the new reason argument are both needed, as planned.
- A note for the planner: Verified: driver.produced shows reply may be None and reply.envelope may be None (driver.py:467-474), so note 1's guard covers each shape the [guard] case lists.
- A note for the planner: _end_unbuilt removes the checkout before driver.end_run, so end_run writes no run record (driver.py:557), as abandon already does; it may help to say in _end_unbuilt's docstring that a run that built nothing ends with no run-record commit.
- A note for the planner: so_far's numbered transcript lines should keep the speaker's name, as _notes_of gives 'role: note', so that 'Note 2, the plan check: …' reads the same in the paused transcript and in the plan.
- A note for the planner: The agreed event's payload, {version, took}, would be easier to find tested beside the agree it comes from (test_taking_a_plan_note.py scenario 2) than as a separate case in test_operations.py; either works.

The planner proposed plan version 2; it was agreed, and approved.

Re-checked against the codebase at 3e8fa70c8e, which had moved: accept; found: nothing.

## The approved plan (version 2)

#### Small fixes from use: plan

From the change record `specs/001-near-loop-factory/changes/2026-12-24-small-fixes-from-use.md` and the operator's scenarios in `features/` (signed off 2026-12-24; this run never edits them).

The rulings that apply:

- The operator's **b** to Q855 (this run, round 1): the dialogue's analyst notices a request that says it changes no behaviour, through a new field in its reply, which the orchestrator adds by hand.
  - Only the sprint cycle has a dialogue (`workflows.SPRINT`; `config.cycle` is `auto` or `sprint`). So this plan reads b to Q855 as limiting item 4 to the sprint cycle. A change on the auto cycle (plain or spec kit) has no analyst and is not asked. That gap goes to the backlog (section D).
- The operator's **b** to Q856 (this run, round 1): a 'tidy' answer ends the run, telling the operator the `factory request` command that sends it as a tidy.
- The orchestrator's answer to Q857 (this run, round 3): the three cases that pass before the build are marked [guard] in section C.
- The orchestrator's five notes, added when sending plan version 1 back (2026-12-24, recorded in the dialogue as the reply to version 1). Each is applied where marked **(note N)**:
  1. the account lookup's guard
  2. scenario 2's prompt-order check
  3. a needs-me run ended without `_reopened`
  4. one `_numbered` helper
  5. the estimate from the planner reply alone
  
  The same reply adds FR-130 to the merge list and keeps section A as it is.
- `.factory.toml` `hand_built`: every change to `factory/engine.py`, `factory/workflows.py` or `factory/known_good.py` is written below as code, for the orchestrator.

##### A. Hand-built, for the orchestrator to commit on main before approval

Approval restarts the run from main's head (FR-125), so these are in the build. New arguments have defaults. The orchestrator commits A1 to A3 together and runs the suite green before approving. The tests that pin them (section C) are guards.

###### A1. `factory/engine.py` (fixes 1 and 4)

**`Run` names the step whose findings it leaves:**

```python
@dataclass(frozen=True)
class Run:
    """Carry on with this step. With `left`, the step whose findings this move leaves for the merge: a capped route
    that had its tries passed the run on to its `then` step, the findings recorded and not chased (2026-12-24)."""
    step: str
    left: str | None = None
```

**`next_step`** gains the keyword `left=()`. Add to its docstring: "`left` is each step whose findings an earlier move left for the merge (`Run.left`), oldest first; an accepted end names them."

- Line 317, `return Run(route.then)`, becomes:

```python
                # a route taken once per test hands the matter to its `then` step, which decides it (FR-150)
                return Run(route.then, left=None if route.once_per_test else step.name)
```

- The `END_ACCEPTED` branch becomes `return End("accepted", _accepted_reason(left))`, with:

```python
ACCEPTED_CLEAN = "the tests pass and the review found the result matches the request, the plan and the ideals"


def _accepted_reason(left) -> str:
    """Why a run ended accepted. Where a step's findings were left for the merge, it says so and names each step, so
    the operator never takes the run as clean (2026-12-24). The end line prints it after the outcome, so it does
    not say 'accepted' again."""
    if not left:
        return ACCEPTED_CLEAN
    names = list(dict.fromkeys(left))
    if len(names) == 1:
        named = f"the {names[0]} step"
    else:
        named = "the " + ", ".join(names[:-1]) + " and " + names[-1] + " steps"
    return f"with findings left for the merge, from {named}; the tests pass, and what was found is in the run's record"
```

`cli.ended` prints `{outcome} — {reason}`, so the line reads "accepted — with findings left for the merge, from the converge step; …".

**What 'left' means.** Only a capped `Rework` that is not once-per-test and whose `then` is a step name:

- converge's `rework` and `weak_then`
- check_survivors' found-again route
- check_scenario_breaks' found-again route, where its `then` is a step

What is not counted:

- The build's `test_defect` route (`once_per_test`), whether `_taken` refused it after its mends or because the report names only tests already reported. Either way the test step decides the matter (FR-150).
- An advisory step's failure (`engine.py:298`): its findings go to the backlog by design.
- A `then` that is an End: it ends the run.

**The run-kind rule (fix 4)**, beside `spend_more`:

```python
KIND_CHOICES = {"a": "tidy-code", "b": "tidy-tests", "c": "change"}   # the run-kind question's answers (Q855, Q856)


def kind_in_doubt(run_kind, said, asked_before) -> bool:
    """Is a change run's kind in doubt, so the asker is asked which kind it is before any plan? Only on a change
    run, only when a speaker read the ask as changing no behaviour (the dialogue's analyst: the operator's b to Q855,
    2026-12-24), and only once a run."""
    return (run_kind == "change" and not asked_before
            and any(batch.get("no_behaviour_change") == "yes" for batch in said))


def kind_chosen(answer) -> str | None:
    """The kind of run the asker chose in answer to the run-kind question, by its letter or its name; None for
    neither (refused, so it is asked again). A tidy ends the run, to be requested again as one (the operator's b to
    Q856, 2026-12-24); a change carries on."""
    text = answer.strip().lower()
    return KIND_CHOICES.get(text) or (text if text in KIND_CHOICES.values() else None)
```

**`round_outcome`** gains `asking_kind=False`. Its first test becomes `if asking_kind or any(...): return "questions"`. Add to its docstring: "With `asking_kind` the factory is asking which kind of run this is, so the round waits for the answer whatever the speakers said, and no plan is proposed before it."

###### A2. `factory/workflows.py` (fix 4)

```python
    _speaker("dialogue_analyst", "analyst", "dialogue_planner",
             envelope={"no_behaviour_change": ("yes", "no")}),    # the ask says it alters no behaviour (Q855)
```

###### A3. Kept green in the same commit

**`factory/known_good.py`, `_speaks`:** the analyst's scripted reply gets the field.

```python
    if blocking is None:
        said["no_behaviour_change"] = "no"      # the analyst's (Q855)
    else:
        said.update(blocking=[], notes=[])
```

**`prompts/dialogue_analyst.md`:** one reply line. `driver.validate` requires it: driver.py:508 refuses a reply key that is not named in backticks in the step's own prompt.

> - `no_behaviour_change`: yes when the ask says, in any words, that it changes no behaviour (a rename, a move, a tidy); else no. On a change run, yes has the factory ask the asker, before any plan, whether it should be a tidy of the code or of the tests

**`tests/conftest.py`:** `speaks()` gains `no_behaviour_change="no"`, put in the analyst's batch when `blocking is None`. Any other fixture that builds an analyst reply by hand and fails without the field is fixed too.

**Expectations that `Run.left` makes unequal** (`Run` is a frozen dataclass compared by every field). The orchestrator updates each:

- `tests/test_survivors.py:80`: `Run("check_scenario_breaks", left="check_survivors")`
- `tests/test_survivors.py:84`: `Run("retro", left="converge")`
- `tests/test_trying_breaks_quickly.py:188`: `Run("retro", left="converge")`
- `tests/test_workflow.py:202`: `Run("retro", left="converge")`

`tests/test_mend_per_defect.py:39-44` stay `Run("test")`, because once-per-test routes leave nothing.

##### B. The build

###### Fix 1: an accepted run that left findings says so

**`factory/records.py`**

- `leave(gw, run_id, step)` records event kind `"left"`, summary `f"{step}'s findings left for the merge, its tries used"`, payload `{"step": step}`.
- `left_for_merge(gw, run_id) -> list[str]` returns each step named in a `left` event since the run's last `approved` event, oldest first, each once. It is built on `events_since(gw, run_id, "left", "approved")`. A build set aside by a Replan is approved again, so its leavings are not counted.

**`factory/carrier.py`**

- In `_following`, before `records.move`: `if isinstance(then, engine.Run) and then.left: records.leave(store, run_id, then.left)`.
- `_engine_inputs` adds `"left": records.left_for_merge(store, run_id)`.
- Nothing here re-derives `_taken`. The engine decides what is left, and the carrier records its decision.

The outcome stays `accepted`, so `store.py`'s CHECK, `OUTCOMES` and every reader of `run.outcome` are unchanged. The end line is the reason, which these already print:

- `cli.ended` (`cli.py:227`)
- `factory show` (`cli.py:300`)
- the notification (`driver.tell`)
- the run record (`run_record.py:175`)

###### Fix 2: the documenter's searches, and its account shown

**`prompts/fragments/true_docs.md`:** a section "### Searching". Both documenter steps (`document`, `mend_docs`) get this fragment, so it is the one home:

> Leave the history out of your searches from the first one: the run records under `docs/runs/`, the retros under `docs/retros/`, and the backlog's closed entries, `{{backlog_done_file}}`. They name everything, so a search over them comes back too large to use. The changelog's earlier entries are history too, and a search cannot skip part of a file: read only the top of the changelog, where this change's entry goes, and do not search it.

- `docs/runs/` and `docs/retros/` are written as `document.md:23` and `retro.md:60` already write them. No code constant holds `docs/retros/`.
- `{{backlog_done_file}}` is an existing input of both steps.

**`factory/driver.py`**

- `ACCOUNT = "account"` beside `STARTED_FROM`.
- In `recorded`, the account is taken with a guard **(note 1)**, as a named value before the `step_end` emit. A passed code step has `reply` None, and a reply's envelope may be absent or not a dict (`driver.produced`).

```python
    envelope = reply.envelope if reply is not None and isinstance(reply.envelope, dict) else {}
    account = envelope.get("summary")
    ended = {"passed": result.passed, "failure": result.failure}
    if result.passed and isinstance(account, str) and account.strip():
        ended[ACCOUNT] = account     # what the step said it did, shown with it while the run goes on (2026-12-24)
    doing.emit("step_end", ..., ended)
```

This holds for any agent step that gives a summary.

**`factory/cli.py`:** `event_line(event)` prints the payload's `account`, if any, on the lines after the event's own line, each indented 10 spaces.

- That one function draws `factory show --step`'s "what happened" and `factory watch`. So the account is in the step's view as soon as the step ends, while the run goes on.
- The workbench step page already shows `produced.summary` for any finished step, run ended or not (`features/reading-a-runs-steps.feature`; `workbench/factory.py:264` returns `produced` whole). It needs no change, and its test is a guard. If that guard fails at red, the builder fixes it in `workbench/`.

###### Fix 3: taking a plan's notes when agreeing

**`factory/store.py`:** a migration, `_v10_a_plan_may_be_superseded`, added to `MIGRATIONS`:

```python
def _v10_a_plan_may_be_superseded(db) -> None:
    """A plan agreed with notes taken into it is recorded as a new version; the version the asker read is superseded
    by it, never sent back (2026-12-24). plans is remade to widen its CHECK."""
    _widen(db, "plans", "'approved','stale'", "'approved','stale','superseded'")
```

This follows the way `agreed` and `stale` were added (`store.py:160`). `superseded` is not `revised`, so none of these reads it as a send-back:

- `records.sent_back_at`
- `inputs._request` and `_operator_feedback`
- `run_record.py:154`

**`factory/dialogue.py`**

- `FATES["superseded"] = "agreed with notes taken into the next version"`.
- `_numbered(n, note) -> str` returns `f"Note {n}, {note}"` **(note 4)**. It is the one home of how a note's number is written. `proposal()` and `so_far` both call it, so the number in the plan and in the paused transcript is written in one place.
- `_notes_of(said) -> list[str]`. `said` is the round's speakers' records, name to step record, in speaking order. It gives `f"{role(r.persona)}: {note}"` for each record, then each of its `notes`. It is the one home of a round's notes and their order.
  - `close_round` builds its proposal's notes with `_notes_of(said)`, from the records it already holds, replacing its inline list. It records the plan before the round event, so it cannot read them from that event.
- `_round_of(store, run_id, version=None)` returns the closed round event that wrote that plan version (its payload's `plan == version`). With no version it returns the round whose `said` holds the planner reply that wrote the latest draft, for a paused dialogue. It is the one home of this lookup.
- `round_notes(store, run_id, version=None) -> list[str]`: `_notes_of` over the records named in `_round_of(...)`'s `said`, looked up by step id. Note *n* is item *n-1*.
  - The numbers are tied to the plan the operator read, never to "the last round".
  - The plan's markdown is never parsed.
- `_drafts(store, run_id)`: the passed planner records that hold a plan, oldest first. Both `draft` and `latest_draft` use it, instead of repeating the filter.
- `proposal(store, run, said, notes=(), taken=())`. `taken` is a set of 1-based numbers.
  - When any are taken, "## Notes taken into the plan, when it was agreed" goes directly after the plan's text, before the estimate. It holds the taken notes.
  - The not-taken section keeps the others. Its sentence "Reply with any you want taken." becomes "Take any into the plan by its number when you agree: factory agree --take <number>."
  - Each note in both sections is `- ` + `_numbered(n, note)`, with its original number.
  - **The estimate (note 5):** it is taken from the planner reply's `estimate` alone, as now. The similar-runs list beside it is the factory's records when the version is rendered, so an agreed version may list a run accepted since the version the operator read.
  - Its docstring says all of this.
- `so_far`: in the transcript of the paused draft's round, each note line is written with `_numbered`, in `_notes_of` order ("Note 1, the architect: …"). There is no second list, so each note shows once, with the number `agree --take` uses.
- `waiting`'s `next` for agreement adds `factory agree --take <number>`.
- `close_round`'s docstring adds the run-kind question to the factory's own questions.

**`factory/operations.py`, `agree(run_id=None, take=())`.** Its docstring says it can take notes.

1. Find the pending plan's round with `dialogue._round_of`, and from it take both its notes (`round_notes`) and the planner reply it renders again:
   - a proposed plan: `_round_of(store, run.id, current.version)`
   - the paused-draft path: `_round_of(store, run.id)`. The draft's proposal is now rendered with its notes; before, it had none.
2. Refuse before recording anything:
   - any number on a plan with no notes: "run N's plan has no notes to take"
   - a number with no note: "run N's plan has notes numbered 1 to K; there is no note X"
3. Repeated numbers are taken once.
4. With no `take`: as now.
5. With notes taken, in one `store.transaction()`:
   - On the pending path, `records.decide(store, run.id, "superseded")` (no comment), then `records.add_plan` with `dialogue.proposal(store, run, <that planner reply>, notes, taken)` and the current plan's ideals and conflicts.
   - On the paused path, the one `add_plan` renders with `taken`.
   - Then `records.decide(..., "agreed")`.
   - The `agreed` event's payload is `{"version": <the agreed version>, "took": [sorted numbers]}`.
6. Nothing is launched: `agree` never runs a step, so no planning round runs.

The test writer and the builder get the taken notes through the existing `{{plan}}` input (`inputs._plan`, the approved plan's text). There is no new input.

**`factory/cli.py`:** `agree` gains `--take` (`type=int`, `action="append"`, `metavar="number"`, help: "a note on the plan to take into it, by its number; give it again for another"). With notes taken it prints: "Run N: the plan is agreed, with note 2 and note 3 taken into it; factory plan shows it. It waits for your approval: factory approve".

**`workbench/story.py`:** `SETTLED_IN_WORDS["superseded"] = "agreed, with notes taken into the next version"`.

**`orchestrator/playbook.md`** (line 131, "The operator agrees (`factory agree`) or replies"): add that a note the operator wants taken is taken with `factory agree --take <number>`, not by a reply.

**How it differs from what it carries over:**

- Notes were "- the architect: …". They are now "- Note 2, the architect: …", because a markdown numbered list is renumbered from 1 by any renderer, the workbench's included, once taken notes leave gaps.
- Taking notes differs from `revise` in that no round runs and nothing is sent back.

###### Fix 4: a change that says it alters no behaviour is asked about before any plan

**`factory/dialogue.py`**

- `KIND = "run_kind"` beside `BUDGET` and `POINTS`.
- `KIND_QUESTION`: "This request was sent as a change, which starts from a test that fails first, but the analyst reads it as changing no behaviour. Which should it be? a) a tidy of the code (the tests held still) b) a tidy of the tests (the code held still) c) a change after all".
- In `close_round`:
  1. Compute `asking = engine.kind_in_doubt(run.run_kind, [s.produced for s in said.values()], bool(store.query("questions", {"run_id": run.id, "step": KIND})))`.
  2. Pass `asking_kind=asking` to `engine.round_outcome`.
  3. When `asking`, record `records.ask(store, run.id, KIND, "factory", KIND_QUESTION, number)`.
  4. The round waits for answers, and no plan version is recorded, even where the planner said aligned.

**Who asks.** The question is the factory's own (`asked_by="factory"`), in the round's batch, as the budget question is. It never goes to the lead, so it reaches the operator through `factory questions` and `factory answer`.

**`factory/records.py`:** `set_aside(gw, run_id, reason=None)`. With a reason it records that reason; with none it records "abandoned after it ended needing you: …", as now.

**`factory/operations.py`**

- `_end_unbuilt(store, run, outcome, reason)` ends a run that built nothing and returns it ended. `abandon` calls it from its waiting-plan path. It does three things, in order:
  1. `Workspace.of(run).remove()`.
  2. If the run has not ended, `driver.end_run(store, run.id, outcome, reason)`. If it ended as needs-me, then `records.set_aside(store, run.id, reason)` followed by `driver.tell(store, run.id, "rejected", reason)`. The set-aside step is needed because `driver.end_run` returns early for a run already ended (driver.py:551); abandon's needs-me path changes the outcome the same way.
  3. `start_next(store)`.
- `_answer_batch`:
  - Beside the budget check, a `KIND` answer that `engine.kind_chosen` cannot read is refused before anything is recorded: "the run-kind question takes a, b or c: a tidy of the code, a tidy of the tests, or a change after all".
  - After the answers are recorded, a tidy is taken first, before the pause and the `_reopened` call: `return _end_unbuilt(store, run, "rejected", reason)`.
    - On a run that ended needs-me, `answer()` has already called `_resumable` (operations.py:549). The run is ended straight through `_end_unbuilt` and never through `_reopened` **(note 3)**. So no checkout is undone, no snapshot is taken, and no "resumed" event or run-record commit is made for a resume that never happened.
  - The reason opens with what to do and names who answered, from the answer's `by` (the operator, or the orchestrator for them, FR-139): `f"send it again as a {kind}, as {by} answered: factory request --kind {kind} --target {shlex.quote(run.target)} {shlex.quote(run.request)}; nothing was built"`.
  - `cli.answer` already prints an ended run's line.
  - `rejected` is the outcome `abandon` gives a run that built nothing.
  - With `c`, the dialogue goes on as any answered batch does, and the question is not asked again in the run.

**How it differs from the budget question, which it copies:** its answer can end the run.

##### C. Tests (the test writer)

Each test names its scenario or fix. Variations are parametrised. Every case marked [guard] passes before the build and is named in `already_true`.

###### Fix 1

- [guard] `tests/test_a_run_ends_saying_what_it_left.py`, scenario 1 glue: after break-hunting's one strengthening, converge's `weak_then` still sends the tests back with its findings (built at a2ed6e0).
- [new] Same file, scenario 2 glue: a sprint run through the fake agent in which converge gives `weak_then` twice, so the run goes on to retro.
  - It ends `accepted`.
  - `cli.ended(run)` holds "accepted — with findings left for the merge, from the converge step".
  - A `left` event names converge.
- [guard] `tests/test_engine.py`, parametrised `next_step` at `finish` over the A1 code:
  - `left=()` gives `ACCEPTED_CLEAN`
  - `("converge",)` names "the converge step"
  - `("check_survivors", "converge", "converge")` names "the check_survivors and converge steps", each once
- [guard] `tests/test_engine.py`, parametrised:
  - converge's capped `rework` returns `Run("retro", left="converge")`
  - the build's once-per-test repeat returns `Run("test")` with `left=None`
  - a failed advisory step returns `Run(on_pass)` with `left=None`
- [new] `tests/test_records.py`, parametrised `left_for_merge`:
  - no events gives `[]`
  - a step left twice is named once
  - a `left` event before the last `approved` is not counted
- [guard] `tests/test_carrier.py`: a run with nothing left ends with `ACCEPTED_CLEAN` and no `left` event (Q857).

###### Fix 2

- [new] `tests/test_the_documenters_work_shown.py`, scenario 1 glue, parametrised over `document` and `mend_docs`. Take the text of `driver.prompt` from "### Searching" to the next heading, and check that it holds `docs/runs/`, `docs/retros/`, the codebase's `backlog_done_file` value, and "read only the top of the changelog". `docs/runs/` and the `backlog_done_file` value are elsewhere in the prompt already, so the check is made only within that section.
- Scenario 2 glue: a run still `working` whose document step passed with summary X, and whose next step has started.
  - [new] `factory show --step <id>` prints X in the text after "--- what happened ---". X is already under "--- what it produced ---", so only the text after "what happened" is checked.
  - [guard] the workbench's step detail for that step shows X.
- `tests/test_cli.py`, parametrised `event_line`:
  - [new] an event with `account` prints it, indented, on the next lines
  - [guard] one without prints one line as before (Q857)
- `tests/test_carrier.py`, parametrised `step_end` payloads:
  - [new] a passed agent step with a summary has `account`
  - [guard] none of these has `account` (Q857; the last case is note 1): a failed step, a passed reply whose envelope has no summary or an empty one, and a passed code step (reply None)

###### Fix 3

- [new] `tests/test_taking_a_plan_note.py`, scenario 1 glue: a plan proposed with one architect note and two plan-check notes shows "Note 1, the architect: …", "Note 2, the plan check: …" and "Note 3, the plan check: …".
- [new] Scenario 2 glue: `operations.agree(take=[2])`, then:
  - the version read is `superseded`
  - a new version is `agreed`, its "Notes taken into the plan" holds note 2, and its not-taken list holds notes 1 and 3 by those numbers
  - no step record is added, and the run waits for approval
  - after `approve`, `driver.prompt` for `write_tests` and for `build` each hold note 2's text **after** the "Notes taken into the plan, when it was agreed" heading and **before** the "Notes raised on this plan, not taken into it" heading **(note 2)**. Its text is anywhere in the plan when taking fails, so its place is what is checked.
  - neither prompt contains "sent back" or "Sent back with"
- [new] `tests/test_operations.py`, parametrised refusals. Each leaves the plan's versions and decisions unchanged:
  - `take=[0]`
  - `take=[4]` of 3 notes
  - `take=[-1]`
  - `take=[1]` on a plan with no notes
- [new] `tests/test_operations.py`:
  - `take=[2, 2]` takes note 2 once
  - the `agreed` event's payload has `took: [2]`
- [new] `tests/test_operations.py`, a paused dialogue with a draft:
  - `so_far` shows "Note 1, " once
  - `agree(take=[1])` records one version, agreed, with note 1 taken
- [new] `tests/test_dialogue.py`: after a later round proposes version 2 with different notes, `round_notes(store, run_id, 1)` still gives version 1's notes.
- [guard] `agree()` with no `take` records no new version, as before.
- [new] `tests/test_store.py`: a store opened at the new `VERSION` accepts `superseded` as a plan decision, and keeps every plan row.
- [new] `tests/test_cli.py`: `factory agree --take 2 --take 3` calls `operations.agree(..., take=[2, 3])`.
- [new] `tests/workbench/test_story.py`: a case in the parametrised table, `superseded` → "agreed, with notes taken into the next version".

###### Fix 4

- [new] `tests/test_choosing_a_run_kind.py`, scenario glue: a sprint change run whose analyst replies `no_behaviour_change: yes`, and whose planner proposes aligned in round 1. Then:
  - no plan version is recorded
  - the run waits with the factory's `run_kind` question in the batch, offering a, b and c
- [guard] `tests/test_engine.py`, parametrised:
  - `kind_in_doubt` is true only for (change, yes, not asked before), and false for a tidy-code run, for `no`, and once asked
  - `kind_chosen` reads `a`, `B `, `tidy-tests` and `c`, and gives None for `maybe`
  - `round_outcome(..., asking_kind=True)` gives `"questions"` with every batch aligned
  - every value of `engine.KIND_CHOICES` is in `workflows.RUN_KINDS`
- [new] `tests/test_dialogue.py`: round 1 really asks the `run_kind` question (checked to exist), and it is answered `c`. In round 2 an analyst saying `yes` again asks nothing. The store is never seeded with a literal question.
- [new] `tests/test_operations.py`, parametrised answers:
  - `a`: the run ends `rejected`, its reason opens "send it again as a tidy-code, as the operator answered" and holds `factory request --kind tidy-code --target …` with the request quoted, and its checkout is gone
  - `b`: the same, with `tidy-tests`
  - `a`, answered with `by="orchestrator"`: the reason says "as the orchestrator answered"
  - `a`, on a run that ended needs-me while its batch waited (note 3): it ends `rejected` with that reason, its checkout is gone, and no `run_state` event "resumed at …" is recorded
  - `c`: round 2 starts
  - `maybe`: refused, with nothing recorded
- [new] `tests/test_records.py`: `set_aside` with a reason records that reason; with none, "abandoned after it ended needing you: …" as before.

##### D. Docs and the backlog

**The documenter** updates `docs/manual.md` and adds the `CHANGELOG.md` entry. The manual covers:

- the end line that names left findings (the outcome list near manual.md:213)
- `factory agree --take` and the numbered notes, replacing any "Reply with any you want taken"
- the run-kind question, on the sprint cycle only
- the account in the step's log

**The architect closes these `docs/backlog.md` entries**, moving each to the closed entries with this run named:

- "The documenter's first search over the whole repo came back \"too large to use\", because the changelog and the run records name everything…"
- "The documenter ends its log with \"Here is the account for the operator.\" and nothing follows in the step's view…"
- "The orchestrator, 2026-12-23 (seen in use): a plan's \"notes raised, not taken\" can only reach the build through another dialogue round…"
- "The orchestrator, 2026-12-23: a run reported \"accepted\" while its converge step's verdict was \"failed\"…"
- "The orchestrator, 2026-12-23 (seen in use): converge's `weak_then` route is `Rework(\"strengthen_tests\", at_most=1)`…". This was built by hand at a2ed6e0 and is guarded by scenario 1 of `a-run-ends-saying-what-it-left.feature`.
- "**Tidy** — converge's `weak_then` (`Rework(\"strengthen_tests\", at_most=1)`, `factory/workflows.py`) is not taken when `check_survivors` already sent the run to `strengthen_tests`; decide whether it should be `new_work`." a2ed6e0 answered it: both converge routes count their own send-backs.
- "**Tidy** — `rework_at_most` on converge sets two caps with different counts (send-backs for `rework`, runs for `weak_then`, `workflows.overridden`); decide whether to set them apart." a2ed6e0 answered it too.

**The architect adds** one entry, for a later small sprint: "a change request that says it alters no behaviour is asked about only on the sprint cycle, where the dialogue's analyst notices it (the operator's b to Q855, 2026-12-24); a change on an auto-cycle codebase (plain or spec kit) has no analyst and is not asked".

**Left for the operator at merge** (outside every step's paths):

- `specs/001-near-loop-factory/spec.md` FR-130: notes beside an aligned plan are shown "as not taken into it"; a note taken with `factory agree --take` now sits in its own section, "Notes taken into the plan, when it was agreed" (the orchestrator's reply of 2026-12-24)
- `specs/001-near-loop-factory/contracts/engine.md`: `Run.left`, `next_step`'s `left`, `round_outcome`'s `asking_kind`, `kind_in_doubt`, `kind_chosen`
- `specs/001-near-loop-factory/contracts/cli.md`: `agree --take`
- `specs/001-near-loop-factory/contracts/workflow.md`: the analyst's `no_behaviour_change`
- `specs/001-near-loop-factory/contracts/run-store.md:59`: the plans CHECK gains `superseded` at version 10
- `specs/001-near-loop-factory/data-model.md`, if it lists plan decisions: `superseded`

### The estimate

Ten to fourteen steps on the sprint cycle once approved: write the tests, red, the build, the test step, break-hunting, converge, the documenter, the architect and retro. The change is moderate: about 200 to 260 lines of code over records, carrier, driver, cli, dialogue, operations, store and workbench/story, a prompt fragment, and about 30 to 40 parametrised test cases in nine files. Allow 60 to 90 minutes of steps and $15 to $25, like runs 265, 270 and 261, which were of the same size. This dialogue has already cost over $13.

Beside it, from the factory's own records, the last 5 runs of this kind on this codebase that were accepted:

- Run 270 (accepted, 2026-12-21): 68 minutes of steps, $19.84
- Run 267 (accepted, 2026-12-20): 32 minutes of steps, $6.76
- Run 265 (accepted, 2026-12-20): 72 minutes of steps, $14.70
- Run 261 (accepted, 2026-12-19): 94 minutes of steps, $25.03
- Run 260 (accepted, 2026-12-18): 44 minutes of steps, $12.38

### Notes raised on this plan, not taken into it

Notes never hold the dialogue open; the plan above is what is built. Reply with any you want taken.

- the architect: Fix 4, factory/operations.py _end_unbuilt: its branch for a run that ended needs-me (remove the checkout, set_aside with a reason, tell) and abandon's own needs-me path (operations.py:462-465, which keeps the checkout and tells no one) would set a stuck run aside two different ways; say the difference is deliberate, or list routing abandon's needs-me path through _end_unbuilt as a backlog tidy, since that changes abandon's behaviour.
- the architect: Fix 4, factory/operations.py _answer_batch: the reason's code `f"... as {by} answered ..."` gives 'as operator answered', since `by` is engine.ANSWERERS' bare word, while section C expects 'as the operator answered'; write the article where the reason is built so the code and its tests agree.
- the plan check: Verified by reading the source: _answer_batch is reached only after answer() has called _resumable on an ended run (operations.py:547-551), and the 'resumed at …' run_state event comes only from records.reopen through _reopened (records.py:156), so note 3's test (no such event after a tidy answer on a needs-me run) fails before the build, when the run would be reopened, and passes after it.
- the plan check: Verified: driver.end_run returns early for an ended run (driver.py:551) and records.set_aside takes no reason today (records.py:127-134), so _end_unbuilt's needs-me branch (set_aside with the reason, then driver.tell) and the new reason argument are both needed, as planned.
- the plan check: Verified: driver.produced shows reply may be None and reply.envelope may be None (driver.py:467-474), so note 1's guard covers each shape the [guard] case lists.
- the plan check: _end_unbuilt removes the checkout before driver.end_run, so end_run writes no run record (driver.py:557), as abandon already does; it may help to say in _end_unbuilt's docstring that a run that built nothing ends with no run-record commit.
- the plan check: so_far's numbered transcript lines should keep the speaker's name, as _notes_of gives 'role: note', so that 'Note 2, the plan check: …' reads the same in the paused transcript and in the plan.
- the plan check: The agreed event's payload, {version, took}, would be easier to find tested beside the agree it comes from (test_taking_a_plan_note.py scenario 2) than as a separate case in test_operations.py; either works.

## How it follows the ideals

- Well-defined layers: the engine alone decides what is left and when the run's kind is in doubt (hand-built, A1). The carrier and dialogue record those decisions, and the CLI and workbench only show what is recorded.
- Readable code: the account lookup, the left-findings reason and _end_unbuilt are each written as named intermediate values with plain branches, not one-liners.
- Idiomatic Python: frozen dataclasses with defaulted fields, argparse's append action for --take, and a store migration in the codebase's own _widen form.
- Parametrised tests: each rule's variations (left reasons, refusals for --take, step_end payloads, run-kind answers, set_aside reasons) is one test with a table of cases.
- Constitution S2: the analyst's fuzzy reading reaches the run only through a declared reply field that the engine's discrete kind_in_doubt rule reads.
- Constitution S8: every new behaviour has a test marked new that must fail first, and the hand-built parts are pinned by tests marked guard.
- Constitution S9: these each have one home, with no repeated code: note numbering (_numbered, _notes_of, _round_of), ending a run that built nothing (_end_unbuilt) and the history to leave out of searches (true_docs.md).

## How it went

| Step | Attempt | Result |
|------|---------|--------|
| dialogue_analyst | 1 | passed |
| dialogue_planner | 1 | passed |
| dialogue_architect | 1 | passed |
| dialogue_check | 1 | passed |
| merge_questions | 1 | passed |
| dialogue_analyst | 2 | passed |
| dialogue_planner | 2 | passed |
| dialogue_architect | 2 | passed |
| dialogue_check | 2 | passed |
| dialogue_analyst | 3 | passed |
| dialogue_planner | 3 | passed |
| dialogue_architect | 3 | passed |
| dialogue_check | 3 | passed |
| dialogue_analyst | 4 | passed |
| dialogue_planner | 4 | passed |
| dialogue_architect | 4 | passed |
| dialogue_check | 4 | passed |
| dialogue_analyst | 5 | passed |
| dialogue_planner | 5 | passed |
| dialogue_architect | 5 | passed |
| dialogue_check | 5 | passed |
| recheck_plan | 1 | passed |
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
| document | 1 | malformed |
| document | 2 | passed |
| converge | 1 | passed |
| retro | 1 | passed |
| finish | 1 | passed |

**Outcome: accepted.** the tests pass and the review found the result matches the request, the plan and the ideals

## The review: accept

- All four fixes are built as the request and the approved plan ask, including the operator's five notes and section A's hand-built engine, workflows, known_good and prompt lines, which are on main.
- Every Then step of the four scenario files was checked against its glue, and each asserts what its sentence says. For example, the taken note is checked between the 'Notes taken into the plan' heading and the not-taken heading in both the write_tests and build prompts (note 2), and the run-kind question is checked to be the factory's own, offering a, b and c, with no plan recorded.
- Every test case in section C is present, with the guards that pass before the build; 21 of 21 breaks were caught, and the suite passes (1588 passed).
- For the orchestrator at merge: orchestrator/playbook.md:141-142 still says to bring the operator a note that is really blocking 'as a reply'. Line 131 now says a note the operator wants taken goes in with factory agree --take <number>, so the older passage could say the same. It is outside the documenter's paths, and the documenter's docs (the manual and the changelog) say nothing untrue.
- Four notes the plan left 'not taken' were applied anyway; each is named in details and agrees with the plan's own tests.

## Sprint review

For the operator at merge: what to take into the next request.

### Unbuilt

- none

### Requirement changes proposed

- none

### Ideals reported broken

- none

### Implementation details

- Not-taken note applied anyway (the architect's): the reason for ending on a tidy answer says 'as the {by} answered', with the article written where the reason is built, so the code and the tests agree.
- Not-taken note applied anyway (the plan check's): _end_unbuilt's docstring says the checkout is removed first, so no run record is committed for a run that built nothing.
- Not-taken note applied anyway (the plan check's): so_far's numbered note lines keep the speaker's name through _notes_of, so 'Note 2, the plan check: …' reads the same in the paused transcript and in the plan.
- Not-taken note applied anyway (the plan check's): the agreed event's payload {version: 2, took: [2]} is tested in scenario 2's glue in tests/test_taking_a_plan_note.py, not as a separate case in tests/test_operations.py.
- The build added helpers the plan did not name: dialogue.proposed_in and _said_in (to render the version read again), _record_asked and _spoke (pulled out of close_round and transcript), and operations._batch_answers, _kind_chosen and _send_again (pulled out of _answer_batch).
- _end_unbuilt sets aside any run that has already ended, not only one that ended needs-me; only needs-me runs reach it, because answer() calls _resumable first.
- When one batch answers no to the budget question and also picks a tidy, a 'paused' event is recorded inside the answering transaction just before the run ends rejected.
- The scenario-1 glue of the-documenters-work-shown.feature checks document and mend_docs in a loop over one run's two prompts, not as a parametrised test.
- cli.agree lists the taken notes in the order given (dict.fromkeys) while operations._taken records them sorted, so '--take 3 --take 2' prints 'note 3 and note 2' beside a record of [2, 3]; the architect has logged this in the backlog.

### Architect's warnings

- factory/dialogue.py: a note's number is rendered into the plan from close_round's in-memory order but re-derived by round_notes and transcript from the stored round payload's said key order; record the round's numbered notes in the round event so the note the operator read and the note --take takes come from one stored list (S7; coupling).
- factory/operations.py: abandon's needs-me path keeps the checkout and tells no one, while _end_unbuilt removes it and tells; route abandon through _end_unbuilt or state why they differ, before a third way appears (one home).

### Architect's suggestions

- factory/dialogue.py, factory/operations.py: build KIND_QUESTION's choices and _kind_chosen's refusal from one table beside engine.KIND_CHOICES, so a new run kind is one edit (S9: one home).
- factory/cli.py agree: print the notes operations.agree actually took, not its own dict.fromkeys(take), so the printed order matches the recorded took list (layers; one home).
- factory/cli.py event_line: read the step_end account key through a name operations gives, not the literal 'account' that driver.ACCOUNT also owns (explicit interfaces).
- factory/operations.py _send_again: build the 'factory request --kind … --target …' line from a template the CLI owns beside PROG, so renaming a flag is one edit (coupling; layers).
- tests/: move start, noted and over_budget from test_dialogue.py and test_taking_a_plan_note.py into tests/conftest.py, so one scenario's glue is not another's API (S9: one home).

## What changed

This run made four fixes from use. (1) An accepted run whose step findings were left for the merge, its tries used (for example converge's weak_then), now ends 'accepted — with findings left for the merge, from the converge step', and records a `left` event. A run with nothing left ends as before. (2) The documenter's prompt tells it to leave `docs/runs/`, `docs/retros/`, the backlog's closed entries and the changelog's earlier entries out of its searches. A passed step's account (its summary) is printed under its end line in `factory show --step` and `factory watch` while the run goes on. (3) `factory agree --take <number>` takes numbered notes ('Note 2, the plan check: …') into the agreed plan with no planning round. The version read is recorded as `superseded` (store version 10), not sent back, and the test writer and builder read the taken notes as part of the plan. (4) On the sprint cycle, a change request the analyst reads as altering no behaviour (`no_behaviour_change`) is asked, before any plan, whether it should be a tidy of the code (a), a tidy of the tests (b) or a change after all (c). A tidy answer ends the run as rejected, with the `factory request --kind …` command to send it again. The auto cycle is not asked. The changelog entry and the manual (outcomes list, finish and document steps, agree --take, the run-kind question, the account in the step view) are updated. To see it: run `pytest tests/test_a_run_ends_saying_what_it_left.py tests/test_the_documenters_work_shown.py tests/test_taking_a_plan_note.py tests/test_choosing_a_run_kind.py`. The tests after the build passed (1588 passed, 67 skipped); the run added 546 lines of tests against a budget of 300, so they may not be proportionate.

## Smells

Measured by the factory and reported, never a reason a step went back: tidy them at merge or in a later tidy.

- write_tests (attempt 1), tests_within_budget: the tests added 546 lines; this codebase's budget for one run is 300, so they may not be proportionate

## What the factory measured

- The tests after the build, as the factory ran them (test, attempt 1): passed. The test command's last line: `1588 passed, 67 skipped, 5 deselected, 2 warnings in 437.61s (0:07:17)`
- Lines of tests this run added: 546; the codebase's budget for one run: 300, so over it.
- Lines of tests this run removed or rewrote: 8; test files deleted: none. A test cut removes lines: none were cut only if this is 0.
- Smells found: write_tests (attempt 1), tests_within_budget: the tests added 546 lines; this codebase's budget for one run is 300, so they may not be proportionate
- Coverage: not measured on this codebase.

## The tests before and after the build

### Before the build

```text
.F.......................F.....F........FF.............................. [ 25%]
.......................................................FF............... [ 50%]
.....................................FFFFF.FFFFFF.............FFFF...... [ 75%]
.....................F..FFFF......F...................................   [100%]
=================================== FAILURES ===================================
_____ test_an_accepted_run_whose_findings_were_left_for_the_merge_says_so ______

fixturefunc = <function _says_so at 0x7f938b8e83b0>
request = <FixtureRequest for <Function test_an_accepted_run_whose_findings_were_left_for_the_merge_says_so>>
kwargs = {'ctx': {'entries': [{'envelope': {'questions': [], 'measure': [], 'rulings_checked': [], 'no_behaviour_change': 'no'}...ded_at': '2026-12-24T22:47:44.302Z', 'run_kind': 'change'}, 'store': <factory.store.Gateway object at 0x7f938b2e6030>}}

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

ctx = {'entries': [{'envelope': {'questions': [], 'measure': [], 'rulings_checked': [], 'no_behaviour_change': 'no'}, 'cost'...nded_at': '2026-12-24T22:47:44.302Z', 'run_kind': 'change'}, 'store': <factory.store.Gateway object at 0x7f938b2e6030>}

    @then("its end line says it was accepted with findings left for the merge, and names the step")
    def _says_so(ctx):
>       assert "accepted — with findings left for the merge, from the converge step" in cli.ended(ctx["run"])
E       AssertionError: assert 'accepted — with findings left for the merge, from the converge step' in 'Run 1 ended: accepted — the tests pass and the review found the result matches the request, the plan and the ideals'
E        +  where 'Run 1 ended: accepted — the tests pass and the review found the result matches the request, the plan and the ideals' = <function ended at 0x7f938b955f30>({'id': 1, 'request': 'Add a greeting', 'target': '/tmp/pytest-of-twillis/pytest-0/test_an_accepted_run_whose_fin0/targ...ld_pgid': None, 'created_at': '2026-12-24T22:47:42.254Z', 'ended_at': '2026-12-24T22:47:44.302Z', 'run_kind': 'change'})
E        +    where <function ended at 0x7f938b955f30> = cli.ended

tests/test_a_run_ends_saying_what_it_left.py:72: AssertionError
_ test_a_passed_steps_end_carries_its_account_and_no_other_does[a passed step's summary] _

home = PosixPath('/tmp/pytest-of-twillis/pytest-0/test_a_passed_steps_end_carrie0/home')
reply = AgentResult(ok=True, text='', envelope={'summary': "Updated the manual's outcome list."}, timed_out=False, denials=[], duration_seconds=0.1, tokens=None, cost_estimate=None, error=None)
passed = True, account = "Updated the manual's outcome list."

    @pytest.mark.fr("FR-026")
    @pytest.mark.parametrize("reply, passed, account", [
        (replied({"summary": ACCOUNT}), True, ACCOUNT),
        (replied({"summary": ACCOUNT}), False, None),
        (replied({"files_changed": []}), True, None),
        (replied({"summary": "  "}), True, None),
        (replied(None), True, None),
        (None, True, None),
    ], ids=["a passed step's summary", "a failed step", "no summary", "an empty summary", "no envelope", "a code step"])
    def test_a_passed_steps_end_carries_its_account_and_no_other_does(home, reply, passed, account):
        store = open_store(home)
        run = records.new_run(store, "Add a greeting", "/nowhere", "0" * 40)
        doing = driver.Doing(store, run, engine.get("document", workflows.STEPS), None, None, 60)
        with driver.recorded(doing, "", "0" * 40, {}):
            doing.went(reply, [], engine.StepResult(passed, None if passed else "check"))
        [ended] = store.query("events", {"run_id": run.id, "kind": "step_end"})
>       assert ended.payload.get("account") == account
E       assert None == "Updated the manual's outcome list."
E        +  where None = <built-in method get of dict object at 0x7f9388dd1680>('account')
E        +    where <built-in method get of dict object at 0x7f9388dd1680> = {'passed': True, 'failure': None}.get
E        +      where {'passed': True, 'failure': None} = {'id': 3, 'run_id': 1, 'step_id': 1, 'at': '2026-12-24T22:48:04.585Z', 'kind': 'step_end', 'summary': 'document: passed', 'payload': {'passed': True, 'failure': None}}.payload

tests/test_carrier.py:264: AssertionError
_ test_a_change_request_that_says_it_alters_no_behaviour_is_asked_about_first __

fixturefunc = <function _asked at 0x7f938b92a350>
request = <FixtureRequest for <Function test_a_change_request_that_says_it_alters_no_behaviour_is_asked_about_first>>
kwargs = {'ctx': {'said': [{'envelope': {'questions': [], 'measure': [], 'rulings_checked': [], 'no_behaviour_change': 'yes'}, ...24T22:48:04.645Z', 'ended_at': None, 'run_kind': 'change'}, 'store': <factory.store.Gateway object at 0x7f9388dc04b0>}}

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

ctx = {'said':
… 696 lines left out …
ngs a run left.", 'files_changed': ['CHANGELOG.md']})}

    @then("the account is shown there")
    def _shown(ctx):
>       assert ACCOUNT in ctx["shown"].split("--- what happened ---", 1)[1], ctx["shown"]
E       AssertionError: Run 1, step 12: document, attempt 1, by documenter, took 0s
E           tokens in 10, out 5
E         
E         --- what it was asked ---
E         # Task: document the change
E         
E         Write an account of what this run changed, for the operator.
E         
E         ## The request
E         
E         Add a greeting
E         
E         ## The approved plan
E         
E         Add hello.py that prints hello.
E         
E         ## The change
E         
E         ```diff
E         diff --git a/docs/backlog.md b/docs/backlog.md
E         new file mode 100644
E         index 0000000..415d11b
E         --- /dev/null
E         +++ b/docs/backlog.md
E         @@ -0,0 +1 @@
E         +- the greeting text is repeated; give it one home
E         diff --git a/hello.py b/hello.py
E         new file mode 100644
E         index 0000000..65b3fdd
E         --- /dev/null
E         +++ b/hello.py
E         @@ -0,0 +1,2 @@
E         +def greet(name=''):
E         +    return 'hello'
E         diff --git a/tests/test_hello.py b/tests/test_hello.py
E         new file mode 100644
E         index 0000000..7dfda46
E         --- /dev/null
E         +++ b/tests/test_hello.py
E         @@ -0,0 +1,9 @@
E         +from hello import greet
E         +
E         +
E         +def test_greets():
E         +    assert greet() == 'hello'
E         +
E         +
E         +def test_empty_name_still_greets():
E         +    assert greet('') == 'hello'
E         ```
E         
E         ## What to produce
E         
E         A short written account of the change in the documentation paths. Do not change code or tests. Write no file
E         outside those paths: not at the codebase's root, not a scratch or summary file; your `summary` is the place for what
E         you would put in one. Write nothing under docs/runs/: that is the run's record, which the factory writes and
E         rewrites; your `summary` is put in it, under "What changed".
E         
E         In your reply's JSON object:
E         
E         - `summary`: one paragraph for the operator: what this run changed
E         - `files_changed`: the documentation files you created or changed, the changelog among them
E         
E         ## Keep the documentation true
E         
E         Read the documentation under docs/, CHANGELOG.md, README.md, and find every statement the change made untrue: a command, setting,
E         step, default, file or behaviour that it names and the change altered, renamed or removed. Fix each one where it
E         stands.
E         
E         Make sure the changelog holds one entry for this change, where the documentation paths hold one.
E         
E         ### What the factory measured
E         
E         - The tests after the build, as the factory ran them (test, attempt 1): passed. The test command's last line: `2 passed in 0.01s`
E         - Lines of tests this run added: 9; the codebase's budget for one run: 300, so within it.
E         - Lines of tests this run removed or rewrote: 0; test files deleted: none. A test cut removes lines: none were cut only if this is 0.
E         - Smells found: none.
E         - Coverage: not measured on this codebase.
E         
E         State a number or a claim about the tests (whether they passed, how many lines were added, whether any was cut), the
E         test budget, the smells or the coverage only from these facts, never from the plan's hopes or its estimate. Where a
E         fact you would state is not here, leave the claim out.
E         
E         ### Where documentation goes
E         
E         You may create or change files only under: docs/, CHANGELOG.md, README.md
E         
E         Except the backlog, `docs/backlog.md`, and its closed entries, `docs/backlog-done.md`: they are the architect's, who
E         has already closed what this change answered. Do not change them; the factory undoes a change to them and stops the
E         run.
E         
E         Outside those paths, write nothing. A file outside them is undone and stops the run.
E         
E         ## If you cannot go on
E         
E         If you cannot go on without an answer that neither the request nor the documents give you,
E         and a wrong guess would matter, you may ask one question instead of finishing. To ask, end
E         your reply with only this, and nothing else:
E         
E         ```json
E         {"question": "your question, in one sentence"}
E         ```
E         
E         It goes first to the lead, and to the operator if the lead cannot answer. For anything small,
E         do not ask: make the most reasonable assumption and say that you did.
E         
E         ## If you need a fact only a running system can give
E         
E         You can run nothing: no command, no test, no query. Where what you are writing rests on how a
E         running system behaves (what a statement returns, whether it is accepted, which version or
E         extension is installed, what an error says), do not write "from reading, not measured" and
E         carry on: ask for it to be measured. End your reply with only this, and nothing else:
E         
E         ```json
E         {"measure": "what you need to know, exactly: each statement or case, and what about its result you need"}
E         ```
E         
E         Whoever drives the run measures it on a scratch system and you are run again with the answer,
E         so ask for everything you need in one request, as early as you can; each request uses one of
E         your attempts. Ask only for what would change what you write.
E         
E         ## Questions you asked earlier in this run, and the answers
E         
E         (none)
E         
E         ## Deleting a file
E         
E         You have no tool that deletes a file, and you need none: to delete one, list it under `delete` in your reply's JSON
E         object, each as its path relative to the current directory (`"delete": ["path/to/old.py"]`). The factory deletes
E         each after your step, and judges the deletion as it judges any other change: only a file this step may change, and
E         only inside the current directory. A file deleted that way is committed with the rest of your work. Leave `delete`
E         out if you delete nothing.
E         
E         ## How to end your reply
E         
E         End your reply with one JSON object, and nothing after it, with exactly these keys. What
E         each one holds is said above.
E         
E         ```json
E         {
E           "summary": "…",
E           "files_changed": ["…"]
E         }
E         ```
E         
E         You may also add one more key, `friction`: a list of short sentences saying what made this
E         step harder than it needed to be (something missing, unclear, contradictory or slow in what
E         you were given). It goes to the sprint's retro. Leave it out if nothing did.
E         
E         --- what it produced ---
E         {
E           "summary": "The manual's outcome list now names the findings a run left.",
E           "files_changed": [
E             "CHANGELOG.md"
E           ]
E         }
E         
E         --- checks ---
E         ok     factory_untouched
E         ok     changes_allowed
E         ok     deletions_inside
E         ok     generated_inside
E         ok     envelope_valid
E         
E         --- what happened ---
E         22:49:01  step_start  document
E         22:49:01  check       factory_untouched: passed
E         22:49:01  check       changes_allowed: passed
E         22:49:01  check       deletions_inside: passed
E         22:49:01  check       generated_inside: passed
E         22:49:01  check       envelope_valid: passed
E         22:49:01  commit      document: e64ac5e9e6
E         22:49:01  step_end    document: passed
E         
E       assert "The manual's outcome list now names the findings a run left." in '\n22:49:01  step_start  document\n22:49:01  check       factory_untouched: passed\n22:49:01  check       changes_allo...eck       envelope_valid: passed\n22:49:01  commit      document: e64ac5e9e6\n22:49:01  step_end    document: passed\n'

tests/test_the_documenters_work_shown.py:72: AssertionError
_ test_each_plan_version_says_how_it_was_settled_in_plain_words[superseded-agreed, with notes taken into the next version] _

start = <function start.<locals>.start at 0x7f9388b17ed0>
factory = <conftest.FakeFactory object at 0x7f938c6a4490>
decision = 'superseded'
settled = 'agreed, with notes taken into the next version'

    @pytest.mark.fr("WB-25")
    @pytest.mark.parametrize(("decision", "settled"), [
        ("pending", "proposed, not yet settled"),
        ("agreed", "agreed"),
        ("approved", "approved"),
        ("revised", "sent back"),
        ("stale", "replanned, as the codebase had moved on"),
        ("abandoned", "abandoned"),
        ("superseded", "agreed, with notes taken into the next version"),     # agreed with notes taken (2026-12-24)
        ("put aside", "put aside"),  # a decision the workbench does not know is shown as the factory gave it
    ])
    def test_each_plan_version_says_how_it_was_settled_in_plain_words(start, factory, decision, settled):
        [shown] = story(start, factory, plans=[plan(1, decision)])["plans"]
>       assert shown["settled"] == settled
E       AssertionError: assert 'superseded' == 'agreed, with... next version'
E         
E         - agreed, with notes taken into the next version
E         + superseded

tests/workbench/test_story.py:39: AssertionError
- generated json file: /home/twillis/.tomfactory/workspaces/289/scenario-report.json -
=========================== short test summary info ============================
FAILED tests/test_a_run_ends_saying_what_it_left.py::test_an_accepted_run_whose_findings_were_left_for_the_merge_says_so
FAILED tests/test_carrier.py::test_a_passed_steps_end_carries_its_account_and_no_other_does[a passed step's summary]
FAILED tests/test_choosing_a_run_kind.py::test_a_change_request_that_says_it_alters_no_behaviour_is_asked_about_first
FAILED tests/test_cli.py::test_agree_takes_each_note_named_with_take - Assert...
FAILED tests/test_cli.py::test_an_events_account_is_printed_on_the_lines_after_it[with an account]
FAILED tests/test_dialogue.py::test_a_plans_notes_are_numbered_from_the_round_that_wrote_it_not_the_last
FAILED tests/test_dialogue.py::test_the_run_kind_is_asked_once_a_run_and_a_change_after_all_plans_on
FAILED tests/test_operations.py::test_taking_a_note_the_plan_does_not_have_is_refused_with_nothing_recorded[notes0-take0-notes numbered 1 to 3; there is no note 0]
FAILED tests/test_operations.py::test_taking_a_note_the_plan_does_not_have_is_refused_with_nothing_recorded[notes1-take1-there is no note 4]
FAILED tests/test_operations.py::test_taking_a_note_the_plan_does_not_have_is_refused_with_nothing_recorded[notes2-take2-there is no note -1]
FAILED tests/test_operations.py::test_taking_a_note_the_plan_does_not_have_is_refused_with_nothing_recorded[notes3-take3-has no notes to take]
FAILED tests/test_operations.py::test_each_note_shows_once_whether_taken_or_not[a note named twice is taken once]
FAILED tests/test_operations.py::test_a_paused_dialogues_draft_shows_each_note_once_and_is_agreed_with_it_taken
FAILED tests/test_operations.py::test_a_tidy_answer_to_the_run_kind_ends_the_run_saying_how_to_request_it[a-operator-False-tidy-code]
FAILED tests/test_operations.py::test_a_tidy_answer_to_the_run_kind_ends_the_run_saying_how_to_request_it[b-operator-False-tidy-tests]
FAILED tests/test_operations.py::test_a_tidy_answer_to_the_run_kind_ends_the_run_saying_how_to_request_it[a-orchestrator-False-tidy-code]
FAILED tests/test_operations.py::test_a_tidy_answer_to_the_run_kind_ends_the_run_saying_how_to_request_it[a-operator-True-tidy-code]
FAILED tests/test_operations.py::test_a_change_after_all_plans_on_and_an_unreadable_kind_is_refused
FAILED tests/test_records.py::test_left_for_merge_names_each_step_left_since_the_last_approval_once[nothing left]
FAILED tests/test_records.py::test_left_for_merge_names_each_step_left_since_the_last_approval_once[a step left twice is named once]
FAILED tests/test_records.py::test_left_for_merge_names_each_step_left_since_the_last_approval_once[left before the last approval]
FAILED tests/test_records.py::test_a_run_set_aside_keeps_the_reason_it_was_given[with a reason]
FAILED tests/test_store.py::test_a_home_brought_up_to_date_may_supersede_a_plan_and_keeps_its_plans
FAILED tests/test_taking_a_plan_note.py::test_notes_raised_on_a_plan_can_each_be_named
FAILED tests/test_taking_a_plan_note.py::test_the_operator_agrees_taking_a_note_and_no_planning_round_is_run
FAILED tests/test_the_documenters_work_shown.py::test_the_documenter_is_told_to_leave_the_history_out_of_its_searches
FAILED tests/test_the_documenters_work_shown.py::test_the_documenters_account_is_shown_with_its_step
FAILED tests/workbench/test_story.py::test_each_plan_version_says_how_it_was_settled_in_plain_words[superseded-agreed, with notes taken into the next version]
28 failed, 258 passed in 81.44s (0:01:21)
```

### After the build

```text
........................................................................ [  4%]
........................................................................ [  8%]
........................................................................ [ 13%]
........................................................................ [ 17%]
........................................................................ [ 21%]
........................................................................ [ 26%]
........................................................................ [ 30%]
........................................................................ [ 34%]
........................................................................ [ 39%]
........................................................................ [ 43%]
........................................................................ [ 47%]
.............ssss....................................sssssssssssssssssss [ 52%]
ssssssssssssssssssss..........ssssssssssssssssssssssss.................. [ 56%]
........................................................................ [ 60%]
........................................................................ [ 65%]
........................................................................ [ 69%]
........................................................................ [ 73%]
........................................................................ [ 78%]
........................................................................ [ 82%]
........................................................................ [ 87%]
........................................................................ [ 91%]
........................................................................ [ 95%]
.......................................................................  [100%]
=============================== warnings summary ===============================
tests/test_own_code.py::test_the_factorys_own_code_is_measured_and_reported_never_failed
  /home/twillis/.tomfactory/workspaces/289/tests/test_own_code.py:37: UserWarning: The factory's own code, reported, not judged: 7037 non-blank lines; 10 of its 626 functions have a cognitive complexity over 15, the highest: factory/workflows.py:overridden (42), factory/engine.py:next_step (40), factory/operations.py:stages (32), factory/cli.py:print_run (28), factory/run_record.py:render (21), factory/checks.py:_checks_something (19), factory/agent.py:run_agent (18), factory/checks.py:envelope_valid (18), factory/run_record.py:step_message (18), factory/driver.py:validate (16)
    warnings.warn(f"The factory's own code, reported, not judged: {non_blank_lines()} non-blank lines; "

tests/workbench/test_a_runs_cost_at_a_glance.py::test_a_runs_total_cost_is_among_its_first_facts
  /home/twillis/.tomfactory/workspaces/289/.venv/lib/python3.14/site-packages/_pytest/fixtures.py:1392: PytestRemovedIn10Warning: Session-scoped fixtures defined as instance methods are deprecated.
  Instance attributes set in the 'base_url' fixture will NOT be visible to test methods,
  as each test gets a new instance while the fixture runs only once per class.
  Use a @classmethod decorator below @pytest.fixture and set attributes on cls instead.
  See https://docs.pytest.org/en/stable/deprecations.html#class-scoped-fixture-as-instance-method
    fixturefunc = resolve_fixture_function(fixturedef, request)

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
- generated json file: /home/twillis/.tomfactory/workspaces/289/scenario-report.json -
1588 passed, 67 skipped, 5 deselected, 2 warnings in 437.61s (0:07:17)
```

## Time and cost

| Step | Attempt | Model | Outcome | Minutes | Cost |
|------|---------|-------|---------|---------|------|
| dialogue_analyst | 1 | standard | passed | 0.6 | $0.27 |
| dialogue_planner | 1 | standard | passed | 4.1 | $1.91 |
| dialogue_architect | 1 | standard | passed | 2.4 | $1.01 |
| dialogue_check | 1 | standard | passed | 0.3 | $0.17 |
| merge_questions | 1 | middle | passed | 0.0 | $0.02 |
| dialogue_analyst | 2 | standard | passed | 0.2 | $0.12 |
| dialogue_planner | 2 | standard | passed | 6.8 | $2.70 |
| dialogue_architect | 2 | standard | passed | 1.8 | $0.82 |
| dialogue_check | 2 | standard | passed | 1.9 | $0.80 |
| dialogue_analyst | 3 | standard | passed | 0.2 | $0.16 |
| dialogue_planner | 3 | standard | passed | 3.5 | $1.47 |
| dialogue_architect | 3 | standard | passed | 3.0 | $1.37 |
| dialogue_check | 3 | standard | passed | 6.1 | $2.67 |
| dialogue_analyst | 4 | standard | passed | 0.1 | $0.15 |
| dialogue_planner | 4 | standard | passed | 1.9 | $0.58 |
| dialogue_architect | 4 | standard | passed | 0.6 | $0.47 |
| dialogue_check | 4 | standard | passed | 1.8 | $1.04 |
| dialogue_analyst | 5 | standard | passed | 0.0 | $0.16 |
| dialogue_planner | 5 | standard | passed | 2.1 | $0.73 |
| dialogue_architect | 5 | standard | passed | 0.4 | $0.38 |
| dialogue_check | 5 | standard | passed | 0.5 | $0.43 |
| recheck_plan | 1 | standard | passed | 0.4 | $0.30 |
| baseline | 1 | - | passed | 7.2 | $0.00 |
| write_tests | 1 | standard | passed | 12.6 | $7.30 |
| red | 1 | - | passed | 1.4 | $0.00 |
| build | 1 | standard | passed | 5.6 | $3.00 |
| test | 1 | - | passed | 7.3 | $0.00 |
| propose_breaks | 1 | standard | passed | 1.1 | $0.62 |
| try_breaks | 1 | - | passed | 6.0 | $0.00 |
| check_survivors | 1 | - | passed | 0.0 | $0.00 |
| check_scenario_breaks | 1 | - | passed | 0.0 | $0.00 |
| architecture_review | 1 | standard | passed | 1.5 | $1.12 |
| document | 1 | light | malformed | 0.9 | $0.03 |
| document | 2 | middle | passed | 0.3 | $0.30 |
| converge | 1 | standard | passed | 1.0 | $0.89 |
| retro | 1 | light | passed | 1.1 | $0.01 |
| finish | 1 | - | passed | 0.0 | $0.00 |

Total: 84.7 minutes of steps, $30.97.
Waiting for the operator, and between steps: 70.3 minutes.
The dialogue's speakers: $17.39 in all, the sum of their rows above; from the start and from each yes to spend more: $13.46, then $3.93 (a budget question quotes the allowance it ends).

## Commits on the run's branch

- `55f3707 Plan: Small fixes from use: plan`
- `a24eee3 Tests: Tests for the four small fixes. Fix 1: an accepted run whose…`
- `f4c9e8b Build: Built fixes 1 to 4 on top of the hand-built section A. Fix 1…`
- `6b07bd8 Backlog: A well-organised change: the engine decides what was left and…`
- `1b22501 Docs: This run made four fixes from use. (1) An accepted run whose…`
- `4f3a987 Retro: Four fixes from use were built and converged as one batch, with…`
