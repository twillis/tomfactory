# Run 248: accepted

*A change run, started 2026-12-17 11:50 UTC, took 5m 08s, an estimated $1.74 of agent time.*

## The request

Ask (from the operator, through the orchestrator): starting the workbench. Bring `features/starting-the-workbench.feature` to life: a `tomfactory-workbench` command, installed once, and a `--open` option that opens the page in the browser.

Read `requirements/rulings.md` ("How it is tested": never test the libraries it depends on) and `requirements/specification.md` (FR-1 is starting; number new requirements on from the last). The feature file is hand-built; write its glue under `tests/`.

Why: the factory will gain `tomfactory --web`, which runs `tomfactory-workbench serve --factory <its clone> --open` (a separate run on the factory). The operator installs the workbench once with `uv tool install --editable .`, as he installed `tomfactory`.

The shape:
- `[project.scripts] tomfactory-workbench = "workbench.cli:main"` in `pyproject.toml`; `python -m workbench` keeps working. "It gives the command" is checked by what `pyproject.toml` names, not by installing anything.
- `serve --open`: once the server is listening, the page's address with its token (the same one it prints) is handed to the standard library's `webbrowser.open`. Tests stand in for the opener and check the address it was given and that it was given nothing without `--open`; they never open a browser or test `webbrowser`.
- The address is still printed either way, so a terminal user can copy it.

The workbench's main is at the commit that adds this feature file.

## The approved plan (version 1)

### Plan: starting the workbench (run 248)

This is a change run. The tests come first: the glue for `features/starting-the-workbench.feature` is written under `tests/` and must fail before the build. No spec kit is used here (there is no `.specify/`). The feature file is hand-built and stays as it is.

#### Rulings applied

- **"How it is tested"** (operator, 2026-12-16, recorded in `requirements/rulings.md`): never test the libraries the workbench depends on. Applied in full:
  - "It gives the command" is checked by what `pyproject.toml` names. Nothing is installed.
  - The browser is checked through an opener the test passes in. `webbrowser` is never called or tested.
  - The server is stood in for, as `tests/test_starting.py` already does. No socket is opened.

#### What the build changes

##### 1. `pyproject.toml` (builder)

Add this, after `[dependency-groups]`:

```toml
[project.scripts]
tomfactory-workbench = "workbench.cli:main"
```

`workbench/__main__.py` does not change. It already calls `workbench.cli.main()`, so `python -m workbench` and the command run the same function. `uv.lock` should not change. If `uv sync` rewrites it anyway, the builder commits what it wrote.

##### 2. `workbench/cli.py` (builder)

- **Module docstring:** `The command line: tomfactory-workbench (or python -m workbench) serve --factory <clone> [--token T] [--home <folder>] [--open] (FR-1, FR-9, FR-23).`
- **Imports:** add `import webbrowser` and `from collections.abc import Callable`.
- **`Launch`:** add the field `opens_browser: bool`.
- **`prepare`:** add `serve.add_argument("--open", action="store_true", help="open the page in the browser once it is listening")`. Return `Launch(..., opens_browser=args.open)`. `prepare` still opens no socket and no browser.
- **`main`:** the opener is an explicit parameter, so the boundary with the browser is a named interface and not a module patch:

```python
def main(argv: list[str] | None = None, open_in_browser: Callable[[str], object] = webbrowser.open) -> None:
    launch = prepare(argv)
    server = make_server(launch.app, launch.address)  # bound and listening once this returns
    port = server.server_address[1]
    page = f"http://{HOST}:{port}/?token={launch.token}"
    print(f"The workbench is at {page}", flush=True)
    try:
        if launch.opens_browser:
            open_in_browser(page)
        server.serve_forever()
    finally:
        launch.app.stop()
```

The console script calls `main()` with no arguments, so the default opener is used. The opener's return value (whether a browser was found) is ignored, because the address is printed either way.

**Where it differs from what it carries over.** The printed line is exactly the same as today (FR-1); only a named intermediate, `page`, is added. The opener is handed that same string. The opener is called inside `try`, so if it fails the app is still stopped, as when `serve_forever` fails.

