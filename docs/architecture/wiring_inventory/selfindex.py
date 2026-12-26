import sys, json, pickle, time, os
sys.path[:0] = ["/home/user/SCE", "/home/user/SCE/src"]
from prism.cli import build_pipeline
t = time.time()
b, tags = build_pipeline(sys.argv[1], None, use_cache=False)
root = os.path.abspath(sys.argv[1])
rel = lambda p: os.path.relpath(p, root) if p and os.path.isabs(p) else p
syms = {}
for q in b.symbol_table.all_qualified_names():
    s = b.symbol_table.get(q)
    syms[q] = {"kind": s.kind, "file": rel(s.file), "lines": list(s.line_range)}
edges = [(u, v, d.get("relation"), d.get("kind"), d.get("via")) for u, v, d in b.graph.edges(data=True)]
redges = [(u, v, d.get("ref_kinds")) for u, v, d in b.reference_graph.edges(data=True)]
rnodes = {n: {"kind": d.get("kind"), "file": rel(d.get("file"))} for n, d in b.reference_graph.nodes(data=True) if d.get("kind") == "module"}
json.dump({"symbols": syms, "edges": edges, "ref_edges": redges, "module_nodes": rnodes}, open(sys.argv[2], "w"))
print(len(syms), len(edges), len(redges), round(time.time() - t), "s")
