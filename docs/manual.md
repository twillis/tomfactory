# tomfactory: the manual

Everything the README leaves out: the commands, every step of a run, the settings a codebase can choose, and how the
factory is built and kept. Start with the [README](../README.md); you do not need this to use the factory from the
browser.

## How this was built, and why

I wanted to work *near* the loop with AI coding agents instead of *in* it: hand over a
request, read and approve a plan, and be told when it is done, without supervising every
step. Most "agentic" setups let the agent decide what happens next. This one does not.
**Agents propose; code disposes.** A plain Python script owns the order of steps, runs the
tests itself, and checks every result; the agents have no shell.

It was built in two days, by me working with Claude Code, in the same way it now works:

- **Specification first.** [spec kit](https://github.com/github/spec-kit) for the
  specification, plan and task list (`specs/`), and an independent analysis pass before any
  code was written, which found 39 problems, 8 of them critical, that were fixed in the
  documents first.
- **A constitution the work is held to** (`.specify/memory/constitution.md`). Among its
  rules: every requirement has tests that fail before it is built (78 requirements, each
  named by a test, enforced when the tests are collected), and "the most functionality for
  the least code, impeccably organised".
- **Personas per step.** A test writer who is not the code writer, a reviewer who may change
  nothing, an architect whose review is advice for a backlog, and a lead who answers the
  other agents' questions before they reach me (`personas/`).
- **Measured, not assumed.** Before containing agent-written tests, a harmless stand-in test
  showed they could read `~/.ssh`, reach the network and the docker socket, and outlive
  their step. Three ways to contain them were measured; the one chosen (bubblewrap) closes
  every hole, and the stand-in test is now a permanent check.
- **The factory reviewed itself.** Its own architect persona was run over its code and
  found 44 things to improve; all 44 were addressed, with the tests green after each.

Then it was used: **17 real runs** built [tomfactory-viewer](https://github.com/twillis/tomfactory-viewer),
a small web app for watching the factory's runs. Three consecutive requests were accepted
first time at about 7 minutes and $6 each. Along the way the runs exposed real problems: a
test writer producing ten lines of tests per line of code, a review that could reject but
not guide, no way to tidy without a failing test first, and work lost to a usage limit. Each
became a change to the factory, made test first. The record of each is in
`specs/001-near-loop-factory/changes/`.

Then it was used on something bigger: **thirteen runs (18 to 30)** built the first layers of
an ERP library: a schema-driven, multi-tenant business system, in Python, from a specification the
operator wrote first. Its first package needed SQLAlchemy, Pyramid and a PostgreSQL driver, and
containment let in none of them, so a codebase can now name its tools and a setup command. The
runs on Opus and Fable showed planning took two-thirds of the time, so a run now waits once, at
the plan, and then goes to the end as a sprint, reporting what deviated instead of going back to
planning. Every run ends with a retro by the agents and a time-and-cost table, and the retros
drove most of what followed: a plan check before the approval, the tests before and after the
build in every record, and a `sprint` cycle for a codebase whose specification already exists,
since spec kit re-derived one every run. Each is in `specs/001-near-loop-factory/changes/`.

About 4,350 lines of Python, 654 tests, standard library plus pytest. What is next is in
`docs/next.md`.

## Driving it from Claude Code: `/factory`

You can run the factory by hand with the commands below. Or let Claude Code drive it for you:
write the requests, prepare what the agents need, watch the runs, read every plan and result,
and bring you only the decisions that are yours. That is the `/factory` command, and it is how
the ERP library's runs (18 to 30) were done.

It is two files in `orchestrator/`:

- `playbook.md` is what the orchestrator does: starting a session, writing a request, what to
  do at the approval and when a run ends, improving the factory between runs and recording your
  rulings. It is the lessons of those thirteen runs, written down.
- `factory.md` is the command itself, which loads the playbook.

Your own rules (how you want to be asked, and names that must never reach this repository) go in
`~/.tomfactory/operator.md` (or `$TOMFACTORY_HOME/operator.md`). The orchestrator reads it first at
the start of a session, and where it disagrees with the playbook, it wins. It is yours: never commit it.

### The quickest way: `tomfactory`

The installer (`./install.sh`, in the README) puts the command on your PATH; by hand, in the clone, it is:

```bash
uv tool install --editable .
```

Then, in the codebase you want built:

```bash
tomfactory                                          # what /factory does with no words
tomfactory status
tomfactory the next capability in the run order
tomfactory --web                                    # the workbench's page, in the browser
```

It opens Claude Code with the `/factory` command's text as its first prompt and the words you give as
what you want. It runs on your Claude Code subscription, with no API key, and installs nothing into
Claude Code. It needs the editable install to find `orchestrator/` beside the factory.

`tomfactory --web` starts the operator's workbench instead (`tomfactory-workbench serve --factory <this clone>
--open`) and passes on any words after it, such as `--token T`. The workbench is part of this codebase
(`workbench/`; see `docs/workbench.md`), so it is installed with tomfactory, by `uv tool install --editable .`.

### `/factory` inside a session you already have

The installer's step 3 adds the command to Claude Code. By hand, after the steps under "What it needs" below:

```bash
git clone https://github.com/twillis/tomfactory.git
cd tomfactory
uv sync
uv run python -m factory doctor
orchestrator/install.sh              # /factory in every project, as ~/.claude/commands/factory.md
orchestrator/install.sh ~/my-app     # or in one project only, as ~/my-app/.claude/commands/factory.md
```

The installer writes the command with this clone's path filled in; run it again if you move the
clone. Then, in Claude Code, in the codebase you want built:

```text
/factory status
/factory the next capability in the run order
/factory retro
```

The orchestrator approves nothing and merges nothing without your word. When you change how you
want it to work, what holds for any operator goes in `orchestrator/playbook.md`; what is yours goes
in your `operator.md`.

## How a run flows

A new codebase uses the sprint cycle: the agents talk a request through with you before they plan (see "Planning is a
dialogue" below). The table shows the plain cycle, which a codebase gets when it names no cycle; the sprint cycle has the
same steps after the plan.

A run is one attempt to carry out one request. It goes through thirteen steps. Seven are done
by an agent, each with its own persona. Six are done by plain code.

| # | Step | Done by | What it does | What it may change |
|---|------|---------|--------------|--------------------|
| 1 | `plan` | agent: planner | Reads the request, your ideals and the codebase; writes a plan | nothing — or, where the target uses spec kit, its specification and plan documents |
| — | *wait* | you | Approve, send back with a comment, or abandon | — |
| 2 | `baseline` | code | Runs the existing tests before anything changes | nothing |
| 3 | `write_tests` | agent: test writer | Writes tests that describe the change, edge cases first | test files only |
| 4 | `red` | code | Runs the tests: only the run's own test files, where the codebase says how. They must **fail** | nothing |
| 5 | `build` | agent: code writer | Makes the tests pass | anything except tests |
| 6 | `test` | code | Runs the tests. They must **pass** | nothing |
| 7 | `propose_breaks` | agent: reviewer | Proposes, for each new test, one small edit to the run's code that should make it fail; a guard on existing behaviour gets none, unless it is one of your scenarios, which gets one that bypasses what it guards (FR-194). **Advisory** | nothing |
| 8 | `try_breaks` | code | Makes each break in turn, runs the break's own test file and the files binding your scenarios (all the run's test files where it cannot tell), puts the code back; what it finds is a **smell** (FR-185) | nothing |
| 9 | `check_survivors` | code | A test that still passed with what it claims broken sends the run to `strengthen_tests` (agent: test writer, test files only), **once**; then `test` and the breaks again. Found again, it is told to the review, not chased | nothing |
| 10 | `check_scenario_breaks` | code | Each of your scenarios the run bound must have failed under at least one break, proof its steps check what they say; if not, `strengthen_tests` **once**, then the run is **rejected** (FR-194) | nothing |
| 11 | `architecture_review` | agent: architect | Reviews the change for maintainability; adds suggestions and warnings to a backlog. **Advisory**: it never fails the run | documentation only |
| 12 | `document` | agent: documenter | Writes an account of what changed, and fixes the docs under `docs_paths` that the change made untrue (FR-198), searching with the history (`docs/runs/`, `docs/retros/`, the backlog's closed entries, the changelog's earlier entries) left out; states figures only from what the factory measured (the record's "What the factory measured") | documentation only |
| 13 | `review` | agent: reviewer | Judges the whole result against the request, the plan and your ideals. A doc under `docs_paths` the change made untrue goes to `mend_docs` (agent: documenter, documentation only) **once**, then the review again; found again, the run is **rejected** (FR-197). A doc outside `docs_paths`, or any doc a tidy's review names, is named for the orchestrator to fix at merge (FR-200) | nothing |
| 14 | `finish` | code | Ends the run as accepted, saying so in its reason where a step's findings were left for the merge | nothing |

A change run that binds the operator's scenarios builds them one at a time, not in one pass (FR-205). Steps 3 to 6
run once for each scenario, in the order the feature files give them: the test writer writes that scenario's glue and
the tests its build makes pass; red must see them fail; the builder makes them pass; `test` passes the scenario and
commits the build. Red's tests are committed too, each commit naming its scenario. Then the next scenario starts. A
failing build is tried again on its own, keeping the earlier commits; a build that breaks an earlier scenario is sent
back naming it. The breaks, the architect and the reviews still run once, after the last scenario. A run that binds no
scenario, and a tidy, builds once, as the table shows.

On a codebase that chooses the sprint cycle (below), step 1 is a dialogue instead: rounds of `dialogue_analyst`,
`dialogue_planner`, `dialogue_architect` and `dialogue_check`, each asking you its own few short questions, until the
planner proposes a plan you agree to; then your approval; then, if the codebase moved meanwhile, `recheck_plan`.
See "Planning is a dialogue".

The idea underneath is **agents propose, code disposes**. An agent is only ever asked to
think and to write files. Whether the tests pass is found out by running them, never by
asking an agent. Whether an agent stayed inside what it was allowed to change is found out
from git, never from what the agent says it did.

### What happens after each step

Nine rules, applied in this order:

1. The step changed something it may not → the change is undone, the run ends, **needs-me**.
2. The step is advisory and failed in any other way → the failure is recorded and the run carries on.
3. The agent asked a question instead of finishing → the lead answers if it can, otherwise you are asked.
4. The step, or the codebase's generator after it, ran past its time limit → **needs-me**.
5. A check, or the generator, could not be contained, so it was not run → **needs-me**.
6. The agent program failed, or refused to let the agent work in its own checkout → **needs-me**.
7. An agent's reply did not end with the JSON it was asked for → that step runs again.
8. One of the step's own checks failed → what the step's entry says. Failing tests send the
   work back to `build`. Tests that do not fail first send it back to `write_tests`. A
   judging step's verdict chooses its route: the review's reject ends the run **rejected**
   (in a tidy, it sends the work back); a judge that contradicts itself is asked again.
   A failed generator sends the step back by its entry's `on_fail`, whatever its verdict.
9. Everything passed → the next step.

One more route, off the usual path. The builder may not change a test, so a test that can
never pass (a wrong expected value, a setup that leaves something out) used to cost it every
attempt. Now the builder says so, with the verdict `test_defect`, naming each such test in
`defective_tests`, and the `mend_tests` step asks the test writer to correct those tests and
nothing else; the tests are then run again. It goes on to `test`, not back to `red`, because the
build is already there. The test writer is given the builder's reasons, the tests it names (and
those earlier reports named), and what the last test run's report named as failing, each with
its message, where the codebase names a `test_report`. It may find the builder wrong and change
nothing.

Each defect gets its own mend: a later report that names a test no earlier report named is
mended too, so a builder that finds a second, different mistake in the tests is not left to spend
its attempts repeating it. A report that names only tests reported before is not chased (the
test writer has had its say on them, and asking again would only go back and forth): the tests
are run and their failure takes its usual course. A runner's `tests/test_x.py::test_z` and a test
report's `tests.test_x::test_z` count as the same test. There are at most two mends in a run: a
third different defect in one run's tests is for you to look at. A codebase can raise that with
`rework_at_most` on `[steps.build]` (below).

No step runs more than three times in one run (you can change the number per request). What counts is the
step's own work: a run that asked a question you answered does not count, and sending a plan back gives
the planner its attempts again, and converge sending unbuilt work back gives the build its attempts again (it sends
back once). Converge sending a weak Then step to `strengthen_tests` has its own once in the same way, whatever
break-hunting used. In a run built one scenario at a time, `write_tests` through `test` count from their scenario's start
instead (FR-205); `mend_tests` and `strengthen_tests` still count per run. A step that asks ends once it has asked three questions, counted the same
way: one the lead answered still counts, so a step that only asks still ends, and its rejections do not count
toward this (FR-183). When a step has used its attempts or its questions, the run ends as **needs-me** and tells
you what failed; a question still waiting is named, and `factory answer` carries the run on from it (FR-180).

### How a run ends

Every run ends in exactly one of three outcomes, with a reason you can read:

- **accepted** — the tests pass and the review found the result matches the request, the
  plan and your ideals. The work is on a branch, waiting for you to merge it. Where a step's findings were left for
  the merge, because its tries were used up, the reason says so and names the step ("accepted — with findings left for
  the merge, from the converge step"), so an accepted run is never taken as clean without it. The findings are in the
  run's record.
- **rejected** — the review found a mismatch, you abandoned the request, or you answered a change's run-kind question
  with a tidy (see "A change that says it alters no behaviour" below).
- **needs-me** — the factory could not finish on its own.

A spike, whose product is an answer and not a change, ends instead as **answered** or
**inconclusive**, and only a spike ends so (see "Spikes" below); it can also end needs-me.

### Where the work goes

Each run works in its own checkout of the target codebase, on its own branch
(`factory/<when it was requested>-<first words of the request>`, for example
`factory/20261119-145203-add-a-greeting`). Your own working copy is never touched. An
accepted run leaves up to six commits on its branch: the plan you approved, the tests, the
change, the architect's backlog notes if it had any, the documentation, and the run's record. A run that builds scenarios one at a time leaves, for each scenario, its tests
and its build in place of the one tests commit and the one change commit, so its count is higher: each names its
scenario (`Tests for scenario 2/3: …`, `Build for scenario 2/3: …`) and says `Scenario: <file>: <title>` in its body.
Each commit says what it holds, in at most 72 characters: `Plan: <the plan's title>`,
`Tests: …`, `Build: …`, `Backlog: …`, `Docs: …` and `Retro: …` in the words of the agent that
wrote them, and `Accepted: <the plan's title>` (or `Rejected:`, `Needs me:`) for the record at the end, whose body gives
the outcome's reason, the review and the time and cost. Every body names the run and its request
and ends with the trailers `Factory-Run:` and `Factory-Step:`, so `git log --grep "Factory-Run: 62"`
finds a run's commits. The record is one file under `docs/runs/`, with the branch's own name. Neither is named by the
run's number, which is counted on your machine alone, so two people working on one codebase do
not collide. It is written when you approve the
plan (the request, anything you sent it back with, the plan) and completed when the run ends,
whatever the outcome (every step, the outcome and why, the review, the commits, and, for a run built one scenario at a time, each scenario's failing and passing results and its
commit; a step a check failed says why, naming
the failing tests where the test command's output names them), so the reason
for a change, and how it was made, travel with it. On a spec kit codebase spec kit's own
documents under `specs/` hold the plan, and the record is written at the end only.
**You merge the branch yourself.** The factory never merges.

## Using the factory

Commands are run from this folder as `uv run python -m factory <command>`, or from any directory as
`uv run --project /path/to/tomfactory python -m factory <command>`: `uv sync` installs the factory into
its own environment. Below they are
written `factory <command>`: the installer puts a `factory` command on your PATH that runs them, from any folder.
Without it, an alias does the same:

```bash
alias factory='uv run --project /path/to/tomfactory python -m factory'
```

### What it needs

Linux only (see the README). It was built and tested on Ubuntu 26.04. The versions it was tested with are in
brackets.

| Needed | For | Install |
|--------|-----|---------|
| Python 3.13 and [uv](https://docs.astral.sh/uv/) | running the factory | `curl -LsSf https://astral.sh/uv/install.sh \| sh` (uv 0.11) |
| git | each run's own checkout and branch | your distribution's package (git 2.x) |
| [Claude Code](https://docs.claude.com/en/docs/claude-code), signed in | the agents; it runs on your Claude subscription | `npm install -g @anthropic-ai/claude-code`, then run `claude` once to sign in (2.1) |
| bubblewrap | running a codebase's tests contained; without it the factory refuses to run them | `sudo apt install bubblewrap` (0.11) |
| notify-send | the desktop notification when a run needs you or has finished; optional | `sudo apt install libnotify-bin` |
| [spec kit](https://github.com/github/spec-kit)'s `specify` command | only for a codebase made with `--spec-kit`; the plain cycle does not use it | `uv tool install specify-cli --from git+https://github.com/github/spec-kit.git` (1.3.3) |

Then, from this directory:

```bash
uv sync                             # pytest with its plugins, pytest-bdd and pytest-playwright, and complexipy, for the factory's own tests; the factory needs nothing else
uv run python tests/set_up_page_tests.py   # the workbench page's tests: a headless Chromium and the page's libraries
uv run python -m factory doctor     # checks git, the agent, notifications, its home and containment
```

### Before the first run

```bash
factory doctor                      # is everything it needs installed and working?
factory init-target ../my-app       # make a new, empty codebase for it to work on
factory ideals --edit               # optional: state the ideals every run is held to
```

`factory init-target` creates a git repository with a small settings file, `.factory.toml`,
that says how to run that codebase's tests and where its tests and documentation live. To
use the factory on a codebase you already have, commit a `.factory.toml` to it by hand; the
one `init-target` writes is the example to copy.

### A run, start to finish

```bash
factory request "Add a page that says hello." --target ../my-app
```

A run is named by its ref, which names its branch, its record and its retro: `--ref sc-123` gives a card's id, say
(a short slug of lower-case letters, digits and hyphens). Without one, the request's first line names it, so a
request that opens with a title ("Run 10a, sign-in: ...") is named `<stamp>-run-10a-sign-in`.

A run is refused while one of the codebase's features (a `.feature` file under its `hand_built`) is not signed off
as it stands (FR-204): when it is requested, when a queued request starts (it ends needing you; abandon it and
request again), and when an approval or a resume starts it again from a moved head. Sign the features off from the
codebase's main checkout, not from a run's, so the record is committed on the line the gate reads:

```bash
factory scenarios features/greeting.feature --target ../my-app    # the Markdown to relay; the sign-off command on stderr
factory sign-off features/greeting.feature "Yes" --shown <fingerprint> --target ../my-app
factory sign-off features/older.feature --before-records 2026-12-20 --ruling "Yes" --target ../my-app   # once
```

The sign-off is kept beside the feature, `features/greeting.sign-offs.json`, with what was shown, the words and the
time, and committed with it (FR-203). A feature agreed before records were kept is recorded once with
`--before-records`. Neither command moves the queue.

On a sprint codebase this starts a dialogue, not a plan: the agents ask before they plan, and you answer, agree to
the plan they propose, and then approve it, as "Planning is a dialogue" below describes:

```bash
factory questions                   # the agents' questions, each agent's on its own
factory answer                      # opens them in your editor; write each answer under its question, save
factory answer --file answers.md    # or the batch from a file, or one waiting question's answer as plain text
                                    # (or - for standard input)
factory answer --by orchestrator    # recorded as the orchestrator's, not yours (operator is the default)
factory answer --by orchestrator -- 176 "-- a SQL comment"   # after --, the answer may start with - or hold --
factory note "Ruling: ..."          # a ruling or fact every agent reads from its next round on
factory plan                        # the plan they propose, with its estimate
factory agree                       # agree to it: this is not yet approval
factory agree --take 2 --take 3     # agree, taking notes 2 and 3 on the plan into it (by the numbers it shows); no round runs
factory approve                     # now build it
```

Add `--kind tidy-tests` or `--kind tidy-code` for a change that must not alter behaviour, or `--kind spike`
for a question to be answered by a throwaway probe; see below. On a sprint codebase, a change request that says it
alters no behaviour is asked which kind it should be before any plan (see "A change that says it alters no behaviour").

This returns at once. A plan is written in the background, and a desktop notification tells
you when it is ready.

```bash
factory plan                        # read the plan
factory approve                     # go ahead: the rest is unattended
factory revise "Also show the time."    # or: send it back with a comment
factory abandon                     # or: give up on the request
factory answer "..."                # if it stopped to ask you something
```

After `factory approve` you are not needed until the notification that the run has ended.

```bash
factory status                      # what is it doing now?
factory watch                       # follow the run that holds the line as it happens
factory show                        # the whole run: every step, what it was asked, what it produced
factory show --step 12              # one step in full, with everything the agent did
factory costs                       # what every run cost, by phase, newest first
factory stop                        # stop a run; nothing it started is left running
factory resume                      # carry on a run that stopped as needs-me: from where it stopped, or from main's head if it built nothing
```

A passed step that gives an account of what it did (the documenter's, for one) prints that account under its end line
in `factory show --step` and `factory watch` as soon as the step ends, while the run goes on.

An approved run that stopped before it built anything starts again from the codebase's head when you resume it, if
the head has moved, and its plan is re-checked against it first, as at approval (FR-125, FR-173). Where the head has
moved and one of the codebase's features there is not signed off as it stands, the resume is refused and the run still
needs you (FR-204).

Resuming puts back whatever a stopped agent left half-done. Where the step that stopped is the factory's
own (the tests failing after the build used its attempts), the build's work is kept: mend what was
wrong, commit it in the run's checkout, and the resumed step checks the work again.
That is the way through when the test writer's mends (`mend_tests`, above) did not settle it.

Every command that takes a run works on the most recent run unless you give its number:
`factory show 3`. The exception is `factory watch`, which follows the run that holds the line, so it never waits on a
queued one. `factory plan`, `factory status`, `factory show` and `factory costs` take `--json`.

`factory status`, `factory show` and `factory costs` take `--read-only`, for a reader such as the viewer (FR-146). Every other command
first tidies the home: a run whose driver has died is ended as needs-me, "interrupted", and an older database is
brought up to date. With `--read-only` nothing is changed: the database is opened read-only, no run is ended and no
process stopped, and a home with no database, or one of another version than this factory reads, is refused, saying
so. (SQLite may still keep its own `factory.db-shm` beside the database.)

`factory status --brief` prints, as JSON, what a board needs of each recent run and nothing more (FR-147):

```json
{"id": 99, "state": "planning", "outcome": null, "request_words": "Ask (from the operator, ... first twenty words …",
 "current_step": "dialogue_planner", "stages": [...]}
```

No step's prompt or what it produced is in it, so it does not grow with them; `factory status --json` has them all.
`factory status --limit 30` gives the 30 most recent runs, in either form (10 by default).
`factory status --target <path>` gives every run on that codebase, newest first (`--limit` still caps it), and
`factory codebases` lists every codebase the factory holds a run on, by its newest run (FR-190, FR-191).
`factory status --target <path>` gives every run on that codebase, newest first (with `--limit`, only the newest of
them), and `factory codebases` lists every codebase the factory holds a run on, by its newest run (FR-190, FR-191).
Both take `--json` and `--read-only`.

`factory show --json`, and each run in `factory status --json`, carries `stages`: the run's progress, for a reader
such as the viewer to draw without a copy of the workflows (FR-145). It is the main path of the run's own workflow, left to
right: from its first step, each step's next on passing, and past a wait to where approval leads. Your waits are
stages too, after the step that waits: `answers`, `agreement` and `approval` in a planning dialogue, `approval`
elsewhere; a spike has none. A step off the main path that the run took (`mend_tests`, `recheck_plan`) is shown
before the step it leads to. Each stage is:

```json
{"name": "build", "by": "code_writer", "group": "building", "state": "done", "tries": 2}
```

- `by`: the step's persona, `code` for a code step, `operator` for one of your waits.
- `group`: `planning`, `waiting`, `building` or `reviewing` (`workflows.STAGE_GROUPS`; the waits are `waiting`).
- `state`: `done`; `current`, the step it is on or the wait it waits at (a step whose question waits for your
  answer is current); `to-come`; `failed`, where an ended run stopped short (rejected, abandoned, stopped, boxed), or
  an advisory step whose latest attempt failed and which the run carried on past; `skipped`, what an ended run never
  reached, a step it never ran, or a dialogue's `answers` when no question was asked.
- `tries`: how many times the step ran; 0 for a wait. A done stage with more than one was sent back and done again.

A dialogue goes round: in its second round its speakers before the current one are done and the rest, your answers
among them, are to come again. A run whose codebase can no longer be read at its starting commit, or that took a step
its workflow no longer has (it ran before the workflow changed), has `"stages": []`.

`factory costs --json` gives every run with at least one priced step, newest first, in one read (FR-189): its `id`,
`target`, `kind`, `state`, `outcome`, `created_at` and `ended_at`; `phases`, the sum of its steps' cost estimates by
stage group (`planning` is `design`, `building` is `tests_and_build`, `reviewing` and any step no group places are
`review_and_docs`); `total`; `change_size`, its newest change size (`code`, `tests`, `docs` and `other`, each
`{"added", "removed", "files"}`) or null; and `operator_answers`, how many of its questions you answered. Without
`--json` it prints one line per run. Medians and trends are left to the reader.

### When it has finished

```bash
cd ../my-app
git log --oneline factory/7-add-a-page-that-says   # what the run did
git merge factory/7-add-a-page-that-says           # take it, if you want it
```

### Spec kit, if the codebase uses it

Create a codebase with `factory init-target --spec-kit ../my-app` and spec kit is set up in
it. A run on that codebase follows spec kit's own stages, each carried out by a persona
following that stage's instructions from the codebase itself:

| Stage | Persona | What it produces |
|-------|---------|------------------|
| `specify`, `clarify` | analyst | `spec.md` |
| `plan`, `tasks` | planner | `plan.md` and its companions, `tasks.md` |
| `analyze` (with spec kit's checklist) | reviewer | A check that spec, plan and tasks agree; changes nothing |
| *wait* | you | **The one approval: specification, plan and tasks, with analyze's findings as notes** |
| `write_tests`, `build` | test writer, code writer | Following spec kit's implement stage, tests first |
| `architecture_review`, `document` | architect, documenter | As in the plain cycle |
| `converge` | reviewer | Is what was built what you approved? A doc under `docs_paths` the change made untrue goes to `mend_docs` **once**, then `converge` again; found again, the run is **rejected** (FR-197). A doc outside `docs_paths` is named for the orchestrator to fix at merge (FR-200) |
| `retro` | facilitator | The sprint's retro, about the factory: advice, never a gate |

The documents are on the run's branch under `specs/<branch name>/`, for example
`specs/20261119-145203-add-a-greeting/`: named from when the run was requested, not counted, so
two people specifying at once never make the same folder. `factory plan` gives a
summary of whatever is waiting for you and names the files. Sending the work back returns
the run to the planner, who may change the specification too.

**After approval the run is a sprint.** Nothing returns to planning. After the build, the
reviewer sorts each difference between what was built and what you approved:

- *Unbuilt work* goes back to the build once. Found again, it is left for the sprint review.
- *An implementation detail*, *a proposed change to the requirement* and *a broken ideal* are
  recorded. None of them stops the run.

The run's record ends with a **sprint review**: every deviation the reviewer found and the
architect's warnings and suggestions. You decide at merge which become the next request.

**And with a retro.** The record also holds the run's **time and cost**, measured by the
factory's own code: each step's minutes, cost and outcome, the totals, and the time spent
waiting for you. Every agent may add `friction` to its reply: what made its step harder. Then
a facilitator writes `docs/retros/<run>.md`, an atomic note with front matter for an
Obsidian vault: what worked, what did not, the refinement, the opportunities and the threats,
for the factory and not the product, quoting your comments in your own words. It is advice, like
the architect's, and never stops a run. Its inputs are `run_facts`, `measured` (among them what the
tests after the build said), `friction`, `operator_feedback` (the operator's own words only, never the
orchestrator's answers), `asked` (every question the planning dialogue asked, with who answered, by
which it grades the refinement done before the run: questions it could have settled, and whether the
request's list of what the change depends on was complete), `findings` and `run_name`.

**Whose rules win.** Where they disagree, the order is: the codebase's own constitution
(`.specify/memory/constitution.md` in it) first, then your ideals, then spec kit's generic
instructions. Agents are given all three and told that order. A codebase whose constitution
is still spec kit's blank template is treated as having none, so your ideals are the rules.

No agent runs anything to do this. Spec kit's scripts are run by the factory's own code,
and each persona is handed its stage's instructions and what the scripts set up. A codebase
without spec kit runs the plain cycle, exactly as before.

### The sprint cycle

A codebase whose specification already exists, in documents of its own, can choose a lighter
cycle in its committed `.factory.toml`, even where spec kit is set up:

```toml
cycle = "sprint"
```

A sprint is: a planning dialogue with you (below), in which the plan check reads each round's
plan for contradictions, missed rulings, wrong claims and untested refusals and the planner takes
or declines, with its reason, each point it raised; your agreement, then your one
approval, then the build, the tests, the architect, the documenter, `converge` (the
final review: unbuilt work goes back to the build once, everything else is recorded), `retro`
and `finish`. No spec kit stage runs. A tidy on a sprint codebase is planned in the dialogue too. The planner and
the plan check are told where each later
step may write, so a plan gives no step a file it may not touch; the diff the architect and the
final review are given leaves out the run's own record, which repeats the plan they already
have; and the retro is given the constitution and the ideals, so it can say which rule a run
missed. The record ends with the sprint review, what the new
tests said before the build and the tests after it, the time and cost, and the retro. `cycle = "auto"`, the default, picks spec kit where
it is set up and the plain cycle elsewhere.

### Planning is a dialogue

On a sprint codebase a request is an ask, the start of the work on a plan with you, never a directive. You know the
outcome you want; the agents have every artifact and can make sense of them. So the factory carries the work of
understanding the artifacts, and a short back-and-forth aligns you and the agents before anything is built
(specification 005).

**Rounds.** In each round four agents speak, one after another, each with its own batch: the analyst (who reads the
ask against the artifacts first and opens the first round with only what they do not settle, without leading with
a reading of the ask), the planner, the architect and the plan check (who both read the planner's plan of that
round). A batch holds questions for you, one short item each with lettered choices where it can, requests for a
measurement, and, from the architect and the plan check, points for the planner: **blocking** (it would make the
build fail or get stuck, or it contradicts a ruling, an answer or the ask) or **notes** (everything else, which the
planner takes or declines with a reason, and which never hold the dialogue open). In a dialogue the plan check is a
colleague at the planning table, not the assayer; it is exacting again in the final review. Each agent is told that
a mechanism in the ask is one candidate way, to ask you only what you alone can answer, and to settle what the
artifacts settle by reading them.

**What the agents read.** A run's checkout is frozen at the commit it started from; rulings committed to main
during a dialogue would be invisible in it. So before each speaker's turn the factory copies the codebase's
standing documents (`requirements/`, its constitution and `IDEALS.md`) as they are on its head now into
`.factory-main/` in the checkout, read-only and ignored by git (the folder's own `.gitignore` is `*`), and names the
commit and the files in the prompt (`standing`). What decides how the run is judged (`.factory.toml`, the workflow,
the checks) is still read from the starting commit.

**Rulings are applied, not asked** (FR-154 to FR-157). A point the operator's rulings in the standing documents
already settle is never put to you as a question, not even "apply it here too?" or "this run or the backlog?": the
speaker applies the ruling whole, to every case it covers, and cites it (who made it, when, where it is recorded). A
plan that applies a ruling only in part, or leaves part of what it requires for later, is a blocking point for the
plan check and the architect, not a note and not a question. A question asked anyway comes with why no ruling
settles it: every speaker's reply gives `rulings_checked`, one item per question, a reply without one for each is
sent back, and the batch shows each item on the line before its question, as `# Checked against the rulings: …`.
Where the standing documents hold a file named `rulings.md`, an index of the operator's rulings, the speakers are
told to read it first; it is named first in their `standing` input.

**A note** (`factory note [run] "<text>"`, with `--by` to say who it is from) adds a ruling or a fact to a run while
it plans. Every speaker is given every note, with who added it and when, from its next round on; notes head the
transcript, and so the run's record. Refused on a run that has ended, or one not planning in a dialogue.

- Anyone asked something: the run waits for your answers, every agent's questions in one batch, each kept as its
  own. Where more than one agent asked, `merge_questions` (the facilitator, on the middle model) first merges
  questions from different agents that ask for the same decision, so you answer each once and the answer is
  recorded for each agent that asked; the transcript says what was merged into what. It judges what is decided,
  not how it is put: the same choice with its options in another order, under other letters or with one option more
  is one question; two on one subject where answering one leaves the other open stay apart. If the merge fails, or proposes one that
  does not hold, the batches come to you as they were asked. `factory questions` shows them; `factory answer` opens
  them in `$EDITOR`, each with `answer:` under it, and saving sends them all; `factory answer --file` takes the same text from a file or standard input.
  **Who answered** is recorded: `answer:` is the operator's (or whoever `--by` names), and `answer (orchestrator):` in
  its place marks one the orchestrator gave, a measurement above all; a merged question takes the answerer of the one
  it was merged into. The record, the plan check and the final review name who answered each; the retro's
  `operator_feedback` takes only the operator's. A batch with an
  answer missing is refused, naming it, and what you wrote is kept for next time. The next round is given every
  question and answer so far.
- Only blocking points for the planner: the agents go round again at once, without you. After two rounds in a row
  (or the run's attempt limit, if lower), the blocking points are put to you as a question.
- Nothing blocking and nothing asked: the planner has proposed **aligned**, with the whole plan and its estimate.
  Only the agents propose it, and only when no one else raised anything blocking that round; notes raised beside it
  are shown to you with the plan, under "Notes raised on this plan, not taken into it", each by its number ("Note 2,
  the plan check: ..."). You `factory agree`, or reply with `factory revise "..."`, which begins another round.
  To take a note into the plan without another round, agree with `factory agree --take <number>`, once per note. The
  agreed plan is a new version that holds the taken notes in its own section, "Notes taken into the plan, when it was
  agreed", directly after the plan's text, where the test writer and the builder read them as part of the plan. The
  version you read is shown as agreed with notes taken into the next version, and is never sent back. Refused, with
  nothing recorded, where the number names no note.

**A change that says it alters no behaviour.** On a sprint codebase, a request sent as a change (the default kind)
starts from a test that fails first. Where the analyst reads the ask as changing no behaviour (a rename, a move, a
tidy), the factory asks you once in the run, before any plan, which it should be: `a` a tidy of the code, with the
tests held still; `b` a tidy of the tests, with the code held still; or `c` a change after all. Answer it in the batch that `factory questions` shows
(`factory answer`, or `factory answer --file`), or with `factory answer a` (or `b`, or `c`) where it is the only
question waiting. A tidy ends the run as rejected, its reason giving the command to send the
request again as that kind, `factory request --kind tidy-code --target … "…"` or `--kind tidy-tests`, and nothing is
built. `c` carries on as planning did. The question is asked on the sprint cycle only: a change on an auto-cycle
codebase, plain or spec kit, has no dialogue and is not asked.

**Agreement is not approval.** An agreed plan waits as a run awaiting approval, approved whenever you choose; one run
at a time, as always. If the codebase's head has moved since the dialogue read it, `factory approve` starts the run's
checkout again from the head, and `recheck_plan` reads the plan against the codebase as it is now: still holding, the
build starts; gone stale, the plan is marked stale and the dialogue takes it up again.

**The estimate** is the planner's own judgement of the work and the money, shown beside the factory's own records:
the last five runs of the same kind on the same codebase that ended accepted, with their minutes and cost.

**A budget** keeps it short: `dialogue_budget_dollars` ($10.00 by default; 0 for none). A round that ends at or over
it, counted since you last said to spend more, adds the factory's own question to the batch: spend more, yes or no?
What the dialogue has cost is one sum, by allowance (from the start, then from each yes), and the run's record
shows it beside its time-and-cost table: the figure each question quoted, and the total of the speakers' rows.
No pauses the dialogue: the run waits, nothing lost. `factory status` says "paused at its budget", `factory questions`
shows every round so far and the planner's latest draft, and the run's record on its branch holds them. From there,
`factory answer yes` goes on to the next round with a fresh allowance, `factory agree` agrees to the latest draft, or
`factory abandon`.

**How much dialogue** a change needs is the agents' call, and the planner says it in every reply: a tidy whose aim
is stated may be aligned in its first round, with nothing asked. The whole dialogue, every round, question, answer,
measurement, point and plan proposed, is in the run's record under "The dialogue". `factory status`, `watch` and
`plan` say what the run is waiting for (answers, from which agents; agreement; approval), and `factory plan` never
shows a plan you replied to, or one found stale, as the current one.

### Tidying: a change that must not alter behaviour

The normal cycle insists on tests that fail first, which is right for a change and wrong
for a tidy-up: trimming tests or reshaping code should make nothing fail. For that:

```bash
factory request "Cut the duplicate tests." --target ../my-app --kind tidy-tests
factory request "Give the greeting text one home." --target ../my-app --kind tidy-code
```

A tidy run goes: plan, your approval, the existing tests (which must pass), the tidy step
(`tidy_tests` or `tidy_code`),
the tests again (which must still pass), the architect (docs only; it closes the backlog entries the tidy
answers, FR-144), review. One side is held still: tidying the tests
may not touch the code, and tidying the code may not touch the tests. The architect's
backlog is the natural source of tidy requests.

### Spikes: a question answered by a throwaway probe

A question whose answer is not known ("what would a third root cost?", "which of two shapes is
smaller?") is answered by a spike: a run whose product is an answer, not a change.

```bash
factory request "What is the simplest root for a person that spans tenants?" --target ../my-app --kind spike
```

A spike goes: `spike_plan` (the question, the guess, the simplest probe that would answer it, and
what result means yes, no or cannot tell), `probe` (builds it), `run_probe` (the factory runs it),
`write_findings`, `spike_retro` and `finish`. It does not wait for your approval: when Claude Code drives the factory,
the orchestrator shows you the question before it starts the spike. None of the change cycle's gates apply: no test that fails
first, no test budget, no line length, no architect, no documenter. Its plan, probe and findings are
carried out by its own persona, Juno Halloran, Prospector (`personas/spike.md`): the ugliest thing
that answers the question, and what surprised her.

- **The probe** may change anything in the run's checkout except what decides how a run is judged
  (`.factory.toml`, `.gitignore`, the ideals, the constitution). Its reply names its file, and it is
  committed at once, so the probe is on the branch whatever happens next.
- **The factory runs it**, contained exactly as it runs the tests (setup first, the codebase's tools,
  the network only where its tests have it), with the codebase's `probe_command`, `{path}` replaced by
  the probe's file. What it printed and how it exited go to the findings. Exiting non-zero is not a
  failure: a probe may measure a refusal. It **cannot run** when its file is not in the checkout, the
  setup fails, it does not finish in time, or it exits with a code in `probe_cannot_run_exit_codes`
  (`no_tests_exit_code` alone when that is empty; for pytest, `[2, 5]` adds a collection error); then
  the probe is mended once, and a second time ends the spike inconclusive. For pytest, a probe is a
  test file that reuses the codebase's fixtures.
- **The findings** are one note, `docs/spikes/<run name>.md` on the spike's branch: what was asked,
  each thing tried with the probe's own lines and what it printed, what surprised, what it would take
  to build properly, and what it did not find out. The factory's code checks every quote: each code
  block must be whole lines of a file on the branch the findings step did not write, and each block
  fenced as `text` must be what the probe printed. A note that is missing, or quotes what is not there,
  goes back once; a second time ends the spike inconclusive.
- **The retro** is one paragraph, `docs/retros/<run name>.md`, on the light grade, as advice: was the
  question answered for what it cost.
- **A budget** boxes it: `spike_budget_dollars` ($5.00 by default; 0 for none). Before each agent step
  the factory adds up what the run has cost, and at or over the budget the spike ends inconclusive,
  saying what it had done.

A spike ends **answered** or **inconclusive**, with the reason its findings give (abandoned at a
question, it is inconclusive; it is never accepted or rejected). Its commits are `Probe: …`,
`Findings: …`, `Retro: …` and `Answered: …` or `Inconclusive: …` for its record, which says plainly
that nothing it built is in the codebase. **The branch is kept and never merged, and the factory
copies the findings nowhere.** At the review you and the orchestrator decide what comes next; the note
is copied to the main line then, with your decision added to it in your words. A later request may
name the note in its reading list, as it names any record.

```toml
probe_command = ".venv/bin/python -m pytest -q -s -p no:cacheprovider {path}"   # "" (the default): no spikes
probe_cannot_run_exit_codes = [2, 5]   # pytest: a collection error, no tests; [] (the default): no_tests_exit_code
spike_budget_dollars = 5.0
```

A spike on a codebase with no `probe_command`, or one without `{path}`, or whose `docs_paths` do not
hold `docs/spikes/`, is refused when it is requested, naming the setting.

### Tests run contained

Every time the factory runs a codebase's tests, they run inside bubblewrap and can reach
nothing of yours beyond their own checkout. A codebase whose tests genuinely need the
network says so in its committed `.factory.toml`:

```toml
test_network = true     # off unless this line is here
```

`factory show --step <id>` on a test step shows `contained`, and whether the network was
allowed. `factory doctor` reports whether containment works on the machine. Tests that use
git fail contained.

### A codebase that needs things installed

The factory knows nothing about any language's packages. A codebase says what it needs, in
its committed `.factory.toml`, and the factory lets exactly that in:

```toml
tools = ["uv"]                      # programs on your PATH its commands may use, by name
setup_command = "uv sync"           # run before every test step: installs what it needs
test_command = ".venv/bin/python -m pytest -q -p no:cacheprovider"
```

- **`tools`** are let into containment read-only, each as that one program and nothing
  beside it. A tool is given by name, never by path, so the setting cannot be used to expose
  a folder of yours. A tool that is a launcher for something elsewhere in your home (a
  version manager's shim) will not work; name the real program.
- **`setup_command`** runs before the tests, every time the factory runs them. It is
  contained like the tests, with two differences: it has the network, because downloading is
  its job, and it can write to the codebase's own home.
- **`readable`** names other codebases its commands may read and never change, for one
  codebase built on another (an app on its framework, as an editable path dependency):
  `readable = ["../erp-library"]`, a path from this codebase's folder or a whole one. Each must
  be a folder with its own git repository, and is let in read-only at its own path, so a path
  dependency written as a whole path works inside. Its build must not write into its own
  tree (setuptools' `egg-info` does; hatchling does not) (FR-163).
- **`readable_docs`** names another codebase's developer docs, never its source, for the
  agents that plan and build: `readable_docs = ["../erp-library:docs", "../erp-library:README.md"]`,
  each `<codebase path>:<file or folder>`. Before each agent step the factory copies them, as
  committed at that codebase's head, read-only into `.factory-built-on/<its name>/` in the
  checkout (kept out of git), and tells the agent to learn the other codebase from them alone
  (the `what_it_uses` input, which also carries its own dependency docs, below). What the docs
  do not say, the agent asks as a measurement, so every such question is a gap in the docs
  (FR-164).
- **`reference_docs`** names the codebase's own files or folders documenting its
  dependencies: `reference_docs = ["docs/reference"]`. Each must be committed, and inside the
  codebase. The agents that plan and build are told to learn a library from these first (FR-179).
- **`installed_path`** says where the setup command installs its dependencies, from the
  codebase's root: `installed_path = ".venv/lib"` for a Python codebase. Where the reference
  docs do not cover a library, the agents read its installed source and docstrings there, and
  never change them; a codebase named in `readable_docs` is still learned from its docs alone.
  Agents are told, too, whether anything is installed there yet. A codebase that names neither
  setting is told so (FR-179).
- **The codebase's own home** is a folder the factory keeps for that codebase, under
  `codebases/` in the factory's home. Inside containment it stands in for your home
  directory, so an installer's cache lands there whatever the language, and the second
  setup is quick. The tests can read it and cannot change it. Nothing of yours is in it.

A Rust codebase would differ only in its setup lines. What the setup command writes into
the checkout (a lock file) is committed with the step that ran it. If setup fails, the step
fails with what it last said, and the tests are not run. `factory show --step <id>` shows
that setup ran and had the network.

The setup command also runs once before a run's planning dialogue, contained the same way, so
the planners can read what is already installed. What it writes into the checkout (a lock file)
is committed on its own, before the first speaker. Its outcome is recorded as a `set_up` event;
a failure, or containment being unavailable, does not stop the dialogue. A library the run
itself adds is installed only at the build's first test run: before then the planners ask, as
a measurement, for its reference doc to be written and committed on main before approval, and
the plan names it. The test writer and the builder read that doc, and the installed source
after the first test run (FR-179).

A codebase with a generator (FR-170, FR-171) names it beside its setup:

- **`generate_command`**: run, contained, after an agent step that changed a generate input;
  `""` for none.
- **`generate_inputs`**: the files or folders whose change calls for the generator.
- **`generate_outputs`**: the only files or folders its generator may change; a step may
  still edit them after it.

### Which model each step uses

Every agent step is given a model on purpose; none is left to the agent program's own
default. A step's entry names a grade, weakest first:

- **light** (Haiku), for the steps that summarise or answer from what is written: the
  documenter, the retro, the lead answering a question, and the merge of a dialogue's questions.
- **middle** (Sonnet), which no step starts on yet; a light step's second attempt runs on it.
- **standard** (Opus), for everything else, the architect's review and the final review
  included.
- **strongest** (Fable), which no step starts on: it is the operator's to choose.

**A retry climbs, when the work was wanting.** An attempt whose work was found wanting (a
check failed on it, its reply was the wrong shape, it changed what it may not, or a later step
sent it back) makes the next attempt run one grade higher, up to standard: a light step runs
again on middle, then on standard. A step a route sends new work starts again at its first grade and effort, since its
attempts are counted afresh (FR-109, amended 2026-12-25); in a run built one scenario at a time, a scenario's steps do
the same from that scenario's start (FR-205). An attempt that ended in a question or a timeout does not
climb: a stronger model would not have helped. A step never climbs to the strongest by itself. The run record's time-and-cost table says which model
each attempt ran on, so a cheaper grade can be judged by its first-attempt passes and its cost.

Which model each grade is, is written in one place, `MODELS` in `agent.py`. To give a step
another grade, set `model=` in its entry in `workflows.py`.

### Tests that cannot be read are not failing tests

Before the new tests are run to see them fail, the factory runs the codebase's
`tests_readable_command` (by default `python -m compileall -q tests`), contained. A test file
with a syntax error fails every time whatever is built, and the builder may not touch tests,
so without this check it would use up its attempts on tests that can never run. When the
command fails, the work goes back to the test writer with what it said. Set it to `""` to
switch it off, or to your own language's equivalent.

### Red runs the run's own tests, if the codebase says how

Baseline, red and the test step after the build each ran the whole suite: on the ERP library about five and a half minutes
each. Red's job is only to show that the run's new tests fail before the build, so a codebase may say how to run some
of its tests:

```toml
red_command = ".venv/bin/python -m pytest -q -p no:cacheprovider --junitxml=test-report.xml {paths}"
test_report = "test-report.xml"     # needed: red is settled by a test the report names, as failing or as a new test that held
```

Red then first runs that command, contained as the tests are, with `{paths}` (a word of its own) replaced by the files
under the test paths that the run added or changed and has not deleted: an edited file runs whole, its old cases beside
the new. A test among them failing, as the test report names, settles red. So does the run's tests holding with a new
test among them: red passes when each new test is named in the test writer's `already_true` as a guard on existing
behaviour, and sends back, naming each one, those that are not. Anything else is settled by the whole suite, as before:
the runner collecting nothing, or exiting failing with no failing test named (pytest given a fixture's JSON exits 4
having run nothing), or a run with no new test among them that held. A `red_command` without `{paths}` or without a
`test_report` is refused. Baseline always runs the whole suite. So does the test step after the build, except in a
run built one scenario at a time: there each scenario's test step but the last runs the run's own test files, as red
does (FR-205), and the last runs the whole suite, with coverage and FR-192. So a helper a run changes that breaks an
older test is caught by that last whole-suite test, not by red. Without the setting, red runs the whole suite too, and
so does every test step.

A test runner given a file by name may run it whatever it is called, so a helper the run wrote beside its tests (a
script a test starts, which fails on its own) can stop the run before any test has run. Red then sees a failure that is
no test of the run's, and every break proves nothing (run 246, 2026-12-17). Name the files that hold tests, by their
own names, and only those go to `{paths}` (FR-187):

```toml
test_files = ["test_*.py", "*_test.py"]     # pytest's own default; () (the default) sends every file
```

### Keeping tests proportionate

Left alone, a test writer told to cover edge cases will keep finding more. Two things hold
it back. Its persona tells it to test each behaviour once, at the level where it lives. And
each codebase sets a budget, `test_budget_lines` in `.factory.toml` (300 by default; 0 for
no limit). The factory measures the lines a run's new tests add and, where they are over, reports it as a
smell in the run's record (below). Nothing is sent back for it. The test writer is told the budget up front, in its
prompt's `limits`, as a limit to write within.

### A longest line, if the codebase wants one

```toml
line_length = 120       # the longest line a step may add to code or tests; 0, the default, is no limit
```

Where it is set, the factory measures the lines each writing step added (the test writer, the
builder, a mended test, either tidy) and the code a plan gives, counting indentation, and reports
each line that is over, as `file:line (length)`. Lines already there are not measured, and lines under the
documentation paths (`docs_paths`) are not: prose and tables run long. Each of those writers is told the limit before
it writes, in its prompt's `limits` (with the test budget and the cognitive complexity limit, and that none of them
ever sends work back), so it writes within it from the start.

### Smells: measured and reported, never a reason to stop

The longest line, the test budget, coverage and readability are **smells**. A step entry names them under `smells=`,
beside its `checks=`: they are measured after the step's own checks pass, and what they find is
kept with the step and listed under "Smells" in the run's record, for the operator to tidy at
merge or in a later tidy. A smell never sends work back, never ends a run, and the final review
is told it is no reason to reject. On the ERP library the line check had sent work back seven times and
once ended a run as needs-me for one line; the budget had never fired.

### Readability: functions hard to follow, flagged for the architect

A codebase may name a command that scores how hard each of its functions is to follow, and the
factory reports the functions a step added or changed that score over a limit. The measure is
**cognitive complexity** (SonarSource's: nesting and breaks in the flow cost more than length);
for Python, [complexipy](https://github.com/rohaquinlop/complexipy) computes it and writes JSON:

```toml
readability_command = ".venv/bin/complexipy src --isolated -q --output-format json --output readability.json"
readability_report = "readability.json"     # each function: path, function_name, complexity, line_start, line_end
readability_limit = 15                      # a smell over this; 15 is where SonarSource starts
```

After the builder and the code tidy, the factory runs the command contained, as it runs the tests
(it may use the codebase's `tools`, never the network), reads the report and removes it. Only a
function holding a line the step added is reported, as `file:function (score)`, so old code does
not shout every run. It is a smell: listed under "Smells" in the run's record and in what the
documenter and the retro are told was measured; it never sends work back. Any language's tool
will do whose output is put in that JSON shape; with no command, nothing is measured.

The score is a flag, not a verdict, and **a low score does not mean readable**: a dense one-liner
scores low and can read badly, and a flat dispatch can score high and read fine. So the architect
is given the flagged functions and judges them; one it finds hard to follow becomes a backlog
entry, a tidy-code run's natural source.

The factory measures its own code the same way. `tests/test_own_code.py` scores `factory/` with
complexipy (in the dev group) and reports, as a warning in pytest's summary, its non-blank lines
and its functions over 15. It never fails for them: a line limit raised four times in two days
stopped nothing, and the operator's first ideal is code a newcomer can follow, not less of it.


### Shapes: code that fits none of the codebase's accepted shapes

A codebase may keep a catalog of the shapes its code takes (functions: a pure transform, a query, a
command, a guard; classes: a value, a service; and its layers, each importing only downward) and a
command that checks its code against it. The factory knows no shapes: it runs the command after each
step that writes code, contained as the tests are, and reports the findings that touch a line the
step added, as a smell for the architect to judge, never a reason to stop (FR-174):

```toml
shape_command = ".venv/bin/python scripts/shapes.py shapes.json"
shape_report = "shapes.json"     # a JSON list: path, name, line_start, line_end, note
```

The catalog is the operator's: a new shape the architect finds is a suggestion to name it, or to
refuse it, never a silent drift.
### A project's own settings for its steps

A codebase may tune the steps it already has, in its `.factory.toml`, without changing the
factory. Each `[steps.<name>]` table may set only `model` (a grade), `effort` (how hard an
agent step thinks: `low`, `medium`, `high`, `xhigh` or `max`, passed to the agent program as
`--effort`; with none set, `medium`), `timeout` (seconds), `smells` (added to
the step's own, never removed) and `rework_at_most` (the cap on a step's capped rework routes; on converge's
unbuilt-work route, how many times converge sends work back; not the untrue-doc route, whose once is the
operator's ruling);
`climbs_to` sets how high a retried step's model climbs, and `effort_climbs_to` (default `high`)
how high its effort climbs: a retry thinks one effort harder, as it runs one grade stronger. Raising a step's effort is the cheaper way to
ask it to think harder than moving it to a bigger model. Nothing that decides
what passing means can be set: not a step's checks, persona, prompt, inputs, where it may
write or where it leads. A setting that is not allowed is refused, naming it, when the
request is made, before anything is paid for.

```bash
factory workflow --target <codebase>      # the steps a run would go through, with its overrides
```

### Coverage: measured before and after, a smell when it falls

A codebase that names `coverage_report` in its `.factory.toml` (the coverage.py JSON its test
command writes) has its coverage kept each time its tests run. The run's record and its last
commit say what it was before the run and after it, and the test step reports a smell when it
ends below `coverage_floor` or fell by more than `coverage_drop` points, naming the files that
fell most. No model is involved: the test command measures, the factory compares.

### Which tests failed: read from the test report

A codebase whose test command writes a JUnit XML report (pytest: `--junitxml=<path>`; nearly every
test runner can) names it as `test_report` in its `.factory.toml`. Each time the tests run, the
factory removes the old report, then reads the new one with the standard library: the tests it names
as failing or in error, each with its message. A step a check failed says in the record's step list
which tests failed (the first five), the builder's next attempt is told every one with its message, and
the documenter and the retro are told what the tests after the build said. Without a report, the record
gives the check's message, shortened, as before.

```toml
test_command = ".venv/bin/python -m pytest -q -p no:cacheprovider --junitxml=test-report.xml"
test_report = "test-report.xml"     # and add it to .gitignore
```

### The operator's scenarios: run, and passing

The scenarios in a codebase's hand-built feature files are the operator's, and a run is done only when each one
passes (FR-192). The factory reads which ran from the Cucumber JSON report the codebase's Gherkin runner writes
(pytest-bdd: `--cucumberjson=<path>`; cucumber-js, cucumber-jvm, godog and behave write it too), never from test
names. Red sends the tests back while a scenario has no test that runs it; the test step after the build sends the
build back until every one passed, each step of it. In a run built one scenario at a time (FR-205), the scenarios are
built in feature-file order, path and then position within the file: red excuses those still to come and refuses one
bound before its turn, and a build that breaks an earlier scenario is sent back naming it. A scenario tagged `@wip`, or in a feature tagged `@wip`, is
written ahead of its run and is left out until that run takes the tag off. A tidy is held only to the scenarios that ran before it (`scenarios_pass_since_baseline`); a tidy that breaks one is sent back by `tests_pass`, naming it, and its record names those it left for the run that builds them (FR-207). A codebase that names no
`scenario_report` is not checked, and its record says so. Each feature is also signed off by you before a run builds on
it, and a run is refused while one is not (see "A run, start to finish").

```toml
test_command = ".venv/bin/python -m pytest -q -p no:cacheprovider --junitxml=test-report.xml --cucumberjson=scenarios.json"
red_command = ".venv/bin/python -m pytest -q -p no:cacheprovider --junitxml=test-report.xml --cucumberjson=scenarios.json {paths}"
scenario_report = "scenarios.json"     # and add it to .gitignore
```

A failed setup's whole output, standard error included, is in `.factory-logs/setup.log` in the checkout,
which the agents read as they read the test report (FR-181).

### Scenario glue speaks through a step vocabulary and drivers

A codebase may keep a step vocabulary (its shared scenario steps) and drivers (its code that reaches the system for
its scenarios), so that its scenarios, the steps they are written in, and the code that talks to the system are
separate layers (FR-206). It names them in its `.factory.toml`, with `step_vocabulary` and `drivers`, and chooses
how strictly its glue is held to them with `glue_check`:

```toml
step_vocabulary = ["tests/steps/"]     # committed files or folders under test_paths
drivers = ["tests/drivers/"]           # likewise
glue_check = "warn"                    # "warn" (the default) or "refuse"
```

Each entry must be committed and under `test_paths`, so the test writer can add to it, and never a whole test path
(`tests/` would make every test file vocabulary). The settings are refused when read where one is not, or where
`glue_check` is neither `warn` nor `refuse`.

Scenario glue is a Python test file the run touched, outside the vocabulary and drivers, that defines steps or binds
scenarios (`@given`, `@when`, `@then`, `@step`, `@scenario`, or a call to `scenarios(...)`). Unit tests are not glue,
and may import the code under test. The codebase's own code is any module found in the checkout, from its root, its
`src/`, or a test path, other than the vocabulary and drivers; installed libraries and the standard library are not.
Another test module counts as own code, and so do fixtures imported from `conftest.py`: a codebase moving to refuse
names its shared fixtures' file as a driver. Only imports a run added are judged, by module name, so an old import
that only moved is not.

On `write_tests`, `mend_tests`, `strengthen_tests` and `tidy_tests`, glue that imports own code past the vocabulary
and drivers fails the check `glue_through_drivers` and is sent back to the same step, where `glue_check` is
`refuse`; where it is `warn`, the smell `glue_past_drivers` records it and the run goes on. Each of those steps is
given the `glue_layers` input: the vocabulary's step sentences and the drivers' functions and classes, to reuse before
writing new ones. A codebase that names neither is not checked.

Every codebase starts at `warn`. Move its existing glue over in tests-tidy runs, then switch it to `refuse` by
editing its `.factory.toml`.

### When an agent has a question

An agent that cannot go on without an answer may ask one question instead of finishing. It
does not come straight to you:

1. The question goes to the **lead**, a persona that answers from what is written: the
   request, the plan and other documents, the codebase's constitution, your ideals. If
   those settle it, the step that asked runs again with the answer and you are not involved.
2. If the lead cannot answer, the run waits and you are notified with the question.

```bash
factory status                      # shows "a question for you", or "a measurement is asked for"
factory show                        # the question, and who asked it
factory answer "Use spaces."        # the step that asked runs again with your answer
```

**Asking for a measurement.** No agent can run anything, so an agent whose work rests on how a
running system behaves (what a statement returns, which version is installed) may ask for that
to be measured, in place of guessing: its reply is `{"measure": "..."}`. The lead reads
documents and cannot measure, so it is not asked. The run waits, the notification says "a
measurement is asked for", and `factory answer` gives the result to the step, which runs again.
When Claude Code drives the factory (`/factory`), it does the measuring, on a scratch system,
and tells you afterwards; the playbook says how.

**The work before the question is kept.** A step that wrote files and then asked is run again
with its work still in the checkout, and what it wrote counts as its own: the next attempt may
keep it as it is. The same holds after a check sends a step back. Only a step the run comes to
from another one, or after its head has moved (a resume, your commit), counts afresh. The
planner amending, the builder and the test writer mending are all told to ask for a measurement
when they find the database behaving against the plan, not to leave it in a comment.

What was asked and answered travels with the run (in a dialogue, every round's too). The plan check and the final
review are given
every answered question, with who asked and who answered, and are told that where the request
and an answer disagree, the answer stands: the request was written first.

A run cannot be approved past a question that is still waiting. Every question, who asked
it, the answer and who answered (the lead, the operator, or the orchestrator, with
`factory answer --by orchestrator`) are kept with the run and shown by `factory show`. An agent
that keeps asking uses up its attempts like any other step.

### The architect and the backlog

After the tests pass, the architect reviews the change for how well it will bear being
maintained: repeated code, blurred boundaries, the wrong tool for the job. It is written to
think like a Lisp programmer — someone who knows every paradigm as a tool with strengths and
weaknesses. It does not change code and it cannot fail the run. What it finds is added, one
line each, to `docs/backlog.md` in the target codebase, and recorded on the run
(`factory show --step <id>` for the `architecture_review` step).

The backlog holds what is still to do. An entry a change has answered is moved by the architect
to `docs/backlog-done.md`, with the run that answered it, so the backlog stays short enough to
read. The architect is the backlog's one owner: a plan names the entries its run answers, by their
quoted text, and the architect closes them; the documenter may not change either file, and a change
to one is undone. A codebase that keeps them elsewhere says so with `backlog_file` and
`backlog_done_file` in its `.factory.toml`.

The backlog is yours to work through. Any entry can be handed back to the factory as a
request of its own.

### Your ideals

`factory ideals` shows where the ideals file is and what it says. It is free text in your
own words, for example:

> Well-defined layers with explicit interfaces between them, so the system can absorb
> change over time.

Every plan must say how it follows them. Every review checks the result against each one;
a result that breaks an ideal cannot be accepted. Editing the file takes effect on the next
run and needs no other change.

That file is yours alone. A codebase more than one person works on can state its ideals
itself, in a committed `IDEALS.md` at its root. Where it does, every run on it is held to
those instead, whoever makes the request, read from the commit the run starts at; no step
may change the file.

### A codebase's own generator

A codebase whose files are written by a generator (migrations from a declaration, code from a schema) names it
in its `.factory.toml`, so no agent writes generated files by hand and nobody is asked to run it and paste
the result back (FR-170, FR-171):

```toml
generate_command = "sh scripts/generate.sh"      # split into words, no shell of its own: several commands go in a committed script
generate_inputs = ["estate/declaration.yaml"]    # a step that changes one of these calls for the generator
generate_outputs = ["estate/migrations/"]        # the only places the generator may change
```

After an agent step whose own change touched an input, the factory runs the generator in the run's
checkout, contained as the tests are (no network, its home read-only), before the step's checks; what it
writes is committed with the step's work. Anything it changes outside `generate_outputs`, or any hand-built
or protected file, fails the step and is undone. A generator that exits non-zero fails the step, and the
next attempt is shown what it printed. A step may still edit a generated file by hand afterwards, where the
codebase allows it. Every writing step is told this. A `generate_command` without inputs or outputs is
refused when the settings are read.

### The factory maintains itself

Changes to the factory go through the factory, like any codebase's (spec 007). tomfactory has its own
`.factory.toml`: its fake-agent suite gates its runs, on the sprint cycle. Its gates and guards stay
hand-built: a codebase names them in `hand_built`, and no step of any run may change them (FR-166).

A **known-good copy** of the factory judges every factory change once it is merged:

```bash
factory known-good install                   # once: a separate clone, at this checkout's commit, in ~/.tomfactory/known-good
# merge a factory run as usual, then, with the known-good copy:
~/.tomfactory/known-good/.venv/bin/python -P -m factory canary <the factory's checkout>
```

`-P` matters: without it, Python run from inside the checkout imports the checkout's own `factory`, and the
canary refuses, since the factory being judged would be judging itself.

The canary drives the merged factory through one tiny run, in a fresh home and on a scratch codebase,
with the scripted agent: a request, its dialogue agreed and approved, tests first, the build, the tests,
the review, accepted. If it passes, the known-good copy moves to the merge. If it fails, it adds a
commit to main reverting the merge (nothing discarded), runs the canary again on what it left, and says
what failed. Only the known-good copy may run it, and only on a clean checkout whose head is a merge.

### Things worth knowing

- **One run at a time, and a queue.** A `factory request` made while another run holds the line waits its turn,
  and says its place. It starts by itself once the run before it has ended and, if accepted, been merged into its
  codebase (or its branch deleted); a run that ended needs-me holds the line until you resume or abandon it.
  `factory abandon <run>` takes a queued request out of the line. A queued request that cannot start, because a feature
  at the head is not signed off as it stands, ends needing you; abandon it and request again (FR-204).
- **Do not edit the factory while a run is in progress.** The factory checks after every
  step that its own code, personas, prompts and your ideals have not changed, and puts them
  back if they have. If you were the one who changed them, the run stops as needs-me and
  your versions are kept in the run's folder so nothing is lost. Editing the ideals between
  runs is fine.
- **Where it keeps things.** `~/.tomfactory` (or wherever `TOMFACTORY_HOME` points): the
  record of every run in `factory.db`, your `ideals.md`, a folder of logs per run, and each
  run's checkout under `workspaces/`.
- **A real run takes minutes.** Each agent step is a real session that reads the codebase
  and writes files. Seven of them, from twenty seconds to a couple of minutes each.
- **It runs on your Claude subscription.** No API key is needed or used.

## Adding a step

A step is one entry in a workflow in `factory/workflows.py`.

**A code step** is a check. Say you want to refuse any change that adds a file over 500
lines. Write the check in `factory/checks.py`:

```python
@register("no_huge_files")
def no_huge_files(ctx) -> CheckResult:
    huge = [name for name in ctx.checkout.files_changed_since_base()
            if len((ctx.checkout.path / name).read_text().splitlines()) > 500]
    return CheckResult(not huge, f"over 500 lines: {', '.join(huge)}")      # the registry adds the name
```

Then add its entry to `STEPS` in `factory/workflows.py`, after `test`, and point `test` at it:

```python
Step("test", "code", on_pass="no_huge_files", checks=("tests_pass",), on_fail=Rework("build"),
     commit_after=True),

Step("no_huge_files", "code", on_pass="document", checks=("no_huge_files",), on_fail=Rework("build")),
```

That is the whole change. The driver, the store and the command line are not touched: the
new step is run, recorded and shown like any other.

**An agent step** needs two more things: a prompt at `prompts/<step name>.md`, and a persona
(an existing one, or a new file). In its entry you say which inputs its prompt uses, what its
reply must contain, and what it may change. A step that judges gives a verdict, and its
routes say where each verdict other than accept leads:

```python
Step("security_review", "agent", persona="reviewer", on_pass="finish", on_fail=Rework("security_review"),
     inputs=("request", "diff"),
     envelope={"verdict": "verdict", "reasons": "list", "ideals_broken": "list"},
     routes={"reject": End("rejected")}),
```

The prompt says what the step is for and what each key of its reply holds. The factory adds
the rest: keeping the documentation true (for a step whose `may_change` is
`docs_but_backlog`), the operator's scenarios and the docs the change made untrue (for a
final review, a step given `hand_built`), the text of each of the step's route verdicts that
has one, the rules in order of precedence (for a step given the constitution and the
ideals), spec kit's instructions (for a step that follows a spec kit command), how to ask a
question, and the exact shape of the reply, written from the entry's `envelope`. These shared
parts are in `prompts/fragments/`. A verdict that needs words of its own, such as `untrue_doc`,
has its text in `prompts/fragments/verdicts/<verdict>.md`, attached to each step that has a
route for that verdict. The other verdicts (`accept`, `reject`, `rework`, `weak_then`) are
described in the review's and the converge's own prompts.

Before a run uses a workflow, the factory checks it: every step it leads to exists, every check
is registered, every input is defined, every persona and prompt file exists, and every prompt
uses only its entry's inputs and explains each key of its reply. A mistake is found then, not
after paid steps have run.

Add `advisory=True` to an entry and the step's failure is recorded without stopping the run,
which is how the architect's review works.

An entry that says nothing gets the most restrictive values: the agent may read but not
edit, and may change nothing. The safety checks — the factory itself is untouched, nothing
changed outside what the entry allows, the reply is well-formed — are applied to every step
whatever its entry says. A new step cannot leave them out.

**Deleting a file.** An agent has no tool that deletes a file. A step that may change files is told it may list
files under `delete` in its reply; the factory deletes them after the step and judges each deletion like any other
change, against what the step may change (a builder may delete code, never a test; a test writer only tests). A path
outside the checkout, in git's own folder or among the factory's own files is refused, nothing is deleted, and the
step fails as a guard (`deletions_inside`). A deletion is committed with the step's work.

The inputs a prompt can use, written `{{name}}` in the prompt file: `request`, `run_kind`,
`ideals`, `constitution`, `plan`, `previous_plan`, `comment`, `test_paths`, `docs_paths`, `backlog_file`, `backlog_done_file`,
`test_files`, `failure`, `question`, `diff`, `test_output`, `run_facts`, `friction`, `operator_feedback`, `asked`,
`findings`, `run_name`, `red_output`, `scenario` (the scenario a step builds, FR-205), `glue_layers` (the step
vocabulary and drivers the test writer reuses, FR-206), `planning_answers`, for a
dialogue `round`,
`dialogue`, `draft`, `similar_runs`, `standing`, `what_it_uses`, `to_merge` and `codebase_moved`, for the documenter `measured`
(what the factory measured of the tests, budget, smells and coverage, the only figures it may state; the retro is
given it too), for the architect `readability` (the functions the readability smell flagged, to judge), for the
test writer mending `defective_tests` (the tests the builder's reports named) and `failing_tests` (what the last
test run's report named as failing, with messages), for each step that writes code or tests `limits` (the
codebase's line length and test budget, to write within), for the final reviews `hand_built` (the codebase's
hand-built files and folders, among which they find the operator's acceptance scenarios), for both planners
`untouchable` (the hand-built and protected files, which no step may change, so a plan gives none of them to a
later step),
for the final reviews `breaks_found` (what the factory found when it broke what each new test claims, FR-185),
and for a spike `branch`, `probe_command`, `probe_output` and `spike_answer`. Each is one entry in `INPUTS` in
`factory/inputs.py`; a new input is one entry there. An input placed under a heading has its own headings pushed
below that heading, unless its placeholder is fenced or it is raw output named in `inputs.VERBATIM` (`failure`,
`probe_output`, `diff`), which is given exactly as it is.

## Adding a persona

A persona is a Markdown file in `personas/` that says who is doing a step. It has exactly
three headings:

```markdown
# Careful coder

## Expertise
Who this is and what they are good at.

## Priorities
What they care about, in order.

## Must not
What they never do.
```

Name it on a step's entry — `persona="careful_coder"` — and that step is carried out by it.
Nothing else changes. One persona can serve several steps.

A persona's "must not" is guidance to the agent. What actually holds it to that is the
step's `may_change`, checked from git after the step. The wording is never the only safeguard.

To change how an existing step behaves, edit its persona (who) or its prompt (what). The
test writer's attention to edge cases, for example, is in `personas/test_writer.md`.

## Where the rules live

In two files. `factory/workflows.py` holds the workflows: which steps each kind of run goes
through, and where each step leads on pass, on fail and on each verdict. `factory/engine.py` holds the rules: the vocabularies (outcomes,
the ways a step can fail, verdicts), what a step entry may say, and the small functions that
read entries: `next_step` and `after_wait`, and the rules for which checks a step gets, what
counts as a question, and how the agent program's reply went. Neither does any input or
output — no files, no database, no processes — so you can read the two top to bottom and know
everything the factory will decide.

The rest of the code carries those decisions out and decides nothing:

| File | Layer | What it is for |
|------|-------|----------------|
| `cli.py` | presentation | Parses commands and prints results. No rules. |
| `feature_markdown.py` | presentation | A feature file as Markdown, for the operator to read and sign off (FR-202) |
| `coordinator.py` | presentation | The `tomfactory` command: opens Claude Code as the coordinator, or the workbench (`--web`). No rules. |
| `operations.py` | control | What you can do to a run, and when it is refused |
| `engine.py` | control | **The rules** |
| `workflows.py` | control | **The workflows**: the steps of each kind of run, and where each leads |
| `carrier.py` | control | Carries a run through its workflow's graph (LangGraph), from where the records say it is, until it waits or ends |
| `driver.py` | control | One execution of one step |
| `inputs.py` | control | Everything a step's prompt may ask for, by name, and how a prompt is filled in |
| `checks.py` | control | The checks applied to each step's result |
| `glue.py` | control | Scenario glue, read: what it imports past the step vocabulary and drivers, and what they offer (FR-206) |
| `records.py` | control | The rules about what a run's record must say |
| `run_record.py` | control | A run's record as a document in the codebase: `docs/runs/`, from approval to its end |
| `dialogue.py` | control | A planning dialogue's rounds, the batch you answer, what it waits for, and its transcript |
| `outline.py` | control | A Markdown outline: an embedded document's headings set below its section in a prompt |
| `sign_offs.py` | control | The sign-off gate: which features are the operator's, the record's format, and what is not signed off at a commit (FR-203, FR-204) |
| `doc_claims.py` | control | What a doc names in its code blocks and its table of steps, and which of it the factory does not have (FR-201) |
| `agent.py` | effect | The only code that knows which agent program is used |
| `workspace.py` | effect | Git, and only this module runs it: the run's checkout, commits, undo |
| `own_files.py` | effect | Fingerprints, snapshots and restores the factory's own files |
| `sandbox.py` | effect | The only code that knows how the target's code is contained |
| `proc.py` | effect | Runs a child process with a time limit; stops process groups |
| `known_good.py` | effect | The known-good copy, the canary and its rollback (hand-built) |
| `notify.py` | effect | The desktop notification |
| `speckit.py` | effect | The only code that knows spec kit's scripts |
| `store.py` | data | Everything the factory keeps, behind one gateway: insert, get, query, update, delete on any table |
| `config.py` | data | Where things are; the target's settings; your ideals |

Read them in this order: `workflows.py`, `engine.py`, `carrier.py`, `driver.py`, `checks.py`, `operations.py`, then the
rest as you need them.

## What this proof of concept does not protect you from

Be clear-eyed about these before pointing it at anything you care about.

- **Tests written by an agent run contained, but not in a virtual machine.** The factory runs
  every test command inside bubblewrap: the code sees its checkout, the system read-only and
  the factory's Python, and nothing else of yours — no home, no records, no keys, no
  environment variables, no docker socket, no network unless the codebase allows it, and
  nothing it starts outlives the step. A codebase's setup command is contained the same way
  but always has the network, so what it downloads and runs while installing can reach the
  internet and your local network; it still cannot see your home. It shares your kernel, has no system-call filter, and
  has no limit on CPU or memory beyond the time limit of what it runs. If bubblewrap does not work,
  the factory refuses to run the tests at all. (Feature 002.)
- **The agent program itself is not contained by the factory.** It is confined by its own
  permission system: no shell, and reads and edits outside the checkout refused. Containing
  it too is phase 2.
- **Confinement depends on the agent program.** When this was built, the agent program
  refused both reads and edits outside the run's checkout. That was tested with direct
  requests, not against an agent determined to get round it, and a later version of the
  program may behave differently. The factory's own check that its code, personas, prompts
  and your ideals are unchanged does not depend on the agent program.
- **A wrong plan produces confidently wrong work.** The factory checks the work against the
  plan and the tests. If the plan is not what you meant, everything downstream can pass.
  Reading the plan is your part of the job.
- **Tests can be weak.** The test writer must state edge cases and its tests must fail
  first, but nothing proves the tests are the right ones.
- **One machine, one run at a time.** A run that ends as needs-me can be carried on with
  `factory resume`, which redoes only the step it stopped at; an approved run that has built nothing starts again
  from the codebase's head if it has moved, its plan re-checked first, and refused while a feature there is not signed
  off as it stands (FR-204).
- **The agent program's cost figures are estimates**, reported by the program itself.

## Testing the factory

```bash
uv run pytest                           # everything, on a fake agent; uses no subscription
uv run pytest -m live                   # the few tests that use the real agent and desktop
```

The workbench page's browser tests need `uv run python tests/set_up_page_tests.py` (under Setup) run once first, which
puts a headless Chromium in place for them.

Collection refuses a test that names no requirement, and, when the whole suite is collected,
a requirement that no test names (constitution S8).

The full specification, plan and design decisions are in `specs/001-near-loop-factory/`.
