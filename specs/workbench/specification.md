# Specification

Specification of the workbench. Numbered WB-n, never renumbered. Until it joined tomfactory (2026-12-18) these were FR-1 to FR-30, as its run records in `docs/runs/` from before then still say; the factory's own requirements are FR-n in `specs/001-near-loop-factory/spec.md`. The operator's rulings are in `rulings.md`.

## Reading a run's changes (features/reading-a-runs-changes.feature)

- **WB-1. Starting.**
  - `python -m workbench serve --factory <clone> [--token T] [--home <folder>]` serves on `127.0.0.1`, never on
    every address.
  - The port is chosen by the system (port 0).
  - Once listening, it prints `The workbench is at http://127.0.0.1:<port>/?token=<token>`.
- **WB-2. The token.**
  - Without `--token`, each start makes a fresh token with `secrets.token_urlsafe(16)`.
  - **The query token.** A request is answered if it carries the query parameter `token` exactly once, with exactly
    that value.
  - **The cookie.** A request is also answered if all three hold:
    - it carries the cookie `workbench-<port>`, where `<port>` is the workbench's own port;
    - that cookie's value, percent-decoded, is exactly the token;
    - its `Sec-Fetch-Site` header is `same-origin` or `none`.
  - Both comparisons use `secrets.compare_digest`.
  - The reply to `/` asked for with the right query token sets that cookie: the token percent-encoded,
    `HttpOnly; SameSite=Strict; Path=/`, with no expiry, so the browser usually keeps it until it is closed (a browser
    that restores the last session may keep it longer). No other reply sets it.
  - The page takes the token out of its address and never sends it itself. Its requests carry the cookie.
  - The costs of this design, written down:
    - The browser sends the cookie to every server on 127.0.0.1, whatever its port.
    - A page there can overwrite it, which only causes a refusal.
    - `Sec-Fetch-Site` is what keeps such a page's requests out.
    - A browser that does not send `Sec-Fetch-Site` (Firefox before 90, Safari before 16.4) is refused on the cookie
      and must use the address with the token, as today.
  - Any other request gets 403 with the body `{"error": "refused"}`. The factory and the codebase are not consulted
    first.
- **WB-3. The runs.**
  - Runs are read by running exactly `uv run --project <clone> python -m factory status --json --read-only`.
  - Each entry's `run` object gives `id`, `target`, `branch`, `base_commit`, `state`, `outcome`, `request` and
    `created_at`.
  - Each entry's `waiting` is null or an object; the workbench reads its `for` and its words (FR-128).
  - Runs are listed newest first, ordered by `id`, highest first. The list is the factory's newest 10.
  - Each run in the list gives `waiting` (`{"for","says"}` or null) and `stands`: `paused` for a paused dialogue, else
    `waiting for <for>` (answers, agreement, approval), else its outcome, else its state. The page's badge shows
    `stands`, coloured as waiting, as its outcome, or as going.
- **WB-4. A run's files.**
  - If the run's branch is not in its codebase, reply 404 with `run <id>'s branch "<branch>" is not in the codebase`
    and no files.
  - Otherwise the files come from `git diff --name-status --no-renames -z <base_commit> <branch> --`.
  - Kinds: `A` is added, `D` is deleted, any other letter is changed.
  - The files are shown as a folder tree. In each folder, the subfolders and the files are each sorted by name.
  - The run's codebase, branch and base commit are read with `show` (WB-24), so any run the factory holds is found.
- **WB-5. A file's two sides.**
  - Before is `git show <base_commit>:<path>`; after is `git show <branch>:<path>`. Both are decoded as UTF-8 with
    `errors="replace"`.
  - An added file's before and a deleted file's after are `""`, and git is not asked for them.
  - A path that is not among the run's changes gets 404 with `"<path>" is not among run <id>'s changes`.
  - The run's codebase, branch and base commit are read with `show` (WB-24), so any run the factory holds is found.
- **WB-6. Unknown requests.**
  - A refusal is the factory's exit 1 with the refusal as the last non-blank stderr line (`uv run` may write lines
    before it). `show`'s refusal of the run is a 404; `status`'s and `codebases`' refusal of a missing database is an
    empty list (WB-32); any other failure is neither. A run id the factory does not hold gets 404 with
    `the factory holds no run <id>`: `show` refused it (stderr line `factory: there is no run <id>`, FR-146).
  - Any other path gets 404 with `no such page`.
