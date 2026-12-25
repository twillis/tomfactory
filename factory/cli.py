"""Presentation: the command line.

Each command parses its arguments, calls one operation, and prints what comes back.
There are no rules here: whether something is allowed, and what happens next, is decided
in operations.py and engine.py. This file only turns the rows it is handed into text or JSON.
"""
import argparse
import dataclasses
import json
import sys
import time
from datetime import datetime, timezone

from factory import operations

PROG = "factory"


def console() -> None:
    """The `factory` command `uv tool install` puts on the PATH: what `python -m factory` runs."""
    sys.exit(main(sys.argv[1:]))


def main(argv) -> int:
    """Run one command. Returns 0 when it did what was asked, 1 when it refused, 2 for bad usage."""
    parser = build_parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as stop:      # argparse has already printed why
        return 2 if stop.code else 0
    try:
        return args.handler(args) or 0
    except operations.Refused as reason:
        print(f"{PROG}: {reason}", file=sys.stderr)
        return 1


def build_parser() -> argparse.ArgumentParser:
    return _parser_and_commands()[0]


def command_names() -> tuple[str, ...]:
    """Every command people run, as given to `command()`: never the detached driver's `_drive` (FR-201)."""
    return tuple(_parser_and_commands()[1])


def _parser_and_commands() -> tuple[argparse.ArgumentParser, list[str]]:
    parser = argparse.ArgumentParser(prog=PROG, description="A small near-loop software factory.")
    commands = parser.add_subparsers(dest="command", required=True, metavar="command")
    names = []

    def command(name, handler, help_text):
        names.append(name)
        sub = commands.add_parser(name, help=help_text, description=help_text)
        sub.set_defaults(handler=handler)
        return sub

    def with_run(sub):
        sub.add_argument("run_id", nargs="?", type=int, metavar="run", help="the run's number; default: the most recent")
        return sub

    sub = command("init-target", init_target, "Create a new target codebase with the default settings.")
    sub.add_argument("dir")
    sub.add_argument("--spec-kit", action="store_true", help="set spec kit up in it; plans become spec kit documents")

    sub = command("request", request, "Hand the factory a request. A plan is written, then the run waits for you.")
    sub.add_argument("text")
    sub.add_argument("--target", required=True, help="the codebase to change")
    sub.add_argument("--attempts", type=int, default=3, help="how many times any one step may run (default 3)")
    sub.add_argument("--ref", help="the run's name: a short slug (a card's id, say) naming its branch, record and"
                     " retro; without one, the request's first line names it")
    sub.add_argument("--kind", choices=operations.run_kinds(), default="change",
                     help="change (the default, tests first), or a tidy that must not alter behaviour:"
                          " tidy-tests holds the code still, tidy-code holds the tests still; or a spike,"
                          " a question answered by a throwaway probe")

    with_run(command("plan", print_plan, "Show the current plan.")).add_argument("--json", action="store_true")
    with_run(command("approve", approve, "Approve the waiting plan; the rest runs unattended."))
    with_run(command("abandon", abandon, "Give up on a request whose plan is waiting."))
    with_run(command("resume", resume, "Carry on a run that stopped as needs-me, from the step it stopped at; an"
                                       " approved run that has built nothing starts again from the codebase's head"
                                       " if it has moved, its plan re-checked first."))
    with_run(command("stop", stop, "Stop a run that is being worked; nothing it started is left running."))

    sub = command("revise", revise, "Send the waiting plan back with a comment.")
    sub.add_argument("words", nargs="+", metavar="[run] comment")

    sub = command("answer", answer, "Answer what a run is waiting on. A dialogue's questions: with no words, they open"
                                    " in your editor, each with a place for its answer; saving sends them all.")
    sub.add_argument("words", nargs="*", metavar="[run] answer")
    sub.add_argument("--file", metavar="path", help="the answers, written into the batch factory questions shows;"
                                                    " - for standard input")
    sub.add_argument("--by", default="operator", help="who answered: operator (the default) or orchestrator;"
                                                      " in a batch, answer (orchestrator): marks one answer")
    with_run(command("questions", print_questions, "The questions a dialogue is waiting on, each with a place for its"
                                             " answer.")).add_argument("--json", action="store_true")
    sub = with_run(command("agree", agree, "Agree to the plan a dialogue proposed. Agreement is not approval."))
    sub.add_argument("--take", type=int, action="append", metavar="number",
                     help="a note on the plan to take into it, by its number; give it again for another")
    sub = command("note", note, "Add a ruling or a fact to a run while its dialogue plans; every agent reads it"
                                " from its next round on.")
    sub.add_argument("words", nargs="+", metavar="[run] note")
    sub.add_argument("--by", default="the operator", help="who it is from (default: the operator)")

    read_only = {"action": "store_true", "help": "read the home as it is and change nothing: no run is reconciled"
                                                  " and the database is not brought up to date (FR-146)"}
    sub = command("status", print_status,
                  "What each run is doing, one line per run: the newest 10, or those asked for.")
    sub.add_argument("--json", action="store_true")
    sub.add_argument("--brief", action="store_true", help="JSON, each run with only what a board needs (FR-147)")
    sub.add_argument("--limit", type=int, default=None,
                     help="how many runs, newest first (default 10, or every one with --target)")
    sub.add_argument("--target", metavar="path",
                     help="only the runs on this codebase, every one unless --limit is given (FR-190)")
    sub.add_argument("--read-only", **read_only)
    sub = with_run(command("show", print_run, "A whole run: every step, what it was asked and what it produced."))
    sub.add_argument("--step", type=int, metavar="id", help="show one step record in full")
    sub.add_argument("--json", action="store_true")
    sub.add_argument("--read-only", **read_only)
    sub = command("costs", print_costs, "What every run cost, by phase, newest first (FR-189).")
    sub.add_argument("--json", action="store_true")
    sub.add_argument("--read-only", **read_only)
    sub = command("codebases", print_codebases,
                  "Every codebase the factory holds a run on, by its newest run (FR-191).")
    sub.add_argument("--json", action="store_true")
    sub.add_argument("--read-only", **read_only)
    sub = command("watch", watch, "Follow a run as it happens, until it waits for you or ends.")
    sub.add_argument("run_id", nargs="?", type=int, metavar="run",
                     help="the run's number; default: the run that holds the line, else the most recent")
    command("ideals", ideals, "Show the ideals every run is held to.").add_argument("--edit", action="store_true")
    command("doctor", doctor, "Check that everything the factory needs is installed and working.")
    sub = command("workflow", print_workflow, "The steps a run would go through, with this codebase's overrides.")
    sub.add_argument("--target", required=True, help="the codebase")
    sub.add_argument("--kind", choices=operations.run_kinds(), default="change")

    sub = command("scenarios", print_scenarios, "Show a feature file as Markdown, to relay to the operator; the"
                                                " command that records their sign-off follows on standard error.")
    sub.add_argument("feature", help="the feature file, from the codebase's root")
    sub.add_argument("--target", required=True, help="the codebase: its main checkout, not a run's")
    sub = command("sign-off", sign_off, "Record the operator's sign-off of a feature, in their words, committed"
                                        " beside it; a run is refused while a feature is not signed off as it stands.")
    sub.add_argument("feature", help="the feature file, from the codebase's root")
    sub.add_argument("words", nargs="?", default="", help="the operator's words, with --shown")
    sub.add_argument("--target", required=True, help="the codebase: its main checkout, not a run's")
    sub.add_argument("--shown", metavar="fingerprint", help="the fingerprint factory scenarios gave with the feature")
    sub.add_argument("--before-records", metavar="YYYY-MM-DD",
                     help="instead: the day the operator agreed to it, before sign-offs were recorded; once a feature")
    sub.add_argument("--ruling", help="with --before-records: the operator's words then, quoted")

    sub = command("known-good", known_good_install, "Install the known-good copy of the factory, at this checkout's"
                                                    " commit, which only the canary moves (FR-168).")
    sub.add_argument("action", choices=["install"])
    sub = command("canary", canary, "After a factory change is merged: one tiny run of the merged factory; the"
                                    " known-good copy advances, or the merge is reverted (FR-169).")
    sub.add_argument("checkout", help="the factory's checkout, its head the merge to judge")

    sub = commands.add_parser("_drive")     # what the detached driver process runs; not for people
    sub.add_argument("run_id", type=int)
    sub.set_defaults(handler=lambda args: operations.drive(args.run_id))
    return parser, names


