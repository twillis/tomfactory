# Change record: frictions from runs 151 to 168 (proposed 2026-12-02; items 1, 3, 7 and 10 to 16 built as FR-172, 2026-12-03; items 4, 5, 6, 8 and 9 built as FR-173, 2026-12-03; item 2 not built)

Proposed by the orchestrator, from the records of bttr_erp's runs 151 to 163 and bttr_realestate's runs 164 to 168.
Each is to be built test first when no run is open, or declined with its reason. Ordered by what each cost.

1. **A planner that sits on a correct blocking fix.** In runs 155 (12a), 158 (14b), 161 (7f) and 163 (12b) the
   architect or the plan check raised one concrete blocking point with its fix, and the planner neither took nor
   declined it for three rounds, until the factory asked the operator, who each time answered "take the point as
   written". Proposed: `prompts/dialogue_planner.md` and `personas/planner.md` say a blocking point that names its
   fix is taken in the next round or declined with a reason the plan check can read; and a point raised twice with
   no answer from the planner goes to the operator after two rounds, not three.
2. **A test defect that one mend does not settle ends the run.** Run 156 (7e): the test writer re-joined an expected
   string across lines and lost a space; the builder reported the test, one mend did not fix it, and a second report
   naming the same test is not mended again, so the builder spent its attempts and the run stopped as needs-me; the
   orchestrator restored the space by hand. Proposed: a report that names a test mended before, with a different
   failure message than at that mend, is mended once more (still at most two mends a run).
3. **Plan-check notes taken by the build though declined in the plan.** Runs 151 and 152: a note the plan listed as
   "not taken" was applied by the test writer, with nothing recording the decision. Proposed: the converge prompt
   lists, under implementation details, every declined note the build applied anyway (it now does so by chance).
4. **`factory watch` with no run follows the newest run, a queued one,** and so never ends while that run waits in the
   line: three such watchers sat for up to three hours on 2026-12-01. Proposed: with no run given, `watch` follows the
   run that holds the line.
5. **`factory answer` reads an answer holding `--`** (SQL comments) as options and refuses it. Proposed: the answer is
   taken after a `--` separator in the README's examples, and `answer --file` takes a single waiting question's answer
   as plain text, not only a batch.
6. **An abandoned run still shows "a question for you"** in `factory status` (run 166, after `factory abandon`).
   Proposed: an ended run's status is its outcome.
7. **The documenter on the light model wrote a stray file at the root** (run 154), which the guard undid, stopping the
   run as needs-me. The guard worked. Proposed only: the documenter's prompt names the paths it may write, so a stray
   file is rarer; no change to the guard.

8. **An embedded document's headings break the prompt's outline.** A step's prompt embeds the approved plan under
   `## The approved plan`, and the plan opens with its own `# <title>`, so the prompt's outline closes that section
   empty and the plan's sections stand beside it. The agents still read the whole text, but the viewer folds the
   prompt by headings and shows "The approved plan" as 22 bytes, with the plan after it (run 170, step 3089, asked by
   the operator). Proposed: when the factory embeds a document (plan, request, dialogue, record) in a prompt, it pushes
   the document's headings below the embedding section's level.

**Found later, 2026-12-02 and 03 (runs 178 to 181, and their retros):**

9. **`factory resume` restarts an unbuilt run on its old checkout.** Run 180 stopped at its baseline; main then moved
   (the fix it needed), and `resume` ran the baseline again on the old code. Approval already restarts an unbuilt run
   from main's head (FR-125). Proposed: resuming a run that has built nothing does the same.
10. **A planner that does not know approval restarts an unbuilt run from main.** Run 180's plan told the operator to
    merge main into the run's branch; doing so made approval refuse ("were built"). Proposed: the dialogue prompts say
    it, so no plan asks for it.
11. **Plans that make library claims nobody checked** (run 178: "`$sort` cannot be written as a keyword"; wrong, found
    at converge). Proposed: the plan check marks each claim about a library's behaviour verified (how) or unverified.
12. **An architect's planning note neither taken nor declined** (run 178's `_list_path` rename, back as backlog). The
    same shape as item 1. Proposed: with item 1, every blocking point and every note is taken or declined in one line.
13. **A documented claim with no test** (run 178: `page.tenant` None under `/ref`). Proposed: the test writer derives
    one test per behaviour the plan's docs section states.
14. **The build does not keep to the codebase's limits it is told of** (run 181: `verify` at complexity 41, a
    1,110-character spec line against 120). Proposed: the build prompt names `readability_limit` and `line_length`.
15. **The architect rewrote the whole backlog file to move closed entries** (run 181). Proposed: it appends to
    `backlog-done.md` and leaves the rest alone.
16. **A retro that misread a run's own measurements** (run 181's retro said converge rewrote tests; the factory's
    count of 0 was right). Proposed: the retro is told to trust the factory's measured figures over its own reading.

Not for a factory run: **a test defect mended once more** (item 2) lives in `tables.py`, hand-built, for the
operator's own hands. And for the orchestrator's playbook, not the factory: a request names the codebase's highest
requirement number, and pastes a carried-over plan in whole rather than naming it (run 181's retro).

Not proposed: cutting a gate. The full suite still runs at baseline and after the build; it now takes about two
minutes on bttr_erp because the target's own test command runs on eight workers (bttr_erp's `.factory.toml`, 2026-12-01),
which needed no factory change.

**Built, 2026-12-03:** items 1, 3, 7 and 10 to 16 by run 182 (FR-172); items 4, 5, 6, 8 and 9 by run 183 (FR-173),
both through the factory. **Deferred:** item 2. Telling "a different failure than at the last mend" apart needs each
test's failure message kept per defect report, which touches the records, the driver and `workflow.py` (hand-built):
a design, not a hand edit. It has cost one run (7e).
