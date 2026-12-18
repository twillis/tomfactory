# Changelog

## Unreleased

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
