# Run 245: rejected

*A change run, started 2026-12-17 02:40 UTC, took 14m 26s, an estimated $3.71 of agent time.*

## The request

Ask (from the operator, through the orchestrator): reading a run's changes. Bring `features/reading-a-runs-changes.feature` to life: a local page that lists the factory's runs and shows, for a chosen run, the files its branch changed as a folder tree and each file before and after, side by side.

This is the workbench's first slice. What the workbench is for, and every ruling so far, is in `requirements/rulings.md`: read it first, above all "How it is tested". The scenarios are the operator's specification and are hand-built; write their pytest-bdd glue under `tests/`, never change the feature file.

The shape, for the dialogue to settle in detail:
1. `python -m workbench serve --factory <path to a tomfactory clone>` starts a server on 127.0.0.1 and prints the page's address with its token. The token is made fresh at each start unless one is given (`--token`, which the scenarios use). Every request without the right token is refused with nothing about the runs in the reply.
2. Runs come from the factory's own read-only interface, run as a command: `uv run --project <clone> python -m factory status --json --read-only`. Measured on 2026-12-16: it prints a JSON list, one entry per recent run (10 by default, `--limit` for more), each holding `run`, whose keys include `id`, `target` (the codebase's path), `branch`, `base_commit` (the commit the run started from), `state` and `outcome`. A run's branch stays in its codebase after the run is merged.
3. A run's files and their two sides come from its codebase's git: the changed files with their kind from `git diff --name-status <base_commit> <branch>`, a file's text from `git show <commit>:<path>`. Measured on a real run: this gives exactly the files the run changed.
4. The page is one HTML file and plain JavaScript, no framework and no build step. It draws the before and after with Monaco's diff editor, loaded from a pinned version on a CDN. The server answers the page in JSON: the runs, one run's files, one file's two sides.
5. Tests follow the operator's ruling: they never test git, Monaco or the standard library. A test may build a small git repository to stand in for a codebase, and stands in for the factory's command with canned JSON; it checks what the workbench asks for, what it answers and what it refuses. "Listens on 127.0.0.1" is checked as the address the workbench chooses, not by probing sockets. Nothing in the page's drawing is tested.

The codebase is new: `workbench/__init__.py`, `pyproject.toml` (pytest and pytest-bdd as dev dependencies, `bdd_features_base_dir = "features/"`) and `requirements/rulings.md`, committed at 2ab91de; its suite has no tests yet. There is no requirement numbering yet: start the specification in `requirements/` with this slice.

## The approved plan (version 1)

### Plan: reading a run's changes (the workbench's first slice)

Read first: `requirements/rulings.md`. Its ruling under "How it is tested" (operator, 2026-12-16, recorded there) is applied in full. Tests check only what the workbench asks for, what it answers and what it refuses. They never check that git, Monaco, `http.server`, `secrets` or `argparse` work. The feature file is hand-built and is not changed.

#### Layers

Each layer has one job and talks to the next only through the interface named here.

| Layer | File | Knows about | Interface |
|---|---|---|---|
| Factory | `workbench/factory.py` | the factory's read-only status command and its JSON | `Factory(clone, run_command).recent_runs() -> list[Run]` |
| Codebase | `workbench/codebase.py` | git, read-only | `Codebase(path)`: `has_branch`, `changed_files`, `text_at` |
| Review | `workbench/review.py` | runs, changes, the folder tree; no HTTP, no JSON | `Review(factory)`: `runs()`, `files(run_id)`, `sides(run_id, path)`; raises `NotFound` |
| Web | `workbench/web.py` | tokens, routes, JSON shapes; adapts to `http.server` | `App(review, token).answer(target) -> Reply`; `make_server(app, address)` |
| Command line | `workbench/cli.py`, `workbench/__main__.py` | arguments, the address, printing | `prepare(argv) -> Launch`; `main(argv=None)` |
| Page | `workbench/page.html` | drawing | the JSON API below |

#### Builder

The builder writes the specification first, then the code.

##### `requirements/specification.md` (new; the start of the requirement numbering)

Open it with: "Specification of the workbench. Numbered FR-n, never renumbered. The operator's rulings are in `rulings.md`." Then one section, `## Reading a run's changes (features/reading-a-runs-changes.feature)`, holding the following requirements in plain sentences:

- **FR-1. Starting.**
  - `python -m workbench serve --factory <clone> [--token T]` serves on `127.0.0.1`, never on every address.
  - The port is chosen by the system (port 0).
  - Once listening, it prints `The workbench is at http://127.0.0.1:<port>/?token=<token>`.
- **FR-2. The token.**
  - Without `--token`, each start makes a fresh token with `secrets.token_urlsafe(16)`.
  - Every request must carry the query parameter `token` exactly once, with exactly that value. The comparison uses `secrets.compare_digest`.
  - Any other request gets 403 with the body `{"error": "refused"}`. The factory and the codebase are not consulted first.
- **FR-3. The runs.**
  - Runs are read by running exactly `uv run --project <clone> python -m factory status --json --read-only`.
  - Each entry's `run` object gives `id`, `target`, `branch`, `base_commit`, `state` and `outcome`.
  - Runs are listed newest first, ordered by `id`, highest first.
