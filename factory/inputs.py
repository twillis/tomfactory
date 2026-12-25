"""Control: a prompt's inputs. Everything a step's prompt may ask for, by name, each gathered by one small function.

A step's entry lists the inputs its prompt uses (`inputs=` in workflows.py); the driver gathers exactly those from
`INPUTS` and fills them into the prompt's {{placeholders}} with `fill`. Nothing here decides anything: each function
reads the run's records, its checkout, its codebase's settings, or what the driver handed it (the scenario), and
returns text.
"""
import functools
import pathlib
import re
from dataclasses import dataclass

from factory import checks, config, dialogue, glue, outline, records, run_record, speckit, workflows, workspace
from factory.workspace import Workspace

NO_IDEALS = "No ideals have been stated."
RULINGS_INDEX = "rulings.md"    # a standing document by this name indexes the operator's rulings: read first (FR-157)


@dataclass
class Sources:
    """What an input is made from. Plans and finished steps are read once, when first needed."""
    store: object
    run: object
    checkout: Workspace
    settings: object
    prompts_dir: pathlib.Path
    standing: tuple | None = None
    built_on: list | None = None
    scenario: object = None         # in a run built one scenario at a time, where it stands (records.Building)

    @functools.cached_property
    def plans(self):
        return self.store.query("plans", {"run_id": self.run.id})

    @functools.cached_property
    def finished(self):
        return [record for record in self.store.query("steps", {"run_id": self.run.id}) if record.ended_at]


def _request(src):
    """The request, as the operator has amended it when sending plans back."""
    comments = [plan.comment for plan in src.plans if plan.decision == "revised" and plan.comment]
    if not comments:
        return src.run.request
    return (src.run.request + "\n\nThe operator added, when sending an earlier plan back:\n"
            + "\n".join(f"- {comment}" for comment in comments))


def _plan(src):
    """The plan last approved; or, before any approval, the latest one written.

    A step between the planner and the operator (the plan check) comes before any plan has
    been shown to him, so it reads the planner's own reply (FR-095).
    """
    approved = [plan for plan in src.plans if plan.decision == "approved"]
    if approved:
        return approved[-1].text
    written = [s.produced.get("plan") for s in src.finished if isinstance(s.produced, dict) and s.produced.get("plan")]
    return written[-1] if written else (src.plans[-1].text if src.plans else "")


def _sent_back(src):
    """The latest plan, if the operator sent it back."""
    return src.plans[-1] if src.plans and src.plans[-1].decision == "revised" else None


def _test_files(src):
    return "\n".join(checks.run_test_files(src.checkout, src.settings))


def _limits(src):
    """The limits the codebase sets on what a writer adds, to write within from the start (FR-153, FR-172). They are
    measured after the step, as smells (FR-107), and never send work back."""
    settings = src.settings
    length, budget = settings.line_length, settings.test_budget_lines
    unmeasured = ", ".join(settings.docs_paths)
    longest = (f"{length} characters, counting indentation, for each line you add to code or tests (lines under"
               f" {unmeasured} are not measured)" if length else "this codebase sets no longest line")
    tests = f"{budget} lines at most" if budget else "this codebase sets no budget"
    complexity = (f"{settings.readability_limit} at most for each function the build or a code tidy adds or changes"
                  if settings.readability_measured else "this codebase measures no cognitive complexity")
    return (f"- The longest line: {longest}.\n- The tests one run adds: {tests}.\n"
            f"- Cognitive complexity: {complexity}.\n\n"
            "The factory measures these after you finish and reports what is over them to the operator. They never"
            " send work back, so they are no reason to leave a thing out: write within them from the start.")


def _failure(src):
    """What went wrong last time, with what the command printed if one ran."""
    finished = [s for s in src.finished if s.name != workflows.MERGE.name]     # the merge's failure is not the step's
    if not finished or finished[-1].passed or finished[-1].failure == "question":
        return ""       # an answered question is not a failure; the answer is given with the questions
    failed = next((c for c in finished[-1].checks or [] if not c["passed"]), None)
    if not failed:      # the agent program failed: say what it said, not only that it failed (FR-094)
        said = (finished[-1].produced or {}).get("error") if isinstance(finished[-1].produced, dict) else None
        return f"{finished[-1].failure}: {said}" if said else str(finished[-1].failure)
    named = run_record.failing_tests(failed.get("failing"), shown=checks.FAILING_KEPT, messages=True)
    return (f"{failed['name']}: {failed['note']}" + (f"\nThe test report names as failing: {named}" if named else "")
            + (f"\n{failed['output']}" if failed.get("output") else ""))


