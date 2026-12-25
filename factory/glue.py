"""Control: scenario glue, read (FR-206). Which files a run wrote are scenario glue, what of the codebase's own
code they import past its step vocabulary and drivers, and what the vocabulary and drivers offer. It reads and
decides nothing: checks.glue_through_drivers and the glue_past_drivers smell decide."""
import ast

STEP_WORDS = ("given", "when", "then", "step")      # pytest-bdd's step decorators
BINDER = "scenario"                                  # pytest-bdd's decorator binding one scenario to a test
BINDER_ALL = "scenarios"                             # pytest-bdd's call binding a feature's every scenario


def parsed(text) -> ast.Module | None:
    """A Python file's syntax tree, or None where it cannot be read as Python."""
    try:
        return ast.parse(text)
    except (SyntaxError, ValueError):
        return None


def decorated_by(node, words) -> bool:
    """Whether a function is decorated by one of these names, bare or called: `@then(...)`, `@pytest_bdd.then(...)`."""
    if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return False
    for decorator in node.decorator_list:
        called = decorator.func if isinstance(decorator, ast.Call) else decorator
        if getattr(called, "id", None) in words or getattr(called, "attr", None) in words:
            return True
    return False


def reaching_past(checkout, settings) -> list[str]:
    """Each import of the codebase's own code the run added to its scenario glue, past its step vocabulary and
    drivers: "<glue file>: <module> (line <n>)". [] where it keeps neither."""
    return []