##### 3. `requirements/specification.md` (builder)

- **New section** at the end: `## Starting the workbench (features/starting-the-workbench.feature)`, with:
  - **FR-23. The command and opening the page.**
    - `pyproject.toml` names the command `tomfactory-workbench` as `workbench.cli:main`. It is installed once with `uv tool install --editable .`.
    - `tomfactory-workbench serve …` takes the same arguments as `python -m workbench serve …` (FR-1) and does the same.
    - With `--open`: once listening, and after printing FR-1's line, the workbench hands that same address, token included, to `webbrowser.open`, once.
    - Without `--open`: it opens nothing.
    - The address is printed either way.
- **FR-7:** add one bullet: `With --open, it asks webbrowser.open to open the page's address (FR-23).`
- **FR-1:** stays as written; FR-23 refers to it.

##### 4. `README.md` (builder)

In "Running it":
- Show `uv tool install --editable .` once.
- Then show `tomfactory-workbench serve --factory <path to a tomfactory clone> [--token T] [--home <folder>] [--open]`, and say `python -m workbench` still works.
- Add one sentence: `--open` also opens the page in the browser.
- Change "FR-1 to FR-22" to "FR-1 to FR-23".

#### Tests (test writer)

##### New file `tests/test_starting_the_workbench.py`

This is the glue: `scenarios("starting-the-workbench.feature")` with a `ctx` dict fixture, as in `tests/test_a_coordinator_that_ends.py`.

**Helper `start(ctx, tmp_path, monkeypatch, *extra)`:**
- Stands in for binding exactly as `tests/test_starting.py` does: `monkeypatch.setattr(cli, "make_server", fake)`.
- The fake appends `"listening"` to `ctx["events"]` and returns `SimpleNamespace(server_address=("127.0.0.1", 54321), serve_forever=lambda *a, **k: None)`.
- Calls `cli.main(["serve", "--factory", str(tmp_path / "factory"), "--token", "s3cret", "--home", str(tmp_path / "home"), *extra], open_in_browser=lambda page: ctx["events"].append(("opened", page)))`.
- `PAGE = "http://127.0.0.1:54321/?token=s3cret"`.

**Steps:**
- `When the workbench is installed`: read the project root's `pyproject.toml` with `tomllib.load` (open the file `"rb"`), into `ctx["scripts"] = data["project"]["scripts"]`.
- `Then it gives the command "tomfactory-workbench", which starts it as "python -m workbench" does`:
  - Assert `ctx["scripts"] == {"tomfactory-workbench": "workbench.cli:main"}`.
  - Then, to show `python -m workbench` calls that same function, `monkeypatch.setattr(cli, "main", recorder)` and run `runpy.run_module("workbench", run_name="__main__")`.
  - Assert the recorder was called once. runpy is only the harness here; what is checked is the workbench's own `__main__`.
- `When the workbench is started with "--open"`: `start(..., "--open")`.
- `When the workbench is started without "--open"`: `start(...)`.
- `Then the browser is asked to open the page's address, with its token, once the workbench is listening`: `ctx["events"] == ["listening", ("opened", PAGE)]`. The order checks "once listening"; the single entry checks "once".
- `Then the browser is not asked to open anything`: `ctx["events"] == ["listening"]`.
- `And the page's address, with its token, is printed as before`: `capsys.readouterr().out == f"The workbench is at {PAGE}\n"`.

`tests/test_starting.py` stays. Its print test still passes, because the default opener is never reached without `--open`.

##### Refusals

The build adds no refusal of its own. `--open` is a flag, and argparse's handling of a misuse such as `--open=x` is the library's, so it is not tested (the 2026-12-16 ruling). No refusal test is owed.

#### Architect (`docs/backlog.md`)

This run answers no existing backlog entry, so nothing is closed. Add these tidies:
- "The usage line still names the program `workbench` (`prog=\"workbench\"` in `workbench/cli.py`); name it `tomfactory-workbench` now that it is a command."
- "With `--open` and no browser to open, `webbrowser.open` returns False and nothing is said; say that the page could not be opened (the address is printed either way)."

