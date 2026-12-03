# Change record: archetype checks for layers, classes and functions (proposed 2026-12-02, not built)

Proposed by the orchestrator from the operator's idea, to be built after the real-estate demo is feature complete.
The operator, 2026-12-02: "architecture concerns would also need some executable verification process. one thought is
that code produced should adhere to known and accepted patterns. and those can be discovered organically ... given a
function if it doesnt adhere to a known accepted pattern it is flagged for further review"; then "could there also be
an archetype for classes?"; then "over modules we have architecture layers. which might have archetypes as well"; and
"seems like a worthy change to the factory after real estate".

**The probe** (scripts in `2026-12-02-archetypes-probe/`, rough syntax-tree heuristics over bttr_erp at 0799602):

- **Functions, 1,435:** pure transform 38%, builder 19%, query (reads I/O) 17%, predicate 8%, guard (raises, returns
  nothing: the `_refuse_*` family, found by the probe, not named beforehand) 6%, command (writes) 5%, flagged about 6%.
  The flagged split three ways: archetypes still to be named (a command's `main` at the edge; "write, then return
  what was written", as the gateway does), heuristic misses (an annotated local dict), and genuine look-at-this cases
  (`labels._walk_back` mutates the `seen` set its caller passed).
- **Classes, 188:** frozen value records 59%, extensions overriding hooks 18%, services doing I/O 5%, exceptions,
  mutable accumulators, markers, an enum and an interface. A class's archetype says which method archetypes it may
  hold; 12 "values with I/O methods" were flagged, some by the heuristic (a dict's `.get` read as a query).
- **Layers:** imports already point downward (web → control → repo → catalog), except that repo, catalog and design
  import `labels.py` and `documents.py`, which are **shared facts** stated once and read by every layer (a layer the
  architecture does not yet name), and web imports shared vocabulary (`Refusal`, `Kind`, `SORT`, `LIMIT`, `OFFSET`)
  from the repo package, not the database.

**Proposed**

1. **A codebase's own command, as `readability_command` is** (`archetype_command`, `archetype_report`): the factory
   knows no archetypes; the codebase names a checker that writes, per function and class it reports, its archetype or
   "unmatched", and per import whether it breaks a declared layer rule.
2. **A smell, never a gate:** measured after the builder and a code tidy, reported only for functions and classes a
   step added or changed, and for imports it added; handed to the architect to judge, as readability scores are.
3. **The catalog of accepted archetypes is the operator's**, grown by naming what the measurements show (as "guard"
   and "shared facts" were found), kept in the codebase (for example `requirements/archetypes.md`), so a new shape is a
   decision, not a silent drift.

**Before building:** tighten the heuristics (tell a dict's `.get` from a gateway read; read annotated locals); have the
operator name the first catalog from the probe's clusters; consider `import-linter` for the layer rules.

**The first catalog, named by the operator one question at a time (2026-12-03):**

- **Functions ("a"):** pure transform, builder, query, predicate, command, guard (raises or returns nothing; the
  `_refuse_*` family), and "write, then return what was written" (the gateway's create and update): command-query
  separation with one sanctioned exception. A function that fits none is flagged for the architect, never blocked.
  On bttr_erp 2026-12-03 the probe counts 1,462 functions: pure 560, builder 278, query 249, no return and no I/O
  121, predicate 120, command 72, write and return 62.
- **Classes ("a"):** value (frozen record; pure methods only), extension (overrides a base's hooks; its methods
  follow the base), service (holds the I/O), exception, marker subclass, enum, interface. Flagged: a value with I/O
  methods (12 on bttr_erp: `Declared`, `Block`, `Section`, `PublicTable`, ...), and a mutable record (4: legitimate
  as a local accumulator, worth a glance). On bttr_erp 2026-12-03 the probe counts 190 classes.
- **Layers ("a"):** the edge (web, commands, the designer) → control → repo → catalog, each importing only
  downward; **shared facts** (`labels`, `documents`, `number_series`, `record_history`, `settings`, the `*_text`
  helpers) a named layer any layer may read and which imports nothing above itself; web may read repo's vocabulary
  (refusals, row types) but not call the gateway past control. Flagged today: `form_read` and `public` (they import
  control and repo, so they are control), and web's calls to the gateway.
