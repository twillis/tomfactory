"""Presentation: the `tomfactory` command, which opens the agent program as the factory's coordinator (FR-186),
or the workbench with `--web` (FR-188).

It decides only which program gets the terminal: it gathers the words, fills in the /factory command's text and
hands the terminal to the agent program (`agent.interactive`); with `--web`, it hands the words after it to the
workbench unchanged. The operator's own `operator.md` is read by the coordinator session, told to by the playbook.
"""
import os
import shutil
import sys

from factory import agent, config

PROG = "tomfactory"
COMMAND_FILE = config.ORCHESTRATOR_DIR / "factory.md"
WORKBENCH = "tomfactory-workbench"


def first_prompt(words) -> str:
    """The /factory command's text as install.sh fills it in, without front matter, `words` as what I want."""
    body = agent.without_front_matter(COMMAND_FILE.read_text()).lstrip()
    with_clone = body.replace("@TOMFACTORY@", str(config.CLONE))
    return with_clone.replace("$ARGUMENTS", " ".join(words))


def main(argv=None) -> int:
    words = sys.argv[1:] if argv is None else argv
    if words[:1] == ["--web"]:
        return open_workbench(words[1:])
    if not COMMAND_FILE.exists():
        return refuse(f"no orchestrator/factory.md beside the factory at {config.CLONE}; "
                      "install it from its clone, editable: uv tool install --editable .")
    if shutil.which(agent.PROGRAM) is None:
        return refuse(f"the agent program `{agent.PROGRAM}` is not on the PATH")
    os.execvp(agent.PROGRAM, agent.interactive(first_prompt(words)))     # does not return
    return 0


def open_workbench(words) -> int:
    """Hand the terminal to the workbench for this clone, its page opened in the browser (FR-188)."""
    if shutil.which(WORKBENCH) is None:
        return refuse(f"the workbench is not installed: `{WORKBENCH}` is not on the PATH; "
                      "it is installed with tomfactory, from its clone: uv tool install --editable .")
    command_line = [WORKBENCH, "serve", "--factory", str(config.CLONE), "--open", *words]
    os.execvp(WORKBENCH, command_line)     # does not return
    return 0


def refuse(reason) -> int:
    print(f"{PROG}: {reason}", file=sys.stderr)
    return 1
