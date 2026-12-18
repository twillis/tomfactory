# Rulings

The operator's decisions for the workbench. Each line: date, the ruling, his words or the option he picked.

## The product

- **2026-12-16** — What it is, in his words: "a url for the viewer on screen where i can chat with the coordinator, a
  place to go see the artifacts, and a place to see the files and the changes for a run. and also a folder tree view so
  I can read the code base in question so I can chat with the coordinator about the code as im reviewing it and the
  coordinator can answer questions and schedule changes." Built a slice at a time; the first is reading a run's
  changes (`features/reading-a-runs-changes.feature`).
- **2026-12-16** — A repository of its own, not inside the factory or the viewer (his "A"); named
  `tomfactory-workbench` (his "A"). Launched later by `tomfactory --web`.
- **2026-12-16** — "Schedule changes": "either backlog or scheduled run probably on a case by case basis". The
  coordinator proposes a backlog entry or a factory run; the operator accepts it. Code never changes outside a run.
- **2026-12-16** — The coordinator sits behind a protocol the workbench owns: "since we would own the protocol, you
  really cant say something is impossible." The page is one client; a phone client may come later.

- **2026-12-17** — Markdown is shown rendered by default: "Also rendering md by default bc the source doesn't wrap
  lines". Wherever the page shows markdown (a codebase's `.md` files, a run's request and plans), it is rendered, with
  the source a toggle away; raw source and diffs wrap long lines.
- **2026-12-17** — The page should be pleasant to read: "Styling is bugging me". Short names, panes that scroll on their
  own, room for the diff, and a clear hierarchy (run 251).
- **2026-12-17** — The viewer's run details come in: "The viewer also had great details on the runs I would love to
  have in there". The operator chose (A): the run's facts and pipeline, every check on every step, and a step's
  drill-down, one run at a time. Costs and the board are later slices.
- **2026-12-17** — Stage states, measured: exactly `engine.STAGE_STATES = ("done", "current", "to-come", "failed",
  "skipped")`. `done` is coloured good, `current` going (the accent), `failed` bad. `to-come` and `skipped` are
  neutral and muted. Any other state is neutral and shown as given.
- **2026-12-17** — The viewer's costs page comes in, after its run details (runs 253, 254). The operator chose that the
  factory gain a command for it rather than the workbench read the factory's database: `factory costs --json
  --read-only` (the factory's FR-189).

## How it is tested

- **2026-12-16** — Don't test the libraries it depends on: "let's not get into the habit of testing library apis that
  we depend on. Assume it works." Tests check the workbench's own behaviour: what it asks a library for and what it
  does with the answer, never that git, Monaco or the standard library do their jobs.

## The coordinator

- **2026-12-17** — The workbench owns the coordinator (his "A"). Measured first: two live programs driving one Claude
  Code session lose turns (one never sees the other's, and the session carries on from whichever wrote last), and
  Remote Control needs a live interactive session. So the workbench keeps one long-lived coordinator session and every
  client, the page first and a phone client later, talks to it through the workbench's own protocol. Remote Control
  stays for the operator's other Claude Code sessions.
- **2026-12-17** — The coordinator does not ask the operator to approve its tools: "i would rather not have to approve
  tool use everytime things are asked for the coordinator". It runs in Claude Code's auto mode, so routine actions run
  and risky ones are blocked and shown, never asked. Measured first: with nobody to ask, a `git show` and the
  factory's `status` were both refused by default and both ran in auto mode, at the same cost. Approving tools from
  the page is dropped from the backlog. Pushing and merging stay the operator's, through the conversation.
