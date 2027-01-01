"""Peak and post-index RSS of one index build, then an incremental re-index after every held tree is dropped.

    python rss_lean.py REPO OUT.json [--edit REL_PATH] [--full-check]
Mode comes from PRISM_LEAN_TREES (unset: lean). Samples VmRSS every 0.25 s from a thread; stages marked by wrapping
the builder's passes. With --edit, appends a new function that calls an existing one to REL_PATH, re-indexes
incrementally (prism.graph.incremental.build_incremental) after TREES.clear(), and with --full-check compares it with
a full build of the edited tree (diff_indexes); the file is restored afterwards."""
import gc, json, os, sys, threading, time
sys.path[:0] = ["/home/user/SCE/src", "/home/user/SCE"]
repo, out_path = os.path.abspath(sys.argv[1]), sys.argv[2]
edit = sys.argv[sys.argv.index("--edit") + 1] if "--edit" in sys.argv else None
full_check = "--full-check" in sys.argv

def rss_mb():
    with open("/proc/self/status") as fh:
        for ln in fh:
            if ln.startswith("VmRSS:"):
                return int(ln.split()[1]) / 1024
    return 0.0

stage = {"name": "import"}; samples = []; stop = threading.Event()
def sampler():
    while not stop.is_set():
        samples.append((stage["name"], rss_mb())); time.sleep(0.25)
threading.Thread(target=sampler, daemon=True).start()

from prism.cli import build_pipeline, discover_files
from prism.graph import concrete_builder as cb
from prism.graph.incremental import build_incremental, diff_indexes
from prism.parser.lean import TREES, lean_enabled
from prism.parser import cache as parse_cache

for name, label in (("pass1_collect_definitions", "pass1"), ("pass2_resolve_calls", "pass2")):
    real = getattr(cb.ConcreteGraphBuilder, name)
    def wrap(self, *a, _real=real, _label=label, **k):
        prev = stage["name"]; stage["name"] = stage.get("prefix", "") + _label
        try:
            return _real(self, *a, **k)
        finally:
            stage["name"] = prev
    setattr(cb.ConcreteGraphBuilder, name, wrap)

def peak(prefix):
    v = [mb for st, mb in samples if st.startswith(prefix)]
    return round(max(v), 1) if v else None

res = {"repo": os.path.basename(repo), "lean": lean_enabled(), "budget_mb": os.environ.get("PRISM_TREE_BUDGET_MB", "16")}
t = time.time(); stage["name"] = "build"; stage["prefix"] = "build."
b, _ = build_pipeline(repo, use_cache=False, tag=False)
res["build_seconds"] = round(time.time() - t, 1)
stage["name"] = "post"
gc.collect(); time.sleep(1)
res.update(files=len(b._parsed_files), symbols=len(list(b.symbol_table)), graph_edges=b.graph.number_of_edges(),
           reference_edges=b.reference_graph.number_of_edges())
res["peak_rss_build_mb"] = peak("build")
res["peak_rss_pass1_mb"] = peak("build.pass1"); res["peak_rss_pass2_mb"] = peak("build.pass2")
res["rss_post_index_mb"] = round(rss_mb(), 1)
res["trees_held"], res["tree_source_mb_held"] = TREES.held(), round(TREES.held_bytes() / 2**20, 1)
res["reparses_during_build"], res["drops_during_build"] = TREES.reparses, TREES.drops
res["def_nodes_as_spans"] = getattr(b._def_nodes, "sealed", None)
res["def_nodes_kept_as_nodes"] = getattr(b._def_nodes, "kept_nodes", None)
res["parse_cache_entries"] = parse_cache.cache_size()
TREES.clear(); gc.collect(); time.sleep(1)
res["rss_after_dropping_held_trees_mb"] = round(rss_mb(), 1)

if edit:
    path = os.path.join(repo, edit)
    original = open(path, "rb").read()
    try:
        b0 = b  # previous index, every tree dropped
        st = b0.symbol_table
        callee = next(q for q in sorted(st.all_qualified_names())
                      if (s := st.get(q)) is not None and s.file == path and s.kind == "function" and "." in q
                      and not q.rsplit(".", 1)[-1].startswith("_"))
        leaf = callee.rsplit(".", 1)[-1]
        with open(path, "ab") as fh:
            fh.write(f"\n\ndef _lean_probe_caller():\n    return {leaf}()\n".encode())
        res["edit"] = {"file": edit, "calls": callee}
        files = discover_files(repo)
        stage["name"] = "incremental"; stage["prefix"] = "incremental."
        TREES.reparses = 0
        t = time.time()
        inc = build_incremental(b0, repo, files, {path})
        res["incremental_seconds"] = round(time.time() - t, 1)
        res["incremental_info"] = inc.incremental_info
        res["incremental_reparses"] = TREES.reparses
        stage["name"] = "post_inc"
        mod_q = next(q for q in inc.symbol_table.all_qualified_names() if q.endswith("._lean_probe_caller"))
        res["incremental_new_edge"] = inc.graph.has_edge(mod_q, callee)
        res["peak_rss_incremental_mb"] = peak("incremental")
        if full_check:
            del b, b0; gc.collect()
            stage["name"] = "full_check"; stage["prefix"] = "full."
            parse_cache.clear_cache()
            t = time.time()
            full, _ = build_pipeline(repo, use_cache=False, tag=False)
            res["full_check_seconds"] = round(time.time() - t, 1)
            d = diff_indexes(full, inc)
            res["incremental_vs_full_identical"] = d["identical"]
            if not d["identical"]:
                res["incremental_vs_full_diff"] = {k: v[:5] for k, v in d.items() if k != "identical"}
    finally:
        open(path, "wb").write(original)
stop.set()
res["peak_rss_overall_mb"] = round(max(mb for _, mb in samples), 1)
json.dump(res, open(out_path, "w"), indent=1)
print(json.dumps(res, indent=1))
