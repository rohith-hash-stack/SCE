"""Replay recorded runs through the live harness (arm PRISM_GW_Q, scripted model, no GPU) under a profile hook, and
record every src/prism function executed, by phase: index (WorkingIndex._build), tool (ToolLayer.call),
gateway (Gateway methods), setup/other. argv: CLONES OUT RUN..."""
import sys, json, os, collections, threading
sys.path[:0] = ["/home/user/SCE", "/home/user/SCE/src", "/home/user/SCE/docs/r4/output_audit"]
import replay_menu as RM
RM.TASKS = {t["id"]: t for t in json.load(open("/home/user/SCE/harness/experiments/r4/breadth/tasks_v4.json"))["tasks"]}
g = RM.glob.glob
RM.glob.glob = lambda p: g(p.replace("v3_main_shard[1-6]", "confirm_shard[1-6]"))
SRC = "/home/user/SCE/src/prism/"
stack = ["setup"]
seen = collections.defaultdict(set)
def prof(frame, event, arg):
    if event == "call":
        co = frame.f_code
        if co.co_filename.startswith(SRC):
            seen[stack[-1]].add((co.co_filename[len(SRC):], co.co_firstlineno, co.co_qualname))
def phase(obj, name, ph):
    f = getattr(obj, name)
    def w(*a, **k):
        stack.append(ph)
        try:
            return f(*a, **k)
        finally:
            stack.pop()
    setattr(obj, name, w)
from harness.experiments.r3 import working_index, tools
from prism.gateway import gateway as GW
phase(working_index.WorkingIndex, "_build", "index")
phase(tools.ToolLayer, "call", "tool")
for m in ("before", "after", "status", "after_rejection", "new_interventions", "finish"):
    phase(GW.Gateway, m, "gateway")
for m in ("capture_pre_snapshot", "capture_delete_facts"):
    phase(GW.Gateway, m, "gateway_init")
phase(GW.Gateway, "__init__", "gateway_init")
from prism.impact import context as CX, groups as GR, dependencies as DP
phase(GR.GroupIndex, "summary", "tool_dropped")
phase(GR.GroupIndex, "codebase", "tool_dropped")
phase(DP.DependencyAnalyzer, "callees", "tool_dropped")
phase(CX, "siblings", "tool_dropped")
phase(CX, "caller_excerpt", "tool_dropped")
phase(CX, "render", "tool_dropped")
clones, out = sys.argv[1], sys.argv[2]
sys.setprofile(prof); threading.setprofile(prof)
res = []
for run in sys.argv[3:]:
    res.append(RM.one((clones, out, run, "PRISM_GW_Q")))
sys.setprofile(None)
json.dump({"runs": res, "seen": {k: sorted(v) for k, v in seen.items()}}, open(os.path.join(out, "trace.json"), "w"))
print(res, {k: len(v) for k, v in seen.items()})