def _defective_tests(src):
    """The tests the builder's latest report names as defective, and those its earlier reports in the run named,
    already sent to the test writer (FR-150)."""
    reports = records.defect_reports(src.store, src.run.id)
    if not reports:
        return "The builder named no test."
    *earlier, latest = [", ".join(report) or "none named" for report in reports]
    return f"This report names: {latest}" + "".join(f"\nAn earlier report in this run named: {e}" for e in earlier)


def _failing_tests(src):
    """What the latest run of the tests named as failing, from the codebase's test report, each with its message
    (FR-141, FR-150); or that there was no report to read."""
    ran = _checks_named(src, checks.TEST_RUNS)
    if not ran or ran[-1][1].get("failing") is None:
        return "There is no test report to read: this codebase names none, or the tests wrote none."
    step, check = ran[-1]
    named = run_record.failing_tests(check["failing"], shown=checks.FAILING_KEPT, messages=True)
    return f"At the {step.name} step (attempt {step.attempt}) the report named as failing: {named or 'no test'}"


def _red_output(src):
    """What the new tests said before the build, from the step that saw them fail."""
    reds = [r for r in src.finished if (r.produced or {}).get("output")
            and any(c["name"] == "tests_fail_first" for c in r.checks or [])]
    return reds[-1].produced["output"] if reds else ""


def _scenario(src):
    """The scenario this step works on, in a run built one at a time (FR-205), as the driver handed it; it reads no
    records. "" where it was handed none, or after the last. Its runner's one-scenario binding is named, with
    pytest-bdd's `@scenario` as the example."""
    building = src.scenario
    if building is None or building.now is None:
        return ""
    feature, _, title = building.now.partition(": ")
    which = f"{len(building.built) + 1} of {len(building.to_build)}"
    later = ", ".join(f"`{name}`" for name in building.later) or "none, it is the last"
    return (f"This step works on scenario {which} of the operator's, `{building.now}`. Write or build only for it,"
            " and for the plan's tests its build makes pass (a test that serves no scenario goes with the first)."
            " Bind it alone, with your runner's one-scenario binding (with pytest-bdd, for example,"
            f" `@scenario(\"{feature}\", \"{title}\")`, never `scenarios(...)` over the whole file). The feature path"
            " above is from the codebase's root; the binding's path is usually relative to the test module (with"
            " pytest-bdd, or to `bdd_features_base_dir`). The scenarios after it are not yet yours, and red refuses"
            f" one bound before its turn: {later}.")


def _glue_layers(src):
    """The codebase's step vocabulary and drivers, for the test writer to reuse before writing new ones, and what
    befalls glue that reaches past them (FR-206). It reads only the settings and the checkout."""
    settings = src.settings
    if not settings.step_vocabulary and not settings.drivers:
        return "This codebase keeps no step vocabulary or drivers, so its scenario glue is not held to them."
    if settings.glue_check == config.GLUE_WARN:
        befalls = "is recorded for the operator while this codebase moves its glue over"
    else:
        befalls = "is sent back at this step"
    vocabulary = ", ".join(settings.step_vocabulary) or "none named"
    drivers = ", ".join(settings.drivers) or "none named"
    sentences = glue.step_sentences(src.checkout.path, settings)
    offered = glue.driver_names(src.checkout.path, settings)
    return (f"This codebase's scenarios speak through its step vocabulary ({vocabulary}) and drivers ({drivers})."
            " Reuse a step sentence below before writing a new one. A new step goes in the vocabulary, and code that"
            " reaches the system goes in a driver, never in the glue. Scenario glue that imports the codebase's own"
            f" code past them {befalls}.\n\n"
            "The vocabulary's steps:\n" + ("\n".join(f"- {line}" for line in sentences) or "none yet") + "\n\n"
            "The drivers:\n" + ("\n".join(f"- {line}" for line in offered) or "none yet"))


def _test_output(src):
    outputs = [r.produced["output"] for r in src.finished if r.kind == "code" and (r.produced or {}).get("output")]
    return outputs[-1] if outputs else ""