#### Documenter

`CHANGELOG.md`: one entry for the `tomfactory-workbench` command and `--open`.

#### Left for the operator at merge

- `tomfactory --web` in the factory is a separate run, as the request says.
- Run `uv tool install --editable .` once in the workbench clone.

## How it follows the ideals

- Layers with explicit interfaces: the browser is reached through a named `open_in_browser` parameter of `main` (default `webbrowser.open`), not through a patched module attribute, so the command line's boundary with the browser is a stated interface.
- Readable top to bottom: `main` gains one named value (`page`) used for both the printed line and the opener, and one plain `if`, with a comment saying the server is listening once `make_server` returns.
- Language paradigms: the plan uses Python's own tools: a `[project.scripts]` entry point, an argparse `store_true` flag, a `Callable` default argument, and `tomllib`/`runpy` in the tests.
- Parametrised tests: the two start-up cases are separate scenarios in the hand-built feature file, and no plain unit test repeats them; with no table of variations, nothing here calls for parametrising.

## How it went

| Step | Attempt | Result |
|------|---------|--------|
| plan | 1 | passed |
| baseline | 1 | passed |
| write_tests | 1 | passed |
| red | 1 | passed |
| build | 1 | passed |
| test | 1 | check: tests_pass (failed: tests.test_starting_the_workbench::test_asked_to_the_workbench_opens_its_page_in_the_browser, tests.test_starting_the_workbench::test_not_asked_to_it_opens_nothing) |
| build | 2 | check: verdict (tests/test_starting_the_workbench.py::test_asked_to_the_workbench_opens_its_page_in_the_browser: the Then step `_browser_asked` expects…) |
| mend_tests | 1 | passed |
| test | 2 | passed |
| propose_breaks | 1 | passed |
| try_breaks | 1 | passed |
| architecture_review | 1 | passed |
| document | 1 | passed |
| review | 1 | passed |
| finish | 1 | passed |

**Outcome: accepted.** the tests pass and the review found the result matches the request, the plan and the ideals

## The review: accept

- The request is met as asked. pyproject.toml names tomfactory-workbench as workbench.cli:main, and the project builds the workbench package with hatchling, so `uv tool install --editable .` has a command to install. python -m workbench still runs the same main.
- With --open, main hands the printed address, token included, to the opener once, after the server is made. Without --open it hands over nothing. The address is printed either way, and the printed line is the same as before.
- The change follows the plan: the Launch.opens_browser field, the --open flag, the opener as an explicit parameter of main called inside try, FR-23 plus one FR-7 bullet with FR-1 left alone, the README and CHANGELOG entries, and both backlog tidies the plan asked for.
- The changes from the plan are small. The test helper is called start_workbench and takes an optional opener. One plain test was added: if the opener fails, the workbench is still stopped and the address was already printed. That test checks the plan's own reason for calling the opener inside try.
- Each Then step asserts what its sentence claims. 'It gives the command…' checks the exact scripts table and that workbench/__main__ calls cli.main once. 'The browser is asked to open…' checks the order: listening first, then exactly one open of the address with its token. 'The browser is not asked to open anything' checks that nothing besides listening happened. 'The page's address… is printed as before' checks the exact printed line.
- The 2026-12-16 testing ruling is applied in full. Nothing is installed, webbrowser is never called or tested, and binding is stood in for as tests/test_starting.py already does.
- For the operator at merge: run `uv tool install --editable .` once in the workbench clone. `tomfactory --web` in the factory is a separate run.

## What changed

Added a changelog entry under Unreleased in CHANGELOG.md for the new `tomfactory-workbench` command (named in `pyproject.toml` as `workbench.cli:main`, same arguments as `python -m workbench serve`, installed once with `uv tool install --editable .`) and for `--open`, which hands the page's address, token included, to the browser once the page is listening; the address is still printed either way (FR-23, FR-7). The entry is written from the plan and the spec, not measured. No code, tests, backlog or README were changed by this step: README.md sits outside the documentation paths I may write, and the backlog belongs to the architect. The test result, line counts and smells the factory reported are not restated here.

## Smells

