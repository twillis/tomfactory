# Contract: Commands

The operator uses the factory through one command, written `factory` in the tables below and run as `uv run python -m factory …` from the factory's repository. Each command calls one operation in `factory/operations.py`, which returns plain data; `cli.py` only turns that data into text. Every command prints plain text for a person. `--json` on `plan`, `status` and `show` prints the same information as JSON.

The factory's home directory is `~/.tomfactory` unless `TOMFACTORY_HOME` is set. It holds `factory.db`, `ideals.md`, a folder per run with logs, raw event files and a snapshot, and each run's checkout under `workspaces/`.

## Commands that start or steer a run

| Command | What it does | Returns |
|---------|--------------|---------|
| `factory init-target <dir>` | Creates a git repository at `<dir>` with a default `.factory.toml` and one commit. Refuses if `<dir>` already has content. | At once |
| `factory request "<text>" --target <dir> [--attempts N] [--kind change\|tidy-tests\|tidy-code]` | Creates a run, creates its checkout, starts the plan step in the background. `--attempts` sets how many times any one step may run (default 3). `--kind tidy-tests` or `--kind tidy-code` makes it a run that must not alter behaviour; the default is `change`. Refuses if another run has not ended (FR-033), if `<dir>` is not a git repository with a committed `.factory.toml`, if the text is empty, or, recording nothing, while one of the codebase's features is not signed off as it stands (FR-204). | At once, printing the run id |
| `factory plan [<run>]` | Prints the current plan, how it addresses the ideals, and any conflicts. | At once |
| `factory agree [<run>] [--take <number> ...]` | Agrees to the proposed plan; the run then waits for approval. Each `--take` takes the plan's note of that number into it: the version read is recorded `superseded`, a new version holding the taken notes is recorded agreed, and no planning round runs. Refuses a number the plan has no note for. | At once |
| `factory approve [<run>]` | Approves the waiting plan and starts the unattended cycle in the background. Refuses unless the run is awaiting approval. Where the codebase has moved and the run starts again from its head, refuses, the run still waiting, while a feature there is not signed off as it stands (FR-204). | At once |
| `factory revise [<run>] "<comment>"` | Sends the plan back with a comment and starts a new plan step in the background. | At once |
| `factory answer [<run>] "<text>"` | Answers the question a run is waiting on; the step that asked runs again with the answer, in the background. Refuses if no question is waiting. | At once |
| `factory abandon [<run>]` | Ends a run that is awaiting approval as rejected, reason "abandoned by operator", and removes its checkout. | At once |
| `factory resume [<run>]` | Carries on a run that ended as needs-me, from the step it stopped at, in the background. Discards whatever that step left uncommitted; keeps everything committed before it. Refuses any other run, one whose checkout is gone, or while another run is open; and, where it would start again from a moved head, while a feature there is not signed off as it stands (FR-204), the run still needs-me. | At once |
| `factory stop [<run>]` | Stops a run that is `planning` or `working`: ends every process it started, ends the run as needs-me, reason "stopped by operator". | When everything has stopped |
| `factory scenarios <feature> --target <dir>` | Prints the feature file as Markdown, to relay to the operator, and on standard error the `factory sign-off` command with its fingerprint (FR-202). Refuses a missing file, or one that is not a `.feature`. Touches only the codebase. | At once |
| `factory sign-off <feature> "<words>" --shown <fingerprint> --target <dir>` | Records the operator's sign-off beside the feature, `x.sign-offs.json`, and commits both (FR-203). With `--before-records YYYY-MM-DD [--ruling TEXT]` in place of the words and `--shown`, records once a feature agreed before records were kept. Refuses both forms at once, neither, and each refusal FR-203 names. Touches only the codebase: it never starts a queued run. | At once |

`<run>` is optional everywhere; without it the command applies to the most recent run.

A request made while a run holds the line is queued, and starts by itself when its turn comes. A queued request that can no longer start, as when a feature at the head then is not signed off as it stands (FR-204), ends needs-me with the reason; abandon it and request again.

## Commands that read

| Command | What it shows |
|---------|---------------|
| `factory status` | One line per recent run: id, state or outcome, current step and how long it has been running, the first words of the request. Answers "what is it doing now" (SC-005). |
| `factory show [<run>]` | The whole run: request, plan versions with comments, every step attempt in order with the persona that carried it out, what it was asked, what it produced, duration and check result, then outcome and reason (FR-026, FR-028). `--step <id>` prints one step record in full, by the id shown in the listing. The listing includes the attempt limit and the ideals in effect. |
| `factory watch [<run>]` | Prints events as they are recorded until the run waits or ends. |
| `factory ideals` | Prints the path of `ideals.md` and its current text. `--edit` opens it in `$EDITOR`. |
| `factory doctor` | Checks that git, the agent command and the notification command are available, that the agent command can answer a one-line prompt, and that the home directory is writable. |

## Exit codes

| Code | Meaning |
|------|---------|
| 0 | The command did what was asked |
| 1 | The command refused, and printed why (for example "run 4 is still in progress") |
| 2 | The command was used wrongly (bad arguments) |

## Notifications

Two desktop notifications are sent, each also recorded as an event:

- **Waiting for you**: "Run 7: plan ready — waiting for you" plus the first words of the request.
- **Run ended**: "Run 7: accepted" (or rejected / needs-me) plus the reason. Sent for every ending, including a stop and an interrupted run.

## What the operator does with a finished run

An accepted run leaves its changes on the branch named in `factory show`. The operator merges that branch into the target codebase by hand. The factory never merges (spec Assumptions).
