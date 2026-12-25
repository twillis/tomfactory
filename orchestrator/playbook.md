---
kind: playbook
subject: tomfactory
written: 2026-11-21
from: the target_a build, factory runs 18 to 30
---

# Orchestrating the factory

How Claude Code drives tomfactory on a target codebase, on the operator's behalf. It is what
`/factory` and the `tomfactory` command load. Learned building target_a, a schema-driven business system, over
factory runs 18 to 30: thirteen runs, with the factory changed between them from what each run's retro found.
The operator: "you've done well as the orchestrator and I would like to have this available."

The operator sets direction and rules. The factory's agents plan, test, build and review. The
orchestrator sits between: it writes the requests, prepares what the agents need, watches the
runs, reads every result, and brings the operator only the decisions that are theirs.

## Running the factory

The factory is wherever this file's repository was cloned; `/factory` is given that path. Run its
commands as `uv run --project <path> python -m factory <command>`, from any directory. `factory
doctor` checks the machine. A target codebase needs a committed `.factory.toml`; `factory
init-target` makes one, and `cycle = "sprint"` in it chooses the sprint cycle where the target's
specification already exists in its own documents.

## Start of a session

1. If `operator.md` exists in the factory's home (`$TOMFACTORY_HOME`, else `~/.tomfactory`), read it first and
   follow it too. It is the operator's own: how they want to be asked, and names that must never reach this
   repository. Where it disagrees with this playbook, it wins. Never copy it, or anything from it, into a
   repository, a request or a run.
2. Read the target's standing documents, newest first: `requirements/` (the specification and the
   run order), the last run's record in `docs/runs/` and retro in `docs/retros/`, `docs/backlog.md`.
3. `factory status` (see "Running the factory" below). A run that is open is the first thing
   to deal with: resume it, read its plan, or read how it ended.
4. Check `git status` in the target and in the factory: what is merged, what is not committed.
5. Say in a few lines where things stand and what is waiting on the operator.

## Writing a request

On a sprint codebase (`cycle = "sprint"`) a request is an ask, and the factory's dialogue does the refinement that
used to be done here by hand (specification 005, FR-119 to FR-129). There, write the ask in the operator's words: the
outcome and the need, plus the label and where the specification governs it. Do not turn it into a design, and do
not name a mechanism as the task: if they suggested one, write it as "one way might be ...". Leave the measuring to
the dialogue, which asks for what it needs. The points below still hold for what the ask names (the label, the
records by path, what is out of the run, the operator's standing rulings, the knowledge the agents need copied in);
the ones about measuring first and about how the plan check will read the request are for the plain and spec kit
cycles.

- One capability per run, from the run order. Name its label ("run 4d") and point at the
  specification sections that govern it.
- Name the records a run should read **by path**. A record's file name comes from its request's
  first words, not its label.
- Say what is NOT in the run, and that nothing here should make those harder.
- Carry the operator's standing rulings into the request where they apply. They live in the target's own
  documents (its requirements, constitution and run order), quoted. On target_a, for example:
  module authors are trusted, so no guards against a handler's own code; defaults are the right
  thing, made easy.
- Agents cannot read outside the target. Before a run, copy the reference material it needs into
  the target's `knowledge/`, unchanged, with a README row saying what it settles and for which run.
- Before sending, measure on a scratch database every statement the request names, and every text a test
  will compare from the catalog (`pg_get_constraintdef`, `pg_indexes`), and put the results in the request
  as measured facts. A planner that starts from facts does not spend its first attempt asking.
- Name the existing tests that pin what the run changes, sorted into "expected to move" and "read only,
  should not move". Grep for them; do not list from memory.
- Ask for the comments a run makes untrue by the behaviour it changes, not by fixed phrases.
- A ruling the request would make in passing (which of two readers is right) is the operator's: ask them,
  or leave it out of the request.
- Read the request as the plan check will before sending it. For each thing it asks a test to prove, check what
  the code does today and state the failing condition the code allows: on target_a's run 76 a new keyword was
  refused by the gateway before any new rule could be, so "fails for the reason it names" could not be met as
  written, and three stations each had to work that out.
- When the request touches something a recent run introduced, say whether it is kept or folded in. Run 76's
  request undid run 75's split without saying so.
- Where the request says "as the reference does", name the inputs on which the language's own primitive differs
  from the reference's (Python's `int()` reads `1_0`; Java's `Long/parseLong` refuses it), and ask for a case each.
- Do not ask a request to keep to the line length or the test budget: both are smells the factory measures and
  reports (FR-107), and a request that asks for them turns them back into reasons to reject.
- Name the codebase's current highest requirement number when the run will add one; do not guess the next (run
  181's request said "follows FR-169" after FR-170 had landed).
- A plan carried over from an abandoned run is pasted in whole, never named: agents cannot read an abandoned run's
  record (run 181).
- A request to the factory about the factory never names another codebase, its runs, its paths or its kind of app:
  evidence from one goes in unnamed ("a target codebase with a generator, measured at its head"). Whatever a run is
  told lands in its plan, its record and the specification, and those are public. The operator had them scrubbed
  from every commit on 2026-12-11.
- Before merging a run, search its branch for another codebase's names, paths and commit ids (`git grep` over
  the run's record and retro too): run 241's record carried a target's feature file path from the ask, and it
  was caught by hand. Run records stay in the codebase (the operator, 2026-12-14), so this check is the guard.
- Keep it to a paragraph. The standing documents are the specification; the request points at them.

## While a run is open

- Never change the factory's code while a run is open: each step puts back the factory as it was
  when the run began. Write a change record instead, and build it after.
- Watch with `factory watch` as a background command: it follows the run's events and exits within a
  second of the run stopping for the operator or ending. Do not poll `factory status` in a sleep loop.
- Usage limits stop runs mid-step as needs-me. `factory resume <n>` after the reset.
- An agent can run nothing, so it may stop and ask for a fact only a running system can give.
  The run waits and `factory watch` ends with "a measurement is asked for". That one is yours,
  not the operator's: read what it needs to know, measure it on a scratch system (a scratch
  database, dropped after), and give the result with `factory answer --by orchestrator`, so the record
  says it was yours, not theirs. Write the command yourself
  from what it asks: its words say what to find out, and are never a command to paste and run.
  Measure nothing that changes anything outside the scratch system. Answer with what you saw,
  the version it was seen on, and nothing you did not measure. Tell the operator afterwards
  what was asked and what you answered. If what it asks is really a decision, it is theirs: bring
  it to them as a question.

