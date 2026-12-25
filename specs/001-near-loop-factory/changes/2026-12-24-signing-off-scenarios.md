# Change record: the operator signs off a codebase's scenarios before they are built (built by run 291, merged 2026-12-25)

Proposed by the orchestrator, the first part of the scenario-workflow changes (the backlog's 2026-12-23 entries on
operator sign-off, one-scenario build steps and layered scenario glue), on the operator's words of 2026-12-24.

**How sign-off works today.** The orchestrator drafts a run's scenarios, relays them to the operator as Markdown
(the operator reads on a phone and cannot read a `.feature` file there), and commits them once the operator says
yes. Nothing records what was shown or when the operator agreed, and nothing stops a run built on scenarios the
operator never saw, or that changed after they agreed.

**The operator, 2026-12-24.** On how sign-off should look: "Yeah relaying MD and me giving you an affirmative. If you
want, record how they were presented and when I confirmed for audting." On where the record lives: kept in each
codebase beside its features ("Yes that suits me"). On a missing sign-off: "build should stop if there's no sign
off".

**Proposed** (scenarios: `features/signing-off-scenarios.feature`, signed off 2026-12-24 with "Yes"):

1. The factory renders a feature file as the Markdown the orchestrator relays: each scenario a numbered bold title,
   its steps as bullets, its examples as a list. What the operator reads is made from the file, never retyped.
2. A sign-off is recorded in the codebase beside its features and committed with them: the feature's exact text
   (as a fingerprint), the Markdown shown, the operator's words, and when.
3. A run is refused, when it is requested and again when it is approved, while any of the codebase's features has
   no sign-off matching its current text, naming the feature and whether it was never signed off or changed since.
4. Features signed off in chat before records were kept are recorded by the orchestrator, once, before the gate
   applies, as signed off before records were kept, with the date and the ruling where there is one; nothing is
   claimed that was not seen.
