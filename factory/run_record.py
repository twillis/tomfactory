"""Control: a run's record, as a document in the codebase it worked on (FR-079, FR-080).

Written to the run's branch when its plan is approved, and completed when the run ends,
so the reason for a change, and how it was made, travel with the code. The record is
rendered from the factory's own records of the run; this module decides nothing.
"""
import datetime
import re

from factory import config, dialogue, outline, records, workspace
from factory.workflows import SPIKE


# What each step's commit holds, by the step that wrote it (FR-103). A step not named here is named by itself.
LABELS = {"plan": "Plan", "specify": "Specification", "clarify": "Specification", "tasks": "Tasks",
          "write_tests": "Tests", "mend_tests": "Tests mended", "strengthen_tests": "Tests strengthened",
          "build": "Build", "tidy_code": "Tidy",
          "tidy_tests": "Tidy tests", "architecture_review": "Backlog", "document": "Docs", "mend_docs": "Docs mended",
          "retro": "Retro",
          "spike_plan": "Plan", "probe": "Probe", "write_findings": "Findings", "spike_retro": "Retro"}
SUBJECT_LENGTH = 72     # what git log --oneline and most tools show in full
OUTCOMES = {"accepted": "Accepted", "rejected": "Rejected", "needs-me": "Needs me",    # the record's subject begins so
            "answered": "Answered", "inconclusive": "Inconclusive"}


def step_message(store, run, step, envelope, building) -> str:
    """The message for the commit after `step`: what it holds, in the words of the agent that wrote it. A code
    step commits what the last agent wrote (the test writer's tests at `red`, the builder's code at `test`). In a run
    built one scenario at a time (`building`, FR-205), its subject names the scenario, `Build for scenario 1/3:
    <title>`, and its body holds what the agent said and `Scenario: <file>: <title>`."""
    label, summary = _written_by(store, run, step, envelope)
    said = f"{label}: {summary}" if summary else label
    if building is None or building.now is None:
        return _message(run, step.name, said)
    place = f"{len(building.built) + 1}/{len(building.to_build)}"
    title = building.now.partition(": ")[2] or building.now
    return _message(run, step.name, f"{label} for scenario {place}: {title}", [said, f"Scenario: {building.now}"])


def _written_by(store, run, step, envelope) -> tuple[str, str | None]:
    """The label of what a commit after `step` holds, and its writer's summary (FR-103)."""
    writer, summary = step.name, (envelope or {}).get("summary") if isinstance(envelope, dict) else None
    if step.kind == "code":
        wrote = [s for s in store.query("steps", {"run_id": run.id}) if s.kind == "agent" and s.ended_at
                 and s.failure in (None, "check") and s.name != "answer_question"]
        if wrote:
            writer = wrote[-1].name
            first = wrote[-1]
            for earlier in reversed(wrote):         # a step sent back is named by what it first did, not its fix
                if earlier.name != writer:
                    break
                first = earlier
            summary = (first.produced or {}).get("summary") if isinstance(first.produced, dict) else None
    return LABELS.get(writer, writer), summary


def approved_message(store, run) -> str:
    """The message for the commit of the approved plan: the plan, by its title."""
    return _message(run, "plan", f"Plan: {title(store, run)}")


def paused_message(store, run) -> str:
    """The record of a dialogue paused at its budget: everything so far, kept on the branch (FR-124)."""
    return _message(run, run.current_step, f"Paused at the dialogue's budget: {title(store, run)}")


def resumed_message(run, at) -> str:
    return _message(run, at, f"Resumed at {at}")


def coverage_line(steps) -> str | None:
    """Coverage before the run and after it, where the codebase measures it (FR-110): the first a step measured,
    before anything changed, and the last a passing step measured."""
    found = [c["measured"] for s in steps if s.passed for c in s.checks or [] if c.get("measured")]
    before, after = (found[0], found[-1]) if len(found) > 1 else (None, found[-1] if found else None)
    if not after:
        return None
    if not before:
        return f"Coverage: {after['coverage']}% after."
    return (f"Coverage: {before['coverage']}% before, {after['coverage']}% after "
            f"({after['coverage'] - before['coverage']:+.1f}).")


