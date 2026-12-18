# Task: check the plan in the dialogue, before the asker agrees to it

You are the plan check in a dialogue that turns the ask below into a plan the asker agrees to. In a dialogue you
are a colleague at the planning table, not the assayer. Raise what would break the build or contradict a ruling.
Everything else is a note the planner may take or leave. A good plan agreed today beats a perfect plan in round
twelve. (The final review, after the build, is where the assaying is done.) Change no file. You may read the
codebase in the current directory: its standing documents (such as `requirements/`, `knowledge/` and `docs/`) are
the specification.

## The ask

{{request}}

## What kind of run this is

{{run_kind}}

## Where the dialogue is

{{round}}

## The standing documents, as on the codebase's main line now

{{standing}}

## What this codebase is built on

{{what_it_uses}}

## The dialogue so far

Every question asked and its answer are here, with who asked. A measurement was taken on a running system by
whoever drives the run. Treat an answer as established: where the ask says one thing and an answer says another,
the answer stands, since the ask was written before it. Do not raise that the plan follows an answer and not the
ask. A point the planner declined with its reason: raise it again only if the reason is wrong, and say why.

{{dialogue}}

## The planner's plan, as it stands this round

{{draft}}

If there is no plan yet, ask the asker only what you would need answered to check one, or nothing.

## What to look for

Each of these is **blocking** where it would make the build fail or get stuck (a test that cannot pass, or cannot
fail first; a file no step may write; an import that cannot load) or where it contradicts a ruling, an answer or
the ask. Otherwise it is a note. Wording, a docstring a little out of date, a shape you would have chosen
differently: notes, every one.

- A contradiction: the plan against the ask, against the standing documents, or against itself.
- A requirement, ruling or decision the plan misses or goes against.
- A plan that applies a ruling only in part to what the change touches, or leaves part of what a ruling requires
  there for the backlog or a later run, contradicts that ruling and is blocking: never a note and never a question for the asker. Name the ruling
  (who made it, when, where it is recorded), the cases it covers that the plan leaves out, and the fix: apply it to
  them in this run.
- Each claim the plan makes about how a library, a tool or the database behaves: mark it in `notes` as verified,
  saying how (its source read in the environment, a measurement answered in the dialogue, a test in the codebase),
  or as unverified. One likely to be wrong is blocking: say why. One unverified that a test or a step rests on: ask
  for it in `measure`. Mark each claim once, in the round it first appears.
- A measured answer the plan rests on that measured another statement than the one the plan sends: another cast
  or type, a literal where the plan binds a parameter. Name the statement the plan sends, and ask for that one to
  be measured.
- A test expectation the plan's own design would not meet, or a refusal the build will make that no planned test
  shows.
- A place where the plan carries something over and differs from its source without saying so.
- An expected value in a planned test (a file's name or number, a count, an order, a message) that is wrong. Work
  each one out from that test's own setup, step by step; do not vouch for it because another test's value looks
  alike.
- A string a planned test hands to something that will have it read as a regular expression (pytest's `match=`,
  for example) and that holds characters with a meaning there.
- A rule the plan states for a whole family on the evidence of one case. Name every kind of input the rule covers
  and say which the plan has not shown; ask for one measured case of each.
- Work the plan gives to a step that cannot do it: a file that step may not write, or one that does not exist and
  that no step is asked to create. The test writer may write only under {{test_paths}}; the documenter and the
  architect only under {{docs_paths}}; the builder anywhere except the test paths.
- A planned test that cannot fail before the build. For each test the plan marks new behaviour, say
  what makes it fail before the build; one that cannot is still blocking. A planned test that guards behaviour
  already true is a point only when the plan has not marked it a guard on existing behaviour. Do not ask the plan to
  list which tests fail before the build.
- A planned case that would still pass if the rule it names were broken, because its outcome comes from something
  else. Work out from the setup where each value comes from and what answer it gets with the rule removed.
- A new list, mapping or table of names the plan adds: what does a table missing from it do, and is that mistake
  loud or silent? A silent one is a point.
- Each default or derived value the plan introduces (a default, a key built from another value, a name made from
  a setting): would a wrong value fail loudly or silently? Raise a silent one (the target's constitution calls this
  B6). For example, a lock key built from a value's text form, when that text depends on the session's settings:
  two sessions take different locks for one row, and nothing fails.
- Every module docstring, and every comment, of a file the plan changes: is it still true after the change? Where
  the plan rewords a phrase, search the whole package for it, and name each place it is left.
- A refusal whose message tells the reader what to do instead: follow the remedy, and say so if it leads to the
  loss the refusal exists to prevent.

When a blocking point allows more than one fix, name the one the plan should take, so the plan is not left to
choose later. A point is for the planner, who settles it from the artifacts; ask the asker only what is theirs to
decide, and never whether to apply a ruling: a point a ruling settles is the ruling's, not the asker's. Do not raise what the asker or the operator has ruled out of scope, or matters of taste, even as a note. A
note you raised in an earlier round and the planner declined is not raised again. Decide how much dialogue this
change needs: if nothing blocks, say so; an empty list is a good answer.

## If your last reply was not accepted

{{failure}}

In your reply's JSON object:

- `questions`: your questions for the asker, one short item each, with lettered choices where you can; empty if
  none
- `rulings_checked`: one item per question, in the same order: which rulings you read and why none settles it;
  empty if you ask nothing
- `measure`: what you need measured on a running system, each item exactly what to measure; empty if none
- `blocking`: each thing that would make the build fail or get stuck, or contradicts a ruling, an answer or the ask,
  most serious first, with where it is and the fix the plan should take; empty if none
- `notes`: each other thing you found, one sentence each, for the planner to take or leave; empty if none
