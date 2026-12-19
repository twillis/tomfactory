"""Keeping the docs true (FR-198 to FR-201): the documenter fixes what the change made untrue, a new codebase's
documenter may write its README, the final reviews name an untrue doc, and the docs name nothing the factory does not
have. Scenarios 4 and 5 are bound with the route, in tests/test_untrue_doc_route.py; every scenario's requirement
marker comes from tests/workbench/conftest.py's SCENARIOS. `doc_claims` is built by this run, so it is imported inside
the steps that use it."""
import pytest
from pytest_bdd import given, parsers, scenario, then, when

from factory import config, operations
from tests.conftest import PLAN, REVIEW, SOUND, commit_files, git, make_target, script, sprint_settings, to_the_end
from tests.fake_agent import FakeAgent
from tests.test_cycle import EXISTING, TIDIED
from tests.test_sprint_cycle import sprint
from tests.test_untrue_doc_route import MENDED, UNTRUE

FEATURE = "keeping-the-docs-true.feature"
DOCS = ("README.md", "docs/manual.md")
KINDS = {"factory command": "command", "setting in a .factory.toml": "setting",
         "step in the manual's table of steps": "step"}
REVIEWING, CONVERGING = "# Task: review the result", "# Task: is what was built what was approved?"
UNTRUE_DOCS = ("Docs the change made untrue", "quotes the claim")       # the untrue_docs fragment
TO_THE_README = {"envelope": {"summary": "Added a greeting.", "files_changed": ["README.md"]},
                 "files": {"README.md": "# Greeter\n\nCall greet() for a greeting.\n"}}


def told(fake, task) -> str:
    """The prompt of the first call that starts with `task`, its whitespace made single spaces."""
    return " ".join(next(call["prompt"] for call in fake.calls if call["prompt"].startswith(task)).split())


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


@pytest.fixture
def ctx():
    return {}


@given("a run on a codebase whose documentation is its README and its docs folder")
def _readme_and_docs(ctx):
    ctx["files"] = {".factory.toml": config.factory_toml(docs_paths=("README.md", "docs/"))}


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
    ctx["made"] = operations.init_target(tmp_path / "new")


@then("its documenter may write README.md, as well as docs/ and CHANGELOG.md")
def _may_write_readme(ctx):
    made = ctx["made"]
    settings = config.read_target_config(made, git(made, "rev-parse", "HEAD"))
    assert {"README.md", "docs/", "CHANGELOG.md"} <= set(settings.docs_paths)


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
    ctx["docs"] = {name: (config.CLONE / name).read_text() for name in DOCS}


@then(parsers.parse("every {kind} they show in a code block is one the factory has"))
def _all_the_factorys(ctx, kind):
    from factory import doc_claims
    kind, known = KINDS[kind], doc_claims.known_names()
    shown = [found for text in ctx["docs"].values() for found in doc_claims.named(text) if found.kind == kind]
    assert shown, f"the README and the manual show no {kind}: the check reads nothing"
    for name, text in ctx["docs"].items():
        assert [found for found in doc_claims.unknown(text, known) if found.kind == kind] == [], name


@given(parsers.parse("a doc whose code block shows {named}"))
def _shows(ctx, named):
    ctx["text"] = "# A doc\n\n" + (f"```toml\n{named}\n```\n" if "=" in named else f"```bash\n{named}\n```\n")


@given(parsers.parse('a doc whose prose says "{prose}", outside any code block'))
def _prose(ctx, prose):
    ctx["text"] = f"# A doc\n\n{prose}, and factory removes what it made.\n"


@when("the docs are checked")
def _checked(ctx):
    from factory import doc_claims
    ctx["found"] = doc_claims.unknown(ctx["text"], doc_claims.known_names())


@then(parsers.parse("the check names {named} as not the factory's"))
def _caught(ctx, named):
    assert len(ctx["found"]) == 1 and named in ctx["found"][0].line, ctx["found"]


@then("nothing is named as not the factory's")
def _nothing(ctx):
    assert ctx["found"] == []


# ---- FR-200 and FR-198, beyond the scenarios ----

def plain(tmp_path):
    return make_target(tmp_path / "plain"), script(), REVIEWING, {}


def sprinted(tmp_path):
    return commit_files(make_target(tmp_path / "sprint"), sprint_settings()), sprint(), CONVERGING, {}


def tidied(tmp_path):
    entries = [{"envelope": PLAN}, TIDIED, SOUND, REVIEW]
    return commit_files(make_target(tmp_path / "tidy"), EXISTING), entries, REVIEWING, {"run_kind": "tidy-code"}


@pytest.mark.fr("FR-200")
@pytest.mark.parametrize("run, offered", [(plain, True), (sprinted, True), (tidied, False)],
                         ids=["plain review", "sprint converge", "tidy-code review: no documenter to send it to"])
def test_every_final_review_names_untrue_docs_and_only_a_change_run_may_send_one_back(home, tmp_path, fake_notify,
                                                                                      run, offered):
    target, entries, task, kind = run(tmp_path)
    fake = FakeAgent(entries)
    to_the_end(target, fake, **kind)
    prompt = told(fake, task)
    for phrase in UNTRUE_DOCS:
        assert phrase in prompt, phrase
    sent_back = f"The documenter may write {', '.join(config.TargetConfig().docs_paths)}"
    assert (sent_back in prompt) is offered


@pytest.mark.fr("FR-198")
def test_the_documenter_sent_back_for_an_untrue_doc_is_told_to_keep_the_docs_true(cycle):
    _, fake, _, _ = cycle(script(review=[UNTRUE, MENDED, REVIEW]))
    assert "Keep the documentation true" in told(fake, "# Task: mend the docs")
