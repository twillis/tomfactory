"""Control: the workflows. Which steps a run goes through, in what order, for each kind of run.

Each workflow is data: a list of step entries, whose shape and rules are in engine.py. To
change what the factory does, change a workflow. Nothing here reads or writes anything.
"""
from dataclasses import replace

from factory.engine import (DEFECTIVE_TESTS, EFFORTS, END_ACCEPTED, END_AS_FOUND, FOUND, GRADES, End, Replan, Rework,
                              Step, WAIT)

# ---- the plain workflow: a change, test first ----

UNTRUE_DOC = "untrue_doc"     # a final review's verdict: a doc the change made untrue (FR-197)
_DOCS_STILL_UNTRUE = End("rejected", "a doc is still untrue after the documenter's second try (FR-197)")

# Documented before it is reviewed, so the reviewer judges the whole change.
# Given what the factory measured, so it claims nothing about tests, budget or coverage it was not (FR-136).
# The backlog is the architect's alone: it sees what the change answered and closes it (FR-144).
_DOCUMENT = Step("document", "agent", persona="documenter", capabilities="read+edit", may_change="docs_but_backlog",
                 on_pass="review", commit_after=True, model="light",
                 inputs=("request", "plan", "diff", "docs_paths", "measured", "backlog_file", "backlog_done_file"),
                 envelope={"summary": "text", "files_changed": "list"})