def ended_message(store, run) -> str:
    """The message for the commit of the run's finished record: the run in brief, its outcome and why, what the
    review said, and what it cost."""
    steps = [s for s in store.query("steps", {"run_id": run.id}) if s.ended_at]
    judged = next((s.produced for s in reversed(steps) if s.persona == "reviewer"
                   and isinstance(s.produced, dict) and "verdict" in s.produced), None)
    brief = [run.reason or ""]
    if judged:
        brief += ["", f"The review: {judged['verdict']}", *[f"- {reason}" for reason in judged.get("reasons", [])]]
    if run.run_kind == SPIKE:
        brief += ["", not_in_the_codebase(run)]
    totals = [line for line in facts(store, run) if line.startswith("Total:")]
    covered = coverage_line(steps)
    brief += ["", *totals, *([covered] if covered else [])]
    outcome = OUTCOMES.get(run.outcome, run.outcome)
    return _message(run, run.current_step, f"{outcome}: {title(store, run)}", brief)


def not_in_the_codebase(run) -> str:
    """What a spike's record says plainly (FR-116): nothing it built is in the codebase, and where its findings are."""
    return (f"Nothing this spike built is in the codebase. Its probe is on the branch {run.branch}, which is kept and"
            f" never merged; its findings are {findings_note(run)} on that branch. They reach the main line at the"
            " review, when the operator and the orchestrator decide what comes next: the note is copied there then,"
            " with that decision added to it in the operator's words.")


def title(store, run) -> str:
    """What the run is about, in a line: the approved plan's heading or first line, else the request's first line."""
    approved = [p for p in store.query("plans", {"run_id": run.id}) if p.decision == "approved"]
    text = approved[-1].text if approved else run.request
    first = next((line for line in text.splitlines() if line.strip()), run.request)
    first = first.strip().lstrip("#").strip().strip("*_").strip()     # a heading, or a line in bold
    return re.sub(r"^Plan( for [^:]*)?:\s*", "", first) or first


def _message(run, step_name, subject, body=()) -> str:
    request = next((line for line in run.request.splitlines() if line.strip()), "")
    lines = [_shorten(subject, SUBJECT_LENGTH), "", *body]
    if body:
        lines.append("")
    lines += [f"Run {run.id}: {_shorten(request, 200)}", "", f"Factory-Run: {run.id}", f"Factory-Step: {step_name}"]
    return "\n".join(lines)


def _shorten(text, limit) -> str:
    """`text` on one line, cut at a word to at most `limit` characters, with an ellipsis where it was cut."""
    one_line = " ".join(text.split())
    if len(one_line) <= limit:
        return one_line
    cut = one_line[:limit - 1].rsplit(" ", 1)[0]
    return cut.rstrip(" ,;:") + "…"


def stem(run) -> str:
    """The run's own name, which its record, its retro and a spike's findings share: its branch's, which no other
    machine shares."""
    return run.branch.removeprefix("factory/")


def name(run) -> str:
    """Where the record lives in the codebase."""
    return f"docs/runs/{stem(run)}.md"


def findings_note(run) -> str:
    """Where a spike's findings are written, on its own branch (FR-115)."""
    return f"docs/spikes/{stem(run)}.md"


def write(store, run, checkout, message, workflow) -> None:
    """Write the record as it stands now, and commit that file alone. `workflow` is the run's steps, as
    driver.workflow_of chose them."""
    file = checkout.path / name(run)
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(render(store, run, checkout, workflow))
    checkout.commit_only(name(run), message)