- **WB-7. The workbench changes nothing.**
  - The workbench itself runs only the commands named in WB-3 to WB-5, WB-17 to WB-19, WB-24, WB-28 and WB-31, plus
    `git show-ref --verify --quiet refs/heads/<branch>`.
  - It reads `<clone>/orchestrator/factory.md` (WB-11).
  - It writes nothing to the factory or the codebase. It writes only in its own home (WB-9).
  - It starts the coordinator (WB-10). The coordinator acts with the operator's own Claude Code settings, in Claude
    Code's auto mode (`--permission-mode auto`): Claude Code's own check lets routine actions run and blocks risky
    ones. With `--permission-prompts none`, nothing is ever asked; a blocked action is refused, and shown (WB-12).
  - With `--open`, it asks `webbrowser.open` to open the page's address (WB-23).
- **WB-8. The page.**
  - It is one HTML file with plain JavaScript. It uses Monaco's diff editor for a run's file and Monaco's read-only
    editor for a codebase's file, both from `https://cdn.jsdelivr.net/npm/monaco-editor@0.52.2/min/vs`.
  - It never passes its address (which held the token when the page was opened) to another site.

## Talking to the coordinator (features/talking-to-the-coordinator.feature)

- **WB-9. The home.**
  - `--home <folder>` defaults to `~/.tomfactory/workbench/`.
  - The conversation is kept in `<home>/conversation.json` as `{"session_id": <uuid or null>, "entries": [<entry>...]}`.
  - It is read at start if present. It is written after every new entry: first to `conversation.json.tmp`, then moved
    into place with `os.replace`.
  - The folder is created, with its parents, at the first write. Nothing is written before the first message.
- **WB-10. The coordinator.**
  - It is started only when a message is sent and none is running.
    - The command is exactly
      `claude -p --input-format stream-json --output-format stream-json --verbose --include-partial-messages
      --permission-mode auto --permission-prompts none`.
    - That is followed by `--session-id <new uuid4>` if the conversation has no session yet, and otherwise by
      `--resume <session_id>`.
    - `claude` is found on the PATH. It runs in the folder the workbench was started from.
  - There is at most one. Before starting, the workbench takes an exclusive lock on `<home>/coordinator.lock`
    (`fcntl.flock`, `LOCK_EX | LOCK_NB`) and holds it while the coordinator runs.
  - Each message is one line on its standard input: `{"type":"user","message":{"role":"user","content":<text>}}`.
  - Stopping the workbench closes that input and waits 5 s. If the coordinator is still running, it is killed and
    waited for, and the lock is released.
- **WB-11. The first prompt.**
  - The first message of a conversation with no session is the factory's coordinator command, built from
    `<clone>/orchestrator/factory.md`:
    - Drop the front matter. If the first line is `---`, drop it and every line up to and including the next `---`
      line.
    - Then replace `@TOMFACTORY@` with the clone's absolute path.
    - Then replace `$ARGUMENTS` with the operator's words.
  - Later messages are sent as typed. The entry shown is always what the operator typed.
- **WB-12. Reading the coordinator.** From its standard output, one JSON object per line:
  - A `stream_event` whose event is a `content_block_delta` with a `text_delta` is a piece of the reply.
  - Each `tool_use` block of an `assistant` message is a tool entry.
  - Each `tool_result` block with `is_error` true in a `user` message is a tool error entry. Its text is `content` if
    that is a string, or else its text blocks joined by newlines.
  - Any `result` ends the reply. Its `result` (or `""`) is the reply's text. Its cost is its `total_cost_usd` less
    the one before it from the same coordinator, which reports its total so far (measured 2026-12-17). Its
    `session_id`, if present, becomes the kept session.
  - Everything else, and any line that is not JSON, is ignored.
- **WB-13. Taking a message.** `POST /api/conversation/messages`, with the token (WB-2), with the body
  `{"text": <non-blank string>}`, with an optional `"on_screen"` (WB-20):
  - It answers 202 `{"entry": <the operator's entry>}`.
  - A body that is not such an object gets 400 `a message is a JSON object with its text, as {"text": "..."}`.
  - A bad `on_screen` gets the 400 of WB-20. The text is checked first.
  - While a reply is unfinished, it gets 409 `the coordinator is still replying`.
  - If another workbench holds the lock, it gets 409 `another workbench is talking to the coordinator`.
  - On every refusal, nothing is sent, started or kept.