# ---- one function per command: call the operation, print the result ----

def print_workflow(args):
    for step in operations.workflow(args.target, args.kind):
        model = f"model {step.model}" if step.kind == "agent" else "code"
        effort = f"effort {step.effort}" if step.effort else ""
        extras = [effort, f"timeout {step.timeout}s" if step.timeout else "",
                  f"checks {', '.join(step.checks)}" if step.checks else "",
                  f"smells {', '.join(step.smells)}" if step.smells else "",
                  *[f"{verdict} -> {route.step} at most {route.at_most}" for verdict, route in step.routes.items()
                    if getattr(route, "at_most", None)]]
        print(f"{step.name:<22} {model:<16} " + "; ".join(e for e in extras if e))


def print_scenarios(args):
    shown = operations.scenarios(args.feature, args.target)
    print(operations.as_shown(shown["text"]).rstrip())
    print(f"To record the operator's sign-off:  {PROG} sign-off {shown['feature']} \"<their words>\""
          f" --shown {shown['fingerprint']} --target {args.target}", file=sys.stderr)


SIGN_OFF_FORMS = ("a sign-off is either the operator's words with --shown <fingerprint>, from factory scenarios, or"
                  " --before-records YYYY-MM-DD [--ruling TEXT], for a feature agreed before records were kept")


