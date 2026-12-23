"""Phase A2 pilot evaluation (harness/experiments/r4/noanchor/phase_a2.py) on the tiny repository of the A1 tests."""
import json
import subprocess

import numpy as np

from harness.experiments.r4.noanchor import phase_a1 as A
from harness.experiments.r4.noanchor import phase_a2 as P
from tests.test_noanchor_phase_a1 import _vec, repo  # noqa: F401  (the fixture)


def _encode_many(texts):
    return np.stack([_vec(t) for t in texts])


def test_cards_rank_the_function_they_describe(repo, tmp_path):  # noqa: F811
    clones, idx, rev = repo
    work = tmp_path / "w"
    subprocess.run(["git", "-C", str(clones / "tiny"), "worktree", "add", "-q", "--detach", str(work), rev], check=True)
    rows = [json.loads(x) for x in open(idx / "tiny" / f"chunks_{rev[:12]}.jsonl")]
    vectors = np.load(idx / "tiny" / "vectors.f16.npy")
    funcs = [{"qname": "pkg.clock.Clock.shift", "path": "pkg/clock.py", "lo": 4, "hi": 6, "key": "k1",
              "signature": "(self, hours)", "docstring": ""},
             {"qname": "pkg.clock.advance", "path": "pkg/clock.py", "lo": 9, "hi": 10, "key": "k2",
              "signature": "(clock, hours)", "docstring": ""},
             {"qname": "pkg.net.fetch", "path": "pkg/net.py", "lo": 1, "hi": 3, "key": "k3",
              "signature": "(url)", "docstring": ""}]
    summaries = {"k1": "Adjusts a wall clock reading when summer time begins or ends.",
                 "k2": "Moves a clock along by a number of hours.", "k3": "Retrieves a web page."}
    task = {"id": "t1", "family": "bugfix", "repo": "tiny", "prompt": "the reading is off once summer begins",
            "prompt_pass": 2, "banned_hint_shown": True, "class_word_subset": False,
            "anchors": ["pkg/clock.py::Clock.shift"], "affected": ["pkg/clock.py::Clock.shift"]}
    out = P.evaluate_state([task], str(work), rows, vectors, _vec, _encode_many, funcs, summaries)
    e = out[0]["engines"]
    assert set(e) == set(P.ENGINES)
    assert e["bm25_cards"]["top1"] and e["dense_cards"]["top1"]          # only the card shares the prompt's words
    assert e["bm25_cards"]["rank"] < (e["bm25_src"]["rank"] or 99)      # 4 files: top-5 cannot separate them
    assert e["combined_cards"]["top10"] and out[0]["cards_coverage"] == 1.0
    tab = P.summary_table(out)
    assert tab["all"]["combined_cards"]["top5"] == 1.0 and tab["hint_shown"]["bm25_src"]["n"] == 1


def _row(engines):
    return {"n_anchors": 1, "engines": {e: {"top5": v[0], "top1": v[1], "rr": v[2]} for e, v in engines.items()}}


def test_kill_switch_needs_all_three_and_the_guardrails():
    win = {"combined_cards": (True, True, 1.0), "dense_src": (False, False, 0.1), "combined": (False, False, 0.1),
           "combined_doc": (False, False, 0.1)}
    tie = {k: (True, True, 1.0) for k in win}
    rows = [_row(win)] * 8 + [_row(tie)] * 20
    ks = P.kill_switch(rows)
    assert ks["pass"] and all(v["wins"] == 8 and v["losses"] == 0 for v in ks["comparisons"].values())
    # cards beat dense and combined but not the docstring control: stop
    only_doc = {**win, "combined_doc": (True, True, 1.0)}
    ks2 = P.kill_switch([_row(only_doc)] * 8 + [_row(tie)] * 20)
    assert not ks2["pass"] and not ks2["comparisons"]["combined_doc"]["pass"]
    # more Top-5 hits but a worse MRR (guardrail): fail
    worse_rr = {**win, "combined_cards": (True, False, 0.2), "dense_src": (False, True, 1.0),
                "combined": (False, True, 1.0), "combined_doc": (False, True, 1.0)}
    ks3 = P.kill_switch([_row(worse_rr)] * 8 + [_row(tie)] * 20)
    assert not ks3["pass"] and not ks3["comparisons"]["dense_src"]["guardrails"]["rr"]["ok"]


