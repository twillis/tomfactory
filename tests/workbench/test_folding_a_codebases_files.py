import re

import pytest
from page_in_browser import assert_hidden, assert_shown, open_page
from page_in_browser import serve, served  # noqa: F401
from pytest_bdd import given, scenarios, then, when
from story_records import run_record

scenarios("folding-a-codebases-files.feature")


def folder(page, name):
    """A folder of the files tree by its exact name, so "app" never matches "app/greet.py"."""
    return page.locator("#tree summary", has_text=re.compile(rf"^{re.escape(name)}/$"))


def file_shown(page, name):
    return page.locator("#tree").get_by_text(name)


@given('a codebase whose last commit holds "README.md", "app/greet.py" and "app/util/text.py"')
def _codebase(codebase):  # conftest's codebase, its main given a folder within a folder
    codebase.commit({"app/util/text.py": "SPACE = ' '\n", "app/old.py": None}, "a folder within a folder")


@given("the factory's runs include run 7 on that codebase")
def _run_7(factory, codebase):
    assert [(run["id"], run["target"]) for run in factory.runs] == [(7, str(codebase.path))]


@given('the workbench is started for that factory with the token "s3cret"')
def _started(served):
    """`served` starts it."""


@given("the operator opens it in a browser")
def _opens(page, served):
    open_page(page, served)


@when("the operator chooses the codebase")
def _chooses(page):
    page.locator("#codebases .run-codebase").click()


@when('the operator chooses the codebase and opens the folder "app"')
def _opens_app(page):
    _chooses(page)
    folder(page, "app").click()


@when('the operator chooses the folder "app" again')
def _folds_app(page):
    folder(page, "app").click()


@then('"README.md" and the folder "app" are shown, and "greet.py" is not')
def _top_level(page):
    assert_shown(file_shown(page, "README.md"), folder(page, "app"))
    assert_hidden(file_shown(page, "greet.py"))


@then('"greet.py" and the folder "util" are shown, and "text.py" is not')
def _app_open(page):
    assert_shown(file_shown(page, "greet.py"), folder(page, "util"))
    assert_hidden(file_shown(page, "text.py"))


@then('"greet.py" is no longer shown')
def _app_folded(page):
    assert_shown(folder(page, "app"))  # the tree is still drawn, its folder folded
    assert_hidden(file_shown(page, "greet.py"))


@pytest.mark.fr("WB-35")
def test_a_run_s_changed_files_open_unfolded_as_they_are_only_those_it_changed(page, served, factory):
    factory.records[7] = run_record(7, **factory.runs[0])  # on conftest's codebase, which it changed
    open_page(page, served)
    page.locator("#runs li.run").click()
    assert_shown(folder(page, "app"), file_shown(page, "greet.py"))  # labelled "greet.py (changed)", so not exact
