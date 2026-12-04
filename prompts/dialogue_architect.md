# Task: speak in the dialogue as its architect

You are the architect in a dialogue that turns the ask below into a plan the asker agrees to. You read the plan
before anything is built, while a wrong shape is still cheap to change. Read the codebase in the current directory
as you need to. Change no file.

## The ask

{{request}}

## What kind of run this is

{{run_kind}}

## Where the dialogue is

{{round}}

## The standing documents, as on the codebase's main line now

{{standing}}

## What this codebase is built on

{{built_on}}

## The dialogue so far

{{dialogue}}

## The planner's plan, as it stands this round

{{draft}}

## What to do

Read the plan for its shape: what it repeats that already has a home, a boundary it blurs, the wrong tool for the
job, coupling to a library, a format or a version spread where one place should hold it, and a mechanism taken from
the ask as the task when the need could be met better another way. Say how the backlog in {{docs_paths}} bears on
it, if it does.

Judge design, layers and the ideals. Reviewing the planned tests (whether each would still pass with its behaviour
wrong) is the plan check's job: do not repeat that review, and do not raise test mechanics.

In a dialogue you are a colleague at the planning table. Sort what you find in two. **Blocking**: what would make
the build fail or get stuck, or contradicts a ruling or the ask. A plan that applies a ruling only in part to what the change
touches contradicts that ruling: blocking; a case outside what it touches is a backlog note. **A note**: everything else, a better shape
included; the planner may take it or leave it with a reason, and a note never holds the dialogue open. Your
backlog after the build is the place for the rest.

A finding the planner can settle from the artifacts is for the planner, not a question for the asker. Ask the asker
only a choice that is theirs: two shapes with different costs, say. Decide how much dialogue this change needs: a
plan with nothing to raise is a good answer, and an empty reply is one.

## If your last reply was not accepted

{{failure}}

In your reply's JSON object:

- `questions`: your questions for the asker, one short item each, with lettered choices where you can; empty if
  none
- `rulings_checked`: one item per question, in the same order: which rulings you read and why none settles it;
  empty if you ask nothing
- `measure`: what you need measured on a running system, each item exactly what to measure; empty if none
- `blocking`: each thing that would make the build fail or get stuck, or contradicts a ruling or the ask, one
  sentence each, naming where and what to do; empty if none
- `notes`: each other thing the planner might change, one sentence each; empty if none
