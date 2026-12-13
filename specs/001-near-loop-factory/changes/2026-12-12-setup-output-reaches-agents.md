# Change record: a failed setup's whole output reaches the agents (proposed 2026-12-12)

Proposed by the orchestrator, on the operator's "Yes" and "A" (2026-12-12), to be built test first when no run is
open, by whichever session is working on the factory then. The orchestrator wrote only this record: another agent
was working on the factory at the time.

**The operator, 2026-12-12**, reading a run's retro: "Can it be out in a file like junit?" Test failures already
reach the agents through a file: the codebase's JUnit XML report (`test_report`, read by `_failing` in
`factory/checks.py`). A failed **setup** command has no such file, and what the agents get from it is not enough to
mend the work.

**The evidence (a target codebase whose setup command compiles a C++ extension; run 228).** The builder's change did not
compile. The test step failed twice with only this note: "the setup command failed, so the tests were not run:
[ 98%] Building CXX object ...", then "[ 82%] Built target ... [ 89%] Built target ...".
The builder could not find the cause, changed nothing, and asked the orchestrator to run the setup by hand and
paste the compiler errors back (a measurement round trip). The one compiler error,
`src/<file>.cpp:291:53: error: '<name>' is not a member of ...`, was in
`~/.tomfactory/runs/228/steps/4320.stderr` the whole time: the test step's standard-error file, which no agent reads.

**Why, in the code (at 1941f7f).**

1. `_contained` (`factory/checks.py:351-358`) runs a codebase command with `proc.run(..., lines.append,
   ctx.stderr_file, ...)`. `proc.run` (`factory/proc.py:29-42`) pipes standard output to `on_line` and sends standard
   error to `stderr`, which for a step is `store.files.stderr_file(run.id, record.id)` (`factory/driver.py:102`). A
   compiler writes its errors to standard error, so they never enter `output` at all.
2. What does enter it is cut twice: `kept_output` keeps 20000 characters (`OUTPUT_LIMIT`), and the failure's note,
   `_said` (`factory/checks.py:366-369`), carries only the last `SUMMARY_LINES` (5) non-blank lines. A parallel build
   goes on printing other jobs' progress after the error, so even a merged stream's last five lines need not hold it.

**Proposed**

1. **The setup command's standard error joins its output.** For the setup command only (`set_up`, and through it
   `_set_up_then` and the probe's setup at `factory/checks.py:751`), standard error is merged into standard output
   (`subprocess.STDOUT`), in order, so what the agents are told holds the compiler's errors. The test command keeps
   its separate standard error as now: its failures come from the JUnit report.
2. **Its whole output is kept in a file the agents can read.** Each setup run writes its complete, uncut output to
   `.factory-logs/setup.log` in the checkout, replacing the last one. The folder gets a `.gitignore` of `*`, as
   `workspace.py:150` already does for the factory's own folders, so the log is never a change the run made, never
   committed, and never trips the changes-allowed checks.
3. **The failure note names the file.** "the setup command failed, so the tests were not run; its whole output is in
   .factory-logs/setup.log", followed by the last lines as now. An agent then searches the file for `error:` (or its
   language's equivalent) itself, as it reads a test report: the factory stays ignorant of compilers.
4. **Kept as now:** the step's own `.stderr` file (it still receives the agent's and other commands' standard
   error), `OUTPUT_LIMIT`, `SUMMARY_LINES`, and the JUnit path for test failures.

**Tests (written first)**

- A codebase whose setup command writes a line to standard error and exits 1: the test step fails; its note names
  `.factory-logs/setup.log`; the file holds that standard-error line; `git status` in the checkout does not list it.
- The same with exit 0 and a passing test command: the log is written, nothing is reported, the run's changes do not
  include it.
- A setup whose output is longer than `OUTPUT_LIMIT`: the log holds all of it; the note is cut as now.

**Docs:** one README paragraph beside `test_report`: a failed setup's whole output is in `.factory-logs/setup.log`,
which agents read as they read the test report. The playbook's "a measurement is asked for" may then note that a
build failure is read from that file before it is asked as a measurement.

**Not in this record:** a structured build report (compilers have no JUnit equivalent); showing the step's own
`.stderr` file to agents.
