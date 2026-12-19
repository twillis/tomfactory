#!/bin/sh
# Installs tomfactory from this clone, one step at a time: each step says what it does and why, and asks before it
# does anything. "-y" or "--yes" does every step without asking. It never runs sudo: what needs it, it tells you.
# Safe to run again: each step does only what is not done yet.
set -eu

here=$(cd "$(dirname "$0")" && pwd)
home_dir=${TOMFACTORY_HOME:-$HOME/.tomfactory}
ask=yes
case "${1:-}" in
    -y|--yes) ask=no ;;
    "") ;;
    *) echo "usage: ./install.sh [-y|--yes]" >&2; exit 2 ;;
esac

done_steps=""
skipped_steps=""

# step NUMBER TITLE WHAT WHY: says what the step is, then asks. Returns 0 to go ahead, 1 to skip it.
step() {
    printf '\nStep %s of 5: %s\n  What: %s\n  Why:  %s\n' "$1" "$2" "$3" "$4"
    [ "$ask" = no ] && return 0
    while :; do
        printf 'Go ahead? [Y]es / [n]o, skip it / [a]ll of them, I trust you: '
        if ! read -r answer; then
            echo
            echo "No answer, so nothing more was done. Run ./install.sh -y to do every step without asking." >&2
            exit 1
        fi
        case "$answer" in
            ""|y|Y|yes) return 0 ;;
            n|N|no) return 1 ;;
            a|A|all) ask=no; return 0 ;;
            *) echo "  Y, n or a, please." ;;
        esac
    done
}

did() { done_steps="$done_steps\n  - $1"; }
skipped() { skipped_steps="$skipped_steps\n  - $1: $2"; }

# ---- Step 1: only looks, so it does not ask ----
printf 'Step 1 of 5: check what this installer cannot install for you\n'
printf '  What: looks for Linux, uv, git, Claude Code and bubblewrap; changes nothing.\n'
printf '  Why:  the factory needs each of them, and installing them is yours to do.\n'
missing=""
[ "$(uname -s)" = Linux ] ||
    missing="$missing\n  - Linux: the factory contains each run's tests with bubblewrap, which is Linux only."
command -v uv >/dev/null 2>&1 || missing="$missing\n  - uv: curl -LsSf https://astral.sh/uv/install.sh | sh"
command -v git >/dev/null 2>&1 || missing="$missing\n  - git: sudo apt install git"
command -v claude >/dev/null 2>&1 ||
    missing="$missing\n  - Claude Code: https://docs.claude.com/en/docs/claude-code, then run claude once to sign in"
command -v bwrap >/dev/null 2>&1 || missing="$missing\n  - bubblewrap: sudo apt install bubblewrap"
if [ -n "$missing" ]; then
    printf '\nThese are missing. Install each, then run ./install.sh again:%b\n' "$missing" >&2
    exit 1
fi
echo "  All there."

if step 2 "put the commands on your PATH" \
    "installs tomfactory, tomfactory-workbench and factory with uv, from this clone (a git pull updates them)." \
    "so you can start the factory from any folder: tomfactory --web for the browser, tomfactory for the terminal."; then
    (cd "$here" && uv tool install --quiet --editable --force .)
    did "the commands tomfactory, tomfactory-workbench and factory"
    bin_dir=$(uv tool dir --bin)
    case ":$PATH:" in
        *":$bin_dir:"*) ;;
        *) echo "  Note: $bin_dir is not on your PATH yet. Run uv tool update-shell, then open a new terminal." ;;
    esac
else
    skipped "the commands" "run the factory as: uv run --project $here python -m factory"
fi

if step 3 "add /factory to Claude Code" \
    "writes the /factory command into ~/.claude/commands, pointing at this clone." \
    "so a Claude Code session you already have open can drive the factory: /factory status, /factory <your ask>."; then
    "$here/orchestrator/install.sh" >/dev/null
    did "/factory in Claude Code"
else
    skipped "/factory" "run orchestrator/install.sh later to add it"
fi

if [ -e "$home_dir/operator.md" ]; then
    printf '\nStep 4 of 5: your own rules\n  Already there: %s, left as it is.\n' "$home_dir/operator.md"
elif step 4 "a file for your own rules" \
    "creates $home_dir/operator.md from a short template, if you have none; yours is never overwritten." \
    "the coordinator reads it first: how you want to be asked, and names that must never reach a public repo."; then
    mkdir -p "$home_dir"
    cp "$here/orchestrator/operator-template.md" "$home_dir/operator.md"
    did "your rules file, $home_dir/operator.md"
else
    skipped "your rules file" "the coordinator works without one"
fi

if step 5 "check that it all works" \
    "runs factory doctor: git, the agent (one tiny question, on your subscription), notifications, containment." \
    "so a missing piece shows up now, not in the middle of your first run."; then
    if (cd "$here" && uv run --quiet python -m factory doctor); then
        did "factory doctor: all well"
    else
        did "factory doctor: something above needs attention"
    fi
else
    skipped "the check" "run factory doctor any time"
fi

printf '\nDone.'
[ -n "$done_steps" ] && printf '\nInstalled or checked:%b' "$done_steps"
[ -n "$skipped_steps" ] && printf '\nSkipped, and what that means:%b' "$skipped_steps"
printf '\n\nNext: go to where your code lives (cd ~/projects), then tomfactory --web for the browser,'
printf ' or tomfactory for the terminal.\n'
