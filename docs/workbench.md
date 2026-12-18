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

The right-hand pane talks to the factory's coordinator, which the workbench starts with the operator's own Claude Code
settings; the conversation is kept in `--home` (`~/.tomfactory/workbench/` by default).

The left pane lists every codebase the factory holds a run on, to read file by file as last committed, and lines
selected there are named to the coordinator with the next message. Each codebase has a Runs link: it lists every run
the factory holds on that codebase, newest first, each with what it was asked, its outcome or state, and the day it
began. Choosing a run there opens it as the run list does (WB-31).

Choosing a run also shows its story: what was asked, the plan and how it was settled, the questions and answers, each
step, and how it ended. The story also shows the run's facts, its stages and every check on every step; choosing a
step shows what its agent was asked and what it produced.

A run opens by its id however old it is. Its story, steps and files are read for any run the factory holds, not only
the newest 10 that the run list shows (WB-3, WB-4, WB-24).

The Costs entry shows what each run cost, by codebase, with each codebase's median cost over its recent accepted runs
against the runs before them.

See `specs/workbench/specification.md` (WB-1 to WB-31).
