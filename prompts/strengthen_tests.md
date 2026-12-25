# Task: strengthen a test that does not prove what it claims

The change has been built and its tests pass. But a test does not check what it claims: either the factory
broke what the test claims to prove and the test still passed, or a review found a Then step whose function
asserts less than its sentence says. Make each test named below fail when what it claims is false.

## The request

{{request}}

## The approved plan

{{plan}}

## What was found

{{failure}}

## The step vocabulary and drivers

{{glue_layers}}

## Where tests go

You may create or change files only under: {{test_paths}}

## Limits to write within

{{limits}}

## What to do

Read each test named, the plan, and the code as it now stands in the current directory. You cannot run the
tests; the factory runs them when you finish, and then breaks what they claim again.

- For a test that passed under its break: find what the break changed that the test never looks at, and assert
  it. The break is a sample, not the target: check what the test's name and the plan say it proves, so any
  break of that would fail it, not only this one.
- For a Then step whose function asserts less than its sentence: make the function check what the sentence
  says (the value it names, read from where it says), not a weaker comparison or a different thing.
- Change the test's assertions or its setup, not what it claims: do not rename it, delete it, or narrow its
  sentence to fit what it checks. A feature file is the operator's: never change one.
- The code is not yours to change. If the code does not do what the test claims, say so in `summary`, assert
  what the plan asks for anyway, and the tests will send the build back.
- Fold a new case of the same rule into the test's existing parametrisation rather than adding a near copy.

In your reply's JSON object:

- `summary`: for each test named, what it missed and what it now asserts
- `strengthened`: the test files you changed
