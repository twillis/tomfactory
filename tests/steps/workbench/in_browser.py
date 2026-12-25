"""The workbench's steps in a browser: its page served and opened in a headless Chromium. Brought into glue by a star
import, which alone carries a pytest-bdd step."""

from pytest_bdd import given

from tests.drivers.workbench.page_in_browser import open_page


@given('the workbench is started for a factory with the token "s3cret"')
@given('the workbench is started for that factory with the token "s3cret"')
def _started(served):
    """`served` starts it."""


@given("the operator opens it in a browser")
def _opens(ctx, page, served):
    ctx["page"] = open_page(page, served)