- **WB-14. The conversation and its events.**
  - `GET /api/conversation` gives `{"entries": [...], "replying": bool}`.
  - `GET /api/conversation/events` is a `text/event-stream` stream. Each event is `event: <kind>\ndata: <json>\n\n`:
    - First `conversation`: the same body as `GET /api/conversation`, taken atomically with subscribing.
    - Then `piece` `{"text"}` for each piece of a reply.
    - Then `entry` (an entry) for each new entry.
    - The comment line `: keepalive` is sent after 15 s with no event.
  - Entries are one of:
    - `{"kind":"operator","text"}`, plus `"on_screen": {"codebase","path","lines": null | {"first","last"}}` when
      something was on screen (WB-20)
    - `{"kind":"tool","name","input"}`
    - `{"kind":"tool_error","text"}`
    - `{"kind":"reply","text","cost_usd"}`
    - `{"kind":"ended"}` (WB-22)
- **WB-15. The conversation pane.**
  - The page shows the conversation beside the runs, the files and the diff.
  - The reply being written appears as its pieces arrive. Each reply, and the reply being written, is drawn as in
    WB-37, and the working line follows WB-36. Each reply shows its cost as `$` with 2 decimals.
  - Tool errors are shown, marked as not done.
  - A refused message shows its error.
  - An `ended` entry is shown as `The coordinator ended before it finished replying.`, marked as an error.
  - An entry of a kind the page does not know is not drawn.
- **WB-16. The API.** One table holds every route, the existing ones included. Every error is `{"error": <message>}`.
  Every request needs the token (WB-2).

  | Method and path | Answer |
  |---|---|
  | GET `/` | the page |
  | GET `/api/runs` | `{"runs":[{"id","codebase","branch","state","outcome","waiting","stands"}]}` |
  | GET `/api/runs/<id>/files` | `{"tree": folder}`, where a folder is `{"name","folders":[folder],"files":[{"name","path","change"}]}`, and `change` is null for a codebase's file |
  | GET `/api/runs/<id>/file?path=` | `{"path","before","after"}` |
  | GET `/api/runs/<id>/story` | WB-25 |
  | GET `/api/runs/<id>/steps/<step_id>` | WB-27 |
  | GET `/api/codebases` | `{"codebases":[<path>]}` (WB-17) |
  | GET `/api/codebases/files?codebase=` | `{"tree": folder}` (WB-18) |
  | GET `/api/codebases/file?codebase=&path=` | `{"path","text"}` (WB-19) |
  | GET `/api/codebases/runs?codebase=` | WB-31 |
  | GET `/api/costs` | WB-29 |
  | GET `/api/conversation` | WB-14 |
  | POST `/api/conversation/messages` | WB-13, WB-20 |
  | GET `/api/conversation/events` | WB-14 |
  | anything else, any method | 404 `no such page` |

## Reading the codebase beside the coordinator (features/reading-the-codebase.feature)

- **WB-17. The codebases.**
  - The codebases are every target the factory holds a run on, read with
    `uv run --project <clone> python -m factory codebases --json --read-only` (FR-191), each once, in the order of its
    newest run. (Q720, operator, 2026-12-18.)
  - A request names a codebase by the query parameter `codebase`, exactly as listed.
  - Any other value, an absent one included, gets 404 `no codebase "<value>" among the factory's runs`.
  - On a factory with no database, the list is empty (WB-32).
- **WB-18. A codebase's files.**
  - They come from `git ls-tree -r --name-only -z HEAD`, run in the codebase. They are decoded as UTF-8 with
    `errors="replace"`.
  - They are the files of its last commit on its current branch. Files not committed, and uncommitted changes, are
    not shown.
  - They are shown as the folder tree of WB-4, with each file's `change` null.
- **WB-19. A codebase file's text.**
  - The text is `git show HEAD:<path>`, decoded as in WB-5.
  - It is answered only for a path among WB-18's names. Any other path gets 404
    `"<path>" is not among the codebase's files`, and git is not asked for it.
- **WB-20. What is on screen.**
  - A message may carry
    `"on_screen": {"codebase": <non-empty string>, "path": <non-empty string>, "lines": {"first": <int>, "last": <int>}}`.
    - `lines` may be absent or null. When given, it holds `1 <= first <= last`.
    - An absent or null `on_screen` means nothing is on screen.
    - Anything else gets 400
      `what is on screen is {"codebase": "...", "path": "..."}, with "lines": {"first": n, "last": n} if lines are chosen`.
    - The workbench does not check the names against the codebases. They are words for the coordinator, like the text.
  - The operator's entry keeps the text as typed and, beside it, what was on screen (WB-14).
  - The coordinator is sent one line naming what is on screen, then a blank line, then the text:
    - `I am reading lines 3 to 5 of app/greet.py, as last committed in the codebase /path/to/codebase.`
    - `I am reading line 4 of app/greet.py, as last committed in the codebase /path/to/codebase.` (when first equals
      last)
    - `I am reading app/greet.py, as last committed in the codebase /path/to/codebase.` (when no lines are chosen)
  - With nothing on screen, the text is sent as typed.
  - In the first prompt (WB-11), `$ARGUMENTS` is replaced by that whole message.
