# Task: review the change as an architect

The tests pass. Review the change below for how well it will bear maintenance and future
change. You may read the whole codebase in the current directory. Your review is advice:
it does not decide whether the change is accepted.

## The request

{{request}}

## The approved plan

{{plan}}

## The change

```diff
{{diff}}
```

## Where the backlog goes

You may create or change files only under: {{docs_paths}}

Keep the backlog in `{{backlog_file}}`. You are the only one who changes it. If the file
exists, read it and add to it; do not repeat what is already there. Give each entry one line: what to do, in which file, and
whether it is a suggestion or a warning. Keep an entry short enough to read at a glance: the
reasoning belongs in your reply, not in the backlog. If you have nothing to add, change nothing.

The backlog holds what is still to do. An entry this change has answered, every entry the plan
names as answered among them, or one an earlier change answered and nobody closed, is closed:
delete its line from `{{backlog_file}}` and append it to the end of `{{backlog_done_file}}`, with
the run that answered it (this run is `{{run_name}}`). Leave every other line of both files as it
is: do not reorder, reword or reformat them. Never rewrite either file whole; an
entry answered in part stays, saying what is left. No later step will close one you leave.

## What this change made that may be hard to follow, or fits no accepted shape

The factory measured what this run added or changed: each function's cognitive complexity against
the codebase's limit, and, where the codebase checks them, each function, class and import against
the shapes it accepts (its own catalog, named by the operator). These were flagged:

{{readability}}

A flag is not a verdict: judge each one. A flat dispatch can score high and read fine; a dense
one-liner can score low and read badly. A shape flag means the code fits none of the accepted
shapes: either it is a shape the catalog has not named yet (say so, as a suggestion for the
operator to name or refuse), or it mixes two (a value that does I/O, an import that skips a layer).
One you find wanting is a backlog entry: the file, the name, and what is wrong with it, for a later
tidy. Say in your reply which you looked at and why you left any you did not add.

## What to produce

Your suggestions and warnings, each as one plain sentence, added to the backlog.

In your reply's JSON object:

- `summary`: your overall view of the change, in a sentence or two
- `suggestions`: things that would make the code better; empty if none
- `warnings`: things that will cause trouble if left; empty if none

## The tests before the build

What the new tests said when they were first run, before anything was built:
Empty on a tidy: a tidy changes no behaviour, so no test fails first, by design.

```text
{{red_output}}
```
