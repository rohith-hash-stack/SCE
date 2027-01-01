"""Index one repo at a task commit and dump the stored schema: SymbolInfo fields, graph node/edge attribute keys,
reference-graph edge keys, every builder attribute (type, size), and the tag matrix."""
import sys, os, json, subprocess, tempfile, collections, dataclasses
sys.path[:0] = ["/home/user/SCE", "/home/user/SCE/src"]
from prism.cli import build_pipeline
repo, rev = sys.argv[1], sys.argv[2]
wt = tempfile.mkdtemp(prefix="sc_") + "/w"
subprocess.run(["git", "-C", repo, "worktree", "add", "-q", "--detach", wt, rev], check=True)
try:
    b, tags = build_pipeline(wt, None, use_cache=False)
    st = b.symbol_table
    syms = [st.get(q) for q in st.all_qualified_names()]
    fields = collections.Counter()
    for s in syms:
        for f in dataclasses.fields(s):
            v = getattr(s, f.name)
            if v not in (None, False, (), [], {}, ""):
                fields[f.name] += 1
    nk, ek = collections.Counter(), collections.Counter()
    for _n, d in b.graph.nodes(data=True):
        nk.update(d.keys())
    ekv = collections.defaultdict(collections.Counter)
    for _u, _v, d in b.graph.edges(data=True):
        ek.update(d.keys())
        for k, v in d.items():
            if k in ("relation", "kind", "via", "confidence", "provenance"):
                ekv[k][str(v)] += 1
    rk = collections.Counter()
    rg = getattr(b, "reference_graph", None)
    if rg is not None:
        for _u, _v, d in rg.edges(data=True):
            rk.update(d.keys())
    attrs = {}
    for k, v in vars(b).items():
        try:
            size = len(v)
        except Exception:
            size = None
        attrs[k] = {"type": type(v).__name__, "size": size}
    tagc = collections.Counter(t for v in tags.values() for t in v) if isinstance(tags, dict) else {}
    out = {"repo": os.path.basename(repo), "symbols": len(syms), "symbolinfo_fields": [f.name for f in dataclasses.fields(syms[0])],
           "symbolinfo_nonempty_counts": dict(fields), "node_attr_keys": dict(nk), "edge_attr_keys": dict(ek),
           "edge_attr_values": {k: dict(v.most_common(12)) for k, v in ekv.items()}, "reference_edge_keys": dict(rk),
           "builder_attrs": attrs, "tag_matrix_type": type(tags).__name__, "tag_counts": dict(tagc.most_common(40))}
    json.dump(out, open(sys.argv[3], "w"), indent=1)
    print(json.dumps({k: out[k] for k in ("symbols", "node_attr_keys", "edge_attr_keys", "reference_edge_keys")}))
finally:
    subprocess.run(["git", "-C", repo, "worktree", "remove", "--force", wt])
