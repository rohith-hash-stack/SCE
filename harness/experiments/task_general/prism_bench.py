"""PRISM on the task-general offline benchmark (docs/r4/phase1/BENCHMARK.md, docs/r4/phase2/PHASE2_VERIFY.md): which
files reach the prompt when PRISM's menu tools are used from the same starting information the BM25 baseline gets.

    python -B -m harness.experiments.task_general.prism_bench CLONES_DIR INSTANCES.jsonl OUT.json \
        --arm PRISM_GW_R|PRISM_GW_S [--tracebacks TB.jsonl] [--jobs N] [--only REPO]

No model is involved. A fixed, scripted policy stands in for one: it is the same for every arm, and it only calls
the arm's own menu tools (`prism_change_context`, `prism_find_references`) through `harness/experiments/r3/tools.py`
exactly as a run would, on an index of the instance's parent commit.

**The anchors** (at most `ANCHORS`), from the same information BM25's query is built from:

| track | what the policy knows | anchors |
|---|---|---|
| `bugfix` | the test lines the commit added (PRISM_GW_S with a traceback: the traceback instead) | the repository definitions those lines name (non-test), most frequent first, rarer names first on ties; with a traceback, the arm's own traceback slice entry is called on the traceback text |
| `field` | the class and the field | the class; the field's attribute symbol when it exists at the parent |
| `feature` | the new definition's decorator and file name | the definitions the decorator names (its last dotted segment); the definition file's module when it exists |

**The ranking:** every repository file the tool outputs mention, in order of first mention, outputs concatenated in
call order (per anchor: `prism_change_context`, then `prism_find_references`). The first mention's token offset in
that concatenation is kept, so recall is reported both at k files (BM25's unit) and at a token budget (what the
prompt actually pays). Candidates are filtered exactly as BM25's are (`baseline.score`), against the same gold.

The tokenizer is the harness's (`R3_TOKENIZER`, as in the R4 replays); without it, characters / 4.
"""
from __future__ import annotations

import argparse
import builtins
import json
import os
import re
import shutil
import subprocess
import tempfile
from collections import Counter
from multiprocessing import Pool

from harness.experiments.task_general.baseline import K, STOP
from harness.experiments.task_general.mine import hunks, is_test

ANCHORS = 3
BUDGETS = (1000, 2000, 4000, 8000)
IDENT = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
TOKENIZER = os.environ.get("R3_TOKENIZER", "/home/user/models/qwen2-tokenizer/tokenizer.json")
BUILTINS = set(dir(builtins))


def gold_and_filter(inst: dict):
    """The gold files and the candidate filter: `baseline.score`'s, unchanged."""
    if inst["track"] == "bugfix":
        return set(inst["gold_files"]), (lambda d: not is_test(d))
    if inst["track"] == "field":
        dec = set(inst["declaring_files"])
        return set(inst["gold_files"]), (lambda d: d not in dec)
    gold = set(inst["gold_files"]) | set(inst["test_files"]) | {r["file"] for r in inst["registrations"]}
    defs = set(inst["definition_files"])
    return gold - defs, (lambda d: d not in defs)


def identifiers(repo: str, inst: dict) -> list[str]:
    """The raw identifiers behind BM25's query (`baseline.query_for`), unsplit."""
    if inst["track"] == "bugfix":
        out = []
        for f in inst["test_files"]:
            for h in hunks(repo, inst["commit"], f):
                out += IDENT.findall("\n".join(h["added"]))
        return out
    if inst["track"] == "field":
        return [x["class"] for x in inst["fields"]] + [x["field"] for x in inst["fields"]]
    out = []
    for d in inst["new_definitions"]:
        out += [p for p in re.split(r"[.(@\s]", d["decorator"]) if IDENT.fullmatch(p or "")]
    return out


