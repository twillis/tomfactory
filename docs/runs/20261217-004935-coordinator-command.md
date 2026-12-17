# Run 244

*A change run, started 2026-12-17 00:49 UTC.*

## The request

Ask (from the operator, through the orchestrator): typing `tomfactory` opens Claude Code as the factory's coordinator, and the playbook reads the operator's own rules from a file outside the repository.

The operator's idea, 2026-12-16, now in `docs/backlog.md` under "From the operator, 2026-12-16" (its first entry): "running tomfactory with no args opens claude with the `/factory` command". The orchestrator role that `/factory` loads (`orchestrator/factory.md`, `orchestrator/playbook.md`) today has to be installed into Claude Code's own folder by `orchestrator/install.sh`, so a fresh clone does not have it. And some of what a coordinator must know is one operator's, not the factory's: how they want to be asked, and names that must never reach this public repository. The operator ruled that those live in a file of their own, read "if this file exists, use it too".

The shape, for the dialogue to settle in detail:
1. A `tomfactory` command. With no arguments it starts an interactive Claude Code session whose first prompt is `orchestrator/factory.md` with this clone's path filled in, as `install.sh` fills it, and nothing installed anywhere. Any words after `tomfactory` become the command's "What I want" (`$ARGUMENTS`), so `tomfactory status` works as `/factory status` does. It runs on the operator's Claude Code subscription; no API key. `install.sh` stays, for operators who want `/factory` inside a session they already have.
2. The playbook's "Start of a session" first reads `operator.md` in the factory's home (`config.home()`, `~/.tomfactory` by default) when it exists, and says that where it disagrees with the playbook, it wins. The playbook's "How to talk to him" section moves there: the playbook keeps a pointer, not the rules. The file is the operator's: it is never copied into the repository, a run's inputs, or a test.
3. Tests do not start Claude Code: they check the command line the launcher would run.

Measured on main at c7954c0: 1,083 tests pass; the highest requirement is FR-185, so this is FR-186. `claude --help` gives `claude [options] [command] [prompt]`, where a prompt starts an interactive session with it. `pyproject.toml` has no `[project.scripts]`; the factory runs as `python -m factory` (`factory/cli.py`, `PROG`). `orchestrator/factory.md` holds `@TOMFACTORY@` for the clone's path and `$ARGUMENTS`; `install.sh` substitutes the path with `sed`. None of the hand-built files (`.factory.toml`) needs to change. The README's "Driving it from Claude Code: `/factory`" section (line 73) is the place to say how to get the command (for example `uv tool install --editable .`). `tomfactory --web` is a later idea in the same backlog section and is not part of this run.

## The dialogue

### Round 1

The analyst:

- Asked (Q704): The run moves the playbook's "How to talk to him" section (orchestrator/playbook.md, line 243: phone-sized messages, one question at a time with a recommended choice) into ~/.tomfactory/operator.md, a file the run may not write. Who puts those rules into operator.md? a) you write it yourself after the merge, from the removed text, which the run's record quotes (recommended: smallest, and nothing about you stays in the repo)  b) the repo ships a generic example file (orchestrator/operator.example.md) that you copy  c) tomfactory creates operator.md from that example the first time it starts, if there isn't one  d) discuss
  Answered by the operator: a. The operator's ~/.tomfactory/operator.md already exists, reviewed by him on 2026-12-16, and holds every rule of the playbook's "How to talk to him" section (the orchestrator compared them line by line). Nothing about him stays in the repository; the run only removes the section and leaves the pointer.
  Checked against the rulings: Read the operator's 2026-12-16 entry in docs/backlog.md under 'From the operator, 2026-12-16' ("the 'How to talk to him' section moves out of the playbook into it"), the ask's point 2 ("never copied into the repository, a run's inputs, or a test"), and the playbook's 'Recording his rulings' section. They settle that the section leaves the playbook and that the file stays out of the repository. None says who writes the file first, or whether the repo ships an example.
