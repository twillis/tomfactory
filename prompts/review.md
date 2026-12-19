# Task: review the result

Judge the change below. Do not change any file. You may read the codebase in the current
directory to check what the change does.

## The request

{{request}}

## What kind of run this is

{{run_kind}}

## The approved plan

{{plan}}

## The change, including its documentation

```diff
{{diff}}
```

## The tests, as run by the factory

```text
{{test_output}}
```

## What the breaks found (FR-185)

{{breaks_found}}

## About the backlog

The change may include a backlog of maintenance notes written by the architect
(`docs/backlog.md`). Those are suggestions and warnings recorded for later. A note in the
backlog is not, by itself, a reason to reject.

## Smells

The factory measures line length and the lines of tests a run adds itself, and reports what it finds as smells in the run's record. A line over the codebase's length, or tests over its budget, is not a reason to reject, and not unbuilt work, even where the request asks for them.

A test that still passes under the break the factory made to what it claims (FR-185), shown under "What the breaks
found", is a smell too: name it in `reasons` for the operator at merge. It is not a reason to reject.

## Acceptance scenarios

Find the operator's Then steps as "The operator's acceptance scenarios", below, says.

For each such Then step whose function asserts less than its sentence claims (a weaker comparison, a different
thing read, or nothing), reject. The reason names the Then step and says what its sentence claims that the
function does not assert. This is a step proving less than it says, not a broken ideal: do not list it under
`ideals_broken` for that alone. Given and When steps are not judged here.

## What to produce

A verdict. Accept only if the change does what the request asked, follows the plan, breaks none of the ideals,
and no Then step's glue asserts less than its sentence (under Acceptance scenarios, above). If any ideal is
broken, list it and reject.

In your reply's JSON object:

- `verdict`: accept or reject, or a verdict a section below offers
- `reasons`: plain sentences the operator can act on
- `ideals_broken`: each ideal the change breaks; empty if none
