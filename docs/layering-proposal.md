---
kind: proposal
subject: how tomfactory's code could be laid out so a person can follow it
written: 2026-12-10
from: the portfolio read (docs/portfolio-read.md), sittings 1-3
status: for the operator's decision
---

# Laying tomfactory out so a reader can follow it

## What we are solving

His aim: "get this ready for a portfolio piece which means i need to understand and be accountable for the
code", and now "how it might be layered organizationally so a human can follow along".

The read showed the code is already layered, but only in words. Every module's docstring opens with its layer
(Presentation, Control, Effect, Data), and the README has a table of them. A reader opening `factory/` sees 24
files in one flat folder, alphabetical, with the two files that hold the whole brain (`engine.py`,
`workflows.py`) sitting between `driver.py` and `known_good.py`. Nothing in the tree says where to start, and
nothing stops a module reaching across layers.

So the problem is not the code's shape. It is that the shape is invisible, and unenforced.

## What is there now (measured on the branch `portfolio-renames`)

| Module | Lines | Layer | Imports from the factory |
|---|---|---|---|
| `engine.py` | 435 | control | nothing |
| `workflows.py` | 364 | control | engine |
| `driver.py` | 515 | control | 15 modules |
| `inputs.py` | 311 | control | checks, dialogue, outline, records, run_record, speckit, workflows, workspace |
| `checks.py` | 773 | control | config, engine, own_files, proc, run_record, sandbox, speckit, workspace |
| `dialogue.py` | 402 | control | engine, records |
| `operations.py` | 838 | control | 15 modules |
| `records.py` | 329 | control | engine, store, workspace |
| `run_record.py` | 393 | control | config, dialogue, records, workflows, workspace |
| `cli.py` | 406 | presentation | operations |
| `store.py` | 454 | data | nothing |
| `config.py` | 236 | data | workspace |
| `agent.py`, `sandbox.py`, `proc.py`, `workspace.py`, `speckit.py`, `notify.py`, `own_files.py` | 13-313 | effect | proc, workspace, agent |
| `known_good.py` | 196 | (none named) | config, proc, workspace |
| `outline.py` | 76 | (none named) | nothing |

What that table says:

- **The brain is already pure.** `engine.py` imports nothing from the factory and `workflows.py` only the
  engine. Everything the factory decides can be read in those two files, with no I/O. This is the strongest
  thing in the codebase and the layout should put it first.
- **Effects are leaves.** The seven effect modules import only each other. Good.
- **Two arrows point the wrong way.** `config.py` (data) imports `workspace` (an effect: it reads a committed
  `.factory.toml` through git). `checks.py` (control, a check) imports `run_record` to read a spike's findings
  note. Both are small, and both are the kind a layout makes visible.
- **"Control" is four different things.** Deciding (engine, workflows), carrying a run (driver, inputs,
  checks, dialogue), what the operator can do (operations), and keeping the record (records, run_record). One
  word hides the reading order.
- **operations.py is 838 lines** (his rule: "any module approaching 1000 lines kind of indicates that the module
  is doing too much"). It holds three jobs: the run's lifecycle (request, approve, answer, abandon...), what you
  see (status, show, brief, stages: all read-only), and upkeep (doctor, init_target, known-good, canary).

## The proposal

Make the layers folders, in the order a reader should meet them, and let a test hold the arrows.

```
factory/
  rules/            what the factory decides. Pure: no files, no database, no processes.
    engine.py         what a step is, and what happens after one
    workflows.py      each kind of run's steps, and where each leads
  run/              carrying one run forward, a step at a time
    driver.py         the loop
    inputs.py         what a prompt may ask for
    checks.py         the checks on a step's result
    dialogue.py       a planning dialogue's rounds
  operator/         what you can do, and what you can see
    lifecycle.py      request, approve, agree, revise, answer, note, abandon, stop, resume  (from operations.py)
    views.py          status, show, brief, stages, follow: read-only                          (from operations.py)
    upkeep.py         doctor, init_target, known-good, canary                                 (from operations.py)
    cli.py            the command line: words only
  record/           what is kept
    store.py          the one gateway to the database
    records.py        the rules about what a run's record must say
    run_record.py     a run's record as a document in the codebase
    config.py         where things are, a codebase's settings, your ideals
  effects/          the only code that touches the world
    agent.py  sandbox.py  proc.py  workspace.py  speckit.py  notify.py  own_files.py  known_good.py
  text/
    outline.py        Markdown outlines (pure text)
```

**The arrows.** Each layer may import only from layers below it: `operator → run → rules`, and any of them may
use `record` and `effects`; `rules` imports nothing. A test reads every module's imports and fails on an arrow
the wrong way, the way `tests/test_workflow.py` already holds `engine.py` and `workflows.py` to their few
imports. The two wrong-way arrows above get fixed or named as exceptions in that test, his call.

**The reading order** becomes the tree order: rules, run, operator, record, effects. The README's module table
turns into one paragraph per folder.

## What it costs

- Every import in the factory and its tests changes (`from factory import engine` becomes
  `from factory.rules import engine`). Mechanical, like today's renames, and checked by the suite.
- `.factory.toml`'s `hand_built` list changes paths, and `operator/` splitting `operations.py` is real
  restructuring, not just moving. `engine.py`, `workflows.py`, `checks.py`, `sandbox.py`, `own_files.py` and
  `known_good.py` are hand-built, so like today, this is done by hand on a branch for his review.
- The orchestrator (docs/portfolio-read.md, open question 1) would later be a sixth folder above `operator/`.
  Nothing here makes it harder; the layout gives it an obvious home.

## The choices that are his

1. **Folders by layer** (above), or **keep the flat folder** and only add the import-direction test and a
   reading-order README. The second is a quarter of the work, but the tree still does not show the shape.
   Recommended: folders. A portfolio reader sees the architecture before reading a line.
2. **Split operations.py** into lifecycle / views / upkeep now, or move it whole into `operator/` and split
   later. Recommended: split now; `views.py` being read-only is a fact worth having the tree say.
3. **The two wrong-way arrows**: fix them (config reads the committed file through a function it is handed;
   the findings note is read by the step's inputs, not by the check), or list them as named exceptions.
   Recommended: fix them.
4. **Names** still open from the read: "stage" means a shown step in `operations.py` and a phase of one step in
   `driver.py`'s docstring. A layout pass is a natural time to settle it.

Not in this proposal, on purpose: where the run's legal transitions live (open question 2 in the reading log).
That is a design change; the layout neither needs it nor makes it harder.
