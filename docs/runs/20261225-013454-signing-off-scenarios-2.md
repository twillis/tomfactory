# Run 291: accepted

*A change run, started 2026-12-25 01:34 UTC, took 102m 34s, an estimated $19.97 of agent time.*

## The request

Signing off scenarios: the operator signs off a codebase's scenarios before they are built. The first part of the scenario-workflow changes; the change record is specs/001-near-loop-factory/changes/2026-12-24-signing-off-scenarios.md, with the operator's words of 2026-12-24. A behaviour change with its tests first.

Scenarios: signed off by the operator ("Yes", 2026-12-24) and committed on main: features/signing-off-scenarios.feature. The run writes their glue; it never edits features/.

The problem: the orchestrator relays a run's scenarios to the operator as Markdown it writes by hand, and commits them on the operator's yes. Nothing records what was shown or when the operator agreed, what the operator read may differ from the file, and nothing stops a run built on scenarios the operator never saw or that changed after they agreed.

The operator's decisions: sign-off stays relayed by the orchestrator in the operator's own words; the factory makes the Markdown from the files and records what was shown, the operator's words and when, in each codebase beside its features, committed with them; and "build should stop if there's no sign off": a run is refused when requested and when approved while a feature has no sign-off matching its current text, naming it.

To design with care: features signed off in chat before records existed have none. The change record says the orchestrator records each, once, as signed off before records were kept, before the gate applies; the plan says how that is done and how the gate treats it, and what the known-good canary's own tiny codebase needs so it still passes. Where a codebase keeps its features, and where its sign-offs go, is the dialogue's to settle with what the factory already reads.

What happened before (run 290, rejected, 2026-12-24): its build passed every test, but its plan put the new scenarios in a scenario-to-requirement table that only the workbench's tests loaded, so its glue file run alone (as each break is tried) refused every test, all 12 breaks proved nothing twice, and FR-194 rejected the run. That table now lives in tests/scenario_requirements.py, read by tests/conftest.py's S8 gate for every test file (merged at 2ae46eb), so a scenario added there is marked whether its file runs alone or in the whole suite. Run 290's record (docs/runs/ on its branch, factory/20261224-235520-signing-off-scenarios) holds its plan and its code, for the dialogue to read; the notes taken there (the request and approve docstrings name the refusal; a refused approval's glue asserts Refused itself, not only that the run still waits) still stand.

Standing: the factory's own gates and guards are hand_built in .factory.toml; a plan that needs one changed names it for the orchestrator to write by hand. The architect does its usual backlog bookkeeping for the entry this run answers (docs/backlog.md, the operator's of 2026-12-23 on sign-off and one-scenario steps; only its sign-off half).

## The dialogue

### Round 1

The analyst:

- nothing to raise

The planner (aligned: yes; how much dialogue this needs: No questions are needed. The operator's decisions of 2026-12-24 (relayed Markdown, a record beside the features committed with them, and a refusal at request and at approval) settle the design, and the open points (where the records go, how older sign-offs are handled, the canary) are settled by what the factory already reads, so the plan is proposed in round 1.):

- nothing to raise

The architect:

- Blocking: factory/sign_offs.py and factory/operations.py: the gate fingerprints workspace.committed's text, which proc.capture returns without its last newline and with line endings normalised (proc.py:58, :128), while sign_off and factory scenarios fingerprint the file on disk, so every fresh sign-off mismatches and every run is refused; fingerprint one exact byte reading on both sides (e.g. a new workspace.committed_bytes beside reading the file's bytes) and state it in FR-203.
- Blocking: factory/operations.py: resume's restart (_reopened -> _moved_since_approval -> _restart_if_moved, line 560) moves an approved, unbuilt run to a new head and builds with no approval, so the operator's ruling 'build should stop if there's no sign off' (change record, 2026-12-24) would hold only in part; call the gate inside _restart_if_moved before checkout.move_to(head), which covers approve's and resume's restarts in one place, and have approve check run.base_commit only when nothing moved.
- Blocking: factory/operations.py scenarios(): returning Markdown from an operation breaks constitution S5 ('MUST NOT return output tied to one medium'); return {feature, fingerprint, text} and have cli.py's factory scenarios call feature_markdown.markdown, keeping sign_off's stored 'shown' as the one named place control calls the renderer.
- A note for the planner: factory/sign_offs.py is_operators repeats config.under (factory/config.py:24); write it as path.endswith('.feature') and config.under(path, hand_built).
- A note for the planner: factory/sign_offs.py add() writes its own git add/commit while Workspace.commit_only (workspace.py:220) already commits named files and leaves the rest alone; move it to a module-level workspace.commit_only(path, names, message) so git writes stay in the data layer and the hand-built gate holds only the rule.
- A note for the planner: factory/operations.py start_next already turns Refused into needs-me (line 310); one gate call there checks a queued request before its plan is paid for, in place of the backlog note.
- A note for the planner: FR-203 should say the sign-off commit is authored as workspace.AUTHOR (tomfactory) and that the operator's words in the record are the attribution.
- A note for the planner: factory/sign_offs.py unsigned makes two git reads per operator feature per request (46 here); fine now, and git cat-file --batch is the later remedy if it is ever slow.

The plan check:

