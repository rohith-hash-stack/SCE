import sys, time, subprocess, tempfile
sys.path[:0] = ["/home/user/SCE", "/home/user/SCE/src"]
repo, rev = sys.argv[1], sys.argv[2]
wt = tempfile.mkdtemp(prefix="ic_") + "/w"
subprocess.run(["git", "-C", repo, "worktree", "add", "-q", "--detach", wt, rev], check=True)
try:
    from prism.cli import build_pipeline
    t = time.time(); b, tags = build_pipeline(wt, None, use_cache=False); tb = time.time() - t
    from prism.runtime.contract_cache import compute_or_load_contracts
    from prism.graph.hierarchy import compute_hierarchical_profile
    from prism.graph.metamodel import SemanticMetamodel
    from prism.slicer.distance import DistanceConfig, DistanceEngine
    from prism.traversal._cache_keys import evict_derived_caches
    evict_derived_caches()
    t = time.time(); c = compute_or_load_contracts(b, wt); tc = time.time() - t
    t = time.time(); h = compute_hierarchical_profile(b, c, wt); th = time.time() - t
    t = time.time(); DistanceEngine(SemanticMetamodel(), tags, DistanceConfig()); td = time.time() - t
    print(f"{repo.rsplit('/',1)[-1]}: build_pipeline {tb:.1f}s, contracts {tc:.1f}s, hierarchy {th:.1f}s, distance {td:.2f}s")
finally:
    subprocess.run(["git", "-C", repo, "worktree", "remove", "--force", wt])
