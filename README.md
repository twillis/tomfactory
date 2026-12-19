# tomfactory

A small software factory you run on your own machine, so you can work *near* the loop instead of *in* it.

Tell it what you want built, in plain words. It asks you a few questions, writes what you want as scenarios you can
read, shows you a plan, and once you approve, it builds the change on its own: tests first, then the code, reviewed and
documented. You come back to a finished branch.

## Start

Install it once:

```bash
git clone https://github.com/twillis/tomfactory.git
cd tomfactory && ./install.sh
```

The installer goes one step at a time: for each it says what it does and why, and asks before doing it. Answer `a` to
let it do the rest without asking, or run `./install.sh -y` to skip the questions altogether. It puts the
`tomfactory`, `tomfactory-workbench` and `factory` commands on your PATH, adds `/factory` to Claude Code, makes a
file for your own rules, and checks that everything works. It never runs `sudo`: what it cannot install, it names,
with the command to install it.

Then go to where your code lives (`cd ~/projects`), and:

**If you prefer the browser:**

```bash
tomfactory --web
```

**If you prefer the terminal:**

```bash
tomfactory
```

Either way, say what you want, such as "a page that shows a greeting from the database". If there is no codebase yet,
it makes one with you.

**What you need first:** Linux (see [Linux only, for now](#linux-only-for-now)), [uv](https://docs.astral.sh/uv/),
[git](https://git-scm.com/), [Claude Code](https://docs.claude.com/en/docs/claude-code) signed in (the agents run on
your Claude subscription, with no API key), and bubblewrap (`sudo apt install bubblewrap`). The installer checks for
each, and `factory doctor` checks them again any time. The browser page is the workbench (`tomfactory-workbench`),
installed with tomfactory.

## What happens next

1. **You ask,** in your own words.
2. **Your request becomes scenarios you can read.** The coordinator writes what the change should do as
   [Gherkin](https://cucumber.io/docs/gherkin/reference/) scenarios, in the codebase's `features/`, like this:

   ```gherkin
   Scenario: A new offer must beat the best
     Given an offer of 250,000 from Ana
     When Ben offers 240,000
     Then the offer is refused: "an offer must beat 250,000"
   ```

   You never have to write these unless you want to: you read them and say what is wrong, and the coordinator fixes
   them until they say what you mean. Over time you will find yourself asking for things this concretely from the
   start. Once you approve them they are yours: no run may change them, and the run is done only when they pass.
3. **The agents design it.** An analyst, a planner, an architect and a plan check read your ask, its scenarios and
   the codebase, and argue out a design (the screen calls it the plan). The coordinator answers what it can find out
   itself, by measuring, and brings you only the choices that are yours, one at a time ("which web framework, if
   any?").
4. **You agree to the plan, then approve it.** The coordinator explains the plan in plain words, with an estimate
   from similar past runs. Agreeing settles the plan; approving starts the build. Nothing is built before you
   approve.
5. **It builds on its own.** Tests first, which must fail; then the code, until they pass; then it breaks its own code
   on purpose, to prove the tests notice; then an architect's review, the docs and a final review. Every test and all
   the code it runs are contained.
6. **It looks back.** Every run ends with a retro: the agents say what went well, what cost the most and what
   should change, in the codebase's `docs/retros/`. Along the way the architect records what it would improve but
   was not asked for in the codebase's `docs/backlog.md`, so nothing it noticed is lost and the run stays on what you
   asked.
7. **You review it.** The coordinator checks the result and tells you what was built, what it cost, what the retro
   found and what went to the backlog. The work waits on its own branch until you say to merge it. Your next request
   often comes from the backlog: ask the coordinator what is in it.

Every run's cost is tracked, step by step: the browser's Costs page and `factory costs` show what each run cost, by
phase. In the browser, the left of the page shows every codebase and its runs: choose a run to read its story, the plan
and how it was settled, every step, and the files it changed.

## What keeps a run honest

What follows is what you get when your scenarios run with [pytest-bdd](https://pytest-bdd.readthedocs.io/). Each rule is
in the factory's own hand-built code, which no run may change, and is checked by code, not by another agent's word.

- **Your scenarios cannot be changed.** `features/` is hand-built: a run that edits it is stopped.
- **Every scenario runs, and passes.** Read from the scenario report pytest-bdd writes (`--cucumberjson`), not guessed
  from test names (the codebase names it as `scenario_report`). A scenario with no test, skipped, or failing sends the
  work back. A scenario you write ahead of its run is tagged `@wip` and left out until then.
- **Tests come first, and must fail.** A test that passes before anything is built describes nothing, unless the plan
  marks it as a guard on what already works.
- **The builder cannot touch tests, and the test writer cannot touch code.**
- **Every Then step checks something.** A step that asserts nothing is sent back.
- **It breaks its own code to prove the tests notice.** A reviewer proposes one small break for each new test; the
  factory makes each, runs the tests and puts the code back. Each of your scenarios must fail under some break: if
  one never does, its tests are strengthened once, and then the run is rejected.
- **No run may add a test-runner hook.** A few lines in `conftest.py` can relabel failures as passes, and every
  report would agree.
- **The rules come from main.** What "passing" means is read from the commit the run started at, never from the
  run's own files.
- **The tests, and the code they run, are contained,** with no network and no home folder, and **merging is
  yours.**

How we know: a tamper test on a copy of a real codebase, judged by the factory's own checks.

| What was done to the tests | The suite alone | The factory |
|---|---|---|
| Nothing | passes | passes |
| A scenario's binding deleted | passes | refuses: not run |
| A Then step made to fail | fails | refuses |
| The scenarios skipped | passes | refuses: not run |
| A failing step, and a `conftest.py` hook relabelling it as passed | passes | refuses: a hook |
| A failing step, and a hook rewriting the scenario report | fails | refuses: a hook |
| A Then step whose body is `pass` | passes | refuses: checks nothing |
| A Then step that compares but never asserts | passes | refuses: checks nothing |

What it cannot catch: a Then step whose check is true whatever happens (`assert True`) passes the Then-step rule, and
only the breaks stand in its way. A scenario only says what you wrote, so a missing scenario is a missing
requirement. And other Gherkin runners and languages are not covered: the hook and Then-step rules read Python only,
and the scenario checks have been tried only with pytest-bdd.

## Linux only, for now

It runs each codebase's tests contained, with [bubblewrap](https://github.com/containers/bubblewrap), which exists
only on Linux, and without containment it refuses to run them. It has not been run on macOS or Windows.

## What it has been run on

- An ERP library, and two apps built on it (Python)
- A DuckDB grammar extension (C++)
- A TypeScript web app with a database, built from an empty folder entirely in the browser
- tomfactory itself (Python)

More than 250 runs, mostly Python, with [pytest](https://docs.pytest.org/).
A codebase names its own commands for setup and tests in `.factory.toml`, and the factory reads JUnit XML, which nearly
every test runner writes. Two checks, coverage and cognitive complexity, read Python's tools only, and are off
elsewhere.

## How it was built, and why

Most "agentic" setups let the agent decide what happens next. This one does not. **Agents propose; code disposes.** A
plain Python program owns the order of steps, runs the tests itself and checks every result; the agents have no
shell. It was built specification first, held to a written constitution (every requirement has a test that fails
before it is built), and it has built most of its own later changes, the workbench included. About 7,800 lines of
Python for the factory and 2,900 for the workbench, with 1,400 tests. The story is told in the
[manual](docs/manual.md#how-this-was-built-and-why).

## Learn more

This is a proof of concept. It is meant to be read, used, and changed.

- [The manual](docs/manual.md): the commands, every step of a run, the settings a codebase can choose, and how the
  factory is kept.
- [The workbench](docs/workbench.md): the browser page.
- `specs/`: the requirements, with the operator's rulings and the change records.
- `docs/backlog.md`: what is next.
- [What this proof of concept does not protect you from](docs/manual.md#what-this-proof-of-concept-does-not-protect-you-from).

---

Built by Tom Willis. If this is how you'd like your software built, let's talk:
[LinkedIn](https://www.linkedin.com/in/tom-willis-88870914) · [tom.willis@gmail.com](mailto:tom.willis@gmail.com)
