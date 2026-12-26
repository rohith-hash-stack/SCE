"""Phase A1's scorer (harness/experiments/r4/noanchor/phase_a1.py) on a tiny repository with a fake index."""
import json
import os
import subprocess
import zlib

import numpy as np
import pytest

from harness.experiments.r4.noanchor import dense_index as DI
from harness.experiments.r4.noanchor import phase_a1 as A

FILES = {
    "pkg/__init__.py": "",
    "pkg/clock.py": (
        "class Clock:\n"
        "    \"\"\"A wall clock.\"\"\"\n\n"
        "    def shift(self, hours):\n"
        "        # move the time forward across daylight saving changes\n"
        "        return self.when + hours * 3600\n\n\n"
        "def advance(clock, hours):\n"
        "    return clock.shift(hours)\n"),
    "pkg/report.py": (
        "from pkg.clock import advance\n\n\n"
        "def summary(clock):\n"
        "    return advance(clock, 1)\n"),
    "pkg/net.py": ("def fetch(url):\n    # download a page over the network\n    return url\n"),
    "README.md": "A tiny project about clocks and pages.\n",
}


def _vec(text):
    v = np.zeros(DI.DIM, dtype=np.float32)
    for w in A._words(text):
        v[zlib.crc32(w.encode()) % DI.DIM] += 1.0
    n = np.linalg.norm(v)
    return v / n if n else v


class Fake:
    providers = ["fake"]

    def encode(self, texts):
        return np.stack([_vec(t) for t in texts])


@pytest.fixture()
def repo(tmp_path):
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
    rev = git("rev-parse", "HEAD").stdout.strip()
    plan = tmp_path / "plan.json"
    plan.write_text(json.dumps({"states": {"tiny": [rev]}, "n_states": 1, "task_files": []}))
    idx = tmp_path / "idx"
    DI.build(str(plan), str(clones), str(idx), Fake(), {"repo": "fake"})
    return clones, idx, rev


def _task(i, prompt, anchors, affected=None, **kw):
    return {"id": f"t{i}", "family": "bugfix", "repo": "tiny", "prompt": prompt, "prompt_pass": 1,
            "banned_hint_shown": False, "class_word_subset": False, "hint_label": "no_hint", "anchors": anchors,
            "affected": affected or anchors, **kw}


def test_engines_find_the_anchor_and_expansions_reach_the_callers(repo, tmp_path):
    clones, idx, rev = repo
    work = tmp_path / "work"
    subprocess.run(["git", "-C", str(clones / "tiny"), "worktree", "add", "-q", "--detach", str(work), rev], check=True)
    rows = [json.loads(x) for x in open(idx / "tiny" / f"chunks_{rev[:12]}.jsonl")]
    vectors = np.load(idx / "tiny" / "vectors.f16.npy")
    tasks = [_task(1, "Moving the time forward by some hours is off by one hour around daylight saving changes.",
                   ["pkg/clock.py::Clock.shift"],
                   ["pkg/clock.py::Clock.shift", "pkg/clock.py::advance", "pkg/report.py::summary"]),
             _task(2, "Downloading a page over the network returns the address instead of the page.",
                   ["pkg/net.py::fetch"])]
    from harness.experiments.r3.tools import ToolLayer
    from harness.experiments.r3.working_index import WorkingIndex
    wi = WorkingIndex(str(work), str(tmp_path / "shadow"), incremental=True, lazy_tags=True)
    layer = ToolLayer(wi, None, lazy_install=True)
    layer.menu = layer.route_symbols = True
    recs = A.score_state(tasks, str(work), rows, vectors, lambda q: _vec(q), layer)
    r1, r2 = recs
    for e in ("grep", "bm25", "dense", "hybrid", "prism_t"):
        assert e in r1["engines"], e
    assert r1["engines"]["bm25"]["per_file"]["top1"] and r2["engines"]["bm25"]["per_file"]["top1"]
    assert r1["engines"]["dense"]["per_file"]["top5"] and r1["engines"]["hybrid"]["per_file"]["top5"]
    assert r1["engines"]["bm25"]["per_file"]["recall_4k"] == 1.0
    ex = r1["engines"]["bm25"]["expansion"]
    assert ex["seed_is_anchor"]
    assert ex["plain"]["recall"] >= 2 / 3                    # shift -> advance (by name); summary via advance
    assert ex["prism"]["recall"] == 1 / 3 and "error" not in ex["prism"]   # clock.shift: untyped receiver
    assert ex["prism_possible"]["recall"] == 1.0                          # possible -> advance -> summary
    assert r1["n_anchors"] == 1 and r1["engines"]["prism_t"]["per_file"]["rank"] is not None
    # a class header chunk does not count for one of its methods; the method chunk does
    span = A.gold_spans(str(work), ["pkg/clock.py::Clock.shift"])["pkg/clock.py::Clock.shift"]
    assert not A.finds(("pkg/clock.py", 1, 2), span) and A.finds(("pkg/clock.py", 4, 6), span)