STEPS: list[Step] = [
    # "spec" allows spec kit's documents where the target uses spec kit, and nothing elsewhere:
    # so in this plain cycle the planner changes no file.
    Step("plan", "agent", persona="planner", capabilities="read+edit", may_change="spec", on_pass=WAIT,
         on_approve="baseline", commit_after=True, checks=("plan_edits_allowed",), smells=("plan_lines_within_length",),
         on_fail=Rework("plan"),
         inputs=("request", "run_kind", "constitution", "ideals", "previous_plan", "comment", "failure",
                 "test_paths", "docs_paths", "untouchable"),
         envelope={"plan": "text", "edits": "list", "ideals_addressed": "list", "conflicts": "list"}),

    Step("baseline", "code", on_pass="write_tests", checks=("baseline",)),

    Step("write_tests", "agent", persona="test_writer", capabilities="read+edit", may_change="tests",
         on_pass="red", checks=("tests_added", "edge_cases_stated", "no_runner_hooks", "then_steps_check",
                                "glue_through_drivers"),
         smells=("tests_within_budget", "lines_within_length", "glue_past_drivers"),
         on_fail=Rework("write_tests"),
         inputs=("request", "plan", "what_it_uses", "test_paths", "limits", "failure", "scenario", "glue_layers"),
         envelope={"summary": "text", "test_files": "list", "edge_cases": "list"}),

    Step("red", "code", on_pass="build", checks=("tests_fail_first", "scenarios_bound"),
         on_fail=Rework("write_tests"),
         commit_after=True),

    # The builder may not touch a test. One it finds no build can pass goes to the test writer (FR-097): once for
    # each test no earlier report named, and twice in a run at most (FR-150). A report naming only tests reported
    # before is not chased: the tests are run and the failure takes its usual course.
    Step("build", "agent", persona="code_writer", capabilities="read+edit", may_change="not_tests",
         on_pass="test", routes={"test_defect": Rework("mend_tests", at_most=2, then="test", once_per_test=True)},
         smells=("lines_within_length", "readable", "shapes"), on_fail=Rework("build"),
         inputs=("request", "plan", "what_it_uses", "constitution", "ideals", "test_files", "limits", "failure",
                 "scenario"),
         envelope={"summary": "text", "files_changed": "list", "verdict": "verdict", "reasons": "list",
                   DEFECTIVE_TESTS: "list"}),

    # Not on the usual path: reached only from the build. It goes on to `test`, not `red`: the build is there,
    # so a mended test is expected to pass.
    Step("mend_tests", "agent", persona="test_writer", capabilities="read+edit", may_change="tests",
         on_pass="test", checks=("no_runner_hooks", "then_steps_check", "glue_through_drivers"),
         smells=("tests_within_budget", "lines_within_length", "glue_past_drivers"),
         on_fail=Rework("mend_tests"),
         inputs=("request", "plan", "test_paths", "limits", "failure", "defective_tests", "failing_tests",
                 "glue_layers"),
         envelope={"summary": "text", "mended": "list"}),

    # A run binding the operator's scenarios builds them one at a time (FR-205): a passing `test` goes back to
    # write_tests while one is left to build, and on to the breaks after the last. A tidy builds none.
    Step("test", "code", on_pass="propose_breaks",
         checks=("tests_pass", "scenarios_pass", "no_runner_hooks", "then_steps_check"),
         smells=("coverage_holds",),
         on_fail=Rework("build"),
         commit_after=True, next_scenario="write_tests"),

    # Would each new test fail if what it claims were broken? A reviewer proposes one break of the run's own lines
    # for each; the factory makes them one at a time and puts the checkout back after each (FR-185). What it finds is
    # a smell, told to the final reviews; a test that held under its break also sends the run to strengthen_tests,
    # once (the operator's "A", 2026-12-18, after seven runs of advice: 66 of 69 caught, the one survivor fair).
    Step("propose_breaks", "agent", persona="reviewer", on_pass="try_breaks", advisory=True, may_ask=False,
         inputs=("request", "plan", "diff", "test_files"),
         envelope={"breaks": "list"}),
    Step("try_breaks", "code", on_pass="check_survivors", smells=("tests_caught_breaks",)),
    Step("check_survivors", "code", on_pass="check_scenario_breaks", checks=("no_test_survived",),
         on_fail=Rework("strengthen_tests", at_most=1, then="check_scenario_breaks")),   # found again: told, not chased
    # The operator's scenarios are held harder than other tests (FR-194): each one the run bound must fail under some
    # break, or its steps are strengthened once, and then the run is rejected; a scenario that checks nothing is not
    # told, it stops the run (the operator's "A", 2026-12-18).
    Step("check_scenario_breaks", "code", on_pass="architecture_review", checks=("scenarios_caught_breaks",),
         on_fail=Rework("strengthen_tests", at_most=1, then=End("rejected", "an operator's scenario the run bound "
                                                                   "failed under no break of its code (FR-194)"))),

    # Not on the usual path: reached only from a test that survived its break, or, in converge, from a Then step
    # whose glue asserts less than its sentence (FR-175). Once a run; it goes on to `test`, then the breaks again.
    Step("strengthen_tests", "agent", persona="test_writer", capabilities="read+edit", may_change="tests",
         on_pass="test", checks=("no_runner_hooks", "then_steps_check", "glue_through_drivers"),
         smells=("tests_within_budget", "lines_within_length", "glue_past_drivers"),
         on_fail=Rework("strengthen_tests"),
         inputs=("request", "plan", "test_paths", "limits", "failure", "glue_layers"),
         envelope={"summary": "text", "strengthened": "list"}),

    # Advice, not a gate: what the architect finds goes to a backlog, and the run carries on. It judges the functions
    # the readability smell flagged (FR-149).
    Step("architecture_review", "agent", persona="architect", capabilities="read+edit", may_change="docs",
         on_pass="document", commit_after=True, advisory=True, model="standard",
         inputs=("request", "plan", "constitution", "ideals", "diff", "docs_paths", "red_output", "backlog_file",
                 "backlog_done_file", "run_name", "readability"),
         envelope={"summary": "text", "suggestions": "list", "warnings": "list"}),

    _DOCUMENT,
    # Not on the usual path: reached only from a final review that names a doc the change made untrue, with the doc
    # and the claim as its failure; then the review again (the operator's "A", 2026-12-18). A step of its own, not a
    # rework of `document`: `document` runs once before every review, so no cap on it could mean "once".
    replace(_DOCUMENT, name="mend_docs", inputs=(*_DOCUMENT.inputs, "failure")),

    # A reply that contradicts itself (accept, with broken ideals) is asked for again.
    # Given the hand-built list, to find the operator's acceptance scenarios among (FR-175).
    # A doc the change made untrue goes to the documenter once; named again, the run is rejected (FR-197). Given the
    # documentation paths, to tell a doc the documenter may mend from one the orchestrator fixes at merge.
    Step("review", "agent", persona="reviewer", on_pass="finish", on_fail=Rework("review"),
         routes={"reject": End("rejected"), UNTRUE_DOC: Rework("mend_docs", at_most=1, then=_DOCS_STILL_UNTRUE)},
         model="standard",
         inputs=("request", "run_kind", "plan", "constitution", "ideals", "diff", "test_output", "breaks_found",
                 "hand_built", "docs_paths"),
         envelope={"verdict": "verdict", "reasons": "list", "ideals_broken": "list"}),

    Step("finish", "code", on_pass=END_ACCEPTED),
]

