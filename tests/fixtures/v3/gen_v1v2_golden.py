"""Records V1/V2 turn-log hashes for scripted runs (no model). Run against a commit to pin its behaviour:

    python gen_v1v2_golden.py REPO_ROOT > v1v2_golden.json

`tests/test_v3_loop_breaker.py::test_v1_v2_logs_identical_to_pre_v3_commit` re-runs the same scenarios on the
current tree and compares. The pinned file was generated at commit 7fb09952 (before version 3 existed)."""
import json, os, sys, tempfile

sys.path.insert(0, sys.argv[1] if len(sys.argv) > 1 else ".")
from harness.experiments.r3 import loop as L  # noqa: E402
from harness.experiments.r3.harness_version import V1, V2  # noqa: E402

R = '{"tool": "read_file", "args": {"path": "a.py"}}'
G = '{"tool": "grep", "args": {"pattern": "x"}}'
E = '{"tool": "edit_file", "args": {"path": "a.py", "old": "a", "new": "b"}}'
T = '{"tool": "run_tests", "args": {}}'
D = '{"tool": "done", "args": {"summary": "ok"}}'
SCENARIOS = {"reads": [R] * 8 + [D], "edits": [E] * 6 + [G, G, G, G, D], "mixed": [R, G, R, E, R, R, T, R, G, G, G, R, D],
             "junk": [R, "not json", R, R, R, D]}
KEEP = ("turn", "prompt_sha", "output_sha", "tool", "args", "loop_refused", "reshow", "repeat_of_turn", "used_tokens",
        "recovery_note", "compaction")


class Shared:
    done_summary = None

    def __init__(self):
        self.n = 0

    def call(self, tool, **args):
        if tool == "done":
            return "done"
        if tool == "run_tests":
            self.n += 1
            return f"run {self.n}"
        if tool == "edit_file":
            return "error: the text to replace was not found in a.py"
        return f"{tool} {json.dumps(args, sort_keys=True)}\n" + "line\n" * 50


class Model:
    def __init__(self, replies):
        self.replies = list(replies)

    def __call__(self, msgs, seed):
        return {"text": self.replies.pop(0), "thinking": None, "prompt_tokens": 100, "answer_tokens": 5,
                "done_reason": "stop", "seconds": 0.0}


def scenario_logs():
    out = {}
    for hname, hv in (("v1", V1), ("v2", V2)):
        for name, script in SCENARIOS.items():
            for arm in ("BASELINE_LSP", "PRISM_GW_C"):
                d = tempfile.mkdtemp()
                L.AgentRun({"id": "t", "prompt": "p"}, arm, 42, Model(script), Shared(), feedback=True, guards=True,
                           compact=True, hygiene=True, harness=hv).run(d)
                log = [json.loads(ln) for ln in open(os.path.join(d, f"t__{arm}__42.jsonl"))]
                summ = json.load(open(os.path.join(d, f"t__{arm}__42.json")))
                summ = {k: v for k, v in summ.items() if k not in ("seconds",)}
                out[f"{hname}/{name}/{arm}"] = {"turns": [{k: x.get(k) for k in KEEP} for x in log], "summary": summ}
    return out


if __name__ == "__main__":
    print(json.dumps(scenario_logs(), indent=0, sort_keys=True))