def test_run_report_and_resume(repo, tmp_path, monkeypatch):
    clones, idx, rev = repo
    tasks = [{**_task(1, "Moving the time forward by some hours is off by one hour.", ["pkg/clock.py::Clock.shift"]),
              "parent": rev},
             {**_task(2, "Downloading a page returns the address.", ["pkg/net.py::fetch"], prompt_pass=2,
                      banned_hint_shown=True, class_word_subset=True), "parent": rev},
             {**_task(3, "A function the fix added.", ["pkg/new.py::added"]), "parent": rev}]
    monkeypatch.setattr(A, "load", lambda frozen=A.FROZEN: tasks)
    out = tmp_path / "out"
    r = A.run(str(clones), str(idx), str(out), lambda q: _vec(q), prism=False)
    assert r == {"new": 3, "done": 3, "total": 3}
    row = json.loads((out / "results.jsonl").read_text().splitlines()[0])
    assert row["state"]["text_check"]["matching"] == row["state"]["text_check"]["sampled"] > 0
    assert A.run(str(clones), str(idx), str(out), lambda q: _vec(q), prism=False)["new"] == 0
    rep = A.report(str(out))
    assert rep["tasks_scored"] == 2 and rep["not_scored"] == ["t3"]           # no anchor at the revision
    assert set(rep["splits"]) >= {"prompt_pass=2", "hint_shown", "class_word_subset"}
    assert rep["splits"]["class_word_subset"]["bm25"]["n"] == 1
    assert "dense vs bm25" in rep["paired"] and (out / "PHASE_A1.md").exists()


def test_rrf_and_per_file():
    assert A.rrf([5, 6], [6, 7])[0] == 6
    assert A.per_file([("a", 1, 2), ("a", 5, 9), ("b", 1, 1)]) == [("a", 1, 2), ("b", 1, 1)]


def test_frozen_prompt_set():
    doc = json.load(open(A.FROZEN))
    assert doc["n"] == len(doc["prompts"]) == 152 and len(doc["excluded"]) == 5
    assert {e["id"] for e in doc["excluded"]} == {"bd-signature-05", "bd-signature-06", "p3-hidden-09-na",
                                                    "bf-pydantic-ai-fc9eb310", "bf-litestar-6aa278b5"}
    assert sum(p["prompt_pass"] == 2 for p in doc["prompts"]) == 48
    assert sum(p["banned_hint_shown"] for p in doc["prompts"]) == 38
    assert sum(p["class_word_subset"] for p in doc["prompts"]) == 12
    t = A.load()
    assert len(t) == 152 and all(x["parent"] for x in t)
    # two bug-fixes change module-level code only (no gold function): reported as not scored, never dropped
    assert sorted(x["id"] for x in t if not x["anchors"]) == ["bf-arrow-016fb9eb", "bf-sqlglot-43a4a49b"]