- **FR-4. A run's files.**
  - If the run's branch is not in its codebase, reply 404 with `run <id>'s branch "<branch>" is not in the codebase` and no files.
  - Otherwise the files come from `git diff --name-status --no-renames -z <base_commit> <branch> --`.
  - Kinds: `A` is added, `D` is deleted, any other letter is changed.
  - The files are shown as a folder tree. In each folder, the subfolders and the files are each sorted by name.
- **FR-5. A file's two sides.**
  - Before is `git show <base_commit>:<path>`; after is `git show <branch>:<path>`. Both are decoded as UTF-8 with `errors="replace"`.
  - An added file's before and a deleted file's after are `""`, and git is not asked for them.
  - A path that is not among the run's changes gets 404 with `"<path>" is not among run <id>'s changes`.
- **FR-6. Unknown requests.**
  - A run id not among the factory's recent runs gets 404 with `no run <id> among the factory's recent runs`.
  - Any other path gets 404 with `no such page`.
- **FR-7. Read-only.** The workbench runs only the commands named in FR-3 to FR-5, plus `git show-ref --verify --quiet refs/heads/<branch>`. It writes nothing to the factory or the codebase.
- **FR-8. The page.**
  - It is one HTML file with plain JavaScript. It uses Monaco's diff editor from `https://cdn.jsdelivr.net/npm/monaco-editor@0.52.2/min/vs`.
  - It never passes its address (which holds the token) to another site.

##### `workbench/factory.py`

- `Run`: a frozen dataclass with `id: int`, `codebase: Path`, `branch: str`, `base_commit: str`, `state: str`, `outcome: str | None`.
- `run_command(args: list[str]) -> str`: the default runner. It returns `subprocess.run(args, capture_output=True, text=True, check=True).stdout`.
- `class Factory`:
  - `__init__(self, clone: Path, run_command=run_command)`.
  - `status_command(self) -> list[str]` returns `["uv", "run", "--project", str(self.clone), "python", "-m", "factory", "status", "--json", "--read-only"]`.
  - `recent_runs(self) -> list[Run]` runs that command and reads it with `json.loads`.
    - It builds one `Run` per entry from `entry["run"]`, with `codebase=Path(run["target"])`.
    - It returns them as `sorted(runs, key=lambda run: run.id, reverse=True)`.

##### `workbench/codebase.py`

- `class Change(enum.StrEnum)` with `ADDED = "added"`, `CHANGED = "changed"` and `DELETED = "deleted"`.
- `ChangedFile`: a frozen dataclass with `path: str` and `change: Change`.
- `class Codebase`:
  - `__init__(self, path: Path)`.
  - A private `_git(self, *args, check=True) -> subprocess.CompletedProcess[bytes]` calls `subprocess.run(["git", "-C", str(self.path), *args], capture_output=True, check=check)`.
  - `has_branch(branch) -> bool` is `self._git("show-ref", "--verify", "--quiet", f"refs/heads/{branch}", check=False).returncode == 0`.
  - `changed_files(base_commit, branch) -> list[ChangedFile]`:
    - It runs `self._git("diff", "--name-status", "--no-renames", "-z", base_commit, branch, "--")`.
    - It decodes stdout, then `fields = output.split("\0")` and drops the trailing empty field.
    - Fields come in pairs (letter, path), read with `zip(fields[0::2], fields[1::2])`.
    - The letter maps to a `Change` through a named dict `{"A": ADDED, "D": DELETED}`, with `.get(letter, CHANGED)`.
  - `text_at(commit, path) -> str` is `self._git("show", f"{commit}:{path}").stdout.decode("utf-8", errors="replace")`.

##### `workbench/review.py`

- `class NotFound(Exception)` carries the message the reply shows.
- `TreeFile(name, path, change)` and `Folder(name, folders: list[Folder], files: list[TreeFile])`: plain dataclasses.
- `folder_tree(changed: list[ChangedFile]) -> Folder` builds a root `Folder("", [], [])`:
  - For each file, it splits the path on `/` and walks or creates a folder for each part but the last, using a small helper `_subfolder(folder, name)`.
  - It appends a `TreeFile` to the last folder.
  - Finally, a recursive `_sort(folder)` sorts `folders` and `files` by `name`.
- `Sides`: a frozen dataclass with `path`, `before` and `after`.
- `class Review`, with `__init__(self, factory)`:
  - `runs() -> list[Run]` returns `factory.recent_runs()`.
  - `_run(run_id) -> Run` raises `NotFound` (FR-6) if the id is not among them.
  - `_changes(run) -> list[ChangedFile]` raises `NotFound` (FR-4) if `Codebase(run.codebase).has_branch(run.branch)` is false, and otherwise returns `changed_files(run.base_commit, run.branch)`.
  - `files(run_id) -> Folder` returns `folder_tree(self._changes(self._run(run_id)))`.
  - `sides(run_id, path) -> Sides`:
    - It finds the `ChangedFile` with that path, or raises `NotFound` (FR-5).
    - `before` is `""` if the change is added, else `text_at(run.base_commit, path)`.
    - `after` is `""` if the change is deleted, else `text_at(run.branch, path)`.

##### `workbench/web.py`