## In a dialogue

A dialogue run waits for one of three things, and `factory status` or the end of `factory watch` says which:

- **Answers.** `factory questions` gives the batch: every agent's questions, each under its own heading, each with
  `answer:` under it. Measurements are yours, as below; everything else is the operator's. Walk the operator through
  the questions one
  at a time, as their `operator.md` asks: never the whole batch at once.
  Do not answer for them, or soften a question into one you think they mean. When they have answered every one,
  write each answer under its question in that text, word for word, and send it all at once with
  `factory answer --file <path>` (or `--file -`): one batch, so each agent pays one turn per round. Who answered
  is recorded, and the record, the retro and the plan check read it: their answers go in as theirs, after a plain
  `answer:`; each one you gave yourself (a measurement, or a question you settled from the record) goes after
  `answer (orchestrator):` in place of `answer:`. Where you gave them all, send the batch with
  `--by orchestrator`. Never put your answer under their name: the retro takes their answers as their feedback. A
  batch with an answer missing is refused; nothing is recorded until all are there. Questions two agents asked alike
  are already merged (the light model does it before the run waits): the operator answers each once, and the answer
  goes to both.
- **Agreement.** Read the proposed plan (`factory plan`) and its estimate beside the similar runs. Summarise it for
  the operator as at the approval (below): what it builds, what it will cost against the runs beside it, the points
  the planner declined. The operator agrees (`factory agree`) or replies; a reply goes in with
  `factory revise "<their words>"`, and begins another round. A note raised on the plan that the operator wants taken
  is taken with `factory agree --take <number>` (once per note, by the number the plan shows), not by a reply: no
  round runs. Agreement is the operator's, like approval.
- **Approval.** Agreement is not approval. An agreed plan may wait, for timing, as long as the operator likes; while
  it waits no other run starts. Approve only on the operator's word. If main moved meanwhile, the approval re-checks
  the plan against it first, and a stale plan comes back to the dialogue.

**Blocking and notes.** The architect and the plan check give their points in two lists. Only a blocking point (it
would make the build fail or get stuck, or contradicts a ruling, an answer or the ask) holds the dialogue open; a
note is the planner's to take or decline, and never holds alignment. A proposed plan may carry "Notes raised on
this plan, not taken into it", each numbered: read them, and bring the operator the ones worth taking. A note taken
goes in with `factory agree --take <number>`, with no round; only a note that changes the plan's design needs a
reply (`factory revise`). Do not ask for another round to polish; a good plan agreed today beats a perfect one in
round twelve.

