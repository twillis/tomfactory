"""A document the factory embeds in a prompt keeps the prompt's outline (FR-173, item 8 of the change record of
2026-12-02): its headings are pushed below the heading above its placeholder, so run 170's approved plan no longer
showed as a 22-byte section in the step viewer. Fenced code is not an outline, in the document or in the prompt.

Only the cases that push a heading fail before the build; the rest guard the rule's limits (S8)."""
import pytest

from factory import inputs, run_record
from tests.drivers.runs import PLAN, git, script

PROMPT = "# T\n\n## The approved plan\n\n{{plan}}"
FENCED = "# T\n\n## Output\n\n```text\n{{plan}}\n```"


@pytest.mark.fr("FR-173")
@pytest.mark.parametrize("prompt, document, shown", [
    (PROMPT, "# Plan\n## Part", "### Plan\n#### Part"),
    (PROMPT, "### Plan\n#### Part", "### Plan\n#### Part"),                     # already below its section
    ("### 1. The constitution\n\n{{plan}}", "## A\n### B", "#### A\n##### B"),  # its top level is not always 1
    ("{{plan}}", "# Plan", "# Plan"),                                            # no heading above the placeholder
    (PROMPT, "# Plan\n```\n# a comment\n```\n## After", "### Plan\n```\n# a comment\n```\n#### After"),
    (PROMPT, "# Plan\n```\n~~~\n# a comment\n```", "### Plan\n```\n~~~\n# a comment\n```"),   # ~~~ does not close ```
    (PROMPT, "# Plan\n##### Deep", "### Plan\n###### Deep"),                    # Markdown has no level 7
    (PROMPT, "# Plan\n#173 is the card", "### Plan\n#173 is the card"),          # no space: not a heading
    (PROMPT, "Just words, with no headings.", "Just words, with no headings."),
    (FENCED, "# not a heading", "# not a heading"),                              # the placeholder is inside a fence
    (PROMPT, "  \n", "(none)"),
])
def test_an_embedded_documents_headings_sit_below_its_section(prompt, document, shown):
    assert inputs.fill(prompt, {"plan": document}) == prompt.replace("{{plan}}", shown)


RAW = "--- a/hello.py\n+++ b/hello.py\n# a comment, not a heading\n+    return 'hello'"     # no edge whitespace


@pytest.mark.fr("FR-173")
@pytest.mark.parametrize("name, extended", [
    ("failure", False),
    ("probe_output", False),        # prompts/write_findings.md puts it unfenced under a `## ` heading
    ("diff", False),                # and this one too
    ("request", True),              # a caller extends the default with (*VERBATIM, ...)
])
def test_raw_output_unfenced_under_a_heading_is_given_exactly_as_it_was(name, extended):
    placeholder = "{{" + name + "}}"
    prompt = f"# T\n\n## What it printed\n\n{placeholder}"
    verbatim = {"verbatim": (*inputs.VERBATIM, name)} if extended else {}
    assert inputs.fill(prompt, {name: RAW}, **verbatim) == prompt.replace(placeholder, RAW)


@pytest.mark.fr("FR-173")
def test_the_run_records_approved_plan_sits_below_its_section(cycle):
    planned = {"envelope": {**PLAN, "plan": "# Plan\n\nAdd hello.py.\n\n## Steps\n\n1. Write greet()."}}
    run, _, _, target = cycle(script(plan=planned))
    record = git(target, "show", f"{run.branch}:{run_record.name(run)}")
    plan = record[record.index("## The approved plan (version 1)"):]
    assert "\n### Plan\n" in plan and "\n#### Steps\n" in plan
    assert "\n# Plan\n" not in record and "\n## Steps\n" not in record     # no heading of the plan's outranks it