def _friction(src):
    """What each agent said made its step harder, in its own words (FR-092)."""
    said = [f"- {s.name} (attempt {s.attempt}): {item}" for s in src.finished if isinstance(s.produced, dict)
            for item in s.produced.get("friction") or []]
    return "\n".join(said) or "No agent said anything made its step harder."


def _readability(src):
    """What the run changed that the readability and shape smells flagged (FR-149, FR-174): the latest finding of
    each step that measured each, so a step sent back and done again is told once."""
    latest = {(s.name, c["name"]): c for s, c in _checks_named(src, ("readable", "shapes"))}
    flagged = [f"- {name}: {check['note']}" for (name, _), check in latest.items() if not check["passed"]]
    return "\n".join(flagged) or ("No function this run changed scored over the codebase's limit or fits no accepted"
                                  " shape, or this codebase measures neither.")


def _operator_feedback(src):
    """Everything the operator wrote during the run, verbatim: comments sent back with a plan, and answers."""
    said = [f"- Sent back with: {p.comment}" for p in src.plans if p.decision == "revised" and p.comment]
    said += [f"- Asked \"{q.question}\", the operator answered: {q.answer}"
             for q in src.store.query("questions", {"run_id": src.run.id}) if q.answered_by == "operator"]
    return "\n".join(said) or "The operator approved without comment."


def _asked(src):
    """Every question the run's planning dialogue asked, in order, with who answered: the evidence the retro grades
    the refinement by (FR-162)."""
    asked = [q for q in src.store.query("questions", {"run_id": src.run.id}) if q.round is not None]
    if not asked:
        had_dialogue = any(s.name.startswith("dialogue_") for s in src.finished)
        return "The planning dialogue asked nothing." if had_dialogue else "This run had no planning dialogue."
    lines = []
    for q in asked:
        kind = "a measurement" if q.measure else "a question"
        who = q.answered_by or "nobody yet"
        lines.append(f"- Round {q.round}, {q.step}, {kind}, answered by {who}: {' '.join(q.question.split())}")
    return "\n".join(lines)


def _findings(src):
    """The final review's and the architect's findings, as they recorded them."""
    keep = {"converge": ("unbuilt", "details", "requirement_changes", "ideals_broken", "reasons"),
            "review": ("reasons", "ideals_broken"), "architecture_review": ("warnings", "suggestions")}
    lines = []
    for s in src.finished:
        if s.name in keep and isinstance(s.produced, dict):
            for key in keep[s.name]:
                lines += [f"- {s.name}, {key}: {item}" for item in s.produced.get(key) or []]
    return "\n".join(lines) or "Nothing was recorded."


def _planning_answers(src):
    """Every question asked in this run that has its answer, whoever asked and whoever answered: a judge is
    shown what the planner was told, a measurement above all (FR-102)."""
    answered = [q for q in src.store.query("questions", {"run_id": src.run.id}) if q.answer is not None]
    return "\n\n".join(f"The {q.asked_by}, at {q.step}, asked: {q.question}\nThe {q.answered_by} answered: {q.answer}"
                       for q in answered)


def _codebase_moved(src):
    """What the codebase gained since the dialogue read it: every restart since the plan was agreed, for the
    re-check of a plan approved or resumed after (FR-125, FR-173)."""
    moved = records.events_since(src.store, src.run.id, "restarted_from", "agreed")
    return src.checkout.moved(moved[0].payload["from"], moved[-1].payload["to"]) if moved else ""


def _standing(src):
    """Where a dialogue's speaker finds the standing documents as they are on main now (FR-134)."""
    if not src.standing:
        return ""
    head, copied = src.standing
    index = [name for name in copied if name.rsplit("/", 1)[-1].lower() == RULINGS_INDEX]
    first = "".join(f"Read first the codebase's index of rulings, `{workspace.MAIN_NOW}/{name}`, then the entries"
                    " it points to: a point a ruling settles is applied and cited, never asked (FR-157).\n\n"
                    for name in index)
    return (f"The codebase's main line has moved on since this run's checkout was made, or may have. Its standing"
            f" documents as they are there now, at {head[:10]}, are copied read-only into `{workspace.MAIN_NOW}/` in"
            " the current directory. Read the rulings and requirements there: where they differ from the checkout's"
            " own copies, they are the newer, and they stand.\n\n" + first
            + "\n".join(f"- `{workspace.MAIN_NOW}/{name}`" for name in [*index, *(n for n in copied
                                                                                if n not in index)]))


