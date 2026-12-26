"""Phase A2 pilot: v2 summary cards on 9 repositories (docs/r4/phase4/NO_ANCHOR_DESIGN.md §13).

**Cards.** The locked v2 pipeline unchanged (`prism.summaries.pipeline.build_index`: v2 cards, `qwen2.5-coder:14b-
instruct-q8_0`, the v2 prompt, lint and repair). Each pilot start state is indexed by `prism.cli.build_pipeline`
(`tag=False`: the card keys are identical with and without the tagging stage, checked on cattrs) and summarized with
`only` = its non-test source functions and `from_cache` = every summary an earlier state already produced for the
same card key, so a card is summarized once however many states hold it. A card holds the function's qualified name,
scope, decorators, signature, direct callees and callers, raises and docstring; its key is a hash of that text, so a
function whose callers changed gets a new card. `card_table` counts these keys exactly, on CPU.

**Rankings,** per pilot task, best chunk per file, over non-test Python source (the A2 baseline, §12.1), on the
dense index's chunks at the task's revision:

| engine | what ranks |
|---|---|
| `bm25_src` | BM25 over every chunk (BASELINE's `semantic_search`), then source only |
| `dense_src` | the stored jina vectors; the query fp32 on CPU |
| `bm25_cards`, `dense_cards` | each function's v2 summary (its chunk takes the best score of the functions it holds) |
| `bm25_doc`, `dense_doc` | the no-LLM control: each function's signature and docstring (the card's own lines) |
| `combined` | RRF(bm25_src, dense_src) |
| `combined_doc` | RRF(bm25_src, dense_src, bm25_doc, dense_doc) |
| `dense_cards_fused` | RRF(dense_src, bm25_cards, dense_cards) ("Dense_src + cards") |
| `combined_cards` | RRF(bm25_src, dense_src, bm25_cards, dense_cards) |

RRF k = 60, the same as A1. Cards and the control enter the fusions the same way (both their BM25 and dense lists).

**Kill switch (pre-registered in §13, before any card exists).** On the pilot's scored tasks, `combined_cards` must
beat each of `dense_src`, `combined` and `combined_doc`:

- **primary, Top-5:** per task, a hit in the top 5 or not; more tasks where only `combined_cards` hits than where only
  the comparator does, with a two-sided exact sign test p < 0.10;
- **guardrails:** its Top-1 rate and its MRR are not lower than the comparator's by more than 0.02.

Pass on all three: build the other 6 repositories. Otherwise, stop: no further card build.
"""
from __future__ import annotations

import collections
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import tempfile

from harness.experiments.r4.noanchor import phase_a1 as A
from harness.experiments.task_general.mine import is_test

PILOT_REPOS = ("arrow", "cattrs", "marshmallow", "packaging", "pendulum", "rich", "aiohttp", "scrapy", "sqlglot")
A1_RESULTS = os.path.join(A.ROOT, "reports/task_general/phase4/noanchor/phase_a1/results.jsonl")
ENGINES = ("bm25_src", "dense_src", "bm25_cards", "dense_cards", "bm25_doc", "dense_doc", "combined", "combined_doc",
           "dense_cards_fused", "combined_cards")
FUSIONS = {"combined": ("bm25_src", "dense_src"),
           "combined_doc": ("bm25_src", "dense_src", "bm25_doc", "dense_doc"),
           "dense_cards_fused": ("dense_src", "bm25_cards", "dense_cards"),
           "combined_cards": ("bm25_src", "dense_src", "bm25_cards", "dense_cards")}
KILL_SWITCH = {"arm": "combined_cards", "comparators": ("dense_src", "combined", "combined_doc"),
               "primary": "top5", "alpha": 0.10, "guardrails": ("top1", "rr"), "guardrail_margin": 0.02}
KS = (1, 5, 10, 20, 50)


def is_src(path: str) -> bool:
    return path.endswith(".py") and not is_test(path)


def pilot_tasks() -> list[dict]:
    """The frozen tasks in the pilot repositories that Phase A1 could score (an anchor at the revision)."""
    scored = {json.loads(x)["id"] for x in open(A1_RESULTS) if json.loads(x)["n_anchors"]}
    return [t for t in A.load() if t["repo"] in PILOT_REPOS and t["id"] in scored]


