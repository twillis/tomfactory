"""What agents are told: frictions 1, 3, 7 and 10 to 16 of the change record of 2026-12-02 (FR-172).

Each friction is answered by words in a prompt or a persona, so each is tested by the words being there; the limits
are tested through the `limits` input the writers are given.
"""
import pytest

from factory import config, inputs

PROMPTS, PERSONAS = config.PROMPTS_DIR, config.PERSONAS_DIR


@pytest.mark.fr("FR-172")
@pytest.mark.parametrize("path, phrases", [
    pytest.param(PROMPTS / "dialogue_planner.md", [
        "A blocking point that names its fix is taken in this round, or declined",
        "Every blocking point and every note from the last round is taken or declined in one line",
        "A blocking point the agents keep raising without settling it goes to the operator"],
        id="1, 12: the planner's prompt"),
    pytest.param(PERSONAS / "planner.md", [
        "taken in the next round, or declined with a reason the plan check can read",
        "one the agents keep raising goes to the operator"], id="1: the planner's persona"),
    pytest.param(PROMPTS / "converge.md", [
        "that the build applied anyway",
        "Declined by the planner, with its reason",
        "Notes raised on this plan, not taken into it"], id="3: converge"),
    pytest.param(PROMPTS / "document.md", ["not at the codebase's root"], id="7: the documenter"),
    pytest.param(PROMPTS / "fragments" / "dialogue.md", [
        "restarts a run that has built nothing from the head of main (FR-125)",
        "never asks the operator to merge main into the run's branch"], id="10: every dialogue speaker"),
    pytest.param(PROMPTS / "dialogue_check.md", [
        "mark it in `notes` as verified, saying how",
        "or as unverified"], id="11: the plan check"),
    pytest.param(PROMPTS / "write_tests.md", [
        "the documentation will state gets one test of its own"], id="13: the test writer"),
    pytest.param(PROMPTS / "build.md", ["the complexity limit"], id="14: the build"),
    pytest.param(PROMPTS / "tidy_code.md", ["the complexity limit"], id="14: a code tidy"),
    pytest.param(PROMPTS / "architecture_review.md", [
        "append it to the end of `{{backlog_done_file}}`",
        "Never rewrite either file whole"], id="15: the architect"),
    pytest.param(PROMPTS / "retro.md", ["the figures stand"], id="16: the retro"),
])
def test_each_agent_is_told_what_its_friction_taught(path, phrases):
    told = " ".join(path.read_text().split())
    for phrase in phrases:
        assert phrase in told, f"{path.name} does not say: {phrase}"


def limits(**settings) -> str:
    sources = inputs.Sources(None, None, None, config.TargetConfig(**settings), config.PROMPTS_DIR)
    return inputs.INPUTS["limits"](sources)


MEASURED = {"readability_command": "complexipy factory", "readability_report": "complexity.json",
            "readability_limit": 17}


@pytest.mark.fr("FR-172")
@pytest.mark.parametrize("settings, present, absent", [
    pytest.param(MEASURED, ["Cognitive complexity: 17 at most"], ["measures no cognitive complexity"],
                 id="readability measured: its limit is named"),
    pytest.param({**MEASURED, "readability_report": ""}, ["this codebase measures no cognitive complexity"], ["17"],
                 id="a command but no report is not measured: no limit is named"),
    pytest.param({"line_length": 120},
                 ["120 characters", "lines under docs/, CHANGELOG.md, README.md are not measured"],
                 ["documentation is not measured"], id="the longest line names the paths it does not measure"),
])
def test_the_limits_name_the_complexity_limit_and_what_the_longest_line_does_not_measure(settings, present, absent):
    told = limits(**settings)
    for phrase in present:
        assert phrase in told, f"the limits do not say: {phrase}\n{told}"
    for phrase in absent:
        assert phrase not in told, f"the limits still say: {phrase}\n{told}"
