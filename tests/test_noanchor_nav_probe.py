"""Navigation ablation probe (harness/experiments/r4/noanchor/nav_probe.py): the reply parser behind the <= 5%
parse-failure guardrail, the scoring and the pre-registered decision, and the committed prompts' shape and parity."""
import collections
import gzip
import json
import os
import re

import pytest

from harness.experiments.r4.noanchor import nav_probe as N

D = os.path.join(N.A.ROOT, "reports/task_general/phase4/noanchor/nav_probe")


# ------------------------------------------------------------------------------------------------ parser
@pytest.mark.parametrize("reply,want", [
    ('{"candidates": ["a/b.py::C.f", "a/b.py::g"]}', ["a/b.py::C.f", "a/b.py::g"]),
    ('```json\n{"candidates": ["a/b.py::f"]}\n```', ["a/b.py::f"]),
    ('Here you go:\n{"candidates": ["a/b.py::f"]}\nHope this helps {not json}', ["a/b.py::f"]),
    ('{"candidates": ["a/b.py::f(x, y) -> int -- does {stuff}"]}', ["a/b.py::f"]),     # braces inside a string
    ('["a/b.py::f", "a/b.py::g"]', ["a/b.py::f", "a/b.py::g"]),
    ('{"candidates": ["12: C.f(self)"]}', ["C.f"]),
    ('{"candidates": ["a/b.py::class RouteTableDef"]}', ["a/b.py::RouteTableDef"]),
    ('{"candidates": ["`a/b.py::f`"]}', ["a/b.py::f"]),
    ('{"candidates": ["a/b.py:f"]}', ["a/b.py::f"]),
    ('{"candidates": ["a.py::f", "a.py::g", "a.py::h", "a.py::i"]}', ["a.py::f", "a.py::g", "a.py::h"]),
    ('{"functions": ["a.py::f"]}', ["a.py::f"]),
    ('{"candidates": "a.py::f"}', None),
    ('{"candidates": []}', None),
    ('{"candidates": [1, 2]}', None),
    ("", None),
    (None, None),
    ("I think it is the parser.", None),
    ('{"candidates": ["a.py::f"', None),                                                  # cut off
])
def test_parse_reply(reply, want):
    assert N.parse_reply(reply) == want


def test_hits_path_and_bare_names():
    shown = ["a.py::C.f", "b.py::C.f", "a.py::g"]
    assert N.hits(["a.py::C.f"], ["a.py::C.f"], shown) == [True]
    assert N.hits(["g"], ["a.py::g"], shown) == [True]                 # unique among the shown functions
    assert N.hits(["C.f"], ["a.py::C.f"], shown) == [False]            # ambiguous: two files
    assert N.hits(None, ["a.py::g"], shown) == []


# ------------------------------------------------------------------------------------------------ scoring
def _fake(n=40, c_wins=12, parse_fail_c=0):
    prompts, results, per = [], [], {}
    for i in range(n):
        t = f"t{i:02d}"
        per[t] = {"gold_has_docstring": i % 2 == 0, "gold_file_in_top5": True, "gold_file_ge20": i % 3 == 0,
                  "trimmed": i == 0, "gold_dropped_by_trim": False, "n_shown": 10, "n_neighbours": 3}
        for v in N.VARIANTS:
            for o in N.ORDERS:
                pid = f"{t}__{v}__{o}"
                prompts.append({"id": pid, "task": t, "variant": v, "order": o, "gold": ["a.py::f"],
                                "shown": ["a.py::f", "a.py::g"]})
                right = (i < 10) or (v == "c_cards" and i < 10 + c_wins)
                reply = '{"candidates": ["a.py::%s"]}' % ("f" if right else "g")
                if v == "c_cards" and o == "dense" and i >= n - parse_fail_c:
                    reply = "sorry"
                results.append({"id": pid, "reply": reply})
    man = {"per_task": per, "trim": {"tasks_trimmed": ["t00"], "tasks_gold_dropped": [], "functions_dropped": {}},
           "docstring_audit": {"gold_functions": n, "gold_present": n, "gold_with_docstring": n // 2,
                               "gold_docstring_mangled_in_card": 1, "tasks_with_a_mangled_gold": ["t02"]}}
    return prompts, results, man


def test_go_when_cards_clear_every_bar():
    r = N.score(*_fake(c_wins=12))
    assert r["go"] and all(r["checks"].values())
    assert r["paired"]["all"]["c_cards vs b_docstring"]["wins"] == 12
    assert set(r["tables"]) >= {"all", "gold_has_docstring", "gold_no_docstring", "not_trimmed"}
    assert r["tables"]["gold_has_docstring"]["a_bare"]["n"] == 20
    assert "GO" in N.markdown(r)


def test_no_go_on_a_small_gain_and_on_parse_failures():
    r = N.score(*_fake(c_wins=3))
    assert not r["go"] and not r["checks"]["c_beats_b_sign"]
    assert r["decision"].endswith("a_bare")                            # (b) does not beat (a): the bare outline
    r = N.score(*_fake(c_wins=12, parse_fail_c=8))                     # 8 of 80 (c) calls unparsable = 10%
    assert r["parse_failure"]["c_cards"] == 0.1 and not r["checks"]["parse_failures_at_most_5pct"] and not r["go"]


def test_missing_results_count_as_failures():
    p, res, man = _fake()
    r = N.score(p, res[:-6], man)
    assert r["calls_answered"] == len(res) - 6 and r["parse_failure"]["c_cards"] > 0


# ------------------------------------------------------------------------------------------------ committed prompts
@pytest.fixture(scope="module")
def committed():
    rows = [json.loads(x) for x in gzip.open(os.path.join(D, "prompts.jsonl.gz"), "rt")]
    man = json.load(open(os.path.join(D, "manifest.json")))
    return rows, man


def test_committed_prompts_shape(committed):
    rows, man = committed
    assert len(rows) == 546 == len({r["id"] for r in rows}) and man["calls"] == 546 and man["tasks"] == 91
    per = collections.Counter(r["task"] for r in rows)
    assert len(per) == 91 and set(per.values()) == {6}
    assert {r["system"] for r in rows} == {N.SYSTEM}
    assert all(r["gold"] for r in rows)                               # the anchors present at the revision
    assert all(bool(set(r["gold"]) & set(r["shown"])) == man["per_task"][r["task"]]["gold_shown"] for r in rows)
    assert sum(v["gold_shown"] for v in man["per_task"].values()) == 78
    assert max(r["est_tokens"] for r in rows) < 24000                  # fits the probe's 32K context with room


def test_variants_differ_only_in_the_notes(committed):
    rows, _ = committed
    by = {(r["task"], r["variant"], r["order"]): r["user"] for r in rows}
    strip = lambda u: re.sub(r" -- [^\n]*", "", u)  # noqa: E731
    for (t, v, o), u in by.items():
        assert strip(u) == strip(by[(t, "a_bare", o)])
    for t in {k[0] for k in by}:                                       # the two orders hold the same lines
        for v in N.VARIANTS:
            assert sorted(by[(t, v, "dense")].splitlines()) == sorted(by[(t, v, "reversed")].splitlines())


def test_no_overload_suffix_or_mangled_docstring_in_b(committed):
    rows, _ = committed
    assert not any(re.search(r"#\d+\(", r["user"]) for r in rows)
    b = "\n".join(r["user"] for r in rows if r["variant"] == "b_docstring")
    assert " -- eturn" not in b and " -- eturns" not in b