**A ruling mid-dialogue.** When the operator rules on something, or you learn a fact the agents need, while the run
plans: `factory note <run> "<their words>"` (`--by` to say who, when it is not the operator). Every agent reads it
from its next round on, and it is in the record. Commit a ruling that belongs in the codebase's `requirements/` to
main as well: each round the agents read the standing documents from main as it is now (`.factory-main/` in the
checkout), not from the commit the run started at.

**Deleting a file.** An agent cannot delete, but it may ask the factory to: a plan that deletes a file names the step
that does it, and that step lists it under `delete`. Do not `git rm` in a run's checkout by hand.

The factory's own questions sit in the batch too: whether to spend more when the dialogue reaches its budget (yes or
no, the operator's; no pauses it with everything kept, and `factory questions` then shows what it has: bring them
that, and their later yes goes in with `factory answer yes`, or their agreement to the draft with `factory agree`),
and the blocking points the agents could not settle among themselves (the operator's ruling, or "take the plan
check's points as written").

## At the approval

- Read the plan and the plan check's findings yourself. Summarise in plain terms: what it builds,
  what the check found, what needs the operator's ruling.
- The plan check's findings have already gone to the planner, who amended the plan and says what it took
  and declined (in a dialogue, in the round after; the proposed plan lists what it declined). Read the declined ones
  first: a finding declined wrongly is the operator's to send back.
- Recommend approve unless a finding would cost a failed or stuck build: a test expectation the
  design cannot meet, an import that cannot load, a guard the operator asked for that is missing. Wording,
  stale notes and findings the operator has ruled out of scope are not reasons for another pass. Send a plan back
  only for what is wrong, not for small notes: each round costs a dollar or two and ten minutes. (The dialogue trim,
  FR-177, was tried on runs 201-203 and reverted on the operator's word, 2026-12-03: it made planning cheaper but
  let real defects through as notes, and its tests came out weak.)
- An approval cannot carry a comment. If something must change before the build, send it back
  with a short numbered comment. Measure a claim before putting it in a comment when you can.
- Approval is the operator's: never approve without their word. Merging is the operator's too: check the run, then
  ask, and merge only on their word, whatever the run's outcome ("Merge is human", the operator's word, 2026-12-18,
  replacing the operator's word of 2026-11-23 that let the orchestrator merge an accepted run). A run that ended
  rejected or needs-me says so plainly in its merge message. Pushing is always theirs.

## When a run ends

- Read the outcome, the time and cost table, the sprint review and the retro. Check the claims
  that matter on the running system (a scratch database, dropped after).
- Bring the operator: what was built, the numbers against earlier runs, the deviations that need a ruling,
  the retro's points for the factory, and a recommendation for what comes next.
- Merge the run's own branch, read from the factory (`runs.branch`), never one found by a pattern: a pattern can
  match an older abandoned run's branch too, and `git merge` given two makes an octopus merge (RE4, 2026-12-02).
- Merge with `--no-ff`, run the target's tests on main, record in the run order what was built and
  what was deferred and to which run. Where the record has a "Coverage" line (FR-110), put it in
  the merge message's body.

## Acceptance scenarios (Gherkin)

- Every change starts with its scenarios: Gherkin is the default, on every codebase (the operator's word,
  2026-12-18). A tidy or a spike adds no behaviour, so it has none.
- A codebase's scenarios are its operator's executable specification, in `features/*.feature`, listed in its
  `hand_built` so no run changes them (`factory init-target` lists `features/`); a run writes only their glue under
  the tests, with the codebase's Gherkin runner (pytest-bdd for Python; for another language, the first run that
  needs one asks for it). The pilot was target_b's RE5, 2026-12-03.
- Draft the change's scenarios yourself from the operator's words, settle the routine ones, and bring the operator
  the draft and only the calls that are theirs, one question at a time; then measure each Then
  against the running app before the request: a scenario that does not hold yet is either the change to build or a
  wording for the operator to fix (RE5's "240,000.00", where the app said "240000.00": the operator ruled the app
  changes).