- **WB-21. One page.**
  - The page holds, together:
    - the runs
    - the codebases
    - one files tree, for the run or codebase last chosen
    - one Monaco area, showing a run's file as a diff or a codebase's file read-only
    - the story of the run last chosen (WB-26), in the Monaco area's place until one of its files is chosen
    - a step of that run (WB-27), in a Step tab beside the story
    - the costs of the runs, by codebase (WB-30), in the main area when Costs is chosen
    - a codebase's runs (WB-31), in the main area when its Runs link is chosen
    - the conversation
  - These sit in three panes, the runs and files on the left, the centre, and the conversation on the right, arranged
    as in WB-33.
  - Lines selected in a codebase's file are the lines on screen. A selection that ends at column 1 of a later line
    does not include that line.
  - A run's file names nothing on screen.
  - The operator's entry shows `(<path>, lines <first> to <last>)`, `(<path>, line <n>)` or `(<path>)` beside its text.
  - The run list and the codebases are read again at least every 30 seconds, and nothing else is: a chosen run's
    story, files and step are not reread. A refresh is skipped while the last one's reads are still out. A reply with
    an error leaves either list as last drawn.

## A coordinator that ends (features/a-coordinator-that-ends.feature)

- **WB-22. A coordinator that ends.**
  - When the coordinator's standard output closes, the workbench closes its input and waits 5 s. If the coordinator
    is still running, the workbench kills it and waits for it.
  - The workbench then lets go of the coordinator and releases the lock (WB-10).
  - If a reply was unfinished, the conversation adds `{"kind":"ended"}` and is no longer replying.
  - The next message starts a coordinator again with `--resume <the kept session>`.
  - A coordinator stopped by the workbench itself (WB-10) adds no entry.

## Starting the workbench (features/starting-the-workbench.feature)

- **WB-23. The command and opening the page.**
  - `pyproject.toml` names the command `tomfactory-workbench` as `workbench.cli:main`. It is installed with tomfactory,
    from tomfactory's clone, by `uv tool install --editable .`, which installs both commands (2026-12-18).
  - `tomfactory-workbench serve …` takes the same arguments as `python -m workbench serve …` (WB-1) and does the same.
  - With `--open`: once listening, and after printing WB-1's line, the workbench hands that same address, token
    included, to `webbrowser.open`, once.
  - Without `--open`: it opens nothing.
  - The address is printed either way.

## Reading a run's story (features/reading-a-runs-story.feature)

- **WB-24. A run's story is read.**
  - It is read by running exactly `uv run --project <clone> python -m factory show <id> --json --read-only`, once for
    each `GET /api/runs/<id>/story`, `/steps/<step_id>`, `/files` and `/file`, and `status` is not run for them.
  - The page asks once each time a run is chosen.
  - A run the factory does not hold gets WB-6's 404.
