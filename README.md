# tomfactory

A small software factory you run on your own machine, so you can work *near* the loop instead of *in* it.

You tell it what you want, in plain words, in your browser. Its coordinator talks it through with you, and the agents
ask a few short questions where your answer matters. Then they propose a plan. You agree to it, then approve it. From
there it works on its own: it writes failing tests, builds until they pass, tries to break its own work to check the
tests, has an architect look it over, documents the change and reviews the result. Then it tells you it has finished.
You are not needed in between. Merging and pushing stay yours.

This is a proof of concept. It is meant to be read, used, and changed.

**It runs on Linux only.** It runs each codebase's tests contained, with
[bubblewrap](https://github.com/containers/bubblewrap), which exists only on Linux, and without containment it
refuses to run them. It has not been run on macOS or Windows.

## Start here

You need, on Linux:

- [uv](https://docs.astral.sh/uv/) (`curl -LsSf https://astral.sh/uv/install.sh | sh`) and git;
- [Claude Code](https://docs.claude.com/en/docs/claude-code), signed in: the agents run on your Claude subscription,
  with no API key;
- bubblewrap: `sudo apt install bubblewrap`.

Then:

```bash
git clone https://github.com/twillis/tomfactory.git
cd tomfactory
uv tool install --editable .        # puts `tomfactory` on your PATH
uv run python -m factory doctor     # checks git, the agent, containment and its home
cd ~/projects                       # wherever your code lives: not this clone
tomfactory --web                    # opens the workbench in your browser
```

That is all the terminal you need. Start it from the folder your code lives in, or from the codebase you want built:
the coordinator works from there. The workbench (`tomfactory-workbench`, installed with tomfactory) opens in your
browser. Talk to the coordinator in the right-hand pane: say what you want built, and where. If there is no codebase
yet, it makes one with you.

## What happens next

1. **You ask.** In the coordinator pane, in your own words: "a page that shows a greeting from the database".
2. **The agents ask back.** An analyst, a planner, an architect and a plan check read your ask and the codebase. The
   coordinator answers what it can find out itself, by measuring, and brings you only the choices that are yours,
   one at a time ("which web framework, if any?").
3. **You agree to a plan, then approve it.** The coordinator explains the plan in plain words, with its cost
   estimate. Agreeing settles the plan; approving starts the build. Nothing is built before you approve.
4. **It builds on its own.** Tests first, which must fail; then the code, until they pass; then it breaks its own code
   on purpose, to prove the tests notice; then an architect's review, the docs and a final review. Every agent's
   tests and code run contained.
5. **It looks back.** Every run ends with a retro: the agents say what went well, what cost the most and what
   should change, in the codebase's `docs/retros/`. Along the way the architect records what it would improve but
   was not asked for in the codebase's `docs/backlog.md`, so nothing it noticed is lost and the run stays on what you
   asked.
6. **You review it.** The coordinator checks the result and tells you what was built, what it cost, what the retro
   found and what went to the backlog. The work waits on its own branch until you say to merge it. Your next request
   often comes from the backlog: ask the coordinator what is in it.

The left of the page shows every codebase and its runs: choose a run to read its story, the plan and how it was
settled, every step, and the files it changed. A typical run takes 10 to 40 minutes of agent time and costs $2 to $10
of your subscription's usage.

## What it has been run on

Mostly Python with pytest, itself included, over more than 250 runs; a C++ codebase over many runs; and a
TypeScript web app with a database, built from an empty folder, entirely from the browser (2026-12-18). A codebase
names its own commands for setup and tests in `.factory.toml`, and the factory reads JUnit XML, which nearly every
test runner writes. Two checks, coverage and cognitive complexity, read Python's tools only, and are off elsewhere.

## How it was built, and why

Most "agentic" setups let the agent decide what happens next. This one does not. **Agents propose; code disposes.** A
plain Python program owns the order of steps, runs the tests itself and checks every result; the agents have no
shell. It was built specification first, held to a written constitution (every requirement has a test that fails
before it is built), and it has built most of its own later changes, the workbench included. About 7,800 lines of
Python for the factory and 2,900 for the workbench, with 1,400 tests. The story is told in the
[manual](docs/manual.md#how-this-was-built-and-why).

## Learn more

- [The manual](docs/manual.md): the commands (if you would rather work in a terminal or in Claude Code), every step
  of a run, the settings a codebase can choose, and how the factory is kept.
- [The workbench](docs/workbench.md): the browser page.
- `specs/`: the requirements, with the operator's rulings and the change records.
- `docs/backlog.md`: what is next.
- [What this proof of concept does not protect you from](docs/manual.md#what-this-proof-of-concept-does-not-protect-you-from).
