"""The requirement each of the operator's scenarios covers, given to its glue at collection (constitution S8).

One table for every scenario, the workbench's and the factory's own, read by tests/conftest.py's S8 gate, so a
scenario's glue is marked the same whether its file runs alone (a break tried on it) or in the whole suite
(2026-12-24: a table kept in tests/workbench/conftest.py marked a glue file under tests/ only when the workbench's
tests were collected too, and every break tried on it proved nothing).
"""
import pytest

# The requirement each scenario covers (constitution S8): WB-n in specs/workbench/specification.md for the workbench's,
# FR-nnn in specs/*/spec.md for the factory's own. A scenario is the glue of a hand-built feature file, which stays as
# the operator wrote it, so its marker is given here, at collection.
# A scenario of the same name in two feature files covers the same requirement.
SCENARIOS = {
    # a-first-look.feature
    "A factory with no runs yet opens to an empty page that says how to begin": ("WB-32", "WB-17"),
    "A run started after the page opened appears without reloading": ("WB-21",),
    "A waiting run's badge says what it waits for": ("WB-3",),
    "A run not waiting for anyone keeps its state or outcome on its badge": ("WB-3",),
    # a-coordinator-that-ends.feature
    "The conversation says the coordinator ended, and is no longer replying": ("WB-22",),
    "The next message starts the coordinator again, carrying on the same session": ("WB-22",),
    # reading-a-runs-changes.feature
    "The page lists the factory's runs, newest first": ("WB-3",),
    "Choosing a run shows the files it changed as a folder tree": ("WB-4",),
    "Choosing a file shows it before and after the run, side by side": ("WB-5",),
    "An added or deleted file has nothing on one side": ("WB-5",),
    "A run whose branch is gone says so": ("WB-4",),
    "Only the operator's own browser, with the token, is answered": ("WB-2",),
    "The workbench listens on this machine only": ("WB-1",),
    "Reviewing changes nothing": ("WB-7",),
    # reading-a-codebases-runs.feature (its token scenario shares its name, and WB-2, with the one above)
    "The run list still shows only the newest runs": ("WB-3",),
    "A codebase's page lists every run on it, newest first": ("WB-31",),
    "An older run opens like any other": ("WB-4", "WB-5", "WB-24"),
    "A codebase the factory has no run on is not found": ("WB-31",),
    # reading-a-runs-steps.feature
    "The story shows the run's facts": ("WB-25", "WB-26"),
    "The story shows each stage of the run, who did it, how it stands and how many tries it took": ("WB-25", "WB-26"),
    "Every check on a step is shown, whether it passed, and what it said when it failed": ("WB-25", "WB-26"),
    "Choosing a step shows what its agent was asked and what it produced": ("WB-27",),
    "A step the factory ran itself shows its output, and was asked nothing": ("WB-27",),
    "A step the run does not hold is not found": ("WB-27",),
    # reading-a-runs-story.feature
    "Choosing a run shows how it ended, beside what it was asked": ("WB-24", "WB-25", "WB-26"),
    "The plan is shown as it was agreed, and each version before it with how it was settled": ("WB-25", "WB-26"),
    "Each question is shown with its answer, and who answered it": ("WB-25", "WB-26"),
    "Each step is shown in order, with every try, whether it passed, how long it took and what it cost":
        ("WB-25", "WB-26"),
    "A smell found by a step is shown with that step": ("WB-25", "WB-26"),
    "A run still waiting says what it waits for": ("WB-25", "WB-26"),
    "A run the factory does not hold is not found": ("WB-6", "WB-24"),
    # reading-the-codebase.feature
    "The codebases to read are those the factory's runs worked on": ("WB-17",),
    "Choosing a codebase shows its files as a folder tree": ("WB-18",),
    "A file not yet committed is not shown": ("WB-18",),
    "Choosing a file shows its text as last committed": ("WB-19",),
    "A file outside the codebase's last commit is not shown": ("WB-19",),
    "Asking about the file on screen tells the coordinator what the operator is looking at": ("WB-20",),
    "A message sent with nothing on screen names nothing": ("WB-20",),
    "The runs, the codebase and the conversation share one page": ("WB-21",),
    "Reading the codebase changes nothing": ("WB-7",),
    # reading-what-runs-cost.feature
    "Each codebase's runs are shown together, newest first, with what each cost by phase":
        ("WB-28", "WB-29", "WB-30"),
    "A run shows the lines it changed and what each 100 lines of code cost": ("WB-29", "WB-30"),
    "A run shows how many questions the operator answered": ("WB-29", "WB-30"),
    "Each codebase shows its median cost over its recent accepted runs, against the runs before them":
        ("WB-29", "WB-30"),
    # starting-the-workbench.feature
    "The workbench is a command of its own": ("WB-23",),
    "Asked to, the workbench opens its page in the browser": ("WB-23",),
    "Not asked to, it opens nothing": ("WB-23",),
    # talking-to-the-coordinator.feature
    "The first message starts the coordinator, with the factory's own first prompt": ("WB-10", "WB-11", "WB-13"),
    "Later messages go to the same coordinator": ("WB-10",),
    "The reply appears as it is written": ("WB-12", "WB-14", "WB-15"),
    "Each reply shows what it cost": ("WB-12", "WB-15"),
    "One message at a time": ("WB-10", "WB-13"),
    "Opening the page again shows the conversation so far": ("WB-14",),
    "Restarting the workbench carries on the same conversation": ("WB-9",),
    "A step the coordinator was not allowed is shown, not hidden": ("WB-12", "WB-15"),
    "Stopping the workbench stops its coordinator": ("WB-10",),
    "The conversation answers only the operator's own browser, with the token": ("WB-2", "WB-16"),
    # keeping-the-docs-true.feature: two bound by hand with the route (tests/test_untrue_doc_route.py; the route's unit
    # tests are in tests/test_workflow.py), the other six by the run that built the rest
    # (tests/test_keeping_the_docs_true.py)
    "A doc the change made untrue goes back to the documenter once": ("FR-197",),
    "A doc still untrue after the documenter's second try rejects the run": ("FR-197",),
    "The documenter is asked to make the docs true, not only to log the change": ("FR-198",),
    "A new codebase's documenter may change its README": ("FR-199",),
    "The final review names a doc the change made untrue": ("FR-200",),
    "The docs name nothing the factory does not have": ("FR-201",),
    "A doc that names something the factory does not have is caught": ("FR-201",),
    "A sentence that begins with \"factory\" is not a command": ("FR-201",),
    # arranging-the-page.feature
    "The page opens with its three panes at their normal size": ("WB-33",),
    "Maximising a pane gives it the page, with a way back to each of the others": ("WB-33",),
    "Collapsing a side pane leaves a rail, named for it, that brings it back": ("WB-33",),
    "The centre pane cannot be collapsed": ("WB-33",),
    "The page keeps its arrangement when it is opened again": ("WB-34",),
    # folding-a-codebases-files.feature
    "A codebase's folders open folded, so only its top level is shown at first": ("WB-35",),
    "A folder opens and folds again when the operator chooses it": ("WB-35",),
    # reading-the-coordinators-replies.feature
    "While the coordinator works on a reply, the conversation says so": ("WB-36",),
    "A reply's markdown is shown rendered, with its source a toggle away": ("WB-37",),
    "A reply's markdown cannot run anything in the page": ("WB-37",),
    # a-runs-cost-at-a-glance.feature
    "A run's total cost is among its first facts": ("WB-38",),
    "A run that is still going shows what it has cost so far": ("WB-38",),
    # reopening-the-page.feature
    "Reloading the page keeps it open": ("WB-2",),
    "The address without the token opens the page again in the browser that was given it": ("WB-2",),
    "A browser that was never given the token is still refused": ("WB-2",),
    "What the browser keeps is out of the page's scripts' reach and is accepted only from the workbench's own page":
        ("WB-2",),
    "A workbench started again, with a new token, does not let the old one in": ("WB-2",),
    "Two workbenches open in one browser each keep their own way in": ("WB-2",),
    # breaking-a-guard-scenario.feature
    "The break proposer is asked for a break of a guard scenario": ("FR-185", "FR-194"),
    # trying-breaks-quickly.feature
    "A break runs its own test's file and the operator's scenarios, not the run's other test files": ("FR-185",),
    "A scenario that fails under another test's break still counts as fallen under a break": ("FR-185", "FR-194"),
    "A break whose test cannot be traced to one of the run's test files runs them all, as today": ("FR-185",),
    "Converge sends unbuilt work back to the build though the build had been retried": ("FR-059", "FR-105"),
    "Unbuilt work converge finds a second time is left for the review": ("FR-059",),
    "A guard test that is not one of the operator's scenarios still gets no break": ("FR-185",),
    # a-run-ends-saying-what-it-left.feature
    "The final review's weak Then steps are strengthened even after break-hunting strengthened the tests":
        ("FR-175",),
    "An accepted run whose findings were left for the merge says so": ("FR-018",),
    # the-documenters-work-shown.feature
    "The documenter is told to leave the history out of its searches": ("FR-198",),
    "The documenter's account is shown with its step": ("FR-026",),
    # taking-a-plan-note.feature
    "Notes raised on a plan can each be named": ("FR-130",),
    "The operator agrees to a plan, taking a note, and no planning round is run": ("FR-130",),
    # choosing-a-run-kind.feature
    "A change request that says it alters no behaviour is asked about first": ("FR-066",),
    # signing-off-scenarios.feature
    "Scenarios are shown as Markdown made from their files": ("FR-202",),
    "A sign-off is recorded beside the scenarios": ("FR-203",),
    "A run whose scenarios are not signed off does not build": ("FR-204",),
    "A run whose scenarios are all signed off builds as before": ("FR-204",),
    # building-one-scenario-at-a-time.feature
    "Each scenario is built and committed before the next is started": ("FR-205",),
    "A scenario whose build fails is sent back on its own": ("FR-205",),
    "A scenario's build that breaks an earlier scenario is sent back": ("FR-205",),
    "The run's record shows each scenario's steps": ("FR-205", "FR-080"),
    "A run with no scenarios to build is built as before": ("FR-205",),
    # steps-and-drivers.feature
    "Glue that reaches past the drivers is refused": ("FR-206",),
    "Glue that speaks only through the drivers is accepted": ("FR-206",),
    "A codebase still moving over is only warned": ("FR-206",),
    "The test writer is shown the vocabulary to reuse": ("FR-206",),
    "A codebase that keeps no drivers is not checked": ("FR-206",),
    # guard-scenarios-at-red.feature
    "A scenario whose new tests are all guards passes red": ("FR-176", "FR-152"),
    "A passing test not named as a guard is sent back without the whole suite": ("FR-176", "FR-152"),
    # tidying-beside-an-unbuilt-feature.feature
    "A tidy beside a signed-off feature not yet built is accepted": ("FR-207",),
    "A tidy that breaks a scenario which ran before it is still sent back": ("FR-207", "FR-192"),
}


def _scenario_of(item) -> str | None:
    """The scenario a collected test is the glue of, by name; None for a test that is not a scenario. pytest-bdd
    gives a scenario's test the docstring "<feature>: <scenario>"."""
    function = getattr(item, "function", None)
    said = getattr(function, "__doc__", None) or ""
    if "_pytest_bdd_example" not in getattr(item, "fixturenames", ()):
        return None
    return next((name for name in SCENARIOS if said.endswith(": " + name)), said)


def place(items):
    """Each scenario's test is given the markers of the requirements its scenario covers; one not in the table is
    refused, so a new scenario is placed before it runs (constitution S8). Called by tests/conftest.py's S8 gate,
    before it reads the markers, so a scenario's glue file run alone is marked as in the whole suite."""
    unplaced = []
    for item in items:
        name = _scenario_of(item)
        if name is None:
            continue
        if name not in SCENARIOS:
            unplaced.append(name)
            continue
        for requirement in SCENARIOS[name]:
            item.add_marker(pytest.mark.fr(requirement))
    if unplaced:
        raise pytest.UsageError("these scenarios cover no requirement in tests/scenario_requirements.py's "
                                "SCENARIOS:\n  "
                                + "\n  ".join(sorted(set(unplaced))))
