# Run 294: accepted

*A change run, started 2026-12-25 15:52 UTC, took 142m 55s, an estimated $25.88 of agent time.*

## The request

Scenario glue today reaches straight into the code under test, each feature invents its own step sentences, and the code that talks to the system is scattered. The operator wants every codebase's scenarios to speak through a shared step vocabulary and drivers (Farley's four layers: scenarios, step vocabulary, drivers, system), and wants all three of those problems addressed ("All 3").

Build the factory side, as signed off in features/steps-and-drivers.feature (change record: specs/001-near-loop-factory/changes/2026-12-25-steps-and-drivers.md): a codebase may keep a step vocabulary and drivers; when it does, glue that uses the codebase's own code past them is sent back at the tests step (or only recorded, while the codebase is set to warn); the test writer is shown the vocabulary and drivers to reuse; a codebase that keeps neither is unchecked.

Operator decisions: the check starts as a warning per codebase and becomes a refusal once that codebase's glue has moved; moving existing glue is separate tests-tidy runs, not this run. Where the vocabulary and drivers live, the setting's name and shape, and what counts as "the codebase's own code" are for the planning to settle.

## The dialogue

### Round 1

The analyst:

- nothing to raise

The planner (aligned: yes; how much dialogue this needs: No dialogue: the operator left the three open points (where the vocabulary and drivers live, the setting, what counts as own code) to the planning in the change record, and the signed-off feature settles the rest, so the plan is proposed at once.):

- nothing to raise

The architect:

- Blocking: The plan adds glue.STEP_WORDS and is_glue beside checks._then_steps (and a second 'parse or None' beside checks._parsed) and defers the merge to a tidy, which contradicts constitution S9 ('MUST NOT add code that repeats what existing code already does; it MUST give the repeated thing one home'); Part A already edits hand-built checks.py, so Part A should put STEP_WORDS, decorated_by(node, words) and parsed(text) for real in factory/glue.py and have checks._then_steps and checks._test_functions call them, dropping that tidy from the backlog list.
- A note for the planner: In glue.reaching_past, say the base-commit comparison is by module name, not (module, line), or an old import pushed down a line by an edit is reported as added, which would refuse the tests-tidy runs that move glue over.
- A note for the planner: 'A file now minus at the base commit' becomes its third copy (no_runner_hooks, then_steps_check, reaching_past); give it one home as a Workspace method such as at_base(name), which Part A can use in checks.py while it is open.
- A note for the planner: checks.glue_through_drivers and checks.glue_past_drivers mirror the same mode test; one helper _glue_reached(ctx, mode) returning [] when the mode does not match keeps the warn/refuse decision in one place.
- A note for the planner: The setting and the smell are both named glue_past_drivers; name the setting differently (e.g. glue_check = warn|refuse) so a reader grepping one does not land on the other.
- A note for the planner: mend_tests and strengthen_tests are gated but not given glue_layers, so checks._glue_said's refusal should name the step_vocabulary and drivers paths, telling them where to add.
- A note for the planner: config._check_glue accepts step_vocabulary or drivers equal to a whole test path (under('tests/', ('tests/',)) is true), which silences the gate; refuse an entry equal to a test path (S7: an override must not remove the property by leaving it out).
- A note for the planner: Behave keeps steps in features/steps/, outside test_paths and hand-built by default (config.NEW_CODEBASE_HAND_BUILT), so 'behave uses the same step words' buys no behave support; list behave layouts under the later tidies instead.
- A note for the planner: The cross-codebase report tidy overlaps docs/backlog.md:358 (periodic review of a target's scenario glue) and the monkeypatch strings tidy is already in docs/backlog.md:350; the architect should extend those entries rather than add duplicates.
- A note for the planner: docs/manual.md should say that fixtures imported from conftest count as own code, so a codebase moving to refuse names its shared fixtures as drivers.

The plan check:

- Blocking: Guard rows are not marked as guards, so red will send them back (FR-176). This codebase's .factory.toml sets red_command, so tests_fail_first runs the run's own files alone, and any new test that already passes is sent back unless it is listed in already_true, which the test writer may only do where the plan marks it as a guard. Against Part A's main, these will pass before the build: every 'not named' row of tests/test_glue.py's glue.reaching_past table (the Part A stub returns []: a driver or vocabulary import, pytest and pytest_bdd, an import already there at the base commit, a unit test importing nums, a vocabulary or driver file importing nums, a file that does not parse, a codebase naming neither), and the accepted rows of tests/test_overrides.py ('warn', 'refuse', a path under test_paths), which read already because Part A adds the three settings. The plan calls both files 'new behaviour' as a whole. Fix: in the plan, mark those rows by name as guards on what Part A makes true, to be listed in already_true, as it already does for scenarios 2 and 5.
- Blocking: A tidy-tests run is neither sent back nor recorded, which goes against the ask. The ask says glue past the vocabulary and drivers 'is sent back at the tests step (or only recorded, while the codebase is set to warn)'. tidy_tests writes scenario glue, and it is the step that the operator's glue-moving tests-tidy runs (the operator's decision, 2026-12-25, in the change record) and later tidies use. Under the plan, a tidy on a refuse codebase can add glue that reaches past the drivers with no refusal, and on a warn codebase with no record. The plan's reason (a failed check there ends the run waiting on the operator) is true only because _tidy_tests sets no on_fail, and the engine's default is End('needs-me'). Fix, in Part A's workflows.py: give _tidy_tests checks=('glue_through_drivers',), on_fail=Rework('tidy_tests'), and add 'glue_past_drivers' to its smells. Add one case showing a tidy-tests run on a refuse codebase is sent back to tidy_tests. Take the tidy_tests line out of 'Left for the backlog'.
- A note for the planner: Verified, from .venv/lib/python3.14/site-packages/pytest_bdd/__init__.py: pytest-bdd exports exactly given, when, then, step, scenario and scenarios, so is_glue's names are right for pytest-bdd. The claim that behave uses the same step words is not verified here; nothing planned rests on it.
- A note for the planner: Part A adds step_vocabulary, drivers and glue_past_drivers to DEFAULT_FACTORY_TOML, which conftest.make_target and sprint_settings(extra) write into every scratch codebase. A scenario that appends glue_past_drivers = "refuse" as extra makes a duplicate TOML key, and read_target_config fails. Tell the test writer to use DEFAULT_FACTORY_TOML.replace('glue_past_drivers = "warn"', ...), as conftest already does for cycle.
- A note for the planner: A silent default (B6): step_vocabulary or drivers naming a whole test path (for example "tests/") passes _check_glue, because under('tests/', ('tests/',)) is true. Then every test file is vocabulary, nothing is glue, and the check is silently off. Consider refusing an entry equal to a test_paths entry.
- A note for the planner: A silent default (B6): a step_vocabulary or drivers entry that is misspelt or not committed passes the settings read. The test writer is then told 'none yet', and glue importing the real files is refused as reaching past them. Consider refusing an uncommitted entry, as _check_reference_paths does for reference_docs.
- A note for the planner: The refusal's remedy ('adding to them where they lack what the glue needs') sends mend_tests and strengthen_tests to vocabulary and drivers that their inputs do not show, since the plan leaves glue_layers off them. Adding 'glue_layers' to their inputs is one word each in Part A's workflows.py.
- A note for the planner: imports() is not specified for `from a import *`. It would give 'a.*', which still resolves by its longest prefix. Say so in the plan, or give 'a', so the reported module name reads cleanly.
- A note for the planner: own_path's wording mixes 'longest prefix' with 'the first found' across the root, src/ and the test paths. Say plainly that it takes the longest prefix within each place and the first place that finds one, so the test writer's 'import helpers through the test path' row and the builder agree.

### Round 2

The analyst:

- nothing to raise

The planner (aligned: yes; how much dialogue this needs: No further dialogue: the operator left the three open points to the planning in the change record and the signed-off feature settles the rest, so this round takes every point from round 1 and proposes the plan.):

- nothing to raise

The architect:

