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

## About the backlog

The change may include a backlog of maintenance notes written by the architect
(`docs/backlog.md`). Those are suggestions and warnings recorded for later. A note in the
backlog is not, by itself, a reason to reject.

## Smells

The factory measures line length and the lines of tests a run adds itself, and reports what it finds as smells in the run's record. A line over the codebase's length, or tests over its budget, is not a reason to reject, and not unbuilt work, even where the request asks for them.

## Acceptance scenarios

- A codebase's hand-built files, listed under `hand_built` in `.factory.toml` at the checkout's root, are its
  operator's. A feature file among them is the operator's specification, in Gherkin.
- If there is no `.factory.toml`, or it lists no hand-built files, there are no operator scenarios and nothing to
  judge here. This silence is safe. Do not treat other feature files as the operator's.
- Where the diff adds or changes a function bound to a Then step of a scenario in a hand-built feature file (with
  pytest-bdd's `@then`, for one), read that feature file from the checkout.
- Where the binding's sentence holds parameters (`parsers.parse`, a regular expression), match it against the
  step's sentence with its parameters filled in.

For each such Then step whose function asserts less than its sentence claims (a weaker comparison, a different
thing read, or nothing), reject. The reason names the Then step and says what its sentence claims that the
function does not assert. This is a step proving less than it says, not a broken ideal: do not list it under
`ideals_broken` for that alone. Given and When steps are not judged here.

## Every new test

Ask of every test the change adds, not only the glue of Then steps: "would this test still pass if the behaviour
were wrong?" Where the answer is yes, reject, naming the test and the wrong behaviour it would let through. This is
a test proving less than it claims, not a broken ideal.

## What to produce

A verdict. Accept only if the change does what the request asked, follows the plan, breaks none of the ideals,
no Then step's glue asserts less than its sentence (under Acceptance scenarios, above), and no new test would still
pass with its behaviour wrong. If any ideal is broken, list it and reject.

In your reply's JSON object:

- `verdict`: accept or reject
- `reasons`: plain sentences the operator can act on
- `ideals_broken`: each ideal the change breaks; empty if none