def render(store, run, checkout, workflow) -> str:
    plans = store.query("plans", {"run_id": run.id})
    steps = [s for s in store.query("steps", {"run_id": run.id}) if s.ended_at]
    approved = [p for p in plans if p.decision == "approved"]
    comments = [p.comment for p in plans if p.decision == "revised" and p.comment]
    ended = run.state == "ended"
    cost = sum(s.cost_estimate or 0 for s in steps)
    meta = f"*A {run.run_kind} run, started {run.created_at[:16].replace('T', ' ')} UTC"
    meta += f", took {_took(run.created_at, run.ended_at)}, an estimated ${cost:.2f} of agent time.*" if ended else ".*"
    lines = [f"# Run {run.id}" + (f": {run.outcome}" if ended else ""), "", meta, "",
             "## The request", "", run.request.strip(), ""]
    lines += _section("Sent back with", comments)
    said = dialogue.transcript(store, run)
    if said:                                    # the whole dialogue, every round (FR-127)
        lines += ["## The dialogue", "", said, ""]
    if approved:
        plan = approved[-1]
        lines += [f"## The approved plan (version {plan.version})", "", outline.nested(plan.text.strip(), 2), ""]
        lines += _section("How it follows the ideals", plan.ideals_addressed)
        lines += _section("Where it conflicts with them", plan.conflicts)
    if run.run_kind == SPIKE:
        lines += _spike(run, steps)
    if ended:
        lines += ["## How it went", "", "| Step | Attempt | Result |", "|------|---------|--------|"]
        lines += [f"| {s.name} | {s.attempt} | {_result(s)} |" for s in steps]
        lines += ["", f"**Outcome: {run.outcome}.** {run.reason}", ""]
        lines += _scenarios(records.scenario_turns(store, run.id, workflow))
        lines += _left(records.scenarios_left(store, run.id))
        judged = next((s.produced for s in reversed(steps) if s.persona == "reviewer"
                       and isinstance(s.produced, dict) and "verdict" in s.produced), None)
        if judged:
            lines += [f"## The review: {judged['verdict']}", ""] + [f"- {r}" for r in judged.get("reasons", [])] + [""]
        if judged and "unbuilt" in judged:            # a spec kit sprint ends with its review (FR-090)
            lines += _sprint_review(judged, next((s.produced for s in reversed(steps) if s.name == "architecture_review"
                                                  and isinstance(s.produced, dict)), {}))
        documented = next((s.produced for s in reversed(steps) if s.name == "document" and s.passed
                           and isinstance(s.produced, dict)), None)
        if documented and documented.get("summary"):        # the documenter's account, kept (FR-104)
            lines += ["## What changed", "", documented["summary"].strip(), ""]
        lines += _smells(steps)
        settings = config.read_target_config(run.target, run.base_commit)
        lines += ["## What the factory measured", "", *measured(store, run, checkout, settings), ""]
        covered = coverage_line(steps)
        lines += ["## Coverage", "", covered, ""] if covered else []
        lines += _tests_before_and_after(steps)
        lines += ["## Time and cost", "", *facts(store, run), ""]
        lines += _section("Commits on the run's branch", [f"`{c}`" for c in checkout.log_since_base()])
    return "\n".join(lines)


NOT_REACHED = "—"       # a cell of the scenarios' table for what did not happen


def _scenarios(turns) -> list:
    """Each scenario of a run built one at a time, with how red failed it, how test passed it, and the build's
    commit (FR-205, FR-080); nothing for a run that built once."""
    if not turns:
        return []
    lines = ["## The scenarios, one at a time", "", "| Scenario | Failing (red) | Passing (test) | Commit |",
             "|----------|---------------|----------------|--------|"]
    for turn in turns:
        passing = "passed" if turn.test else NOT_REACHED
        commit = f"`{turn.commit[:10]}`" if turn.commit else NOT_REACHED
        lines.append(f"| {turn.scenario} | {_failing(turn.red)} | {passing} | {commit} |")
    return [*lines, ""]


def _left(names) -> list:
    """The operator's scenarios a tidy left for the run that builds them (FR-207); nothing where it left none."""
    if not names:
        return []
    return ["## Scenarios left for the run that builds them", "",
            "A tidy binds no scenario: it was held to those that ran before it (FR-207). These had no test on its "
            "baseline, and wait for the run that builds them.", "",
            *[f"- {name}" for name in names], ""]


def _failing(red) -> str:
    """How red failed a scenario's tests: with how many failed, where its report counted them."""
    if red is None:
        return NOT_REACHED
    kept = next((check.get("failing") for check in red.checks or [] if check["name"] == "tests_fail_first"), None)
    count = (kept or {}).get("count")
    return "failed" if count is None else f"failed ({count} failing)"


def _spike(run, steps) -> list:
    """A spike's plan, which no one approved, and what became of what it built (FR-113, FR-116)."""
    planned = next((s.produced for s in reversed(steps) if isinstance(s.produced, dict) and "question" in s.produced),
                   None)
    lines = ["## Nothing this spike built is in the codebase", "", not_in_the_codebase(run), ""]
    if planned:
        lines += ["## The spike's plan", "", f"**The question:** {planned['question']}", "",
                  f"**The guess:** {planned['guess']}", "", f"**Yes, if:** {planned['yes']}", "",
                  f"**No, if:** {planned['no']}", "", f"**Cannot tell, if:** {planned['cannot_tell']}", "",
                  planned["plan"].strip(), ""]
    return lines


FAILED_SHOWN = 5        # how many failing tests a row of the record names
WHY_LENGTH = 160        # how much of a failing check's message a row of the record keeps, where no test is named


def failing_tests(failing, shown=FAILED_SHOWN, messages=False) -> str:
    """The tests a test report named as failing (FR-141), the first `shown`, each with its message if asked;
    "" where there was no report or it named none."""
    tests = (failing or {}).get("tests") or []
    named = [f"{t['test']} ({t['message']})" if messages and t["message"] else t["test"] for t in tests[:shown]]
    more = (failing or {}).get("count", 0) - len(named)
    return ", ".join(named) + (f" and {more} more" if named and more > 0 else "")