def test_pilot_set():
    t = P.pilot_tasks()
    assert len(t) == 91 and {x["repo"] for x in t} == set(P.PILOT_REPOS)
    assert sum(len(v) for v in P.pilot_states().values()) == 83


def test_summarize_states_dedupes_by_card_key_and_resumes(tmp_path, monkeypatch):
    """The locked build_index against a fake Ollama: a card is summarized once across states; a rerun does nothing."""
    import http.server
    import re
    import threading
    from tests.test_noanchor_phase_a1 import FILES
    calls = []

    class H(http.server.BaseHTTPRequestHandler):
        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            prompt = body["messages"][-1]["content"]
            names = re.findall(r"Qualified Name: (\S+)", prompt)
            calls.append(len(names))
            ans = {q: "Moves a stored value forward by a chosen amount for its callers." for q in names} \
                if names and "Rewrite" not in prompt else {"summary": "Moves a stored value forward for callers."}
            out = json.dumps({"message": {"content": json.dumps(ans)}}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(out)))
            self.end_headers()
            self.wfile.write(out)

        def log_message(self, *a):
            pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    clones = tmp_path / "clones"
    r = clones / "tiny"
    r.mkdir(parents=True)
    git = lambda *a: subprocess.run(["git", "-C", str(r), *a], check=True, capture_output=True, text=True)  # noqa
    git("init", "-q")
    for f, t in FILES.items():
        (r / f).parent.mkdir(parents=True, exist_ok=True)
        (r / f).write_text(t)
    git("add", ".")
    git("-c", "user.email=x@y", "-c", "user.name=x", "commit", "-qm", "1")
    rev1 = git("rev-parse", "HEAD").stdout.strip()
    (r / "pkg/net.py").write_text("def fetch(url, timeout=5):\n    # download a page\n    return url\n")
    git("-c", "user.email=x@y", "-c", "user.name=x", "commit", "-qam", "2")
    rev2 = git("rev-parse", "HEAD").stdout.strip()
    monkeypatch.setattr(P, "pilot_states", lambda: {"tiny": [rev1, rev2]})
    out = tmp_path / "cards"
    url = f"http://127.0.0.1:{srv.server_address[1]}"
    res = P.summarize_states(str(clones), str(out), [url], 2, log=lambda m: None)
    srv.shutdown()
    states = [json.loads(x) for x in open(out / "state_functions.jsonl")]
    keys1 = {f[4] for f in states[0]["functions"]}
    keys2 = {f[4] for f in states[1]["functions"]}
    summaries = [json.loads(x) for x in open(out / "summaries.jsonl")]
    assert res["states"] == 2 and len(summaries) == len(keys1 | keys2)
    assert states[1]["counts"]["imported"] == len(keys1 & keys2) > 0        # the unchanged cards were not resent
    assert states[1]["counts"]["summarized"] == len(keys2 - keys1) >= 1
    meta = [json.loads(x) for x in open(out / "cards_meta.jsonl")]
    assert {m["key"] for m in meta} == keys1 | keys2
    n = len(calls)
    assert P.summarize_states(str(clones), str(out), [url], 2, log=lambda m: None).get("states", 0) == 0 and len(calls) == n


