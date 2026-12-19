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

## What the breaks found (FR-185)

{{breaks_found}}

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

Find the operator's Then steps as "The operator's acceptance scenarios", below, says.

For each such Then step whose function asserts less than its sentence claims (a weaker comparison, a different
thing read, or nothing), put in `reasons` a sentence naming the Then step and saying what its sentence claims that
the function does not assert. It is not unbuilt work: the glue is under the test paths, which the code writer may
not change. Where there is no unbuilt work, it makes the verdict `weak_then`: the test writer strengthens the glue,
once. Given and When steps are not judged here.

## Smells

The factory measures line length and the lines of tests a run adds itself, and reports what it finds as smells in the run's record. A line over the codebase's length, or tests over its budget, is not a reason to reject, and not unbuilt work, even where the request asks for them.

A test that still passes under the break the factory made to what it claims (FR-185), shown under "What the breaks
found", is a smell too: name it in `reasons` for the operator at merge. It is not unbuilt work, and it does not
change the verdict.

Only unbuilt work can be sent back, and only to the code writer. Paperwork the code writer
cannot write (a record, a document, a measurement it was not asked to keep) is a detail, not
unbuilt work.

Then give one verdict:

- `accept` if there is no unbuilt work and no Then step asserts less than its sentence. Everything else is
  recorded, and the run is accepted.
- `rework` if there is unbuilt work. It goes back to the build once; if you find unbuilt
  work again, the run is accepted and the work is left for the sprint review.
- `weak_then` if there is no unbuilt work, but a Then step's glue asserts less than its sentence (under
  Acceptance scenarios, above). The tests go to the test writer once; found again, the run is accepted and
  the finding is left for the operator at merge.

In your reply's JSON object:

- `verdict`: accept, rework or weak_then, or a verdict a section below offers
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