- Asked for a measurement (Q705): On this machine's Claude Code, with ANTHROPIC_API_KEY unset, from a scratch directory: run `claude "$(sed 's|@TOMFACTORY@|/tmp/x|g' orchestrator/factory.md)"` (the whole file, front matter included, as the trailing prompt argument) and report whether Claude Code rejects it as an unknown option or starts an interactive session with it as the first prompt. Then run the same command with `--` before the prompt argument and report the same. Record `claude --version`.
  Answered by the orchestrator: Measured 2026-12-16, Claude Code 2.1.351, ANTHROPIC_API_KEY unset, from a scratch directory, under a terminal (`script`). Without `--`, Claude Code refuses before starting: `error: unknown option '--- description: Orchestrate tomfactory on a target codebase …'`, because the front matter's leading `---` reads as an option. With `--` before the prompt it starts an interactive session; in a folder it has not seen before, it first shows its workspace-trust question ("Is this a project you created or one you trust?"), and the prompt follows. So the launcher must put `--` before the prompt (or drop the front matter, which only `/factory` needs).

The planner (aligned: yes; how much dialogue this needs: None: the ask gives the shape, the measured facts (FR-185 the highest, `claude [prompt]` opens an interactive session, no `[project.scripts]`) and the operator's ruling on `operator.md`, so nothing is left that only the asker can answer.):

- nothing to raise

The architect:

- Blocking: factory/coordinator.py repeats agent.without_front_matter (factory/agent.py:189, already used by speckit.py:146) and the literal "claude" that agent.PROGRAM (factory/agent.py:21) names, against S9's 'MUST NOT add code that repeats what existing code already does': call agent.without_front_matter(text).lstrip() and use agent.PROGRAM for which, execvp and the command line.
- A note for the planner: Put the interactive command line in factory/agent.py, beside ISOLATION and MODELS, as e.g. agent.interactive(prompt) -> [PROGRAM, prompt], so Claude Code's CLI shape keeps its one home and coordinator.py only gathers words and hands over the terminal (ideal: layers with explicit interfaces; coupling to the vendor in one place).
- A note for the planner: Name the orchestrator directory in factory/config.py beside PERSONAS_DIR and PROMPTS_DIR (e.g. ORCHESTRATOR_DIR = PACKAGE_DIR.parent / "orchestrator") instead of a CLONE computed again in coordinator.py; the clone's path for @TOMFACTORY@ can stay PACKAGE_DIR.parent.
- A note for the planner: Test case 5 in tests/test_coordinator.py checks that code which never reads operator.md doesn't leak it, so it cannot fail; the planner may drop it under S9's proportionate tests, since case 6 and 'no code reads that file' already carry the privacy part of the ruling.
- A note for the planner: When closing the backlog, close the whole first entry under 'From the operator, 2026-12-16', including 'The playbook keeps only what holds for any operator… Fits several operators sharing one factory.'; the proposed 'him' tidy is that entry's remainder and should not be added again as a new item.

The plan check:

- Asked for a measurement (Q706): In a clone of tomfactory at main (c7954c0), run `uv tool install --editable .`, then run `$(uv tool dir)/tomfactory/bin/python -c "import factory.config as c; print(c.PACKAGE_DIR)"` and report the printed path. The plan expects `<clone>/factory`; any path under the tool's site-packages means the launcher cannot find `orchestrator/factory.md`.
  Answered by the orchestrator: Measured 2026-12-16 in a throwaway worktree at c7954c0, with a scratch UV_TOOL_DIR and UV_TOOL_BIN_DIR so nothing was installed for the operator. As main stands, `uv tool install --editable .` refuses: "No executables are provided by package `tomfactory`; removing tool". With a `[project.scripts]` entry added (`tomfactory = "factory.cli:main"`, for the probe only) it installs one executable, and the tool's python prints `factory.config.PACKAGE_DIR` as `<clone>/factory` (`.../probe244/clone/factory`); `factory.__file__` is `<clone>/factory/__init__.py`. The editable install resolves to the clone, so `orchestrator/factory.md` is found.
- Blocking: Test case 1 (tests/test_coordinator.py) says the prompt has "What I want: status" (or "What I want: " for no words) "at the end". But orchestrator/factory.md ends with a newline after `$ARGUMENTS`, so `first_prompt` returns text ending in "\n", and a test using `endswith` cannot pass. Stripping in the launcher is not the fix either: for no words it would turn "What I want: " into "What I want:". Fix: the test checks the prompt's last line, `prompt.splitlines()[-1] == "What I want: " + " ".join(words)`. Each parametrised case gives the expected last line: "What I want: ", "What I want: status" and "What I want: the next capability".
- A note for the planner: Test case 5 (the operator's marker is not in the command line) fails before the build only because the module does not exist yet. With any launcher that never reads operator.md it passes, so it guards "no code reads that file" rather than showing a behaviour. The plan should say so, or drop it to match S9's "test volume proportionate".
- A note for the planner: The playbook's opening (orchestrator/playbook.md:10-11) says "It is what `/factory` loads". After this run, `tomfactory` loads it too, so that sentence should name both.
- A note for the planner: Lines 111-112 of the playbook, under "In a dialogue", still say "short messages he can answer from his phone". That is one operator's habit from the section being moved. It can stay, because the FR-121 test pins nearby text, but the architect's pronoun tidy should cover that line as well.
- A note for the planner: Under test case 2, `main` falls through and returns None after the patched `execvp`. The `-> int` annotation is untrue on that path, which only matters for readers; the console script exits 0 on None, so the build is unaffected.
- A note for the planner: I followed the refusal's remedy ("uv tool install --editable ." from the clone): it leads to a working install and loses nothing, provided the measurement above shows PACKAGE_DIR inside the clone.
- A note for the planner: FR-186's clause "in the directory it was run from" has no planned test. It holds through `execvp` and needs none beyond case 2, which shows `execvp` is called with no change of directory.
- A note for the planner: The ask's dependency list is right. The README module-map test (tests/test_docs.py) is the one item it missed, and the plan has already added it.

### Round 2

The analyst:

- nothing to raise

The planner (aligned: yes; how much dialogue this needs: No more dialogue: the operator's ruling on operator.md, the two measurements (Q705: `--` before the prompt; Q706: the editable install resolves to the clone) and the round-1 points settle everything, so this round takes or declines each point and proposes the plan.):

- Declined, with its reason: The plan check's note on `main`'s `-> int` annotation: kept, because in a real run `os.execvp` replaces the process and never returns, so `int` is true of every path that returns. The plan marks that line `# does not return`.
- Declined, with its reason: The architect's 'him' tidy for the backlog: not added, because the closed entry's own words ('The playbook keeps only what holds for any operator… Fits several operators sharing one factory') are a ruling applied whole, so this run makes the pronoun change (part 3) instead of leaving it for later.

The architect:

- A note for the planner: In tests/test_who_answered.py, rename test_the_playbook_says_to_answer_measurements_as_the_orchestrator_and_his_answers_as_his (line 120) together with its assertion's change to "as theirs", so the test's name still says what it pins (ideal: code a newcomer can read without running it).

The plan check:

- A note for the planner: Verified by reading factory/agent.py:189 and orchestrator/factory.md: without_front_matter splits on the first two '---' (the description line has only an em dash), so after .lstrip() the prompt starts 'Act as tomfactory's orchestrator', and splitlines()[-1] is 'What I want: ' + the words, as test case 1 expects.
- A note for the planner: Verified: test case 2's expected ('claude', ['claude', '--', prompt]) matches agent.PROGRAM = "claude" (factory/agent.py:21) and the planned interactive(); the refusal texts contain 'claude', 'PATH' and 'orchestrator/factory.md', as test 3 looks for, and 3(a) reaches the which() check because the real COMMAND_FILE exists.
- A note for the planner: Each part of test 5 fails before the build: the playbook has whole-word 'him' (lines 17, 63, 104, 243), 'present them one at a time' (line 250, in the removed section), and no '## How to talk to the operator'.
- A note for the planner: Existing playbook pins survive the rewrite: FR-121's 'one\n  at a time' is kept, FR-130/135's strings are untouched, FR-139's 'as theirs' comes from line 116's new wording, and no test pins the heading '## Recording his rulings', which the pronoun change renames.
- A note for the planner: Test 5 checks only \bhim\b, so a leftover 'he' or 'his' (lines 34, 39, 124 'He agrees', 235 'Recording his rulings', among others) would pass. Since the plan applies the they/them rewrite to the whole playbook, a case-insensitive \b(he|him|his)\b check would test that whole ruling.
- A note for the planner: factory/agent.py's module docstring (lines 3-9) says the program is 'run non-interactively' and that callers ask only to 'run this persona on this task'; once interactive() is added, it should also mention the interactive command line the tomfactory command uses.
- A note for the planner: The FR-139 test's name, test_the_playbook_says_to_answer_measurements_as_the_orchestrator_and_his_answers_as_his, could be renamed to match its new 'as theirs' assertion; this is wording only.
- A note for the planner: Outside this change (a backlog note at most): specs/001-near-loop-factory/changes/2026-11-25-one-decision-one-question.md:61 and specs/005-planning-is-a-dialogue/spec.md:6,96 still say 'from his phone'; they are history and the run does not touch them.

The planner proposed plan version 1; it was agreed, and approved.

## The approved plan (version 1)

#### FR-186: `tomfactory` opens Claude Code as the coordinator; the operator's own rules live in `operator.md`

##### Who it is for, and what they can do after

The operator, and any operator sharing a clone. Today `/factory` works only after `orchestrator/install.sh` has copied the command into Claude Code's folder. After this run, typing `tomfactory` (or `tomfactory status`) in a codebase opens Claude Code as the coordinator, with nothing installed. Their own rules (how they want to be asked, and names that must never reach this public repository) live in a file of their own, outside the repository. The playbook keeps only what holds for any operator.

##### Rulings applied

- **The operator, 2026-12-16.** Recorded in `docs/backlog.md` under "From the operator, 2026-12-16 (ideas, not yet asked for)", first entry, and in this run's ask. It says:
  - "The playbook keeps only what holds for any operator and says: if `~/.tomfactory/operator.md` exists, read it too, and it wins."
  - The "How to talk to him" section moves out.
  - The file is never copied into the repository, a run's inputs or a test.
  - Applied whole in parts 3 and 5:
    - the start of a session reads the file;
    - the section is reduced to a pointer;
    - the playbook's one other per-operator habit (lines 111-112, "short messages he can answer from his phone") is rewritten;
    - the playbook speaks of "the operator" (they/them) in place of he/him/his, so it holds for several operators sharing one factory.
- **The operator's answer to Q704 (this dialogue, round 1): a.** Their `~/.tomfactory/operator.md` already exists, holding every rule of the section. The run only removes the section and leaves the pointer. Nothing ships an example.
- **The ask:** it runs on the subscription with no API key; `install.sh` stays; tests do not start Claude Code.
- **Measured, Q705 (Claude Code 2.1.351):** a prompt argument starting with `---` is refused as an unknown option, and `--` before the prompt starts an interactive session with it.
- **Measured, Q706:**
  - `uv tool install --editable .` refuses with no `[project.scripts]`.
  - With the entry, it installs `tomfactory`, and `config.PACKAGE_DIR` is `<clone>/factory`.

##### What the change depends on (presumed to work)

- `config.PACKAGE_DIR` and `config.home()` (`factory/config.py`).
- `agent.PROGRAM` and `agent.without_front_matter` (`factory/agent.py`).
- `orchestrator/factory.md` and its `@TOMFACTORY@` / `$ARGUMENTS` placeholders, unchanged.
- `claude -- <prompt>` opens an interactive session (Q705).

The ask's list missed two tests that need changes:
- `tests/test_docs.py::test_the_readme_names_every_command_step_input_and_module` needs a README row for the new module (part 4).
- `tests/test_who_answered.py` (FR-139) pins the playbook phrase "as his", which the pronoun change rewrites (part 5).

##### 1. Code (builder)

**`factory/config.py`**: beside `PERSONAS_DIR` and `PROMPTS_DIR`:

```python
ORCHESTRATOR_DIR = PACKAGE_DIR.parent / "orchestrator"
```

**`factory/agent.py`**: beside `ISOLATION` and `MODELS`, so Claude Code's command-line shape keeps its one home:

```python
def interactive(prompt) -> list[str]:
    """The command line that opens an interactive session whose first prompt is `prompt`."""
    return [PROGRAM, "--", prompt]        # `--`: a prompt is never read as an option (measured 2026-12-16)
```

**`factory/coordinator.py`** (new): the presentation layer, beside `cli.py`. It decides nothing: it gathers the words, fills in the command's text and hands the terminal to Claude Code. No rules, no records, no database.

```python
"""Presentation: the `tomfactory` command, which opens Claude Code as the factory's coordinator (FR-186)."""
import os
import shutil
import sys

from factory import agent, config

COMMAND_FILE = config.ORCHESTRATOR_DIR / "factory.md"


def first_prompt(words) -> str:
    """The /factory command's text, as install.sh fills it in, without its front matter, with `words` as what I want."""
    body = agent.without_front_matter(COMMAND_FILE.read_text()).lstrip()
    with_clone = body.replace("@TOMFACTORY@", str(config.PACKAGE_DIR.parent))
    return with_clone.replace("$ARGUMENTS", " ".join(words))


def main(argv=None) -> int:
    words = sys.argv[1:] if argv is None else argv
    if not COMMAND_FILE.exists():
        return refuse(f"no orchestrator/factory.md beside the factory at {config.PACKAGE_DIR.parent}; "
                      "install it from its clone, editable: uv tool install --editable .")
    if shutil.which(agent.PROGRAM) is None:
        return refuse(f"Claude Code's `{agent.PROGRAM}` is not on the PATH")
    os.execvp(agent.PROGRAM, agent.interactive(first_prompt(words)))     # does not return


def refuse(reason) -> int:
    print(f"{PROG}: {reason}", file=sys.stderr)
    return 1
```

- Plus `PROG = "tomfactory"`.
- `os.execvp` replaces the process, so Claude Code owns the terminal and keeps the working directory. `factory.md`'s "the current directory if it has a `.factory.toml`" therefore still holds.
- It is called through `os` so a test can patch `factory.coordinator.os.execvp`.
- Words are passed as given: `tomfactory --help` becomes "What I want: --help". `--web` is a later run.
- Nothing here reads `operator.md`. The coordinator session reads it, told to by the playbook.

**Where it differs from `install.sh`, which it carries over:**
- It drops the front matter (`description`, `argument-hint`). Only a slash command reads it, and as a prompt it was refused as an option (Q705).
- It substitutes `$ARGUMENTS` itself; in `/factory`, Claude Code does.
- The path is `PACKAGE_DIR.parent`, resolved through symlinks. `install.sh` uses `cd .. && pwd`, which keeps them: same clone, possibly a different spelling.
- It fills in the path in Python, not `sed`. That is a second home for the substitution, accepted because the ask keeps `install.sh`. It is listed as a tidy (part 6).

##### 2. The command: `pyproject.toml` (builder)

```toml
[project.scripts]
tomfactory = "factory.coordinator:main"
```

- `uv sync` installs it into `.venv/bin/`.
- `uv tool install --editable .` puts it on the operator's PATH (Q706).

##### 3. The playbook: `orchestrator/playbook.md` (builder)

- **Lines 10-11:** "It is what `/factory` loads" becomes "It is what `/factory` and the `tomfactory` command load".
- **"Start of a session":** a new item 1, with the others renumbered:

  > If `operator.md` exists in the factory's home (`$TOMFACTORY_HOME`, else `~/.tomfactory`), read it first and follow it too. It is the operator's own: how they want to be asked, and names that must never reach this repository. Where it disagrees with this playbook, it wins. Never copy it, or anything from it, into a repository, a request or a run.

- **"## How to talk to him"** becomes "## How to talk to the operator", holding only:

  > The operator's own rules for this are in their `operator.md` (Start of a session), not here.

  Its four bullets, including the 2026-11-28 quote, are removed.
- **Lines 111-112 ("In a dialogue"):** "Walk him through the questions one\n  at a time, in short messages he can answer from his phone in a word or a letter: never the whole batch at once." becomes "Walk the operator through the questions one\n  at a time, as their `operator.md` asks: never the whole batch at once." Keep the line break after "one": FR-121's test pins "one\n  at a time".
- **Throughout:** every he/him/his that means the operator becomes "the operator" or they/them/their/theirs, in plain sentences.
  - Line 116's "his answers go in as his" becomes "their answers go in as theirs".
  - Line 119's "under his name … his answers as his feedback" becomes "under their name … their answers as their feedback".
- `factory.md` is unchanged. It already says to read the playbook first.

##### 4. Documents

**`README.md`** (builder), section "Driving it from Claude Code: `/factory`":
- Add "The quickest way: `tomfactory`":
  - `uv tool install --editable .` in the clone after `uv sync`.
  - Then `tomfactory`, `tomfactory status` or `tomfactory the next capability in the run order`, run in the codebase to be built.
  - It runs on your Claude Code subscription and installs nothing into Claude Code. It needs the editable install to find `orchestrator/`.
  - `install.sh` stays, for `/factory` inside an existing session.
- The `playbook.md` bullet no longer says it holds how to talk to you.
- Add: your own rules go in `~/.tomfactory/operator.md` (or `$TOMFACTORY_HOME/operator.md`). It is read first and wins, and is never committed.
- "When you change how you want it to work, change `orchestrator/playbook.md`" becomes: what holds for any operator goes in the playbook; what is yours goes in `operator.md`.
- In the module map, add the row: `| \`coordinator.py\` | presentation | The \`tomfactory\` command: opens Claude Code as the coordinator. No rules. |`

**`specs/001-near-loop-factory/spec.md`** (builder): add FR-186 after FR-185, citing the operator's 2026-12-16 idea and this run:

> `tomfactory` MUST start an interactive Claude Code session, in the directory it was run from and installing nothing, whose first prompt is `orchestrator/factory.md` without its front matter, with the clone's path for `@TOMFACTORY@` and the words given after `tomfactory` (none: empty) for `$ARGUMENTS`. It MUST refuse, exit 1, naming why, when `claude` is not on the PATH or the command file is not beside the factory. The playbook's start of a session MUST first read `operator.md` in the factory's home when it exists, and say that it wins where it disagrees. The operator's rules for how they are talked to live there, not in the playbook, and the playbook speaks of "the operator". No code reads that file.

**`specs/001-near-loop-factory/plan.md`** (builder): add `coordinator.py` to the layer table (Presentation, beside `cli.py`) and to the source tree.

**`CHANGELOG.md`** (documenter): the entry.

##### 5. Tests (test writer)

In `tests/test_coordinator.py`, every test is `@pytest.mark.fr("FR-186")`. No test starts Claude Code: `os.execvp` and `shutil.which` are patched on `factory.coordinator`.

1. **The first prompt**, parametrised over (`words`, expected last line):
   - `[]` → "What I want: "
   - `["status"]` → "What I want: status"
   - `["the", "next", "capability"]` → "What I want: the next capability"

   For each, `prompt = first_prompt(words)` and `prompt.splitlines()[-1]` equals the expected line. The prompt:
   - contains `str(config.PACKAGE_DIR.parent)`;
   - contains neither `@TOMFACTORY@` nor `$ARGUMENTS`, nor `argument-hint:`;
   - starts with "Act as tomfactory's orchestrator".
2. **It hands over to Claude Code:** with `which` giving a path and `execvp` recording its arguments, `main(["status"])` calls `execvp` once with `("claude", ["claude", "--", first_prompt(["status"])])`. The literal pins the measured CLI shape, and no change of directory is made. This is the FR's "directory it was run from", which needs no other test.
3. **Refusals**, parametrised. Each returns 1, its stderr starts with `tomfactory: `, and `execvp` is never called.
   - (a) `which` returns None: the stderr names `claude` and the PATH.
   - (b) `coordinator.COMMAND_FILE` is patched to a missing path under `tmp_path`: the stderr names `orchestrator/factory.md`.
4. **The command exists:** `tomllib` reads `pyproject.toml`, and `[project.scripts]["tomfactory"] == "factory.coordinator:main"`.
5. **The playbook:**
   - its "## Start of a session" section (up to "## Writing a request") names `operator.md` and says it wins;
   - it has no "## How to talk to him" and no "present them one at a time";
   - a "## How to talk to the operator" heading is followed by a pointer naming `operator.md`;
   - it has no whole word "him" (regex `\bhim\b`).

**`tests/test_who_answered.py`** (FR-139, existing): the assertion `"as his" in in_a_dialogue` becomes `"as theirs" in in_a_dialogue`. The same rule is pinned against the new wording; it is not weakened.

The existing README test covers the module-map row.

##### 6. Backlog (architect only)

This run answers one entry, to be closed whole to `docs/backlog-done.md` with this run named. It is the first entry under "From the operator, 2026-12-16 (ideas, not yet asked for)":

> "`tomfactory` with no arguments opens Claude Code as the coordinator, with `/factory` and the playbook loaded (`claude --plugin-dir orchestrator --agent coordinator`, or `--append-system-prompt-file`), on the subscription, no API key. The playbook keeps only what holds for any operator and says: if `~/.tomfactory/operator.md` exists, read it too, and it wins. … Fits several operators sharing one factory."

The mechanism differs from the entry's guesses: a first prompt, not a plugin or a system prompt, per the ask.

The architect adds one tidy: "`install.sh` and `factory/coordinator.py` both fill in `@TOMFACTORY@`; `install.sh` could call the launcher's `first_prompt` to give it one home". No pronoun tidy is added: this run does that work.

##### Left for the operator at merge

- Run `uv tool install --editable .` in the clone to put `tomfactory` on the PATH.
- `~/.tomfactory/operator.md` already exists (Q704). Add any names that must never reach the repository. Never commit it.

##### Out of this run

- `tomfactory --web`.
- Any change to `install.sh`, `factory.md`, `cli.py` or a hand-built file.
- `factory doctor` checking for `claude`.

### The estimate

About 4-5 steps:
- tests: one new file of five tests, plus one changed assertion;
- build: a 25-line module, two small additions to `agent.py` and `config.py`, a two-line `pyproject.toml` entry, a playbook edit with a pronoun pass over about 56 uses, README, spec and plan;
- docs and architect.

It is a small change, about 45-55 minutes and $14-18, close to runs 222 and 242 ($16.04, $16.63). The pronoun pass is most of the extra over a bare launcher.

Beside it, from the factory's own records, the last 5 runs of this kind on this codebase that were accepted:

- Run 242 (accepted, 2026-12-14): 51 minutes of steps, $16.63
- Run 241 (accepted, 2026-12-13): 62 minutes of steps, $21.51
- Run 223 (accepted, 2026-12-11): 72 minutes of steps, $22.26
- Run 222 (accepted, 2026-12-11): 50 minutes of steps, $16.04
- Run 221 (accepted, 2026-12-11): 23 minutes of steps, $5.31

### Declined by the planner, with its reason

- The plan check's note on `main`'s `-> int` annotation: kept, because in a real run `os.execvp` replaces the process and never returns, so `int` is true of every path that returns. The plan marks that line `# does not return`.
- The architect's 'him' tidy for the backlog: not added, because the closed entry's own words ('The playbook keeps only what holds for any operator… Fits several operators sharing one factory') are a ruling applied whole, so this run makes the pronoun change (part 3) instead of leaving it for later.

### Notes raised on this plan, not taken into it

Notes never hold the dialogue open; the plan above is what is built. Reply with any you want taken.

- the architect: In tests/test_who_answered.py, rename test_the_playbook_says_to_answer_measurements_as_the_orchestrator_and_his_answers_as_his (line 120) together with its assertion's change to "as theirs", so the test's name still says what it pins (ideal: code a newcomer can read without running it).
- the plan check: Verified by reading factory/agent.py:189 and orchestrator/factory.md: without_front_matter splits on the first two '---' (the description line has only an em dash), so after .lstrip() the prompt starts 'Act as tomfactory's orchestrator', and splitlines()[-1] is 'What I want: ' + the words, as test case 1 expects.
- the plan check: Verified: test case 2's expected ('claude', ['claude', '--', prompt]) matches agent.PROGRAM = "claude" (factory/agent.py:21) and the planned interactive(); the refusal texts contain 'claude', 'PATH' and 'orchestrator/factory.md', as test 3 looks for, and 3(a) reaches the which() check because the real COMMAND_FILE exists.
- the plan check: Each part of test 5 fails before the build: the playbook has whole-word 'him' (lines 17, 63, 104, 243), 'present them one at a time' (line 250, in the removed section), and no '## How to talk to the operator'.
- the plan check: Existing playbook pins survive the rewrite: FR-121's 'one\n  at a time' is kept, FR-130/135's strings are untouched, FR-139's 'as theirs' comes from line 116's new wording, and no test pins the heading '## Recording his rulings', which the pronoun change renames.
- the plan check: Test 5 checks only \bhim\b, so a leftover 'he' or 'his' (lines 34, 39, 124 'He agrees', 235 'Recording his rulings', among others) would pass. Since the plan applies the they/them rewrite to the whole playbook, a case-insensitive \b(he|him|his)\b check would test that whole ruling.
- the plan check: factory/agent.py's module docstring (lines 3-9) says the program is 'run non-interactively' and that callers ask only to 'run this persona on this task'; once interactive() is added, it should also mention the interactive command line the tomfactory command uses.
- the plan check: The FR-139 test's name, test_the_playbook_says_to_answer_measurements_as_the_orchestrator_and_his_answers_as_his, could be renamed to match its new 'as theirs' assertion; this is wording only.
- the plan check: Outside this change (a backlog note at most): specs/001-near-loop-factory/changes/2026-11-25-one-decision-one-question.md:61 and specs/005-planning-is-a-dialogue/spec.md:6,96 still say 'from his phone'; they are history and the run does not touch them.

## How it follows the ideals

- Layers with explicit interfaces: `coordinator.py` is presentation only. Claude Code's command-line shape lives in `agent.interactive` beside `ISOLATION` and `MODELS`, and the orchestrator folder is named once in `config.ORCHESTRATOR_DIR`.
- Readable top to bottom: the launcher is three short functions with named intermediate values (`body`, `with_clone`) and plain refusals, as `cli.py` does them.
- Follow the language: plain Python (`str.replace`, `os.execvp`, `shutil.which`, a `[project.scripts]` entry point), with no shell-outs to `sed`.
- Parametrised tests: the prompt's three word cases are one table, and the two refusals are one table.
- S8: FR-186 gets tests written first, covering the prompt, the handover, every refusal, the entry point and the playbook's text.
- S9: the plan reuses `agent.without_front_matter`, `agent.PROGRAM` and `config.PACKAGE_DIR`, and drops the privacy test that could not fail. The one remaining duplicate, the substitution in `install.sh`, is a named tidy.
- Constitution I: the operator's own file stays theirs. No code reads it, and the playbook tells the coordinator never to copy it anywhere.
