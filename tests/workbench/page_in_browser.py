"""The workbench page in a headless Chromium (pytest-playwright): the one module the browser tool sits behind.

`served` starts the workbench with the token "s3cret" on 127.0.0.1; `open_page` opens it with the page's libraries
answered from the copies tests/set_up_page_tests.py keeps, offline. Monaco is not kept: its loader is refused, and the
page runs without it. The three panes and their rails (WB-33) are named here once."""

import threading

import pytest
from playwright.sync_api import expect

from tests.set_up_page_tests import CDN, kept_copy
from workbench.web import WorkbenchServer

PANES = {"left": "#side", "centre": "#view", "right": "#conversation"}
RAILS = {"left": "#rail-left", "centre": "#rail-centre", "right": "#rail-right"}


@pytest.fixture
def served(start):
    """The address of a workbench from `start("s3cret")`; at the end its server and coordinator stop, so a fake
    held by a failing test is ended."""
    app = start("s3cret")
    server = WorkbenchServer(app, ("127.0.0.1", 0))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_address[1]}"
    server.shutdown()
    server.server_close()
    app.stop()


def _from_kept_copies(route):
    copy = kept_copy(route.request.url)
    if copy.is_file():
        route.fulfill(path=copy)
    else:
        route.abort()


def open_page(page, address):
    """Open the workbench as the operator does. The page takes the token out of its address, so it is opened again
    this way, never reloaded."""
    page.route(CDN + "**", _from_kept_copies)
    page.goto(f"{address}/?token=s3cret")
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