def sign_off(args):
    earlier = args.before_records is not None
    shown = args.shown is not None
    if earlier == shown or (earlier and args.words) or (shown and args.ruling is not None):
        raise operations.Refused(SIGN_OFF_FORMS + "; give one of them")
    if earlier:
        signed = operations.sign_off_earlier(args.feature, args.target, args.before_records, ruling=args.ruling)
    else:
        signed = operations.sign_off(args.feature, args.target, args.words, args.shown)
    print(f"Signed off: {signed['feature']}, recorded in {signed['record']}, commit {signed['commit']}")


def init_target(args):
    path = operations.init_target(args.dir, spec_kit=args.spec_kit)
    print(f"Created a new target codebase at {path}" + (", with spec kit set up." if args.spec_kit else "."))


def request(args):
    run = operations.request(args.text, args.target, attempts=args.attempts, run_kind=args.kind, ref=args.ref)
    if run.state == "queued":
        place, held = operations.place_in_queue(run.id)
        print(f"Run {run.id} is queued, number {place} in line: {held}. It starts by itself when its turn comes;"
              f" take it out with:  {PROG} abandon {run.id}")
        return
    if operations.is_dialogue(run):
        print(f"Run {run.id} started: the agents are reading your ask. You will be notified when they have"
              " questions for you, or a plan to agree.")
        return
    print(f"Run {run.id} started: a plan is being written. You will be notified when it is ready.")
    print(f"  then read it with:  {PROG} plan")


def print_plan(args):
    current = operations.plan(args.run_id)
    if args.json:
        return print_json(current)
    now = operations.waiting(current.run_id) or {}
    shown = {"agreement": f"proposed in round {now.get('round')}", "approval": "agreed"}.get(now.get("for"))
    print(f"Run {current.run_id}, plan version {current.version} ({shown or current.decision})\n")
    print(current.text.rstrip())
    print_list("\nHow it follows your ideals:", current.ideals_addressed)
    print_list("\nConflicts with your ideals:", current.conflicts)
    if now:
        print(f"\nNext:  {now['next']}   |   {PROG} abandon")
    elif current.decision == "pending":
        print(f"\nNext:  {PROG} approve   |   {PROG} revise \"<comment>\"   |   {PROG} abandon")


def print_questions(args):
    batch = operations.questions(args.run_id)
    if args.json:
        return print_json([dict(q) for q in batch.questions])
    print(batch.text.rstrip())


def agree(args):
    take = args.take or []
    run = operations.agree(args.run_id, take=take)
    if not take:
        print(f"Run {run.id}: the plan is agreed. It waits for your approval:  {PROG} approve")
        return
    taken = " and ".join(f"note {number}" for number in dict.fromkeys(take))
    print(f"Run {run.id}: the plan is agreed, with {taken} taken into it; {PROG} plan shows it."
          f" It waits for your approval:  {PROG} approve")


def note(args):
    run = operations.note(*run_and_text(args.words), by=args.by)
    print(f"Run {run.id}: the note is added. Every agent in the dialogue reads it from its next round on.")


def approve(args):
    run = operations.approve(args.run_id)
    print(f"Run {run.id} approved. It now runs unattended; you will be notified when it has finished.")


def run_and_text(words) -> tuple[int | None, str]:
    """`[run] words`: a leading number is the run, when more words follow it."""
    if len(words) > 1 and words[0].isdigit():
        return int(words[0]), " ".join(words[1:])
    return None, " ".join(words)


def ended(run) -> str:
    return f"Run {run.id} ended: {run.outcome} — {run.reason}"


