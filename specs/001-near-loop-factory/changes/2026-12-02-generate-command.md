# Change record: a codebase's own generate command (proposed 2026-12-02; its question decided the same day)

Proposed by the orchestrator, to be built test first when no run is open. The evidence is target_b's run 164
(RE1). The app's tables are declared in `estate/declaration.yaml`, and target_a's designer
(`python -m target_a.design`) writes the migrations from it. No agent can run a command, so the builder asked the
orchestrator, as a measurement, to run the designer and paste back the exact text of every file it wrote: 17 files,
about 20 KB, which the builder then wrote out by hand. Every later run that changes the declaration would pay the same
round trip, and a pasted file can drift from what the generator would have written.

**The operator, 2026-12-02:** "if this factory is to be general then calling the designer should be a project level
command." So the factory learns nothing about the framework: a codebase names its own generator in its committed
`.factory.toml`, as it already names `setup_command`, `test_command` and `probe_command`.

**Proposed**

1. **Three settings.** `generate_command` (a command line, run as the test command is), `generate_inputs` (paths
   whose change calls for it) and `generate_outputs` (the only paths it may change). An empty `generate_command`, the
   default, is no generator. A command without inputs or outputs is refused when the request is made, naming the
   setting.
2. **When it runs.** After any agent step whose work changed a path under `generate_inputs`, before that step's
   checks and commit: the step's own work is then judged with the generated files in place, and the next step sees
   them.
3. **How it runs.** Contained as the tests are (`sandbox.command`, the codebase's tools, no network, its home
   read-only), from the checkout's root.
4. **What it may change.** Only `generate_outputs`. A change outside them is undone and the step fails as a guard,
   naming the paths, as a step that changes what it may not does today. A generator that exits non-zero fails the
   step with what it printed, and the step's next attempt is told it, so an agent that wrote a declaration the
   generator refuses can mend it.
5. **What is recorded.** The step's record names that the generator ran, its exit code and the files it wrote; they
   are committed with the step's work (`Build: ...`, `Tests: ...`).
6. **What agents are told.** A step whose work may touch a generate input is told, in its prompt's `limits`, that the
   factory runs the codebase's generator after it, and that it must not write the generated paths by hand.

For target_b:

```toml
generate_command = ".venv/bin/python -m target_a.design estate/declaration.yaml estate/migrations"
generate_inputs = ["estate/declaration.yaml"]
generate_outputs = ["estate/migrations/"]
```

A Django codebase would name `makemigrations`, a protobuf one `protoc`, and target_a itself and target_lib nothing.

**Decided by the operator, 2026-12-02 ("a"):** a generated file may still be edited by hand after generation.
`generate_outputs` means "the generator runs here first", not "only the generator writes here": the framework's designer
leaves an edited file alone on a rerun, so a hand-written platform-row INSERT inside a generated migration survives,
and an agent may make such an edit where the codebase's docs allow it; the step's usual checks judge it. A change the
*generator* makes outside `generate_outputs` is still undone, and fails the step as a guard.

**How it is built:** through the factory, as its first request on itself (spec 007). Any part that must change a
`hand_built` file (tomfactory's `.factory.toml`) is named by the plan and left to the operator's hands.

**Built** as FR-171, on FR-170's guard: the settings in `factory/config.py`, the generator run by `factory/driver.py`
after the step, and every step that can write told by `prompts/fragments/generating.md` rather than by `limits`.
