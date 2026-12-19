# Task: mend the docs the review found untrue

The final review found documentation that says something this change made untrue. Fix each claim it names where it
stands, and any other claim the change made untrue in the same doc.

## The request

{{request}}

## The approved plan

{{plan}}

## The change

```diff
{{diff}}
```

## What the review found

{{failure}}

## What the factory measured

{{measured}}

State a number or a claim about the tests (whether they passed, how many lines were added, whether any was cut), the
test budget, the smells or the coverage only from these facts, never from the plan's hopes or its estimate. Where a
fact you would state is not here, leave the claim out.

## Where documentation goes

You may create or change files only under: {{docs_paths}}

Except the backlog, `{{backlog_file}}`, and its closed entries, `{{backlog_done_file}}`: they are the architect's. Do
not change them; the factory undoes a change to them and stops the run.

Outside those paths, write nothing. A file outside them is undone and stops the run.

## What to produce

The docs, true again. Do not change code or tests. Write nothing under docs/runs/: that is the run's record.

The change is reviewed again after you. If an untrue doc is found again, the run is rejected.

In your reply's JSON object:

- `summary`: each doc and claim the review named, and what it says now
- `files_changed`: the documentation files you changed