_plain = {entry.name: entry for entry in STEPS}


# Not part of any workflow: the lead is called on whenever a step asks a question.
LEAD = Step("answer_question", "agent", persona="lead", on_pass="", may_ask=False, model="light",
            inputs=("request", "constitution", "ideals", "plan", "question"),
            envelope={"answer": "text", "confident": ("yes", "no")})

# Not part of any workflow either: after a round, questions from different agents that ask the same thing are merged,
# so the asker answers each once (FR-132). Advice: if it fails, the batches go to the asker as they were asked.
# The middle grade: telling one decision asked three ways from two that only look alike is judgment (FR-151).
MERGE = Step("merge_questions", "agent", persona="facilitator", on_pass="", may_ask=False, model="middle",
             advisory=True, inputs=("to_merge",), envelope={"merged": "list"})


# ---- the workflow for a codebase that uses spec kit: a persona for each of spec kit's stages ----

SPEC_KIT_STEPS: list[Step] = [
    Step("specify", "agent", persona="analyst", capabilities="read+edit", may_change="spec", on_pass="clarify",
         commit_after=True, speckit=("specify",),
         inputs=("request", "constitution", "ideals", "comment", "failure"),
         envelope={"summary": "text", "assumptions": "list"}),

    Step("clarify", "agent", persona="analyst", capabilities="read+edit", may_change="spec", on_pass="plan",
         commit_after=True, speckit=("clarify",),
         inputs=("request", "constitution", "ideals", "failure"),
         envelope={"plan": "text", "clarified": "list"}),

    replace(_plain["plan"], on_pass="tasks", on_approve=None, speckit=("plan",)),

    Step("tasks", "agent", persona="planner", capabilities="read+edit", may_change="spec", on_pass="analyze",
         commit_after=True, speckit=("tasks",),
         inputs=("request", "constitution", "ideals", "failure"),
         envelope={"summary": "text"}),

    Step("analyze", "agent", persona="reviewer", on_pass=WAIT, on_approve="baseline", revise_from="plan",
         speckit=("analyze", "checklist"),          # the one approval: spec, plan and tasks, findings as notes
         inputs=("request", "constitution", "ideals", "failure"),
         envelope={"plan": "text", "findings": "list"}),

    _plain["baseline"],
    replace(_plain["write_tests"], speckit=("implement",)),
    _plain["red"],
    replace(_plain["build"], speckit=("implement",)),
    _plain["mend_tests"],
    _plain["test"], _plain["propose_breaks"], _plain["try_breaks"], _plain["check_survivors"],
    _plain["check_scenario_breaks"],
    _plain["strengthen_tests"],
    _plain["architecture_review"],
    replace(_plain["document"], on_pass="converge"),
    replace(_plain["mend_docs"], on_pass="converge"),

    # The scope assessment: is what was built what was approved? (FR-058, FR-059, FR-090)
    # After approval nothing returns to planning: unbuilt work goes back to the build once, with the build's attempts
    # afresh (Q785), an untrue doc to the documenter once (FR-197), and everything else is recorded for the sprint
    # review the run ends with.
    Step("converge", "agent", persona="reviewer", on_pass="retro", on_fail=Rework("converge"),
         speckit=("converge",), model="standard", ideals_stop=False,
         routes={"rework": Rework("build", at_most=1, then="retro", new_work=True),   # found again: left for the review
                 # a Then step's glue asserts less than its sentence (FR-175): the tests are strengthened, once,
                 # counted as this route's own send-backs, so break-hunting's strengthening never uses it up
                 "weak_then": Rework("strengthen_tests", at_most=1, then="retro", new_work=True),
                 UNTRUE_DOC: Rework("mend_docs", at_most=1, then=_DOCS_STILL_UNTRUE)},
         inputs=("request", "plan", "constitution", "ideals", "diff", "test_output", "breaks_found", "red_output",
                 "planning_answers", "hand_built", "docs_paths"),
         envelope={"verdict": "verdict", "unbuilt": "list", "details": "list", "requirement_changes": "list",
                   "reasons": "list", "ideals_broken": "list"}),

    # Advice, like the architect's: the team's retro, about the factory, never a gate (FR-091).
    Step("retro", "agent", persona="facilitator", capabilities="read+edit", may_change="docs",
         on_pass="finish", commit_after=True, advisory=True, model="light",
         inputs=("request", "run_facts", "measured", "friction", "operator_feedback", "asked", "findings",
                 "docs_paths", "run_name", "constitution", "ideals"),
         envelope={"summary": "text", "worked": "list", "did_not": "list", "refinement": "list",
                   "opportunities": "list", "threats": "list"}),

    _plain["finish"],
]


