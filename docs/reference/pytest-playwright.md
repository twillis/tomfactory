# Playwright reference for run 263: pytest-playwright 0.10.0, playwright 1.66.1, pytest-bdd 9.0.1

Written by the orchestrator on 2026-12-20 for the architect's Q733, from the installed packages: their own signatures and docstrings for the parts the run's browser scenarios need, and what was measured. Added as a test dependency by hand on main (merge a7fc06d); `tests/set_up_page_tests.py` installs the browser.

## Measured, 2026-12-20

- **Inside the factory's sandbox, offline** (the setup command run first, contained with the network, its home
  writable; then a probe contained without the network, the home read-only): `playwright install --only-shell
  chromium` puts a headless Chromium under `$HOME/.cache/ms-playwright`, which is the codebase's own home in a run;
  `sync_playwright().chromium.launch()` starts it; a page reaches a `ThreadingHTTPServer` on `127.0.0.1` in the same
  sandbox.
- **The page's libraries, offline:** with `page.route(CDN + "**", answer)`, where `answer` calls
  `route.fulfill(path=kept_copy(route.request.url))` when the copy exists and `route.abort()` otherwise (both from
  `tests/set_up_page_tests.py`), `workbench/page.html` loads with `window.marked` an object and `window.DOMPurify` a
  function. Only three CDN requests are made at load: marked, DOMPurify and Monaco's `loader.js`; the last is aborted,
  and the page still loads and runs.
