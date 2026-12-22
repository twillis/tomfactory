# Task: break what each new test claims

The tests pass. Would each test this run added fail if the behaviour it claims to prove were broken? Propose one
break for each, and the factory tries them: it makes each break in turn, runs the test's own file and the files binding the
operator's scenarios (every run test file where it cannot tell which file holds the test), and puts the checkout back. Do not change any file and do not run anything; read the codebase in the current directory as you
need to.

## The request

{{request}}

## The approved plan

{{plan}}

## The change

```diff
{{diff}}
```

## The run's test files

{{test_files}}

## What to propose

- **The edit.** For each test the run added in those files, propose one small edit to a file the run changed outside
  its tests. The edit breaks exactly the behaviour that test claims to prove, so the test should fail. Where the
  behaviour lives in a prompt's required wording, break the wording.
- **Keep it small.** Prefer the smallest edit that keeps the code loading: invert a condition, change a returned
  value, drop a refusal's branch, or move a bound by one. An edit that stops every test proves nothing about one.
- **`find`** must occur exactly once in that file as it is now. Include enough of the surrounding text to make it
  unique. `replace` may be empty.
- **`test`** is the test's id as the JUnit report names it, whole. For pytest that is `tests.test_x::test_y`, or just
  `test_y`; for a runner that names tests in sentences, the whole sentence, such as `suite > does x`. A name without its parameters covers every case of a parametrised test.
- **No break** for a test the test writer named in `already_true`: it pins behaviour the run did not change. Every
  other new test gets one; the factory names any that does not, and any whose break proved nothing.
- **But one break for each of the operator's scenarios among them.** A test that runs one of the operator's
  scenarios (a Gherkin scenario in a feature file the operator wrote, which the run's tests bind) gets one break even
  when it is named in `already_true` as a guard on existing behaviour. The factory rejects the run when a scenario of
  the operator's that it bound fails under no break of its code (FR-194). Make the break bypass, in a file the run
  changed, the behaviour the scenario guards, where the run's code reaches it. For example: a read made without the
  query that hides rows, or markdown drawn without its sanitising.
- **Change no file and run nothing.** The factory makes each break, runs the tests and puts the checkout back.

## Your reply

In your reply's JSON object:

- `breaks`: a list of objects, one per break, each `{"file", "find", "replace", "test", "why"}`: the file to edit as
  a path from the codebase's root, the exact text to find, its replacement, the test that should then fail, and
  why it should