- `HOST = "127.0.0.1"`.
- `Reply`: a frozen dataclass with `status: int`, `content_type: str` and `body: bytes`. Helpers `_json_reply(status, data)` and `REFUSED = _json_reply(403, {"error": "refused"})`.
- `class App`, with `__init__(self, review, token)`. `answer(self, target: str) -> Reply`:
  1. `url = urlsplit(target)` and `query = parse_qs(url.query)`.
  2. If `not self._has_token(query)`, return `REFUSED`. `_has_token` requires `query.get("token", [])` to have exactly one value, and that value to pass `secrets.compare_digest` against the token.
  3. Route on `url.path` with `match url.path.split("/")`:
     - `["", ""]` gives the page: `importlib.resources.files("workbench").joinpath("page.html").read_bytes()`, as `text/html; charset=utf-8`.
     - `["", "api", "runs"]` gives `{"runs": [{"id", "codebase": str(...), "branch", "state", "outcome"} ...]}`.
     - `["", "api", "runs", run_id, "files"] if run_id.isdigit()` gives `{"tree": dataclasses.asdict(folder)}`.
     - `["", "api", "runs", run_id, "file"] if run_id.isdigit()` gives `{"path", "before", "after"}`, with the path from `query.get("path", [""])[0]`.
     - `_` gives 404 `no such page`.
  4. `NotFound` is caught around the routes and becomes 404 `{"error": str(error)}`.
- `class WorkbenchServer(ThreadingHTTPServer)` holds `app`.
- `class Handler(BaseHTTPRequestHandler)`:
  - It defines only `do_GET`. It calls `self.server.app.answer(self.path)` and writes the status and `Content-Type`.
  - It adds `Content-Length`, `Cache-Control: no-store` and `Referrer-Policy: no-referrer`.
  - `log_message` is overridden to log nothing, so the token is not printed per request.
- `make_server(app, address) -> WorkbenchServer`.

##### `workbench/cli.py` and `workbench/__main__.py`

- `cli.py`:
  - `Launch`: a frozen dataclass with `address: tuple[str, int]`, `token: str` and `app: App`.
  - `prepare(argv) -> Launch`:
    - It uses argparse with a required subcommand `serve` and the options `--factory` (required, a `Path`) and `--token` (default `None`).
    - The token is `args.token or secrets.token_urlsafe(16)`.
    - The app is `App(Review(Factory(args.factory)), token)` and the address is `(web.HOST, 0)`.
  - `main(argv=None)` calls `prepare`, then `make_server`. It prints the FR-1 line with the bound port (`server.server_address[1]`), then calls `serve_forever()`.
- `__main__.py` holds only `from workbench.cli import main` and `main()`.

##### `workbench/page.html`

One file. It has `<meta name="referrer" content="no-referrer">` and plain JavaScript.

- **Startup.** It reads `token` from `location.search`, keeps it in a variable and removes it from the address bar with `history.replaceState`. Every `fetch` appends `token=`.
- **Run list.** On load it shows the run list as number, codebase, state and outcome. Clicking a run fetches its files.
- **Folder tree.** It draws the returned `tree` as nested lists with each file's change. An `error` is shown as text in place of the tree.
- **Diff editor.** Clicking a file fetches its sides and shows them in `monaco.editor.createDiffEditor(el, {readOnly: true, originalEditable: false})`.
  - Each model is created with a `monaco.Uri` holding the path, so Monaco picks the language. The previous models are disposed.
  - Monaco loads through its AMD loader from the pinned CDN path in FR-8. The loader needs `window.MonacoEnvironment.getWorkerUrl` returning a `data:` URL that `importScripts` the CDN's `vs/base/worker/workerMain.js`, because the workers are cross-origin.

##### `README.md`

Add a "Running it" section with the FR-1 command and the line it prints.

#### Test writer: `tests/` (the run may add at most 300 lines)

##### `tests/conftest.py`

- **`codebase`** builds a git repository in `tmp_path`, running git with `-c user.name=t -c user.email=t@t`:
  1. On `main`: commit `app/greet.py`, `app/old.py` and `README.md`. That commit is `base_commit`.
  2. Branch `factory/7-greet`: change `app/greet.py`, add `app/farewell.py`, delete `app/old.py`, and commit.
  3. Back on `main`: change `README.md` and commit, so main has moved on since `base_commit`.
- **`factory`** stands in for the factory. It holds a list of run dicts and returns the canned JSON `[{"run": {...}}, ...]`. Run 6, when present, is listed first, so the workbench's ordering is what gets checked. The fake records every `args` it is called with.

##### `tests/test_reading_a_runs_changes.py`

It calls `scenarios("reading-a-runs-changes.feature")` and drives `App.answer` directly. Steps share a `dict` fixture.

- **Background.** Run 7 has the codebase's path, branch `factory/7-greet`, `base_commit`, state `done` and outcome `accepted`. The app is built as `App(Review(Factory(tmp_path / "factory", run_command=fake)), "s3cret")`.
- **Run 6.** It is added with `state` `done`, `outcome` `accepted`.
- **"Opens".** GET `/?token=s3cret` (200, HTML), then `/api/runs?token=s3cret`. Check the ids are `[7, 6]` and each run's codebase, state and outcome.
- **The tree.** Check that root has one folder `app`, whose files are `farewell.py` added, `greet.py` changed and `old.py` deleted, in that order. `README.md` is absent, which shows the diff is from `base_commit` and not from main.
- **The sides.** Before equals the base text and after equals the branch tip text. The outline's "<empty side>" side is `""`.
- **Branch gone.** Run `git branch -D factory/7-greet` in the codebase. Expect 404 with exactly the FR-4 message and no `tree` key.
- **Refusal outline.** Use `parsers.re` to map "the run list" to `/api/runs` and "run 7's files" to `/api/runs/7/files`. Map "without a token" to no query, and `with the token "guess"` to `?token=guess`. Expect 403 with body `{"error": "refused"}`, and the fake factory never called.
- **Listens on this machine.** `prepare(["serve", "--factory", str(clone), "--token", "s3cret"]).address[0] == "127.0.0.1"`.
- **Reviewing changes nothing.**
  - Snapshot every file under the codebase directory, `.git` included, as path to bytes. Request the runs, run 7's files and each of the three files, then compare the snapshot.
  - Check that every recorded factory call equals `Factory.status_command()`'s expected list, written out in the test as the FR-3 command.

