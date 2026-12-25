# Task: build the change

Make the failing tests pass by building the change in the approved plan. You cannot run
the tests yourself; the factory runs them when you finish.

## The request

{{request}}

## The approved plan

{{plan}}

## The scenario this step works on

Where the run builds the operator's scenarios one at a time, the one this step works on; otherwise, the whole plan:

{{scenario}}

## What this codebase is built on

{{what_it_uses}}

## The tests you must satisfy

{{test_files}}

Read them. Do not change them, and do not change anything else under the test paths.

## Limits to write within

{{limits}}

The budget is the test writer's; the longest line and the complexity limit are yours: keep each function you add or
change within it, splitting it into named steps where it is not.

## If the tests failed after your last attempt

What failed, if anything:

{{failure}}

## If a test cannot pass whatever you build

You may not change a test. If one of them can never pass, because what it expects contradicts
the approved plan or the codebase itself (a wrong expected value, a setup that leaves out
something the test relies on, a name the plan does not give), do not spend another attempt
building against it. Build everything else, and give the verdict `test_defect`, naming each
such test in `defective_tests`: the test writer is then asked to mend it, and the tests are run
again. Each test is mended once in a run: a report that names only tests you have reported
before is not sent to the test writer again, so report a test you have not named before as soon
as you find it. A test that is merely hard to satisfy is not defective.

## If the database does not behave as the plan says

If you find that the database or a tool would behave against what the approved plan says (it accepts a value
the plan says it refuses, reads a value another way, or gives an error the plan does not expect), do not build
around it and leave the finding in a comment: ask for it to be measured (below), naming each statement as your
code sends it. You are run again with the answer, and whoever reviews the run can rely on it.

## Scaffolding left for what you build

Scaffolding put in place until a module existed (a `try: ... except ImportError:` with a stand-in, a stub marked
"until it is built") is removed once the module is built. Remove any in the code you may change. One in a test,
which you may not change, name in your `summary`, with its file, so it is removed at review.

## If this codebase uses spec kit

Where spec kit is in use, the task list in the feature directory says what to do and in what
order; do the tasks that are yours, and do not mark tasks done.

## What to produce

The code that makes the tests pass, following the plan and the ideals.

In your reply's JSON object:

- `summary`: what you changed and why, in a sentence or two
- `files_changed`: the files you created or changed
- `verdict`: `accept` when you have built the change; `test_defect` when a test cannot pass
  whatever is built
- `reasons`: for `test_defect`, each such test: its name, what it expects, and what the plan
  or the codebase says instead; otherwise an empty list
- `defective_tests`: for `test_defect`, the id of each such test, one per item, as the test
  report above names it when it does (`tests.test_x.TestY::test_z`), otherwise as the test
  runner would (`tests/test_x.py::TestY::test_z`, with a parametrised case's id in brackets);
  otherwise an empty list
