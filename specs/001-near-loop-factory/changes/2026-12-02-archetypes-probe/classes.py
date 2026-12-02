import ast, pathlib, sys, collections, importlib.util
spec = importlib.util.spec_from_file_location("c", "/tmp/claude-1000/archetypes/classify.py")
src = open("/tmp/claude-1000/archetypes/classify.py").read().split("root = pathlib.Path")[0]
ns = {}; exec(src, ns); kind = ns["kind"]
root = pathlib.Path(sys.argv[1]); counts = collections.Counter(); ex = collections.defaultdict(list)
for f in sorted(root.rglob("*.py")):
    if "__pycache__" in f.parts: continue
    for c in [n for n in ast.walk(ast.parse(f.read_text())) if isinstance(n, ast.ClassDef)]:
        decos = [ast.unparse(d) for d in c.decorator_list]; bases = [ast.unparse(b) for b in c.bases]
        methods = [n for n in c.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
        mk = collections.Counter(kind(m).split(" (")[0].split()[0] for m in methods if not m.name.startswith("__"))
        frozen = any("frozen=True" in d for d in decos); dc = any(d.startswith("dataclass") for d in decos)
        if any(b in ("Exception","ValueError","KeyError","RuntimeError","LookupError") or b.endswith(("Error","Refusal")) for b in bases): k = "exception"
        elif any(b in ("Enum","StrEnum","IntEnum") for b in bases): k = "enum / constants"
        elif "NamedTuple" in bases or (dc and frozen):
            k = "value (frozen record)" + (" — with I/O methods: FLAG" if mk["query"] or mk["command"] or mk["MIXED"] else "")
        elif dc: k = "mutable record (dataclass)"
        elif any(b in ("Protocol","ABC") for b in bases): k = "interface"
        elif bases and not methods: k = "marker subclass"
        elif bases: k = "extension (subclass overriding hooks)" + (" — mixed methods" if mk["MIXED"] else "")
        elif mk["query"] or mk["command"]: k = "service (does I/O)" + (" — mixed methods" if mk["MIXED"] else "")
        else: k = "plain class, pure methods"
        counts[k] += 1; ex[k].append(f"{f.relative_to(root)}:{c.lineno} {c.name}")
total = sum(counts.values()); print("classes:", total)
for k, n in counts.most_common(): print(f"{n:4}  {100*n/total:4.1f}%  {k}   e.g. {', '.join(x.split()[-1] for x in ex[k][:4])}")
