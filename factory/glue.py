"""Control: scenario glue, read (FR-206). Which files a run wrote are scenario glue, what of the codebase's own
code they import past its step vocabulary and drivers, and what the vocabulary and drivers offer. It reads and
decides nothing: checks.glue_through_drivers and the glue_past_drivers smell decide."""
import ast
import pathlib

from factory import config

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


def is_glue(tree) -> bool:
    """Whether a file is scenario glue: it defines a step, binds one scenario, or calls `scenarios(...)`."""
    for node in ast.walk(tree):
        if decorated_by(node, (*STEP_WORDS, BINDER)):
            return True
        if isinstance(node, ast.Call):
            called = (getattr(node.func, "id", None), getattr(node.func, "attr", None))
            if BINDER_ALL in called:
                return True
    return False


def _from_module(node, name) -> str | None:
    """The absolute dotted name a `from ... import` reads from; a relative one is resolved from the file's own folder.
    None where it climbs above the root."""
    if node.level == 0:
        return node.module
    folder = pathlib.PurePosixPath(name).parent.parts
    climb = node.level - 1
    if climb > len(folder):
        return None
    parts = [*folder[:len(folder) - climb], *([node.module] if node.module else [])]
    return ".".join(parts)


def imports(tree, name) -> list[tuple[str, int]]:
    """Each module the file `name` imports, as an absolute dotted name, with its line, inside functions too.
    `from a import b` gives `a.b`, since `b` may be a module; `from a import *` gives `a`."""
    found = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found += [(alias.name, node.lineno) for alias in node.names]
        elif isinstance(node, ast.ImportFrom):
            base = _from_module(node, name)
            if base is None:
                continue
            for alias in node.names:
                module = base if alias.name == "*" else ".".join(filter(None, (base, alias.name)))
                found.append((module, node.lineno))
    return sorted(found, key=lambda item: item[1])


def _found_in(root, place, parts) -> str | None:
    """The longest prefix of a dotted name's parts that is a `.py` file, or a folder holding Python, under `place`."""
    for end in range(len(parts), 0, -1):
        stem = pathlib.PurePosixPath(place, *parts[:end])
        if (root / f"{stem}.py").is_file():
            return f"{stem}.py"
        folder = root / stem
        if folder.is_dir() and next(folder.rglob("*.py"), None) is not None:
            return f"{stem}/"
    return None


def own_path(root, module, settings) -> str | None:
    """Where in the checkout a module is, from its root: looked for at the root, then `src/`, then each test path.
    None where it is not the codebase's own: an installed library or the standard library."""
    parts = module.split(".")
    for place in ("", "src/", *settings.test_paths):
        found = _found_in(pathlib.Path(root), place, parts)
        if found is not None:
            return found
    return None


def _glue_tree(root, name, settings, layers) -> ast.Module | None:
    """A file's syntax tree where it is scenario glue the vocabulary and drivers do not hold, else None."""
    file = pathlib.Path(root) / name
    if not name.endswith(".py") or not file.is_file():
        return None
    if not config.under(name, settings.test_paths) or config.under(name, layers):
        return None
    tree = parsed(file.read_text("utf-8", "replace"))
    return tree if tree is not None and is_glue(tree) else None


def _modules_at_base(checkout, name) -> set[str]:
    """The names of the modules a file imported at the run's base: none where it was not there or did not parse."""
    tree = parsed(checkout.at_base(name) or "")
    return {module for module, _ in imports(tree, name)} if tree is not None else set()


def _reaches(checkout, name, tree, settings, layers) -> list[str]:
    """What one glue file newly imports of the codebase's own code, outside the vocabulary and drivers."""
    before = _modules_at_base(checkout, name)
    reached = []
    for module, line in imports(tree, name):
        if module in before:
            continue
        path = own_path(checkout.path, module, settings)
        if path is not None and not config.under(path, layers):
            reached.append(f"{name}: {module} (line {line})")
    return reached


def reaching_past(checkout, settings) -> list[str]:
    """Each import of the codebase's own code the run added to its scenario glue, past its step vocabulary and
    drivers: "<glue file>: <module> (line <n>)". [] where it keeps neither."""
    layers = (*settings.step_vocabulary, *settings.drivers)
    if not layers:
        return []
    reached = []
    for name in sorted(checkout.touched_since_base()):
        tree = _glue_tree(checkout.path, name, settings, layers)
        if tree is not None:
            reached += _reaches(checkout, name, tree, settings, layers)
    return reached


def python_files(root, entries) -> list[str]:
    """The `.py` files these file-or-folder entries hold, from the root: a folder's read recursively and sorted,
    skipping `__pycache__`."""
    root = pathlib.Path(root)
    found = []
    for entry in entries:
        path = root / entry.rstrip("/")
        if path.is_dir():
            files = [file for file in sorted(path.rglob("*.py")) if "__pycache__" not in file.parts]
        else:
            files = [path] if path.suffix == ".py" and path.is_file() else []
        found += [file.relative_to(root).as_posix() for file in files]
    return found


def _read(root, name) -> ast.Module | None:
    """One of the checkout's files, parsed: None where it does not parse."""
    return parsed((pathlib.Path(root) / name).read_text("utf-8", "replace"))


def _sentence(decorator) -> str | None:
    """A step decorator's sentence: its first argument where that is a string, else the first argument of a call
    there (`parsers.parse("...")`). None where it has neither."""
    if not isinstance(decorator, ast.Call) or not decorator.args:
        return None
    first = decorator.args[0]
    if isinstance(first, ast.Call) and first.args:
        first = first.args[0]
    if isinstance(first, ast.Constant) and isinstance(first.value, str):
        return first.value
    return None


def _step_word(decorator) -> str | None:
    """The step word a decorator names, bare or called, or None where it names none."""
    called = decorator.func if isinstance(decorator, ast.Call) else decorator
    word = getattr(called, "id", None) or getattr(called, "attr", None)
    return word if word in STEP_WORDS else None


def step_sentences(root, settings) -> list[str]:
    """Each step the vocabulary offers: "<Word> <sentence> (<file>)", file by file."""
    offered = []
    for name in python_files(root, settings.step_vocabulary):
        tree = _read(root, name)
        functions = [node for node in ast.walk(tree) if decorated_by(node, STEP_WORDS)] if tree is not None else []
        for function in functions:
            for decorator in function.decorator_list:
                word, sentence = _step_word(decorator), _sentence(decorator)
                if word is not None and sentence is not None:
                    offered.append(f"{word.capitalize()} {sentence} ({name})")
    return offered


def _first_line(node) -> str:
    """A definition's name, with its docstring's first line where it has one."""
    doc = ast.get_docstring(node)
    return f"{node.name} ({doc.splitlines()[0]})" if doc else node.name


def driver_names(root, settings) -> list[str]:
    """What each driver file offers: "<file>: name (first docstring line), ..." for its top-level public functions
    and classes."""
    definitions = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
    offered = []
    for name in python_files(root, settings.drivers):
        tree = _read(root, name)
        public = [node for node in (tree.body if tree is not None else [])
                  if isinstance(node, definitions) and not node.name.startswith("_")]
        if public:
            offered.append(f"{name}: " + ", ".join(_first_line(node) for node in public))
    return offered