def revise(args):
    run = operations.revise(*run_and_text(args.words))
    print(f"Run {run.id}: the plan was sent back. You will be notified when the new version is ready.")


def answer(args):
    run_id, text = run_and_text(args.words)
    if args.file:
        run_id = int(args.words[0]) if args.words and args.words[0].isdigit() else None
        try:
            text = sys.stdin.read() if args.file == "-" else open(args.file).read()
        except OSError as problem:
            raise operations.Refused(f"the answers could not be read: {problem}") from None
    if text.strip():
        run = operations.answer(run_id, text, args.by)
    else:
        run = operations.answer_in_editor(run_id, args.by)
    if run.state == "ended":
        return print(ended(run))
    print(f"Run {run.id}: answered. It carries on; you will be notified when it next needs you or has finished.")


def abandon(args):
    run = operations.abandon(args.run_id)
    print(ended(run))




def resume(args):
    run = operations.resume(args.run_id)
    if run.state == "ended":
        print(ended(run))
    else:
        print(f"Run {run.id} resumed at {run.current_step}. You will be notified when it next needs you or has finished.")

def stop(args):
    run = operations.stop(args.run_id)
    print(ended(run))


def print_status(args):
    if args.brief:
        return print_json(operations.brief(args.limit, args.read_only, args.target))
    views = operations.status(args.limit, args.read_only, args.target)
    if args.json:
        return print_json(views)
    for view in views:
        run, last = view.run, (view.steps[-1] if view.steps else None)
        open_questions = [q for q in view.questions if q.answer is None]
        if run.state == "ended":        # its outcome, whatever it left unanswered (FR-173)
            doing = run.outcome
        elif view.waiting:        # a dialogue: answers, agreement or approval, and from whom (FR-128)
            doing = view.waiting["short"]
        elif open_questions:    # a measurement is for whoever drives the run; any other question is the operator's
            doing = "a measurement is asked for" if open_questions[-1].measure else "a question for you"
        elif last and last.ended_at is None:
            doing = f"{run.state}: {last.name}, {elapsed(last.started_at)}"
        else:
            doing = run.state.replace("_", " ")
        print(f"{run.id:>4}  {doing:34}  {words(run.request, 9)}")


def print_run(args):
    view = operations.show(args.run_id, step=args.step, read_only=args.read_only)
    if args.json:
        return print_json(view)
    if args.step is not None:
        return print_step(view)
    run = view.run
    print(f"Run {run.id}: {run.outcome or run.state.replace('_', ' ')}" + (f" — {run.reason}" if run.reason else ""))
    print(f"  request: {run.request}")
    print(f"  target: {run.target}")
    print(f"  branch: {run.branch}")
    print(f"  attempt limit: {run.attempt_limit}")
    print(f"  ideals: {'as stated when the run began (below)' if run.ideals else 'none stated'}")
    if run.ideals:
        print("    " + run.ideals.strip().replace("\n", "\n    "))
    for plan_version in view.plans:
        print(f"\n  plan version {plan_version.version} ({plan_version.decision})"
              + (f" — sent back with: {plan_version.comment}" if plan_version.comment else ""))
    print(f"\n  {'id':>4}  {'step':12} {'by':12} {'try':>3}  {'took':>6}  result")
    for step in view.steps:
        result = "running" if step.passed is None else ("passed" if step.passed else f"failed ({step.failure})")
        print(f"  {step.id:>4}  {step.name:12} {step.persona or 'code':12} {step.attempt:>3}  "
              f"{duration(step):>6}  {result}")
        for check in step.checks or []:
            mark = "ok" if check["passed"] else "FAILED"
            note = "" if check["passed"] else f": {first_line(check['note'])}"
            print(f"          {mark:6} {check['name']}{note}")
    for asked in view.questions:
        print(f"\n  {asked.asked_by} asked, at {asked.step}: {asked.question}")
        print(f"    {asked.answered_by + ' answered: ' + asked.answer if asked.answer else 'not yet answered'}")
    print(f"\nOne step in full:  {PROG} show --step <id>")


def print_costs(args):
    found = operations.costs(args.read_only)
    if args.json:
        return print_json(found)
    print(f"{'id':>4}  {'outcome':17}  {'total':>8}  {'design':>8}  {'build':>8}  {'review':>8}  code lines")
    for cost in found:
        dollars = [f"${amount:.2f}" for amount in (cost.total, cost.phases["design"], cost.phases["tests_and_build"],
                                                   cost.phases["review_and_docs"])]
        code = cost.change_size["code"] if cost.change_size else None
        lines = f"+{code['added']} −{code['removed']}" if code else "—"
        columns = "  ".join(f"{amount:>8}" for amount in dollars)
        print(f"{cost.id:>4}  {cost.outcome or cost.state:17}  {columns}  {lines}")