_converge = next(entry for entry in SPEC_KIT_STEPS if entry.name == "converge")
_retro = next(entry for entry in SPEC_KIT_STEPS if entry.name == "retro")


# ---- a planning dialogue: from an ask to an agreed plan, with the asker (FR-119 to FR-126) ----
# Each round every speaker speaks, in this order, each with its own batch for the asker: questions, measurements,
# and (the architect and the plan check) points for the planner, on its plan of this round: blocking, which holds
# alignment open, and notes, which never do (FR-130). The round's end is the one wait: for the asker's answers, or
# for agreement to the plan the planner proposed aligned; then approval.

# Each question goes with why no ruling in the standing documents settles it, which the asker sees (FR-156).
_SPEAKS = {"questions": "list", "measure": "list", "rulings_checked": "list"}
_POINTS = {"blocking": "list", "notes": "list"}
_HEARS = ("request", "run_kind", "round", "dialogue", "standing", "what_it_uses", "constitution", "ideals",
          "failure")


def _speaker(name, persona, on_pass, inputs=(), envelope=None, checks=(), **entry) -> Step:
    return Step(name, "agent", persona=persona, on_pass=on_pass, dialogue=True, may_ask=False, on_fail=Rework(name),
                inputs=(*_HEARS, *inputs), checks=(*checks, "rulings_checked"), **entry,
                envelope={**_SPEAKS, **(_POINTS if envelope is None else envelope)})


DIALOGUE = [
    _speaker("dialogue_analyst", "analyst", "dialogue_planner",
             envelope={"no_behaviour_change": ("yes", "no")}),    # the ask says it alters no behaviour (Q855)
    # It proposes aligned with the plan and an estimate, or asks something: its own check holds it to one (FR-122).
    _speaker("dialogue_planner", "planner", "dialogue_architect", checks=("dialogue_moves", "plan_edits_allowed"),
             smells=("plan_lines_within_length",),
             inputs=("draft", "similar_runs", "test_paths", "docs_paths", "untouchable"),
             envelope={"aligned": ("yes", "no"), "how_much": "text", "plan": "text", "estimate": "text",
                       "edits": "list", "declined": "list", "ideals_addressed": "list", "conflicts": "list"}),
    _speaker("dialogue_architect", "architect", "dialogue_check", inputs=("draft", "docs_paths")),
    _speaker("dialogue_check", "reviewer", WAIT, inputs=("draft", "test_paths", "docs_paths"),
             on_approve="baseline", on_moved="recheck_plan", revise_from="dialogue_analyst"),
    # Approved after the codebase moved: the plan is read against it as it is now; stale, back to the dialogue.
    Step("recheck_plan", "agent", persona="reviewer", on_pass="baseline", on_fail=Rework("recheck_plan"),
         routes={"stale": Replan("dialogue_analyst")},
         inputs=("request", "plan", "codebase_moved", "constitution", "ideals", "test_paths", "docs_paths",
                 "failure"),
         envelope={"verdict": "verdict", "findings": "list"}),
]