def pilot_states() -> dict[str, list[str]]:
    st = collections.defaultdict(set)
    for t in pilot_tasks():
        st[t["repo"]].add(t["parent"])
    return {r: sorted(v) for r, v in sorted(st.items())}


# ---------------------------------------------------------------------------------------------- cards
def _worktree(clone: str, rev: str) -> str:
    work = tempfile.mkdtemp(prefix="a2_")
    subprocess.run(["git", "-C", clone, "worktree", "add", "-q", "--detach", work, rev], check=True)
    return work


def _drop(clone: str, work: str) -> None:
    subprocess.run(["git", "-C", clone, "worktree", "remove", "--force", work], capture_output=True)
    shutil.rmtree(work, ignore_errors=True)


def state_cards(work: str):
    """(builder, [{qname, path, lo, hi, key, card, signature, docstring}]) for the non-test source functions."""
    from prism.cli import build_pipeline
    from prism.graph.entry_points import find_entry_points
    from prism.query.nlq import NLQIndex
    from prism.summaries.cards import build_card
    from prism.summaries.index import function_symbols
    from prism.summaries.pipeline import LOCKED_MODEL, card_key
    builder, _t = build_pipeline(work, use_cache=False, tag=False)
    nlq = NLQIndex(builder, work)
    entries = find_entry_points(builder)
    out = []
    for s in function_symbols(nlq.pool):
        rel = os.path.relpath(s.file, work).replace(os.sep, "/") if os.path.isabs(s.file) else s.file
        if not is_src(rel):
            continue
        c = build_card(builder, {}, entries, s.qualified_name, axes=False)
        if not c:
            continue
        sig = next((ln.split(": ", 1)[1] for ln in c["card"].splitlines() if ln.startswith("Signature")), "")
        out.append({"qname": s.qualified_name, "path": rel, "lo": s.line_range[0], "hi": s.line_range[1],
                    "key": card_key(LOCKED_MODEL, c["card"]), "card": c["card"], "signature": sig,
                    "docstring": c["docstring"] or ""})
    return builder, out


def _repo_cards(job) -> dict:
    """One repository's states (a worker process): appends each finished state to `<out>/parts/<repo>.jsonl`
    (resumable per state)."""
    clones, out, repo, revs = job
    part = os.path.join(out, "parts", f"{repo}.jsonl")
    done = {json.loads(x)["rev"] for x in open(part)} if os.path.exists(part) else set()
    for rev in revs:
        if rev in done:
            continue
        clone = os.path.join(clones, repo)
        work = _worktree(clone, rev)
        try:
            _b, rows = state_cards(work)
        finally:
            _drop(clone, work)
        with open(part, "a") as fh:
            fh.write(json.dumps({"repo": repo, "rev": rev, "rows": rows}) + "\n")
        print(repo, rev[:8], len(rows), "functions", flush=True)
    return {"repo": repo}