def _built_on(src):
    """Where an agent finds the developer docs of the codebases this one is built on (FR-164): their docs only, so
    what the docs do not say is asked, and the asking grades them."""
    if not src.built_on:
        return "This codebase names no other codebase it is built on."
    lines = []
    for name, head, copied in src.built_on:
        lines.append(f"This codebase is built on `{name}`. Its developer docs, as committed at {head[:10]}, are copied"
                     f" read-only into `{workspace.BUILT_ON}/{name}/` in the current directory:")
        lines += [f"- `{workspace.BUILT_ON}/{name}/{file}`" for file in copied]
    lines.append("\nLearn what it offers from these docs alone, never from its source, wherever that is installed."
                 " Where they do not say what you need (a name, a call, what it returns or refuses), ask it as a"
                 " measurement: each such question is a gap in its docs, and is recorded as one.")
    return "\n".join(lines)


ADDED_LIBRARY = ("A library this change adds is not installed until the build's first test run. Before then, the"
                 " planning dialogue asks, as a measurement, for its reference doc to be written and committed on main"
                 " before approval, and the plan names that doc. The test writer and the builder read that doc, and"
                 " the installed source after that first test run.")


def _dependencies(src):
    """Where an agent learns the libraries this codebase uses (FR-179): its own reference docs first, then what its
    setup command installed, never changed; and how a library the run adds is learned."""
    settings = src.settings
    if not settings.reference_docs and not settings.installed_path:
        return ("This codebase names no reference docs for its dependencies, and no place they are installed.\n\n"
                + ADDED_LIBRARY)
    parts = []
    if settings.reference_docs:
        listed = "\n".join(f"- `{entry}`" for entry in settings.reference_docs)
        parts.append("These are the reference docs for this codebase's dependencies, in the checkout. Learn a"
                     " library from them first:\n" + listed)
    if settings.installed_path:
        parts.append(_installed(src))
    return "\n\n".join([*parts, ADDED_LIBRARY])


def _installed(src):
    """Where the codebase's dependencies are installed, to read and never change, leaving out what it is built on."""
    where = src.settings.installed_path
    said = (f"Where the named docs do not cover a library, read its installed source and docstrings under `{where}/`,"
            " and never change them")
    if src.built_on:
        names = ", ".join(f"`{name}`" for name, _, _ in src.built_on)
        said += f", except {names}: a codebase this one is built on is learned from its docs alone, as said above"
    said += "."
    if not (src.checkout.path / where).exists():
        said += " Nothing is installed there yet: its setup command installs it before each test run."
    return said


def _what_it_uses(src):
    """What the codebase uses and where an agent learns it: the codebases it is built on (FR-164), then its own
    dependencies (FR-179)."""
    return _built_on(src) + "\n\n" + _dependencies(src)


def _probe_output(src):
    """How each run of a spike's probe went, as the factory ran it, the latest last: how it exited, and what it
    printed (FR-114)."""
    return "\n\n".join(f"{ran['note']}\n\nWhat it printed:\n\n```text\n{ran['output'].strip()}\n```"
                       for ran in checks.probe_runs(src.store, src.run.id))


def _spike_answer(src):
    """What a spike's findings said: answered or inconclusive, why, and in a sentence (FR-118)."""
    said = records.found(src.store, src.run.id)
    return "\n".join(f"{key}: {said[key]}" for key in ("outcome", "reason", "summary") if said.get(key))


def _hand_built(src):
    """The codebase's hand-built files and folders (FR-166), among which the final reviews find the operator's
    acceptance scenarios (FR-175)."""
    listed = "\n".join(f"- `{path}`" for path in src.settings.hand_built)
    return listed or "None: this codebase lists no hand-built files."


def _checks_named(src, names):
    """Each check of these names in the run's finished steps, oldest first, with the step that ran it."""
    return [(s, c) for s in src.finished for c in s.checks or [] if c["name"] in names]


def _breaks_found(src):
    """What the factory found when it broke what each new test claims (FR-185): the latest note of its check."""
    found = _checks_named(src, (checks.BREAKS_CHECK,))
    return found[-1][1]["note"] if found else ("No break was tried: this run added no tests, or this codebase names"
                                                " no red_command.")


