"""Glue for reopening-the-page.feature (WB-2), in a headless Chromium, and the handler's part in it over HTTP.

The page reads its run list and codebases again every 10 seconds and every page shares the one FakeFactory, so no
glue counts all of `factory.calls` while a page that is let in stays open: scenario 4 counts only `show` calls, which
a refresh never makes."""

import http.client
import json
from urllib.parse import quote

import pytest
from page_in_browser import open_page, serve  # noqa: F401
from playwright.sync_api import expect
from pytest_bdd import given, parsers, scenarios, then, when

scenarios("reopening-the-page.feature")

REFUSED = {"error": "refused"}
FROM_ELSEWHERE = """async (port) => {
  const there = `http://127.0.0.1:${port}`, sent = {credentials: "include", mode: "no-cors"};
  await Promise.allSettled([
    fetch(`${there}/api/runs/7/story`, sent),
    fetch(`${there}/api/conversation/messages`,
          {...sent, method: "POST", body: '{"text":"hello"}', headers: {"Content-Type": "text/plain"}}),
  ]);
}"""


@pytest.fixture
def ctx():
    return {}


def address(server):
    return f"http://127.0.0.1:{server.server_address[1]}"


def kept(page, server):
    """The cookie the browser keeps for this workbench's port, as Playwright reports it; None if it keeps none."""
    cookies = {cookie["name"]: cookie for cookie in page.context.cookies()}
    return cookies.get(f"workbench-{server.server_address[1]}")


def shows_run_7(page):
    expect(page.locator("#runs li.run", has_text="#7")).to_be_visible()


def loaded(page):
    """The two lists the page reads on opening are shown. The costs are read only when chosen: never waited for."""
    shows_run_7(page)
    expect(page.locator("#codebases li")).to_have_count(1)


def shows(factory):
    return len([call for call in factory.calls if "show" in call])


@given('the workbench is started with the token "s3cret"')
def _started(ctx, serve, start):
    ctx["app"] = start("s3cret")
    ctx["server"] = serve(ctx["app"])


@given(parsers.parse('the operator has opened the workbench with the token "{token}"'))
@when(parsers.parse('the operator opens the workbench with the token "{token}"'))
def _opens(ctx, page, token):
    ctx["page"] = open_page(page, address(ctx["server"]), token=token)
    loaded(ctx["page"])


@when("the operator reloads the page")
def _reloads(ctx):
    ctx["reply"] = ctx["page"].reload()


@when("the operator opens the workbench's address, without a token, in a new tab of the same browser")
def _new_tab(ctx):
    ctx["page"] = open_page(ctx["page"].context.new_page(), address(ctx["server"]), token=None)


@when("a browser that has never opened the workbench asks for the run list without a token")
def _never_given(ctx, page, factory):
    ctx["calls"] = len(factory.calls)
    ctx["reply"] = page.goto(address(ctx["server"]) + "/api/runs")


@given('the workbench has been started again with the token "n3w"')
def _started_again(ctx, serve, start, factory):
    first = ctx["server"]
    first.shutdown()  # straight after the page loaded, so no load-time request is still out
    first.server_close()
    ctx["server"] = serve(start("n3w"), port=first.server_address[1])
    cookie = kept(ctx["page"], ctx["server"])
    assert cookie is not None and cookie["value"] == "s3cret", "the browser does not keep the old token"
    ctx["calls"] = len(factory.calls)


@given('a second workbench is started with the token "0ther", listening on another port')
def _second(ctx, serve, start):
    ctx["second"] = serve(start("0ther"))


@given("the operator has opened both, each with its own token")
def _opens_both(ctx, page):
    ctx["pages"] = [open_page(page, address(ctx["server"]), token="s3cret"),
                    open_page(page.context.new_page(), address(ctx["second"]), token="0ther")]
    for each in ctx["pages"]:
        loaded(each)


@when("the operator reloads each page")
def _reloads_each(ctx):
    for each in ctx["pages"]:
        each.reload()


@then("the page lists the factory's runs, as it did before the reload")
@then("the page lists the factory's runs")
def _lists(ctx):
    runs = ctx["page"].locator("#runs li.run")
    expect(runs.filter(has_text="#7")).to_be_visible()
    assert runs.count() == 1, "the run list is not the factory's one run"


@then("each page lists its factory's runs")
def _each_lists(ctx):
    for each in ctx["pages"]:
        runs = each.locator("#runs li.run")
        expect(runs.filter(has_text="#7")).to_be_visible()
        assert runs.count() == 1, f"{each.url} does not list the factory's one run"


@then("it is refused, and nothing about the factory's runs is in the reply")
def _refused(ctx, factory):
    assert (ctx["reply"].status, ctx["reply"].json()) == (403, REFUSED)
    assert len(factory.calls) == ctx["calls"]


