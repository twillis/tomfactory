"""Keeping the docs true (FR-198 to FR-201): the documenter fixes what the change made untrue, a new codebase's
documenter may write its README, the final reviews name an untrue doc, and the docs name nothing the factory does not
have. Scenarios 4 and 5 are bound with the route, in tests/test_untrue_doc_route.py, and the route's unit tests are in
tests/test_workflow.py; every scenario's requirement marker comes from tests/scenario_requirements.py's SCENARIOS."""
import pytest
from pytest_bdd import given, parsers, scenario, then, when

from tests.drivers.docs import REVIEWING, UNTRUE_DOCS, known_names, named, the_readme_and_manual, unknown
from tests.drivers.runs import docs_paths_at_head, init_target, script, settings_file, told

FEATURE = "keeping-the-docs-true.feature"
KINDS = {"factory command": "command", "setting in a .factory.toml": "setting",
         "step in the manual's table of steps": "step"}
TO_THE_README = {"envelope": {"summary": "Added a greeting.", "files_changed": ["README.md"]},
                 "files": {"README.md": "# Greeter\n\nCall greet() for a greeting.\n"}}


# ---- the scenarios of keeping-the-docs-true.feature, but 4 and 5 ----
# Each also carries its marker here: run alone, as the red run runs this file, the workbench's conftest is not loaded,
# and the S8 gate would refuse an unmarked test. Marked twice in the whole suite, a requirement is still named once.

@pytest.mark.fr("FR-198")
@scenario(FEATURE, "The documenter is asked to make the docs true, not only to log the change")
def test_the_documenter_is_asked_to_make_the_docs_true_not_only_to_log_the_change():
    pass


@pytest.mark.fr("FR-199")
@scenario(FEATURE, "A new codebase's documenter may change its README")
def test_a_new_codebases_documenter_may_change_its_readme():
    pass


@pytest.mark.fr("FR-200")
@scenario(FEATURE, "The final review names a doc the change made untrue")
def test_the_final_review_names_a_doc_the_change_made_untrue():
    pass


@pytest.mark.fr("FR-201")
@scenario(FEATURE, "The docs name nothing the factory does not have")
def test_the_docs_name_nothing_the_factory_does_not_have():
    pass


@pytest.mark.fr("FR-201")
@scenario(FEATURE, "A doc that names something the factory does not have is caught")
def test_a_doc_that_names_something_the_factory_does_not_have_is_caught():
    pass


@pytest.mark.fr("FR-201")
@scenario(FEATURE, "A sentence that begins with \"factory\" is not a command")
def test_a_sentence_that_begins_with_factory_is_not_a_command():
    pass


@given("a run on a codebase whose documentation is its README and its docs folder")
def _readme_and_docs(ctx):
    ctx["files"] = {".factory.toml": settings_file(docs_paths=("README.md", "docs/"))}


@when("the document step's prompt is written")
def _document_prompt(ctx, cycle):
    _, fake, _, _ = cycle(script(document=TO_THE_README), files=ctx["files"])
    ctx["told"] = told(fake, "# Task: document the change")


@then("it asks the documenter to find what the change made untrue in the codebase's documentation, and fix it")
def _find_and_fix(ctx):
    for phrase in ("README.md, docs/", "find every statement the change made untrue", "Fix each one"):
        assert phrase in ctx["told"], phrase


@then("it still asks for the change's entry in the changelog")
def _changelog(ctx):
    assert "the changelog holds one entry for this change" in ctx["told"]


@when("a new codebase is made with factory init-target")
def _made(ctx, tmp_path):
    ctx["made"] = init_target(tmp_path / "new")


@then("its documenter may write README.md, as well as docs/ and CHANGELOG.md")
def _may_write_readme(ctx):
    assert {"README.md", "docs/", "CHANGELOG.md"} <= set(docs_paths_at_head(ctx["made"]))


@when("the review step's prompt is written")
def _review_prompt(ctx, cycle):
    _, fake, _, _ = cycle(script())
    ctx["told"] = told(fake, REVIEWING)


@then("it asks the reviewer to name each doc that says something the change made untrue, with the claim")
def _names_each(ctx):
    for phrase in (*UNTRUE_DOCS, "untrue_doc"):
        assert phrase in ctx["told"], phrase


@given("the README and the manual")
def _readme_and_manual(ctx):
    ctx["docs"] = the_readme_and_manual()


@then(parsers.parse("every {kind} they show in a code block is one the factory has"))
def _all_the_factorys(ctx, kind):
    kind, known = KINDS[kind], known_names()
    shown = [found for text in ctx["docs"].values() for found in named(text) if found.kind == kind]
    assert shown, f"the README and the manual show no {kind}: the check reads nothing"
    for name, text in ctx["docs"].items():
        assert [found for found in unknown(text, known) if found.kind == kind] == [], name


@given(parsers.parse("a doc whose code block shows {named}"))
def _shows(ctx, named):
    ctx["text"] = "# A doc\n\n" + (f"```toml\n{named}\n```\n" if "=" in named else f"```bash\n{named}\n```\n")


@given(parsers.parse('a doc whose prose says "{prose}", outside any code block'))
def _prose(ctx, prose):
    ctx["text"] = f"# A doc\n\n{prose}, and factory removes what it made.\n"


@when("the docs are checked")
def _checked(ctx):
    ctx["found"] = unknown(ctx["text"], known_names())


@then(parsers.parse("the check names {named} as not the factory's"))
def _caught(ctx, named):
    assert len(ctx["found"]) == 1 and named in ctx["found"][0].line, ctx["found"]


@then("nothing is named as not the factory's")
def _nothing(ctx):
    assert ctx["found"] == []