# ---- the sprint: a dialogue from the codebase's standing documents, one approval, then to the end (FR-093) ----

SPRINT_STEPS: list[Step] = [
    *DIALOGUE,
    _plain["baseline"], _plain["write_tests"], _plain["red"], _plain["build"], _plain["mend_tests"],
    _plain["test"], _plain["propose_breaks"], _plain["try_breaks"], _plain["check_survivors"],
    _plain["check_scenario_breaks"],
    _plain["strengthen_tests"], _plain["architecture_review"],
    replace(_plain["document"], on_pass="converge"),
    replace(_plain["mend_docs"], on_pass="converge"),
    replace(_converge, speckit=()),                    # no spec kit stage, whatever is set up
    _retro,
    _plain["finish"],
]

# ---- tidying: a change that must not alter behaviour, so no failing test comes first (FR-066) ----
# The tests must pass before (baseline) and after (test). One side is held still: tidying the
# tests may not touch the code, and tidying the code may not touch the tests. The architect writes docs only,
# which no test runs and no behaviour depends on, and closes the backlog entries the tidy answers (FR-144, FR-182).

def _tidy(step: Step, planning=(_plain["plan"],)) -> list[Step]:
    test = _plain["test"]
    # A tidy binds no scenario, so it is held to those its baseline ran (FR-207); its other checks are the change's.
    held_to_baseline = tuple("scenarios_pass_since_baseline" if name == "scenarios_pass" else name
                             for name in test.checks)
    return [*planning, replace(_plain["baseline"], on_pass=step.name), step,
            replace(test, on_pass="architecture_review", on_fail=Rework(step.name), next_scenario=None,
                    checks=held_to_baseline),
            replace(_plain["architecture_review"], on_pass="review"),
            replace(_plain["review"], routes={"reject": Rework(step.name)}),    # a rejection guides another try
            _plain["finish"]]


_tidy_tests = Step("tidy_tests", "agent", persona="test_writer", capabilities="read+edit", may_change="tests",
                   on_pass="test", checks=("glue_through_drivers",),
                   smells=("lines_within_length", "glue_past_drivers"),
                   on_fail=Rework("tidy_tests"),     # refused glue goes back to the tidy, not the operator (FR-206)
                   inputs=("request", "plan", "test_paths", "limits", "failure", "glue_layers"),
                   envelope={"summary": "text", "removed": "list", "kept": "list"})
_tidy_code = Step("tidy_code", "agent", persona="code_writer", capabilities="read+edit", may_change="not_tests",
                  on_pass="test", smells=("lines_within_length", "readable", "shapes"),
                  inputs=("request", "plan", "constitution", "ideals", "limits", "failure"),
                  envelope={"summary": "text", "files_changed": "list"})
TIDY_TESTS, TIDY_CODE = _tidy(_tidy_tests), _tidy(_tidy_code)
# On a sprint codebase a tidy is planned in the dialogue too; the agents say how little it needs (FR-126).
SPRINT_TIDY_TESTS, SPRINT_TIDY_CODE = _tidy(_tidy_tests, DIALOGUE), _tidy(_tidy_code, DIALOGUE)


# ---- a spike: a run whose product is an answer, not a change (FR-113 to FR-118) ----
# No wait for approval: the orchestrator shows the operator the question before it starts. None of the change
# cycle's gates: no test that fails first, no test budget or line length, no architect, no documenter. The probe
# is on the spike's own branch, which is never merged; the run ends answered or inconclusive, as its findings say.

SPIKE = "spike"