@then("the page's own scripts cannot read what the browser keeps to let it back in")
def _out_of_scripts_reach(ctx):
    cookie = kept(ctx["page"], ctx["server"])
    assert cookie is not None, "the browser keeps nothing for this workbench's port"
    assert (cookie["httpOnly"], cookie["sameSite"]) == (True, "Strict")
    assert "workbench-" not in ctx["page"].evaluate("document.cookie")


@then("the workbench accepts it only from its own page or the operator's own reload, typed address or new tab, and "
      "refuses it from any other site or port")
def _only_from_its_own_page(ctx, serve, start, factory):
    page, app, port = ctx["page"], ctx["app"], ctx["server"].server_address[1]
    shows_run_7(page)  # the page's own requests carry no token once built: they were let in on the cookie
    assert page.reload().status == 200, "the operator's own reload is refused"
    loaded(page)
    assert page.goto(address(ctx["server"]) + "/").status == 200, "the operator's typed address is refused"
    loaded(page)
    loaded(open_page(page.context.new_page(), address(ctx["server"]), token=None))  # a new tab, no token
    for host in ("127.0.0.1", "localhost"):  # another port on the same site; another site
        other = open_page(page.context.new_page(), f"http://{host}:{serve(start('0ther')).server_address[1]}",
                          token="0ther")
        loaded(other)
        before = (shows(factory), len(app.conversation.state()["entries"]))
        assert refused_from(other, port) == (403, 403), f"a page on {host} is not refused"
        assert (shows(factory), len(app.conversation.state()["entries"])) == before, f"a page on {host} got in"


def refused_from(other, port):
    """The statuses this workbench gave the run's story and a message, asked for from the page `other`. From another
    port they arrive same-site with this workbench's cookie; from another site, without it. Both resolve opaque in the
    page, so the statuses are read from the browser's network events. /api/runs refused on same-site is pinned by the
    handler test below."""
    there = f"http://127.0.0.1:{port}"
    with other.expect_response(f"{there}/api/runs/7/story") as story, \
            other.expect_response(f"{there}/api/conversation/messages") as message:
        other.evaluate(FROM_ELSEWHERE, port)
    return story.value.status, message.value.status


def ask(server, target, headers):
    connection = http.client.HTTPConnection(*server.server_address, timeout=10)
    try:
        connection.request("GET", target, headers=headers)
        reply = connection.getresponse()
        return reply, reply.read()
    finally:
        connection.close()


@pytest.mark.fr("WB-2")
@pytest.mark.parametrize(("cookie", "fetch_site", "status"), [
    pytest.param("workbench-{port}=s3cret", "same-origin", 200, id="its-own"),
    pytest.param("other; workbench-{port}=s3cret", "same-origin", 200, id="after-a-bare-name"),
    pytest.param('a="b; workbench-{port}=s3cret', "same-origin", 200, id="after-an-open-quote"),
    pytest.param("a<b=1; workbench-{port}=s3cret", "same-origin", 200, id="after-a-name-SimpleCookie-rejects"),
    pytest.param("workbench-{port}=s3cret", "same-site", 403, id="from-another-port"),
    pytest.param("workbench-{other}=s3cret", "same-origin", 403, id="another-port-s-cookie"),
])
def test_the_handler_reads_the_workbench_s_own_cookie_and_the_browser_s_fetch_site(
        serve, start, factory, cookie, fetch_site, status):
    server = serve(start("s3cret"))
    port = server.server_address[1]
    sent = {"Cookie": cookie.format(port=port, other=port + 1), "Sec-Fetch-Site": fetch_site}
    reply, body = ask(server, "/api/runs", sent)
    assert reply.status == status
    if status == 200:
        assert [run["id"] for run in json.loads(body)["runs"]] == [7]
    else:
        assert (json.loads(body), factory.calls) == (REFUSED, [])


@pytest.mark.fr("WB-2")
@pytest.mark.parametrize("token", ["s3cret", 'a b;"c,='])  # free text, as --token allows
def test_the_page_opened_with_the_token_gives_the_browser_a_cookie_that_lets_it_back_in(serve, start, token):
    server = serve(start(token))
    reply, _ = ask(server, f"/?token={quote(token, safe='')}", {})
    set_cookies = reply.msg.get_all("Set-Cookie") or []
    assert (reply.status, len(set_cookies)) == (200, 1)
    pair, *attributes = [part.strip() for part in set_cookies[0].split(";")]
    assert pair.partition("=")[0] == f"workbench-{server.server_address[1]}"
    attributes = {attribute.lower() for attribute in attributes}
    assert {"httponly", "samesite=strict", "path=/"} <= attributes
    assert not [attribute for attribute in attributes if attribute.startswith(("expires", "max-age"))]
    back, _ = ask(server, "/api/runs", {"Cookie": pair, "Sec-Fetch-Site": "same-origin"})
    assert back.status == 200
