# The workbench

One page for reviewing the factory's runs: their changes, their story and steps, what they cost, the codebases, and
the coordinator. Built by the factory, one request at a time, in its own repository until 2026-12-18, when it joined
tomfactory (`workbench/`, its tests in `tests/workbench/`, its scenarios in `features/`, its specification in
`specs/workbench/`). Its history before then is in `docs/workbench-changelog.md`.

## Running it

It is installed with tomfactory, from tomfactory's clone, which installs both commands:

```
uv tool install --editable .
```

`tomfactory --web` opens it for that clone. Or, directly:

```
tomfactory-workbench serve --factory <path to a tomfactory clone> [--token T] [--home <folder>] [--open]
```

`python -m workbench serve …` still works, and does the same.

It serves on this machine only and prints the page's address with its token:

```
The workbench is at http://127.0.0.1:<port>/?token=<token>
```

`--open` also opens the page in the browser.

The token is fresh at each start unless `--token` gives one.

Reloading the page, or opening its address again in the same browser (the bare address, without the token, in a new
tab), keeps it open. The browser keeps the token in a cookie for that workbench's port, which the page's scripts cannot
read, and sends it with the page's requests. The cookie usually lasts until the browser is closed (a browser set to
continue where it left off may keep it longer). A workbench started again with a new token needs its new address. A
browser that sends no `Sec-Fetch-Site` header needs the address with the token every time (WB-2).

The right-hand pane talks to the factory's coordinator, which the workbench starts with the operator's own Claude Code
settings; the conversation is kept in `--home` (`~/.tomfactory/workbench/` by default).

The left pane lists every codebase the factory holds a run on, to read file by file as last committed, and lines
selected there are named to the coordinator with the next message. Each codebase has a Runs link: it lists every run
the factory holds on that codebase, newest first, each with what it was asked, its outcome or state, and the day it
began. Choosing a run there opens it as the run list does (WB-31).

Choosing a run also shows its story: what was asked, the plan and how it was settled, the questions and answers, each
step, and how it ended. The story also shows the run's facts, its stages and every check on every step; choosing a
step shows what its agent was asked and what it produced. The first of the facts is what the run has cost: `Cost`
once it has ended, `Cost so far` while it is going, and left out when no step has a cost. It is the sum of the steps'
costs, the same rule as the factory's `costs` total, which sums only the priced steps, so the two never disagree.

The three panes are the runs and files on the left, the centre (the story, a diff, a file or the Costs entry) and the
coordinator on the right. A side pane can be maximised, which gives it the page but for a rail for each other pane,
or collapsed to a rail with its name (`Runs`, `Coordinator`), which brings it back when chosen. The centre can be
maximised but not collapsed; its rail is named `Main`. Choosing a rail ends any maximised pane. There is no dragging.
The page keeps its arrangement in the browser, under `workbench.arrangement`, and ignores a stored value it does not
trust. Each folder in the files tree folds and opens when chosen: a codebase's folders start folded, and a run's
changed files start open.

The coordinator's replies are rendered as markdown, with a Source toggle for the raw text, whose lines wrap. The reply
being written is rendered as its pieces arrive. While the coordinator works on a reply, the conversation says
`The coordinator is working…`, including after the page is reopened. Nothing in a reply runs in the page.

To see the panes, folders and replies: `uv run python tests/set_up_page_tests.py` once, then
`pytest tests/workbench/test_arranging_the_page.py tests/workbench/test_folding_a_codebases_files.py
tests/workbench/test_reading_the_coordinators_replies.py tests/workbench/test_a_runs_cost_at_a_glance.py`.

A run opens by its id however old it is. Its story, steps and files are read for any run the factory holds, not only
the newest 10 that the run list shows (WB-3, WB-4, WB-24).

The Costs entry shows what each run cost, by codebase, with each codebase's median cost over its recent accepted runs
against the runs before them.

See `specs/workbench/specification.md` (WB-1 to WB-38).