- **WB-25. What the story holds.**
  - `{"run": {"id","asked","state","outcome","reason","target","branch","kind","attempt_limit","started","ended",
    "cost_usd"},
    "waiting": null | {"for","says"}, "plans": [{"version","settled","comment","text"}],
    "questions": [{"question","answer","answered_by"}], "stages": [{"name","by","group","state","tries"}],
    "steps": [{"id","name","persona","attempt","result","failure","seconds","cost_usd",
    "checks":[{"name","passed","smell","note"}],"smells":[{"name","note"}]}]}`, built by the workbench and never the
    factory's JSON passed through.
  - No step's prompt, reply or tokens are in it.
  - `kind` is the factory's `run_kind`. `started` is its `created_at` and `ended` its `ended_at` (null while
    running), as ISO 8601. Stages and each step's checks are in the factory's order, every check included. A stage's
    `state` is one of the factory's `done`, `current`, `to-come`, `failed`, `skipped`.
  - Plans are newest first. `settled` is the factory's decision in plain words: pending is `proposed, not yet
    settled`; agreed; approved; revised is `sent back`; stale is `replanned, as the codebase had moved on`; abandoned.
    Any other value is given as is.
  - Questions and steps are in the factory's order.
  - A step's `result` is `going` while its end is not recorded, otherwise `passed` or `failed`.
  - `seconds` runs from its start to its end, or is null.
  - `cost_usd` is the factory's estimate, or null. The run's `cost_usd` is as in WB-38.
  - `smells` are its checks marked as smells that did not pass.
  - `waiting.says` is the factory's sentence, else its short form, else its key.
- **WB-26. The page shows the story.**
  - Choosing a run shows its story where the Monaco area is, beside its files, until one of its files is chosen.
  - Markdown (the request, the plan versions, a codebase's `.md` files, the coordinator's replies) is shown rendered
    by default, with a Source
    toggle for the raw text (operator, 2026-12-17). Rendered markdown is cleaned before it is drawn, so no text from
    a file or the factory runs in the page; without the libraries it is shown as text. Source wraps its lines.
  - Choosing a codebase clears it.
  - Above the plan, the run's facts: first its cost (WB-38); then target by folder name, with the whole path as
    tooltip; branch; kind; attempt limit; started; how long it took.
  - The stages as cards grouped by `group`. A card is coloured by its state: `done` good, `current` the accent,
    `failed` bad. `to-come` and `skipped` are muted. Any other state is neutral and shown as given.
  - Each step's checks under it, a failed one in the bad colour with its note.
  - Each step's name opens it in a Step tab (WB-27).

## Reading a run's steps (features/reading-a-runs-steps.feature)

- **WB-27. A step in detail.**
  - `GET /api/runs/<id>/steps/<step_id>` gives
    `{"id","name","persona","attempt","result","seconds","cost_usd","failure","checks","asked","produced"}`.
    `checks` is as in WB-25. `asked` is the step's prompt, `""` for a step the factory ran itself (`persona` null).
    `produced` is the factory's object as given.
  - A step id not among that run's steps gets 404 `no step <step_id> among run <id>'s steps`. A run the factory
    does not hold gets WB-6's 404.
  - The page shows it in a Step tab:
    - its facts and checks
    - **Asked**, folded at each `## ` line outside a fenced block, each section closed, with its size, rendered as
      markdown
    - **Produced**, each field under its name: strings as markdown, lists as lists, anything else as indented JSON
    - a code step's strings as source

## Reading what the runs cost (features/reading-what-runs-cost.feature)

- **WB-28. The costs are read.**
  - They are read by running exactly `uv run --project <clone> python -m factory costs --json --read-only`, once for
    each `GET /api/costs`. `status` is not run.
  - Each entry gives `id`, `target`, `kind`, `state`, `outcome`, `created_at`, `phases`
    `{design, tests_and_build, review_and_docs}`, `total`, `change_size` (null, or `{code, tests, docs, other}`, each
    `{added, removed, files}`) and `operator_answers` (measured 2026-12-17).
- **WB-29. What the costs hold.**
  - `GET /api/costs` gives `{"codebases": [{"codebase", "trend": {"per_run", "per_100_lines"}, "runs": [{"id",
    "date","kind","outcome","total","design","tests_and_build","review_and_docs","lines","per_100_lines",
    "operator_answers"}]}]}`, where each trend is `{"recent","earlier"}`, each `{"runs","valued","median"}`. It is
    built by the workbench and never the factory's JSON passed through.
  - Codebases are in the order of each one's newest run, and runs are newest first by `id`.
  - `date` is the UTC day of `created_at`, as `YYYY-MM-DD`.
  - `outcome` is the factory's outcome, or its `state` while it has none.
  - `lines` is `{"code","tests","docs"}`, each added plus removed, or null with no change size.
  - `per_100_lines` is `total × 100 / lines.code`, or null with no change size or no code lines.
  - The trend: over the codebase's accepted runs, newest first, the newest 10 against the 10 before them. For each
    window, `runs` (accepted runs in it), `valued` (how many had a value) and `median` (of those values; null if
    none). Once for `per_run` (`total`) and once for `per_100_lines`.
  - The token is checked first; without it, the factory is not asked.