def _leaf_index(b) -> dict[str, list[str]]:
    idx: dict[str, list[str]] = {}
    for s in b.symbol_table:
        if s.kind in ("function", "method", "class") and not b._in_test_file(s.file):
            idx.setdefault(s.qualified_name.rsplit(".", 1)[-1], []).append(s.qualified_name)
    return idx


def anchors(b, inst: dict, idents: list[str], root: str) -> list[str]:
    def rel(p):
        return os.path.relpath(p, root) if os.path.isabs(p) else p
    if inst["track"] == "field":
        out = []
        for x in inst["fields"]:
            cls = [s.qualified_name for s in b.symbol_table if s.kind == "class"
                   and s.qualified_name.rsplit(".", 1)[-1] == x["class"] and rel(s.file) == x["file"]]
            for c in cls:
                if c not in out:
                    out.append(c)
                if f"{c}.{x['field']}" in b.symbol_table and f"{c}.{x['field']}" not in out:
                    out.append(f"{c}.{x['field']}")
        return out[:ANCHORS]
    idx = _leaf_index(b)
    counts = Counter(i for i in idents if i in idx and i.lower() not in STOP and i not in BUILTINS and len(i) > 2)
    if inst["track"] == "feature":
        order, resolved = [], []
        for d in inst["new_definitions"]:
            head = d["decorator"].lstrip("@").split("(", 1)[0].strip()
            q = _resolve_head(b, root, d["file"], head)
            if q is None and head and "." not in head:
                # a bare decorator name is a module-level function or class, never a method
                fns = sorted((x for x in idx.get(head, []) if b.symbol_table.get(x).kind != "method"),
                             key=lambda x: (len(x), x))
                q = fns[0] if fns else None
            if q and not b._in_test_file(b.symbol_table.get(q).file) and q not in resolved:
                resolved.append(q)
            parts = [p for p in re.split(r"[.(@\s]", d["decorator"]) if IDENT.fullmatch(p or "")]
            if parts and parts[-1] in idx and parts[-1] not in order:
                order.append(parts[-1])
        names = order + [n for n, _c in sorted(counts.items(), key=lambda kv: (-kv[1], len(idx[kv[0]]), kv[0]))
                         if n not in order]
    else:
        names = [n for n, _c in sorted(counts.items(), key=lambda kv: (-kv[1], len(idx[kv[0]]), kv[0]))]
    out = []
    for n in names:
        for q in sorted(idx[n], key=lambda q: (len(q), q))[:1]:      # one definition per name: the shortest path
            if q not in out:
                out.append(q)
    if inst["track"] == "feature":
        # the decorator's definition first, then what an agent sees opening the file it adds to: the definition
        # there carrying the same decorator, then the rest
        sib = [q for d in inst["new_definitions"] if (q := _decorated_sibling(b, root, d["file"], d["decorator"]))]
        out = resolved[:1] + [q for q in out if q not in resolved[:1]]
        out = out[:1] + [q for q in dict.fromkeys(sib) if q not in out[:1]] + out[1:]
    return list(dict.fromkeys(out))[:ANCHORS]


def _resolve_head(b, root: str, rel: str, head: str) -> str | None:
    """A decorator head (`get`, `app.route`) as the file it is written in imports it: the symbol an agent reading
    that file would open. None when the file is new at the commit or the name does not resolve (the caller then
    goes by the leaf name)."""
    from prism.graph.symbol_table import resolve_export
    st = b.symbol_table
    imap = b._import_maps.get(os.path.join(root, rel))
    if imap is None or not head:
        return None
    first, _, rest = head.partition(".")
    bound = imap.aliases.get(first)
    if not bound:
        return None
    c = f"{bound}.{rest}" if rest else bound
    for v in (c, "src." + c, c[4:] if c.startswith("src.") else None):
        if v and v in st:
            return v
    if "." in c:
        m, n = c.rsplit(".", 1)
        for mm in (m, "src." + m):
            try:
                r = resolve_export(mm, n, b.export_registry, st)
            except Exception:  # noqa: BLE001 - an unresolvable re-export chain
                r = None
            if r and r in st:
                return r
    return None


