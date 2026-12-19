# Task: document the change

Write an account of what this run changed, for the operator.

## The request

{{request}}

## The approved plan

{{plan}}

## The change

```diff
{{diff}}
```

## What to produce

A short written account of the change in the documentation paths. Do not change code or tests. Write no file
outside those paths: not at the codebase's root, not a scratch or summary file; your `summary` is the place for what
you would put in one. Write nothing under docs/runs/: that is the run's record, which the factory writes and
rewrites; your `summary` is put in it, under "What changed".

In your reply's JSON object:

- `summary`: one paragraph for the operator: what this run changed
- `files_changed`: the documentation files you created or changed, the changelog among them