def print_codebases(args):
    paths = operations.codebases(args.read_only)
    if args.json:
        return print_json(paths)
    for path in paths:
        print(path)


def print_step(view):
    step = view.steps[0]
    print(f"Run {view.run.id}, step {step.id}: {step.name}, attempt {step.attempt}, "
          f"by {step.persona or 'code'}, took {duration(step)}")
    if step.tokens:
        cost = f", estimated ${step.cost_estimate:.2f}" if step.cost_estimate else ""
        print(f"  tokens in {step.tokens.get('input')}, out {step.tokens.get('output')}{cost}")
    print("\n--- what it was asked ---\n" + (step.asked.rstrip() or "(nothing: a code step)"))
    print("\n--- what it produced ---\n" + json.dumps(step.produced, indent=2))
    print("\n--- checks ---")
    for check in step.checks or []:
        print(f"{'ok' if check['passed'] else 'FAILED':6} {check['name']}")
        if check["note"]:
            print("       " + check["note"].rstrip().replace("\n", "\n       "))
    print("\n--- what happened ---")
    for event in view.events:
        print(event_line(event))


def watch(args):
    run, seen = operations.watched(args.run_id), 0
    if run.state == "queued":       # named, it is followed once it starts (FR-173); said, so the wait is not silent
        place, held = operations.place_in_queue(run.id)
        print(f"Run {run.id} is queued, number {place} in line ({held}); following it from when it starts.",
              flush=True)
    while True:
        for event in operations.follow(run.id, after=seen):
            print(event_line(event), flush=True)
            seen = event.id
        run = operations.get_run(run.id)
        if run.state in ("awaiting_approval", "ended") and not operations.follow(run.id, after=seen):
            break
        time.sleep(1)
    now = operations.waiting(run.id)
    if run.state == "ended":
        print(ended(run))
    elif now:
        print(f"Run {run.id} is waiting for {now['says']}:  {now['next']}")
    else:
        print(f"Run {run.id} is waiting for you:  {PROG} plan")


def ideals(args):
    if args.edit:
        operations.edit_ideals()
    path, text = operations.ideals()
    print(f"Your ideals are kept in {path}\n")
    print(text.rstrip() or "(none stated yet; add some with:  factory ideals --edit)")


def doctor(args):
    found = operations.doctor()
    for item in found:
        print(f"{'ok' if item.ok else 'MISSING':8} {item.name:13} {item.detail}")
    return 0 if all(item.ok for item in found) else 1


# ---- rendering ----

def words(text, count):
    parts = text.split()
    return " ".join(parts[:count]) + (" …" if len(parts) > count else "")


def first_line(text):
    lines = [line for line in (text or "").strip().splitlines() if line.strip()]
    return lines[-1][:140] if lines else ""


def moment(stamp):
    return datetime.fromisoformat(stamp.replace("Z", "+00:00"))


def seconds(amount):
    return f"{amount:.0f}s" if amount < 100 else f"{amount / 60:.1f}m"


def duration(step):
    return seconds((moment(step.ended_at) - moment(step.started_at)).total_seconds()) if step.ended_at else "…"


def elapsed(stamp):
    return seconds((datetime.now(timezone.utc) - moment(stamp)).total_seconds())


def event_line(event):
    """One event as a line; a step's account, if it gave one (step_end's `account`), on the lines after it."""
    line = f"{event.at[11:19]}  {event.kind:11} {event.summary}"
    account = (event.payload or {}).get("account")
    if not account:
        return line
    return "\n".join([line, *(" " * 10 + said for said in account.splitlines())])



def print_list(heading, items):
    if items:
        print(heading)
        for item in items:
            print(f"  - {item}")


def print_json(record):
    def plain(item):
        return dataclasses.asdict(item) if dataclasses.is_dataclass(item) else item

    data = [plain(item) for item in record] if isinstance(record, list) else plain(record)
    print(json.dumps(data, indent=2))


def known_good_install(args) -> int:
    holding = operations.install_known_good()
    print(f"known-good copy installed at {operations.known_good_folder()}, holding {holding}")


def canary(args) -> int:
    print(operations.canary(args.checkout))