##### `tests/test_refusals.py`

One parametrised test covers the refusals the feature does not. Each case is a target, an expected status and an expected body:

| target | status | body |
|---|---|---|
| `/` | 403 | refused |
| `/api/runs/7/file?path=app/greet.py` | 403 | refused |
| `/api/runs?token=` | 403 | refused |
| `/api/runs?token=s3cret&token=s3cret` | 403 | refused |
| `/api/runs/99/files?token=s3cret` | 404 | `no run 99 among the factory's recent runs` |
| `/api/runs/99/file?path=app/greet.py&token=s3cret` | 404 | `no run 99 among the factory's recent runs` |
| `/api/runs/seven/files?token=s3cret` | 404 | `no such page` |
| `/api/nothing?token=s3cret` | 404 | `no such page` |
| `/api/runs/7/file?path=README.md&token=s3cret` | 404 | `"README.md" is not among run 7's changes` |
| `/api/runs/7/file?token=s3cret` | 404 | `"" is not among run 7's changes` |

One more small test: two `prepare` calls without `--token` give different, non-empty tokens.

The missing-branch refusal for a file's sides goes through the same `Review._changes` as the files request, which the feature already tests.

#### Documenter

Create `CHANGELOG.md` with an entry for 0.1.0: the `serve` command and reading a run's changes (FR-1 to FR-8).

#### Architect

- **Backlog entries this run answers:** none. There is no `docs/backlog.md` yet.
- **Create `docs/backlog.md`** with these tidies, left for later small sprints:
  - Choosing runs older than the factory's default 10 (`--limit`).
  - A clear reply when the factory command or git fails, or when `--factory` is not a clone.
  - Showing binary files as such rather than as replaced text.
  - Showing renames as renames rather than as deleted plus added.

#### Where this differs from the request, and why

- **Git diff.** It gains `--no-renames -z` and a trailing `--`.
  - Without `--no-renames`, a rename becomes an `R<score>` entry with two paths, which breaks the letter-to-kind mapping.
  - Without `-z`, git quotes unusual paths.
  - Without `--`, a branch named like a file is ambiguous.
- **Order.** The workbench sorts runs by `id` itself instead of trusting the factory's order. *Assumption:* `id` is an integer, as "run 7" in the feature implies.
- **Port.** There is no `--port` option. The system picks the port and the printed address carries it. The request named none, and the token is fresh at each start anyway.
- **Token.** The token travels as the `token` query parameter. To keep it from leaking to the CDN, the page sets `no-referrer` and the handler sends `Referrer-Policy: no-referrer`.
- **What is checked.** Branch existence is checked separately (`git show-ref`), so a deleted branch gets the feature's message rather than a git failure.

#### Left for the operator at merge

Nothing.

## How it follows the ideals

- Layers: the factory, the codebase, the review, the web app and the command line are separate modules. Each has one named interface (recent_runs, changed_files/text_at, files/sides raising NotFound, answer -> Reply, prepare -> Launch), so HTTP, git and the factory command can each change without touching the others.
- Readable code: each step is a plain named statement (status_command, the letter-to-change dict, _subfolder, _sort, a match over path parts), with no compressed one-liners, and every function stays well under the readability limit.
- Python's own idioms: dataclasses, StrEnum, pathlib, argparse, structural pattern matching, importlib.resources and the standard library HTTP server are used as Python intends, with no framework and no foreign patterns.
- Parametrised tests: every refusal outside the feature is one parametrised test over a table of target, status and body, and the feature's own variations stay as its Scenario Outlines.

## How it went

