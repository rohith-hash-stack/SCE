"""Lean-tree parity: eager vs lean (default budget) vs lean (stress budget: 8 trees) on one repo.

    python parity.py REPO [--no-tags] [--modes eager,lean,stress]
Compares symbols, graph nodes/edges, reference edges (diff_indexes), every def node's (start, end, type), the tag
matrix, import maps and dispatch sites. Prints one JSON line."""
import json, os, sys, time
sys.path[:0] = ["/home/user/SCE/src", "/home/user/SCE"]
repo = os.path.abspath(sys.argv[1]); tags = "--no-tags" not in sys.argv
modes = sys.argv[sys.argv.index("--modes") + 1].split(",") if "--modes" in sys.argv else ["eager", "lean", "stress"]
from prism.cli import build_pipeline
from prism.graph.incremental import diff_indexes
from prism.parser import cache
from prism.parser.lean import TREES

def run(mode):
    cache.clear_cache()
    os.environ["PRISM_LEAN_TREES"] = "0" if mode == "eager" else "1"
    os.environ["PRISM_TREE_BUDGET_MB"] = "0" if mode == "stress" else "16"
    TREES.reparses = TREES.drops = 0
    t = time.time()
    b, tm = build_pipeline(repo, use_cache=False, tag=tags)
    secs = time.time() - t
    defs = {}
    for q in list(b._def_nodes):
        n = b._def_nodes[q]
        defs[q] = None if n is None else (n.start_byte, n.end_byte, n.type)
    sig = {
        "defs": defs,
        "tags": {k: sorted(v) for k, v in (tm or {}).items()} if isinstance(tm, dict) else repr(tm)[:0],
        "imports": {p: repr(sorted(vars(m).items())) if hasattr(m, "__dict__") else repr(m) for p, m in b._import_maps.items()},
        "dispatch": sorted(map(repr, getattr(b, "all_dispatch_sites", []))),
        "errors": b.index_errors,
    }
    return b, sig, {"secs": round(secs, 1), "reparses": TREES.reparses, "drops": TREES.drops,
                    "held": TREES.held(), "sealed": getattr(b._def_nodes, "sealed", None),
                    "kept_nodes": getattr(b._def_nodes, "kept_nodes", None)}

res = {"repo": os.path.basename(repo)}
base = None
for m in modes:
    b, sig, info = run(m)
    res[m] = info
    if base is None:
        base = (b, sig)
        continue
    d = diff_indexes(base[0], b)
    res[m]["identical_graph"] = d["identical"]
    for k in sig:
        if sig[k] != base[1][k]:
            if isinstance(sig[k], dict):
                bad = [q for q in set(sig[k]) | set(base[1][k]) if sig[k].get(q) != base[1][k].get(q)]
                res[m][k + "_diff"] = sorted(bad)[:5] + [len(bad)]
            else:
                res[m][k + "_diff"] = True
    if not d["identical"]:
        res[m]["diff"] = {k: v[:3] for k, v in d.items() if k != "identical"}
print(json.dumps(res))