def _untouchable(src):
    """The files no step may change, whatever its scope (FR-082, FR-166): told to the planners, so a plan gives none
    of them to a later step (FR-184)."""
    return "\n".join(f"- `{path}`" for path in (*src.settings.hand_built, *checks.PROTECTED))


# The inputs a prompt may use, by name. A new input is one entry here.
INPUTS = {
    "request": _request,
    "run_kind": lambda src: (src.prompts_dir / "run_kinds" / f"{src.run.run_kind}.md").read_text(),
    "ideals": lambda src: src.run.ideals or NO_IDEALS,
    "constitution": lambda src: (speckit.constitution_at(src.run.target, src.run.base_commit)      # FR-111
                                 or "This codebase has no constitution of its own."),
    "plan": _plan,
    "previous_plan": lambda src: _sent_back(src).text if _sent_back(src) else "",
    "comment": lambda src: (_sent_back(src).comment or "") if _sent_back(src) else "",
    "test_paths": lambda src: ", ".join(src.settings.test_paths),
    "docs_paths": lambda src: ", ".join(src.settings.docs_paths),
    "backlog_file": lambda src: src.settings.backlog_file,
    "backlog_done_file": lambda src: src.settings.backlog_done_file,
    "test_files": _test_files,
    "limits": _limits,
    "failure": _failure,
    "defective_tests": _defective_tests,
    "failing_tests": _failing_tests,
    "question": lambda src: (records.pending_question(src.store, src.run.id) or {}).get("question", ""),
    # Without the run's own record: it holds the request and the plan, which a step given the diff already has.
    "diff": lambda src: src.checkout.diff_since_base(leaving_out=run_record.name(src.run)),
    "test_output": _test_output,
    "red_output": _red_output,
    "scenario": _scenario,
    "glue_layers": _glue_layers,
    "run_facts": lambda src: "\n".join(run_record.facts(src.store, src.run)),
    "friction": _friction,
    "operator_feedback": _operator_feedback,
    "asked": _asked,
    "readability": _readability,
    "findings": _findings,
    "planning_answers": _planning_answers,
    "round": lambda src: dialogue.round_now(src.store, src.run.id),
    "dialogue": lambda src: dialogue.transcript(src.store, src.run) or "Nothing has been said yet.",
    "draft": lambda src: dialogue.draft(src.store, src.run.id),
    "similar_runs": lambda src: "\n".join(f"- {line}" for line in dialogue.similar_runs(src.store, src.run))
                                or "No run of this kind on this codebase has been accepted yet.",
    "codebase_moved": _codebase_moved,
    "standing": _standing,
    "what_it_uses": _what_it_uses,
    "to_merge": lambda src: dialogue.merge_input(src.store, src.run.id),
    "measured": lambda src: "\n".join(run_record.measured(src.store, src.run, src.checkout, src.settings)),
    "run_name": lambda src: run_record.stem(src.run),
    "branch": lambda src: src.run.branch,
    "probe_command": lambda src: src.settings.probe_command,
    "probe_output": _probe_output,
    "spike_answer": _spike_answer,
    "hand_built": _hand_built,
    "untouchable": _untouchable,
    "breaks_found": _breaks_found,
}


PLACEHOLDER = re.compile(r"\{\{(\w+)\}\}")
VERBATIM = ("failure", "probe_output", "diff")  # inputs that are raw output, not Markdown: never re-levelled (FR-173)


def fill(prompt_text, inputs, verbatim=VERBATIM) -> str:
    """Replace each {{name}} in a prompt with its input; "(none)" where there is nothing to give. A document's
    headings are pushed below the prompt's heading above its placeholder, unless the placeholder is fenced or the
    input is named in `verbatim`, as raw output that is not Markdown (FR-173). `verbatim` replaces the default, so a
    caller extends it with `(*VERBATIM, ...)`."""
    def replace(match):
        name = match.group(1)
        if name not in inputs:
            raise LookupError(f"the prompt uses {{{{{name}}}}}, which this step's entry does not list as an input")
        before = prompt_text[:match.start()]
        body = inputs[name].strip()
        if name not in verbatim and not outline.inside_fence(before):
            body = outline.nested(body, outline.section_level(before))
        return body or "(none)"
    return PLACEHOLDER.sub(replace, prompt_text)