def _decorated_sibling(b, root: str, rel: str, decorator: str) -> str | None:
    """The first definition (in file order) of `rel`, at the parent, decorated like the new one (`@head(...)`)."""
    import ast as _ast
    head = decorator.lstrip("@").split("(", 1)[0].strip()
    path = os.path.join(root, rel)
    try:
        tree = _ast.parse(open(path, encoding="utf8", errors="replace").read())
    except (OSError, SyntaxError, ValueError):
        return None
    by_line = {s.line_range[0]: s.qualified_name for s in b.symbol_table
               if s.file == path and s.kind in ("function", "method", "class")}
    for node in _ast.walk(tree):
        if isinstance(node, (_ast.FunctionDef, _ast.AsyncFunctionDef, _ast.ClassDef)):
            for dec in node.decorator_list:
                d = dec.func if isinstance(dec, _ast.Call) else dec
                try:
                    text = _ast.unparse(d)
                except Exception:  # noqa: BLE001
                    continue
                if text == head:
                    q = by_line.get(node.lineno) or by_line.get(dec.lineno)
                    if q is None:
                        q = next((v for k, v in by_line.items() if dec.lineno <= k <= node.lineno), None)
                    if q:
                        return q
    return None


def _worktree(clone: str, rev: str, path: str) -> None:
    subprocess.run(["git", "-C", clone, "worktree", "prune"], capture_output=True)
    subprocess.run(["git", "-C", clone, "worktree", "add", "-q", "--detach", path, rev], check=True,
                   capture_output=True)


def _mentions(text: str, files: set[str]) -> list[str]:
    out = []
    for m in re.finditer(r"[\w./-]+\.py\b", text):
        f = m.group(0).lstrip("./")
        if f in files and f not in out:
            out.append(f)
    return out


