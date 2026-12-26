"""Read-only: where the 28 turn-exhausted V1 runs looped, with the code they looped on (no model, no run).

    python -I loop_nodes.py SCE_DIR CLONES_DIR WORK_DIR > loop_nodes.json

For each `discovered_not_completed` run:
- the longest wasted streak (same definition as thrashing_audit.py: refused repeats and failed edits);
- the call(s) repeated in it, the file and lines, the enclosing function/class (the "node");
- the code exactly as it stood at that turn: the run's start tree, with the run's own applied edits replayed in order
  up to the streak (the harness's own edit functions, as in the post-edit pilot);
- for failed edits: the text the agent tried to replace, and the closest real lines in the file;
- whether that file still held unfinished answer-key places at the end.
Also, over all 192 runs: what the agent did right after each refusal (same call again / something else), by tool.
"""
import ast, collections, difflib, glob, json, os, subprocess, sys

SCE, CLONES, WORK = sys.argv[1:4]
sys.path[:0] = [SCE, os.path.join(SCE, "src")]
from harness.experiments.r4.retrospective.discovery_coverage import final_rec  # noqa: E402
from harness.experiments.r3.shared_tools import SharedTools  # noqa: E402

R4 = os.path.join(SCE, "reports/r4")
TASKS = {t["id"]: t for t in json.load(open(os.path.join(SCE, "harness/experiments/r4/breadth/tasks.json")))["tasks"]}
FA = {r["run"]: r for r in json.load(open(os.path.join(R4, "retrospective_audit/failure_attribution.json")))["runs"]}
EDITS = ("edit_file", "edit_lines")


def turns(run):
    return [json.loads(l) for l in open(glob.glob(os.path.join(R4, "breadth_shard*", run + ".jsonl"))[0])]


def key(t):
    return json.dumps([t.get("tool"), t.get("args")], sort_keys=True)


def wasted(t):
    return bool(t.get("loop_refused")) or (t.get("tool") in EDITS and
                                          (t.get("output_head") or "").startswith(("error", "the text to replace")))


def file_of(t):
    a, tool = t.get("args") or {}, t.get("tool")
    if tool in EDITS or tool in ("read_file", "prism_read"):
        return a.get("path")
    if tool == "prism_read_code":
        h = (t.get("output_head") or "").split(" (", 1)
        return h[0] if len(h) == 2 else None
    return None


