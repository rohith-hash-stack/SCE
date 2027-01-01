"""W2 check: which post-rebuild analyses run in a live R / S / T tool layer, before and after an edit.

    python w2probe.py CLONE OUT.json [ARM ...]
Counts calls of the set-up analyses the wiring inventory (0b1749f1, section 3.2) lists - behavioural contracts, the
hierarchical profile (which runs the flow analysis), flows, the flow engine, the distance engine and its metamodel -
and the tagger, while a scripted sequence runs: the three menu tools, an applied edit with the static guard, the
three tools again, and a failure slice."""
import json, os, shutil, subprocess, sys, tempfile, time
sys.path[:0] = ["/home/user/SCE/src", "/home/user/SCE"]
clone, out_path, *arms = sys.argv[1:]
arms = arms or ["PRISM_GW_R", "PRISM_GW_S"]
counts = {}

def count(mod, name, label):
    import importlib
    m = importlib.import_module(mod)
    obj = m
    *path, last = name.split(".")
    for p in path:
        obj = getattr(obj, p)
    real = getattr(obj, last)
    def wrapped(*a, **k):
        counts[label] = counts.get(label, 0) + 1
        return real(*a, **k)
    setattr(obj, last, wrapped)

count("prism.runtime.contract_cache", "compute_or_load_contracts", "contracts")
count("prism.graph.hierarchy", "compute_hierarchical_profile", "hierarchy")
count("prism.graph.flows", "compute_flows", "flows")
count("prism.analysis.flow_engine", "FlowEngine.__init__", "flow_engine")
count("prism.slicer.distance", "DistanceEngine.__init__", "distance_engine")
count("prism.graph.metamodel", "SemanticMetamodel.__init__", "metamodel")
count("prism.tagger.engine", "TaggingEngine.tag_graph", "tagger")

from harness.experiments.r3.tools import ToolLayer
from harness.experiments.r3.working_index import WorkingIndex
from harness.experiments.r3 import runner

SYMBOL, FILE = "src/werkzeug/utils.py:secure_filename", "src/werkzeug/utils.py"
TB = ('Traceback (most recent call last):\n  File "{w}/src/werkzeug/utils.py", line 240, in secure_filename\n'
      '    filename = unicodedata.normalize("NFKD", filename)\nTypeError: bad\n')

class _GW:      # the attributes phase1_gateway / phase2_gateway set
    is_test = staticmethod(lambda p: "/tests/" in "/" + p or os.path.basename(p).startswith("test_"))

res = {}
for arm in arms:
    tmp = tempfile.mkdtemp(prefix="w2-")
    work, shadow = os.path.join(tmp, "work"), os.path.join(tmp, "shadow")
    subprocess.run(["git", "-C", clone, "worktree", "add", "-q", "--detach", work, "HEAD"], check=True)
    counts.clear(); steps = []
    try:
        phase = runner.arm_switches(arm) if hasattr(runner, "arm_switches") else {"lean": arm in ("PRISM_GW_R", "PRISM_GW_S")}
        eager = arm == "EAGER_CONTROL"     # PRISM_GW_Q's set-up: no W2/W3 (shows the probe sees the analyses)
        wi = WorkingIndex(work, shadow, incremental=not eager, lazy_tags=not eager)
        layer = ToolLayer(wi, None, lazy_install=not eager)
        layer.menu = True
        gw = _GW()
        runner.timeout_warning_gateway = lambda g, l: None      # the gateway's own parts are not under test here
        if eager:
            layer.guard = None
        else:
            runner.phase1_gateway(gw, layer)
        if eager:      # no guard: the edit reaches the index through the next tool call's refresh
            layer.static_check = lambda path: layer.call("prism_read_code", symbol=SYMBOL)
        if arm in ("PRISM_GW_S",):
            runner.phase2_gateway(gw, layer)
        if arm == "PRISM_GW_T" and hasattr(runner, "arm_t_gateway"):
            runner.arm_t_gateway(gw, layer)
        def step(name, fn):
            before = dict(counts); t = time.time()
            fn()
            steps.append({"step": name, "seconds": round(time.time() - t, 2),
                          "ran": {k: v - before.get(k, 0) for k, v in counts.items() if v != before.get(k, 0)}})
        step("install", lambda: None)
        for tool, arg in (("prism_change_context", SYMBOL), ("prism_find_references", SYMBOL), ("prism_read_code", SYMBOL)):
            step(tool, lambda tool=tool, arg=arg: layer.call(tool, symbol=arg))
        p = os.path.join(work, FILE)
        src = open(p).read()
        open(p, "w").write(src.replace("def secure_filename(filename: str) -> str:",
                                       "def secure_filename(filename: str) -> str:\n    filename = str(filename)", 1))
        step("edit + static guard", lambda: layer.static_check(FILE))
        for tool, arg in (("prism_change_context", SYMBOL), ("prism_find_references", SYMBOL), ("prism_read_code", SYMBOL)):
            step(tool + " (after edit)", lambda tool=tool, arg=arg: layer.call(tool, symbol=arg))
        step("failure_slice", lambda: layer.failure_slice(TB.format(w=work)))
        if arm == "PRISM_GW_T":
            layer.task_query = "secure_filename should accept unicode file names"
            step("task_packet", lambda: res.setdefault("_T_task", layer.task_packet()[1]))
            step("failure_packet", lambda: res.setdefault("_T_fail", layer.failure_packet(TB.format(w=work))[:600]))
        res[arm] = {"steps": steps, "total": dict(counts)}
        layer.close(); wi.close()
    finally:
        subprocess.run(["git", "-C", clone, "worktree", "remove", "--force", work], capture_output=True)
        shutil.rmtree(tmp, ignore_errors=True)
json.dump(res, open(out_path, "w"), indent=1)
for arm, r in res.items():
    if arm.startswith("_"):
        print(arm, r); continue
    print(arm, "total:", r["total"])
    for s in r["steps"]:
        print("   ", s["step"], s["seconds"], s["ran"])