def _result(step) -> str:
    """How a step went: passed, or how it failed and, for a check, which one and why: the failing tests by name,
    or the check's message, shortened (FR-141). One cell of a table, so on one line, with no bare `|`."""
    if step.passed:
        return "passed"
    failed = next((c for c in step.checks or [] if not c.get("passed")), None)
    if step.failure != "check" or not failed:
        return str(step.failure)
    named = failing_tests(failed.get("failing"))
    why = f"failed: {named}" if named else _shorten(failed.get("note") or "", WHY_LENGTH)
    return f"check: {failed['name']}" + (f" ({why})".replace("|", "\\|") if why else "")


def _sprint_review(judged, architect) -> list:
    """What the operator decides at merge: every deviation the final review found, and the architect's advice."""
    parts = [("Unbuilt", judged.get("unbuilt")), ("Requirement changes proposed", judged.get("requirement_changes")),
             ("Ideals reported broken", judged.get("ideals_broken")), ("Implementation details", judged.get("details")),
             ("Architect's warnings", architect.get("warnings")), ("Architect's suggestions", architect.get("suggestions"))]
    lines = ["## Sprint review", "", "For the operator at merge: what to take into the next request.", ""]
    for heading, items in parts:
        lines += [f"### {heading}", "", *([f"- {item}" for item in items] if items else ["- none"]), ""]
    return lines


def _smells_found(steps) -> list[str]:
    return [f"{s.name} (attempt {s.attempt}), {c['name']}: {c['note']}"
            for s in steps for c in s.checks or [] if c.get("smell") and not c.get("passed")]


def measured(store, run, checkout, settings) -> list[str]:
    """What the factory measured of the run's tests, their budget, its smells and its coverage (FR-136): the facts
    the documenter may state, shown in the record too, in place of what a plan hoped."""
    steps = [s for s in store.query("steps", {"run_id": run.id}) if s.ended_at]
    added, removed, deleted = checkout.lines_since_base(settings.test_paths)
    budget = settings.test_budget_lines
    within = f"{budget}, so {'within' if added <= budget else 'over'} it" if budget else "none"
    smells = _smells_found(steps)
    return [_tests_after(steps),
            f"- Lines of tests this run added: {added}; the codebase's budget for one run: {within}.",
            f"- Lines of tests this run removed or rewrote: {removed}; test files deleted: "
            + (", ".join(deleted) or "none") + ". A test cut removes lines: none were cut only if this is 0.",
            "- Smells found: " + ("; ".join(smells) if smells else "none."),
            "- " + (coverage_line(steps) or "Coverage: not measured on this codebase.")]


def _tests_after(steps) -> str:
    """What the last run of the tests after the build said, as the factory ran them (FR-142): passed or failed, with
    the failing tests its report names, and the test command's own last line, which carries its counts."""
    ran = [s for s in steps if any(c["name"] == "tests_pass" for c in s.checks or [])]
    if not ran:
        return "- The tests after the build: not run in this run."
    last = ran[-1]
    said = [line.strip() for line in ((last.produced or {}).get("output") or "").splitlines() if line.strip()]
    report = next(c.get("failing") for c in last.checks if c["name"] == "tests_pass")
    named = failing_tests(report, shown=10, messages=True)
    result = "passed" if last.passed else f"failed: {named}" if named else "failed"
    return (f"- The tests after the build, as the factory ran them ({last.name}, attempt {last.attempt}): {result}."
            + (f" The test command's last line: `{said[-1]}`" if said else ""))


def _smells(steps) -> list:
    """What the smells found (FR-107): measured on work that passed, reported here, and never a reason it went back."""
    found = _smells_found(steps)
    return ["## Smells", "", "Measured by the factory and reported, never a reason a step went back: tidy them at merge"
            " or in a later tidy.", "", *([f"- {item}" for item in found] if found else ["- none"]), ""]


def _tests_before_and_after(steps) -> list:
    """What the new tests said before the build, and the tests after it, as the factory ran them (FR-095)."""
    def output(check):
        ran = [s for s in steps if (s.produced or {}).get("output")
               and any(c["name"] == check for c in s.checks or [])]
        return ran[-1].produced["output"] if ran else ""
    before, after = output("tests_fail_first"), output("tests_pass")
    if not (before or after):
        return []
    return ["## The tests before and after the build", "",
            "### Before the build", "", "```text", before.strip() or "(not run)", "```", "",
            "### After the build", "", "```text", after.strip() or "(not run)", "```", ""]