- **WB-30. The page shows the costs.**
  - A Costs entry at the top of the left column.
  - Per codebase: its folder name, with the whole path as tooltip, then two trend sentences, as
    `Median cost per run: $4.73 over the last 5 accepted runs; nothing earlier to compare with.` or
    `… against $6.99 over the 7 before them: up 12%.` (the percentage rounded to a whole percent), then a table of
    run, date, kind, outcome, cost, design, tests and build, review and docs, code lines, test lines, doc lines, per
    100 lines and questions.
  - Numbers are right-aligned and money is `$0.00`. A rejected run is marked in the bad colour at its left edge.
  - Choosing a run opens its story (WB-26).

## Reading a codebase's runs (features/reading-a-codebases-runs.feature)

- **WB-31. A codebase's runs.**
  - `GET /api/codebases/runs?codebase=<path>` runs exactly
    `uv run --project <clone> python -m factory status --target <path> --json --read-only`, once per request. It gives
    `{"codebase": <path>, "runs": [{"id","codebase","branch","state","outcome","waiting","stands","asked","date"}]}`:
    every run the
    factory holds on that codebase, newest first by `id`. `asked` is the run's whole request. `date` is the UTC day of
    its `created_at`, as `YYYY-MM-DD`.
  - A `codebase` that is absent, empty or not an absolute path gets 404
    `the factory holds no run on the codebase "<value>"`, and the factory is not asked. Requiring an absolute path also
    keeps a value such as `--limit` or `-h` from reaching `status --target <value>` as an option, so the check must
    not be relaxed. A codebase the factory holds no run on gets the same 404.
  - The token is checked first (WB-2).
  - The page: each codebase in the left column (WB-17) has a Runs link. Choosing it shows that codebase's runs in the
    main area, each with its number, the first line of what it was asked, its badge as the run list shows it (WB-3),
    and its date. Choosing a run opens it as the run list does (WB-26).

## A first look (features/a-first-look.feature)

- **WB-32. A factory with no runs yet.**
  - When `status` or `codebases` refuses because the factory has no database (exit 1, last non-blank stderr line
    `factory: there is no factory database in <home> to read`, FR-146), the workbench reads it as no runs and no
    codebases.
  - `/api/runs` and `/api/codebases` then answer 200 with empty lists. A codebase's runs, files or file get their 404s
    (WB-31, WB-17). The factory is not changed.
  - With no runs, the run list says `The factory has no runs yet. Ask the coordinator to start one.` A reply with an
    error never reads as no runs.

## Reopening the page (features/reopening-the-page.feature)

- Reloading the page, or opening its bare address in a new tab of the same browser, is let in on the cookie (WB-2).

## Reading and arranging the page (features/arranging-the-page.feature, features/folding-a-codebases-files.feature, features/reading-the-coordinators-replies.feature, features/a-runs-cost-at-a-glance.feature)

- **WB-33. Pane states.**
  - Side panes are normal, maximised or collapsed. The centre is normal or maximised, and offers no way to collapse.
  - At most one pane is maximised. It fills the page but for a rail for each other pane.
  - A collapsed pane shows only a rail, named `Runs` (left) or `Coordinator` (right), and the centre takes its room.
    The centre's rail is named `Main`.
  - Choosing a rail brings that pane back to normal and ends any maximised pane.
  - Panes are not dragged. (The operator, 2026-12-20.)
- **WB-34. The arrangement is remembered.**
  - It is stored in the browser under `workbench.arrangement` as an object with the keys `left`, `centre` and
    `right`, and read when the page opens.
  - A stored value that is not trusted is ignored, and the page opens with all three panes normal. A value is not
    trusted when it:
    - is not JSON;
    - is not such an object;
    - names a state not in that pane's list;
    - collapses the centre;
    - maximises two panes.
  - Later versions of the page must still read this shape.
- **WB-35. Folders fold.** In the files tree, each folder folds and opens when chosen. A codebase's folders open
  folded; a run's changed-files tree opens unfolded.
- **WB-36. The coordinator is working.** While a reply is unfinished, the conversation shows
  `The coordinator is working…`. A reply counts as unfinished from WB-14's `replying` when the page connects, and
  after that from the operator's entry until a `reply` or `ended` entry.
- **WB-37. Replies are rendered.** Each reply, and the reply being written, is markdown rendered and cleaned as in
  WB-26, with a Source toggle. Its source wraps. Nothing in a reply runs in the page.
- **WB-38. A run's cost.**
  - The story's `run.cost_usd` is the sum of its steps' `cost_usd`, skipping null ones: the same sum as the factory's
    `costs` total. It is null when no step has a cost.
  - The page shows it first among the run's facts, as `Cost` (`Cost so far` while the run is going), in the form
    `$0.00`. It is not shown when null.