Measured by the factory and reported, never a reason a step went back: tidy them at merge or in a later tidy.

- none

## What the factory measured

- The tests after the build, as the factory ran them (test, attempt 2): passed. The test command's last line: `109 passed in 2.58s`
- Lines of tests this run added: 83; the codebase's budget for one run: 300, so within it.
- Lines of tests this run removed or rewrote: 0; test files deleted: none. A test cut removes lines: none were cut only if this is 0.
- Smells found: none.
- Coverage: not measured on this codebase.

## The tests before and after the build

### Before the build

```text
FFFF                                                                     [100%]
=================================== FAILURES ===================================
__________________ test_the_workbench_is_a_command_of_its_own __________________

fixturefunc = <function _gives_the_command at 0x778a84380b40>
request = <FixtureRequest for <Function test_the_workbench_is_a_command_of_its_own>>
kwargs = {'ctx': {'events': [], 'scripts': None}, 'monkeypatch': <_pytest.monkeypatch.MonkeyPatch object at 0x778a844fb360>}

    def call_fixture_func(
        fixturefunc: _FixtureFunc[FixtureValue], request: FixtureRequest, kwargs
    ) -> FixtureValue:
        if inspect.isgeneratorfunction(fixturefunc):
            fixturefunc = cast(Callable[..., Generator[FixtureValue]], fixturefunc)
            generator = fixturefunc(**kwargs)
            try:
                fixture_result = next(generator)
            except StopIteration:
                raise ValueError(f"{request.fixturename} did not yield a value") from None
            finalizer = functools.partial(_teardown_yield_fixture, fixturefunc, generator)
            request.addfinalizer(finalizer)
        else:
            fixturefunc = cast(Callable[..., FixtureValue], fixturefunc)
>           fixture_result = fixturefunc(**kwargs)
                             ^^^^^^^^^^^^^^^^^^^^^

.venv/lib/python3.14/site-packages/_pytest/fixtures.py:1074: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

ctx = {'events': [], 'scripts': None}
monkeypatch = <_pytest.monkeypatch.MonkeyPatch object at 0x778a844fb360>

    @then('it gives the command "tomfactory-workbench", which starts it as "python -m workbench" does')
    def _gives_the_command(ctx, monkeypatch):
>       assert ctx["scripts"] == {"tomfactory-workbench": "workbench.cli:main"}
E       AssertionError: assert None == {'tomfactory-workbench': 'workbench.cli:main'}

tests/test_starting_the_workbench.py:40: AssertionError
__________ test_asked_to_the_workbench_opens_its_page_in_the_browser ___________

fixturefunc = <function _started_with_open at 0x778a84380d50>
request = <FixtureRequest for <Function test_asked_to_the_workbench_opens_its_page_in_the_browser>>
kwargs = {'ctx': {'events': []}, 'tmp_path': PosixPath('/tmp/pytest-of-twillis/pytest-0/test_asked_to_the_workbench_op0'), 'monkeypatch': <_pytest.monkeypatch.MonkeyPatch object at 0x778a844fb230>}

    def call_fixture_func(
        fixturefunc: _FixtureFunc[FixtureValue], request: FixtureRequest, kwargs
    ) -> FixtureValue:
        if inspect.isgeneratorfunction(fixturefunc):
            fixturefunc = cast(Callable[..., Generator[FixtureValue]], fixturefunc)
            generator = fixturefunc(**kwargs)
            try:
                fixture_result = next(generator)
            except StopIteration:
                raise ValueError(f"{request.fixturename} did not yield a value") from None
            finalizer = functools.partial(_teardown_yield_fixture, fixturefunc, generator)
            request.addfinalizer(finalizer)
        else:
            fixturefunc = cast(Callable[..., FixtureValue], fixturefunc)
>           fixture_result = fixturefunc(**kwargs)
                             ^^^^^^^^^^^^^^^^^^^^^

.venv/lib/python3.14/site-packages/_pytest/fixtures.py:1074: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 
tests/test_starting_the_workbench.py:49: in _started_with_open
    start_workbench(ctx, tmp_path, monkeypatch, "--open")
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

ctx = {'events': []}
tmp_path = PosixPath('/tmp/pytest-of-twillis/pytest-0/test_asked_to_the_workbench_op0')
monkeypatch = <_pytest.monkeypatch.MonkeyPatch object at 0x778a844fb230>
opener = None, extra = ('--open',)

    def start_workbench(ctx, tmp_path, monkeypatch, *extra, opener=None):
        def make_server(app, address):  # stands in for binding: no socket is opened and serving returns at once
            ctx["events"].append("listening")
            return SimpleNamespace(server_address=("127.0.0.1", 54321), serve_forever=lambda *args, **kwargs: None)
    
        monkeypatch.setattr(cli, "make_server", make_server)
        argv = ["serve", "--factory", str(tmp_path / "factory"), "--token", "s3cret", "--home", str(tmp_path / "home")]
>       cli.main([*argv, *extra], open_in_browser=opener or (lambda page: ctx["events"].append(("opened", page))))
E       TypeError: main() got an unexpected keyword argument 'open_in_browser'

tests/test_starting_the_workbench.py:29: TypeError
______________________ test_not_asked_to_it_opens_nothing ______________________

fixturefunc = <function _started_without_open at 0x778a84380f60>
request = <FixtureRequest for <Function test_not_asked_to_it_opens_nothing>>
kwargs = {'ctx': {'events': []}, 'tmp_path': PosixPath('/tmp/pytest-of-twillis/pytest-0/test_not_asked_to_it_opens_not0'), 'monkeypatch': <_pytest.monkeypatch.MonkeyPatch object at 0x778a86c98ef0>}

    def call_fixture_func(
        fixturefunc: _FixtureFunc[FixtureValue], request: FixtureRequest, kwargs
    ) -> FixtureValue:
        if inspect.isgeneratorfunction(fixturefunc):
            fixturefunc = cast(Callable[..., Generator[FixtureValue]], fixturefunc)
            generator = fixturefunc(**kwargs)
            try:
                fixture_result = next(generator)
            except StopIteration:
                raise ValueError(f"{request.fixturename} did not yield a value") from None
            finalizer = functools.partial(_teardown_yield_fixture, fixturefunc, generator)
            request.addfinalizer(finalizer)
        else:
            fixturefunc = cast(Callable[..., FixtureValue], fixturefunc)
>           fixture_result = fixturefunc(**kwargs)
                             ^^^^^^^^^^^^^^^^^^^^^

.venv/lib/python3.14/site-packages/_pytest/fixtures.py:1074: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 
tests/test_starting_the_workbench.py:54: in _started_without_open
    start_workbench(ctx, tmp_path, monkeypatch)
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

ctx = {'events': []}
tmp_path = PosixPath('/tmp/pytest-of-twillis/pytest-0/test_not_asked_to_it_opens_not0')
monkeypatch = <_pytest.monkeypatch.MonkeyPatch object at 0x778a86c98ef0>
opener = None, extra = ()

    def start_workbench(ctx, tmp_path, monkeypatch, *extra, opener=None):
        def make_server(app, address):  # stands in for binding: no socket is opened and serving returns at once
            ctx["events"].append("listening")
            return SimpleNamespace(server_address=("127.0.0.1", 54321), serve_forever=lambda *args, **kwargs: None)
    
        monkeypatch.setattr(cli, "make_server", make_server)
        argv = ["serve", "--factory", str(tmp_path / "factory"), "--token", "s3cret", "--home", str(tmp_path / "home")]
>       cli.main([*argv, *extra], open_in_browser=opener or (lambda page: ctx["events"].append(("opened", page))))
E       TypeError: main() got an unexpected keyword argument 'open_in_browser'

tests/test_starting_the_workbench.py:29: TypeError
_ test_an_opener_that_fails_still_stops_the_workbench_and_the_address_was_printed _

tmp_path = PosixPath('/tmp/pytest-of-twillis/pytest-0/test_an_opener_that_fails_stil0')
monkeypatch = <_pytest.monkeypatch.MonkeyPatch object at 0x778a8432af10>
capsys = <_pytest.capture.CaptureFixture object at 0x778a84483770>

    def test_an_opener_that_fails_still_stops_the_workbench_and_the_address_was_printed(tmp_path, monkeypatch, capsys):
        stopped = []
        monkeypatch.setattr(cli.App, "stop", lambda self: stopped.append(self))
    
        def opener(page):
            raise OSError("no browser")
    
        with pytest.raises(OSError, match="no browser"):
>           start_workbench({"events": []}, tmp_path, monkeypatch, "--open", opener=opener)

tests/test_starting_the_workbench.py:81: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

ctx = {'events': []}
tmp_path = PosixPath('/tmp/pytest-of-twillis/pytest-0/test_an_opener_that_fails_stil0')
monkeypatch = <_pytest.monkeypatch.MonkeyPatch object at 0x778a8432af10>
opener = <function test_an_opener_that_fails_still_stops_the_workbench_and_the_address_was_printed.<locals>.opener at 0x778a843dc460>
extra = ('--open',)

    def start_workbench(ctx, tmp_path, monkeypatch, *extra, opener=None):
        def make_server(app, address):  # stands in for binding: no socket is opened and serving returns at once
            ctx["events"].append("listening")
            return SimpleNamespace(server_address=("127.0.0.1", 54321), serve_forever=lambda *args, **kwargs: None)
    
        monkeypatch.setattr(cli, "make_server", make_server)
        argv = ["serve", "--factory", str(tmp_path / "factory"), "--token", "s3cret", "--home", str(tmp_path / "home")]
>       cli.main([*argv, *extra], open_in_browser=opener or (lambda page: ctx["events"].append(("opened", page))))
E       TypeError: main() got an unexpected keyword argument 'open_in_browser'

tests/test_starting_the_workbench.py:29: TypeError
=========================== short test summary info ============================
FAILED tests/test_starting_the_workbench.py::test_the_workbench_is_a_command_of_its_own
FAILED tests/test_starting_the_workbench.py::test_asked_to_the_workbench_opens_its_page_in_the_browser
FAILED tests/test_starting_the_workbench.py::test_not_asked_to_it_opens_nothing
FAILED tests/test_starting_the_workbench.py::test_an_opener_that_fails_still_stops_the_workbench_and_the_address_was_printed
4 failed in 0.08s
```