- **pytest-bdd steps take the `page` fixture as any argument** (a `@given`/`@when`/`@then` function with a `page: Page`
  parameter receives the test's page), and a `target_fixture` step can return a second page.
- **Opened again in the same browser:** `page.context.new_page()` opens a second page in the same browser context; a
  `localStorage` value set by the first page is there in the second (`expect(second.locator(...)).to_have_text(...)`
  passed). A new context (`new_context()` fixture, or `browser.new_context()`) starts with empty storage.
- **The plugin's own fixtures:** `browser` is session-scoped; `context` and `page` are new for each test, so storage
  never leaks between tests. Its autouse session fixture `delete_output_dir` removes the `--output` folder
  (`test-results` by default) at the start of a session; this codebase has none.

## pytest-playwright fixtures

### browser_context_args

```python
@pytest.fixture(scope="session")
def browser_context_args(
    pytestconfig: Any,
    playwright: Playwright,
    device: Optional[str],
    base_url: Optional[str],
    _pw_artifacts_folder: tempfile.TemporaryDirectory,
) -> Dict:
    context_args = {}
    if device:
        context_args.update(playwright.devices[device])
    if base_url:
        context_args["base_url"] = base_url

    video_option = pytestconfig.getoption("--video")
    capture_video = video_option in ["on", "retain-on-failure"]
    if capture_video:
        context_args["record_video_dir"] = _pw_artifacts_folder.name

    return context_args
```

### new_context

```python
@pytest.fixture
def new_context(
    browser: Browser,
    browser_context_args: Dict,
    _artifacts_recorder: "ArtifactsRecorder",
    request: pytest.FixtureRequest,
) -> Generator[CreateContextCallback, None, None]:
    browser_context_args = browser_context_args.copy()
    context_args_marker = next(request.node.iter_markers("browser_context_args"), None)
    additional_context_args = context_args_marker.kwargs if context_args_marker else {}
    browser_context_args.update(additional_context_args)
    contexts: List[BrowserContext] = []
    debug_cli = request.config.getoption("--playwright-debug", default=None) == "cli"

    def _new_context(**kwargs: Any) -> BrowserContext:
        context = browser.new_context(**browser_context_args, **kwargs)
        original_close = context.close

        def _close_wrapper(*args: Any, **kwargs: Any) -> None:
            contexts.remove(context)
            _artifacts_recorder.on_will_close_browser_context(context)
            original_close(*args, **kwargs)

        context.close = _close_wrapper
        if (
            debug_cli and not contexts
        ):  # CLI attach drives contexts()[0] only — bind/print/pause on first context.
            _run_debug_cli(browser, context, str(request.config.rootpath))
        contexts.append(context)
        _artifacts_recorder.on_did_create_browser_context(context)
        return context

    yield cast(CreateContextCallback, _new_context)
    for context in contexts.copy():
        context.close()
```

### browser

```python
@pytest.fixture(scope="session")
def browser(launch_browser: Callable[[], Browser]) -> Generator[Browser, None, None]:
    browser = launch_browser()
    yield browser
    browser.close()
```

### browser_type_launch_args

```python
@pytest.fixture(scope="session")
def browser_type_launch_args(pytestconfig: Any, request: pytest.FixtureRequest) -> Dict:
    launch_options = {}
    headed_option = pytestconfig.getoption("--headed")
    if headed_option:
        launch_options["headless"] = False
    elif (
        VSCODE_PYTHON_EXTENSION_ID in sys.argv[0]
        and _is_debugger_attached()
        and _has_display()
    ):
        # When the VSCode debugger is attached, then launch the browser headed by default
        launch_options["headless"] = False
    browser_channel_option = pytestconfig.getoption("--browser-channel")
    if browser_channel_option:
        launch_options["channel"] = browser_channel_option
    slowmo_option = pytestconfig.getoption("--slowmo")
    if slowmo_option:
        launch_options["slow_mo"] = slowmo_option
    # Per-test launch options via
    # @pytest.mark.parametrize("browser_type_launch_args", [{...}], indirect=True)
    # override the command line options above. The fixture is session scoped, so
    # each distinct value launches its own browser.
    if hasattr(request, "param"):
        if not isinstance(request.param, Mapping):
            raise pytest.UsageError(
                "browser_type_launch_args expects a mapping of launch options, "
                f"got {type(request.param).__name__}: {request.param!r}"
            )
        launch_options.update(request.param)
    return launch_options
```

`page` and `context` are function-scoped fixtures: a fresh context and page for each test, closed after it.

## Page

### Page.goto(self, url: str, *, referer: Optional[str] = None, timeout: Union[float, datetime.timedelta, NoneType] = None, wait_until: Optional[Literal['commit', 'domcontentloaded', 'load', 'networkidle']] = None) -> Optional[ForwardRef('Response')]

Page.goto

Returns the main resource response. In case of multiple redirects, the navigation will resolve with the first
non-redirect response.

The method will throw an error if:
- there's an SSL error (e.g. in case of self-signed certificates).
- target URL is invalid.
- the `timeout` is exceeded during navigation.
- the remote server does not respond or is unreachable.
- the main resource failed to load.

The method will not throw an error when any valid HTTP status code is returned by the remote server, including 404
"Not Found" and 500 "Internal Server Error".  The status code for such responses can be retrieved by calling
`response.status`.

**NOTE** The method either throws an error or returns a main resource response. The only exceptions are navigation
to `about:blank` or navigation to the same URL with a different hash, which would succeed and return `null`.

**NOTE** Headless mode doesn't support navigation to a PDF document. See the
[upstream issue](https://bugs.chromium.org/p/chromium/issues/detail?id=761295).

Parameters
----------
url : str
    URL to navigate page to. The url should include scheme, e.g. `https://`. When a `base_url` via the context options
    was provided and the passed URL is a path, it gets merged via the
    [`new URL()`](https://developer.mozilla.org/en-US/docs/Web/API/URL/URL) constructor.
referer : Union[str, None]
    Referer header value. If provided it will take preference over the referer header value set by
    `page.set_extra_http_headers()`.
timeout : Union[float, None]
    Maximum operation time in milliseconds, defaults to 30 seconds, pass `0` to disable timeout. The default value can
    be changed by using the `browser_context.set_default_navigation_timeout()`,
    `browser_context.set_default_timeout()`, `page.set_default_navigation_timeout()` or `page.set_default_timeout()`
    methods.
wait_until : Union["commit", "domcontentloaded", "load", "networkidle", None]
    When to consider operation succeeded, defaults to `load`. Events can be either:
    - `'domcontentloaded'` - consider operation to be finished when the `DOMContentLoaded` event is fired.
    - `'load'` - consider operation to be finished when the `load` event is fired.
    - `'networkidle'` - **DISCOURAGED** consider operation to be finished when there are no network connections for
      at least `500` ms. Don't use this method for testing, rely on web assertions to assess readiness instead.
    - `'commit'` - consider operation to be finished when network response is received and the document started
      loading.

Returns
-------
Union[Response, None]

### Page.reload(self, *, timeout: Union[float, datetime.timedelta, NoneType] = None, wait_until: Optional[Literal['commit', 'domcontentloaded', 'load', 'networkidle']] = None) -> Optional[ForwardRef('Response')]

Page.reload

This method reloads the current page, in the same way as if the user had triggered a browser refresh. Returns the
main resource response. In case of multiple redirects, the navigation will resolve with the response of the last
redirect.

Parameters
----------
timeout : Union[float, None]
    Maximum operation time in milliseconds, defaults to 30 seconds, pass `0` to disable timeout. The default value can
    be changed by using the `browser_context.set_default_navigation_timeout()`,
    `browser_context.set_default_timeout()`, `page.set_default_navigation_timeout()` or `page.set_default_timeout()`
    methods.
wait_until : Union["commit", "domcontentloaded", "load", "networkidle", None]
    When to consider operation succeeded, defaults to `load`. Events can be either:
    - `'domcontentloaded'` - consider operation to be finished when the `DOMContentLoaded` event is fired.
    - `'load'` - consider operation to be finished when the `load` event is fired.
    - `'networkidle'` - **DISCOURAGED** consider operation to be finished when there are no network connections for
      at least `500` ms. Don't use this method for testing, rely on web assertions to assess readiness instead.
    - `'commit'` - consider operation to be finished when network response is received and the document started
      loading.

Returns
-------
Union[Response, None]

### Page.route(self, url: Union[str, Pattern[str], Callable[[str], bool]], handler: Union[Callable[[ForwardRef('Route')], Any], Callable[[ForwardRef('Route'), ForwardRef('Request')], Any]], *, times: Optional[int] = None) -> 'SyncContextManager'

Page.route

Routing provides the capability to modify network requests that are made by a page.

Once routing is enabled, every request matching the url pattern will stall unless it's continued, fulfilled or
aborted.

**NOTE** The handler will only be called for the first url if the response is a redirect.

**NOTE** `page.route()` will not intercept requests intercepted by Service Worker. See
[this](https://github.com/microsoft/playwright/issues/1090) issue. We recommend disabling Service Workers when
using request interception by setting `service_workers` to `'block'`.

**NOTE** `page.route()` will not intercept the first request of a popup page. Use `browser_context.route()`
instead.

**Usage**

An example of a naive handler that aborts all image requests:

```py
page = browser.new_page()
page.route("**/*.{png,jpg,jpeg}", lambda route: route.abort())
page.goto("https://example.com")
browser.close()
```

or the same snippet using a regex pattern instead:

```py
page = browser.new_page()
page.route(re.compile(r"(\.png$)|(\.jpg$)"), lambda route: route.abort())
page.goto("https://example.com")
browser.close()
```

It is possible to examine the request to decide the route action. For example, mocking all requests that contain
some post data, and leaving all other requests as is:

```py
def handle_route(route: Route):
  if ("my-string" in route.request.post_data):
    route.fulfill(body="mocked-data")
  else:
    route.continue_()
page.route("/api/**", handle_route)
```

If a request matches multiple registered routes, the most recently registered route takes precedence.

Page routes take precedence over browser context routes (set up with `browser_context.route()`) when request
matches both handlers.

To remove a route with its handler you can use `page.unroute()`.

**NOTE** Enabling routing disables http cache.

Parameters
----------
url : Union[Callable[[str], bool], Pattern[str], str]
    A glob pattern, regex pattern, or predicate that receives a [URL] to match during routing. If `base_url` is set in
    the context options and the provided URL is a string that does not start with `*`, it is resolved using the
    [`new URL()`](https://developer.mozilla.org/en-US/docs/Web/API/URL/URL) constructor.
handler : Union[Callable[[Route, Request], Any], Callable[[Route], Any]]
    handler function to route the request.
times : Union[int, None]
    How often a route should be used. By default it will be used every time.

Returns
-------
SyncContextManager

### Page.evaluate(self, expression: str, arg: Optional[Any] = None) -> Any

Page.evaluate

Returns the value of the `expression` invocation.

If the function passed to the `page.evaluate()` returns a [Promise], then `page.evaluate()` would wait for the
promise to resolve and return its value.

If the function passed to the `page.evaluate()` returns a non-[Serializable] value, then `page.evaluate()` resolves
to `undefined`. Playwright also supports transferring some additional values that are not serializable by `JSON`:
`-0`, `NaN`, `Infinity`, `-Infinity`.

**Usage**

Passing argument to `expression`:

```py
result = page.evaluate("([x, y]) => Promise.resolve(x * y)", [7, 8])
print(result) # prints "56"
```

A string can also be passed in instead of a function:

```py
print(page.evaluate("1 + 2")) # prints "3"
x = 10
print(page.evaluate(f"1 + {x}")) # prints "11"
```

`ElementHandle` instances can be passed as an argument to the `page.evaluate()`:

```py
body_handle = page.evaluate_handle("document.body")
html = page.evaluate("([body, suffix]) => body.innerHTML + suffix", [body_handle, "hello"])
body_handle.dispose()
```

Parameters
----------
expression : str
    JavaScript expression to be evaluated in the browser context. If the expression evaluates to a function, the
    function is automatically invoked.
arg : Union[Any, None]
    Optional argument to pass to `expression`.

Returns
-------
Any

### Page.title(self) -> str

Page.title

Returns the page's title.

Returns
-------
str

### Page.locator(self, selector: str, *, has: Optional[ForwardRef('Locator')] = None, has_not: Optional[ForwardRef('Locator')] = None, has_not_text: Union[str, Pattern[str], NoneType] = None, has_text: Union[str, Pattern[str], NoneType] = None) -> 'Locator'

Page.locator

The method returns an element locator that can be used to perform actions on this page / frame. Locator is resolved
to the element immediately before performing an action, so a series of actions on the same locator can in fact be
performed on different DOM elements. That would happen if the DOM structure between those actions has changed.

[Learn more about locators](https://playwright.dev/python/docs/locators).

Parameters
----------
selector : str
    A selector to use when resolving DOM element.
has : Union[Locator, None]
    Narrows down the results of the method to those which contain elements matching this relative locator. For example,
    `article` that has `text=Playwright` matches `<article><div>Playwright</div></article>`.

    Inner locator **must be relative** to the outer locator and is queried starting with the outer locator match, not
    the document root. For example, you can find `content` that has `div` in
    `<article><content><div>Playwright</div></content></article>`. However, looking for `content` that has `article
    div` will fail, because the inner locator must be relative and should not use any elements outside the `content`.

    Note that outer and inner locators must belong to the same frame. Inner locator must not contain `FrameLocator`s.
has_not : Union[Locator, None]
    Matches elements that do not contain an element that matches an inner locator. Inner locator is queried against the
    outer one. For example, `article` that does not have `div` matches `<article><span>Playwright</span></article>`.

    Note that outer and inner locators must belong to the same frame. Inner locator must not contain `FrameLocator`s.
has_not_text : Union[Pattern[str], str, None]
    Matches elements that do not contain specified text somewhere inside, possibly in a child or a descendant element.
    When passed a [string], matching is case-insensitive and searches for a substring.
has_text : Union[Pattern[str], str, None]
    Matches elements containing specified text somewhere inside, possibly in a child or a descendant element. When
    passed a [string], matching is case-insensitive and searches for a substring. For example, `"Playwright"` matches
    `<article><div>Playwright</div></article>`.

Returns
-------
Locator

### Page.get_by_role(self, role: Literal['alert', 'alertdialog', 'application', 'article', 'banner', 'blockquote', 'button', 'caption', 'cell', 'checkbox', 'code', 'columnheader', 'combobox', 'complementary', 'contentinfo', 'definition', 'deletion', 'dialog', 'directory', 'document', 'emphasis', 'feed', 'figure', 'form', 'generic', 'grid', 'gridcell', 'group', 'heading', 'img', 'insertion', 'link', 'list', 'listbox', 'listitem', 'log', 'main', 'marquee', 'math', 'menu', 'menubar', 'menuitem', 'menuitemcheckbox', 'menuitemradio', 'meter', 'navigation', 'none', 'note', 'option', 'paragraph', 'presentation', 'progressbar', 'radio', 'radiogroup', 'region', 'row', 'rowgroup', 'rowheader', 'scrollbar', 'search', 'searchbox', 'separator', 'slider', 'spinbutton', 'status', 'strong', 'subscript', 'superscript', 'switch', 'tab', 'table', 'tablist', 'tabpanel', 'term', 'textbox', 'time', 'timer', 'toolbar', 'tooltip', 'tree', 'treegrid', 'treeitem'], *, checked: Optional[bool] = None, description: Union[str, Pattern[str], NoneType] = None, disabled: Optional[bool] = None, exact: Optional[bool] = None, expanded: Optional[bool] = None, include_hidden: Optional[bool] = None, level: Optional[int] = None, name: Union[str, Pattern[str], NoneType] = None, pressed: Optional[bool] = None, selected: Optional[bool] = None) -> 'Locator'

Page.get_by_role

Allows locating elements by their [ARIA role](https://www.w3.org/TR/wai-aria-1.2/#roles),
[ARIA attributes](https://www.w3.org/TR/wai-aria-1.2/#aria-attributes) and
[accessible name](https://w3c.github.io/accname/#dfn-accessible-name).

**Usage**

Consider the following DOM structure.

```html
<h3>Sign up</h3>
<label>
  <input type="checkbox" /> Subscribe
</label>
<br/>
<button>Submit</button>
```

You can locate each element by its implicit role:

```py
expect(page.get_by_role("heading", name="Sign up")).to_be_visible()

page.get_by_role("checkbox", name="Subscribe").check()

page.get_by_role("button", name=re.compile("submit", re.IGNORECASE)).click()
```

**Details**

Role selector **does not replace** accessibility audits and conformance tests, but rather gives early feedback
about the ARIA guidelines.

Many html elements have an implicitly [defined role](https://w3c.github.io/html-aam/#html-element-role-mappings)
that is recognized by the role selector. You can find all the
[supported roles here](https://www.w3.org/TR/wai-aria-1.2/#role_definitions). ARIA guidelines **do not recommend**
duplicating implicit roles and attributes by setting `role` and/or `aria-*` attributes to default values.

Parameters
----------
role : Union["alert", "alertdialog", "application", "article", "banner", "blockquote", "button", "caption", "cell", "checkbox", "code", "columnheader", "combobox", "complementary", "contentinfo", "definition", "deletion", "dialog", "directory", "document", "emphasis", "feed", "figure", "form", "generic", "grid", "gridcell", "group", "heading", "img", "insertion", "link", "list", "listbox", "listitem", "log", "main", "marquee", "math", "menu", "menubar", "menuitem", "menuitemcheckbox", "menuitemradio", "meter", "navigation", "none", "note", "option", "paragraph", "presentation", "progressbar", "radio", "radiogroup", "region", "row", "rowgroup", "rowheader", "scrollbar", "search", "searchbox", "separator", "slider", "spinbutton", "status", "strong", "subscript", "superscript", "switch", "tab", "table", "tablist", "tabpanel", "term", "textbox", "time", "timer", "toolbar", "tooltip", "tree", "treegrid", "treeitem"]
    Required aria role.
checked : Union[bool, None]
    An attribute that is usually set by `aria-checked` or native `<input type=checkbox>` controls.

    Learn more about [`aria-checked`](https://www.w3.org/TR/wai-aria-1.2/#aria-checked).
description : Union[Pattern[str], str, None]
    Option to match the [accessible description](https://w3c.github.io/accname/#dfn-accessible-description). By
    default, matching is case-insensitive and searches for a substring, use `exact` to control this behavior.

    Learn more about [accessible description](https://w3c.github.io/accname/#dfn-accessible-description).
disabled : Union[bool, None]
    An attribute that is usually set by `aria-disabled` or `disabled`.

    **NOTE** Unlike most other attributes, `disabled` is inherited through the DOM hierarchy. Learn more about
    [`aria-disabled`](https://www.w3.org/TR/wai-aria-1.2/#aria-disabled).

exact : Union[bool, None]
    Whether `name` and `description` are matched exactly: case-sensitive and whole-string. Defaults to false. Ignored
    when the value is a regular expression. Note that exact match still trims whitespace.
expanded : Union[bool, None]
    An attribute that is usually set by `aria-expanded`.

    Learn more about [`aria-expanded`](https://www.w3.org/TR/wai-aria-1.2/#aria-expanded).
include_hidden : Union[bool, None]
    Option that controls whether hidden elements are matched. By default, only non-hidden elements, as
    [defined by ARIA](https://www.w3.org/TR/wai-aria-1.2/#tree_exclusion), are matched by role selector.

    Learn more about [`aria-hidden`](https://www.w3.org/TR/wai-aria-1.2/#aria-hidden).
level : Union[int, None]
    A number attribute that is usually present for roles `heading`, `listitem`, `row`, `treeitem`, with default values
    for `<h1>-<h6>` elements.

    Learn more about [`aria-level`](https://www.w3.org/TR/wai-aria-1.2/#aria-level).
name : Union[Pattern[str], str, None]
    Option to match the [accessible name](https://w3c.github.io/accname/#dfn-accessible-name). By default, matching is
    case-insensitive and searches for a substring, use `exact` to control this behavior.

    Learn more about [accessible name](https://w3c.github.io/accname/#dfn-accessible-name).
pressed : Union[bool, None]
    An attribute that is usually set by `aria-pressed`.

    Learn more about [`aria-pressed`](https://www.w3.org/TR/wai-aria-1.2/#aria-pressed).
selected : Union[bool, None]
    An attribute that is usually set by `aria-selected`.

    Learn more about [`aria-selected`](https://www.w3.org/TR/wai-aria-1.2/#aria-selected).

Returns
-------
Locator

### Page.get_by_text(self, text: Union[str, Pattern[str]], *, exact: Optional[bool] = None) -> 'Locator'

Page.get_by_text

Allows locating elements that contain given text.

See also `locator.filter()` that allows to match by another criteria, like an accessible role, and then filter by
the text content.

**Usage**

Consider the following DOM structure:

```html
<div>Hello <span>world</span></div>
<div>Hello</div>
```

You can locate by text substring, exact string, or a regular expression:

```py
# Matches <span>
page.get_by_text("world")

# Matches first <div>
page.get_by_text("Hello world")

# Matches second <div>
page.get_by_text("Hello", exact=True)

# Matches both <div>s
page.get_by_text(re.compile("Hello"))

# Matches second <div>
page.get_by_text(re.compile("^hello$", re.IGNORECASE))
```

**Details**

Matching by text always normalizes whitespace, even with exact match. For example, it turns multiple spaces into
one, turns line breaks into spaces and ignores leading and trailing whitespace.

Input elements of the type `button` and `submit` are matched by their `value` instead of the text content. For
example, locating by text `"Log in"` matches `<input type=button value="Log in">`.

Parameters
----------
text : Union[Pattern[str], str]
    Text to locate the element for.
exact : Union[bool, None]
    Whether to find an exact match: case-sensitive and whole-string. Default to false. Ignored when locating by a
    regular expression. Note that exact match still trims whitespace.

Returns
-------
Locator

### Page.wait_for_timeout(self, timeout: Union[float, datetime.timedelta]) -> None

Page.wait_for_timeout

Waits for the given `timeout` in milliseconds.

Note that `page.waitForTimeout()` should only be used for debugging. Tests using the timer in production are going
to be flaky. Use signals such as network events, selectors becoming visible and others instead.

**Usage**

```py
# wait for 1 second
page.wait_for_timeout(1000)
```

Parameters
----------
timeout : float
    A timeout to wait for

### Page.on(self, event: str, f: Callable[..., NoneType]) -> None

Registers the function ``f`` to the event name ``event``.

## BrowserContext

### BrowserContext.new_page(self, *, background: Optional[bool] = None) -> 'Page'

BrowserContext.new_page

Creates a new page in the browser context.

Parameters
----------
background : Union[bool, None]
    Whether to open the page in the background, without selecting it and bringing it to front. Defaults to `false`.

Returns
-------
Page

### BrowserContext.route(self, url: Union[str, Pattern[str], Callable[[str], bool]], handler: Union[Callable[[ForwardRef('Route')], Any], Callable[[ForwardRef('Route'), ForwardRef('Request')], Any]], *, times: Optional[int] = None) -> 'SyncContextManager'

BrowserContext.route

Routing provides the capability to modify network requests that are made by any page in the browser context. Once
route is enabled, every request matching the url pattern will stall unless it's continued, fulfilled or aborted.

**NOTE** `browser_context.route()` will not intercept requests intercepted by Service Worker. See
[this](https://github.com/microsoft/playwright/issues/1090) issue. We recommend disabling Service Workers when
using request interception by setting `service_workers` to `'block'`.

**Usage**

An example of a naive handler that aborts all image requests:

```py
context = browser.new_context()
page = context.new_page()
context.route("**/*.{png,jpg,jpeg}", lambda route: route.abort())
page.goto("https://example.com")
browser.close()
```

or the same snippet using a regex pattern instead:

```py
context = browser.new_context()
page = context.new_page()
context.route(re.compile(r"(\.png$)|(\.jpg$)"), lambda route: route.abort())
page.goto("https://example.com")
browser.close()
```

It is possible to examine the request to decide the route action. For example, mocking all requests that contain
some post data, and leaving all other requests as is:

```py
def handle_route(route: Route):
  if ("my-string" in route.request.post_data):
    route.fulfill(body="mocked-data")
  else:
    route.continue_()
context.route("/api/**", handle_route)
```

Page routes (set up with `page.route()`) take precedence over browser context routes when request matches both
handlers.

To remove a route with its handler you can use `browser_context.unroute()`.

**NOTE** Enabling routing disables http cache.

Parameters
----------
url : Union[Callable[[str], bool], Pattern[str], str]
    A glob pattern, regex pattern, or predicate that receives a [URL] to match during routing. If `base_url` is set in
    the context options and the provided URL is a string that does not start with `*`, it is resolved using the
    [`new URL()`](https://developer.mozilla.org/en-US/docs/Web/API/URL/URL) constructor.
handler : Union[Callable[[Route, Request], Any], Callable[[Route], Any]]
    handler function to route the request.
times : Union[int, None]
    How often a route should be used. By default it will be used every time.

Returns
-------
SyncContextManager

## Route

### Route.fulfill(self, *, body: Union[str, bytes, NoneType] = None, content_type: Optional[str] = None, headers: Optional[Dict[str, str]] = None, json: Optional[Any] = None, path: Union[str, pathlib._local.Path, NoneType] = None, response: Optional[ForwardRef('APIResponse')] = None, status: Optional[int] = None) -> None

Route.fulfill

Fulfills route's request with given response.

**Usage**

An example of fulfilling all requests with 404 responses:

```py
page.route("**/*", lambda route: route.fulfill(
    status=404,
    content_type="text/plain",
    body="not found!"))
```

An example of serving static file:

```py
page.route("**/xhr_endpoint", lambda route: route.fulfill(path="mock_data.json"))
```

Parameters
----------
body : Union[bytes, str, None]
    Response body.
content_type : Union[str, None]
    If set, equals to setting `Content-Type` response header.
headers : Union[Dict[str, str], None]
    Response headers. Header values will be converted to a string.
json : Union[Any, None]
    JSON response. This method will set the content type to `application/json` if not set.
path : Union[pathlib.Path, str, None]
    File path to respond with. The content type will be inferred from file extension. If `path` is a relative path,
    then it is resolved relative to the current working directory.
response : Union[APIResponse, None]
    `APIResponse` to fulfill route's request with. Individual fields of the response (such as headers) can be
    overridden using fulfill options.
status : Union[int, None]
    Response status code, defaults to `200`.

### Route.abort(self, error_code: Optional[str] = None) -> None

Route.abort

Aborts the route's request.

Parameters
----------
error_code : Union[str, None]
    Optional error code. Defaults to `failed`, could be one of the following:
    - `'aborted'` - An operation was aborted (due to user action)
    - `'accessdenied'` - Permission to access a resource, other than the network, was denied
    - `'addressunreachable'` - The IP address is unreachable. This usually means that there is no route to the
      specified host or network.
    - `'blockedbyclient'` - The client chose to block the request.
    - `'blockedbyresponse'` - The request failed because the response was delivered along with requirements which are
      not met ('X-Frame-Options' and 'Content-Security-Policy' ancestor checks, for instance).
    - `'connectionaborted'` - A connection timed out as a result of not receiving an ACK for data sent.
    - `'connectionclosed'` - A connection was closed (corresponding to a TCP FIN).
    - `'connectionfailed'` - A connection attempt failed.
    - `'connectionrefused'` - A connection attempt was refused.
    - `'connectionreset'` - A connection was reset (corresponding to a TCP RST).
    - `'internetdisconnected'` - The Internet connection has been lost.
    - `'namenotresolved'` - The host name could not be resolved.
    - `'timedout'` - An operation timed out.
    - `'failed'` - A generic failure occurred.

### Route.continue_(self, *, headers: Optional[Dict[str, str]] = None, method: Optional[str] = None, post_data: Union[str, bytes, Any, NoneType] = None, url: Optional[str] = None) -> None

Route.continue_

Sends route's request to the network with optional overrides.

**Usage**

```py
def handle(route, request):
    # override headers
    headers = {
        **request.headers,
        "foo": "foo-value", # set "foo" header
        "bar": None # remove "bar" header
    }
    route.continue_(headers=headers)

page.route("**/*", handle)
```

**Details**

The `headers` option applies to both the routed request and any redirects it initiates. However, `url`, `method`,
and `post_data` only apply to the original request and are not carried over to redirected requests.

`route.continue_()` will immediately send the request to the network, other matching handlers won't be invoked. Use
`route.fallback()` If you want next matching handler in the chain to be invoked.

**NOTE** Some request headers are **forbidden** and cannot be overridden (for example, `Cookie`, `Host`,
`Content-Length` and others, see
[this MDN page](https://developer.mozilla.org/en-US/docs/Glossary/Forbidden_request_header) for full list). If an
override is provided for a forbidden header, it will be ignored and the original request header will be used.

To set custom cookies, use `browser_context.add_cookies()`.

Parameters
----------
headers : Union[Dict[str, str], None]
    If set changes the request HTTP headers. Header values will be converted to a string.
method : Union[str, None]
    If set changes the request method (e.g. GET or POST).
post_data : Union[Any, bytes, str, None]
    If set changes the post data of request.
url : Union[str, None]
    If set changes the request URL. New URL must have same protocol as original one.

## Locator

### Locator.click(self, *, button: Optional[Literal['left', 'middle', 'right']] = None, click_count: Optional[int] = None, delay: Optional[float] = None, force: Optional[bool] = None, modifiers: Optional[Sequence[Literal['Alt', 'Control', 'ControlOrMeta', 'Meta', 'Shift']]] = None, no_wait_after: Optional[bool] = None, position: Optional[playwright._impl._api_structures.Position] = None, scroll: Optional[Literal['auto', 'none']] = None, steps: Optional[int] = None, timeout: Union[float, datetime.timedelta, NoneType] = None, trial: Optional[bool] = None) -> None

Locator.click

Click an element.

**Details**

This method clicks the element by performing the following steps:
1. Wait for [actionability](https://playwright.dev/python/docs/actionability) checks on the element, unless `force` option is set.
1. Scroll the element into view if needed.
1. Use `page.mouse` to click in the center of the element, or the specified `position`.
1. Wait for initiated navigations to either succeed or fail, unless `no_wait_after` option is set.

If the element is detached from the DOM at any moment during the action, this method throws.

When all steps combined have not finished during the specified `timeout`, this method throws a `TimeoutError`.
Passing zero timeout disables this.

**Usage**

Click a button:

```py
page.get_by_role("button").click()
```

Shift-right-click at a specific position on a canvas:

```py
page.locator("canvas").click(
    button="right", modifiers=["Shift"], position={"x": 23, "y": 32}
)
```

Parameters
----------
button : Union["left", "middle", "right", None]
    Defaults to `left`.
click_count : Union[int, None]
    defaults to 1. See [UIEvent.detail].
delay : Union[float, None]
    Time to wait between `mousedown` and `mouseup` in milliseconds. Defaults to 0.
force : Union[bool, None]
    Whether to bypass the [actionability](../actionability.md) checks. Defaults to `false`.
modifiers : Union[Sequence[Union["Alt", "Control", "ControlOrMeta", "Meta", "Shift"]], None]
    Modifier keys to press. Ensures that only these modifiers are pressed during the operation, and then restores
    current modifiers back. If not specified, currently pressed modifiers are used. "ControlOrMeta" resolves to
    "Control" on Windows and Linux and to "Meta" on macOS.
no_wait_after : Union[bool, None]
    Actions that initiate navigations are waiting for these navigations to happen and for pages to start loading. You
    can opt out of waiting via setting this flag. You would only need this option in the exceptional cases such as
    navigating to inaccessible pages. Defaults to `false`.
    Deprecated: This option will default to `true` in the future.
position : Union[{x: float, y: float}, None]
    A point to use relative to the top-left corner of element padding box. If not specified, uses some visible point of
    the element.
scroll : Union["auto", "none", None]
    Controls whether Playwright scrolls the element into view before performing the action. Defaults to `"auto"`, which
    scrolls the element into view when necessary, including scrolling nested scrollable containers. When set to
    `"none"`, Playwright does not scroll the element and the action fails if the element is not already in the
    viewport. This is useful to assert that an element is reachable by the user without additional scrolling.
steps : Union[int, None]
    Defaults to 1. Sends `n` interpolated `mousemove` events to represent travel between Playwright's current cursor
    position and the provided destination. When set to 1, emits a single `mousemove` event at the destination location.
timeout : Union[float, None]
    Maximum time in milliseconds. Defaults to `30000` (30 seconds). Pass `0` to disable timeout. The default value can
    be changed by using the `browser_context.set_default_timeout()` or `page.set_default_timeout()` methods.
trial : Union[bool, None]
    When set, this method only performs the [actionability](../actionability.md) checks and skips the action. Defaults
    to `false`. Useful to wait until the element is ready for the action without performing it. Note that keyboard
    `modifiers` will be pressed regardless of `trial` to allow testing elements which are only visible when those keys
    are pressed.

### Locator.is_visible(self, *, timeout: Union[float, datetime.timedelta, NoneType] = None) -> bool

Locator.is_visible

Returns whether the element is [visible](https://playwright.dev/python/docs/actionability#visible).

**NOTE** If you need to assert that element is visible, prefer `locator_assertions.to_be_visible()` to avoid
flakiness. See [assertions guide](https://playwright.dev/python/docs/test-assertions) for more details.

**Usage**

```py
visible = page.get_by_role("button").is_visible()
```

Parameters
----------
timeout : Union[float, None]
    Deprecated: This option is ignored. `locator.is_visible()` does not wait for the element to become visible and returns immediately.

Returns
-------
bool

### Locator.count(self) -> int

Locator.count

Returns the number of elements matching the locator.

**NOTE** If you need to assert the number of elements on the page, prefer `locator_assertions.to_have_count()` to
avoid flakiness. See [assertions guide](https://playwright.dev/python/docs/test-assertions) for more details.

**Usage**

```py
count = page.get_by_role("listitem").count()
```

Returns
-------
int

### Locator.inner_text(self, *, timeout: Union[float, datetime.timedelta, NoneType] = None) -> str

Locator.inner_text

Returns the [`element.innerText`](https://developer.mozilla.org/en-US/docs/Web/API/HTMLElement/innerText).

**NOTE** If you need to assert text on the page, prefer `locator_assertions.to_have_text()` with `use_inner_text`
option to avoid flakiness. See [assertions guide](https://playwright.dev/python/docs/test-assertions) for more details.

Parameters
----------
timeout : Union[float, None]
    Maximum time in milliseconds. Defaults to `30000` (30 seconds). Pass `0` to disable timeout. The default value can
    be changed by using the `browser_context.set_default_timeout()` or `page.set_default_timeout()` methods.

Returns
-------
str

### Locator.get_attribute(self, name: str, *, timeout: Union[float, datetime.timedelta, NoneType] = None) -> Optional[str]

Locator.get_attribute

Returns the matching element's attribute value.

**NOTE** If you need to assert an element's attribute, prefer `locator_assertions.to_have_attribute()` to avoid
flakiness. See [assertions guide](https://playwright.dev/python/docs/test-assertions) for more details.

Parameters
----------
name : str
    Attribute name to get the value for.
timeout : Union[float, None]
    Maximum time in milliseconds. Defaults to `30000` (30 seconds). Pass `0` to disable timeout. The default value can
    be changed by using the `browser_context.set_default_timeout()` or `page.set_default_timeout()` methods.

Returns
-------
Union[str, None]

### Locator.evaluate(self, expression: str, arg: Optional[Any] = None, *, timeout: Union[float, datetime.timedelta, NoneType] = None) -> Any

Locator.evaluate

Execute JavaScript code in the page, taking the matching element as an argument.

**Details**

Returns the return value of `expression`, called with the matching element as a first argument, and `arg` as a
second argument.

If `expression` returns a [Promise], this method will wait for the promise to resolve and return its value.

If `expression` throws or rejects, this method throws.

**Usage**

Passing argument to `expression`:

```py
result = page.get_by_test_id("myId").evaluate("(element, [x, y]) => element.textContent + ' ' + x * y", [7, 8])
print(result) # prints "myId text 56"
```

Parameters
----------
expression : str
    JavaScript expression to be evaluated in the browser context. If the expression evaluates to a function, the
    function is automatically invoked.
arg : Union[Any, None]
    Optional argument to pass to `expression`.
timeout : Union[float, None]
    Maximum time in milliseconds to wait for the locator before evaluating. Note that after locator is resolved,
    evaluation itself is not limited by the timeout. Defaults to `30000` (30 seconds). Pass `0` to disable timeout.

Returns
-------
Any

## expect

### expect(actual: Union[playwright.sync_api._generated.Page, playwright.sync_api._generated.Locator, playwright.sync_api._generated.APIResponse], message: Optional[str] = None) -> Union[playwright.sync_api._generated.PageAssertions, playwright.sync_api._generated.LocatorAssertions, playwright.sync_api._generated.APIResponseAssertions]

### PageAssertions.to_have_title(self, title_or_reg_exp: Union[str, Pattern[str]], *, timeout: Union[float, datetime.timedelta, NoneType] = None) -> None

PageAssertions.to_have_title

Ensures the page has the given title.

**Usage**

```py
import re
from playwright.sync_api import expect

# ...
expect(page).to_have_title(re.compile(r".*checkout"))
```

Parameters
----------
title_or_reg_exp : Union[Pattern[str], str]
    Expected title or RegExp.
timeout : Union[float, None]
    Time to retry the assertion for in milliseconds. Defaults to `5000`.

### LocatorAssertions.to_be_visible(self, *, timeout: Union[float, datetime.timedelta, NoneType] = None, visible: Optional[bool] = None) -> None

LocatorAssertions.to_be_visible

Ensures that `Locator` points to an attached and [visible](https://playwright.dev/python/docs/actionability#visible) DOM node.

To check that at least one element from the list is visible, use `locator.first`.

**Usage**

```py
# A specific element is visible.
expect(page.get_by_text("Welcome")).to_be_visible()

# At least one item in the list is visible.
expect(page.get_by_test_id("todo-item").first).to_be_visible()

# At least one of the two elements is visible, possibly both.
expect(
    page.get_by_role("button", name="Sign in")
    .or_(page.get_by_role("button", name="Sign up"))
    .first
).to_be_visible()
```

Parameters
----------
timeout : Union[float, None]
    Time to retry the assertion for in milliseconds. Defaults to `5000`.
visible : Union[bool, None]

### LocatorAssertions.to_be_hidden(self, *, timeout: Union[float, datetime.timedelta, NoneType] = None) -> None

LocatorAssertions.to_be_hidden

Ensures that `Locator` either does not resolve to any DOM node, or resolves to a
[non-visible](https://playwright.dev/python/docs/actionability#visible) one.

**Usage**

```py
from playwright.sync_api import expect

locator = page.locator('.my-element')
expect(locator).to_be_hidden()
```

Parameters
----------
timeout : Union[float, None]
    Time to retry the assertion for in milliseconds. Defaults to `5000`.

### LocatorAssertions.not_to_be_visible(self, *, timeout: Union[float, datetime.timedelta, NoneType] = None, visible: Optional[bool] = None) -> None

LocatorAssertions.not_to_be_visible

The opposite of `locator_assertions.to_be_visible()`.

Parameters
----------
timeout : Union[float, None]
    Time to retry the assertion for in milliseconds. Defaults to `5000`.
visible : Union[bool, None]

### LocatorAssertions.to_have_text(self, expected: Union[str, Pattern[str], Sequence[str], Sequence[Pattern[str]], Sequence[Union[Pattern[str], str]]], *, ignore_case: Optional[bool] = None, timeout: Union[float, datetime.timedelta, NoneType] = None, use_inner_text: Optional[bool] = None) -> None

LocatorAssertions.to_have_text

Ensures the `Locator` points to an element with the given text. All nested elements will be considered when
computing the text content of the element. You can use regular expressions for the value as well.

**Details**

When `expected` parameter is a string, Playwright will normalize whitespaces and line breaks both in the actual
text and in the expected string before matching. When regular expression is used, the actual text is matched as is.

**Usage**

```py
import re
from playwright.sync_api import expect

locator = page.locator(".title")
expect(locator).to_have_text(re.compile(r"Welcome, Test User"))
expect(locator).to_have_text(re.compile(r"Welcome, .*"))
```

If you pass an array as an expected value, the expectations are:
1. Locator resolves to a list of elements.
1. The number of elements equals the number of expected values in the array.
1. Elements from the list have text matching expected array values, one by one, in order.

For example, consider the following list:

```html
<ul>
  <li>Text 1</li>
  <li>Text 2</li>
  <li>Text 3</li>
</ul>
```

Let's see how we can use the assertion:

```py
from playwright.sync_api import expect

# ✓ Has the right items in the right order
expect(page.locator("ul > li")).to_have_text(["Text 1", "Text 2", "Text 3"])

# ✖ Wrong order
expect(page.locator("ul > li")).to_have_text(["Text 3", "Text 2", "Text 1"])

# ✖ Last item does not match
expect(page.locator("ul > li")).to_have_text(["Text 1", "Text 2", "Text"])

# ✖ Locator points to the outer list element, not to the list items
expect(page.locator("ul")).to_have_text(["Text 1", "Text 2", "Text 3"])
```

Parameters
----------
expected : Union[Pattern[str], Sequence[Pattern[str]], Sequence[Union[Pattern[str], str]], Sequence[str], str]
    Expected string or RegExp or a list of those.
ignore_case : Union[bool, None]
    Whether to perform case-insensitive match. `ignore_case` option takes precedence over the corresponding regular
    expression flag if specified.
timeout : Union[float, None]
    Time to retry the assertion for in milliseconds. Defaults to `5000`.
use_inner_text : Union[bool, None]
    Whether to use `element.innerText` instead of `element.textContent` when retrieving DOM node text.

### LocatorAssertions.to_contain_text(self, expected: Union[str, Pattern[str], Sequence[str], Sequence[Pattern[str]], Sequence[Union[Pattern[str], str]]], *, ignore_case: Optional[bool] = None, timeout: Union[float, datetime.timedelta, NoneType] = None, use_inner_text: Optional[bool] = None) -> None

LocatorAssertions.to_contain_text

Ensures the `Locator` points to an element that contains the given text. All nested elements will be considered
when computing the text content of the element. You can use regular expressions for the value as well.

**Details**

When `expected` parameter is a string, Playwright will normalize whitespaces and line breaks both in the actual
text and in the expected string before matching. When regular expression is used, the actual text is matched as is.

**Usage**

```py
import re
from playwright.sync_api import expect

locator = page.locator('.title')
expect(locator).to_contain_text("substring")
expect(locator).to_contain_text(re.compile(r"\d messages"))
```

If you pass an array as an expected value, the expectations are:
1. Locator resolves to a list of elements.
1. Elements from a **subset** of this list contain text from the expected array, respectively.
1. The matching subset of elements has the same order as the expected array.
1. Each text value from the expected array is matched by some element from the list.

For example, consider the following list:

```html
<ul>
  <li>Item Text 1</li>
  <li>Item Text 2</li>
  <li>Item Text 3</li>
</ul>
```

Let's see how we can use the assertion:

```py
from playwright.sync_api import expect

# ✓ Contains the right items in the right order
expect(page.locator("ul > li")).to_contain_text(["Text 1", "Text 3"])

# ✖ Wrong order
expect(page.locator("ul > li")).to_contain_text(["Text 3", "Text 2"])

# ✖ No item contains this text
expect(page.locator("ul > li")).to_contain_text(["Some 33"])

# ✖ Locator points to the outer list element, not to the list items
expect(page.locator("ul")).to_contain_text(["Text 3"])
```

Parameters
----------
expected : Union[Pattern[str], Sequence[Pattern[str]], Sequence[Union[Pattern[str], str]], Sequence[str], str]
    Expected substring or RegExp or a list of those.
ignore_case : Union[bool, None]
    Whether to perform case-insensitive match. `ignore_case` option takes precedence over the corresponding regular
    expression flag if specified.
timeout : Union[float, None]
    Time to retry the assertion for in milliseconds. Defaults to `5000`.
use_inner_text : Union[bool, None]
    Whether to use `element.innerText` instead of `element.textContent` when retrieving DOM node text.

### LocatorAssertions.to_have_count(self, count: int, *, timeout: Union[float, datetime.timedelta, NoneType] = None) -> None

LocatorAssertions.to_have_count

Ensures the `Locator` resolves to an exact number of DOM nodes.

**Usage**

```py
from playwright.sync_api import expect

locator = page.locator("list > .component")
expect(locator).to_have_count(3)
```

Parameters
----------
count : int
    Expected count.
timeout : Union[float, None]
    Time to retry the assertion for in milliseconds. Defaults to `5000`.

### LocatorAssertions.to_have_attribute(self, name: str, value: Union[str, Pattern[str], NoneType] = None, *, ignore_case: Optional[bool] = None, timeout: Union[float, datetime.timedelta, NoneType] = None) -> None

LocatorAssertions.to_have_attribute

Ensures the `Locator` points to an element with given attribute.

**Usage**

```py
from playwright.sync_api import expect

locator = page.locator("input")
expect(locator).to_have_attribute("type", "text")
expect(locator).to_have_attribute("disabled")
expect(locator).not_to_have_attribute("readonly")
```

Parameters
----------
name : str
    Attribute name.
value : Union[Pattern[str], str, None]
    Expected attribute value. If not specified, the assertion verifies that the attribute is present.
ignore_case : Union[bool, None]
    Whether to perform case-insensitive match. `ignore_case` option takes precedence over the corresponding regular
    expression flag if specified.
timeout : Union[float, None]
    Time to retry the assertion for in milliseconds. Defaults to `5000`.

### LocatorAssertions.to_have_class(self, expected: Union[str, Pattern[str], Sequence[str], Sequence[Pattern[str]], Sequence[Union[Pattern[str], str]]], *, timeout: Union[float, datetime.timedelta, NoneType] = None) -> None

LocatorAssertions.to_have_class

Ensures the `Locator` points to an element with given CSS classes. When a string is provided, it must fully match
the element's `class` attribute. To match individual classes use `locator_assertions.to_contain_class()`.

**Usage**

```html
<div class='middle selected row' id='component'></div>
```

```py
from playwright.sync_api import expect

locator = page.locator("#component")
expect(locator).to_have_class("middle selected row")
expect(locator).to_have_class(re.compile(r"(^|\\s)selected(\\s|$)"))
```

When an array is passed, the method asserts that the list of elements located matches the corresponding list of
expected class values. Each element's class attribute is matched against the corresponding string or regular
expression in the array:

```py
from playwright.sync_api import expect

locator = page.locator(".list > .component")
expect(locator).to_have_class(["component", "component selected", "component"])
```

Parameters
----------
expected : Union[Pattern[str], Sequence[Pattern[str]], Sequence[Union[Pattern[str], str]], Sequence[str], str]
    Expected class or RegExp or a list of those.
timeout : Union[float, None]
    Time to retry the assertion for in milliseconds. Defaults to `5000`.