def card_table(clones: str, out: str, procs: int = 4) -> dict:
    """Exact v2 card keys over the pilot states (CPU, one worker per repository, resumable). Writes, in the format
    `summarize_cards` and `evaluate` read: `cards.jsonl` (key, qname, card), `cards_meta.jsonl` (key, signature,
    docstring), `state_functions.jsonl` (per state: [qname, path, lo, hi, key]), and `card_table.json`."""
    from multiprocessing import Pool
    os.makedirs(os.path.join(out, "parts"), exist_ok=True)
    states = pilot_states()
    jobs = sorted(((clones, out, r, v) for r, v in states.items()), key=lambda j: -len(j[3]))
    with Pool(procs) as pool:
        list(pool.imap_unordered(_repo_cards, jobs))
    seen: dict[str, dict] = {}
    per_repo = {}
    with open(os.path.join(out, "state_functions.jsonl"), "w") as sf:
        for repo in states:
            keys_repo, fns = set(), []
            for x in open(os.path.join(out, "parts", f"{repo}.jsonl")):
                d = json.loads(x)
                for r in d["rows"]:
                    seen.setdefault(r["key"], r)
                    keys_repo.add(r["key"])
                sf.write(json.dumps({"repo": repo, "rev": d["rev"], "counts": {}, "functions": [
                    [r["qname"], r["path"], r["lo"], r["hi"], r["key"]] for r in d["rows"]]}) + "\n")
                fns.append(len(d["rows"]))
            per_repo[repo] = {"states": len(fns), "unique_keys": len(keys_repo),
                              "functions_per_state_median": sorted(fns)[len(fns) // 2]}
    with open(os.path.join(out, "cards.jsonl"), "w") as c, open(os.path.join(out, "cards_meta.jsonl"), "w") as m:
        for r in seen.values():
            c.write(json.dumps({"key": r["key"], "qname": r["qname"], "card": r["card"]}) + "\n")
            m.write(json.dumps({"key": r["key"], "signature": r["signature"], "docstring": r["docstring"]}) + "\n")
    res = {"unique_card_keys": len(seen), "per_repo": per_repo, "states": sum(len(v) for v in states.values())}
    json.dump(res, open(os.path.join(out, "card_table.json"), "w"), indent=1)
    return res


def summarize_cards(table_dir: str, out: str, base_urls: list[str], threads: int, deadline=None, log=print,
                    max_batches: int | None = None) -> dict:
    """The locked v2 pipeline's own steps (`summarize_batch`: one plain-English sentence per card, `BATCH` cards per
    request; then `lint` and, for a flagged summary, `repair`), applied to every unique card of the card table, per
    repository, in batches of `BATCH`. Each finished batch is appended to `summaries.jsonl` (the checkpoint; a
    rerun continues after it). This equals `build_index` for v2 except that a batch groups cards of one repository
    rather than of one state."""
    import concurrent.futures as cf
    import time
    from prism.summaries.lint import lint
    from prism.summaries.pipeline import BATCH, LOCKED_MODEL, Ollama, repair, summarize_batch
    os.makedirs(out, exist_ok=True)
    sp = os.path.join(out, "summaries.jsonl")
    done = {json.loads(x)["key"] for x in open(sp)} if os.path.exists(sp) else set()
    cards = [json.loads(x) for x in open(os.path.join(table_dir, "cards.jsonl"))]
    todo = [c for c in cards if c["key"] not in done]
    # the same function can have several cards (one per state whose context differs); `summarize_batch` keys a
    # reply by qualified name, so a batch never holds two cards of one name
    batches, cur, names = [], [], set()
    pending_cards = list(todo)
    while pending_cards:
        rest = []
        for c in pending_cards:
            if c["qname"] in names or len(cur) >= BATCH:
                rest.append(c)
                if len(cur) >= BATCH:
                    batches.append(cur)
                    cur, names = [], set()
                continue
            cur.append(c)
            names.add(c["qname"])
        if cur:
            batches.append(cur)
            cur, names = [], set()
        pending_cards = rest
    llm = Ollama(LOCKED_MODEL, base_urls)
    counts = collections.Counter()
    t0 = time.time()

    def one(batch):
        cmap = {c["qname"]: c["card"] for c in batch}
        got = summarize_batch(llm, cmap, list(cmap))
        res = []
        for c in batch:
            s = got.get(c["qname"])
            if not s:
                res.append({"key": c["key"], "summary": "", "failed": True})
                continue
            flagged = any(lint(s, c["card"]).values())
            new = repair(llm, s, c["card"]) if flagged else s
            res.append({"key": c["key"], "summary": new, "repaired": new != s, "flagged": flagged})
        return res
    with open(sp, "a") as fh, cf.ThreadPoolExecutor(threads) as ex:
        n = 0
        pending = []
        for b in batches:
            if (deadline is not None and time.time() > deadline) or (max_batches is not None and n >= max_batches):
                break
            pending.append(ex.submit(one, b))
            n += 1
            if len(pending) >= threads * 2:
                for r in pending.pop(0).result():
                    fh.write(json.dumps(r) + "\n")
                    counts["failed" if r.get("failed") else "summarized"] += 1
                    counts["repaired"] += bool(r.get("repaired"))
                fh.flush()
        for p in pending:
            for r in p.result():
                fh.write(json.dumps(r) + "\n")
                counts["failed" if r.get("failed") else "summarized"] += 1
                counts["repaired"] += bool(r.get("repaired"))
            fh.flush()
    total = sum(1 for _ in open(sp))
    log(f"{counts['summarized']} summarized, {counts['repaired']} repaired, {counts['failed']} failed in "
        f"{time.time() - t0:.0f} s; {total}/{len(cards)} cards done")
    return {**counts, "done": total, "cards": len(cards), "seconds": round(time.time() - t0, 1),
            "calls": llm.usage}


def summarize_states(clones: str, out: str, base_urls: list[str], threads: int, deadline=None, log=print,
                     max_states: int | None = None) -> dict:
    """Run the locked pipeline per pilot state, `from_cache` = every summary so far (by card key); append new ones
    to `summaries.jsonl` (key, summary) and each state's functions to `state_functions.jsonl` (the checkpoints)."""
    import time
    from prism.summaries.index import index_path, read_index
    from prism.summaries.pipeline import LOCKED_MODEL, build_index
    os.makedirs(out, exist_ok=True)
    sp, fp = os.path.join(out, "summaries.jsonl"), os.path.join(out, "state_functions.jsonl")
    mp = os.path.join(out, "cards_meta.jsonl")              # key -> signature, docstring (the no-LLM control)
    meta_seen = {json.loads(x)["key"] for x in open(mp)} if os.path.exists(mp) else set()
    store = {json.loads(x)["key"]: json.loads(x)["summary"] for x in open(sp)} if os.path.exists(sp) else {}
    done = {(json.loads(x)["repo"], json.loads(x)["rev"]) for x in open(fp)} if os.path.exists(fp) else set()
    counts = collections.Counter()
    todo = [(repo, rev) for repo, revs in pilot_states().items() for rev in revs if (repo, rev) not in done]
    import concurrent.futures as cf

    def prepare(repo, rev):                 # CPU: index the state and build its cards (runs ahead, in a thread)
        clone = os.path.join(clones, repo)
        work = _worktree(clone, rev)
        try:
            builder, rows = state_cards(work)
        except Exception:
            _drop(clone, work)
            raise
        return work, builder, rows

    with cf.ThreadPoolExecutor(1) as pool:
        nxt = pool.submit(prepare, *todo[0]) if todo else None
        for k, (repo, rev) in enumerate(todo):
            if (deadline is not None and time.time() > deadline) or (max_states is not None
                                                                      and counts["states"] >= max_states):
                if nxt is not None:                 # drop the prefetched state; it is redone next time
                    try:
                        w, _b, _r = nxt.result()
                        _drop(os.path.join(clones, repo), w)
                    except Exception:
                        pass
                return {"stopped": True, **counts, "summaries": len(store)}
            t0 = time.time()
            work, builder, rows = nxt.result()
            t_prep = round(time.time() - t0, 1)
            nxt = pool.submit(prepare, *todo[k + 1]) if k + 1 < len(todo) else None
            clone = os.path.join(clones, repo)
            try:
                only = {r["qname"] for r in rows}
                cache = {r["qname"]: {"key": r["key"], "summary": store[r["key"]]} for r in rows if r["key"] in store}
                c = build_index(builder, work, model=LOCKED_MODEL, base_urls=base_urls, threads=threads,
                                from_cache=cache, only=only, log=log)
                idx = (read_index(index_path(work)) or {}).get("functions", {})
                new = 0
                with open(sp, "a") as fh:
                    for r in rows:
                        e = idx.get(r["qname"])
                        if e and e.get("summary") and e.get("key") == r["key"] and r["key"] not in store:
                            store[r["key"]] = e["summary"]
                            fh.write(json.dumps({"key": r["key"], "summary": e["summary"]}) + "\n")
                            new += 1
                with open(mp, "a") as fh:
                    for r in rows:
                        if r["key"] not in meta_seen:
                            meta_seen.add(r["key"])
                            fh.write(json.dumps({"key": r["key"], "signature": r["signature"],
                                                 "docstring": r["docstring"]}) + "\n")
                with open(fp, "a") as fh:
                    fh.write(json.dumps({"repo": repo, "rev": rev, "seconds": round(time.time() - t0, 1),
                                         "waited_for_index_seconds": t_prep,
                                         "counts": {k2: c.get(k2) for k2 in ("functions", "cards", "imported",
                                                                            "summarized", "repaired", "failed")},
                                         "functions": [[r["qname"], r["path"], r["lo"], r["hi"], r["key"]]
                                                       for r in rows]}) + "\n")
                counts["states"] += 1
                counts["new_summaries"] += new
                log(f"{repo} {rev[:8]}: {len(rows)} functions, {new} new summaries, {len(store)} in all, "
                    f"{time.time() - t0:.0f} s (waited {t_prep} s for the index)")
            finally:
                _drop(clone, work)
    return {"stopped": False, **counts, "summaries": len(store)}


# ---------------------------------------------------------------------------------------------- evaluation
class TextIndex:
    """BM25 and dense over a state's function texts (the BASELINE tokenizer; k1 1.5, b 0.75)."""

    def __init__(self, texts: list[str], encode_many=None, cache: dict | None = None):
        self.words = [collections.Counter(A._words(t)) for t in texts]
        self.df = collections.Counter(w for c in self.words for w in c)
        self.avg = sum(sum(c.values()) for c in self.words) / max(len(self.words), 1)
        self.vecs = None
        if encode_many is not None and texts:
            import numpy as np
            cache = {} if cache is None else cache
            need = [t for t in dict.fromkeys(texts) if t not in cache]
            for i in range(0, len(need), 64):
                part = need[i:i + 64]
                for t, v in zip(part, encode_many(part)):
                    cache[t] = np.asarray(v, dtype=np.float32)
            self.vecs = np.stack([cache[t] for t in texts])

    def bm25(self, query: str) -> list[tuple[int, float]]:
        q, n, k1, b = set(A._words(query)), len(self.words), 1.5, 0.75
        out = []
        for i, c in enumerate(self.words):
            length, s = sum(c.values()), 0.0
            for w in q:
                tf = c.get(w, 0)
                if tf:
                    idf = math.log(1 + (n - self.df[w] + 0.5) / (self.df[w] + 0.5))
                    s += idf * tf * (k1 + 1) / (tf + k1 * (1 - b + b * length / max(self.avg, 1)))
            if s > 0:
                out.append((i, s))
        return out

    def dense(self, qvec) -> list[tuple[int, float]]:
        if self.vecs is None or qvec is None:
            return []
        import numpy as np
        return list(enumerate((self.vecs @ np.asarray(qvec, dtype=np.float32)).tolist()))


def to_chunks(st: "A.State", funcs: list[dict], scored: list[tuple[int, float]]) -> list[int]:
    """A function ranking as a chunk ranking: each source chunk takes the best score of the functions it holds
    (the innermost chunk holding the function's first line)."""
    best: dict[int, float] = {}
    for i, s in scored:
        f = funcs[i]
        u = A.unit_of(st, f["path"], f["lo"])
        if u is None:
            u = next((j for j in st.py_units.get(f["path"], ()) if st.chunks[j][1] <= f["lo"] <= st.chunks[j][2]),
                     None)
        if u is not None and s > best.get(u, float("-inf")):
            best[u] = s
    return [u for u, _s in sorted(best.items(), key=lambda x: (-x[1], x[0]))]


def evaluate_state(tasks: list[dict], work: str, chunk_rows: list[dict], vectors, encode, encode_many,
                   funcs: list[dict], summaries: dict[str, str], cache: dict | None = None,
                   enc_cache: dict | None = None) -> list[dict]:
    st = A.State(work, chunk_rows, vectors, cache)
    st.py_units = collections.defaultdict(list)
    for i in A.def_units(st):
        st.py_units[st.chunks[i][0]].append(i)
    src = [i for i, c in enumerate(st.chunks) if is_src(c[0])]
    src_set = set(src)
    card_texts = [summaries.get(f["key"], "") for f in funcs]
    doc_texts = [f"{f['signature']} {f['docstring']}".strip() for f in funcs]
    cards_ix = TextIndex(card_texts, encode_many, enc_cache)
    doc_ix = TextIndex(doc_texts, encode_many, enc_cache)
    out = []
    for t in tasks:
        spans = A.gold_spans(work, t["anchors"])
        q = t["prompt"]
        qv = encode(q) if encode else None
        r = {"bm25_src": [i for i in st.bm25(q) if i in src_set],
             "dense_src": [i for i in st.dense(qv) if i in src_set],
             "bm25_cards": to_chunks(st, funcs, cards_ix.bm25(q)), "dense_cards": to_chunks(st, funcs, cards_ix.dense(qv)),
             "bm25_doc": to_chunks(st, funcs, doc_ix.bm25(q)), "dense_doc": to_chunks(st, funcs, doc_ix.dense(qv))}
        for name, parts in FUSIONS.items():
            r[name] = A.rrf(*[r[p] for p in parts if r[p]])
        rec = {"id": t["id"], "family": t["family"], "repo": t["repo"], "prompt_pass": t["prompt_pass"],
               "banned_hint_shown": t["banned_hint_shown"], "class_word_subset": t["class_word_subset"],
               "n_anchors": len(spans), "cards_coverage": round(sum(bool(x) for x in card_texts) / max(len(funcs), 1), 4),
               "engines": {}}
        for e in ENGINES:
            items = A.per_file([(*st.chunks[i], i) for i in r[e]])
            m = A.metrics(items, spans, lambda it: st.cost(it[4]))
            m.update({f"top{k}": m.get("rank") is not None and m["rank"] <= k for k in KS if k != 1})
            rec["engines"][e] = {**m, "top": [list(x[:3]) for x in items[:20]]}
        out.append(rec)
    return out


def kill_switch(rows: list[dict]) -> dict:
    """The pre-registered rule (module docstring; §13)."""
    ks = KILL_SWITCH
    rows = [r for r in rows if r["n_anchors"]]
    arm = ks["arm"]
    res = {"n": len(rows), "rule": ks, "comparisons": {}}
    ok_all = True
    for comp in ks["comparators"]:
        a = [bool(r["engines"][arm][ks["primary"]]) for r in rows]
        b = [bool(r["engines"][comp][ks["primary"]]) for r in rows]
        wins, losses = sum(x and not y for x, y in zip(a, b)), sum(y and not x for x, y in zip(a, b))
        p = A._sign_p(wins, losses)
        guard = {}
        for g in ks["guardrails"]:
            ma = sum(float(r["engines"][arm][g] or 0) for r in rows) / len(rows)
            mb = sum(float(r["engines"][comp][g] or 0) for r in rows) / len(rows)
            guard[g] = {"arm": round(ma, 4), "comparator": round(mb, 4), "ok": ma >= mb - ks["guardrail_margin"]}
        ok = wins > losses and p < ks["alpha"] and all(v["ok"] for v in guard.values())
        ok_all &= ok
        res["comparisons"][comp] = {"wins": wins, "losses": losses, "sign_p": round(p, 4), "guardrails": guard,
                                    "pass": ok}
    res["pass"] = ok_all
    res["decision"] = ("build the other 6 repositories" if ok_all else
                       "stop: cards do not earn the full build; prism_search = BM25 + dense over source")
    return res


def summary_table(rows: list[dict]) -> dict:
    rows = [r for r in rows if r["n_anchors"]]
    splits = {"all": lambda r: True, "prompt_pass=1": lambda r: r["prompt_pass"] == 1,
              "prompt_pass=2": lambda r: r["prompt_pass"] == 2, "hint_shown": lambda r: r["banned_hint_shown"],
              "class_word_subset": lambda r: r["class_word_subset"]}
    for fam in sorted({r["family"] for r in rows}):
        splits[f"family={fam}"] = (lambda f: lambda r: r["family"] == f)(fam)
    out = {}
    for name, f in splits.items():
        sel = [r for r in rows if f(r)]
        out[name] = {e: {"n": len(sel), "top1": A._mean([r["engines"][e]["top1"] for r in sel]),
                         **{f"top{k}": A._mean([r["engines"][e][f"top{k}"] for r in sel]) for k in KS if k != 1},
                         "mrr": A._mean([r["engines"][e]["rr"] for r in sel]),
                         "recall_4k": A._mean([r["engines"][e]["recall_4k"] for r in sel])} for e in ENGINES}
    return out


def evaluate(clones: str, index_dir: str, a2_out: str, encode, encode_many, log=print) -> dict:
    """Every pilot task: `eval.jsonl`, `phase_a2_pilot.json` (tables and the kill switch) and `PHASE_A2_PILOT.md`."""
    import numpy as np
    summaries = {json.loads(x)["key"]: json.loads(x)["summary"] for x in open(os.path.join(a2_out, "summaries.jsonl"))}
    meta = {json.loads(x)["key"]: json.loads(x) for x in open(os.path.join(a2_out, "cards_meta.jsonl"))}
    fstate = {}
    for x in open(os.path.join(a2_out, "state_functions.jsonl")):
        d = json.loads(x)
        fstate[(d["repo"], d["rev"])] = [{"qname": q, "path": p, "lo": lo, "hi": hi, "key": k,
                                          "signature": meta.get(k, {}).get("signature", ""),
                                          "docstring": meta.get(k, {}).get("docstring", "")}
                                         for q, p, lo, hi, k in d["functions"]]
    by_state = collections.defaultdict(list)
    for t in pilot_tasks():
        by_state[(t["repo"], t["parent"])].append(t)
    rows, enc_cache = [], {}
    for (repo, rev), ts in sorted(by_state.items()):
        clone = os.path.join(clones, repo)
        work = _worktree(clone, rev)
        try:
            chunk_rows = [json.loads(x) for x in open(os.path.join(index_dir, repo, f"chunks_{rev[:12]}.jsonl"))]
            vectors = np.load(os.path.join(index_dir, repo, "vectors.f16.npy"), mmap_mode="r")
            rows += evaluate_state(ts, work, chunk_rows, vectors, encode, encode_many, fstate[(repo, rev)], summaries,
                                   enc_cache=enc_cache)
            log(f"eval {repo} {rev[:8]}: {len(ts)} tasks")
        finally:
            _drop(clone, work)
    with open(os.path.join(a2_out, "eval.jsonl"), "w") as fh:
        fh.writelines(json.dumps(r) + "\n" for r in rows)
    res = {"tasks": len(rows), "tables": summary_table(rows), "kill_switch": kill_switch(rows)}
    json.dump(res, open(os.path.join(a2_out, "phase_a2_pilot.json"), "w"), indent=1)
    open(os.path.join(a2_out, "PHASE_A2_PILOT.md"), "w").write(markdown(res))
    return res


def markdown(res: dict) -> str:
    ks = res["kill_switch"]
    L = ["# Phase A2 pilot: v2 cards on 9 repositories", "",
         f"{res['tasks']} pilot tasks; source only; best chunk per file. Kill switch: **{'PASS' if ks['pass'] else 'FAIL'}** "
         f"- {ks['decision']}.", "",
         "| combined_cards vs | Top-5 wins | losses | sign p | Top-1 (arm / comp) | MRR (arm / comp) | pass |",
         "|---|---|---|---|---|---|---|"]
    for c, v in ks["comparisons"].items():
        g = v["guardrails"]
        L.append(f"| {c} | {v['wins']} | {v['losses']} | {v['sign_p']} | {g['top1']['arm']} / {g['top1']['comparator']} "
                 f"| {g['rr']['arm']} / {g['rr']['comparator']} | {v['pass']} |")
    for name, t in res["tables"].items():
        L += ["", f"### {name}", "", "| engine | n | top-1 | top-5 | top-10 | top-20 | top-50 | MRR | recall@4K |",
              "|---|---|---|---|---|---|---|---|---|"]
        for e, m in t.items():
            L.append(f"| {e} | {m['n']} | {m['top1']} | {m['top5']} | {m['top10']} | {m['top20']} | {m['top50']} | "
                     f"{m['mrr']} | {m['recall_4k']} |")
    return "\n".join(L) + "\n"


def main(argv=None) -> int:
    import sys
    a = argv or sys.argv[1:]
    print(json.dumps(card_table(a[0], a[1], int(a[2]) if len(a) > 2 else 4), indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