| Step | Attempt | Result |
|------|---------|--------|
| plan | 1 | passed |
| baseline | 1 | passed |
| write_tests | 1 | passed |
| red | 1 | passed |
| build | 1 | passed |
| test | 1 | passed |
| propose_breaks | 1 | passed |
| try_breaks | 1 | passed |
| architecture_review | 1 | passed |
| document | 1 | passed |
| review | 1 | check: verdict (The Then step "the files are those the run's branch changed since the commit the run started from" claims the shown files are exactly the run's changes, but…) |

**Outcome: rejected.** The Then step "the files are those the run's branch changed since the commit the run started from" claims the shown files are exactly the run's changes, but its function (_not_main_s_changes) only checks that the root folder has no files and one subfolder named app; it never checks which files are in that folder. Make it assert that the shown paths are exactly app/farewell.py, app/greet.py and app/old.py, as well as that README.md is absent.; The Then step "the factory's records are as they were" claims the factory's records are unchanged, but its function (_factory_only_read) reads something else: it only checks that every call to the fake factory was the read-only status command. The clone folder tmp_path/'factory' is never created or snapshotted, so a write into the clone would go unnoticed. Create that folder with a stand-in records file, compare a snapshot of it before and after the review as the codebase step does, and keep the command check.; Everything else matches the request and the approved plan: the layers and interfaces, requirements/specification.md FR-1 to FR-8, the token check, routes, JSON shapes and messages, the read-only git commands, the single-file page with pinned Monaco and no-referrer, README, CHANGELOG and docs/backlog.md. The other eleven Then steps assert what their sentences say.; Harmless departures from the plan: the planned tests/test_refusals.py is tests/test_answers.py, with an extra wrong-case token case, a check that the page holds the pinned Monaco address and the no-referrer tag, and a check that bad UTF-8 bytes are replaced. A new tests/test_starting.py checks the printed start line without opening a socket. None of them tests a library.; Smell for the operator at merge: the run adds 309 lines of tests against a 300-line budget. All 13 breaks were caught, so there is no break smell.; Untested edge, not a reason to reject: a run id made of non-ASCII digit characters such as '²' passes isdigit() in web.py but fails int(), so that request would crash instead of getting a 404.

## The review: reject

- The Then step "the files are those the run's branch changed since the commit the run started from" claims the shown files are exactly the run's changes, but its function (_not_main_s_changes) only checks that the root folder has no files and one subfolder named app; it never checks which files are in that folder. Make it assert that the shown paths are exactly app/farewell.py, app/greet.py and app/old.py, as well as that README.md is absent.
- The Then step "the factory's records are as they were" claims the factory's records are unchanged, but its function (_factory_only_read) reads something else: it only checks that every call to the fake factory was the read-only status command. The clone folder tmp_path/'factory' is never created or snapshotted, so a write into the clone would go unnoticed. Create that folder with a stand-in records file, compare a snapshot of it before and after the review as the codebase step does, and keep the command check.
- Everything else matches the request and the approved plan: the layers and interfaces, requirements/specification.md FR-1 to FR-8, the token check, routes, JSON shapes and messages, the read-only git commands, the single-file page with pinned Monaco and no-referrer, README, CHANGELOG and docs/backlog.md. The other eleven Then steps assert what their sentences say.
- Harmless departures from the plan: the planned tests/test_refusals.py is tests/test_answers.py, with an extra wrong-case token case, a check that the page holds the pinned Monaco address and the no-referrer tag, and a check that bad UTF-8 bytes are replaced. A new tests/test_starting.py checks the printed start line without opening a socket. None of them tests a library.
- Smell for the operator at merge: the run adds 309 lines of tests against a 300-line budget. All 13 breaks were caught, so there is no break smell.
- Untested edge, not a reason to reject: a run id made of non-ASCII digit characters such as '²' passes isdigit() in web.py but fails int(), so that request would crash instead of getting a 404.

## What changed

The 0.1.0 entry in CHANGELOG.md now describes the change: the `serve` command (`python -m workbench serve --factory <clone> [--token T]`), which serves on 127.0.0.1 and refuses any request without the right token, and reading a run's changes (recent runs newest first, a run's changed files as a folder tree, each file's before and after side by side in Monaco's diff editor, read-only; FR-1 to FR-8). Two lines were added for what the request did not name: there is no --port option (the system picks the port and the printed address carries it), and the token travels as a ?token= query parameter, kept from the CDN by no-referrer. Tests: 26 passed in 0.78s. The tests added 309 lines against a per-run budget of 300, so they are over it and were flagged as possibly not proportionate; none were removed. Coverage was not measured. The test files differ from the plan (tests/test_answers.py and tests/test_starting.py, not tests/test_refusals.py). docs/backlog.md and docs/runs/ were left alone. README.md and requirements/specification.md are in the diff but are outside this step's documentation paths, so they were not changed here.

## Smells

Measured by the factory and reported, never a reason a step went back: tidy them at merge or in a later tidy.

- write_tests (attempt 1), tests_within_budget: the tests added 309 lines; this codebase's budget for one run is 300, so they may not be proportionate

## What the factory measured

- The tests after the build, as the factory ran them (test, attempt 1): passed. The test command's last line: `26 passed in 0.78s`
- Lines of tests this run added: 309; the codebase's budget for one run: 300, so over it.
- Lines of tests this run removed or rewrote: 0; test files deleted: none. A test cut removes lines: none were cut only if this is 0.
- Smells found: write_tests (attempt 1), tests_within_budget: the tests added 309 lines; this codebase's budget for one run is 300, so they may not be proportionate
- Coverage: not measured on this codebase.

## The tests before and after the build

### Before the build