- Blocking: The plan's gate reads the feature and its record with workspace.committed, which does not return a file's exact text: proc.run reads git's output as text and calls rstrip("\n") on every line (factory/proc.py:58), and capture joins the lines with "\n" (proc.py:128), so the final newline is lost and \r\n becomes \n. sign_off fingerprints the working file, newline included, and unsigned fingerprints the committed text without it, so the two never match: every signed-off feature is reported 'changed since it was signed off', scenario 4 ('all signed off builds') cannot pass, and sign_off_earlier's 'committed exactly as in the working tree' check refuses every feature. Fix: add workspace.committed_bytes(target, commit, name) -> bytes | None, which reads `git show <commit>:<name>` as exact bytes, and make fingerprint take bytes: the working file through Path.read_bytes(), the committed file through committed_bytes, at request, at approval and in sign_off_earlier. Keep the plain-text read only for display and for parsing the record.
- Blocking: The gate is applied only in part, against the operator's ruling of 2026-12-24, 'build should stop if there's no sign off' (change record item 3, 'A run is refused'), and against the plan's own 'every kind of run is gated'. A queued request starts later at a new head through operations.start_next, which does not check sign-offs, and a spike has no approval wait (workflows.py:292, 'No wait for approval'), so a queued spike, or any queued run without a later approval, builds on a feature that was not signed off when it starts. The plan leaves this as a backlog tidy ('approval catches it'), which is not true for spikes. Fix: call the gate in start_next, beside resolved_workflow, at the new base; its existing handling of a Refused already ends the run needs-me with the reason. Add one test row, a queued request whose feature changes on main before it starts, which ends needs-me naming the feature. Drop the backlog note.
- Blocking: operations.scenarios returns {'markdown': ...}, output tied to one medium, which constitution S5 forbids ('An operation MUST return data... MUST NOT return output tied to one medium'). It also has the control layer call the presentation module the plan itself puts in presentation (the operator's ideal of well-defined layers). Fix: operations.scenarios returns {feature, fingerprint, text}, and cli.py makes the Markdown with feature_markdown.markdown before printing it. sign_off may still use feature_markdown to write the record's 'shown', since change record item 2 requires the Markdown shown to be kept.
- A note for the planner: sign_offs.is_operators restates config.under (factory/config.py:24, file or folder entry); write it as `path.endswith('.feature') and config.under(path, hand_built)` so the rule has one home (S9).
- A note for the planner: The refusal 'its sign-off record cannot be read' tells the reader to show and sign off again, but add would then either crash parsing the record or overwrite the audit history; have add refuse a record it cannot read, and have that line's remedy say to mend the record by hand.
- A note for the planner: make_target writes config.DEFAULT_FACTORY_TOML, whose hand_built default may be empty (not checked); if so, the new tests' scratch codebases need hand_built = ["features/"] committed, or sign_off refuses their feature as not the operator's.
- A note for the planner: The approval gate reads hand_built at the head with read_target_config; turn a ConfigError there into a Refused, as request does, so approval does not fail with a traceback.
- A note for the planner: In the 'Recorded' glue, the Given should leave the feature uncommitted, so the assertion that the last commit holds both the feature and the record checks that add commits the feature too, and not only that it was already in the tree.
- A note for the planner: Verified from the code: init_target gives the canary's codebase hand_built = ('features/',) and no feature files (known_good.py:153, config.py:127), so it is not gated; tests/scenario_requirements.py marks scenarios for every test file and refuses one not in its table, as the plan relies on; pytest-bdd is not among pyproject.toml's runtime dependencies (not traced further to gherkin-official).
- A note for the planner: Wrong (blocking point 1): that workspace.committed returns the committed file's exact text.
- A note for the planner: Unverified, low risk: that `git ls-tree -r --name-only <commit> --` with no path lists the whole tree, and that `git commit -- <paths>` after `git add` commits only those paths and leaves anything else staged alone; both are standard git behaviour.
- A note for the planner: FR-202 to FR-204 are free; the spec ends at FR-201.
- A note for the planner: Only factory/sign_offs.py becomes hand-built; its calls in operations.py could be removed by a later run. The plan already lists this as a later tidy, which is enough.

### Round 2

The analyst:

- nothing to raise

The planner (aligned: yes; how much dialogue this needs: No questions are needed: the operator's decisions of 2026-12-24 settle the design, and round 2 only takes the architect's and the plan check's blocking points and notes, all of which the codebase settles.):

- Declined, with its reason: The plan check's workspace.committed_bytes, and fingerprint taking bytes, are declined as the means but taken as the aim: proc.run reads every child's output as text (proc.py:41, :58), so a bytes read would need a new path through the effect layer, while git's blob ids (rev-parse <commit>:<name>, hash-object -- <name>) read the exact bytes on both sides and come back as plain hex text. The architect's 'e.g.' allowed this, and FR-203 states it.

The architect:

- A note for the planner: factory/operations.py approve: a plain or spec kit run waiting for approval when this merges has a base_commit from before any sign-off record, and nothing restarts it, so every approval is refused for good; have the refusal (or 'Left for the operator at merge' item 2) say to abandon it and request again.
- A note for the planner: factory/operations.py _reopened: Workspace.undo() (line 557) runs before _moved_since_approval, so a resume refused by the gate has already reset the checkout though it records nothing; check sign-off before the undo, or state in FR-204 that the half-done work is discarded either way.
- A note for the planner: factory/operations.py: request (line 232) and start_next (line 308) already read the target's settings, so pass their hand_built into _signed_off instead of reading .factory.toml a second time; only approve and _restart_if_moved need _signed_off to read it.
- A note for the planner: FR-203 and tests/conftest.py signed_off: the stored fingerprint is git's object id, and the helper copies git's SHA-1 blob hashing, so a codebase that moves to SHA-256 objects would see every record mismatch; say in FR-203 that the fingerprint is the repository's object id, and note in the backlog that such a move means signing everything off again.
- A note for the planner: factory/sign_offs.py add: the hand-built gate writes the record file itself; it could build the record's text and leave writing and committing to one workspace call, so the gate holds only the rule and the format.

The plan check:

- Blocking: tests/test_sign_offs.py's FR-204 row 'an approval whose new head's .factory.toml cannot be read: Refused, not a traceback' cannot fail before the build. approve reaches _restart_if_moved, which calls resolved_workflow(run.target, head, ...) at operations.py:395. resolved_workflow already turns a ConfigError into Refused (operations.py:195-200), and the plan places _signed_off after that call. So the row passes today and would still pass with the gate removed. The other paths read .factory.toml before the gate too (request at :232, start_next at :308; approve's unmoved check reads a base that was already read), so _signed_off's own ConfigError handling is never reached. Fix: move the row out of the 'new' rows and mark it a guard on FR-125's existing refusal, or drop it. Do not claim the gate adds this refusal.
- Blocking: The plan contradicts change record item 4 (2026-12-24, signed off 'Yes'): 'Features signed off in chat before records were kept are recorded by the orchestrator, once, before the gate applies'. 'Left for the operator at merge', item 2, instead accepts that 'A run queued before this is done ends needs-me'. That run cannot be resumed afterwards: start_next ends it before _begin makes its checkout, and _resumable refuses a run with no checkout (operations.py:544). So the queued request is lost and must be made again. The code's own convention makes this likely: _open's docstring says every operation that may change something calls _catch_up, which runs start_next (:66-78). If the new sign-off operations follow it, the first 'factory sign-off --before-records' starts, and refuses, a queued request before any record exists. Fix: (1) state that operations.scenarios, sign_off and sign_off_earlier touch only the codebase, open no store and do not call _catch_up; (2) state in the merge steps that the orchestrator (not the operator) records every older feature on each gated codebase right after the merge, before any other factory command is run; (3) drop the 'ends needs-me' sentence. Nothing can start between the merge and those records: an accepted run not yet merged holds the line (:275), and only a factory command moves the queue.
- A note for the planner: approve's unmoved check at run.base_commit can never refuse: a run's base was already gated at request, at start_next or at its restart, and no planned test reaches that check with a failing gate. Drop it, or say why it is kept (runs requested before the gate existed).
- A note for the planner: The glue's scenarios("../features/signing-off-scenarios.feature") works with pyproject.toml:35's bdd_features_base_dir = "features/", and FR-194's binding check reads it (tests/test_breaks.py:312). But the codebase's convention is FEATURE = "x.feature" / scenarios("x.feature"), as in tests/test_taking_a_plan_note.py:11; follow it.
- A note for the planner: sign_off's parameter `shown` (a fingerprint) and the record's key `shown` (the Markdown lines) are two different things with one name. Name the parameter `fingerprint`, matching what operations.scenarios returns and the CLI's --shown flag's meaning.
- A note for the planner: FR-202 to FR-204 must be written as '- **FR-202**: ...' in spec.md, or tests/conftest.py:60's regex will not count them as requirements.
- A note for the planner: The renderer holds @tag lines for the 'next title', but Gherkin also allows tags before Examples. Say where those go, or the claim that every line but blanks and comments reaches the operator is not true.
- A note for the planner: The gate's remedy names only 'factory sign-off' with a fresh showing. For a feature agreed before records were kept, it could also name --before-records. Following the remedy as written loses nothing, so this is wording.
- A note for the planner: Verified from the code: _restart_if_moved (operations.py:386) is the one path every restart takes: approve at :371; resume, and answer's paths at :597, :627 and :694, through _reopened and _moved_since_approval. start_next's except already catches Refused and ends the run needs-me (:310). Workspace.commit_only (workspace.py:220) adds, checks with 'diff --cached --quiet --' and commits with '-- name' as the plan's module-level version does. checks.SCENARIO (checks.py:674) does not match 'Examples:' or 'Scenarios:'. checks.py does not import operations, so feature_markdown importing it causes no cycle. tests/conftest.py's S8 gate does not refuse a marker naming an FR that spec.md lacks, so the tests can name FR-202 to FR-204 before the builder writes them.
- A note for the planner: Unverified, standard git, low risk: 'git hash-object -- <path>' applies the same attribute and end-of-line filters as 'git add' (git's docs: filters apply unless --no-filters or --stdin); 'git rev-parse --verify -q <commit>:<missing path>' exits 1; 'git ls-tree -r --name-only <commit> -- features/ factory/x.py' matches a folder by its trailing-slash prefix and ignores pathspecs that match nothing without an error.

The factory:

- Asked (Q864): The agents have raised blocking points for 2 rounds without settling them among themselves:
- the plan check: tests/test_sign_offs.py's FR-204 row 'an approval whose new head's .factory.toml cannot be read: Refused, not a traceback' cannot fail before the build. approve reaches _restart_if_moved, which calls resolved_workflow(run.target, head, ...) at operations.py:395. resolved_workflow already turns a ConfigError into Refused (operations.py:195-200), and the plan places _signed_off after that call. So the row passes today and would still pass with the gate removed. The other paths read .factory.toml before the gate too (request at :232, start_next at :308; approve's unmoved check reads a base that was already read), so _signed_off's own ConfigError handling is never reached. Fix: move the row out of the 'new' rows and mark it a guard on FR-125's existing refusal, or drop it. Do not claim the gate adds this refusal.
- the plan check: The plan contradicts change record item 4 (2026-12-24, signed off 'Yes'): 'Features signed off in chat before records were kept are recorded by the orchestrator, once, before the gate applies'. 'Left for the operator at merge', item 2, instead accepts that 'A run queued before this is done ends needs-me'. That run cannot be resumed afterwards: start_next ends it before _begin makes its checkout, and _resumable refuses a run with no checkout (operations.py:544). So the queued request is lost and must be made again. The code's own convention makes this likely: _open's docstring says every operation that may change something calls _catch_up, which runs start_next (:66-78). If the new sign-off operations follow it, the first 'factory sign-off --before-records' starts, and refuses, a queued request before any record exists. Fix: (1) state that operations.scenarios, sign_off and sign_off_earlier touch only the codebase, open no store and do not call _catch_up; (2) state in the merge steps that the orchestrator (not the operator) records every older feature on each gated codebase right after the merge, before any other factory command is run; (3) drop the 'ends needs-me' sentence. Nothing can start between the merge and those records: an accepted run not yet merged holds the line (:275), and only a factory command moves the queue.
What should they do?
  Answered by the orchestrator: Take both of the plan check's fixes as it states them. (1) The unreadable-.factory.toml approval row is a guard on FR-125's existing refusal (resolved_workflow already turns a ConfigError into Refused), not new behaviour; mark it a guard and do not claim the gate adds it. (2) The sign-off operations touch only the codebase: they open no store and do not call _catch_up, so no queued run is started by them. The merge steps say the orchestrator records every older feature on each gated codebase right after the merge, before any other factory command; drop the 'ends needs-me' sentence. Nothing can start in between, since the orchestrator runs no other factory command until the records are in.

### Round 3

The analyst:

- nothing to raise

The planner (aligned: yes; how much dialogue this needs: No questions are needed: the operator's decisions of 2026-12-24 and the orchestrator's answer to Q864 settle the design, and round 3 only applies that answer and the round-2 notes, all of which the codebase settles.):

- Declined, with its reason: The plan check's note to drop approve's unmoved check, or say why it is kept: taken by dropping it, since every base is gated when it is set and only one run is open at a time, so nothing is waiting at merge; the pre-gate needs-me runs that had built something are handled at merge (item 3).

The architect:

- A note for the planner: factory/workspace.py committed_files: run `git ls-tree -r -z --name-only` and split on NUL, as Workspace.on_branch already does (workspace.py:239), so a feature name with unusual characters is not returned quoted and missed by the gate.
- A note for the planner: factory/operations.py start_next: a queued run refused by the sign-off gate ends needs-me with no checkout, so it cannot be resumed (operations.py:544); add 'then request it again' to the remedy when it is shown there, as _restart_if_moved's refusal already says (operations.py:400).

The plan check:

- Blocking: tests/test_sign_offs.py, the FR-203 row 'the sign-off operations never move the queue': the plan's setup cannot detect the rule it names, which comes from the orchestrator's answer to Q864 of 2026-12-24 ('open no store and do not call _catch_up'). The run ahead is accepted but not merged, so held_by is non-empty (operations.py:275) and start_next returns None at :303. If sign_off or sign_off_earlier called _catch_up, the queued request would still stay queued, the test would still pass, and a planted break of that kind would survive (the FR-194 failure that rejected run 290). Fix: after the request is queued behind the accepted run, merge that run's branch into the scratch codebase directly with git (no factory command), so that nothing holds the line. Then call sign_off, and separately sign_off_earlier, and assert the queued request is still queued and not started. Keep one parametrised test over the two operations.
- A note for the planner: Verified from the code: approve's restart happens only for a dialogue step (operations.py:366-372), and records.decide comes after it (:373), so a Refused from _restart_if_moved leaves the run waiting and undecided, as the Approved row asserts.
- A note for the planner: Verified from the code: a resume refused inside _restart_if_moved raises before records.reopen (operations.py:560 vs :564), so the run stays needs-me with base_commit unchanged, as the FR-204 resume row asserts. Only the undo at :557 has run, as FR-204 now states.
- A note for the planner: Verified from the code: start_next's try (operations.py:306-312) already catches Refused and ends the queued run needs-me, so a gate call placed there needs no new handling. A request is gated at request time even when it is queued (base is read at :231), which is why the queued-start row needs the feature signed off first and then changed on main.
- A note for the planner: Verified from the code: head_of reads the codebase's HEAD (workspace.py:317), and sign_off commits on the codebase's current branch, so a sign-off and the gate read the same line when the codebase is checked out on main. The manual could say to run factory sign-off from the codebase's main checkout, not from a run's worktree.

### Round 4

The analyst:

- nothing to raise

The planner (aligned: yes; how much dialogue this needs: No questions are needed: the operator's decisions of 2026-12-24 and the orchestrator's answer to Q864 settle the design, and round 4 only takes the plan check's fix to the queue test and the round-3 notes, all of which the codebase settles.):

- nothing to raise

The architect:

- A note for the planner: tests/test_sign_offs.py, the FR-203 'never move the queue' test: the request is gated when it is made, so the sign_off_earlier case needs its own feature with no record, committed onto the scratch main with git after the request is queued (for example in the same step as the direct git merge); say this in the plan so the test writer does not find the request refused in setup.
- A note for the planner: tests/test_sign_offs.py, the same test: assert that the queued run has neither started nor ended (no checkout, no outcome), not only that it is in records.queued, so the planted break is caught by a direct assertion whether it starts the run or ends it needs-me.

The plan check:

- A note for the planner: Verified from the code: _holding (operations.py:275) reads workspace.is_merged, which is `git merge-base --is-ancestor <branch> HEAD` (workspace.py:323-330). After a plain `git merge` of the accepted run's branch nothing holds the line, so a _catch_up planted in sign_off or sign_off_earlier would reach start_next (operations.py:298) and either start the queued request or end it needs-me. Either way it leaves records.queued and the queue test fails, as it should.
- A note for the planner: tests/test_sign_offs.py, the queue test's sign_off_earlier case: sign_off_earlier succeeds only on a committed feature with no record, and a request is refused when made while such a feature exists. So the setup should commit that feature with git only after the request is queued (after the merge is fine). With that order a planted _catch_up ends the queued request needs-me at the new head, and the test still catches it. The sign_off case can likewise write its feature after queuing.
- A note for the planner: Verified from the code: factory/cli.py does not call _catch_up or open the store on its own (its only mention is the --read-only help), so the two new commands keep Q864's rule as long as the operations do.
- A note for the planner: Approve restarts only a dialogue run (operations.py:366-372). A plain or spec kit run approved after main moves builds on its base, which was checked when it was set. The plan says this ('builds on a base that was already gated'), and change record item 3 is met for what is built, so it is not raised.

The planner proposed plan version 1; it was agreed with notes taken into the next version.

## The approved plan (version 2)

#### Plan: the operator signs off a codebase's scenarios before they are built (run 291)

Change record: `specs/001-near-loop-factory/changes/2026-12-24-signing-off-scenarios.md`. Scenarios: `features/signing-off-scenarios.feature`, signed off by the operator ("Yes", 2026-12-24) and committed on main. This run writes their glue and never edits `features/`.

##### Who it is for, and what they can now do
The operator (constitution II). They read their scenarios on a phone as Markdown the factory makes from the file. Their answer is kept beside the file, committed with it, with the time. No run builds on a feature whose current text they have not signed off.

##### Settled from the codebase and the answers (no question needed)
- **Which features count.** A codebase's operator features are the `.feature` files under its `hand_built` entries, the rule FR-192 already uses (`checks._feature_files`). A codebase with none has nothing to sign off.
- **Where the sign-offs go.** One record file beside each feature: `features/x.feature` -> `features/x.sign-offs.json` (the operator's "beside its features", change record). Where `hand_built` holds a folder (the factory's `features/`, and `init-target`'s default), the record falls under it too, so no run can write or fake one.
- **The known-good canary.** `init_target` gives its codebase `hand_built = ["features/"]` and no feature files, so nothing is gated and its run goes through unchanged. `factory/known_good.py` needs no change. A guard test pins this.
- **Every base a run builds on is gated when it becomes its base.** The operator's ruling, 2026-12-24, in the change record: "build should stop if there's no sign off", and item 3, "A run is refused". A run gets its base in three places, and each is gated:
  - at a request (`request`)
  - when a queued request starts (`start_next`; a spike has no approval wait, `workflows.py`, "No wait for approval")
  - at a restart onto a moved head, from approval or from resume (`_restart_if_moved`, which every restart passes through)

  An approval or a resume that does not restart builds on a base that was already gated, so it checks nothing again. Tidy, spike and change runs are all gated alike.
- **The sign-off operations never move the queue.** The orchestrator answered Q864 on 2026-12-24 ("The sign-off operations touch only the codebase: they open no store and do not call _catch_up"). So `operations.scenarios`, `sign_off` and `sign_off_earlier` touch only the codebase. They open no store, call no `_catch_up` and start no queued run.

##### The fingerprint: the repository's object id for the file's exact bytes
`workspace.committed` cannot be the source of the fingerprint. `proc.run` strips each line's `\n` (`factory/proc.py:58`) and `capture` joins the lines again (`proc.py:128`), so the last newline is lost and `\r\n` becomes `\n`. A feature's fingerprint is git's object id for its blob:
- **Committed:** `git rev-parse --verify -q <commit>:<name>`.
- **Working tree:** `git hash-object -- <name>`, run in the codebase. This gives the id `git add` would store.

Both come back as hex text, so nothing passes through `proc` as bytes. `sign_off` commits the very file it hashed, so the committed blob is the one recorded. FR-203 says the fingerprint is the repository's own object id. If the codebase ever moves to SHA-256 objects, every feature must be signed off again (a backlog note).

##### The record (a file format: FR-203 states it)
The record is a JSON list, oldest entry first, written as `json.dumps(entries, indent=2, ensure_ascii=False) + "\n"`. Each entry is one of these:
- **A sign-off:** `{"blob": <object id>, "signed_off": <UTC ISO time, seconds>, "words": <the operator's words>, "shown": [<the Markdown shown, one string per line>]}`
- **A sign-off from before records were kept:** `{"blob": ..., "signed_off": "YYYY-MM-DD", "before_records": true, "words": <the ruling quoted, or null>, "shown": null}`. It claims nothing that was not seen.

A feature is signed off when an entry's `blob` equals its object id at the commit checked. Any change to the file, even a comment or a tag, needs a new sign-off. The sign-off commit is authored as `workspace.AUTHOR` (tomfactory). The operator's words in the record are the attribution.

##### Code (builder)

###### `factory/feature_markdown.py` (new; presentation)
This is presentation for one medium. It is kept out of the hand-built gate so later runs can improve it. It has one public function, `markdown(text) -> str`, which works line by line on the stripped line:
- Blank lines and `#` comments are skipped.
- `@tag` lines are held and added to the next heading line (a Feature, Rule, scenario or Examples line) as ` _@a @b_`.
- `Feature: X` becomes `# X`, and `Rule: X` becomes `## X`.
- `Background:` becomes `**Background**`.
- A scenario line, matched with `checks.SCENARIO` (imported, so the keywords have one home), becomes `**n. title**`, numbered across the file.
- `Examples:` or `Scenarios:` (with any name) becomes `Examples:` (with the name).
- **Tables.** In an Examples table, the first row is the header and each later row becomes `- head: value; head: value`. A step's table row becomes the nested bullet `  - a | b`.
- A doc string's lines become `  > line`.
- A step (`Given/When/Then/And/But/*`) becomes `- <line>`.
- Any other line is description text, shown as it is.

Every line except blanks and comments reaches the operator. Blocks are separated by single blank lines.

###### `factory/workspace.py` (data)
- **`committed_files(target, commit, paths) -> list[str]`:** runs `git ls-tree -r -z --name-only <commit> -- *paths` and splits the output on NUL, as `Workspace.on_branch` already does (`workspace.py:239`), so an unusual name is not returned quoted. It returns `[]` when `paths` is empty.
- **`blob_id(target, commit, name) -> str | None`:** runs `git rev-parse --verify -q <commit>:<name>` with `ok=(0, 1, 128)`. It returns None when the file is not at that commit.
- **`working_blob_id(target, name) -> str`:** runs `git hash-object -- <name>` in `target`.
- **`commit_only(path, names, message, writing=None) -> str | None` (module level, moved from `Workspace.commit_only`):**
  1. Writes each `{name: text}` in `writing`, if any.
  2. Runs `git add -- *names`.
  3. Returns None when `git diff --cached --quiet -- *names` finds nothing.
  4. Otherwise runs `git <AUTHOR> commit -q -m message -- *names` and returns HEAD. Anything else staged is left alone.

  `Workspace.commit_only(self, name, message)` becomes `return commit_only(self.path, [name], message)`. Git reads and writes stay in the data layer, each in one place.

###### `factory/sign_offs.py` (new; control: the gate, added to `hand_built` at merge)
This module holds only the rule and the record's format. It writes nothing itself.
- **`record_path(feature) -> str`:** `x.feature` -> `x.sign-offs.json`.
- **`is_operators(path, hand_built) -> bool`:** `path.endswith(".feature") and config.under(path, hand_built)`.
- **`features_at(target, commit, hand_built) -> list[str]`:** `workspace.committed_files(target, commit, hand_built)` filtered by `is_operators`, sorted.
- **`entries(text) -> list[dict]`:** parses a record. It raises `ValueError` unless the record is a JSON list of objects that each have `blob`.
- **`with_entry(text, entry) -> str`:** returns the record's new text, `entries(text)` (or `[]` when `text` is None) plus `entry`, in the format above. A record it cannot read raises `ValueError`, so history is never overwritten.
- **`unsigned(target, commit, hand_built) -> list[str]`:** one line for each operator feature at `commit` that has no entry matching `workspace.blob_id(target, commit, feature)`. The record is read with `workspace.committed`, because JSON does not care about a lost last newline. The lines are:
  - `"<feature>: never signed off"`
  - `"<feature>: changed since it was signed off on <last entry's signed_off>"`
  - `"<feature>: its sign-off record cannot be read; mend it by hand"`

###### `factory/operations.py` (control)
The three sign-off operations below open no store and call no `_catch_up` (the orchestrator, Q864, 2026-12-24). Their docstrings say so.
- **`scenarios(feature, target) -> dict`:** returns `{"feature", "fingerprint", "text"}`. `fingerprint` comes from `workspace.working_blob_id`, and `text` from `Path.read_text()`. This is data, not a medium (S5). It is refused when the file is missing or is not a `.feature`.
- **`sign_off(feature, target, words, fingerprint) -> dict`:** reads `hand_built` from `.factory.toml` at HEAD, turning a `ConfigError` into `Refused`. It is refused in each of these cases:
  - the file is missing
  - the file is not an operator feature (`is_operators`)
  - `words` is empty
  - `fingerprint` differs from `working_blob_id` now: "<feature> changed since it was shown; show it again with factory scenarios"
  - the existing record cannot be read: "<record> cannot be read; mend it by hand, keeping its entries" (from `with_entry`'s `ValueError`)

  Otherwise it builds the entry. Its `blob` is `fingerprint`. Its `shown` is `feature_markdown.markdown(text).splitlines()`, the same Markdown `factory scenarios` printed because the bytes match. Change record item 2 requires what was shown to be kept, and this is the one place control calls the renderer. It then calls `workspace.commit_only(target, [feature, record], f"Signed off: {feature}", writing={record: with_entry(...)})` and returns `{"feature", "record", "commit"}`.
- **`sign_off_earlier(feature, target, on, ruling=None) -> dict`:** records a feature signed off before records were kept, once. It is refused when:
  - the feature is not an operator feature
  - `on` is not a `YYYY-MM-DD` date
  - a record already exists ("earlier sign-offs are recorded once")
  - `workspace.blob_id(target, "HEAD", feature)` is None or differs from `working_blob_id`: "not committed exactly as in the working tree"

  The entry's `blob` is the id at HEAD. It commits only the record, through `commit_only(..., writing=...)`.
- **`_signed_off(target, commit, hand_built, then="") -> None`:** raises `Refused` while any line of `sign_offs.unsigned` is left (FR-204). The refusal names every such line, then this remedy: "show each with factory scenarios and record the operator's answer with factory sign-off (or, for a feature agreed before records were kept, factory sign-off --before-records)", then `then`.
- **`request`:** passes the `hand_built` from the settings it already reads to `_signed_off(target, base, ...)`. The call comes after `resolved_workflow(...)` and before `records.new_run`, so a refused request records nothing.
- **`start_next`:** keeps the settings it already reads (`settings = config.read_target_config(run.target, base)`). Beside `resolved_workflow` and inside its existing `try`, it calls `_signed_off(run.target, base, settings.hand_built, then="; abandon it and request again")`. A queued run ended there has no checkout, so it cannot be resumed (`operations.py:544`); the suffix uses the same words as `_restart_if_moved`'s refusal (`operations.py:400`). The existing `Refused` handling ends the queued run needs-me with the reason, before its plan is paid for.
- **`_restart_if_moved`:** after its built/workflow check and before `checkout.move_to(head)`, calls `_signed_off(run.target, head, config.read_target_config(run.target, head).hand_built)`. That config was already read without error by `resolved_workflow` at the same head. A refusal leaves the checkout, the base and the run as they were. This one call covers approve's and resume's restarts.
- **A refused resume.** `_reopened` undoes a stopped agent's half-done work before the restart is checked (`operations.py:557`). FR-204 states that the half-done work is discarded whether the resume is refused or goes on, because a resumed agent step starts again anyway. The run stays needs-me with its base unchanged.
- **`approve`:** gains no check of its own. A run's base is gated when it is set. A dialogue whose head moved is gated through `_restart_if_moved` before `records.decide`, so a refused approval leaves the run waiting and undecided.
- **Docstrings.** Those of `request`, `approve`, `resume` and `start_next` name the refusal (run 290's note).

###### `factory/cli.py` (presentation)
- **`factory scenarios <feature> --target <dir>`:** calls `operations.scenarios`. It prints `feature_markdown.markdown(result["text"])` alone on stdout, which is what is relayed. On stderr it prints `To record the operator's sign-off:  factory sign-off <feature> "<their words>" --shown <fingerprint> --target <dir>`.
- **`factory sign-off <feature> [words] --target <dir> (--shown <fingerprint> | --before-records YYYY-MM-DD [--ruling TEXT])`:**
  - words with `--shown` call `sign_off`
  - `--before-records` calls `sign_off_earlier`
  - mixing the two forms, or giving neither, is refused

  It prints the record and the commit.

###### `specs/001-near-loop-factory/spec.md`
Add three requirements, each written as `- **FR-20x**: ...` so `tests/conftest.py`'s pattern counts it, and each marked "(Added 2026-12-24, the operator's words in the change record)":
- **FR-202:** the Markdown made from a feature file, as above, made by the presentation layer from the text `factory scenarios` returns.
- **FR-203:**
  - the record: its format, its place beside the feature, and the fingerprint (the repository's object id of the file's exact bytes, the same reading on both sides)
  - the commit holding both files, authored as tomfactory, with the operator's words as the attribution
  - the earlier sign-off, recorded once
  - the refusals, including an unreadable record, which is mended by hand
  - the sign-off operations touch only the codebase and never start a queued run
- **FR-204:**
  - the gate wherever a run gets its base (request, a queued request's start, every restart onto a moved head, from approval or resume), and the commit each checks
  - the three reasons
  - a queued request refused at its start ends needs-me and is abandoned and requested again
  - a refused resume's half-done work is discarded either way
  - a codebase with no operator features is not gated
  - `factory/sign_offs.py` is hand-built from this run's merge on

###### `specs/001-near-loop-factory/contracts/cli.md`
Add the two commands. Add FR-204's refusal to the `request`, `approve` and `resume` rows, and the needs-me end to the queue's description.

##### Where it differs from what it carries over
- **Feature files.** `checks._feature_files` finds them in a working tree with `rglob`. The gate reads them at a commit with `git ls-tree -z`, because a request or a queued start has no checkout. The rule is the same, and `is_operators` (on `config.under`) is its home. Making `checks.py` call it is a hand-built edit, left as a backlog note.
- **File contents.** `workspace.committed` reads text through `proc`. The fingerprint uses git's object ids, because only they read exact bytes.
- **Committing named files.** `Workspace.commit_only` committed one file of a checkout. It moves to module level, takes a list of names and optional text to write, and the method calls it.
- **Scenario titles.** The renderer reuses `checks.SCENARIO`.
- **No Gherkin library.** `gherkin-official` is only a dev dependency, through pytest-bdd. Reading line by line needs nothing new.
- **Run 290.** Its scenarios went in a table only the workbench's tests loaded. Here they go in `tests/scenario_requirements.py` (2ae46eb), so the glue file is marked when run alone.

##### Tests (written first; each names its FR; one parametrised test per rule)
Scratch codebases holding features commit a `.factory.toml` with `hand_built = ["features/"]`, because `config.DEFAULT_FACTORY_TOML`'s `hand_built` is empty.

###### `tests/scenario_requirements.py`
Add:
```
# signing-off-scenarios.feature
"Scenarios are shown as Markdown made from their files": ("FR-202",),
"A sign-off is recorded beside the scenarios": ("FR-203",),
"A run whose scenarios are not signed off does not build": ("FR-204",),
"A run whose scenarios are all signed off builds as before": ("FR-204",),
```

###### `tests/test_signing_off_scenarios.py` (new: pytest-bdd glue)
Following the codebase's convention (`tests/test_taking_a_plan_note.py:11`), the file sets `FEATURE = "signing-off-scenarios.feature"` and binds all four scenarios with `scenarios(FEATURE)`. It uses `make_target`/`commit_files` and the `cycle` machinery in `tests/conftest.py`. The writer runs this file alone before handing it on.
1. **Markdown (FR-202, new).** Through `factory scenarios` / `feature_markdown.markdown`, on two scenarios, one of them an outline:
   - each scenario is `**n. title**`
   - steps are `- ` bullets
   - examples are `- head: value; ...` items
2. **Recorded (FR-203, new).** The Given leaves the feature written but uncommitted. After `operations.sign_off`:
   - the record beside the feature holds the object id, the Markdown shown, the words and an ISO time
   - the last commit holds both files and is authored by tomfactory
   - nothing of either is left uncommitted
3. **Outline, four rows (FR-204, new).**
   - **Requested:** `operations.request` raises `Refused` naming the feature and its reason ("never signed off" or "changed since it was signed off"). No run is recorded.
   - **Approved:** a dialogue run reaches its wait, then main gains the feature unsigned, or changed after its sign-off. `operations.approve` raises `Refused` naming it, and the glue asserts the `Refused` itself (run 290's note). The run still waits, undecided, with its `base_commit` and checkout unchanged.
4. **All signed off (FR-204, new).** Every feature is signed off through `operations.sign_off`, then a run is requested and approved to its end, accepted. This pins that the id recorded equals the id the gate reads.

###### `tests/test_sign_offs.py` (new)
- **FR-202, new.** The renderer, parametrised over:
  - a Background
  - a Rule
  - a step's data table
  - a doc string
  - tags carried to a scenario title
  - tags carried to an Examples line
  - numbering across a Rule
  - a comment not shown
- **FR-202, new.** `operations.scenarios` returns `{feature, fingerprint, text}` with no Markdown in it. Its refusals, parametrised: a missing file, and a path that is not a `.feature`.
- **FR-203, new.** `sign_off`'s refusals, parametrised. Each is `Refused`, with no new commit and the record unchanged:
  - a missing file
  - a feature outside `hand_built`
  - empty words
  - a fingerprint the file no longer matches
  - an existing record that cannot be read
- **FR-203, new.** The fingerprint is exact, parametrised over a file with no last newline and a file with `\r\n` line ends. Each is signed off and then passes `sign_offs.unsigned` at the new HEAD.
- **FR-203, new.** `sign_off_earlier`:
  - It records `before_records`, the date, `words` set to the ruling or null, and `shown` null, with the id at HEAD, in one commit holding only the record.
  - Its refusals, parametrised: a feature that already has a record, a bad date, a feature not committed, a working copy that differs from HEAD, and a feature outside `hand_built`.
- **FR-203, new. The sign-off operations never move the queue** (the orchestrator, Q864, 2026-12-24). One test, parametrised over `sign_off` and `sign_off_earlier`:
  1. A run is accepted and not yet merged, and a request is queued behind it.
  2. The accepted run's branch is merged into the scratch codebase directly with git (`git merge`, no factory command), so nothing holds the line (`held_by` reads `workspace.is_merged`, `operations.py:275`) and any `_catch_up` would start the queued request or end it.
  3. The operation is called on an operator feature of that codebase.
  4. The test asserts the queued request is still in `records.queued`: not started, not ended, with no checkout made.
- **FR-204, new.** `sign_offs.unsigned`, parametrised:
  - never signed off
  - changed since
  - a record that cannot be read
  - an earlier record matching the text, which passes
  - a `.feature` outside `hand_built`, which is ignored
  - an empty `hand_built`, which gives `[]`
- **FR-204, new.** The gate on the other ways a run gets its base, parametrised:
  - **A queued request whose feature changes on main before it starts.** The feature is signed off first, because a request is gated when it is made. `start_next` ends it needs-me, with a reason naming the feature and ending "abandon it and request again".
  - **An approved, unbuilt run that ended needs-me, after main gained an unsigned feature.** `operations.resume` raises `Refused` naming it. The run is still needs-me, with `base_commit` unchanged.
- **FR-125, guard.** An approval whose new head's `.factory.toml` cannot be read gives `Refused`, not a traceback. This is the existing refusal in `resolved_workflow`, which the gate must not break. The gate does not add it.
- **FR-204, guard.** A codebase made by `init_target` with no feature files is requested and approved to acceptance, as the canary's codebase is.
- **FR-203, new.** The CLI round trip through `factory.cli`:
  - `factory scenarios` prints the Markdown on stdout and the sign-off command with the fingerprint on stderr
  - `factory sign-off` with that fingerprint commits the record
  - giving both `--shown` and `--before-records` is refused

###### `tests/test_workspace.py` (guard)
The existing tests of `Workspace.commit_only` stay unchanged and pin the move to module level.

###### Existing tests whose scratch codebase holds a hand-built feature and requests a run (guards)
An example is `tests/test_cycle.py`'s `test_the_final_review_is_given_the_hand_built_list_to_find_the_operators_scenarios_among`.
- Each gets a matching record from one new helper in `tests/conftest.py`, `signed_off(files) -> dict`.
- The helper adds `x.sign-offs.json` beside each `.feature` in `files`, in FR-203's format, written literally. Its `blob` comes from `git hash-object --stdin` on the file's bytes, so it follows the repository's object format.
- What these tests assert does not change.
- The test writer finds the others by searching for scratch `.feature` files in tests that reach `operations.request`.

##### Docs (documenter)
- `docs/manual.md`, under "A run, start to finish":
  - how scenarios are shown and signed off (the two commands), run from the codebase's main checkout, not from a run's worktree, so the sign-off is committed on the line the gate reads (`head_of` reads the codebase's HEAD)
  - the refusal at request, at a queued start (abandon and request again), at approval and at resume
  - recording older features once
- `CHANGELOG.md`: one entry.

##### Backlog (architect only)
The architect closes the sign-off half of this entry: "The operator, 2026-12-23: \"one scenario per run. small steps that can be confirmed matching the executable spec\", and \"the operator needs to sign off on the scenario/feature\"." Change (1), "scenarios a dialogue drafts are shown to the operator on their own and wait for sign-off before they are committed and the plan approved", moves to `docs/backlog-done.md`, naming run 291. Change (2), building scenario by scenario, stays open.

The architect also adds these as later tidies:
- `checks._feature_files` should call `sign_offs.is_operators` (hand-built: the orchestrator).
- The gate's calls in `operations.py` are not hand-built.
- A `hand_built` entry naming a single `.feature` file leaves its record unprotected.
- Taking off a `@wip` tag needs a new sign-off.
- Only English Gherkin keywords are read.
- `sign_offs.unsigned` makes two git reads per feature per check; `git cat-file --batch` is the remedy if it is ever slow.
- A codebase that moves to SHA-256 objects must sign every feature off again.

##### Left for the orchestrator at merge (by hand)
1. Add `"factory/sign_offs.py",  # the sign-off gate (FR-204)` to `.factory.toml`'s `hand_built`. The ask's standing ruling is that the factory's gates and guards are hand-built. This is done after merge, because the builder writes the file.
2. Right after the merge, and before any other factory command, the orchestrator (not the operator) records every older feature on each gated codebase once, as the orchestrator answered Q864 on 2026-12-24.
   - Here, that is all 23 `features/*.feature`, each with `factory sign-off <feature> --target . --before-records <date agreed> [--ruling "<words>"]`, run from the main checkout. `signing-off-scenarios.feature` is recorded with 2026-12-24 and "Yes".
   - Likewise on the other codebases FR-192 reads.
   - Nothing can start in between: these commands do not move the queue, and no other factory command runs until the records are in.
3. Any run left needs-me from before the merge that had already built something would carry on from a base the gate never checked. The orchestrator abandons each such run and requests it again, so the operator's "build should stop if there's no sign off" holds for it too. An unbuilt one restarts through the gate on resume.
4. Mark the change record as built.

##### How the ideals and the constitution are followed
There are three layers:
- **Data:** `workspace`, which holds the git reads and writes (object ids, `committed_files`, `commit_only`).
- **Control:** `operations`, which returns data only (S5), and `sign_offs`, a named layer inside control that holds only the rule and the record's format.
- **Presentation:** `feature_markdown` and `cli`.

The tests are parametrised tables. There is no new dependency.

### Notes taken into the plan, when it was agreed

- Note 1, the architect: tests/test_sign_offs.py, the FR-203 'never move the queue' test: the request is gated when it is made, so the sign_off_earlier case needs its own feature with no record, committed onto the scratch main with git after the request is queued (for example in the same step as the direct git merge); say this in the plan so the test writer does not find the request refused in setup.
- Note 2, the architect: tests/test_sign_offs.py, the same test: assert that the queued run has neither started nor ended (no checkout, no outcome), not only that it is in records.queued, so the planted break is caught by a direct assertion whether it starts the run or ends it needs-me.
- Note 4, the plan check: tests/test_sign_offs.py, the queue test's sign_off_earlier case: sign_off_earlier succeeds only on a committed feature with no record, and a request is refused when made while such a feature exists. So the setup should commit that feature with git only after the request is queued (after the merge is fine). With that order a planted _catch_up ends the queued request needs-me at the new head, and the test still catches it. The sign_off case can likewise write its feature after queuing.

### The estimate

Six steps (test writer, builder, documenter, architect, reviews). The change is middling in size: three new modules of about 60, 50 and 40 lines, about 40 lines across operations.py, workspace.py and cli.py, three requirements, and about 300 lines of parametrised tests plus record helpers in existing tests. Expect about 80 to 100 minutes of steps and $28 to $35, close to run 289 (85 minutes, $30.97).

Beside it, from the factory's own records, the last 5 runs of this kind on this codebase that were accepted:

- Run 289 (accepted, 2026-12-24): 85 minutes of steps, $30.97
- Run 270 (accepted, 2026-12-21): 68 minutes of steps, $19.84
- Run 267 (accepted, 2026-12-20): 32 minutes of steps, $6.76
- Run 265 (accepted, 2026-12-20): 72 minutes of steps, $14.70
- Run 261 (accepted, 2026-12-19): 94 minutes of steps, $25.03

### Notes raised on this plan, not taken into it

Notes never hold the dialogue open; the plan above is what is built. Take any into the plan by its number when you agree: factory agree --take <number>.

- Note 3, the plan check: Verified from the code: _holding (operations.py:275) reads workspace.is_merged, which is `git merge-base --is-ancestor <branch> HEAD` (workspace.py:323-330). After a plain `git merge` of the accepted run's branch nothing holds the line, so a _catch_up planted in sign_off or sign_off_earlier would reach start_next (operations.py:298) and either start the queued request or end it needs-me. Either way it leaves records.queued and the queue test fails, as it should.
- Note 5, the plan check: Verified from the code: factory/cli.py does not call _catch_up or open the store on its own (its only mention is the --read-only help), so the two new commands keep Q864's rule as long as the operations do.
- Note 6, the plan check: Approve restarts only a dialogue run (operations.py:366-372). A plain or spec kit run approved after main moves builds on its base, which was checked when it was set. The plan says this ('builds on a base that was already gated'), and change record item 3 is met for what is built, so it is not raised.

## How it follows the ideals

- Well-defined layers: git reads and writes live in workspace (data), the rule and record format in sign_offs (a named layer inside control), operations returns data only, and the Markdown is made only by feature_markdown and cli (presentation).
- Readable code: each new module holds one public idea with plain named steps, and refusals are spelled out case by case rather than compressed.
- Language paradigms: plain Python functions, json and subprocess through the existing proc layer, with no ported idioms.
- Parametrised tests: every rule with variations (renderer cases, refusals, the gate's paths, the queue's two operations, exact fingerprints) is one test with a table of cases.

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
| dialogue_analyst | 4 | passed |
| dialogue_planner | 4 | passed |
| dialogue_architect | 4 | passed |
| dialogue_check | 4 | passed |
| baseline | 1 | passed |
| write_tests | 1 | passed |
| red | 1 | check: scenarios_bound (these scenarios of the operator's have no test that runs them: features/signing-off-scenarios.feature: Scenarios are shown as Markdown made from their files…) |
| write_tests | 2 | passed |
| red | 2 | passed |
| build | 1 | passed |
| test | 1 | check: tests_pass (failed: tests.test_cli::test_the_command_line_reaches_nothing_but_operations) |
| build | 2 | passed |
| test | 2 | passed |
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

- Every part of the request and the approved plan is built: the two commands, the record beside each feature, the fingerprint from git's object ids, the earlier sign-off recorded once, the gate at a request, at a queued start and at every restart onto a moved head, the queue left alone by the sign-off commands (as the orchestrator answered for Q864), FR-202 to FR-204, the CLI contract, the manual, the changelog and the backlog bookkeeping.
- Every Then step of features/signing-off-scenarios.feature asserts what its sentence claims. The record step checks the object id, the Markdown shown, the words and an ISO time. The commit step checks both files, the tomfactory author and a clean tree. The refusal step checks the feature and its reason, and for approval that the run still waits on its base and checkout. 'It builds' checks the run was accepted.
- factory/operations.py now has a public as_shown that returns Markdown. This breaks constitution S5 ('An operation MUST NOT return output tied to one medium') and makes untrue the operations module's own docstring, 'Every operation returns plain data'. That file is outside the documenter's paths, so it is for the orchestrator. The plan caused it: it had cli.py import the renderer, which the existing FR-038 test forbids. Decide at merge whether cli.py may import presentation modules (a change to that test) or whether as_shown becomes private and is called only by sign_off.
- An outline's <name> placeholders are passed into the Markdown as they are, and many Markdown viewers hide them as HTML tags, so the operator could sign off steps whose placeholders they never saw. The plan did not ask for escaping; the architect logged it as a backlog warning. Worth taking up soon, because it touches what 'shown' means in the record.
- Left for the orchestrator at merge, as the plan says: add factory/sign_offs.py to .factory.toml's hand_built; record every older feature once with --before-records before any other factory command; abandon and re-request any needs-me run that had already built something; mark the change record as built.
- No doc under docs/, CHANGELOG.md or README.md was made untrue that I could find.

## Sprint review

For the operator at merge: what to take into the next request.

### Unbuilt

- none

### Requirement changes proposed

- none

### Ideals reported broken

- Constitution S5 (Presentation Is Described, Not Bound to a Medium): operations.as_shown is a public function in the operations module that returns Markdown. It was forced by the plan's conflict with the existing FR-038 test that cli.py imports only operations.

### Implementation details

- The command line does not import factory/feature_markdown.py as the plan said. It calls a new public function in operations, as_shown, which calls the renderer. The plan's design would have failed the existing test tests/test_cli.py:104, which allows cli.py to import only operations.
- factory sign-off refuses more mixtures of its two forms than the plan listed: words given with --before-records, and --ruling given with --shown. The plan named only giving both forms or neither.
- sign_off_earlier refuses an existing record found either in the working tree or at HEAD; the plan said only 'a record already exists'.
- docs/backlog-done.md names the run by its ref, 20261225-013454-signing-off-scenarios-2, not as 'run 291'.

### Architect's warnings

- factory/feature_markdown.py copies an outline's <name> placeholders into the Markdown unescaped, so a CommonMark viewer hides them as HTML tags and the operator can sign off steps whose placeholders they never saw; escape <, >, * and _ or show steps as code.

### Architect's suggestions

- factory/operations.py sign_off and sign_off_earlier spell the record's entry keys and time format while factory/sign_offs.py holds the rest of FR-203's format; give sign_offs the two entry builders so the format has one home inside the hand-built gate.
- factory/operations.py as_shown is a public operation returning Markdown, which makes control import presentation; let cli call the renderer directly as presentation may, or say why FR-038 forbids that.
- factory/operations.py start_next and _restart_if_moved each spell '; abandon it and request again'; give the remedy one constant.
- tests/conftest.py signed_off and tests/test_sign_offs.py respell sign_offs.record_path; call it instead.
- tests/test_signing_off_scenarios.py imports codebase, written, signed and the texts from tests.test_sign_offs; move them to tests/conftest.py alongside the backlogged start move.

## What changed

The operator now signs off a codebase's feature files before a run builds on them. `factory scenarios <feature>` prints a feature as Markdown for relaying, and `factory sign-off` records the operator's words and what was shown in `x.sign-offs.json` beside the feature, committed with it as tomfactory. A run is refused while a feature under the codebase's `hand_built` is not signed off as it stands. That covers a request, a queued request's start (which ends needing you, so you abandon it and request again), and an approval or resume that restarts from a moved head. Features agreed before records existed are recorded once with `--before-records`. Neither command moves the queue. This entry records what changed in the manual and changelog: the new sign-off section and the refusal wording in the resume, queue and operator-scenario passages, plus the changelog entry. The test figures are the factory's measurements: 1633 passed, 67 skipped, 5 deselected, 2 warnings; 386 lines of tests added against a budget of 300, 3 lines removed or rewritten, no test file deleted; coverage not measured. The architect's backlog files and the specs were left as the diff has them.

## Smells

Measured by the factory and reported, never a reason a step went back: tidy them at merge or in a later tidy.

- write_tests (attempt 1), tests_within_budget: the tests added 375 lines; this codebase's budget for one run is 300, so they may not be proportionate
- write_tests (attempt 2), tests_within_budget: the tests added 378 lines; this codebase's budget for one run is 300, so they may not be proportionate
- build (attempt 1), lines_within_length: these added lines are longer than this codebase's 120, counting indentation: specs/001-near-loop-factory/contracts/cli.md:12 (628), specs/001-near-loop-factory/contracts/cli.md:15 (327), specs/001-near-loop-factory/contracts/cli.md:19 (432), specs/001-near-loop-factory/contracts/cli.md:21 (291), specs/001-near-loop-factory/contracts/cli.md:22 (459), specs/001-near-loop-factory/contracts/cli.md:26 (274), specs/001-near-loop-factory/spec.md:436 (1052), specs/001-near-loop-factory/spec.md:437 (1633), specs/001-near-loop-factory/spec.md:438 (1120)

## What the factory measured

- The tests after the build, as the factory ran them (test, attempt 2): passed. The test command's last line: `1633 passed, 67 skipped, 5 deselected, 2 warnings in 452.50s (0:07:32)`
- Lines of tests this run added: 386; the codebase's budget for one run: 300, so over it.
- Lines of tests this run removed or rewrote: 3; test files deleted: none. A test cut removes lines: none were cut only if this is 0.
- Smells found: write_tests (attempt 1), tests_within_budget: the tests added 375 lines; this codebase's budget for one run is 300, so they may not be proportionate; write_tests (attempt 2), tests_within_budget: the tests added 378 lines; this codebase's budget for one run is 300, so they may not be proportionate; build (attempt 1), lines_within_length: these added lines are longer than this codebase's 120, counting indentation: specs/001-near-loop-factory/contracts/cli.md:12 (628), specs/001-near-loop-factory/contracts/cli.md:15 (327), specs/001-near-loop-factory/contracts/cli.md:19 (432), specs/001-near-loop-factory/contracts/cli.md:21 (291), specs/001-near-loop-factory/contracts/cli.md:22 (459), specs/001-near-loop-factory/contracts/cli.md:26 (274), specs/001-near-loop-factory/spec.md:436 (1052), specs/001-near-loop-factory/spec.md:437 (1633), specs/001-near-loop-factory/spec.md:438 (1120)
- Coverage: not measured on this codebase.

## The tests before and after the build

### Before the build

```text
...............................................FFFFFFFFFFFFFFFFFFFFFFFFF [ 78%]
FFFFFFFFFFF..FFFFFFF                                                     [100%]
=================================== FAILURES ===================================
_____ test_a_feature_is_shown_as_markdown_made_from_its_lines[background] ______

text = 'Feature: F\n  Background:\n    Given a base\n'
shown = ['# F', '**Background**', '- Given a base'], hidden = []

    @pytest.mark.fr("FR-202")
    @pytest.mark.parametrize("text, shown, hidden", [
        ("Feature: F\n  Background:\n    Given a base\n", ["# F", "**Background**", "- Given a base"], []),
        ("Feature: F\n  Rule: R\n    Scenario: S\n      Then t\n", ["## R", "**1. S**", "- Then t"], []),
        ("Feature: F\n  Scenario: S\n    Given these\n      | a | b |\n", ["- Given these", "  - a | b"], []),
        ('Feature: F\n  Scenario: S\n    Given a text\n      """\n      hello\n      """\n', ["  > hello"], []),
        ("Feature: F\n  @slow @web\n  Scenario: S\n    Then t\n", ["**1. S** _@slow @web_"], []),
        ("Feature: F\n  Scenario Outline: S\n    Then <x>\n    @edge\n    Examples: Few\n      | x |\n      | 1 |\n",
         ["Examples: Few _@edge_", "- x: 1"], []),
        ("Feature: F\n  Scenario: A\n    Then a\n  Rule: R\n    Scenario: B\n      Then b\n", ["**2. B**"], []),
        ("# secret\nFeature: F\n  # hidden\n  Scenario: S\n    Then t\n", ["# F", "**1. S**"], ["secret", "hidden"]),
    ], ids=["background", "rule", "step table", "doc string", "tags on a scenario", "tags on examples",
            "numbered across a rule", "comment"])
    def test_a_feature_is_shown_as_markdown_made_from_its_lines(text, shown, hidden):
>       from factory import feature_markdown
E       ImportError: cannot import name 'feature_markdown' from 'factory' (/home/twillis/.tomfactory/workspaces/291/factory/__init__.py)

tests/test_sign_offs.py:64: ImportError
________ test_a_feature_is_shown_as_markdown_made_from_its_lines[rule] _________

text = 'Feature: F\n  Rule: R\n    Scenario: S\n      Then t\n'
shown = ['## R', '**1. S**', '- Then t'], hidden = []

    @pytest.mark.fr("FR-202")
    @pytest.mark.parametrize("text, shown, hidden", [
        ("Feature: F\n  Background:\n    Given a base\n", ["# F", "**Background**", "- Given a base"], []),
        ("Feature: F\n  Rule: R\n    Scenario: S\n      Then t\n", ["## R", "**1. S**", "- Then t"], []),
        ("Feature: F\n  Scenario: S\n    Given these\n      | a | b |\n", ["- Given these", "  - a | b"], []),
        ('Feature: F\n  Scenario: S\n    Given a text\n      """\n      hello\n      """\n', ["  > hello"], []),
        ("Feature: F\n  @slow @web\n  Scenario: S\n    Then t\n", ["**1. S** _@slow @web_"], []),
        ("Feature: F\n  Scenario Outline: S\n    Then <x>\n    @edge\n    Examples: Few\n      | x |\n      | 1 |\n",
         ["Examples: Few _@edge_", "- x: 1"], []),
        ("Feature: F\n  Scenario: A\n    Then a\n  Rule: R\n    Scenario: B\n      Then b\n", ["**2. B**"], []),
        ("# secret\nFeature: F\n  # hidden\n  Scenario: S\n    Then t\n", ["# F", "**1. S**"], ["secret", "hidden"]),
    ], ids=["background", "rule", "step table", "doc string", "tags on a scenario", "tags on examples",
            "numbered across a rule", "comment"])
    def test_a_feature_is_shown_as_markdown_made_from_its_lines(text, shown, hidden):
>       from factory import feature_markdown
E       ImportError: cannot import name 'feature_markdown' from 'factory' (/home/twillis/.tomfactory/workspaces/291/factory/__init__.py)

tests/test_sign_offs.py:64: ImportError
_____ test_a_feature_is_shown_as_markdown_made_from_its_lines[step table] ______

text = 'Feature: F\n  Scenario: S\n    Given these\n      | a | b |\n'
shown = ['- Given these', '  - a | b'], hidden = []

    @pytest.mark.fr("FR-202")
    @pytest.mark.parametrize("text, shown, hidden", [
        ("Feature: F\n  Background:\n    Given a base\n", ["# F", "**Background**", "- Given a base"], []),
        ("Feature: F\n  Rule: R\n    Scenario: S\n      Then t\n", ["## R", "**1. S**", "- Then t"], []),
        ("Feature: F\n  Scenario: S\n    Given these\n      | a | b |\n", ["- Given these", "  - a | b"], []),
        ('Feature: F\n  Scenario: S\n    Given a text\n      """\n      hello\n      """\n', ["  > hello"], []),
        ("Feature: F\n  @slow @web\n  Scenario: S\n    Then t\n", ["**1. S** _@slow @web_"], []),
        ("Feature: F\n  Scenario Outline: S\n    Then <x>\n    @edge\n    Examples: Few\n      | x |\n      | 1 |\n",
         ["Examples: Few _@edge_", "- x: 1"], []),
        ("Feature: F\n  Scenario: A\n    Then a\n  Rule: R\n    Scenario: B\n      Then b\n", ["**2. B**"], []),
        ("# secret\nFeature: F\n  # hidden\n  Scenario: S\n    Then t\n", ["# F", "**1. S**"], ["secret", "hidden"]),
    ], ids=["background", "rule", "step table", "doc string", "tags on a scenario", "tags on examples",
            "numbered across a rule", "comment"])
    def test_a_feature_is_shown_as_markdown_made_from_its_lines(text, shown, hidden):
>       from factory import feature_markdown
E       ImportError: cannot import name 'feature_markdown' from 'factory' (/home/twillis/.tomfactory/workspaces/291/factory/__init__.py)

tests/test_sign_offs.py:64: ImportError
_____ test_a_feature_is_shown_as_markdown_made_from_its_lines[doc string] ______

text = 'Feature: F\n  Scenario: S\n    Given a text\n      """\n      hello\n      """\n'
shown = ['  > hello'], hidden = []

    @pytest.mark.fr("FR-202")
    @pytest.mark.parametrize("text, shown, hidden", [
        ("Feature: F\n  Background:\n    Given a base\n", ["# F", "**Background**", "- Given a base"], []),
        ("Feature: F\n  Rule: R\n    Scenario: S\n      Then t\n", ["## R", "**1. S**", "- Then t"], []),
        ("Feature: F\n  Scenario: S\n    Given these\n      | a | b |\n", ["- Given these", "  - a | b"], []),
        ('Feature: F\n  Scenario: S\n    Given a text\n      """\n      hello\n      """\n', ["  > hello"], []),
        ("Feature: F\n  @slow @web\n  Scenario: S\n    Then t\n", ["**1. S** _@slow @web_"], []),
        ("Feature: F\n  Scenario Outline: S\n    Then <x>\n    @edge\n    Examples: Few\n      | x |\n      | 1 |\n",
         ["Examples: Few _@edge_", "- x: 1"], []),
        ("Feature: F\n  Scenario: A\n    Then a\n  Rule: R\n    Scenario: B\n      Then b\n", ["**2. B**"], []),
        ("# secret\nFeature: F\n  # hidden\n  Scenario: S\n    Then t\n", ["# F", "**1. S**"], ["secret", "hidden"]),
    ], ids=["background", "rule", "step table", "doc string", "tags on a scenario", "tags on examples",
            "numbered across a rul
… 950 lines left out …
     with pytest.raises(Refused) as refused:     # the refusal itself, not only that the run still waits (run 290)
             ^^^^^^^^^^^^^^^^^^^^^^
E       Failed: DID NOT RAISE Refused

tests/test_signing_off_scenarios.py:92: Failed
_ test_a_run_whose_scenarios_are_not_signed_off_does_not_build[changed since it was signed off-approved] _

fixturefunc = <function _a_run at 0x711972cd8f60>
request = <FixtureRequest for <Function test_a_run_whose_scenarios_are_not_signed_off_does_not_build[changed since it was signed off-approved]>>
kwargs = {'moment': 'approved', 'ctx': {'state': 'changed since it was signed off', 'run': {'id': 1, 'request': 'Add a greeting...d more times than scripted: # Task: re-check an agreed plan against the codebase as it is now\n\nThe plan belo')], ...}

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
tests/test_signing_off_scenarios.py:93: in _a_run
    operations.approve(ctx["run"].id) if moment == "approved" else operations.request("Add a greeting", target)
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
factory/operations.py:378: in approve
    return _carry_on(store, run, "approve", moved)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
factory/operations.py:355: in _carry_on
    return _launch_at(store, run, then.step)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
factory/operations.py:144: in _launch_at
    launch(store, run, _state_at(run, step), step)
tests/conftest.py:210: in launcher
    carrier.advance(store, run.id, adapter=fake)
factory/carrier.py:83: in advance
    carry(store, run_id, adapter, personas_dir, prompts_dir)
factory/carrier.py:107: in carry
    graph.invoke(_entering(graph, thread, at), thread)
.venv/lib/python3.14/site-packages/langgraph/pregel/main.py:4023: in invoke
    for chunk in self.stream(
.venv/lib/python3.14/site-packages/langgraph/pregel/main.py:3080: in stream
    for _ in runner.tick(
.venv/lib/python3.14/site-packages/langgraph/pregel/_runner.py:215: in tick
    run_with_retry(
.venv/lib/python3.14/site-packages/langgraph/pregel/_retry.py:626: in run_with_retry
    return task.proc.invoke(task.input, config)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
.venv/lib/python3.14/site-packages/langgraph/_internal/_runnable.py:788: in invoke
    input = context.run(step.invoke, input, config, **kwargs)
            ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
.venv/lib/python3.14/site-packages/langgraph/_internal/_runnable.py:476: in invoke
    ret = self.func(*args, **kwargs)
          ^^^^^^^^^^^^^^^^^^^^^^^^^^
factory/carrier.py:189: in _step
    result, envelope = carried.run_step(run, step)
                       ^^^^^^^^^^^^^^^^^^^^^^^^^^^
factory/carrier.py:53: in run_step
    return driver.run_step(self.store, run, step, self.checkout, self.settings, self.adapter,
factory/driver.py:82: in run_step
    reply = execute(doing, asked, adapter, personas_dir) if step.kind == "agent" else None
            ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
factory/driver.py:330: in execute
    reply = adapter(persona=(personas_dir / f"{doing.step.persona}.md").read_text(), prompt=asked,
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

self = <tests.fake_agent.FakeAgent object at 0x7119635d9070>
persona = '# Reviewer: Hesper Nakagawa, Assayer\n\n## Expertise\n\nYou are Hesper Nakagawa. You learned from every audit, inspec... the break and however good the rest.\n- Reject for taste. A reason must point at the request, the plan or an ideal.\n'
prompt = "# Task: re-check an agreed plan against the codebase as it is now\n\nThe plan below was agreed with the asker in a di...unclear, contradictory or slow in what\nyou were given). It goes to the sprint's retro. Leave it out if nothing did.\n"
cwd = PosixPath('/tmp/pytest-of-twillis/pytest-0/test_a_run_whose_scenarios_are3/home/workspaces/1')
capabilities = 'read', timeout = 900
on_event = <bound method Doing.emit of Doing(store=<factory.store.Gateway object at 0x71197024a890>, run={'id': 1, 'request': 'Ad...s/5.stderr' mode='a' encoding='UTF-8'>, grade='standard', effort='medium', standing=None, built_on=None, outcome=None)>
raw_sink = <function Files.raw_sink.<locals>.sink at 0x711972d7d850>
stderr_file = <_io.TextIOWrapper name='/tmp/pytest-of-twillis/pytest-0/test_a_run_whose_scenarios_are3/home/runs/1/steps/5.stderr' mode='a' encoding='UTF-8'>
on_child = <bound method Doing.on_child of Doing(store=<factory.store.Gateway object at 0x71197024a890>, run={'id': 1, 'request':...s/5.stderr' mode='a' encoding='UTF-8'>, grade='standard', effort='medium', standing=None, built_on=None, outcome=None)>
model = 'standard', effort = 'medium'

    def __call__(self, persona, prompt, cwd, capabilities, timeout, on_event, raw_sink,
                 stderr_file, on_child=None, model=None, effort=None):
        call = {"persona": persona, "prompt": prompt, "cwd": str(cwd), "capabilities": capabilities,
                "timeout": timeout, "model": model, "effort": effort}
        self.calls.append(call)
>       assert self.script, f"the fake agent was called more times than scripted: {call['prompt'][:80]}"
               ^^^^^^^^^^^
E       AssertionError: the fake agent was called more times than scripted: # Task: re-check an agreed plan against the codebase as it is now
E       
E       The plan belo
E       During task with name 'recheck_plan' and id 'ef575095-2efa-ba70-2bca-e1c60e38a6b8'

tests/fake_agent.py:45: AssertionError
________ test_a_run_whose_scenarios_are_all_signed_off_builds_as_before ________

fixturefunc = <function _all_signed at 0x711972cd9380>
request = <FixtureRequest for <Function test_a_run_whose_scenarios_are_all_signed_off_builds_as_before>>
kwargs = {'ctx': {'target': PosixPath('/tmp/pytest-of-twillis/pytest-0/test_a_run_whose_scenarios_are4/target')}, 'tmp_path': PosixPath('/tmp/pytest-of-twillis/pytest-0/test_a_run_whose_scenarios_are4')}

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

ctx = {'target': PosixPath('/tmp/pytest-of-twillis/pytest-0/test_a_run_whose_scenarios_are4/target')}
tmp_path = PosixPath('/tmp/pytest-of-twillis/pytest-0/test_a_run_whose_scenarios_are4')

    @given("a codebase whose every feature is signed off as it stands")
    def _all_signed(ctx, tmp_path):
        target = ctx["target"] = written(codebase(tmp_path), {F: GREET, "features/part.feature": CHANGED})
        for name in (F, "features/part.feature"):
>           operations.sign_off(name, target, "Yes", operations.scenarios(name, target)["fingerprint"])
            ^^^^^^^^^^^^^^^^^^^
E           AttributeError: module 'factory.operations' has no attribute 'sign_off'

tests/test_signing_off_scenarios.py:114: AttributeError
- generated json file: /home/twillis/.tomfactory/workspaces/291/scenario-report.json -
=========================== short test summary info ============================
FAILED tests/test_sign_offs.py::test_a_feature_is_shown_as_markdown_made_from_its_lines[background]
FAILED tests/test_sign_offs.py::test_a_feature_is_shown_as_markdown_made_from_its_lines[rule]
FAILED tests/test_sign_offs.py::test_a_feature_is_shown_as_markdown_made_from_its_lines[step table]
FAILED tests/test_sign_offs.py::test_a_feature_is_shown_as_markdown_made_from_its_lines[doc string]
FAILED tests/test_sign_offs.py::test_a_feature_is_shown_as_markdown_made_from_its_lines[tags on a scenario]
FAILED tests/test_sign_offs.py::test_a_feature_is_shown_as_markdown_made_from_its_lines[tags on examples]
FAILED tests/test_sign_offs.py::test_a_feature_is_shown_as_markdown_made_from_its_lines[numbered across a rule]
FAILED tests/test_sign_offs.py::test_a_feature_is_shown_as_markdown_made_from_its_lines[comment]
FAILED tests/test_sign_offs.py::test_a_feature_is_given_as_its_text_and_fingerprint_and_anything_else_is_refused[data, not markdown]
FAILED tests/test_sign_offs.py::test_a_feature_is_given_as_its_text_and_fingerprint_and_anything_else_is_refused[missing]
FAILED tests/test_sign_offs.py::test_a_feature_is_given_as_its_text_and_fingerprint_and_anything_else_is_refused[not a feature]
FAILED tests/test_sign_offs.py::test_a_sign_off_is_refused_committing_nothing[missing]
FAILED tests/test_sign_offs.py::test_a_sign_off_is_refused_committing_nothing[outside hand_built]
FAILED tests/test_sign_offs.py::test_a_sign_off_is_refused_committing_nothing[no words]
FAILED tests/test_sign_offs.py::test_a_sign_off_is_refused_committing_nothing[changed since shown]
FAILED tests/test_sign_offs.py::test_a_sign_off_is_refused_committing_nothing[unreadable record]
FAILED tests/test_sign_offs.py::test_the_fingerprint_is_of_the_files_exact_bytes_so_the_gate_reads_it_signed_off[no last newline]
FAILED tests/test_sign_offs.py::test_the_fingerprint_is_of_the_files_exact_bytes_so_the_gate_reads_it_signed_off[crlf]
FAILED tests/test_sign_offs.py::test_a_feature_agreed_before_records_were_kept_is_recorded_claiming_nothing_shown[Yes]
FAILED tests/test_sign_offs.py::test_a_feature_agreed_before_records_were_kept_is_recorded_claiming_nothing_shown[None]
FAILED tests/test_sign_offs.py::test_an_earlier_sign_off_is_refused_recording_nothing[already recorded]
FAILED tests/test_sign_offs.py::test_an_earlier_sign_off_is_refused_recording_nothing[bad date]
FAILED tests/test_sign_offs.py::test_an_earlier_sign_off_is_refused_recording_nothing[not committed]
FAILED tests/test_sign_offs.py::test_an_earlier_sign_off_is_refused_recording_nothing[differs from head]
FAILED tests/test_sign_offs.py::test_an_earlier_sign_off_is_refused_recording_nothing[outside hand_built]
FAILED tests/test_sign_offs.py::test_the_sign_off_operations_never_move_the_queue[sign_off]
FAILED tests/test_sign_offs.py::test_the_sign_off_operations_never_move_the_queue[sign_off_earlier]
FAILED tests/test_sign_offs.py::test_the_commands_show_a_feature_and_record_its_sign_off
FAILED tests/test_sign_offs.py::test_what_is_not_signed_off_at_a_commit[never]
FAILED tests/test_sign_offs.py::test_what_is_not_signed_off_at_a_commit[changed]
FAILED tests/test_sign_offs.py::test_what_is_not_signed_off_at_a_commit[unreadable record]
FAILED tests/test_sign_offs.py::test_what_is_not_signed_off_at_a_commit[earlier, matching]
FAILED tests/test_sign_offs.py::test_what_is_not_signed_off_at_a_commit[outside hand_built]
FAILED tests/test_sign_offs.py::test_what_is_not_signed_off_at_a_commit[no hand_built]
FAILED tests/test_sign_offs.py::test_a_run_given_a_base_whose_feature_is_not_signed_off_ends_needing_the_operator[queued start]
FAILED tests/test_sign_offs.py::test_a_run_given_a_base_whose_feature_is_not_signed_off_ends_needing_the_operator[resume]
FAILED tests/test_signing_off_scenarios.py::test_scenarios_are_shown_as_markdown_made_from_their_files
FAILED tests/test_signing_off_scenarios.py::test_a_signoff_is_recorded_beside_the_scenarios
FAILED tests/test_signing_off_scenarios.py::test_a_run_whose_scenarios_are_not_signed_off_does_not_build[that was never signed off-requested]
FAILED tests/test_signing_off_scenarios.py::test_a_run_whose_scenarios_are_not_signed_off_does_not_build[that was never signed off-approved]
FAILED tests/test_signing_off_scenarios.py::test_a_run_whose_scenarios_are_not_signed_off_does_not_build[changed since it was signed off-requested]
FAILED tests/test_signing_off_scenarios.py::test_a_run_whose_scenarios_are_not_signed_off_does_not_build[changed since it was signed off-approved]
FAILED tests/test_signing_off_scenarios.py::test_a_run_whose_scenarios_are_all_signed_off_builds_as_before
43 failed, 49 passed in 65.08s (0:01:05)
```

### After the build

```text
........................................................................ [  4%]
........................................................................ [  8%]
........................................................................ [ 12%]
........................................................................ [ 16%]
........................................................................ [ 21%]
........................................................................ [ 25%]
........................................................................ [ 29%]
........................................................................ [ 33%]
........................................................................ [ 38%]
........................................................................ [ 42%]
........................................................................ [ 46%]
.............ssss....................................sssssssssssssssssss [ 50%]
ssssssssssssssssssss.................................................... [ 55%]
...ssssssssssssssssssssssss............................................. [ 59%]
........................................................................ [ 63%]
........................................................................ [ 67%]
........................................................................ [ 72%]
........................................................................ [ 76%]
........................................................................ [ 80%]
........................................................................ [ 84%]
........................................................................ [ 88%]
........................................................................ [ 93%]
........................................................................ [ 97%]
............................................                             [100%]
=============================== warnings summary ===============================
tests/test_own_code.py::test_the_factorys_own_code_is_measured_and_reported_never_failed
  /home/twillis/.tomfactory/workspaces/291/tests/test_own_code.py:37: UserWarning: The factory's own code, reported, not judged: 7305 non-blank lines; 10 of its 654 functions have a cognitive complexity over 15, the highest: factory/workflows.py:overridden (42), factory/engine.py:next_step (40), factory/operations.py:stages (32), factory/cli.py:print_run (28), factory/run_record.py:render (21), factory/checks.py:_checks_something (19), factory/agent.py:run_agent (18), factory/checks.py:envelope_valid (18), factory/run_record.py:step_message (18), factory/driver.py:validate (16)
    warnings.warn(f"The factory's own code, reported, not judged: {non_blank_lines()} non-blank lines; "

tests/workbench/test_a_runs_cost_at_a_glance.py::test_a_runs_total_cost_is_among_its_first_facts
  /home/twillis/.tomfactory/workspaces/291/.venv/lib/python3.14/site-packages/_pytest/fixtures.py:1392: PytestRemovedIn10Warning: Session-scoped fixtures defined as instance methods are deprecated.
  Instance attributes set in the 'base_url' fixture will NOT be visible to test methods,
  as each test gets a new instance while the fixture runs only once per class.
  Use a @classmethod decorator below @pytest.fixture and set attributes on cls instead.
  See https://docs.pytest.org/en/stable/deprecations.html#class-scoped-fixture-as-instance-method
    fixturefunc = resolve_fixture_function(fixturedef, request)

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
- generated json file: /home/twillis/.tomfactory/workspaces/291/scenario-report.json -
1633 passed, 67 skipped, 5 deselected, 2 warnings in 452.50s (0:07:32)
```

## Time and cost

| Step | Attempt | Model | Outcome | Minutes | Cost |
|------|---------|-------|---------|---------|------|
| dialogue_analyst | 1 | standard | passed | 0.7 | $0.31 |
| dialogue_planner | 1 | standard | passed | 6.2 | $1.94 |
| dialogue_architect | 1 | standard | passed | 1.6 | $0.65 |
| dialogue_check | 1 | standard | passed | 2.1 | $0.83 |
| dialogue_analyst | 2 | standard | passed | 0.2 | $0.12 |
| dialogue_planner | 2 | standard | passed | 2.3 | $0.69 |
| dialogue_architect | 2 | standard | passed | 0.9 | $0.41 |
| dialogue_check | 2 | standard | passed | 3.5 | $1.12 |
| dialogue_analyst | 3 | standard | passed | 0.1 | $0.13 |
| dialogue_planner | 3 | standard | passed | 1.8 | $0.52 |
| dialogue_architect | 3 | standard | passed | 0.3 | $0.29 |
| dialogue_check | 3 | standard | passed | 0.7 | $0.39 |
| dialogue_analyst | 4 | standard | passed | 0.1 | $0.14 |
| dialogue_planner | 4 | standard | passed | 1.5 | $0.52 |
| dialogue_architect | 4 | standard | passed | 0.5 | $0.29 |
| dialogue_check | 4 | standard | passed | 0.9 | $0.46 |
| baseline | 1 | - | passed | 7.5 | $0.00 |
| write_tests | 1 | standard | passed | 8.1 | $3.03 |
| red | 1 | - | check | 0.0 | $0.00 |
| write_tests | 2 | standard | passed | 6.7 | $2.77 |
| red | 2 | - | passed | 1.1 | $0.00 |
| build | 1 | standard | passed | 5.1 | $2.61 |
| test | 1 | - | check | 7.6 | $0.00 |
| build | 2 | standard | passed | 0.6 | $0.37 |
| test | 2 | - | passed | 7.6 | $0.00 |
| propose_breaks | 1 | standard | passed | 1.6 | $0.79 |
| try_breaks | 1 | - | passed | 2.6 | $0.00 |
| check_survivors | 1 | - | passed | 0.0 | $0.00 |
| check_scenario_breaks | 1 | - | passed | 0.0 | $0.00 |
| architecture_review | 1 | standard | passed | 1.1 | $0.81 |
| document | 1 | light | passed | 0.5 | $0.02 |
| converge | 1 | standard | passed | 1.0 | $0.74 |
| retro | 1 | light | passed | 1.3 | $0.02 |
| finish | 1 | - | passed | 0.0 | $0.00 |

Total: 75.9 minutes of steps, $19.97.
Waiting for the operator, and between steps: 26.7 minutes.
The dialogue's speakers: $8.81 in all, the sum of their rows above.

## Commits on the run's branch

- `47727f1 Plan: the operator signs off a codebase's scenarios before they are…`
- `2e54676 Tests: Tests for run 291's sign-off of scenarios. The glue binds all…`
- `5f5bf77 Build: Built the sign-off of scenarios: factory/feature_markdown.py…`
- `a907221 Backlog: A well-layered change: git's object id as the fingerprint, a…`
- `1922886 Docs: The operator now signs off a codebase's feature files before a…`
- `fe3e4fc Retro: The sign-off of scenarios built and converged at $19.95 over…`