### After the build

```text
........................................................................ [ 66%]
.....................................                                    [100%]
109 passed in 2.58s
```

## Time and cost

| Step | Attempt | Model | Outcome | Minutes | Cost |
|------|---------|-------|---------|---------|------|
| plan | 1 | standard | passed | 1.2 | $0.41 |
| baseline | 1 | - | passed | 0.1 | $0.00 |
| write_tests | 1 | standard | passed | 0.7 | $0.25 |
| red | 1 | - | passed | 0.0 | $0.00 |
| build | 1 | standard | passed | 0.6 | $0.23 |
| test | 1 | - | check | 0.1 | $0.00 |
| build | 2 | standard | check | 0.3 | $0.15 |
| mend_tests | 1 | standard | passed | 0.2 | $0.10 |
| test | 2 | - | passed | 0.1 | $0.00 |
| propose_breaks | 1 | standard | passed | 0.3 | $0.13 |
| try_breaks | 1 | - | passed | 0.0 | $0.00 |
| architecture_review | 1 | standard | passed | 0.5 | $0.25 |
| document | 1 | light | passed | 0.1 | $0.00 |
| review | 1 | standard | passed | 0.5 | $0.22 |
| finish | 1 | - | passed | 0.0 | $0.00 |

Total: 4.5 minutes of steps, $1.74.
Waiting for the operator, and between steps: 0.6 minutes.

## Commits on the run's branch

- `1c4a571 Plan: starting the workbench (run 248)`
- `94e9866 Tests: Glue for features/starting-the-workbench.feature plus one plain…`
- `4c8df7d Tests mended: The builder is right. pytest-bdd sets up a step's…`
- `76b9cff Backlog: A small, well-bounded change: the browser sits behind one…`
- `2d4aeaf Docs: Added a changelog entry under Unreleased in CHANGELOG.md for the…`