def run_instance(job: tuple) -> dict:
    clones, inst, arm, tb = job
    from harness.experiments.r3.tools import ToolLayer
    from harness.experiments.r3.working_index import WorkingIndex
    clone = os.path.join(clones, inst["repo"])
    tmp = tempfile.mkdtemp(prefix="pb-")
    work, shadow = os.path.join(tmp, "work"), os.path.join(tmp, "shadow")
    rec = {"repo": inst["repo"], "commit": inst["commit"], "track": inst["track"], "arm": arm}
    wi = layer = None
    try:
        import time
        t0 = time.time()
        _worktree(clone, inst["parent"], work)
        wi = WorkingIndex(work, shadow, incremental=True, lazy_tags=True)
        rec["index_seconds"] = round(time.time() - t0, 1)
        layer = ToolLayer(wi, TOKENIZER if os.path.exists(TOKENIZER) else None, lazy_install=True)
        layer.menu, layer.route_symbols, layer.honest_impact = True, True, True
        if arm == "PRISM_GW_S":
            from harness.experiments.r3.runner import phase2_tools
            phase2_tools(layer)
        b = wi.builder
        files = {os.path.relpath(s.file, shadow) if os.path.isabs(s.file) else s.file for s in b.symbol_table}
        files |= {os.path.relpath(os.path.join(dp, f), shadow) for dp, _d, fs in os.walk(shadow)
                  for f in fs if f.endswith(".py") and ".git" not in dp}
        gold, allowed = gold_and_filter(inst)
        present = {g for g in gold if g in files}
        idents = identifiers(clone, inst)
        anc = anchors(b, inst, idents, shadow)
        calls = []
        if arm == "PRISM_GW_S" and inst["track"] == "bugfix" and tb and tb.get("text"):
            calls.append(("failure_slice", {"text": tb["text"]}))
            rec["anchor_source"] = "traceback"
        else:
            rec["anchor_source"] = "anchors"
        for a in anc:
            calls += [("prism_change_context", {"symbol": a}), ("prism_find_references", {"symbol": a})]
        ranked, offset, spent, outs = [], {}, 0, []
        for tool, args in calls:
            t1 = time.time()
            out = layer.failure_slice(args["text"]) if tool == "failure_slice" else layer.call(tool, **args)
            outs.append((tool, args.get("symbol", "")[:80], layer._toks(out), round(time.time() - t1, 1)))
            pos = 0
            for line in out.splitlines(keepends=True):
                for f in _mentions(line, files):
                    if f not in offset and allowed(f):
                        offset[f] = spent + pos
                        ranked.append(f)
                pos += layer._toks(line)
            spent += layer._toks(out)
            if "Example to follow: `" in out and "exemplar" not in rec:
                rec["exemplar"] = _exemplar_summary(out)
        rec.update(anchors=anc, calls=outs, tokens=spent, gold=sorted(gold), gold_present=len(present),
                   top10=ranked[:10], ranked=ranked[:50], first_token={f: offset[f] for f in ranked[:50]})
        for k in K:
            rec[f"recall@{k}"] = len(present & set(ranked[:k])) / len(present) if present else None
        for t in BUDGETS:
            rec[f"recall@{t}tok"] = (len({f for f in present if f in offset and offset[f] < t}) / len(present)
                                     if present else None)
        rec["recall@all"] = len(present & set(ranked)) / len(present) if present else None
    except Exception as exc:  # noqa: BLE001 - one instance failing is recorded, the run goes on
        import traceback
        where = traceback.extract_tb(exc.__traceback__)[-1]
        rec["error"] = f"{type(exc).__name__}: {exc} at {where.filename}:{where.lineno}"[:500]
    finally:
        for x in (layer, wi):
            try:
                x and x.close()
            except Exception:  # noqa: BLE001
                pass
        subprocess.run(["git", "-C", clone, "worktree", "remove", "--force", work], capture_output=True)
        subprocess.run(["git", "-C", clone, "worktree", "prune"], capture_output=True)
        shutil.rmtree(tmp, ignore_errors=True)
    return rec


def _exemplar_summary(out: str) -> dict:
    """The first exemplar an output shows: its sibling, the parts it packed (kind -> file) and its token count."""
    text = out[out.index("Example to follow: `"):]
    head = text.splitlines()[0]
    m = re.match(r"Example to follow: `([^`]+)`.*?; (\d+) tokens\):", head)
    parts: dict[str, list[str]] = {}
    for kind, label in (("definition", "Definition"), ("registration", "Registered"), ("decorator", "Decorated"),
                        ("test", "Its test"),
                        ("reexport", "Re-exported")):
        for f in re.findall(rf"^  {label}(?: \(shortened\))? \(([^:)]+)", text, re.M):
            parts.setdefault(kind, []).append(f)
    return {"sibling": m.group(1) if m else None, "tokens": int(m.group(2)) if m else None, "parts": parts}


