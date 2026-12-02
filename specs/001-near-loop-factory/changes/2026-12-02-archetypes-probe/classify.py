"""Rough function-archetype classifier: AST heuristics only, for a first look."""
import ast, pathlib, sys, collections, json

WRITES = {"execute_write","create","update","remove","act","submit","amend","insert","delete","commit","write_text","write_bytes",
          "mkdir","unlink","rmtree","copy","copytree","add","append","extend","pop","setdefault","clear","discard","put",
          "run","Popen","send","flush","write","add_view","add_route","add_settings","include","register","listen","dispose","begin_nested",
          "invalidate","remember","forget","set_cookie"}
READS = {"execute","exec_driver_sql","scalar","scalar_one","one","all","first","fetchall","list","get","count","single","read","read_text",
         "read_bytes","exists","iterdir","glob","rglob","open","connect","begin","inspect","read_tree","has_permission","learn","bind"}
PRED_PREFIX = ("is_","has_","may_","can_","should_","needs_","takes_","holds_","refuses","asks_")
BUILD_NODES = (ast.Dict, ast.List, ast.Tuple, ast.Set, ast.DictComp, ast.ListComp, ast.SetComp, ast.GeneratorExp, ast.JoinedStr)

def local_names(fn):
    names = set()
    for n in ast.walk(fn):
        if isinstance(n, ast.Assign):
            for t in n.targets:
                for x in ast.walk(t):
                    if isinstance(x, ast.Name): names.add(x.id)
        elif isinstance(n, (ast.For, ast.comprehension)):
            for x in ast.walk(n.target):
                if isinstance(x, ast.Name): names.add(x.id)
        elif isinstance(n, (ast.With,)):
            for it in n.items:
                if it.optional_vars is not None and isinstance(it.optional_vars, ast.Name) and isinstance(it.context_expr, ast.Call) and getattr(it.context_expr.func, "attr", "") in ("connect","begin","begin_nested","open"): pass
    return names

def calls(fn):
    out = []; mine = local_names(fn)
    for n in ast.walk(fn):
        if isinstance(n, ast.Call):
            f = n.func
            if isinstance(f, ast.Attribute):
                base = f.value
                while isinstance(base, (ast.Attribute, ast.Subscript, ast.Call)): base = base.value if not isinstance(base, ast.Call) else base.func
                if isinstance(base, ast.Name) and base.id in mine and f.attr in ("append","extend","add","update","pop","setdefault","clear","discard","put"):
                    continue   # building its own local collection: still pure
                out.append(f.attr)
            elif isinstance(f, ast.Name): out.append(f.id)
    return out

def mutates(fn):
    args = {a.arg for a in fn.args.args + fn.args.kwonlyargs if a.arg not in ("self","cls")}
    for n in ast.walk(fn):
        targets = n.targets if isinstance(n, ast.Assign) else [n.target] if isinstance(n, (ast.AugAssign, ast.AnnAssign)) else []
        for t in targets:
            base = t
            while isinstance(base, (ast.Attribute, ast.Subscript)): base = base.value
            if isinstance(base, ast.Name) and (base.id in args or base.id == "self") and t is not base: return True
        if isinstance(n, (ast.Global, ast.Nonlocal)): return True
    return False

def returns(fn):
    return [n.value for n in ast.walk(fn) if isinstance(n, ast.Return) and n.value is not None]

def kind(fn):
    cs = set(calls(fn)); name = fn.name.lstrip("_")
    w = bool(cs & WRITES) or mutates(fn); r = bool(cs & READS)
    rets = returns(fn); ann = ast.unparse(fn.returns) if fn.returns else ""
    yields = any(isinstance(n, (ast.Yield, ast.YieldFrom)) for n in ast.walk(fn))
    pred = ann == "bool" or name.startswith(PRED_PREFIX) or (rets and all(isinstance(v, (ast.Compare, ast.BoolOp)) or (isinstance(v, ast.UnaryOp) and isinstance(v.op, ast.Not)) or (isinstance(v, ast.Constant) and isinstance(v.value, bool)) for v in rets))
    build = rets and any(isinstance(v, BUILD_NODES) or (isinstance(v, ast.Call) and isinstance(v.func, ast.Name) and v.func.id[:1].isupper()) for v in rets)
    if pred and w: return "MIXED predicate+write"
    if pred: return "predicate (reads)" if r else "predicate (pure)"
    if w and rets and not yields: return "MIXED write+returns"
    if w: return "command (writes)"
    if r: return "query (reads I/O)"
    if build: return "builder (pure)"
    if rets or yields: return "pure (other)"
    return "unclassified (no return, no I/O seen)"

root = pathlib.Path(sys.argv[1]); counts = collections.Counter(); samples = collections.defaultdict(list); total = 0
for f in sorted(root.rglob("*.py")):
    if "__pycache__" in f.parts: continue
    tree = ast.parse(f.read_text())
    for n in ast.walk(tree):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            k = kind(n); counts[k] += 1; total += 1
            samples[k].append(f"{f.relative_to(root)}:{n.lineno} {n.name} ({n.end_lineno - n.lineno + 1} lines)")
print("functions:", total)
for k, c in counts.most_common(): print(f"{c:5}  {100*c/total:4.1f}%  {k}")
json.dump(samples, open("/tmp/claude-1000/archetypes/samples.json","w"), indent=1)