def node_at(text, line):
    """Innermost def/class containing `line` (1-based), as Outer.inner; module level otherwise."""
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return "(file does not parse)"
    best = []

    def walk(n, path):
        for c in ast.iter_child_nodes(n):
            if isinstance(c, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                end = getattr(c, "end_lineno", c.lineno)
                start = min([c.lineno] + [d.lineno for d in c.decorator_list])
                if start <= line <= end:
                    best[:] = path + [c.name]
                    walk(c, path + [c.name])
            else:
                walk(c, path)
    walk(tree, [])
    return ".".join(best) or "(module level)"


def numbered(text, a, b):
    lines = text.splitlines()
    a, b = max(1, a), min(len(lines), b)
    return "\n".join(f"{i:>5} | {lines[i - 1]}" for i in range(a, b + 1))


def closest(text, old):
    """The window of real lines most similar to the attempted `old` text."""
    lines, olines = text.splitlines(), old.splitlines() or [old]
    n = len(olines)
    best = (0.0, 1)
    for i in range(0, max(1, len(lines) - n + 1)):
        r = difflib.SequenceMatcher(None, "\n".join(lines[i:i + n]), old).ratio()
        if r > best[0]:
            best = (r, i + 1)
    return round(best[0], 2), best[1], best[1] + n - 1


def analyse(run):
    tid = run.split("__")[0]
    T = turns(run)
    # streaks
    streaks, cur = [], []
    for t in T:
        if wasted(t):
            cur.append(t)
        elif cur:
            streaks.append(cur); cur = []
    if cur:
        streaks.append(cur)
    s = max(streaks, key=len)
    calls = collections.Counter(key(t) for t in s)
    top_key, top_n = calls.most_common(1)[0]
    first = next(t for t in s if key(t) == top_key)
    # earlier identical calls that were answered (before the streak)
    answered = [t["turn"] for t in T if key(t) == top_key and not t.get("loop_refused") and t["turn"] < s[0]["turn"]]
    # rebuild the tree up to the streak
    out_dir, rec = final_rec(run)
    clone = os.path.join(CLONES, TASKS[tid]["repo"])
    work = os.path.join(WORK, run)
    subprocess.run(["rm", "-rf", work])
    subprocess.run(["git", "-C", clone, "worktree", "add", "-q", "--detach", work, rec["parent"]], check=True)
    try:
        data = open(os.path.join(out_dir, "final_state", rec["start_patch"]["file"]), "rb").read()
        if data:
            subprocess.run(["git", "apply", "--binary", "--whitespace=nowarn", "-"], cwd=work, input=data, check=True)
        tools = SharedTools(work, None, [], feedback=True, guards=True, edit_fix=True)
        for t in T:
            if t["turn"] >= s[0]["turn"]:
                break
            if t.get("tool") in EDITS and not t.get("gateway_blocked") and not t.get("loop_refused"):
                try:
                    tools.call(t["tool"], **{k: v for k, v in (t.get("args") or {}).items() if k != "confirm"})
                except Exception:
                    pass
        tool, args = first.get("tool"), first.get("args") or {}
        rel = file_of(first)
        path = os.path.join(work, rel) if rel else None
        text = open(path, encoding="utf-8", errors="replace").read() if path and os.path.exists(path) else None
        rec_out = {"run": run, "task": tid, "family": TASKS[tid]["family"], "arm": run.split("__")[1],
                   "goal": (first.get("ledger") or "").split("Goal: ", 1)[-1].split("\n", 1)[0],
                   "streak_turns": [s[0]["turn"], s[-1]["turn"]], "streak_len": len(s),
                   "calls_in_streak": len(calls), "top_call_count_in_streak": top_n,
                   "tool": tool, "args": args, "file": rel, "answered_earlier_at_turns": answered,
                   "refusal_message": next((t.get("output_head") for t in s if t.get("loop_refused")), None),
                   "file_unfinished_at_end": rel in set((FA[run].get("remaining_places") or {}).keys())
                   if rel else None,
                   "remaining_places": FA[run].get("remaining_places")}
        if text is not None:
            if tool in ("read_file", "prism_read") and "start" in args:
                a, b = int(args.get("start", 1)), int(args.get("end", args.get("start", 1)))
                rec_out.update(lines=[a, b], node=node_at(text, (a + b) // 2), code=numbered(text, a, b))
            elif tool == "edit_lines":
                a, b = int(args.get("start", 1)), int(args.get("end", args.get("start", 1)))
                rec_out.update(lines=[a, b], node=node_at(text, a), code=numbered(text, a - 2, b + 2),
                               error=first.get("output_head"))
            elif tool == "edit_file":
                old = args.get("old") or ""
                r, a, b = closest(text, old)
                rec_out.update(lines=[a, b], node=node_at(text, a), similarity=r, attempted_old=old,
                               attempted_new=args.get("new"), code=numbered(text, a - 1, b + 1),
                               error=first.get("output_head"), old_in_file=old in text)
            elif tool == "prism_read_code":
                rec_out.update(node=args.get("symbol") or args.get("name") or json.dumps(args),
                               code=first.get("output_head"))
        return rec_out
    finally:
        subprocess.run(["git", "-C", clone, "worktree", "remove", "--force", work], capture_output=True)
        subprocess.run(["git", "-C", clone, "worktree", "prune"], capture_output=True)


def follow_ups():
    """All 192 runs: the call right after each refusal."""
    by = collections.defaultdict(collections.Counter)
    chains = []
    for p in sorted(glob.glob(os.path.join(R4, "breadth_shard*", "*__*__4*.jsonl"))):
        run = os.path.basename(p)[:-6]
        arm = run.split("__")[1]
        T = [json.loads(l) for l in open(p)]
        chain = 0
        for a, b in zip(T, T[1:]):
            if a.get("loop_refused"):
                same = key(a) == key(b)
                by[arm]["refusals"] += 1
                by[arm]["same_next" if same else "different_next"] += 1
                by[arm + "|" + a.get("tool", "?")]["same_next" if same else "different_next"] += 1
                chain = chain + 1 if same else 0
                if not same:
                    pass
        # longest chain of identical refused calls per run
        best, cur, ck = 0, 0, None
        for t in T:
            if t.get("loop_refused") and key(t) == ck:
                cur += 1
            elif t.get("loop_refused"):
                cur, ck = 1, key(t)
            else:
                cur, ck = 0, None
            best = max(best, cur)
        if best:
            chains.append({"run": run, "longest_identical_refusal_chain": best})
    return {k: dict(v) for k, v in by.items()}, sorted(chains, key=lambda c: -c["longest_identical_refusal_chain"])


if __name__ == "__main__":
    runs = sorted(r for r, fa in FA.items() if fa["primary_cause"] == "discovered_not_completed")
    res = []
    for r in runs:
        try:
            res.append(analyse(r))
        except Exception as e:  # report, never hide
            res.append({"run": r, "error": repr(e)})
    fu, chains = follow_ups()
    print(json.dumps({"runs": res, "after_refusal": fu, "longest_chains": chains[:15]}, indent=1))
