import pytest
from page_in_browser import assert_hidden, assert_shown, open_page
from page_in_browser import serve, served  # noqa: F401
from playwright.sync_api import expect
from pytest_bdd import given, parsers, scenarios, then, when
from talking import piece, result

scenarios("reading-the-coordinators-replies.feature")

HOLD = {"fake": "hold"}
WORKING = "The coordinator is working"
ALL_IMAGES_DONE = "() => [...document.querySelectorAll('#conversation img')].every((image) => image.complete)"


def reply_text(quoted):
    """The reply as the feature quotes it, its escapes made real: \\" a quote, \\n a line break."""
    return quoted.replace('\\"', '"').replace("\\n", "\n")


def send_from_page(page, text):
    page.locator("#message textarea").fill(text)
    page.locator("#message button").click()


def reply_shown(page):
    return page.locator("#entries .entry.reply")


@given('the workbench is started for a factory with the token "s3cret"')
def _started(served):
    """`served` starts it."""


@given("the operator opens it in a browser")
def _opens(page, served):
    open_page(page, served)


@when('the operator sends "what\'s next?" and the coordinator has not yet replied')
def _held(page, claude):
    claude.reply_with([piece("Looking."), HOLD, result("Looking.", 0.01)])
    send_from_page(page, "what's next?")


@when(parsers.re(r'the operator sends "what\'s next\?" and the coordinator replies "(?P<quoted>.*)"'))
def _replies(page, claude, quoted):  # the text comes as it is written and again as the finished reply
    text = reply_text(quoted)
    claude.reply_with([piece(text), result(text, 0.01)])
    send_from_page(page, "what's next?")
    expect(reply_shown(page)).to_be_visible()


@when("the coordinator's reply ends")
def _ends(claude):
    claude.release()


@then("the conversation shows that the coordinator is working")
def _working(page):
    assert_shown(page.locator("#conversation").get_by_text(WORKING))


@then("the conversation no longer shows that the coordinator is working")
def _not_working(page):
    assert_shown(reply_shown(page))
    assert_hidden(page.locator("#conversation").get_by_text(WORKING))


@then('the reply shows "Run 246" in bold, and "build" and "test" as a list')
def _rendered(page):
    reply = reply_shown(page)
    assert_shown(reply.locator("strong"), reply.locator("li").last)
    assert reply.locator("strong").all_inner_texts() == ["Run 246"]
    assert reply.locator("li").all_inner_texts() == ["build", "test"]


@then('the reply\'s source shows "**Run 246**" as it was written')
def _source(page):
    reply_shown(page).get_by_role("button", name="Source").click()
    assert_shown(reply_shown(page).get_by_text("**Run 246** is next:"))


@then('the page\'s title is still "Workbench"')
def _title(page):  # any image the reply drew has loaded or failed, so its onerror would have run by now
    page.wait_for_function(ALL_IMAGES_DONE)
    assert page.title() == "Workbench"


@pytest.mark.fr("WB-37")
def test_the_reply_being_written_is_shown_rendered_as_it_arrives(page, served, claude):
    claude.reply_with([piece("**Run 246**"), HOLD, result("**Run 246**", 0.01)])
    open_page(page, served)
    send_from_page(page, "what's next?")
    expect(page.locator("#writing strong")).to_have_text("Run 246")
    claude.release()
    expect(reply_shown(page)).to_be_visible()
