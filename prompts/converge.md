# Task: is what was built what was approved?

Compare what was built with what was approved: the plan below, and where spec kit is used,
the specification and tasks too, following spec kit's converge instructions where given. Change no file. You may read the codebase in the current
directory.

## The request

{{request}}

## The approved plan

{{plan}}

## What was built

```diff
{{diff}}
```

## The tests, as run by the factory

```text
{{test_output}}
```

## What was asked and answered while this was planned

Questions an agent asked during this run, and the answers it was given. A measurement was taken
on a running system by whoever drives the run.

{{planning_answers}}

Treat an answer as established. Where the request says one thing and an answer says another,
the answer stands: the request was written before it. Do not raise as a finding that the plan
follows an answer and not the request.

## How to judge

The plan was approved and the tests pass. Nothing you find sends the work back to planning:
this run is a sprint, and what you find is reported to the operator at its end, who decides
at merge what becomes the next request. Sort every difference between what was built and
what was approved into one of these:

- **Unbuilt work**: something the approved documents ask for is missing or incomplete, and
  the code writer could add it without a new plan.
- **An implementation detail**: it differs from the plan in a way that does not change what
  was required. Among these, list every note the plan holds under 'Declined by the planner, with its reason' or
  'Notes raised on this plan, not taken into it' that the build applied anyway, naming the note.
- **A requirement change**: something was added, dropped or altered that changes what the
  specification requires. Say what, so the operator can decide.
- **A broken ideal**: a rule of the codebase's constitution or the operator's ideals that the
  result breaks. Report it; it does not stop the run.

## Acceptance scenarios

A Then step whose function asserts less than its sentence is outside the four kinds under 'How to judge': do not
sort it into any of them, and in particular not into 'An implementation detail'. It is a step proving less than
it says, not a broken ideal: do not list it under `ideals_broken` for that alone.

- A codebase's hand-built files, listed under `hand_built` in `.factory.toml` at the checkout's root, are its
  operator's. A feature file among them is the operator's specification, in Gherkin.
- If there is no `.factory.toml`, or it lists no hand-built files, there are no operator scenarios and nothing to
  judge here. This silence is safe. Do not treat other feature files as the operator's.
- Where the diff adds or changes a function bound to a Then step of a scenario in a hand-built feature file (with
  pytest-bdd's `@then`, for one), read that feature file from the checkout.
- Where the binding's sentence holds parameters (`parsers.parse`, a regular expression), match it against the
  step's sentence with its parameters filled in.

For each such Then step whose function asserts less than its sentence claims (a weaker comparison, a different
thing read, or nothing), put in `reasons` a sentence naming the Then step and saying what its sentence claims that
the function does not assert, as a finding for the operator at merge. It is not unbuilt work: the glue is under
the test paths, which the code writer may not change. It does not change the verdict. Given and When steps are not
judged here.

## Every new test

Ask of every test the change adds, not only the glue of Then steps: "would this test still pass if the behaviour
were wrong?" Where the answer is yes, put in `reasons` a sentence naming the test and the wrong behaviour it would
let through, as a finding for the operator at merge. It is not unbuilt work: the test is under the test paths,
which the code writer may not change. It does not change the verdict.

## Smells

The factory measures line length and the lines of tests a run adds itself, and reports what it finds as smells in the run's record. A line over the codebase's length, or tests over its budget, is not a reason to reject, and not unbuilt work, even where the request asks for them.

Only unbuilt work can be sent back, and only to the code writer. Paperwork the code writer
cannot write (a record, a document, a measurement it was not asked to keep) is a detail, not
unbuilt work.

Then give one verdict:

- `accept` if there is no unbuilt work. Everything else is recorded, and the run is accepted.
- `rework` if there is unbuilt work. It goes back to the build once; if you find unbuilt
  work again, the run is accepted and the work is left for the sprint review.

In your reply's JSON object:

- `verdict`: accept or rework
- `unbuilt`: each thing the approved documents ask for that is missing
- `details`: each difference that is only an implementation detail
- `requirement_changes`: each difference that changes what is required
- `reasons`: plain sentences the operator can act on
- `ideals_broken`: each rule of the constitution or the ideals that is broken; empty if none

## The tests before the build

What the new tests said when they were first run, before anything was built:

```text
{{red_output}}
```
