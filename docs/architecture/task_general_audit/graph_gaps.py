"""Index a repo at a task's parent (a temporary worktree) and count structure the graph does or does not link."""
import sys, os, json, subprocess, tempfile, collections, re, ast
sys.path[:0] = ["/home/user/SCE", "/home/user/SCE/src"]
from prism.cli import build_pipeline
from prism.graph.references import references_to
repo, rev = sys.argv[1], sys.argv[2]
wt = tempfile.mkdtemp(prefix="gg_") + "/w"
subprocess.run(["git", "-C", repo, "worktree", "add", "-q", "--detach", wt, rev], check=True)
try:
    b, _tags = build_pipeline(wt, None, use_cache=False)
    st = b.symbol_table
    rel = lambda p: os.path.relpath(p, wt) if p and os.path.isabs(p) else p
    def is_test(p):
        p = rel(p) or ""
        return p.startswith(("tests/", "test/")) or "/tests/" in p or p.rsplit("/", 1)[-1].startswith("test_")
    funcs = [s for q in st.all_qualified_names() if (s := st.get(q)) and s.kind in ("function", "method") and not is_test(s.file)]
    edges = collections.Counter(d.get("relation") + ("/" + d["kind"] if d.get("kind") else "") + ("/" + d["via"] if d.get("via") else "")
                                for _u, _v, d in b.graph.edges(data=True))
    refg = getattr(b, "reference_graph", None)
    in_calls = collections.Counter(v for _u, v, d in b.graph.edges(data=True) if d.get("relation") in ("CALLS", "INSTANTIATES"))
    in_refs = collections.Counter(v for _u, v in refg.edges()) if refg is not None else collections.Counter()
    orphan = [s for s in funcs if not in_calls[s.qualified_name] and not in_refs[s.qualified_name]
              and not s.qualified_name.rsplit(".", 1)[-1].startswith("__")]
    # decorated orphans and string-keyed dispatch in the source
    dec_orphans = 0; getattr_str = 0; dict_registry = 0; emit_like = 0; init_reexports = 0; all_lists = 0
    for root, _d, files in os.walk(wt):
        if "/.git" in root: continue
        for fn in files:
            if not fn.endswith(".py"): continue
            p = os.path.join(root, fn)
            if is_test(p): continue
            try:
                txt = open(p, encoding="utf8", errors="replace").read(); tr = ast.parse(txt)
            except Exception:
                continue
            for n in ast.walk(tr):
                if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "getattr" and len(n.args) >= 2 \
                        and not isinstance(n.args[1], ast.Constant):
                    getattr_str += 1
                if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr in ("emit", "send", "connect", "send_catch_log", "dispatch", "trigger", "register") :
                    emit_like += 1
                if isinstance(n, ast.Subscript) and isinstance(n.ctx, ast.Load) and isinstance(n.value, ast.Name) and n.value.id.isupper():
                    dict_registry += 1
            if fn == "__init__.py":
                init_reexports += sum(1 for n in tr.body if isinstance(n, ast.ImportFrom))
                all_lists += sum(1 for n in tr.body if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "__all__" for t in n.targets))
    for s in orphan:
        try:
            lines = open(s.file, encoding="utf8", errors="replace").read().splitlines()
            lo = s.line_range[0]
            if lo >= 2 and lines[lo - 2].lstrip().startswith("@") or lines[lo - 1].lstrip().startswith("@"):
                dec_orphans += 1
        except Exception:
            pass
    out = {"repo": os.path.basename(repo), "symbols": len(st.all_qualified_names()), "nontest_functions": len(funcs),
           "edges_by_relation": dict(edges.most_common()), "reference_edges": refg.number_of_edges() if refg is not None else None,
           "functions_with_no_call_or_reference_in_edge": len(orphan),
           "of_them_decorated": dec_orphans,
           "dynamic_getattr_calls": getattr_str, "emit_send_connect_register_calls": emit_like,
           "UPPERCASE_registry_subscripts": dict_registry, "__init__from_imports": init_reexports, "__all__lists": all_lists,
           "tentative_share_of_calls": round(sum(v for k, v in edges.items() if "TENTATIVE" in k or "name_match" in k) / max(1, sum(v for k, v in edges.items() if k.startswith("CALLS"))), 3)}
    print(json.dumps(out))
finally:
    subprocess.run(["git", "-C", repo, "worktree", "remove", "--force", wt])