SPIKE_STEPS: list[Step] = [
    Step("spike_plan", "agent", persona="spike", on_pass="probe",
         inputs=("request", "run_kind", "constitution", "ideals", "failure", "test_paths", "probe_command"),
         envelope={"plan": "text", "question": "text", "guess": "text", "yes": "text", "no": "text",
                   "cannot_tell": "text"}),

    # Committed as soon as it is written, so the probe is on the branch whatever happens to it next.
    Step("probe", "agent", persona="spike", capabilities="read+edit", may_change="checkout", on_pass="run_probe",
         commit_after=True,
         inputs=("request", "plan", "test_paths", "probe_command", "failure"),
         envelope={"summary": "text", "probe_file": "text", "files_changed": "list"}),

    # The factory runs the probe; no agent runs anything (FR-114). One that cannot run is mended once.
    Step("run_probe", "code", on_pass="write_findings", checks=("probe_ran",),
         on_fail=Rework("probe", at_most=2, then=End("inconclusive", "the probe could not be run, mended once"))),

    # The note is checked to quote only what is on the branch and what the probe printed (FR-115).
    Step("write_findings", "agent", persona="spike", capabilities="read+edit", may_change="docs", on_pass="spike_retro",
         checks=("findings_quoted",), commit_after=True,
         on_fail=Rework("write_findings", at_most=2, then=End("inconclusive", "the findings note was sent back twice")),
         inputs=("request", "plan", "diff", "probe_output", "failure", "docs_paths", "run_name", "branch"),
         envelope={"summary": "text", "outcome": FOUND, "reason": "text"}),

    # Advice, never a gate: was the question answered for what it cost (FR-118).
    Step("spike_retro", "agent", persona="facilitator", capabilities="read+edit", may_change="docs",
         on_pass="finish", commit_after=True, advisory=True, model="light",
         inputs=("request", "run_facts", "spike_answer", "friction", "operator_feedback", "docs_paths", "run_name"),
         envelope={"summary": "text"}),

    Step("finish", "code", on_pass=END_AS_FOUND),
]


# ---- the kinds of run: each one's workflow, without spec kit and with it ----
# What the planner and reviewer are told about each kind is in prompts/run_kinds/<kind>.md.

RUN_KINDS = {
    "change": (STEPS, SPEC_KIT_STEPS),
    "tidy-tests": (TIDY_TESTS, TIDY_TESTS),
    "tidy-code": (TIDY_CODE, TIDY_CODE),
    SPIKE: (SPIKE_STEPS, SPIKE_STEPS),
}
SPRINT = {"change": SPRINT_STEPS, "tidy-tests": SPRINT_TIDY_TESTS, "tidy-code": SPRINT_TIDY_CODE}    # FR-119
WORKFLOWS = [STEPS, SPEC_KIT_STEPS, SPRINT_STEPS, TIDY_TESTS, TIDY_CODE, SPIKE_STEPS, SPRINT_TIDY_TESTS, SPRINT_TIDY_CODE]
CYCLES = ("auto", "sprint")


# ---- for showing a run's progress: which part of the cycle each step is in (FR-145) ----
# The operator's waits are the fourth group, "waiting"; they are stages, not steps, so they are not listed here.

# answer_question and merge_questions (the lead and the facilitator) and check_plan and amend_plan (older names, from
# before the dialogue, that no table still has) are planning work too: `factory costs` counts them as design (FR-189).
STAGE_GROUPS = {
    "planning": ("plan", "specify", "clarify", "tasks", "analyze", "dialogue_analyst", "dialogue_planner",
                 "dialogue_architect", "dialogue_check", "recheck_plan", "spike_plan",
                 "answer_question", "merge_questions", "check_plan", "amend_plan"),
    "building": ("baseline", "write_tests", "red", "build", "mend_tests", "strengthen_tests", "test", "tidy_tests",
                 "tidy_code", "probe", "run_probe"),
    "reviewing": ("propose_breaks", "try_breaks", "check_survivors", "check_scenario_breaks", "architecture_review",
                  "document", "mend_docs", "review",
                  "converge", "retro",
                  "write_findings", "spike_retro", "finish"),
}


_NO_DEFAULT = object()


def group_of(name, default=_NO_DEFAULT):
    """The group a step's stage is shown in (FR-145). A name no group places is refused, unless a default is given,
    which is then returned (FR-189)."""
    for group, names in STAGE_GROUPS.items():
        if name in names:
            return group
    if default is _NO_DEFAULT:
        raise KeyError(f"no stage group places the step {name!r}")
    return default