```text
FFFFFFFFFFFFFFFFFFFFFFFFFF                                               [100%]
=================================== FAILURES ===================================
_ test_a_request_that_cannot_be_answered_is_refused_or_not_found[/-403-body0] __

start = <function start.<locals>.start at 0x736c96813ed0>
factory = <conftest.FakeFactory object at 0x736c967d86e0>, target = '/'
status = 403, body = {'error': 'refused'}

    @pytest.mark.parametrize(("target", "status", "body"), [
        ("/", 403, REFUSED),
        ("/api/runs/7/file?path=app/greet.py", 403, REFUSED),
        ("/api/runs?token=", 403, REFUSED),
        ("/api/runs?token=s3cret&token=s3cret", 403, REFUSED),
        ("/api/runs?token=S3CRET", 403, REFUSED),
        ("/api/runs/99/files?token=s3cret", 404, NO_RUN_99),
        ("/api/runs/99/file?path=app/greet.py&token=s3cret", 404, NO_RUN_99),
        ("/api/runs/seven/files?token=s3cret", 404, NO_SUCH_PAGE),
        ("/api/nothing?token=s3cret", 404, NO_SUCH_PAGE),
        ("/api/runs/7/file?path=README.md&token=s3cret", 404, {"error": '"README.md" is not among run 7\'s changes'}),
        ("/api/runs/7/file?token=s3cret", 404, {"error": '"" is not among run 7\'s changes'}),
    ])
    def test_a_request_that_cannot_be_answered_is_refused_or_not_found(start, factory, target, status, body):
>       reply = start("s3cret").answer(target)
                ^^^^^^^^^^^^^^^

tests/test_answers.py:24: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

token = 's3cret'

    def start(token: str):
>       from workbench.factory import Factory
E       ModuleNotFoundError: No module named 'workbench.factory'

tests/conftest.py:69: ModuleNotFoundError
_ test_a_request_that_cannot_be_answered_is_refused_or_not_found[/api/runs/7/file?path=app/greet.py-403-body1] _

start = <function start.<locals>.start at 0x736c968280f0>
factory = <conftest.FakeFactory object at 0x736c967fdbd0>
target = '/api/runs/7/file?path=app/greet.py', status = 403
body = {'error': 'refused'}

    @pytest.mark.parametrize(("target", "status", "body"), [
        ("/", 403, REFUSED),
        ("/api/runs/7/file?path=app/greet.py", 403, REFUSED),
        ("/api/runs?token=", 403, REFUSED),
        ("/api/runs?token=s3cret&token=s3cret", 403, REFUSED),
        ("/api/runs?token=S3CRET", 403, REFUSED),
        ("/api/runs/99/files?token=s3cret", 404, NO_RUN_99),
        ("/api/runs/99/file?path=app/greet.py&token=s3cret", 404, NO_RUN_99),
        ("/api/runs/seven/files?token=s3cret", 404, NO_SUCH_PAGE),
        ("/api/nothing?token=s3cret", 404, NO_SUCH_PAGE),
        ("/api/runs/7/file?path=README.md&token=s3cret", 404, {"error": '"README.md" is not among run 7\'s changes'}),
        ("/api/runs/7/file?token=s3cret", 404, {"error": '"" is not among run 7\'s changes'}),
    ])
    def test_a_request_that_cannot_be_answered_is_refused_or_not_found(start, factory, target, status, body):
>       reply = start("s3cret").answer(target)
                ^^^^^^^^^^^^^^^

tests/test_answers.py:24: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

token = 's3cret'

    def start(token: str):
>       from workbench.factory import Factory
E       ModuleNotFoundError: No module named 'workbench.factory'

tests/conftest.py:69: ModuleNotFoundError
_ test_a_request_that_cannot_be_answered_is_refused_or_not_found[/api/runs?token=-403-body2] _

start = <function start.<locals>.start at 0x736c968289e0>
factory = <conftest.FakeFactory object at 0x736c967fe710>
target = '/api/runs?token=', status = 403, body = {'error': 'refused'}

    @pytest.mark.parametrize(("target", "status", "body"), [
        ("/", 403, REFUSED),
        ("/api/runs/7/file?path=app/greet.py", 403, REFUSED),
        ("/api/runs?token=", 403, REFUSED),
        ("/api/runs?token=s3cret&token=s3cret", 403, REFUSED),
        ("/api/runs?token=S3CRET", 403, REFUSED),
        ("/api/runs/99/files?token=s3cret", 404, NO_RUN_99),
        ("/api/runs/99/file?path=app/greet.py&token=s3cret", 404, NO_RUN_99),
        ("/api/runs/seven/files?token=s3cret", 404, NO_SUCH_PAGE),
        ("/api/nothing?token=s3cret", 404, NO_SUCH_PAGE),
        ("/api/runs/7/file?path=README.md&token=s3cret", 404, {"error": '"README.md" is not among run 7\'s changes'}),
        ("/api/runs/7/file?token=s3cret", 404, {"error": '"" is not among run 7\'s changes'}),
    ])
    def test_a_request_that_cannot_be_answered_is_refused_or_not_found(start, factory, target, status, body):
>       reply = start("s3cret").answer(target)
                ^^^^^^^^^^^^^^^

tests/test_answers.py:24: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

token = 's3cret'

    def start(token: str):
>       from workbench.factory import Factory
E       ModuleNotFoundError: No module named 'workbench.factory'

tests/conftest.py:69: ModuleNotFoundError
_ test_a_request_that_cannot_be_answered_is_refused_or_not_found[/api/runs?token=s3cret&token=s3cret-403-body3] _

start = <function start.<locals>.start at 0x736c96829380>
factory = <conftest.FakeFactory object at 0x736c966c68b0>
target = '/api/runs?token=s3cret&token=s3cret', status = 403
body = {'error': 'refused'}

    @pytest.mark.parametrize(("target", "status", "body"), [
        ("/", 403, REFUSED),
        ("/api/runs/7/file?path=app/greet.py", 403, REFUSED),
        ("/api/runs?token=", 403, REFUSED),
        ("/api/runs?token=s3cret&token=s3cret", 403, REFUSED),
        ("/api/runs?token=S3CRET", 403, REFUSED),
        ("/api/runs/99/files?token=s3cret", 404, NO_RUN_99),
        ("/api/runs/99/file?path=app/greet.py&token=s3cret", 404, NO_RUN_99),
        ("/api/runs/seven/files?token=s3cret", 404, NO_SUCH_PAGE),
        ("/api/nothing?token=s3cret", 404, NO_SUCH_PAGE),
        ("/api/runs/7/file?path=README.md&token=s3cret", 404, {"error": '"README.md" is not among run 7\'s changes'}),
        ("/api/runs/7/file?token=s3cret", 404, {"error": '"" is not among run 7\'s changes'}),
    ])
    def test_a_request_that_cannot_be_answered_is_refused_or_not_found(start, factory, target, status, body):
>       reply = start("s3cret").answer(target)
                ^^^^^^^^^^^^^^^

tests/test_answers.py:24: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

token = 's3cret'

    def start(token: str):
>       from workbench.factory import Factory
E       ModuleNotFoundError: No module named 'workbench.factory'

tests/conftest.py:69: ModuleNotFoundError
_ test_a_request_that_cannot_be_answered_is_refused_or_not_found[/api/runs?token=S3CRET-403-body4] _

start = <function start.<locals>.start at 0x736c968296f0
… 484 lines left out …
 _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 
tests/test_reading_a_runs_changes.py:35: in _started
    ctx["app"] = start(token)
                 ^^^^^^^^^^^^
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

token = 's3cret'

    def start(token: str):
>       from workbench.factory import Factory
E       ModuleNotFoundError: No module named 'workbench.factory'

tests/conftest.py:69: ModuleNotFoundError
_ test_only_the_operators_own_browser_with_the_token_is_answered[the run list-without a token] _

fixturefunc = <function _started at 0x736c96814ca0>
request = <FixtureRequest for <Function test_only_the_operators_own_browser_with_the_token_is_answered[the run list-without a token]>>
kwargs = {'token': 's3cret', 'ctx': {}, 'start': <function start.<locals>.start at 0x736c96828300>}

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
tests/test_reading_a_runs_changes.py:35: in _started
    ctx["app"] = start(token)
                 ^^^^^^^^^^^^
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

token = 's3cret'

    def start(token: str):
>       from workbench.factory import Factory
E       ModuleNotFoundError: No module named 'workbench.factory'

tests/conftest.py:69: ModuleNotFoundError
_ test_only_the_operators_own_browser_with_the_token_is_answered[the run list-with the token "guess"] _

fixturefunc = <function _started at 0x736c96814ca0>
request = <FixtureRequest for <Function test_only_the_operators_own_browser_with_the_token_is_answered[the run list-with the token "guess"]>>
kwargs = {'token': 's3cret', 'ctx': {}, 'start': <function start.<locals>.start at 0x736c96812f00>}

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
tests/test_reading_a_runs_changes.py:35: in _started
    ctx["app"] = start(token)
                 ^^^^^^^^^^^^
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

token = 's3cret'

    def start(token: str):
>       from workbench.factory import Factory
E       ModuleNotFoundError: No module named 'workbench.factory'

tests/conftest.py:69: ModuleNotFoundError
_ test_only_the_operators_own_browser_with_the_token_is_answered[run 7's files-without a token] _

fixturefunc = <function _started at 0x736c96814ca0>
request = <FixtureRequest for <Function test_only_the_operators_own_browser_with_the_token_is_answered[run 7's files-without a token]>>
kwargs = {'token': 's3cret', 'ctx': {}, 'start': <function start.<locals>.start at 0x736c968122a0>}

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
tests/test_reading_a_runs_changes.py:35: in _started
    ctx["app"] = start(token)
                 ^^^^^^^^^^^^
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

token = 's3cret'

    def start(token: str):
>       from workbench.factory import Factory
E       ModuleNotFoundError: No module named 'workbench.factory'

tests/conftest.py:69: ModuleNotFoundError
_______________ test_the_workbench_listens_on_this_machine_only ________________

fixturefunc = <function _started at 0x736c96814ca0>
request = <FixtureRequest for <Function test_the_workbench_listens_on_this_machine_only>>
kwargs = {'token': 's3cret', 'ctx': {}, 'start': <function start.<locals>.start at 0x736c96811b10>}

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
tests/test_reading_a_runs_changes.py:35: in _started
    ctx["app"] = start(token)
                 ^^^^^^^^^^^^
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

token = 's3cret'

    def start(token: str):
>       from workbench.factory import Factory
E       ModuleNotFoundError: No module named 'workbench.factory'

tests/conftest.py:69: ModuleNotFoundError
________________________ test_reviewing_changes_nothing ________________________

fixturefunc = <function _started at 0x736c96814ca0>
request = <FixtureRequest for <Function test_reviewing_changes_nothing>>
kwargs = {'token': 's3cret', 'ctx': {}, 'start': <function start.<locals>.start at 0x736c968117a0>}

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
tests/test_reading_a_runs_changes.py:35: in _started
    ctx["app"] = start(token)
                 ^^^^^^^^^^^^
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

token = 's3cret'

    def start(token: str):
>       from workbench.factory import Factory
E       ModuleNotFoundError: No module named 'workbench.factory'

tests/conftest.py:69: ModuleNotFoundError
_________ test_the_token_is_the_one_given_or_else_fresh_at_each_start __________

tmp_path = PosixPath('/tmp/pytest-of-twillis/pytest-0/test_the_token_is_the_one_give0')

    def test_the_token_is_the_one_given_or_else_fresh_at_each_start(tmp_path):
>       from workbench.cli import prepare
E       ModuleNotFoundError: No module named 'workbench.cli'

tests/test_starting.py:5: ModuleNotFoundError
______ test_starting_prints_the_address_with_the_bound_port_and_the_token ______

tmp_path = PosixPath('/tmp/pytest-of-twillis/pytest-0/test_starting_prints_the_addre0')
monkeypatch = <_pytest.monkeypatch.MonkeyPatch object at 0x736c96864c30>
capsys = <_pytest.capture.CaptureFixture object at 0x736c96a3fb60>

    def test_starting_prints_the_address_with_the_bound_port_and_the_token(tmp_path, monkeypatch, capsys):
>       from workbench import cli, web
E       ImportError: cannot import name 'cli' from 'workbench' (/home/twillis/.tomfactory/workspaces/245/workbench/__init__.py)

tests/test_starting.py:16: ImportError
=========================== short test summary info ============================
FAILED tests/test_answers.py::test_a_request_that_cannot_be_answered_is_refused_or_not_found[/-403-body0]
FAILED tests/test_answers.py::test_a_request_that_cannot_be_answered_is_refused_or_not_found[/api/runs/7/file?path=app/greet.py-403-body1]
FAILED tests/test_answers.py::test_a_request_that_cannot_be_answered_is_refused_or_not_found[/api/runs?token=-403-body2]
FAILED tests/test_answers.py::test_a_request_that_cannot_be_answered_is_refused_or_not_found[/api/runs?token=s3cret&token=s3cret-403-body3]
FAILED tests/test_answers.py::test_a_request_that_cannot_be_answered_is_refused_or_not_found[/api/runs?token=S3CRET-403-body4]
FAILED tests/test_answers.py::test_a_request_that_cannot_be_answered_is_refused_or_not_found[/api/runs/99/files?token=s3cret-404-body5]
FAILED tests/test_answers.py::test_a_request_that_cannot_be_answered_is_refused_or_not_found[/api/runs/99/file?path=app/greet.py&token=s3cret-404-body6]
FAILED tests/test_answers.py::test_a_request_that_cannot_be_answered_is_refused_or_not_found[/api/runs/seven/files?token=s3cret-404-body7]
FAILED tests/test_answers.py::test_a_request_that_cannot_be_answered_is_refused_or_not_found[/api/nothing?token=s3cret-404-body8]
FAILED tests/test_answers.py::test_a_request_that_cannot_be_answered_is_refused_or_not_found[/api/runs/7/file?path=README.md&token=s3cret-404-body9]
FAILED tests/test_answers.py::test_a_request_that_cannot_be_answered_is_refused_or_not_found[/api/runs/7/file?token=s3cret-404-body10]
FAILED tests/test_answers.py::test_the_page_loads_the_pinned_monaco_and_passes_its_address_to_no_other_site
FAILED tests/test_answers.py::test_a_file_that_is_not_utf8_is_shown_with_its_bad_bytes_replaced
FAILED tests/test_reading_a_runs_changes.py::test_the_page_lists_the_factorys_runs_newest_first
FAILED tests/test_reading_a_runs_changes.py::test_choosing_a_run_shows_the_files_it_changed_as_a_folder_tree
FAILED tests/test_reading_a_runs_changes.py::test_choosing_a_file_shows_it_before_and_after_the_run_side_by_side
FAILED tests/test_reading_a_runs_changes.py::test_an_added_or_deleted_file_has_nothing_on_one_side[app/farewell.py-before]
FAILED tests/test_reading_a_runs_changes.py::test_an_added_or_deleted_file_has_nothing_on_one_side[app/old.py-after]
FAILED tests/test_reading_a_runs_changes.py::test_a_run_whose_branch_is_gone_says_so
FAILED tests/test_reading_a_runs_changes.py::test_only_the_operators_own_browser_with_the_token_is_answered[the run list-without a token]
FAILED tests/test_reading_a_runs_changes.py::test_only_the_operators_own_browser_with_the_token_is_answered[the run list-with the token "guess"]
FAILED tests/test_reading_a_runs_changes.py::test_only_the_operators_own_browser_with_the_token_is_answered[run 7's files-without a token]
FAILED tests/test_reading_a_runs_changes.py::test_the_workbench_listens_on_this_machine_only
FAILED tests/test_reading_a_runs_changes.py::test_reviewing_changes_nothing
FAILED tests/test_starting.py::test_the_token_is_the_one_given_or_else_fresh_at_each_start
FAILED tests/test_starting.py::test_starting_prints_the_address_with_the_bound_port_and_the_token
26 failed in 0.94s
```

