# Change record: an optional language-expert persona (proposed 2026-12-11)

Proposed by the orchestrator, on the operator's "a" (2026-12-11), to be built test first when no run is open.

**The operator, 2026-12-11:** "5 rounds is a lot but this is c++. I wonder if a 'project lang' expert needs to be
involved". On run 225 the planning rounds were spent on platform behaviour (the database engine it extends), not on the language: see
`2026-12-11-dialogue-runs-its-own-probes.md`. A language expert is more likely to pay for itself where idiom and
safety are judged: the build, and the review after it. In C++ that means ownership with unique_ptr, the move-outs that
leave a pointer NULL (run 225's Q594 and Q596 found the engine doing exactly that), undefined behaviour, and what a
narrow build cannot see.

**Proposed**

1. **A codebase names its language's expert.** A committed `.factory.toml` setting, say
   `language_expert = "cpp"`, picks a persona file (`personas/language-cpp.md`, and others as needed). The default,
   empty, is no expert.
2. **Where it sits.** The persona reviews the build's diff beside the architect, with its own list of blocking points
   and notes. Blocking points are limited to undefined behaviour, ownership and lifetime errors, and failures the
   language's tooling would raise. It does not plan, and does not join the dialogue unless (3) is chosen.
3. **Open, for the operator:** whether it also joins the planning dialogue as a speaker. The orchestrator recommends
   not, until the probe change has been tried: run 225's rounds were not language questions.
4. **Measured, not assumed.** The retro reports what the expert caught that the architect and the review did not, so
   after a few runs the operator can decide whether it earns its cost.