# What a project's [steps.<name>] may set (FR-112). Nothing here changes what passing means: not the checks, the
# persona, the prompt, the inputs, where a step may write, its capabilities or where it leads.
OVERRIDABLE = ("model", "effort", "timeout", "smells", "rework_at_most")


def overridden(workflow, overrides) -> list[Step]:
    """`workflow` with a project's per-step overrides applied (FR-112). Refuses, naming it, a step not in the workflow, a
    field not overridable, or a value of the wrong kind; a smell that is not registered is refused by `validate`."""
    names = {step.name for step in workflow}
    problems = [f"[steps.{name}]: there is no step {name} in this run's workflow ({', '.join(sorted(names))})"
                for name in overrides if name not in names]
    result = []
    for step in workflow:
        given = overrides.get(step.name) or {}
        problems += [f"[steps.{step.name}]: {key} cannot be set; a project may set {', '.join(OVERRIDABLE)}"
                     for key in given if key not in OVERRIDABLE]
        changes = {}
        if "model" in given:
            if given["model"] not in GRADES or step.kind != "agent":
                problems.append(f"[steps.{step.name}]: model must be one of {', '.join(GRADES)}, on an agent step")
            else:
                changes["model"] = given["model"]
        if "effort" in given:
            if given["effort"] not in EFFORTS or step.kind != "agent":
                problems.append(f"[steps.{step.name}]: effort must be one of {', '.join(EFFORTS)}, on an agent step")
            else:
                changes["effort"] = given["effort"]
        if "timeout" in given:
            if not isinstance(given["timeout"], int) or isinstance(given["timeout"], bool) or given["timeout"] < 1:
                problems.append(f"[steps.{step.name}]: timeout must be a whole number of seconds")
            else:
                changes["timeout"] = given["timeout"]
        if "smells" in given:
            if not isinstance(given["smells"], list) or not all(isinstance(s, str) for s in given["smells"]):
                problems.append(f"[steps.{step.name}]: smells must be a list of check names")
            else:
                changes["smells"] = tuple(dict.fromkeys([*step.smells, *given["smells"]]))     # added, never removed
        if "rework_at_most" in given:
            # The untrue-doc route's once is the operator's ruling, not a codebase's to change (FR-197).
            capped = {verdict: route for verdict, route in step.routes.items()
                      if verdict != UNTRUE_DOC and isinstance(route, Rework) and route.at_most is not None}
            value = given["rework_at_most"]
            if not capped:
                problems.append(f"[steps.{step.name}]: rework_at_most needs a capped rework route; it has none")
            elif not isinstance(value, int) or isinstance(value, bool) or value < 1:
                problems.append(f"[steps.{step.name}]: rework_at_most must be a whole number, at least 1")
            else:
                changes["routes"] = {**step.routes, **{v: replace(r, at_most=value) for v, r in capped.items()}}
        result.append(replace(step, **changes) if changes else step)
    if problems:
        raise ValueError("this codebase's .factory.toml: " + "; ".join(problems))
    return result


def step_names() -> set[str]:
    """Every step any workflow has: the one home of that set, for the docs' check (FR-201) and its tests."""
    return {step.name for table in WORKFLOWS for step in table}


def workflow_for(spec_kit, run_kind, cycle="auto") -> list[Step]:
    """The steps a run goes through: chosen by its kind, its codebase's cycle, and whether it uses spec kit.
    A sprint codebase plans a change or a tidy in a dialogue (FR-119); a spike is the same whatever it says."""
    if run_kind not in RUN_KINDS:
        raise ValueError(f"a run is one of: {', '.join(RUN_KINDS)}; not {run_kind!r}")
    if cycle not in CYCLES:
        raise ValueError(f"a codebase's cycle is one of: {', '.join(CYCLES)}; not {cycle!r}")
    if cycle == "sprint" and run_kind in SPRINT:
        return SPRINT[run_kind]
    return RUN_KINDS[run_kind][bool(spec_kit)]