- A note for the planner: In config._check_glue (Part B), the whole-test-path test is written `under((test_path,), (entry,))`, but config.under takes a name string first and a tuple there raises on .startswith; write `under(test_path, (entry,))`, which refuses both `tests/` and `tests`.
- A note for the planner: In Part A's factory/checks.py, then_steps_check also calls _parsed on the current file (line 306), not only on the base copy; since Part A deletes _parsed, say that call becomes glue.parsed too.
- A note for the planner: glue.step_sentences and glue.driver_names both need 'the .py files under these file-or-folder entries, skipping __pycache__'; give that one helper in factory/glue.py (e.g. python_files(root, entries)) that handles a file entry as well as a folder, since checks._test_functions' rglob at factory/checks.py:340 yields nothing for a file entry and so cannot be reused as it stands.
- A note for the planner: In factory/glue.py, name pytest-bdd's binders ('scenario' and 'scenarios') as constants beside STEP_WORDS rather than writing them inline in is_glue, so a pytest-bdd rename or a second runner's words changes one block (operator's ideal: layers that absorb change).

The plan check:

- A note for the planner: Take the line 'tidy_tests does not run no_runner_hooks or then_steps_check' out of 'Left for the backlog'. It is not true: `_tidy` builds the tidy's `test` step from `_plain["test"]`, which runs both checks and sends failures back to `tidy_tests`. That matches FR-193's wording, that the `test` step 'covers whatever wrote it'.
- A note for the planner: In `_check_glue`, the whole-test-path check is written `under((test_path,), (entry,))`. That passes a tuple where `config.under` expects a string, and the tuple's missing `.startswith` would raise AttributeError for every codebase that names a vocabulary. Write `any(under(test_path, (entry,)) for test_path in test_paths)`. Worked through: it refuses 'tests/' and 'tests' and accepts 'tests/steps/'.
- A note for the planner: Following the refusal's remedy ('adding to them where they lack what the glue needs') can bring back the reach the refusal is there to stop. The vocabulary is not checked, so a new step added there may import `nums` directly. Word the remedy the way the `glue_layers` text is already worded: a missing step goes in the vocabulary and reaches the system only through a driver, and code that reaches the system goes in a driver.
- A note for the planner: Every file inside the vocabulary or drivers is skipped, so a scenario glue file placed under tests/steps/ escapes the check entirely. Consider judging any file that binds scenarios (`@scenario` or `scenarios(...)`) wherever it lives, or list this beside the 'vocabulary and drivers are not judged' item in the backlog.
- A note for the planner: FR-206 names all four test-writer steps, but only `write_tests` and `tidy_tests` have a planned case showing the refusal. The 'each test-writer step' table in tests/test_glue.py could also check that each step has `glue_through_drivers` among its checks and `glue_past_drivers` among its smells. The row still fails before the build because of the prompt half.
- A note for the planner: Only imports the run added are judged. So on a refuse codebase, a new step added to a glue file whose own-code import was already there at the base commit is not caught. Under the operator's order (move the glue first, then refuse) there should be no such old import, but say this in 'What differs from what it carries over' so the gap is visible.
- A note for the planner: Verified by reading .venv/lib/python3.14/site-packages/pytest_bdd/parsers.py: `parsers.parse`, `re`, `cfparse` and `string` are classes that take the sentence as their first argument, so taking 'the first string argument of a call there' is right for pytest-bdd.
- A note for the planner: Unverified, and true only by construction: the claim that installed libraries and the standard library are found in none of the three places. A root-level folder that is not a Python package (for example `docs/`, or a `test/` folder) would make an import of a same-named library count as own code. Consider having `own_path` accept a `<prefix>/` folder only where it holds a .py file.
- A note for the planner: Part A's new one-line `_then_steps` body comes to about 121 characters, one over this codebase's `line_length` of 120. Wrap it, so a later step that touches the line is not flagged.
- A note for the planner: tests/test_overrides.py's docstring describes per-step overrides (FR-112). If the FR-206 settings cases go there, update the docstring. If the test writer checks the refusal messages with `pytest.raises(match=...)`, the expected strings contain `[`, `]` and `.`, so wrap them in `re.escape`.

The planner proposed plan version 1; it was agreed with notes taken into the next version.

Re-checked against the codebase at f602c191aa, which had moved: accept; found: nothing.

## The approved plan (version 2)

#### Plan: scenario glue speaks through the step vocabulary and drivers (FR-206)

- **Change record:** `specs/001-near-loop-factory/changes/2026-12-25-steps-and-drivers.md`.
- **Scenarios:** `features/steps-and-drivers.feature`, signed off "yes" on 2026-12-25.
- **The operator's decisions** (change record, 2026-12-23 and 2026-12-25):
  - all three problems are addressed ("All 3");
  - the check starts as a warning on each codebase and becomes a refusal once that codebase's glue has moved;
  - moving existing glue is left to separate tests-tidy runs.

##### The three open points, settled

1. **Where the vocabulary and drivers live.** The codebase names them in its settings, as committed files or folders under its `test_paths` (for example `tests/steps/` and `tests/drivers/`).
   - The test writer may write only under `test_paths`. So it can add to them rather than write around them (the operator, 2026-12-23, backlog: "adding to them, never around them").
   - When the settings are read, these entries are refused: one outside `test_paths`, one holding a whole test path (`tests/` or `tests`, which would make every test file vocabulary and switch the check off, S7), and one not committed (as `_check_reference_paths` refuses uncommitted `reference_docs`).
2. **The settings** (`.factory.toml`, flat, like every other setting):
   - `step_vocabulary = []`: paths.
   - `drivers = []`: paths.
   - `glue_check = "warn"`: `"warn"` or `"refuse"`. Anything else is refused when the settings are read. In the gate itself, any value but `warn` refuses (fail-safe).
   - The check is on wherever `step_vocabulary` or `drivers` names anything. A codebase that names neither is not checked (scenario 5).
   - The default is `"warn"`, so every codebase starts in warn (the operator's decision). The operator moves a codebase to refuse by editing its protected `.factory.toml`.
3. **What counts as "the codebase's own code".** Any module whose file is in the checkout, other than the vocabulary and the drivers.
   - How an import's dotted name is found: the places are the checkout's root, then its `src/`, then each test path, in that order. Within each place, take the longest prefix of the name that exists as `<prefix>.py` or `<prefix>/`. The first place that finds one wins.
   - Installed libraries and the standard library are found in none of these places, so they are allowed.
   - Test modules that are neither vocabulary nor drivers count as own code. So glue importing another test module (for example `tests.test_breaks`) also reaches past the drivers. This is the backlog's "one scenario's glue is another's API" problem.
   - The same holds for fixtures in `conftest.py`. A codebase moving to refuse names its shared fixtures' file as a driver.
   - **What is judged:** only scenario glue, and only imports the run added. This is FR-193's rule for runner hooks: a file's imports now, minus its imports at the run's base commit. The comparison is by module name, never by (module, line), so an old import pushed down a line does not count as added. That matters for the tests-tidy runs that move glue.
     - **Scenario glue** is a Python file under `test_paths` that the run touched and that is outside the vocabulary and drivers, which either decorates a function with `given`, `when`, `then`, `step` or `scenario`, or calls `scenarios(...)`. These are pytest-bdd's exports, checked in its `__init__.py`.
     - Unit tests are not glue, and may import the code under test.
   - **Specialising (S7):** a codebase widens what its glue may use by naming more files as vocabulary or drivers. What counts as own code is decided in one function, `glue.own_path`. An override cannot switch the check off by naming a whole test path, because that is refused.

##### Hand-built part: the orchestrator writes it on main before approval (Part A)

The gate's decision lives in hand-built `checks.py` and `workflows.py`:

- which steps it runs on;
- that warn records the reach and anything else refuses it;
- the words of the refusal.

The discrete reader it calls (`glue.reaching_past`) is a stub here, so the run builds it test-first (S8). This follows run 293's Part A, where `inputs._scenario` was stubbed to return `""`.

The pieces `checks.py` already has are moved into `glue.py` for real, so that they have one home (S9, the architect, round 1): the parse helper, the decorator test, and "a file at the base commit". `workspace.py` and `glue.py` are not protected, but Part A writes them because `checks.py` calls them. The suite must still pass on main afterwards, because `baseline` requires it.

**`factory/workspace.py`.** Add to `Workspace`, after `touched_since_base`:

```python
    def at_base(self, name) -> str | None:
        """A file's text as committed at the run's base, or None where it was not there."""
        return committed(self.path, self.base_commit, name)
```

**`factory/glue.py`**, new:

```python
"""Control: scenario glue, read (FR-206). Which files a run wrote are scenario glue, what of the codebase's own
code they import past its step vocabulary and drivers, and what the vocabulary and drivers offer. It reads and
decides nothing: checks.glue_through_drivers and the glue_past_drivers smell decide."""
import ast

STEP_WORDS = ("given", "when", "then", "step")      # pytest-bdd's step decorators


def parsed(text) -> ast.Module | None:
    """A Python file's syntax tree, or None where it cannot be read as Python."""
    try:
        return ast.parse(text)
    except (SyntaxError, ValueError):
        return None


def decorated_by(node, words) -> bool:
    """Whether a function is decorated by one of these names, bare or called: `@then(...)`, `@pytest_bdd.then(...)`."""
    if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return False
    for decorator in node.decorator_list:
        called = decorator.func if isinstance(decorator, ast.Call) else decorator
        if getattr(called, "id", None) in words or getattr(called, "attr", None) in words:
            return True
    return False


def reaching_past(checkout, settings) -> list[str]:
    """Each import of the codebase's own code the run added to its scenario glue, past its step vocabulary and
    drivers: "<glue file>: <module> (line <n>)". [] where it keeps neither."""
    return []
```

**`factory/checks.py`:**

- Add `glue` to the `from factory import ...` line.
- Delete `_parsed`. `_then_steps` becomes:
  `return [node for node in ast.walk(tree or ast.Module(body=[], type_ignores=[])) if glue.decorated_by(node, ("then",))]`
  Its docstring keeps its first sentence.
- `_test_functions` calls `glue.parsed`.
- `then_steps_check` uses `glue.parsed(ctx.checkout.at_base(name) or "")` in place of `_parsed(workspace.committed(...))`.
- `no_runner_hooks` uses `ctx.checkout.at_base(name) or ""`.
- Add this section after `_checks_something`:

```python
# ---- scenario glue speaks through the codebase's step vocabulary and drivers (FR-206) ----

def _glue_reached(ctx, mode) -> list[str]:
    """What the run's scenario glue reached past the vocabulary and drivers, where the codebase's glue_check is `mode`,
    else nothing: the one place warn and refuse are told apart. Anything but warn refuses (fail-safe)."""
    chosen = config.GLUE_WARN if ctx.target_config.glue_check == config.GLUE_WARN else config.GLUE_REFUSE
    if chosen != mode:
        return []
    return glue.reaching_past(ctx.checkout, ctx.target_config)


def _glue_said(reached, settings) -> str:
    """What the glue reached, and where the codebase's step vocabulary and drivers are."""
    vocabulary = ", ".join(settings.step_vocabulary) or "none named"
    drivers = ", ".join(settings.drivers) or "none named"
    return (f"this scenario glue uses the codebase's own code directly, past its step vocabulary ({vocabulary})"
            f" and drivers ({drivers}): " + "; ".join(reached[:FAILING_KEPT]))


@register("glue_through_drivers")
def glue_through_drivers(ctx) -> CheckResult:
    """Where the codebase refuses it, the scenario glue the run wrote uses its own code only through its step
    vocabulary and drivers (FR-206). Where it warns, the smell glue_past_drivers records the same instead; a codebase
    that keeps neither is not checked (glue.reaching_past)."""
    reached = _glue_reached(ctx, config.GLUE_REFUSE)
    if reached:
        return CheckResult(False, _glue_said(reached, ctx.target_config) + ". Speak through the vocabulary's steps"
                                  " and the drivers, adding to them where they lack what the glue needs")
    return CheckResult(True, "the scenario glue speaks through the step vocabulary and drivers, or is not held to them")


@register("glue_past_drivers")
def glue_past_drivers(ctx) -> CheckResult:
    """Where the codebase only warns, glue that reaches past its vocabulary and drivers is a smell: recorded for the
    operator, never sent back (FR-206)."""
    reached = _glue_reached(ctx, config.GLUE_WARN)
    return CheckResult(not reached, _glue_said(reached, ctx.target_config) if reached else
                       "no scenario glue reached past the step vocabulary and drivers")
```

**`factory/config.py`.** Add, after `effort_climbs_to`:

```python
    step_vocabulary: tuple = _setting((), "its shared scenario steps: committed files or folders under test_paths"
                                      " (FR-206)")
    drivers: tuple = _setting((), "its code that reaches the system for its scenarios: committed files or folders"
                              " under test_paths (FR-206)")
    glue_check: str = _setting("warn", "scenario glue using its own code past the two above: warn records it,"
                               " refuse sends it back; unchecked where neither is named (FR-206)")
```

and, beside `PATHS`:

```python
GLUE_WARN, GLUE_REFUSE = "warn", "refuse"     # glue_check's two values (FR-206)
```

**`factory/workflows.py`.** The spec kit and sprint workflows reuse these entries, so the change reaches every change workflow and both tidy-tests workflows.

- `write_tests`:
  - `checks=("tests_added", "edge_cases_stated", "no_runner_hooks", "then_steps_check", "glue_through_drivers")`;
  - `smells=("tests_within_budget", "lines_within_length", "glue_past_drivers")`;
  - `"glue_layers"` added at the end of `inputs`.
- `mend_tests` and `strengthen_tests`: `"glue_through_drivers"` added to `checks`, `"glue_past_drivers"` to `smells`, and `"glue_layers"` to the end of `inputs`. Their `on_fail` is already a `Rework` of themselves.
- `_tidy_tests`: `checks=("glue_through_drivers",)`, `smells=("lines_within_length", "glue_past_drivers")`, `on_fail=Rework("tidy_tests")`, and `"glue_layers"` added to the end of `inputs`. Without its own `on_fail`, a failed check would end the run waiting on the operator, the engine's default `End("needs-me")`. The glue-moving tidies are tests-tidy runs, so they are held too.

**`factory/inputs.py`.** Add the stub `"glue_layers": lambda src: "",` to `INPUTS`, after `"scenario"`.

**`docs/manual.md`.** `tests/test_docs.py` must still pass on main:

- add `` `glue_layers` (the step vocabulary and drivers the test writer reuses, FR-206) `` to the inputs sentence beside `` `scenario` ``;
- add a map row: `` | `glue.py` | control | Scenario glue, read: what it imports past the step vocabulary and drivers, and what they offer (FR-206) | ``.

##### Changes (builder, Part B)

**`factory/glue.py`.** The builder replaces the stub `reaching_past` and adds the functions below beside Part A's. Each function reads and returns; none decides.

- `is_glue(tree) -> bool`: true for a function where `decorated_by(node, (*STEP_WORDS, "scenario"))`, or for any call whose name (`.id` or `.attr`) is `scenarios`.
- `imports(tree, name) -> list[tuple[str, int]]`: each imported module as an absolute dotted name, with its line, read from every `Import` and `ImportFrom` in `ast.walk`, so imports inside functions count.
  - `import a.b` gives `a.b`.
  - `from a import b` gives `a.b`, because `b` may be a module.
  - `from a import *` gives `a`.
  - A relative import is resolved from the file's own folder (the parts of `name`), `level - 1` folders up. One that climbs above the root is left out.
- `own_path(root, module, settings) -> str | None`: where in the checkout the module is, relative to the root.
  - It tries, in order, the root, then `src/`, then each of `settings.test_paths`.
  - Within each place it takes the longest prefix of `module` that exists as `<prefix>.py` or `<prefix>/`. The first place that finds one wins.
  - None means the module is not the codebase's own: an installed library or the standard library.
- `reaching_past(checkout, settings)`:
  - It returns `[]` where `(*step_vocabulary, *drivers)` is empty.
  - It judges each file, sorted, from `checkout.touched_since_base()` that:
    - is a `.py` file existing under `test_paths`,
    - is outside the vocabulary and drivers,
    - parses (`parsed`), and
    - is glue.
  - A file that does not parse is skipped.
  - `before` is the set of module names from `imports(parsed(checkout.at_base(name) or ""), name)`.
  - For each `(module, line)` whose `module` is not in `before`, whose `own_path` is not None, and whose path is not `config.under(...)` the vocabulary or drivers, it gives `"<file>: <module> (line <n>)"`.
- `step_sentences(root, settings) -> list[str]`, for each `.py` file under `step_vocabulary`, sorted. A folder is read through `rglob`, skipping `__pycache__`.
  - For each function decorated with a step word, it gives `"<Word> <sentence> (<file>)"`.
  - The sentence is the decorator's first argument where that is a string, or else the first string argument of a call there (`parsers.parse("...")`).
  - A decorator with neither is skipped.
- `driver_names(root, settings) -> list[str]`, for each `.py` file under `drivers`: `"<file>: name (first docstring line), ..."` for its top-level public functions and classes. Names beginning `_` are left out.

**`factory/inputs.py`.** `_glue_layers(src)` replaces the stub. It reads only the settings and the checkout.

- Where `step_vocabulary` and `drivers` are both empty, it returns: "This codebase keeps no step vocabulary or drivers, so its scenario glue is not held to them."
- Otherwise it says the following, then lists `glue.step_sentences` (or "none yet") and `glue.driver_names` (or "none yet"):
  - this codebase's scenarios speak through its step vocabulary (paths) and drivers (paths);
  - reuse a step sentence below before writing a new one;
  - a new step goes in the vocabulary, and code that reaches the system goes in a driver, never in the glue;
  - glue that imports the codebase's own code past them "is sent back at this step" (refuse) or "is recorded for the operator while this codebase moves its glue over" (warn).

**`factory/config.py`.** `_check_glue(target, commit, known)`, called in `read_target_config` beside `_check_climbs`. It refuses with a `ConfigError`:

- a `glue_check` other than `GLUE_WARN` or `GLUE_REFUSE`: `"...: glue_check must be warn or refuse"`;
- for each `step_vocabulary` or `drivers` entry, checked against the codebase's `test_paths` (as given, else the default):
  - not `under` them: `"...: <setting> names <entry>, outside test_paths: the test writer adds to it, so it lives under them"`;
  - holding a whole test path (some test path is `under((test_path,), (entry,))`): `"...: <setting> names <entry>, a whole test path: name the files or folder that hold it"`;
  - `workspace.committed(target, commit, entry.rstrip("/"))` is None: `"...: <setting> names <entry>, which is not committed: commit it, or take it out of <setting>"`.

**Prompts.** Add a section `## The step vocabulary and drivers` holding `{{glue_layers}}`:

- `prompts/write_tests.md`: after `{{scenario}}`;
- `prompts/mend_tests.md` and `prompts/strengthen_tests.md`: before "You may create or change files only under";
- `prompts/tidy_tests.md`: after "## Where tests are".

**`specs/001-near-loop-factory/spec.md`.** Add FR-206 after FR-205:

> A codebase MAY name a step vocabulary and drivers (`step_vocabulary`, `drivers`: committed files or folders under its `test_paths`, never a whole test path). Where it names either, an import of the codebase's own code (a module found in the checkout from its root, `src/` or a test path, other than the vocabulary and drivers) that a run adds to its scenario glue (a test file that defines steps or binds scenarios) MUST be sent back at the step that wrote it (`write_tests`, `mend_tests`, `strengthen_tests`, `tidy_tests`), naming the glue file, the module, and where the vocabulary and drivers are, where `glue_check` is `refuse`. Where it is `warn` (the default), the import MUST be recorded as a smell, and the run goes on. Each of those steps MUST be given the vocabulary's step sentences and the drivers, to reuse before writing new ones. A codebase that names neither is not checked. The gate is hand-built (`checks.py`, `workflows.py`). *(Added 2026-12-25: the operator, 2026-12-23 and 2026-12-25, "All 3"; the change record.)*

##### Tests (test writer), written first

Every test names FR-206. For red (FR-176), each case is marked below as **new behaviour** (fails before the build) or a **guard** (passes before it, because Part A makes it true). Every guard row is listed in `already_true` with this plan as its reason.

**`tests/conftest.py`.** Add one helper, `layered(glue_check="refuse", layers=True) -> dict`, giving the scratch codebase's files:

- `nums.py`;
- a driver `tests/drivers/numbers.py` with `add_up(...)` (it has a docstring and imports `nums`);
- a vocabulary `tests/steps/vocabulary.py` with `@given("a number")`;
- `.factory.toml` built with `config.factory_toml(step_vocabulary=("tests/steps/",), drivers=("tests/drivers/",), glue_check=glue_check, ...)`. Where `layers` is false, the two paths are empty.

Use `config.factory_toml(**chosen)`, never an appended `glue_check = ...` line: the default file already has that key, so appending it makes a duplicate TOML key. `tests/test_steps_and_drivers.py` and `tests/test_glue.py` both use the helper, so neither test file is the other's API.

**`tests/test_steps_and_drivers.py`**: the glue of `features/steps-and-drivers.feature`, bound one scenario at a time (FR-205).

Each scenario drives a run in process with the fake agent, through the carrier, on a `layered(...)` codebase signed off with `conftest.signed_off`.

1. **Glue that reaches past the drivers is refused** (new behaviour).
   - Setup: `refuse`, and the fake test writer's glue `tests/test_x.py` has `from nums import add`.
   - Expected: the first `write_tests` fails `glue_through_drivers`, and its note names `tests/test_x.py: nums.add` and `tests/drivers/`. The next step is `write_tests`.
2. **Glue that speaks only through the drivers is accepted** (guard: `already_true`).
   - Setup: `refuse`, and the glue imports only `tests.drivers.numbers` and `tests.steps.vocabulary`.
   - Expected: `write_tests` passes, and `red` passes, having seen the new tests fail.
3. **A codebase still moving over is only warned** (new behaviour).
   - Setup: `warn`, and the glue has `from nums import add`.
   - Expected: `write_tests` passes and the run goes on to `red`. The record `run_record.render` gives names the `glue_past_drivers` smell, with `tests/test_x.py: nums.add`.
4. **The test writer is shown the vocabulary to reuse** (new behaviour).
   - Expected: the fake agent's `write_tests` prompt contains `Given a number (tests/steps/vocabulary.py)`, `tests/drivers/numbers.py` and `add_up`.
5. **A codebase that keeps no drivers is not checked** (guard: `already_true`).
   - Setup: `layered("refuse", layers=False)`, and the glue has `from nums import add`.
   - Expected: `write_tests` passes and `red` runs.
   - This scenario fails under a break that removes `reaching_past`'s empty-layers return.

**`tests/scenario_requirements.py`.** Add the five titles, each mapped to `("FR-206",)`.

**`tests/test_glue.py`.** Each rule is one parametrised table. Modules the build creates are imported inside the test.

- **`glue.reaching_past`**, over a scratch checkout built from `layered()` with a run's file added.
  - **Named** (new behaviour):
    - `import nums`;
    - `from nums import add`;
    - `from nums import *` (reported as `nums`);
    - `from . import helpers`, a test module in `tests/`;
    - `import tests.test_other`;
    - `import helpers`, found through the test path;
    - `import pkg`, found under `src/`;
    - an import inside a step function;
    - a glue file that only calls `scenarios(...)` and imports `nums`.
  - **Not named** (guards: `already_true`, since the Part A stub returns `[]`):
    - an import of a driver or of the vocabulary;
    - `pytest` and `pytest_bdd`;
    - an import of own code already in the file at the base commit;
    - the same import pushed down a line by the run;
    - a unit test file (no step words) importing `nums`;
    - a vocabulary or driver file importing `nums`;
    - a file that does not parse;
    - a codebase naming neither.
- **`glue.step_sentences`** (new behaviour): a plain string sentence; a `parsers.parse("...")` sentence; a decorator with no string, skipped; a folder read recursively.
- **`glue.driver_names`** (new behaviour): public functions and classes with their first docstring line; `_private` left out.
- **`inputs._glue_layers`** (new behaviour), built with `Sources(None, None, checkout, settings, None)`:
  - neither named gives the not-held sentence;
  - `refuse` says "sent back at this step";
  - `warn` says "recorded for the operator";
  - the sentences and drivers are listed.
- **Each test-writer step gets the vocabulary and drivers** (new behaviour). One table over `write_tests`, `mend_tests` and `strengthen_tests` (from `workflows.STEPS`) and `tidy_tests` (from `workflows.TIDY_TESTS`): the step's `inputs` list `glue_layers`, and its prompt holds `{{glue_layers}}`.
- **A tidy-tests run on a refusing codebase is sent back to `tidy_tests`** (new behaviour).
  - Setup: a `tidy-tests` run, driven as `tests/test_cycle.py`'s `tidy` helper does, on a `layered("refuse")` codebase. The first fake tidy writes glue with `from nums import add`, and the second imports through the driver.
  - Expected: the steps begin `plan, baseline, tidy_tests, tidy_tests, test`, and the first `tidy_tests` record's `glue_through_drivers` note names `nums.add`.

**`tests/test_overrides.py`.** One parametrised test of `read_target_config` on a committed scratch codebase.

- **Refused** (new behaviour):
  - `glue_check = "refuses"`;
  - `step_vocabulary = ["steps/"]` with `test_paths = ["tests/"]`;
  - `drivers = ["src/drivers.py"]`;
  - `step_vocabulary = ["tests/"]` and `drivers = ["tests"]`, each a whole test path;
  - `drivers = ["tests/drivers/"]`, not committed.
- **Accepted** (guards: `already_true`, since Part A adds the settings):
  - `glue_check = "warn"`;
  - `glue_check = "refuse"`;
  - a committed `tests/steps/` under `test_paths`.

##### What differs from what it carries over

- **Judging only what the run added** is carried over from `no_runner_hooks` (FR-193). It differs in three ways:
  - it judges imports, not hook definitions;
  - it compares by module name, so an import that only moved is not added;
  - it judges only glue files outside the vocabulary and drivers, because unit tests rightly import the code under test.
- **The step decorator test** comes from `checks._then_steps`. It now has one home, `glue.decorated_by`, which `_then_steps` calls with `("then",)` and `is_glue` calls with all four step words and `scenario`. `is_glue` also counts a call to `scenarios(...)`.
- **Refusing uncommitted paths** is carried over from `_check_reference_paths`. It differs in also refusing a path outside `test_paths` or holding a whole test path, because these paths decide what the gate exempts.

##### Docs (documenter)

- `docs/manual.md`:
  - the three settings, and the path from warn to refuse;
  - what counts as glue and as own code, saying that fixtures imported from `conftest.py` count as own code, so a codebase moving to refuse names its shared fixtures' file as a driver;
  - the `glue_layers` input, given to all four test-writer steps;
  - the new check and smell on `write_tests`, `mend_tests`, `strengthen_tests` and `tidy_tests`;
  - Part A's two lines, rounded out.
- `CHANGELOG.md`.

##### Backlog (architect only)

This run answers the entry that begins: "The operator, 2026-12-23, with the two changes above (not later): a target's scenario glue as layers".

- It answers that entry's test-writer and checking part: the factory now refuses or records glue that reaches directly, in place of the architect flagging it.
- The architect moves the entry to `docs/backlog-done.md`, naming this run, and adds its remaining clause ("the dialogue drafts scenarios in domain words") as an entry of its own.

The architect also extends two existing entries rather than adding duplicates:

- "A periodic architecture review of a whole area of a target, not one run's diff": add a report, across a whole codebase, of the glue that still reaches past its drivers, so the operator can tell when to switch it to `refuse`.
- "The retro's proposals: a moved name is read through its module, never imported bare": add that `glue.reaching_past` does not read dynamic reaches either (`importlib`, `monkeypatch.setattr("pkg.mod.x", ...)` strings).

##### Left for the backlog (later tidies)

- The vocabulary and drivers themselves are not judged: a step that imports own code without going through a driver is not caught.
- Only Python glue is read, as with FR-193 and FR-195.
- Behave layouts: behave keeps its steps in `features/steps/`, which is outside `test_paths` and hand-built by default (`config.NEW_CODEBASE_HAND_BUILT`), so a behave codebase cannot name them yet.
- Code layouts beyond the root, `src/` and the test paths.
- `tidy_tests` does not run `no_runner_hooks` or `then_steps_check`. This was noticed while planning and is outside this change (hand-built: the orchestrator).

##### Left for the operator at merge

- No document outside the writable paths is made out of date.
- This codebase's own `.factory.toml` names no vocabulary, so it stays unchecked until its tests-tidy runs (the operator's decision).

### Notes taken into the plan, when it was agreed

- Note 1, the architect: In config._check_glue (Part B), the whole-test-path test is written `under((test_path,), (entry,))`, but config.under takes a name string first and a tuple there raises on .startswith; write `under(test_path, (entry,))`, which refuses both `tests/` and `tests`.
- Note 3, the architect: glue.step_sentences and glue.driver_names both need 'the .py files under these file-or-folder entries, skipping __pycache__'; give that one helper in factory/glue.py (e.g. python_files(root, entries)) that handles a file entry as well as a folder, since checks._test_functions' rglob at factory/checks.py:340 yields nothing for a file entry and so cannot be reused as it stands.
- Note 4, the architect: In factory/glue.py, name pytest-bdd's binders ('scenario' and 'scenarios') as constants beside STEP_WORDS rather than writing them inline in is_glue, so a pytest-bdd rename or a second runner's words changes one block (operator's ideal: layers that absorb change).
- Note 5, the plan check: Take the line 'tidy_tests does not run no_runner_hooks or then_steps_check' out of 'Left for the backlog'. It is not true: `_tidy` builds the tidy's `test` step from `_plain["test"]`, which runs both checks and sends failures back to `tidy_tests`. That matches FR-193's wording, that the `test` step 'covers whatever wrote it'.
- Note 6, the plan check: In `_check_glue`, the whole-test-path check is written `under((test_path,), (entry,))`. That passes a tuple where `config.under` expects a string, and the tuple's missing `.startswith` would raise AttributeError for every codebase that names a vocabulary. Write `any(under(test_path, (entry,)) for test_path in test_paths)`. Worked through: it refuses 'tests/' and 'tests' and accepts 'tests/steps/'.
- Note 7, the plan check: Following the refusal's remedy ('adding to them where they lack what the glue needs') can bring back the reach the refusal is there to stop. The vocabulary is not checked, so a new step added there may import `nums` directly. Word the remedy the way the `glue_layers` text is already worded: a missing step goes in the vocabulary and reaches the system only through a driver, and code that reaches the system goes in a driver.
- Note 9, the plan check: FR-206 names all four test-writer steps, but only `write_tests` and `tidy_tests` have a planned case showing the refusal. The 'each test-writer step' table in tests/test_glue.py could also check that each step has `glue_through_drivers` among its checks and `glue_past_drivers` among its smells. The row still fails before the build because of the prompt half.
- Note 10, the plan check: Only imports the run added are judged. So on a refuse codebase, a new step added to a glue file whose own-code import was already there at the base commit is not caught. Under the operator's order (move the glue first, then refuse) there should be no such old import, but say this in 'What differs from what it carries over' so the gap is visible.
- Note 12, the plan check: Unverified, and true only by construction: the claim that installed libraries and the standard library are found in none of the three places. A root-level folder that is not a Python package (for example `docs/`, or a `test/` folder) would make an import of a same-named library count as own code. Consider having `own_path` accept a `<prefix>/` folder only where it holds a .py file.
- Note 14, the plan check: tests/test_overrides.py's docstring describes per-step overrides (FR-112). If the FR-206 settings cases go there, update the docstring. If the test writer checks the refusal messages with `pytest.raises(match=...)`, the expected strings contain `[`, `]` and `.`, so wrap them in `re.escape`.

### The estimate

About 8 agent steps after approval: write tests, red, build, test, breaks, review, document and converge. The change is medium-sized, near runs 293 and 291:
- Part B: about 130 lines in glue.py, 25 in inputs.py, 20 in config.py, four prompt sections and one requirement.
- Tests: about 200 lines over one scenario file, test_glue.py and one test_overrides table.
- Part A: about 90 lines, the orchestrator's.

Roughly 75–90 minutes of steps and $22–28: above run 293 ($18.69), with more reader and test surface, and below run 289 ($30.97).

Beside it, from the factory's own records, the last 5 runs of this kind on this codebase that were accepted:

- Run 293 (accepted, 2026-12-25): 61 minutes of steps, $18.69
- Run 291 (accepted, 2026-12-25): 76 minutes of steps, $19.97
- Run 289 (accepted, 2026-12-24): 85 minutes of steps, $30.97
- Run 270 (accepted, 2026-12-21): 68 minutes of steps, $19.84
- Run 267 (accepted, 2026-12-20): 32 minutes of steps, $6.76

### Notes raised on this plan, not taken into it

Notes never hold the dialogue open; the plan above is what is built. Take any into the plan by its number when you agree: factory agree --take <number>.

- Note 2, the architect: In Part A's factory/checks.py, then_steps_check also calls _parsed on the current file (line 306), not only on the base copy; since Part A deletes _parsed, say that call becomes glue.parsed too.
- Note 8, the plan check: Every file inside the vocabulary or drivers is skipped, so a scenario glue file placed under tests/steps/ escapes the check entirely. Consider judging any file that binds scenarios (`@scenario` or `scenarios(...)`) wherever it lives, or list this beside the 'vocabulary and drivers are not judged' item in the backlog.
- Note 11, the plan check: Verified by reading .venv/lib/python3.14/site-packages/pytest_bdd/parsers.py: `parsers.parse`, `re`, `cfparse` and `string` are classes that take the sentence as their first argument, so taking 'the first string argument of a call there' is right for pytest-bdd.
- Note 13, the plan check: Part A's new one-line `_then_steps` body comes to about 121 characters, one over this codebase's `line_length` of 120. Wrap it, so a later step that touches the line is not flagged.

## How it follows the ideals

- Well-defined layers with explicit interfaces: glue.py is a named control layer that reads and returns. checks.py alone decides warn or refuse, in one helper, _glue_reached. inputs.py only presents what glue.py read.
- Readable top to bottom: each reader is a short named function (is_glue, imports, own_path, reaching_past, step_sentences, driver_names), and the gate spells out its decision in plain statements, not a compressed expression.
- Following Python's paradigms: the plan uses the standard ast module and the dataclass settings the codebase already has, and names nothing after another language's idioms.
- Parametrised tests: each rule (reaching_past, step_sentences, driver_names, _glue_layers, the prompts given glue_layers, the settings refusals) is one table of cases, and the guard rows are named for already_true.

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
| recheck_plan | 1 | passed |
| baseline | 1 | passed |
| write_tests | 1 | passed |
| red | 1 | passed |
| build | 1 | passed |
| test | 1 | passed |
| write_tests | 2 | passed |
| red | 2 | check: tests_fail_first (the new tests pass before anything was built, so they do not describe the change: See…) |
| write_tests | 3 | passed |
| red | 3 | check: tests_fail_first (the new tests pass before anything was built, so they do not describe the change: See…) |
| write_tests | 4 | passed |
| red | 4 | passed |
| build | 2 | passed |
| test | 2 | check: tests_pass (failed: tests.test_glue::test_the_vocabulary_offers_each_step_sentence_with_its_file[files0-vocabulary0-sentences0], tests.test_glue::test_the_vocabulary_offers_each_step_sentence_with_its_file[files1-vocabulary1-sentences1], tests.test_glue::test_the_vocabulary_offers_each_step_sentence_with_its_file[files2-vocabulary2-sentences2], tests.test_glue::test_the_vocabulary_offers_each_step_sentence_with_its_file[files3-vocabulary3-sentences3], tests.test_glue::test_the_vocabulary_offers_each_step_sentence_with_its_file[files4-vocabulary4-sentences4] and 5 more) |
| build | 3 | passed |
| test | 3 | passed |
| write_tests | 5 | passed |
| red | 5 | passed |
| build | 4 | passed |
| test | 4 | check: tests_pass (failed: tests.test_glue::test_the_test_writer_is_told_the_vocabulary_drivers_and_what_befalls_glue_past_them[naming neither], tests.test_glue::test_the_test_writer_is_told_the_vocabulary_drivers_and_what_befalls_glue_past_them[refusing], tests.test_glue::test_the_test_writer_is_told_the_vocabulary_drivers_and_what_befalls_glue_past_them[still moving over], tests.test_glue::test_the_test_writer_is_told_the_vocabulary_drivers_and_what_befalls_glue_past_them[drivers only], tests.test_glue::test_the_test_writer_is_told_the_vocabulary_drivers_and_what_befalls_glue_past_them[vocabulary only]) |
| build | 5 | passed |
| test | 5 | passed |
| write_tests | 6 | passed |
| red | 6 | passed |
| build | 6 | passed |
| test | 6 | passed |
| write_tests | 7 | passed |
| red | 7 | check: tests_fail_first (the new tests pass before anything was built, so they do not describe the change: See…) |
| write_tests | 8 | passed |
| red | 8 | passed |
| build | 7 | passed |
| test | 7 | check: tests_pass (failed: tests.test_glue::test_the_manual_says_how_a_codebases_glue_is_held_to_its_vocabulary_and_drivers[the three settings], tests.test_glue::test_the_manual_says_how_a_codebases_glue_is_held_to_its_vocabulary_and_drivers[warn until moved, then refuse], tests.test_glue::test_the_manual_says_how_a_codebases_glue_is_held_to_its_vocabulary_and_drivers[what counts as own code], tests.test_glue::test_the_manual_says_how_a_codebases_glue_is_held_to_its_vocabulary_and_drivers[the test writer's input], tests.test_glue::test_the_manual_says_how_a_codebases_glue_is_held_to_its_vocabulary_and_drivers[the check and the smell] and 1 more) |
| build | 8 | passed |
| test | 8 | check: tests_pass (failed: tests.test_glue::test_the_manual_says_how_a_codebases_glue_is_held_to_its_vocabulary_and_drivers[the three settings], tests.test_glue::test_the_manual_says_how_a_codebases_glue_is_held_to_its_vocabulary_and_drivers[warn until moved, then refuse], tests.test_glue::test_the_manual_says_how_a_codebases_glue_is_held_to_its_vocabulary_and_drivers[what counts as own code], tests.test_glue::test_the_manual_says_how_a_codebases_glue_is_held_to_its_vocabulary_and_drivers[the test writer's input], tests.test_glue::test_the_manual_says_how_a_codebases_glue_is_held_to_its_vocabulary_and_drivers[the check and the smell] and 1 more) |
| build | 9 | passed |
| test | 9 | passed |
| propose_breaks | 1 | passed |
| try_breaks | 1 | passed |
| check_survivors | 1 | passed |
| check_scenario_breaks | 1 | passed |
| architecture_review | 1 | passed |
| document | 1 | passed |
| converge | 1 | check: verdict (The Then step 'it is given the vocabulary's step sentences and the drivers, to reuse before it writes new ones' (tests/test_steps_and_drivers.py, _shown) only…) |
| strengthen_tests | 1 | passed |
| test | 10 | passed |
| propose_breaks | 2 | passed |
| try_breaks | 2 | passed |
| check_survivors | 2 | passed |
| check_scenario_breaks | 2 | passed |
| architecture_review | 2 | passed |
| document | 2 | passed |
| converge | 2 | passed |
| retro | 1 | passed |
| finish | 1 | passed |

**Outcome: accepted.** the tests pass and the review found the result matches the request, the plan and the ideals

## The scenarios, one at a time

| Scenario | Failing (red) | Passing (test) | Commit |
|----------|---------------|----------------|--------|
| features/steps-and-drivers.feature: Glue that reaches past the drivers is refused | failed (18 failing) | passed | `f7bd740611` |
| features/steps-and-drivers.feature: Glue that speaks only through the drivers is accepted | failed (10 failing) | passed | `1b8fa2e098` |
| features/steps-and-drivers.feature: A codebase still moving over is only warned | failed (5 failing) | passed | `21be520866` |
| features/steps-and-drivers.feature: The test writer is shown the vocabulary to reuse | failed (5 failing) | passed | `d30298a5d6` |
| features/steps-and-drivers.feature: A codebase that keeps no drivers is not checked | failed (6 failing) | passed | `e42cf43634` |

## The review: accept

- Every item of the approved plan is in place. Part A is in checks.py, workflows.py, config.py, workspace.py, inputs.py and the manual. Part B is in glue.py, inputs._glue_layers, config._check_glue, the four prompt sections and FR-206 in spec.md, which matches the plan's wording.
- All five of the operator's scenarios in features/steps-and-drivers.feature are bound, and each Then step asserts what its sentence says. Scenario 1: the first write_tests fails glue_through_drivers, naming tests/test_x.py: nums.add and tests/drivers/, and the run goes back to write_tests. Scenario 2: the check passes and red fails because double() is missing. Scenario 3: the run is accepted, and the record's smells name glue_past_drivers and the reach. Scenario 4: the prompt holds the sentence, the driver and add_up, after the instruction to reuse them. Scenario 5: the check passes on a refusing codebase that names neither setting, and red fails for its own reason.
- S9 (one home): inputs._glue_layers repeats two pieces of the hand-built checks._glue_said and checks._glue_reached. The first is the `", ".join(settings.step_vocabulary) or "none named"` lines for both settings. The second is the warn-versus-refuse test. The plan asked for both halves, and the architect has logged the fix (a config.glue_refuses and glue.layers/where), half of which is hand-built. Until it is done, a change to the fail-safe or a third mode could leave the prompt promising what the gate does not do.
- S9 in the tests: tests/test_glue.py's held_to_layers repeats the manual-reading and whitespace-flattening helpers that tests/test_coordinator.py and conftest.section already have. It also checks for `glue_layers` again, which tests/test_docs.py already checks for every input. Two more Workspace.create(...) spellings were added. The architect logged all of these as backlog suggestions.
- Readability: in tests/test_steps_and_drivers.py, the When step 'a run's scenario glue uses the codebase's own code directly' picks between two whole scripts on a ctx['goes_on'] flag that two Given steps set. A reader has to know which Given ran to know what the When does. The architect logged this; it is a candidate for the first tests-tidy run.
- Warn mode is shown end to end only on write_tests (scenario 3). The table test and the tidy-tests test cover the refuse path on the other steps' wiring. No test drives a warning smell through mend_tests, strengthen_tests or tidy_tests, though the same Step tuples make them identical.
- No doc is made untrue. The manual's tidy section ('the tidy step, the tests again') is still accurate now that a refused tidy_tests goes back to itself. The CHANGELOG's 'Not yet covered' list matches what was built.
- At merge: this codebase's own .factory.toml names no vocabulary or drivers, so FR-206 does not yet apply to the factory's own glue. This is the operator's decision, as the plan and the CHANGELOG say.

## Sprint review

For the operator at merge: what to take into the next request.

### Unbuilt

- none

### Requirement changes proposed

- none

### Ideals reported broken

- S9, 'a plan MUST NOT add code that repeats what existing code already does; it MUST give the repeated thing one home': inputs._glue_layers repeats checks._glue_said's 'none named' joining of both settings, and checks._glue_reached's warn-versus-refuse test. tests/test_glue.py's held_to_layers repeats existing manual-reading helpers. Both are small, both follow the approved plan, and both are logged in docs/backlog.md for a tidy.

### Implementation details

- glue.own_path counts a root, src/ or test-path folder as own code only where it holds a .py file (factory/glue.py _found_in). This is plan note 12, which was taken into the plan.
- glue.python_files is the one helper for 'the .py files under these file-or-folder entries, skipping __pycache__', used by step_sentences and driver_names (plan note 3, taken). pytest-bdd's binders are the constants BINDER and BINDER_ALL beside STEP_WORDS (plan note 4, taken).
- glue.imports returns its (module, line) pairs sorted by line. The plan did not ask for an order, and nothing required depends on it.
- The 'each test-writer step' test collects its steps from workflows.WORKFLOWS, not from workflows.STEPS and TIDY_TESTS. It also checks that glue_through_drivers is among each step's checks and glue_past_drivers among its smells (plan note 9, taken).
- tests/test_glue.py adds a test the plan did not list: a parametrised check that the manual's FR-206 section names the settings, the input, the check, the smell and the four steps.
- tests/test_overrides.py checks refusal messages with substring tests rather than pytest.raises(match=...), so the re.escape point in note 14 does not arise. Its docstring was updated as note 14 asks.
- The 'not named' table for reaching_past puts the driver import and the vocabulary import in one row. The plan's own-code table adds a row for a conftest fixture import.
- Part A's then_steps_check also changed its reading of the current file from _parsed to glue.parsed (checks.py:306). That is the substance of note 2, which was not taken. It is in the orchestrator's hand-built Part A, not the build.

### Architect's warnings

- none

### Architect's suggestions

- In factory/checks.py, have _test_functions call glue.python_files(ctx.checkout.path, ctx.target_config.test_paths) instead of its own rglob, which reads nothing for a file entry, so listing the Python files under these entries has one home (hand-built: the orchestrator).
- In tests/test_glue.py, replace held_to_layers' own manual reading, section splitting and whitespace flattening with read and flat moved from tests/test_coordinator.py into tests/conftest.py, and drop the glue_layers row that tests/test_docs.py already checks.
- Give tests/conftest.py one checkout_of(target, tmp_path) for the Workspace.create(target, tmp_path / 'ws', ..., git(target, 'rev-parse', 'HEAD')) call now written out in nine test files, two of them added by this run.

## What changed

A codebase can now keep a step vocabulary and drivers, and its scenario glue is held to them (FR-206). Three new `.factory.toml` settings name them: `step_vocabulary` and `drivers` (committed files or folders under `test_paths`, never a whole test path) and `glue_check` (`warn`, the default, or `refuse`). Where a codebase names either, an import of its own code that a run adds to its scenario glue, past the vocabulary and drivers, fails `glue_through_drivers` and is sent back to the same step on `write_tests`, `mend_tests`, `strengthen_tests` and `tidy_tests` under `refuse`. Under `warn` it is only recorded as the smell `glue_past_drivers`. Those four steps are also given a new `glue_layers` input listing the vocabulary's step sentences and the drivers' public names to reuse. A codebase that names neither is not checked. To see it, run `pytest tests/test_steps_and_drivers.py tests/test_glue.py tests/test_overrides.py`. The manual has a new section, "Scenario glue speaks through a step vocabulary and drivers", plus the `glue_layers` input and the `glue.py` map row. The changelog entry corrects the factory's measurements: after the build (test, attempt 10), 1729 passed, 67 skipped, 5 deselected; the run added 413 lines of tests, over the budget of 300. The build recorded one smell: the FR-206 line in `spec.md` is 1049 characters, over the line length of 120. Things the operator should know: fixtures imported from `conftest.py` count as own code, so a codebase moving to `refuse` should name that file as a driver. Only imports the run added are judged. Glue placed inside the vocabulary or drivers, and the vocabulary and drivers themselves, are not judged. Dynamic imports are not read. This codebase's own `.factory.toml` names no vocabulary, so it stays unchecked until its tests-tidy runs.

## Smells

Measured by the factory and reported, never a reason a step went back: tidy them at merge or in a later tidy.

- build (attempt 1), lines_within_length: these added lines are longer than this codebase's 120, counting indentation: specs/001-near-loop-factory/spec.md:440 (1049)

## What the factory measured

- The tests after the build, as the factory ran them (test, attempt 10): passed. The test command's last line: `1729 passed, 67 skipped, 5 deselected, 2 warnings in 487.04s (0:08:07)`
- Lines of tests this run added: 413; the codebase's budget for one run: 300, so over it.
- Lines of tests this run removed or rewrote: 2; test files deleted: none. A test cut removes lines: none were cut only if this is 0.
- Smells found: build (attempt 1), lines_within_length: these added lines are longer than this codebase's 120, counting indentation: specs/001-near-loop-factory/spec.md:440 (1049)
- Coverage: not measured on this codebase.

## The tests before and after the build

### Before the build

```text
.......................................FFFFFF........................... [ 91%]
.......                                                                  [100%]
=================================== FAILURES ===================================
_ test_the_manual_says_how_a_codebases_glue_is_held_to_its_vocabulary_and_drivers[the three settings] _

stated = ('`step_vocabulary`', '`drivers`', '`glue_check`')

    @pytest.mark.fr("FR-206")
    @pytest.mark.parametrize("stated", [
        ("`step_vocabulary`", "`drivers`", "`glue_check`"),
        ("warn", "refuse", ".factory.toml"),                         # warn first, then refuse once the glue has moved
        ("src/", "conftest.py"),                                     # own code, and shared fixtures counting as it
        ("`glue_layers`",),
        ("`glue_through_drivers`", "`glue_past_drivers`"),
        ("`write_tests`", "`mend_tests`", "`strengthen_tests`", "`tidy_tests`"),
    ], ids=["the three settings", "warn until moved, then refuse", "what counts as own code", "the test writer's input",
            "the check and the smell", "on every test-writer step"])
    def test_the_manual_says_how_a_codebases_glue_is_held_to_its_vocabulary_and_drivers(stated):
        said = held_to_layers()
>       assert said, "the manual has no section naming `step_vocabulary`"
E       AssertionError: the manual has no section naming `step_vocabulary`
E       assert ''

tests/test_glue.py:196: AssertionError
_ test_the_manual_says_how_a_codebases_glue_is_held_to_its_vocabulary_and_drivers[warn until moved, then refuse] _

stated = ('warn', 'refuse', '.factory.toml')

    @pytest.mark.fr("FR-206")
    @pytest.mark.parametrize("stated", [
        ("`step_vocabulary`", "`drivers`", "`glue_check`"),
        ("warn", "refuse", ".factory.toml"),                         # warn first, then refuse once the glue has moved
        ("src/", "conftest.py"),                                     # own code, and shared fixtures counting as it
        ("`glue_layers`",),
        ("`glue_through_drivers`", "`glue_past_drivers`"),
        ("`write_tests`", "`mend_tests`", "`strengthen_tests`", "`tidy_tests`"),
    ], ids=["the three settings", "warn until moved, then refuse", "what counts as own code", "the test writer's input",
            "the check and the smell", "on every test-writer step"])
    def test_the_manual_says_how_a_codebases_glue_is_held_to_its_vocabulary_and_drivers(stated):
        said = held_to_layers()
>       assert said, "the manual has no section naming `step_vocabulary`"
E       AssertionError: the manual has no section naming `step_vocabulary`
E       assert ''

tests/test_glue.py:196: AssertionError
_ test_the_manual_says_how_a_codebases_glue_is_held_to_its_vocabulary_and_drivers[what counts as own code] _

stated = ('src/', 'conftest.py')

    @pytest.mark.fr("FR-206")
    @pytest.mark.parametrize("stated", [
        ("`step_vocabulary`", "`drivers`", "`glue_check`"),
        ("warn", "refuse", ".factory.toml"),                         # warn first, then refuse once the glue has moved
        ("src/", "conftest.py"),                                     # own code, and shared fixtures counting as it
        ("`glue_layers`",),
        ("`glue_through_drivers`", "`glue_past_drivers`"),
        ("`write_tests`", "`mend_tests`", "`strengthen_tests`", "`tidy_tests`"),
    ], ids=["the three settings", "warn until moved, then refuse", "what counts as own code", "the test writer's input",
            "the check and the smell", "on every test-writer step"])
    def test_the_manual_says_how_a_codebases_glue_is_held_to_its_vocabulary_and_drivers(stated):
        said = held_to_layers()
>       assert said, "the manual has no section naming `step_vocabulary`"
E       AssertionError: the manual has no section naming `step_vocabulary`
E       assert ''

tests/test_glue.py:196: AssertionError
_ test_the_manual_says_how_a_codebases_glue_is_held_to_its_vocabulary_and_drivers[the test writer's input] _

stated = ('`glue_layers`',)

    @pytest.mark.fr("FR-206")
    @pytest.mark.parametrize("stated", [
        ("`step_vocabulary`", "`drivers`", "`glue_check`"),
        ("warn", "refuse", ".factory.toml"),                         # warn first, then refuse once the glue has moved
        ("src/", "conftest.py"),                                     # own code, and shared fixtures counting as it
        ("`glue_layers`",),
        ("`glue_through_drivers`", "`glue_past_drivers`"),
        ("`write_tests`", "`mend_tests`", "`strengthen_tests`", "`tidy_tests`"),
    ], ids=["the three settings", "warn until moved, then refuse", "what counts as own code", "the test writer's input",
            "the check and the smell", "on every test-writer step"])
    def test_the_manual_says_how_a_codebases_glue_is_held_to_its_vocabulary_and_drivers(stated):
        said = held_to_layers()
>       assert said, "the manual has no section naming `step_vocabulary`"
E       AssertionError: the manual has no section naming `step_vocabulary`
E       assert ''

tests/test_glue.py:196: AssertionError
_ test_the_manual_says_how_a_codebases_glue_is_held_to_its_vocabulary_and_drivers[the check and the smell] _

stated = ('`glue_through_drivers`', '`glue_past_drivers`')

    @pytest.mark.fr("FR-206")
    @pytest.mark.parametrize("stated", [
        ("`step_vocabulary`", "`drivers`", "`glue_check`"),
        ("warn", "refuse", ".factory.toml"),                         # warn first, then refuse once the glue has moved
        ("src/", "conftest.py"),                                     # own code, and shared fixtures counting as it
        ("`glue_layers`",),
        ("`glue_through_drivers`", "`glue_past_drivers`"),
        ("`write_tests`", "`mend_tests`", "`strengthen_tests`", "`tidy_tests`"),
    ], ids=["the three settings", "warn until moved, then refuse", "what counts as own code", "the test writer's input",
            "the check and the smell", "on every test-writer step"])
    def test_the_manual_says_how_a_codebases_glue_is_held_to_its_vocabulary_and_drivers(stated):
        said = held_to_layers()
>       assert said, "the manual has no section naming `step_vocabulary`"
E       AssertionError: the manual has no section naming `step_vocabulary`
E       assert ''

tests/test_glue.py:196: AssertionError
_ test_the_manual_says_how_a_codebases_glue_is_held_to_its_vocabulary_and_drivers[on every test-writer step] _

stated = ('`write_tests`', '`mend_tests`', '`strengthen_tests`', '`tidy_tests`')

    @pytest.mark.fr("FR-206")
    @pytest.mark.parametrize("stated", [
        ("`step_vocabulary`", "`drivers`", "`glue_check`"),
        ("warn", "refuse", ".factory.toml"),                         # warn first, then refuse once the glue has moved
        ("src/", "conftest.py"),                                     # own code, and shared fixtures counting as it
        ("`glue_layers`",),
        ("`glue_through_drivers`", "`glue_past_drivers`"),
        ("`write_tests`", "`mend_tests`", "`strengthen_tests`", "`tidy_tests`"),
    ], ids=["the three settings", "warn until moved, then refuse", "what counts as own code", "the test writer's input",
            "the check and the smell", "on every test-writer step"])
    def test_the_manual_says_how_a_codebases_glue_is_held_to_its_vocabulary_and_drivers(stated):
        said = held_to_layers()
>       assert said, "the manual has no section naming `step_vocabulary`"
E       AssertionError: the manual has no section naming `step_vocabulary`
E       assert ''

tests/test_glue.py:196: AssertionError
- generated json file: /home/twillis/.tomfactory/workspaces/294/scenario-report.json -
=========================== short test summary info ============================
FAILED tests/test_glue.py::test_the_manual_says_how_a_codebases_glue_is_held_to_its_vocabulary_and_drivers[the three settings]
FAILED tests/test_glue.py::test_the_manual_says_how_a_codebases_glue_is_held_to_its_vocabulary_and_drivers[warn until moved, then refuse]
FAILED tests/test_glue.py::test_the_manual_says_how_a_codebases_glue_is_held_to_its_vocabulary_and_drivers[what counts as own code]
FAILED tests/test_glue.py::test_the_manual_says_how_a_codebases_glue_is_held_to_its_vocabulary_and_drivers[the test writer's input]
FAILED tests/test_glue.py::test_the_manual_says_how_a_codebases_glue_is_held_to_its_vocabulary_and_drivers[the check and the smell]
FAILED tests/test_glue.py::test_the_manual_says_how_a_codebases_glue_is_held_to_its_vocabulary_and_drivers[on every test-writer step]
6 failed, 73 passed in 15.67s
```

### After the build

```text
........................................................................ [  4%]
........................................................................ [  8%]
........................................................................ [ 12%]
........................................................................ [ 16%]
........................................................................ [ 20%]
........................................................................ [ 24%]
........................................................................ [ 28%]
........................................................................ [ 32%]
........................................................................ [ 36%]
........................................................................ [ 40%]
........................................................................ [ 44%]
........................................................................ [ 48%]
...............................ssss....................................s [ 52%]
ssssssssssssssssssssssssssssssssssssss.................................. [ 56%]
......................ssssssssssssssssssssssss.......................... [ 60%]
........................................................................ [ 64%]
........................................................................ [ 68%]
........................................................................ [ 72%]
........................................................................ [ 76%]
........................................................................ [ 80%]
........................................................................ [ 84%]
........................................................................ [ 88%]
........................................................................ [ 92%]
........................................................................ [ 96%]
....................................................................     [100%]
=============================== warnings summary ===============================
tests/test_own_code.py::test_the_factorys_own_code_is_measured_and_reported_never_failed
  /home/twillis/.tomfactory/workspaces/294/tests/test_own_code.py:37: UserWarning: The factory's own code, reported, not judged: 7801 non-blank lines; 10 of its 692 functions have a cognitive complexity over 15, the highest: factory/engine.py:next_step (42), factory/workflows.py:overridden (42), factory/operations.py:stages (32), factory/cli.py:print_run (28), factory/run_record.py:render (21), factory/checks.py:_checks_something (19), factory/agent.py:run_agent (18), factory/checks.py:envelope_valid (18), factory/run_record.py:_written_by (17), factory/driver.py:validate (16)
    warnings.warn(f"The factory's own code, reported, not judged: {non_blank_lines()} non-blank lines; "

tests/workbench/test_a_runs_cost_at_a_glance.py::test_a_runs_total_cost_is_among_its_first_facts
  /home/twillis/.tomfactory/workspaces/294/.venv/lib/python3.14/site-packages/_pytest/fixtures.py:1392: PytestRemovedIn10Warning: Session-scoped fixtures defined as instance methods are deprecated.
  Instance attributes set in the 'base_url' fixture will NOT be visible to test methods,
  as each test gets a new instance while the fixture runs only once per class.
  Use a @classmethod decorator below @pytest.fixture and set attributes on cls instead.
  See https://docs.pytest.org/en/stable/deprecations.html#class-scoped-fixture-as-instance-method
    fixturefunc = resolve_fixture_function(fixturedef, request)

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
- generated json file: /home/twillis/.tomfactory/workspaces/294/scenario-report.json -
1729 passed, 67 skipped, 5 deselected, 2 warnings in 487.04s (0:08:07)
```

## Time and cost

| Step | Attempt | Model | Outcome | Minutes | Cost |
|------|---------|-------|---------|---------|------|
| dialogue_analyst | 1 | standard | passed | 0.4 | $0.23 |
| dialogue_planner | 1 | standard | passed | 7.2 | $2.88 |
| dialogue_architect | 1 | standard | passed | 1.8 | $0.69 |
| dialogue_check | 1 | standard | passed | 2.2 | $1.01 |
| dialogue_analyst | 2 | standard | passed | 0.2 | $0.12 |
| dialogue_planner | 2 | standard | passed | 3.7 | $1.28 |
| dialogue_architect | 2 | standard | passed | 1.4 | $0.64 |
| dialogue_check | 2 | standard | passed | 4.3 | $1.77 |
| recheck_plan | 1 | standard | passed | 0.5 | $0.40 |
| baseline | 1 | - | passed | 8.0 | $0.00 |
| write_tests | 1 | standard | passed | 4.9 | $1.77 |
| red | 1 | - | passed | 0.2 | $0.00 |
| build | 1 | standard | passed | 1.5 | $0.73 |
| test | 1 | - | passed | 0.2 | $0.00 |
| write_tests | 2 | standard | passed | 3.5 | $1.37 |
| red | 2 | - | check | 8.2 | $0.00 |
| write_tests | 3 | standard | passed | 0.7 | $0.38 |
| red | 3 | - | check | 8.3 | $0.00 |
| write_tests | 4 | standard | passed | 3.1 | $1.26 |
| red | 4 | - | passed | 0.2 | $0.00 |
| build | 2 | standard | passed | 0.5 | $0.36 |
| test | 2 | - | check | 0.2 | $0.00 |
| build | 3 | standard | passed | 0.5 | $0.42 |
| test | 3 | - | passed | 0.2 | $0.00 |
| write_tests | 5 | standard | passed | 3.4 | $1.31 |
| red | 5 | - | passed | 0.2 | $0.00 |
| build | 4 | standard | passed | 1.9 | $1.06 |
| test | 4 | - | check | 0.2 | $0.00 |
| build | 5 | standard | passed | 0.6 | $0.51 |
| test | 5 | - | passed | 0.2 | $0.00 |
| write_tests | 6 | standard | passed | 1.3 | $0.77 |
| red | 6 | - | passed | 0.3 | $0.00 |
| build | 6 | standard | passed | 0.4 | $0.43 |
| test | 6 | - | passed | 0.3 | $0.00 |
| write_tests | 7 | standard | passed | 0.4 | $0.26 |
| red | 7 | - | check | 8.5 | $0.00 |
| write_tests | 8 | standard | passed | 1.8 | $0.94 |
| red | 8 | - | passed | 0.3 | $0.00 |
| build | 7 | standard | passed | 0.2 | $0.32 |
| test | 7 | - | check | 8.2 | $0.00 |
| build | 8 | standard | passed | 0.4 | $0.31 |
| test | 8 | - | check | 8.2 | $0.00 |
| build | 9 | standard | passed | 0.2 | $0.28 |
| test | 9 | - | passed | 8.2 | $0.00 |
| propose_breaks | 1 | standard | passed | 1.0 | $0.50 |
| try_breaks | 1 | - | passed | 2.8 | $0.00 |
| check_survivors | 1 | - | passed | 0.0 | $0.00 |
| check_scenario_breaks | 1 | - | passed | 0.0 | $0.00 |
| architecture_review | 1 | standard | passed | 1.0 | $0.72 |
| document | 1 | light | passed | 0.5 | $0.02 |
| converge | 1 | standard | check | 0.8 | $0.61 |
| strengthen_tests | 1 | standard | passed | 0.2 | $0.19 |
| test | 10 | - | passed | 8.2 | $0.00 |
| propose_breaks | 2 | standard | passed | 1.1 | $0.59 |
| try_breaks | 2 | - | passed | 2.8 | $0.00 |
| check_survivors | 2 | - | passed | 0.0 | $0.00 |
| check_scenario_breaks | 2 | - | passed | 0.0 | $0.00 |
| architecture_review | 2 | standard | passed | 1.2 | $0.74 |
| document | 2 | middle | passed | 0.3 | $0.24 |
| converge | 2 | standard | passed | 1.4 | $0.78 |
| retro | 1 | light | passed | 1.0 | $0.01 |
| finish | 1 | - | passed | 0.0 | $0.00 |

Total: 129.3 minutes of steps, $25.88.
Waiting for the operator, and between steps: 13.6 minutes.
The dialogue's speakers: $8.62 in all, the sum of their rows above.

## Commits on the run's branch

- `9471723 Plan: scenario glue speaks through the step vocabulary and drivers…`
- `ad23122 Tests for scenario 1/5: Glue that reaches past the drivers is refused`
- `f7bd740 Build for scenario 1/5: Glue that reaches past the drivers is refused`
- `64e00cb Tests for scenario 2/5: Glue that speaks only through the drivers is…`
- `1b8fa2e Build for scenario 2/5: Glue that speaks only through the drivers is…`
- `d0449ac Tests for scenario 3/5: A codebase still moving over is only warned`
- `21be520 Build for scenario 3/5: A codebase still moving over is only warned`
- `bfedaf2 Tests for scenario 4/5: The test writer is shown the vocabulary to reuse`
- `d30298a Build for scenario 4/5: The test writer is shown the vocabulary to reuse`
- `18a9b92 Tests for scenario 5/5: A codebase that keeps no drivers is not checked`
- `e42cf43 Build for scenario 5/5: A codebase that keeps no drivers is not checked`
- `5421b48 Backlog: A clean layering: glue.py only reads, the warn/refuse…`
- `683de84 Docs: This run lets a codebase keep a step vocabulary and drivers…`
- `c0aa1d5 Tests strengthened…`
- `d2334a4 Backlog: A clean split: glue.py reads and returns, checks.py and…`
- `25777d4 Docs: A codebase can now keep a step vocabulary and drivers, and its…`
- `30d03fa Retro: The shared step vocabulary and drivers were built and converged…`
