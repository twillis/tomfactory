# Changelog

## Unreleased

- **Reopening the page (WB-2).** The operator can reload the workbench page, or open its bare address in a new tab of
  the same browser, and still see the runs, including a run they started from the browser. Before, a reload asked for
  `/` with no token, and was refused.
  - **The cookie.** When the page is opened with the query token, the reply sets a cookie named `workbench-<port>`,
    holding the token percent-encoded: `HttpOnly; SameSite=Strict; Path=/`, with no expiry. The token check accepts
    the cookie as it accepts the query token, but only on requests the browser marks `Sec-Fetch-Site: same-origin` or
    `none` (the page's own requests, a reload, an address typed or a new tab). Another port on 127.0.0.1 is `same-site`
    and is refused, because the browser sends the cookie to every port there.
  - The address bar still never shows the token. The page no longer keeps or sends it: its requests carry the cookie.
  - A workbench started again with a new token refuses the old cookie; its operator needs the new address.
  - Two workbenches in one browser each keep their own cookie, since its name carries the port.
  - A browser that sends no `Sec-Fetch-Site` (Firefox before 90, Safari before 16.4) is refused on the cookie and must
    use the address with the token, as before.
  - Where it lives: `App.answer` (new `kept` and `fetch_site` arguments), `App._has_token`, `_token_in_query`,
    `_token_in_cookie`, `_is_token`, `_page` and `Reply.keep` in `workbench/web.py`; `_cookie` (the cookie is read by
    hand, not with `SimpleCookie`), `WorkbenchServer.cookie_name`, `Handler._answer` and `Handler._send` in
    `workbench/web.py`; the page's `token` constant is gone from `workbench/page.html`, and its `ask`, `EventSource`
    and message `fetch` send no token. The specification's WB-2 is rewritten, WB-8 and WB-13 are amended, and
    "Reopening the page" is a new heading that points at WB-2.
  - To see it: `pytest tests/workbench/test_reopening_the_page.py tests/workbench/test_answers.py`. The browser tests
    need `uv run python tests/set_up_page_tests.py` once, as for the other page tests.
  - Measured by the run's tests, after the build (test, attempt 1): `1502 passed, 67 skipped, 5 deselected, 2 warnings
    in 443.77s (0:07:23)`. This run adds 279 lines of tests, within the budget of 300, and removes or rewrites 21; no
    test file is deleted. Smells: the approved plan had two lines of its scenario 4 (the title and one step) longer than 120
    characters; the feature file was reworded on main before approval. Coverage is not measured on this codebase.
  - Not done here, and in `docs/backlog.md`: the query name `token` is still spelled in `workbench/cli.py` and in
    `App._token_in_query`, and the cookie's name in `WorkbenchServer.__init__`; the cookie is session-only, with no
    `Max-Age`; a reload from a tab first reached from another site is not yet measured in Chromium.

- **Reading and arranging the page (WB-33 to WB-38, WB-15, WB-21, WB-25, WB-26, amended).** Four things the operator
  asked for on 2026-12-20, on a large codebase.
  - **Panes arrange (WB-33, WB-34).** Each side pane is normal, maximised or collapsed; the centre is normal or
    maximised and never collapses. A collapsed pane leaves a rail with its name (`Runs`, `Coordinator`; the centre's
    is `Main`) that brings it back. Maximised, one pane fills the page but for a rail for each other. Nothing is
    dragged. The arrangement is kept under `workbench.arrangement` in the browser; a value that is not JSON, not an
    object, names an unknown state, collapses the centre or maximises two panes is ignored, and the panes open normal.
  - **Folders fold (WB-35).** Each folder of the files tree folds and opens when chosen. A codebase's start folded; a
    run's changed files start open.
  - **The coordinator's replies are rendered (WB-37).** Each reply, and the reply being written, is markdown with a
    Source toggle, and its source wraps. The reply being written is rendered as its pieces arrive, at most once a
    frame. Nothing in a reply runs in the page. This is the 2026-12-17 ruling, which the conversation had missed.
  - **The working line (WB-36).** While a reply is unfinished the conversation says `The coordinator is working…`.
    It is set from the connection's `replying` and the operator's entry, and cleared by a `reply` or `ended` entry.
  - **A run's cost (WB-38).** `run.cost_usd` in the story is the sum of its steps' costs that are recorded; it is null,
    and not shown, when no step has one. It is the first fact, `Cost`, or `Cost so far` while the run is going.
  - Where it lives: `Story.cost_usd` in `workbench/story.py` (its docstring names `costs` in `factory/operations.py`,
    which says the same, with no code change there); `_story_json` in `workbench/web.py`; in `workbench/page.html`,
    `setMarkdown`, `drawReply`, `drawFolder`, `showWorking`, `listenToConversation`, `applyArrangement`, `arrange`,
    `chooseRail` and `runFacts`; the `.pane` class is now `.centre-view`, and the centre's list `PANES` is `VIEWS`.
    The specification's WB-15, WB-21, WB-25 and WB-26 are amended, and WB-33 to WB-38 are new under "Reading and
    arranging the page".
  - To see it: `uv run python tests/set_up_page_tests.py` once (a headless Chromium and the page's libraries), then
    `pytest tests/workbench/test_arranging_the_page.py tests/workbench/test_folding_a_codebases_files.py
    tests/workbench/test_reading_the_coordinators_replies.py tests/workbench/test_a_runs_cost_at_a_glance.py`.
  - Measured by the run's tests, after the build (test, attempt 1): `1477 passed, 67 skipped, 5 deselected, 2 warnings
    in 424.07s (0:07:04)`. This run adds 520 lines of tests, over the codebase's budget of 300, and removes or rewrites
    18; no test file is deleted. Smells the factory recorded: `tests_within_budget` (write_tests, attempt 2), and
    `lines_within_length` on `specs/workbench/specification.md:345`, a line of 208 characters (build, attempt 1).
    Coverage is not measured on this codebase.
  - Not done here, and in `docs/backlog.md`: clickable choices in the conversation (the next run; `drawReply` is its
    hook); dragging to resize; Monaco offline, so the page's tests run without Monaco's loader, which is refused.

- **A first look: an empty factory, runs appearing, and what a waiting run waits for (WB-3, WB-6, WB-17, WB-21,
  WB-31, WB-32).** Three things the operator meets in the browser on a fresh install.
  - **An empty factory opens cleanly.** A factory that has never run has no database, and `status` and `codebases`
    refuse to read it (FR-146). The workbench reads that refusal as no runs and no codebases: `/api/runs` and
    `/api/codebases` answer 200 with empty lists, and the run list says `The factory has no runs yet. Ask the
    coordinator to start one.` Any other failure is still a server error. The factory is not changed. A codebase's
    runs, files and file keep their 404s (WB-32).
  - **A run the coordinator starts appears without a reload.** The run list and the codebases are read again every
    10 seconds, so a new run shows within 30 (WB-21). Nothing else is read again: a chosen run's story, files and step
    stay as they are. A refresh is skipped while the last one's reads are still out, and a reply with an error leaves
    either list as it was drawn.
  - **A waiting run's badge says what it waits for.** Each run in `/api/runs` and a codebase's runs gives `waiting`
    and `stands`. A run waiting for answers, agreement or approval reads "waiting for answers", "waiting for agreement"
    or "waiting for approval"; a paused dialogue reads "paused". Any other run keeps its outcome or state (WB-3).
  - Where it lives: `_refusal`, `_is_no_database` and `Factory._listing` in `workbench/factory.py` (WB-6's refusal
    matching now lives there, in one place); `Run.stands` in `workbench/factory.py`; `_run_json` in `workbench/web.py`;
    `runBadge`, `showRuns`, `showCodebases` and `refreshLists` in `workbench/page.html`. The specification's WB-3, WB-6,
    WB-16, WB-17, WB-21 and WB-31 are amended, and WB-32 is new under "A first look".
  - To see it: `pytest tests/workbench/test_a_first_look.py tests/workbench/test_runs.py`.
  - Measured by the run's tests, after the build (attempt 2): `1365 passed, 67 skipped, 5 deselected, 1 warning in
    355.43s (0:05:55)`. This run adds 238 lines of tests, within the budget of 300, and removes or rewrites 6; no test
    file is deleted. Smells: none recorded. Coverage is not measured on this codebase.
  - Not done here, and in `docs/backlog.md`:
    - On a factory with no database, a run's story, files or step gets a server error rather than WB-6's 404, because
      `show` gets the same refusal; the test fake hides this.
    - `/api/costs` on a factory with no database is still a server error, so the Costs page does not say it has no
      costs yet.
    - The page refreshes the lists while its tab is hidden, and redraws both even when nothing changed.
    - A non-JSON server error makes a refresh log an unhandled rejection each tick, because `ask` reads the reply as
      JSON whatever its status.
    - `storyBadge` still says "waiting" where the run list says what the run waits for.

- **A codebase's runs (WB-31).** Each codebase in the left column has a Runs link. It lists every run the factory holds
  on that codebase, newest first, each with its number, the first line of what it was asked, its outcome or state, and
  the UTC day it began. Choosing a run opens it as the run list does. The page reads
  `GET /api/codebases/runs?codebase=<path>`, which runs `status --target <path> --json --read-only` (FR-190). A codebase
  the factory holds no run on, or a value that is not an absolute path, gets 404
  `the factory holds no run on the codebase "<value>"`, and the factory is not asked. To see it:
  `pytest tests/workbench/test_reading_a_codebases_runs.py`.
- **The left column lists every codebase the factory holds a run on (WB-17, amended).** It was built from the newest 10
  runs; it is now read with `codebases --json --read-only` (FR-191), so a codebase whose runs are all older is listed.
  WB-7 names that command, and `status --target` (WB-31).
- **Older runs open (WB-4 to WB-7, WB-24, WB-27, amended).** A run's story, steps and files are read by `show <id>`,
  which gives its codebase, branch and base commit, so any run the factory holds opens by its id. Before, a run had to be
  among the newest 10. WB-6's 404 is now `the factory holds no run <id>`, given only when `show` refuses the id. The
  story and steps run one command, not two. The newest-10 run list (WB-3) is unchanged.
- **A run's day is the UTC day it began (WB-29, WB-31).** `/api/costs` and a codebase's runs convert `created_at` to UTC
  before taking the day. Nothing visible changes for the factory's `Z` timestamps; a timestamp with an offset now gives
  its UTC day.

- A Costs entry at the top of the left column shows what each run cost, by codebase: the median cost per run and per
  100 lines of code over the newest 10 accepted runs, against the 10 before them, then a table per codebase with each
  run's phases, lines changed and questions answered. Choosing a run opens its story. The costs are read by running
  the factory's `costs --json --read-only` command (WB-7 now names it), once for each `GET /api/costs`, which the
  workbench builds itself (WB-28 to WB-30).
- Talking to the coordinator from the page: the right-hand pane is a conversation with the factory's coordinator, a
  Claude Code session the workbench starts at the first message and keeps running. Replies stream in as they are
  written, with their cost, and tool errors are shown as not done. The conversation is kept in `--home` (default
  `~/.tomfactory/workbench/`), so it survives a restart. (WB-9 to WB-15)
- A second workbench on the same `--home` is refused a message rather than starting a second coordinator, which
  would lose turns; it is held by the lock `coordinator.lock` (WB-10, WB-13).
- The JSON API is written in the specification (WB-16): every route, its answer and the error shape.
- WB-7 amended: the workbench still changes nothing itself, but it starts the coordinator, which acts with the
  operator's own Claude Code settings and permissions; anything they do not allow is refused, not asked.
- Reading the codebases the factory's runs worked on, file by file, as last committed, in the same page and Monaco
  area as a run's diff (WB-17 to WB-19, WB-21).
- Lines selected in a codebase's file are named to the coordinator with the next message (WB-20).
- A coordinator that ends before finishing its reply is said to have ended. The next message starts it again on the
  same session (WB-22).
- `tomfactory-workbench serve …`: the command, named in `pyproject.toml`, takes the same arguments as
  `python -m workbench serve …`, which still works. Install it once with `uv tool install --editable .`.
- `--open`: once the page is listening, its address, token included, is handed to the browser. The address is printed
  either way (WB-23, WB-7).
- Reading a run's story: choosing a run shows, beside its files, what was asked, each plan version and how it was
  settled, the questions and answers, each step's tries with time, cost and smells, and how it ended or what it waits
  for, read from the factory's own record without its prompts (WB-24 to WB-26).
- Reading a run's steps: the story shows the run's facts (target, branch, kind, attempt limit, started, how long it
  took), its stages grouped as planning, waiting on you, building and reviewing, coloured by state, and every check on
  every step. Choosing a step opens it in a Step tab with what its agent was asked, folded by section, and what it
  produced (WB-24 to WB-27).

## 0.1.0

- `python -m workbench serve --factory <clone> [--token T]`: a page on 127.0.0.1, answered only with its token.
- Reading a run's changes: the factory's recent runs, newest first; a chosen run's changed files as a folder tree;
  each file before and after the run, side by side in Monaco's diff editor. Read-only. (WB-1 to WB-8)
- No `--port` option: the system picks the port, and the printed address carries it.
- The token travels in the address as `?token=`; the page and the replies send `no-referrer`, so it does not reach the CDN.