def summarize(rows: list[dict]) -> dict:
    out = {}
    for t in ("bugfix", "field", "feature"):
        rs = [r for r in rows if r["track"] == t and r.get("gold_present")]
        keys = [f"recall@{k}" for k in K] + [f"recall@{b}tok" for b in BUDGETS] + ["recall@all"]
        out[t] = {"instances": sum(1 for r in rows if r["track"] == t), "scored": len(rs),
                  "errors": sum(1 for r in rows if r["track"] == t and r.get("error")),
                  **{f"mean_{k}": round(sum(r[k] for r in rs) / len(rs), 3) if rs else None for k in keys},
                  "median_tokens": sorted(r["tokens"] for r in rs)[len(rs) // 2] if rs else None}
    return out


def _child(job, path, mem_gb, fn=None):
    import resource
    cap = int(mem_gb * (1 << 30))
    resource.setrlimit(resource.RLIMIT_AS, (cap, cap))
    try:
        row = (fn or run_instance)(job)
    except MemoryError:
        row = {"repo": job[1]["repo"], "commit": job[1]["commit"], "track": job[1]["track"],
               "error": f"MemoryError (cap {mem_gb} GB)"}
    with open(path, "w") as f:
        json.dump(row, f)


def _run_checkpointed(jobs, n, ckpt, mem_gb, fn=None):
    """One process per instance, rows appended to ``ckpt`` as they finish.

    A pool worker killed by the kernel hangs ``multiprocessing.Pool`` forever,
    so each instance gets its own process; a dead one yields an error row and a
    restarted run skips the rows already in ``ckpt``.
    """
    import multiprocessing as mp
    import tempfile
    import time
    done = {}
    if os.path.exists(ckpt):
        for x in open(ckpt):
            r = json.loads(x)
            if not r.get("error"):                     # a failed instance is tried again
                done[(r["repo"], r["commit"])] = r
    todo = [j for j in jobs if (j[1]["repo"], j[1]["commit"]) not in done]
    running = []
    tmp = tempfile.mkdtemp(prefix="pbrow-")
    while todo or running:
        while todo and len(running) < n:
            j = todo.pop(0)
            path = os.path.join(tmp, f"{len(done) + len(todo) + len(running)}-{j[1]['commit'][:10]}.json")
            p = mp.get_context("fork").Process(target=_child, args=(j, path, mem_gb, fn))
            p.start()
            running.append((p, j, path))
        time.sleep(1)
        for item in list(running):
            p, j, path = item
            if p.is_alive():
                continue
            p.join()
            running.remove(item)
            if p.exitcode == 0 and os.path.exists(path):
                row = json.load(open(path))
            else:
                row = {"repo": j[1]["repo"], "commit": j[1]["commit"], "track": j[1]["track"],
                       "error": f"instance process exited with code {p.exitcode}"}
            done[(row["repo"], row["commit"])] = row
            with open(ckpt, "a") as f:
                f.write(json.dumps(row) + "\n")
            print(f"[{len(done)}/{len(jobs)}] {row['repo']} {row['commit'][:10]} "
                  f"{'ERR ' + row['error'][:80] if row.get('error') else 'ok'}", flush=True)
    return [done[(j[1]["repo"], j[1]["commit"])] for j in jobs]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("clones")
    ap.add_argument("instances")
    ap.add_argument("out")
    ap.add_argument("--arm", default="PRISM_GW_R", choices=("PRISM_GW_R", "PRISM_GW_S"))
    ap.add_argument("--tracebacks")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--only")
    ap.add_argument("--exclude", help="a repository to leave out (run it separately with fewer jobs)")
    ap.add_argument("--mem-gb", type=float, default=6.0,
                    help="address-space cap per instance process; a cap hit becomes an error row")
    a = ap.parse_args(argv)
    insts = [json.loads(x) for x in open(a.instances)]
    if a.only:
        insts = [i for i in insts if i["repo"] == a.only or i["commit"].startswith(a.only)]
    if a.exclude:
        insts = [i for i in insts if i["repo"] != a.exclude]
    tbs = {}
    if a.tracebacks and os.path.exists(a.tracebacks):
        for x in open(a.tracebacks):
            r = json.loads(x)
            if r.get("status") == "traceback":
                tbs[(r["repo"], r["commit"])] = r
    jobs = [(os.path.abspath(a.clones), i, a.arm, tbs.get((i["repo"], i["commit"]))) for i in insts]
    rows = _run_checkpointed(jobs, a.jobs, a.out + ".partial.jsonl", a.mem_gb)
    summary = summarize(rows)
    json.dump({"method": f"{a.arm} menu tools, scripted anchors (harness/experiments/task_general/prism_bench.py)",
               "summary": summary, "instances": rows}, open(a.out, "w"), indent=1)
    print(json.dumps(summary, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
