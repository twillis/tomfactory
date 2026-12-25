# Change record: a codebase's scenario glue speaks through its step vocabulary and drivers

Proposed by the orchestrator, the third part of the scenario-workflow changes (after operator sign-off, run 291, and
building one scenario at a time, run 293).

**How glue is written today.** Each feature's glue file is written fresh by the run's test writer. It reaches the
code under test by whatever import is handy: this codebase's 29 glue files hold 325 step definitions (299 distinct
sentences) and import the engine, workflows, records, carrier and checks directly; a second codebase's 19 files hold
314 (303 distinct) over about ten internal modules. Neither keeps a shared steps module. Helpers that talk to the
system (a page in a browser, a talking agent) exist, but only inside one test folder.

**The operator.** 2026-12-23, after Farley's four layers: scenarios in domain words, a shared step vocabulary, drivers
for each way of reaching the system, then the system. 2026-12-25, asked which of three problems hurt: "All 3" (glue
reaching internals, so a spec breaks when they move; each feature inventing its own sentences; the code that talks to
the system not in one place). 2026-12-25, on the shape below: "Yes".

**Proposed** (scenarios: `features/steps-and-drivers.feature`, signed off 2026-12-25 with "yes"):

1. A codebase may keep a step vocabulary and drivers. When it does, a run's scenario glue that uses the codebase's own
   code directly, past them, is sent back at the tests step, naming the glue file and what it reached.
2. Glue that speaks only through the vocabulary and the drivers goes on to fail before the build, as before.
3. A codebase still moving over is set to warn only: the run goes on and its record names the glue file and what it
   reached. The codebase moves to refusing once its glue has moved.
4. The test writer is given the vocabulary's step sentences and the drivers, and reuses them before writing new ones.
5. A codebase that keeps neither is not checked.

**Left to the run's planning:** where the vocabulary and drivers live, the setting that turns the check on and picks
warn or refuse, and what counts as "the codebase's own code".

**Afterwards, separate runs:** tests-tidy runs moving this codebase's glue, then the second codebase's, onto a
vocabulary and drivers, each starting in warn and switching to refuse when its glue has moved.