### After the build

```text
..........................                                               [100%]
26 passed in 0.78s
```

## Time and cost

| Step | Attempt | Model | Outcome | Minutes | Cost |
|------|---------|-------|---------|---------|------|
| plan | 1 | standard | passed | 3.0 | $0.50 |
| baseline | 1 | - | passed | 0.0 | $0.00 |
| write_tests | 1 | standard | passed | 4.8 | $1.39 |
| red | 1 | - | passed | 0.0 | $0.00 |
| build | 1 | standard | passed | 1.6 | $0.63 |
| test | 1 | - | passed | 0.0 | $0.00 |
| propose_breaks | 1 | standard | passed | 0.9 | $0.36 |
| try_breaks | 1 | - | passed | 0.3 | $0.00 |
| architecture_review | 1 | standard | passed | 0.8 | $0.47 |
| document | 1 | light | passed | 0.2 | $0.01 |
| review | 1 | standard | check | 0.8 | $0.34 |

Total: 12.6 minutes of steps, $3.71.
Waiting for the operator, and between steps: 1.9 minutes.

## Commits on the run's branch

- `9fafd55 Plan: reading a run's changes (the workbench's first slice)`
- `e2b9695 Tests: Pytest-bdd glue for every scenario in…`
- `75f5a66 Build: Built the first slice to the approved plan: Factory, Codebase…`
- `43215e7 Backlog: A cleanly layered first slice: the factory's JSON format, git…`
- `442b18e Docs: The 0.1.0 entry in CHANGELOG.md now describes the change: the…`
