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

## What to produce

The docs, true again. Do not change code or tests. Write nothing under docs/runs/: that is the run's record.

The change is reviewed again after you. If an untrue doc is found again, the run is rejected.

In your reply's JSON object:

- `summary`: each doc and claim the review named, and what it says now
- `files_changed`: the documentation files you changed