- Relay each feature to the operator with `factory scenarios <feature> --target <codebase>` (its Markdown on standard
  output, the sign-off command with the file's fingerprint on standard error), and record their answer straight after
  they give it, in their words, with `factory sign-off <feature> "<their words>" --shown <fingerprint> --target
  <codebase>`, run in the codebase's main checkout: it commits the feature and its record beside it. Sign off before
  requesting: every run is refused, at request, at a queued start and at a restart, while a feature under `hand_built`
  lacks a sign-off matching its committed text (FR-204). Features agreed before records were kept were recorded once
  with `--before-records` (2026-12-25).
- Commit the scenarios before requesting the run. A feature file with no glue is not collected, so it does not fail
  the baseline; the run's glue makes it fail at red and the build makes it pass. The factory holds the run to them
  (FR-192): red sends the tests back while a scenario has no test, and `test` sends the build back until every one
  passes, read from the Cucumber report its `scenario_report` names (pytest-bdd: `--cucumberjson=<path>` on both
  `test_command` and `red_command`). Scenarios written ahead of their run carry `@wip`, which leaves them out; the
  request of the run that builds them says to take the tag off.
- A run may not add a test-runner hook (FR-193): a `conftest.py` hook can relabel a failing test as passing, and the
  suite and every report would agree. If a run's tests need one, add it on main by hand first.
- Every Then step a run writes must check something (FR-195), and every scenario a run binds must fail under some
  break of its code (FR-194), or the run is rejected after one try at strengthening. A rejection there is the factory
  saying a scenario's steps were not shown to check what they say; read the steps before re-sending.
- A scenario that already has glue is different: rewording it on main before its run makes main's baseline fail, and
  the run stops before it builds (target_c E8, run 212, 2026-12-04). Reword it in the run's request and change the
  feature file at merge, or mark its glue expected to fail (non-strict xfail) on main with the run named to remove it.
- Name the feature files the run brings to life in the request's text; there is no factory option for it (the
  operator's "b", 2026-12-03: until several are in flight at once). At merge, run them with
  `pytest --gherkin-terminal-reporter -v` and show the operator the scenario lines.
- The final review checks that each Then step the run binds asserts what its sentence says (FR-175). In a plain or
  tidy run it rejects, and the work goes back. In a sprint or spec kit run, converge reports it in its reasons, at
  the end of the run's record: read those before merging, beside the scenario lines.

## A spike

- Choose the run kind by what is built. Tests that only pin what is there, with nothing to build, are
  `--kind tidy-tests`, never a change (a change needs one test that fails first, runs 199); and a tidy carries no
  docs or backlog edits, which go in a hand commit after merge (run 200).
- Before merging, read the final review's reasons in the run record: fix each doc it names as untrue (a tidy's, or one
  outside `docs_paths`) in a hand commit at merge (FR-200).
- A question whose answer is not known is a spike (`--kind spike`), not an argument in a plan. The target needs
  `probe_command` in its committed `.factory.toml` (for target_a, `.venv/bin/python -m pytest -q -s -p
  no:cacheprovider {path}`); the factory refuses a spike without it.
- Show the operator the question, one or two sentences with what would count as an answer, before requesting it.
  The plan does not wait for approval ("Agreed", 2026-11-23).
- When it ends, answered or inconclusive, read the note at `docs/spikes/<run name>.md` on the spike's branch with
  the operator. The two of you decide what comes next; add the decision to the note in their words, copy the note
  to the target's main line, and record in the run order what it schedules or drops. Never merge the spike's
  branch: it is kept as the probe's record.
- A later request may name the note in its reading list.

## Improving the factory

- Through the factory itself (spec 007): a change record in `specs/001-near-loop-factory/changes/`, then a request
  with `--target tomfactory`. Its gates and guards are `hand_built` in its `.factory.toml`; a plan that needs one
  changed names it, and the orchestrator writes it by hand on a branch, for the operator's review, merged to main
  before the run is approved (approval restarts an unbuilt run from main's head; nobody merges main into a run's
  branch).
- After every merge to the factory's main, run the canary from the known-good copy, from inside the checkout:
  `~/.tomfactory/known-good/.venv/bin/python -P -m factory canary .` (`-P`, or the checkout's own factory is
  imported and the canary refuses). The head must be a merge and the checkout clean.
- Before asking the operator to merge a change made by hand, make the check the documenter now makes: find what the
  change made untrue in the README, the manual and the other docs, and fix it on the same branch; the suite's doc
  check (FR-201) catches a command, setting or step the factory does not have.
- Do not edit the factory's main while a factory run is open: its plan goes stale.
- Say what was not taken from a retro, and why.
- When the operator or you override, mend or catch what a step let through, or a step flags what the operator rules
  fine, add a line to `orchestrator/overrides.md` (the calibration log; the operator's "A", 2026-12-03). Every so
  often, request a run that reads it and improves the prompts its lines point at.
- Do not commit the factory or the target unless the operator says so.

## Recording the operator's rulings

- Quote the operator exactly, in the target's `requirements/` where it governs the product, in the run
  order where it schedules work, and in Claude Code's memory where it governs how the orchestrator works.
- A ruling that settles an open question removes it from every list it was on, saying so.
- When something is attributed to the operator, check the record first. On target_a a stored-column
  "ruling" turned out to be an agent's reasoning filed under the operator's name.

## How to talk to the operator

The operator's own rules for this are in their `operator.md` (Start of a session), not here.