def test_card_table_then_summarize_cards(tmp_path, monkeypatch):
    """The Kaggle path: the card table on CPU (one key per unique card), then the locked steps over it, resumable."""
    import http.server
    import re
    import threading
    from tests.test_noanchor_phase_a1 import FILES
    calls = []

    class H(http.server.BaseHTTPRequestHandler):
        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            names = re.findall(r"Qualified Name: (\S+)", body["messages"][-1]["content"])
            calls.append(len(names))
            ans = {q: "Moves a stored value forward by a chosen amount for its callers." for q in names}
            out = json.dumps({"message": {"content": json.dumps(ans)}}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(out)))
            self.end_headers()
            self.wfile.write(out)

        def log_message(self, *a):
            pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    clones = tmp_path / "clones"
    r = clones / "tiny"
    r.mkdir(parents=True)
    git = lambda *a: subprocess.run(["git", "-C", str(r), *a], check=True, capture_output=True, text=True)  # noqa
    git("init", "-q")
    for f, t in FILES.items():
        (r / f).parent.mkdir(parents=True, exist_ok=True)
        (r / f).write_text(t)
    git("add", ".")
    git("-c", "user.email=x@y", "-c", "user.name=x", "commit", "-qm", "1")
    rev1 = git("rev-parse", "HEAD").stdout.strip()
    (r / "pkg/net.py").write_text("def fetch(url, timeout=5):\n    # download a page\n    return url\n")
    git("-c", "user.email=x@y", "-c", "user.name=x", "commit", "-qam", "2")
    rev2 = git("rev-parse", "HEAD").stdout.strip()
    monkeypatch.setattr(P, "pilot_states", lambda: {"tiny": [rev1, rev2]})
    table = tmp_path / "table"
    res = P.card_table(str(clones), str(table), procs=1)
    states = [json.loads(x) for x in open(table / "state_functions.jsonl")]
    k1, k2 = ({f[4] for f in s["functions"]} for s in states)
    assert res["unique_card_keys"] == len(k1 | k2) and len(k1 & k2) > 0 and k2 - k1
    url = f"http://127.0.0.1:{srv.server_address[1]}"
    out = tmp_path / "run"
    a = P.summarize_cards(str(table), str(out), [url], 2, log=lambda m: None, max_batches=0)
    assert a["done"] == 0
    b = P.summarize_cards(str(table), str(out), [url], 2, log=lambda m: None)
    rows = [json.loads(x) for x in open(out / "summaries.jsonl")]
    assert b["done"] == len(rows) == res["unique_card_keys"] and not any(x.get("failed") for x in rows)
    n = len(calls)
    assert P.summarize_cards(str(table), str(out), [url], 2, log=lambda m: None)["done"] == len(rows)
    assert len(calls) == n                                           # resumed: no card sent twice
    srv.shutdown()


def test_evaluate_reads_the_card_table_end_to_end(repo, tmp_path, monkeypatch):  # noqa: F811
    """Step 2 of the cell: the committed card table + summaries.jsonl + the dense index -> eval.jsonl, the tables and
    the kill switch, in the one directory the cell uses."""
    from tests.test_noanchor_phase_a1 import _task
    clones, idx, rev = repo
    monkeypatch.setattr(P, "pilot_states", lambda: {"tiny": [rev]})
    d = tmp_path / "cards"
    res = P.card_table(str(clones), str(d), procs=1)
    cards = [json.loads(x) for x in open(d / "cards.jsonl")]
    assert len(cards) == res["unique_card_keys"] > 0
    with open(d / "summaries.jsonl", "w") as fh:
        for i, c in enumerate(cards):
            s = ("Adjusts a wall clock reading when summer time begins or ends." if c["qname"].endswith("Clock.shift")
                 else "Helper.")
            fh.write(json.dumps({"key": c["key"], "summary": s} if i else {"key": c["key"], "summary": "",
                                                                             "failed": True}) + "\n")
    task = _task(1, "the reading is off once summer begins", ["pkg/clock.py::Clock.shift"], parent=rev)
    monkeypatch.setattr(P, "pilot_tasks", lambda: [task])
    out = P.evaluate(str(clones), str(idx), str(d), _vec, _encode_many, log=lambda m: None)
    rows = [json.loads(x) for x in open(d / "eval.jsonl")]
    assert out["tasks"] == len(rows) == 1 and set(rows[0]["engines"]) == set(P.ENGINES)
    assert set(out["kill_switch"]["comparisons"]) == set(P.KILL_SWITCH["comparators"])
    assert (d / "PHASE_A2_PILOT.md").read_text().startswith("# Phase A2 pilot")
    assert json.load(open(d / "phase_a2_pilot.json"))["tasks"] == 1
