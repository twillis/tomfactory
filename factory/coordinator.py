"""Presentation: the `tomfactory` command, which opens the agent program as the factory's coordinator (FR-186).

It decides nothing: it gathers the words, fills in the /factory command's text and hands the terminal to the
agent program (`agent.interactive`). The operator's own `operator.md` is read by the coordinator session, told
to by the playbook.
"""
import os
import shutil
import sys

from factory import agent, config

PROG = "tomfactory"
COMMAND_FILE = config.ORCHESTRATOR_DIR / "factory.md"


def first_prompt(words) -> str:
    """The /factory command's text as install.sh fills it in, without front matter, `words` as what I want."""
    body = agent.without_front_matter(COMMAND_FILE.read_text()).lstrip()
    with_clone = body.replace("@TOMFACTORY@", str(config.PACKAGE_DIR.parent))
    return with_clone.replace("$ARGUMENTS", " ".join(words))


def main(argv=None) -> int:
    words = sys.argv[1:] if argv is None else argv
    if not COMMAND_FILE.exists():
        return refuse(f"no orchestrator/factory.md beside the factory at {config.PACKAGE_DIR.parent}; "
                      "install it from its clone, editable: uv tool install --editable .")
    if shutil.which(agent.PROGRAM) is None:
        return refuse(f"the agent program `{agent.PROGRAM}` is not on the PATH")
    os.execvp(agent.PROGRAM, agent.interactive(first_prompt(words)))     # does not return
    return 0


def refuse(reason) -> int:
    print(f"{PROG}: {reason}", file=sys.stderr)
    return 1
