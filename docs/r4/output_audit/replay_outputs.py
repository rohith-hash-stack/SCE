"""Read-only audit (docs/r4/OUTPUT_AUDIT.md): regenerate the exact prompts and tool outputs of a logged run.

    python -B docs/r4/output_audit/replay_outputs.py CLONES_DIR OUT_DIR RUN [UNTIL_TURN]

The turn logs keep only the first 300 characters of each output, with its SHA-256. This replays a run through the
harness's own `run_task` with the main study's flags, a scripted model that returns the recorded replies, and
`record_full=True`, so every prompt and output is written whole. The test environment is not built (`run_tests` answers
with an error), so a turn's output is exact when its SHA matches the log; the script reports which turns match.
No model, no harness change.
"""
import glob, json, os, sys, tempfile

SCE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path[:0] = [SCE, os.path.join(SCE, "src")]
R4 = os.path.join(SCE, "reports", "r4")
TASKS = {t["id"]: t for t in json.load(open(os.path.join(SCE, "harness/experiments/r4/breadth/tasks.json")))["tasks"]}


class Scripted:
    def __init__(self, recs, until):
        self.recs, self.until, self.i = recs, until, 0

    def __call__(self, messages, seed, temperature=None, **kw):
        if self.i >= min(len(self.recs), self.until):
            raise RuntimeError("end of the recorded replies")
        r = self.recs[self.i]
        self.i += 1
        return {"text": r["reply"], "prompt_tokens": r["prompt_tokens"], "answer_tokens": r["answer_tokens"],
                "done_reason": r.get("done_reason"), "seconds": 0.0, "meta": r.get("model_meta")}


class NoEnv:
    def __init__(self, *a, **k):
        pass

    def setup(self):
        pass

    def __getattr__(self, name):
        raise RuntimeError(f"the test environment is not built in this replay ({name})")


def main():
    clones, out, run = sys.argv[1], sys.argv[2], sys.argv[3]
    until = int(sys.argv[4]) if len(sys.argv) > 4 else 10 ** 6
    from harness.experiments.r3 import runner, shared_tools
    shared_tools.make_env = lambda *a, **k: NoEnv()
    summ = glob.glob(os.path.join(R4, "v3_main_shard[1-6]", run + ".json"))[0]
    recs = [json.loads(x) for x in open(summ[:-5] + ".jsonl")]
    task_id, version, seed = run.split("__")
    task = TASKS[task_id]
    os.makedirs(out, exist_ok=True)
    cache = tempfile.mkdtemp(prefix="audit_cache_")
    try:
        runner.run_task(task, version, int(seed), os.path.join(clones, task["repo"]), out, cache, Scripted(recs, until),
                        60, score_run=False, ledger=True, record_full=True, hygiene=True, compact=True, feedback=True,
                        guards=True, edit_fix=True, gateway_families=True, harness_version=3)
    except Exception as exc:  # noqa: BLE001  (the scripted model ends the run)
        print("run ended:", type(exc).__name__, str(exc)[:200])
    got = [json.loads(x) for x in open(os.path.join(out, run + ".jsonl"))]
    rows = []
    for a, b in zip(recs, got):
        rows.append({"turn": a["turn"], "tool": a.get("tool"), "output_match": a.get("output_sha") == b.get("output_sha"),
                     "prompt_match": a.get("prompt_sha") == b.get("prompt_sha")})
    print(json.dumps({"run": run, "turns_replayed": len(got),
                      "output_match": sum(r["output_match"] for r in rows), "prompt_match": sum(r["prompt_match"] for r in rows),
                      "mismatched": [r for r in rows if not (r["output_match"] and r["prompt_match"])][:12]}, indent=1))


if __name__ == "__main__":
    main()
