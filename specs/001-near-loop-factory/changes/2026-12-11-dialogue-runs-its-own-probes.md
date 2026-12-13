# Change record: a planning dialogue runs its own probes (proposed 2026-12-11)

Proposed by the orchestrator, on the operator's "a" (2026-12-11), to be built test first when no run is open. The
evidence is run 225 (the first C++ target codebase): a sprint dialogue planning a grammar extension to a database
engine. Its first four rounds asked 19 questions. One was the operator's (Q582). The other 18 were measurements,
and almost none were about C++ itself. They asked how that engine, at its pinned version, behaves: whether a grammar
transform sees a
ClientContext; whether a catalog lookup works at parse time (it fails in autocommit with an internal error); what a
failed bind moves out of a statement; which AST fields are private; and when the optimizer skips a guard subquery. Each
answer needed a probe extension built and run by the orchestrator. The loop was: the planner guesses, asks, waits
for the orchestrator's probe, and guesses again, one round each time. The dialogue passed its $10 budget in round 5
($11.11).

**The operator, 2026-12-11** (on "5 rounds is a lot but this is c++. I wonder if a 'project lang' expert needs to be
involved"): the orchestrator's reading was that a language expert would not have known these facts, because they
were platform behaviour that had to be run to find out. He chose to record both this change and the persona
(`2026-12-11-language-expert-persona.md`).

**Proposed**

1. **A probe the dialogue can run.** When the codebase has a `probe_command`, a planner, architect or plan check may
   submit a probe file in place of a measurement question. The factory runs it contained, exactly as a spike's
   `run_probe` does (setup first, the codebase's tools, no network unless `test_network`), and returns what it printed
   and its exit code in the same round. Nothing the probe writes reaches main; it lives on the run's branch, as a
   spike's probe does.
2. **Bounded.** Probes count against the dialogue's budget. A probe that cannot run (setup fails, or an exit code in
   `probe_cannot_run_exit_codes`) is returned with the setup's error lines, not its last line. That was run 224's
   friction (orchestrator/overrides.md, 2026-12-11).
3. **What stays a question.** Anything needing the operator's judgment, or a change outside the run's checkout (on
   run 225, copying reference headers to main), stays a question. A probe answers "what does the platform do", never
   "what should we do".
4. **Recorded.** Each probe, its source and its output are in the run's record under "The dialogue", attributed to the
   agent that ran it, so the retro can count probes against questions.

**Open, for the operator**

- Whether a probe may change the codebase's own source in the checkout (run 225's probes had to: an extension is
  built from `src/`), or only add a probe file beside it.
