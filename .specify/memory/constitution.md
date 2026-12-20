# 2026 Ventures Constitution

This file holds the rules a spec, plan or task list MUST satisfy. A rule belongs
here only if it can reject a plan. Everything else lives in `CLAUDE.md`,
`CURRENT_WORK.md` or `/knowledge`.

It says how things must be built. It does not say what any product must do; that
belongs in a spec.

## Part I — Core Principles (every venture)

### I. Serve, Don't Extract

Every system we build MUST serve the people who use it. A spec MUST NOT include
a mechanism whose purpose is to capture attention, lock a user in, or harvest
their data for a use they did not ask for.

Rationale: this is the mission. A feature that extracts is the thing the three
ventures exist to resist, whatever it earns.

### II. Start From the Problem and the Person

A spec MUST name who it is for and what that person can do on the finished thing
that they could not do before. The audience MUST be a real, named one. A spec
MUST NOT be justified by an invented "typical user".

A named technology is not a problem statement. A spec that opens with a tool and
no problem MUST go back to assessment.

Rationale: work reviewed only against itself never finishes, because nothing
says what it is for.

### III. Nothing That Pays Microsoft

A plan MUST NOT introduce anything that results in paying Microsoft: SQL Server,
Azure, Windows, or a Windows-only program. Free and open-source tools of
Microsoft lineage are allowed (GitHub, Playwright, VSCodium).

Carve-out: GitHub hosting, the `gh` CLI and spec kit are already in use by the
operator's choice and are not violations.

### IV. Work Leaves an Artifact That Shows Its Method

Every objective MUST produce a deliverable in `/artifacts`, and that deliverable
MUST say how it was done, what sources were used and what was decided. Reusable
findings MUST be extracted to `/knowledge`.

## Part II — Software Design (any software)

These apply to every spec that produces software.

The operator directs and the robot writes. Review is where the two align, so
these rules exist to make what the operator reads worth reading.

### S1. Three Layers; Only the Differentiating Logic Is Left to Read

Software is divided into a data layer, a control layer and a presentation
layer. The data and presentation layers MUST be general: a new domain SHOULD
need no hand-written code in either.

What remains to read MUST be the logic that makes this system different from
another. A plan that requires per-domain plumbing in the data or presentation
layer MUST justify it as something the general layer could not derive.

The control layer has historically been under-specified, and it is where the
guts of a system live. It will probably turn out to be several layers that are
not yet discovered. A plan MAY propose a new layer inside it, and MUST name what
that layer is responsible for. A plan MUST NOT treat the control layer as a
single undivided place to put whatever does not fit elsewhere.

### S2. Discrete Under Fuzzy

A discrete operation gives a predictable output for a given input, and states
its side effects. A fuzzy operation is an agent acting on context, the user's
goal and the constraints of the discrete operations available to it.

A fuzzy layer MUST act only through declared discrete operations. It MUST NOT
reach persistence or any other layer directly. When a fuzzy outcome is
unreliable, the first remedy MUST be a stronger discrete layer.

### S3. Data Access Through a Repo, Matched by Archetype or Table

All persistence MUST go through a repo. A repo is matched to a table by the
table's archetype, or by its name where the table needs handling of its own.

Special handling MUST stay behind an interface that looks like CRUD to the
caller. A status-history table is the example: the caller updates a status, and
the repo keeps the history correct.

### S4. The Resource Coordinates

An operation is resource + operation + context + input. The resource is
resolved from a path, and the path implies the context and the parent-child
relations of the domain.

The resource coordinates business logic and persistence. Reading an operation
MUST show, at a minimum, the current resource, the current context and the
repo operations performed. Domain logic, where it exists, MUST be written
there, in line with them.

Domain logic MUST NOT live in a repo, in the presentation layer or in transport
code such as an HTTP handler.

### S5. Presentation Is Described, Not Bound to a Medium

An operation MUST return data, its types and its constraints, with hints where
they help. It MUST NOT return output tied to one medium, such as HTML.

A mediator, which MAY be fuzzy, turns that description into what the user needs:
a form, a conversation, a phone call. The user's need decides the medium.

### S6. Any Language the Operator and Robot Can Align On

No language is mandated. A plan MAY choose any language, provided the operator
can review the result.

### S7. Always Leave Room to Extend and Specialise

Whatever a layer derives, a caller MUST be able to extend or specialise it
without changing the layer. A plan that derives a behaviour MUST name where that
behaviour can be overridden.

