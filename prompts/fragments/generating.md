## What this codebase generates

This codebase names a generator. After you finish, if your work changed any of {{generate_inputs}}, the factory runs
`{{generate_command}}`, and what it writes under {{generate_outputs}} is committed with your work.

Do not write by hand what the generator writes: change its inputs, and leave the writing to it. You may edit a
generated file where this codebase's docs allow it. The generator runs after your edits in the same step, so an edit
to a file it rewrites holds only from the next step on.

If the generator fails, your next attempt is told what it printed. If it changes anything outside
{{generate_outputs}}, your step's work is undone.
