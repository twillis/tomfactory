import pytest
from page_in_browser import PANES, RAILS, assert_hidden, assert_normal, assert_shown, control, open_page, pane_box
from page_in_browser import serve, served  # noqa: F401
from playwright.sync_api import expect
from pytest_bdd import given, parsers, scenarios, then, when

scenarios("arranging-the-page.feature")

RAIL_BEFORE = {"left": None, "centre": "left", "right": "centre"}  # the rail in the column before each pane's


@pytest.fixture
def ctx():
    return {}


def assert_rail(page, pane, name):
    assert_hidden(page.locator(PANES[pane]))
    assert_shown(page.locator(RAILS[pane]))
    assert page.locator(RAILS[pane]).inner_text().strip() == name


@given('the workbench is started for a factory with the token "s3cret"')
def _started(served):
    """`served` starts it."""


@given("the operator opens it in a browser")
def _opens(ctx, page, served):
    ctx["page"] = open_page(page, served)


@when(parsers.parse("the operator maximises the {pane} pane"))
def _maximises(ctx, pane):
    ctx["pane"] = pane
    control(ctx["page"], pane, "Maximise").click()


@given(parsers.parse("the operator has collapsed the {pane} pane"))
@when(parsers.parse("the operator collapses the {pane} pane"))
def _collapses(ctx, pane):
    ctx["centre width"] = pane_box(ctx["page"], "centre")["width"]
    control(ctx["page"], pane, "Collapse").click()


@when("the operator chooses one of those rails")
def _chooses_a_rail(ctx):
    other = next(pane for pane in PANES if pane != ctx["pane"])
    ctx["page"].locator(RAILS[other]).click()


@when(parsers.parse('the operator chooses the rail named "{name}"'))
def _chooses_the_rail(ctx, name):
    ctx["page"].get_by_role("button", name=name, exact=True).click()


@when("the operator opens the workbench again in the same browser")
def _opens_again(ctx, served):
    ctx["page"] = open_page(ctx["page"].context.new_page(), served)


@then("the left, centre and right panes are shown at their normal size")
@then("the three panes are shown at their normal size")
def _normal(ctx):
    assert_normal(ctx["page"])


@then(parsers.parse("the {pane} pane fills the page but for a rail for each of the other two panes"))
def _fills_the_page(ctx, pane):
    page, others = ctx["page"], [other for other in PANES if other != pane]
    for other in others:
        expect(page.locator(PANES[other])).to_be_hidden()
        expect(page.locator(RAILS[other])).to_be_visible()
    expect(control(page, pane, "Maximise")).to_have_attribute("aria-pressed", "true")
    box, rails = pane_box(page, pane), {other: page.locator(RAILS[other]).bounding_box() for other in others}
    assert box["width"] >= page.viewport_size["width"] - sum(rail["width"] for rail in rails.values()) - 1
    assert all(rail["y"] == pytest.approx(box["y"], abs=1) for rail in rails.values())  # one row, not a new one
    before = rails.get(RAIL_BEFORE[pane])
    assert box["x"] == pytest.approx(before["x"] + before["width"] if before else 0, abs=1)


@then(parsers.parse('the {pane} pane is shown only as a rail named "{name}", and the centre pane takes its room'))
def _rail_and_room(ctx, pane, name):
    page = ctx["page"]
    assert_rail(page, pane, name)
    centre, rail = pane_box(page, "centre"), page.locator(RAILS[pane]).bounding_box()
    assert centre["width"] > ctx["centre width"]
    if pane == "left":
        assert centre["x"] == pytest.approx(rail["x"] + rail["width"], abs=1)
    else:
        assert centre["x"] + centre["width"] == pytest.approx(rail["x"], abs=1)


@then(parsers.parse('the {pane} pane is shown only as a rail named "{name}"'))
def _rail(ctx, pane, name):
    assert_rail(ctx["page"], pane, name)


@then("the centre pane can be maximised, and offers no way to collapse it")
def _centre_never_collapses(ctx):
    assert_shown(control(ctx["page"], "centre", "Maximise"))  # its controls are drawn, so a Collapse would be too
    assert control(ctx["page"], "centre", "Collapse").count() == 0


@pytest.mark.fr("WB-34")
@pytest.mark.parametrize("stored", [
    "not json",
    "null",
    "[]",
    '{"left":"normal"}',
    '{"left":"wide","centre":"normal","right":"normal"}',
    '{"left":"normal","centre":"collapsed","right":"normal"}',
    '{"left":"maximised","centre":"normal","right":"maximised"}',
])
def test_an_untrusted_stored_arrangement_is_ignored_and_the_next_one_replaces_it(page, served, stored):
    open_page(page, served)
    page.evaluate("(stored) => localStorage.setItem('workbench.arrangement', stored)", stored)
    open_page(page, served)
    assert_normal(page)
    control(page, "left", "Collapse").click()
    expect(page.locator(RAILS["left"])).to_be_visible()
    kept = page.evaluate("() => JSON.parse(localStorage.getItem('workbench.arrangement'))")
    assert kept == {"left": "collapsed", "centre": "normal", "right": "normal"}
