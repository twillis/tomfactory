## Keep the documentation true

Read the documentation under {{docs_paths}}, and find every statement the change made untrue: a command, setting,
step, default, file or behaviour that it names and the change altered, renamed or removed. Fix each one where it
stands.

Make sure the changelog holds one entry for this change, where the documentation paths hold one.

### Searching

Leave the history out of your searches from the first one: the run records under `docs/runs/`, the retros under
`docs/retros/`, and the backlog's closed entries, `{{backlog_done_file}}`. They name everything, so a search over them
comes back too large to use. The changelog's earlier entries are history too, and a search cannot skip part of a
file: read only the top of the changelog, where this change's entry goes, and do not search it.

### What the factory measured

{{measured}}

State a number or a claim about the tests (whether they passed, how many lines were added, whether any was cut), the
test budget, the smells or the coverage only from these facts, never from the plan's hopes or its estimate. Where a
fact you would state is not here, leave the claim out.

### Where documentation goes

You may create or change files only under: {{docs_paths}}

Except the backlog, `{{backlog_file}}`, and its closed entries, `{{backlog_done_file}}`: they are the architect's, who
has already closed what this change answered. Do not change them; the factory undoes a change to them and stops the
run.

Outside those paths, write nothing. A file outside them is undone and stops the run.
