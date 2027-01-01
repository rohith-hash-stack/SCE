"""Classify every src/prism definition with PRISM's own resolved graph of this codebase plus the live trace."""
import json, sys, collections
G = json.load(open(sys.argv[1])); T = json.load(open(sys.argv[2])); ST = json.load(open(sys.argv[3]))
syms = G["symbols"]
adj = collections.defaultdict(set)
for u, v, rel, kind, via in G["edges"]:
    if rel in ("CALLS", "INSTANTIATES", "READS_STATE", "ENCLOSES") and kind != "TENTATIVE_CALL" and via != "name_match":
        adj[u].add(v)
    if rel == "OVERRIDES":                      # a reached base method reaches its overrides (dynamic dispatch)
        adj[v].add(u)
    if rel in ("EXTENDS",):
        adj[u].add(v)
for u, v, kinds in G["ref_edges"]:
    if set(kinds or ()) - {"import", "export"}:
        adj[u].add(v)
# class -> its methods are reachable when the class is (instances can call any public method)
by_parent = collections.defaultdict(set)
for q, s in syms.items():
    if s["kind"] in ("method", "function", "class"):
        by_parent[q.rsplit(".", 1)[0]].add(q)
def q_of(file, qual):
    return file[:-3].replace("/", ".").removesuffix(".__init__") + "." + qual
phase_of = collections.defaultdict(set)
loaded = set()
for ph, items in T["seen"].items():
    for f, _l, qual in items:
        loaded.add("src/prism/" + f)
        if qual == "<module>":
            continue
        phase_of[q_of("src/prism/" + f, qual.replace("<locals>.", "").split(".<")[0])].add(ph)
executed = set(phase_of)
def bfs(roots, include_methods=True):
    seen, dq = set(roots), collections.deque(roots)
    while dq:
        u = dq.popleft()
        nxt = set(adj.get(u, ()))
        if include_methods and syms.get(u, {}).get("kind") == "class":
            nxt |= {m for m in by_parent.get(u, ()) if syms[m]["kind"] == "method"
                    and m.rsplit(".", 1)[-1].startswith("__") and m.endswith("__")}
        for v in nxt:
            if v not in seen:
                seen.add(v); dq.append(v)
    return seen
mod_nodes = G["module_nodes"]
def roots_where(pred):
    r = {q for q, s in syms.items() if pred(s["file"] or "")}
    r |= {n for n, d in mod_nodes.items() if pred(d.get("file") or "")}
    return r
live = bfs(executed | {n for n, d in mod_nodes.items() if (d.get("file") or "") in loaded})
r3 = bfs(roots_where(lambda f: f.startswith("harness/experiments/r3/")))
ENDP = ("src/prism/cli.py", "src/prism/engine.py", "src/prism/mcp/")
endpoint = bfs(roots_where(lambda f: f.startswith(ENDP)))
scripts = bfs(roots_where(lambda f: f.startswith(("harness/", "docs/", "kaggle/")) and not f.startswith("harness/experiments/r3/")))
tests = bfs(roots_where(lambda f: f.startswith("tests/")))
anyref = set()
for u, vs in adj.items():
    for v in vs:
        if u != v and not v.startswith(u + "."):
            anyref.add(v)
out = []
defs = {d["file"] + "::" + d["qualname"]: d for d in ST["defs"]}
for key, d in defs.items():
    q = q_of("src/prism/" + d["file"], d["qualname"])
    ph = phase_of.get(q, set())
    if d["kind"] == "class":
        for m in by_parent.get(q, ()):
            ph |= phase_of.get(m, set())
    if ph & {"tool", "gateway", "gateway_init"}:
        cat = "Active"
    elif ph:
        cat = "Index-only"
    elif q in live:
        cat = "Live path, not exercised"
    elif q in r3:
        cat = "Stranded: other harness arms/tools"
    elif d["file"].startswith(("cli.py", "engine.py", "mcp/")) or q in endpoint:
        cat = "Stranded: CLI/MCP"
    elif q in scripts:
        cat = "Stranded: experiment scripts"
    elif q in tests:
        cat = "Stranded: tests only"
    elif d["name"].startswith("__") and d["name"].endswith("__") or d["decorators"]:
        cat = "Implicit (dunder/decorated, unreached)"
    elif q not in syms:
        cat = "Unindexed (nested/conditional)"
    else:
        cat = "Dead"
    out.append({"file": d["file"], "qualname": d["qualname"], "kind": d["kind"], "line": d["line"], "phases": sorted(ph),
                "category": cat})
json.dump(out, open(sys.argv[4], "w"), indent=1)
print(dict(collections.Counter(o["category"] for o in out).most_common()))

# ---- second pass: names the resolved graph cannot follow (attribute calls on untyped receivers, visitors, hooks)
names_in, area = ST["names_in"], ST["area"]
exec_body = collections.Counter()
for d in ST["defs"]:
    q = q_of("src/prism/" + d["file"], d["qualname"])
    if q in executed:
        exec_body.update(set(d["body_names"]))
r3_files = [f for f in names_in if f.startswith("harness/experiments/r3/")]
def name_hits(name, own_file):
    hits = collections.Counter()
    for f, ns in names_in.items():
        if f == "src/prism/" + own_file:
            continue
        if name in ns:
            hits[area[f]] += 1
    return hits
for o in out:
    if o["category"] not in ("Dead", "Stranded: tests only", "Stranded: experiment scripts", "Stranded: CLI/MCP",
                             "Stranded: other harness arms/tools", "Implicit (dunder/decorated, unreached)"):
        continue
    name = o["qualname"].rsplit(".", 1)[-1]
    own_names = set()
    for d in ST["defs"]:
        if d["file"] == o["file"] and d["qualname"] != o["qualname"] and not d["qualname"].startswith(o["qualname"] + "."):
            own_names |= set(d["body_names"])
    if exec_body.get(name) and o["category"] in ("Dead", "Stranded: tests only", "Implicit (dunder/decorated, unreached)"):
        o["category"] = "Live path, not exercised (by name: unresolved receiver)"
        continue
    if o["category"] == "Dead":
        if name.startswith(("visit_", "pytest_", "leave_")) or (name.startswith("__") and name.endswith("__")):
            o["category"] = "Implicit (dunder/visitor/hook)"
        elif name in own_names:
            o["category"] = "Stranded: unreachable prism code"
        else:
            h = name_hits(name, o["file"])
            if h.get("harness_r3"):
                o["category"] = "Stranded: other harness arms/tools"
            elif h.get("prism"):
                o["category"] = "Stranded: unreachable prism code"
            elif h.get("harness_other") or h.get("docs_scripts") or h.get("kaggle"):
                o["category"] = "Stranded: experiment scripts"
            elif h.get("tests"):
                o["category"] = "Stranded: tests only"
json.dump(out, open(sys.argv[4], "w"), indent=1)
print(dict(collections.Counter(o["category"] for o in out).most_common()))