def facts(store, run) -> list:
    """The run's time and cost, as the factory measured them (FR-092). Lines of a markdown table and its totals."""
    steps = [s for s in store.query("steps", {"run_id": run.id}) if s.ended_at]
    lines = ["| Step | Attempt | Model | Outcome | Minutes | Cost |", "|------|---------|-------|---------|---------|------|"]
    started = {e.step_id: e.payload.get("model") for e in store.query("events", {"run_id": run.id, "kind": "step_start"})}
    minutes = cost = waited = 0.0
    for before, s in zip([None, *steps], steps):
        took = records.minutes(s.started_at, s.ended_at)
        minutes, cost = minutes + took, cost + (s.cost_estimate or 0)
        if before:
            waited += max(0.0, records.minutes(before.ended_at, s.started_at))
        outcome = "passed" if s.passed else s.failure
        lines.append(f"| {s.name} | {s.attempt} | {started.get(s.id) or '-'} | {outcome} | {took:.1f} | "
                     f"${(s.cost_estimate or 0):.2f} |")
    lines += ["", f"Total: {minutes:.1f} minutes of steps, ${cost:.2f}.",
              f"Waiting for the operator, and between steps: {waited:.1f} minutes."]
    if dialogue.rounds(store, run.id):          # the figures the budget questions quoted, from the same sum (FR-137)
        spent = dialogue.allowances(store, run.id)
        each = ", then ".join(f"${c:.2f}" for c in spent)
        lines.append(f"The dialogue's speakers: ${sum(spent):.2f} in all, the sum of their rows above"
                     + (f"; from the start and from each yes to spend more: {each} (a budget question quotes the"
                        " allowance it ends)" if len(spent) > 1 else "") + ".")
    return lines


def _section(heading, items) -> list:
    return [f"## {heading}", "", *[f"- {item}" for item in items], ""] if items else []


def _took(started, ended) -> str:
    def at(text):
        return datetime.datetime.fromisoformat(text.replace("Z", "+00:00"))
    seconds = int((at(ended) - at(started)).total_seconds())
    return f"{seconds // 60}m {seconds % 60:02d}s"


# ---- FR-165: how much a run changed, the unit its cost is divided by ----

SIZE_KINDS = ("code", "tests", "docs", "other")


def change_size(target, base, branch, settings) -> dict | None:
    """How much a run changed, from the codebase's own git: its branch against the commit it started from, each file
    counted under one kind (FR-165). Tests are the codebase's `test_paths`; docs, its `docs_paths` and everything
    under `docs/`; other, a lock file (a name ending `.lock`), which a tool writes; code, everything else. A binary
    file counts as a file and no lines. None where the branch or the commit is gone."""
    code, out = workspace.diff_numstat(target, base, branch)
    if code != 0:
        return None
    size = {kind: {"added": 0, "removed": 0, "files": 0} for kind in SIZE_KINDS}
    for line in out.splitlines():
        parts = line.split("\t")
        if len(parts) != 3:
            continue
        plus, minus, name = parts
        counted = size[_kind_of(name, settings)]
        counted["files"] += 1
        counted["added"] += int(plus) if plus.isdigit() else 0
        counted["removed"] += int(minus) if minus.isdigit() else 0
    return size


def _kind_of(name, settings) -> str:
    if config.under(name, settings.test_paths):
        return "tests"
    if config.under(name, settings.docs_paths) or name.startswith("docs/"):
        return "docs"
    if name.endswith(".lock"):
        return "other"
    return "code"


def size_words(size) -> str:
    """One line for the event's summary: each kind's lines added and removed, and its files."""
    return "; ".join(f"{kind} +{size[kind]['added']} -{size[kind]['removed']} in {size[kind]['files']} files"
                     for kind in SIZE_KINDS if size[kind]["files"]) or "no change"


def record_change_size(store, run) -> None:
    """Record how much a run changed, as a `change_size` event (FR-165). A run with no branch or no starting commit
    has none; one whose settings or git cannot be read gets an error event saying why, and the run ends either way."""
    if not run.branch or not run.base_commit:
        return
    try:
        settings = config.read_target_config(run.target, run.base_commit)
        size = change_size(run.target, run.base_commit, run.branch, settings)
    except Exception as problem:                    # measuring must never stop a run from ending
        records.event(store, run.id, "error", f"the run's change size could not be measured: {problem}")
        return
    if size is not None:
        records.event(store, run.id, "change_size", size_words(size), size)
