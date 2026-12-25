"""The workbench page in a headless Chromium (pytest-playwright): the one module the browser tool sits behind.

`serve` starts a server for any app on 127.0.0.1, `address` is a server's address, and `served` the address of one for
the workbench with the token "s3cret"; `serve` and `served` need the `start` fixture from
tests/drivers/workbench/app.py. `open_page` opens it with a token, or at its bare address with `token=None`, with the
page's libraries answered from the copies tests/set_up_page_tests.py keeps, offline. Monaco is not kept: its loader is
refused, and the page runs without it. The three panes and their rails (WB-33) are named here once."""

import threading
from urllib.parse import quote

import pytest
from playwright.sync_api import expect

from tests.set_up_page_tests import CDN, kept_copy
from workbench.web import WorkbenchServer

PANES = {"left": "#side", "centre": "#view", "right": "#conversation"}
RAILS = {"left": "#rail-left", "centre": "#rail-centre", "right": "#rail-right"}


@pytest.fixture
def serve(start):
    """`serve(app, port=0)` starts a server for `app` on 127.0.0.1 and returns it. At the end each server it started
    stops (one a test stopped already too, harmlessly), before `start` stops their apps and any fake they hold."""
    servers = []

    def serve(app, port=0):
        server = WorkbenchServer(app, ("127.0.0.1", port))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        servers.append(server)
        return server

    yield serve
    for server in servers:
        server.shutdown()
        server.server_close()


def address(server):
    return f"http://127.0.0.1:{server.server_address[1]}"


@pytest.fixture
def served(serve, start):
    """The address of a workbench from `start("s3cret")`."""
    return address(serve(start('s3cret')))


def _from_kept_copies(route):
    copy = kept_copy(route.request.url)
    if copy.is_file():
        route.fulfill(path=copy)
    else:
        route.abort()


def open_page(page, address, token="s3cret"):
    """Open the workbench as the operator does: at the address with the token, or with `token=None` at its bare
    address, as a browser that was given the token before opens it again."""
    page.route(CDN + "**", _from_kept_copies)
    page.goto(f"{address}/" if token is None else f"{address}/?token={quote(token, safe='')}")
    return page


def control(page, pane, name):
    """A pane's own button: "Maximise", or "Collapse" on a side pane."""
    return page.locator(PANES[pane]).get_by_role("button", name=name)


def pane_box(page, pane):
    return page.locator(PANES[pane]).bounding_box()


def assert_shown(*locators):
    """Each is visible, waited for as Playwright's expect waits."""
    for locator in locators:
        expect(locator).to_be_visible()


def assert_hidden(*locators):
    """Each is hidden or absent, waited for as Playwright's expect waits."""
    for locator in locators:
        expect(locator).to_be_hidden()


def assert_normal(page):
    for pane, shown in PANES.items():
        expect(page.locator(shown)).to_be_visible()
        expect(page.locator(RAILS[pane])).to_have_count(1)
        expect(page.locator(RAILS[pane])).to_be_hidden()
        expect(control(page, pane, "Maximise")).to_be_visible()
        expect(control(page, pane, "Maximise")).to_have_attribute("aria-pressed", "false")
        if pane != "centre":
            expect(control(page, pane, "Collapse")).to_be_visible()
    assert_normal_sizes(page)


def assert_normal_sizes(page):
    """Side by side in one row, left to right: the left pane 300px wide, the centre the rest, the right 380px."""
    width = page.viewport_size["width"]
    expected = {"left": (0, 300), "centre": (300, width - 680), "right": (width - 380, 380)}
    boxes = {pane: pane_box(page, pane) for pane in PANES}
    for pane, (x, wide) in expected.items():
        assert boxes[pane]["x"] == pytest.approx(x, abs=1), pane
        assert boxes[pane]["width"] == pytest.approx(wide, abs=1), pane
        assert boxes[pane]["y"] == pytest.approx(boxes["left"]["y"], abs=1), pane  # one row, not a new one
