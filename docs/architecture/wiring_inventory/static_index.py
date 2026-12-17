"""Static inventory: every module, class, function and method under src/prism; for each, the files that mention its
name (as an identifier, attribute or import), by area; and a per-function body name set for reachability."""
import ast, os, json, sys, collections, re
ROOT = "/home/user/SCE"
def area(rel):
    if rel.startswith("src/prism/"): return "prism"
    if rel.startswith("harness/experiments/r3/"): return "harness_r3"
    if rel.startswith("harness/"): return "harness_other"
    if rel.startswith("tests/"): return "tests"
    if rel.startswith("kaggle/"): return "kaggle"
    if rel.startswith("docs/"): return "docs_scripts"
    return "other"
files = []
for base in ("src", "harness", "tests", "kaggle", "docs", "scripts", "tools"):
    for r, ds, fs in os.walk(os.path.join(ROOT, base)):
        ds[:] = [d for d in ds if d not in ("__pycache__", ".git", "node_modules")]
        for f in fs:
            if f.endswith(".py"):
                files.append(os.path.relpath(os.path.join(r, f), ROOT))
for f in os.listdir(ROOT):
    if f.endswith(".py"): files.append(f)
names_in = {}       # file -> set of identifiers used (not defined)
imports_of = {}     # file -> set of imported module names
defs = []           # src/prism definitions
for rel in files:
    try:
        src = open(os.path.join(ROOT, rel), encoding="utf8", errors="replace").read()
        tr = ast.parse(src)
    except Exception:
        continue
    used, imps = set(), set()
    for n in ast.walk(tr):
        if isinstance(n, ast.Name): used.add(n.id)
        elif isinstance(n, ast.Attribute): used.add(n.attr)
        elif isinstance(n, ast.ImportFrom):
            if n.module: imps.add(("." * n.level) + n.module)
            for a in n.names: used.add(a.name)
        elif isinstance(n, ast.Import):
            for a in n.names: imps.add(a.name); used.add(a.name.rsplit(".", 1)[-1])
        elif isinstance(n, ast.Constant) and isinstance(n.value, str) and re.fullmatch(r"[A-Za-z_]\w{2,}", n.value):
            used.add(n.value)                               # getattr / registry by name
        elif isinstance(n, ast.keyword) and n.arg: used.add(n.arg)
    names_in[rel], imports_of[rel] = used, imps
    if rel.startswith("src/prism/"):
        mod = rel[4:-3].replace("/", ".").removesuffix(".__init__")
        def walk(body, prefix, cls=None):
            for n in body:
                if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                    q = f"{prefix}.{n.name}" if prefix else n.name
                    body_names = {x.id for x in ast.walk(n) if isinstance(x, ast.Name)} | \
                                 {x.attr for x in ast.walk(n) if isinstance(x, ast.Attribute)}
                    defs.append({"file": rel[len("src/prism/"):], "module": mod, "qualname": q, "name": n.name,
                                 "kind": "class" if isinstance(n, ast.ClassDef) else ("method" if cls else "function"),
                                 "line": n.lineno, "end": n.end_lineno, "private": n.name.startswith("_"),
                                 "decorators": [ast.unparse(d)[:60] for d in n.decorator_list],
                                 "body_names": sorted(body_names)})
                    if isinstance(n, ast.ClassDef):
                        walk(n.body, q, cls=n.name)
                    # nested functions inside functions are covered by their parent
        walk(tr.body, "")
json.dump({"defs": defs, "names_in": {k: sorted(v) for k, v in names_in.items()},
           "imports_of": {k: sorted(v) for k, v in imports_of.items()}, "area": {k: area(k) for k in names_in}},
          open(sys.argv[1], "w"))
print(len(defs), "definitions in", sum(1 for k in names_in if k.startswith("src/prism/")), "prism files;", len(names_in), "files scanned")