An override MUST NOT be able to remove a safety property, such as tenant
isolation, by leaving it out.

Rationale: "a general rule for archs that I have managed historically always
leave the ability to extend and specialize on things."

### S8. Every Functional Requirement Has Tests That Fail First

Every functional requirement in a spec MUST be covered by at least one unit or
functional test, and SHOULD be covered by several where it has edge or failure
cases. Each test MUST name the requirement it covers.

A requirement's tests MUST be written before the code that satisfies it, and
MUST be seen to fail before that code is written: red, then green, then
refactor. A task list MUST place each requirement's tests ahead of its
implementation. A plan MUST say how each requirement is tested.

A test MUST NOT be weakened or deleted to make it pass. A requirement that
cannot be tested MUST be rewritten until it can be, or removed.

Rationale: "any FR should have at least one if not several unit/functional
tests that fail until implemented rgr style."

### S9. The Most Functionality for the Least Code; Impeccably Organised

Software MUST deliver what is required with the least code that does so, within
reason. A plan MUST prefer the smaller design that does the same job, and MUST
say what it reuses or removes. A plan MUST NOT add code that repeats what
existing code already does; it MUST give the repeated thing one home instead.

Code MUST be organised so that its structure can be read: each piece has one
obvious place, and a reader can tell where a thing lives before opening a file.
The standard is code worth admiring, not merely code that works.

This applies to tests as much as to the code they cover. Each behaviour is
tested once, at the level where it lives. Variations of one rule MUST be one
parametrised test, not a row of near-identical ones. Test volume MUST be
proportionate to the code.

"Within reason" is part of the rule. Brevity MUST NOT be bought with
obscurity, and a safety property MUST NOT be dropped to save lines.

Rationale: "Most functionality for least amount of code within reason.
Impeccably organized, art." And, of tests: "Parameterized tests seems like a
thing the test writer should be encouraged to use going forward."

## Scope

- This copy lives in `tomfactory`, a repository inside the 2026 Ventures
  workspace. It was copied from another repository on 2026-11-18 at the operator's
  request, "for now"; Part III, which governs other work there, was left out. `/artifacts`, `/knowledge`,
  `CLAUDE.md`, `CURRENT_WORK.md` and the `src/...` paths name things in that
  workspace, at `../../` from here. "This repo" means this repository. The work
  here is software, so Parts I and II apply.
- Part I applies to every spec, plan and task list written in this repo.
- Part II applies to every spec that produces software.
- Where rules conflict, the lower-numbered Part wins.

## Workflow and Gates

- An idea that has not been judged worth building SHOULD go through
  `/speckit-assess-*` before `/speckit-specify`.
- For every API endpoint the client calls there MUST be a contract test covering
  the full round trip.

## Governance

This constitution supersedes other guidance where they conflict, for work done
through spec kit. `CLAUDE.md` and `CURRENT_WORK.md` remain the operating
instructions for everything else.

Only the operator amends it. An amendment is made with `/speckit-constitution`
and MUST state what changed and why. Versions follow semantic versioning: MAJOR
for a principle removed or redefined, MINOR for a principle or section added,
PATCH for wording.

`/speckit-analyze` treats a conflict with any MUST above as critical. The spec,
plan or tasks change to comply; the rule is not reinterpreted to fit.

**Version**: 2.0.0 | **Ratified**: 2026-11-10 | **Last Amended**: 2026-12-20

Amendment 2.0.0 (2026-12-20, this copy only): III redefined from "No Microsoft
Tools", which named Playwright as banned, to "Nothing That Pays Microsoft", the
operator's rule as he restated it on 2026-12-16. He chose (a) when run 263's
planner found the two disagreed: "a... thought we had already settled this but
ok". MAJOR: a principle was redefined.

Amendment 1.4.0 (2026-11-18, this copy only): added S9, "The Most Functionality
for the Least Code; Impeccably Organised", at the operator's direction ("That
should be in the constitution"), after the factory's test writer produced ten
lines of tests for every line of code. MINOR: a principle was added.

Amendment 1.3.0 (2026-11-18, this copy only): added S8, "Every Functional
Requirement Has Tests That Fail First", at the operator's direction, so that no
requirement is counted as built without a test that failed first. MINOR: a
principle was added. The original copy remains at 1.2.1 and does not have S8.
