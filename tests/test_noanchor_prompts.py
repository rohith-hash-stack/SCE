"""The no-anchor prompt scrubber (docs/r4/phase4/NO_ANCHOR_DESIGN.md §3)."""
from harness.experiments.r4.noanchor.prompts import scrub

GOLD = ["src/fastmcp/server/transforms/__init__.py::Transform", "src/fastmcp/server/server.py::FastMCP.add_transform"]
FILES = ["src/fastmcp/server/transforms/__init__.py", "src/fastmcp/server/server.py"]
DEFS = {"Transform", "add_transform", "FastMCP", "wrap_transform", "TransformImpl_old"}
KW = dict(anchors=GOLD[:1], gold_functions=GOLD, gold_files=FILES, repo_defs=DEFS)


def test_a_behavioural_rename_request_passes():
    text = ("The base class for objects that rewrite the tools, prompts and resources a server exposes should be "
            "called TransformImpl from now on. Update every place in the project that refers to it, tests included.")
    s = scrub(text, allowed=["TransformImpl"], **KW)
    assert s["ok"], s


def test_names_paths_lines_and_backticks_are_rejected():
    assert not scrub("Rename the Transform class used by the server so that it reads better for new users of the "
                     "project and its tests.", allowed=["TransformImpl"], **KW)["ok"]
    bad = scrub("In src/fastmcp/server.py at line 68 the `add_transform` helper of FastMCP misbehaves when called "
                "twice in a row by a provider.", **KW)
    assert not bad["ok"]
    joined = " ".join(bad["violations"])
    for part in ("file path", "line number", "backticks", "add_transform", "FastMCP"):
        assert part in joined, (part, joined)


def test_copied_docstring_is_rejected():
    s = scrub("When the server starts it should apply each registered change to the list of exposed components in "
              "order and report failures clearly.", copy_sources=["Apply each registered change to the list of exposed"
                                                                  " components."], **KW)
    assert not s["ok"] and any("copies" in v for v in s["violations"])


def _inputs(tmp_path):
    import json
    from harness.experiments.r4.noanchor.prompts import INPUTS, REPO_DEFS
    d = tmp_path / "in"
    d.mkdir(exist_ok=True)
    row = {"id": "t1", "family": "rename_hidden", "repo": "r", "allowed": ["Conduit"],
           "messages": [{"role": "system", "content": "s"}, {"role": "user", "content": "u"}],
           "copy_sources": [], "anchors": GOLD[:1], "gold_functions": GOLD, "gold_files": FILES,
           "mechanical_flags": ["signature: x"], "source": "tasks_v4_noanchor"}
    (d / INPUTS).write_text(json.dumps(row) + "\n" + json.dumps({**row, "id": "t2", "mechanical_flags": []}) + "\n")
    (d / REPO_DEFS).write_text(json.dumps({"r": sorted(DEFS)}))
    return d


GOOD = ("The base class for objects that rewrite the tools, prompts and resources a server exposes should be called "
        "Conduit from now on. Update every place in the project that refers to it, tests included.")


def test_generate_retries_once_then_rejects_and_checkpoints(tmp_path):
    import json
    from harness.experiments.r4.noanchor.prompts import generate
    calls = []

    def fake(messages):
        calls.append(len(messages))
        bad = json.dumps({"prompt": "Rename the Transform class to Conduit and update all of its uses in the "
                                    "project and the tests too.", "ambiguous": False})
        if messages[1]["content"] == "u" and len(calls) <= 2:          # task t1: bad, then good after the retry
            return (bad if len(messages) == 2 else json.dumps({"prompt": GOOD, "ambiguous": False})), {}
        return bad, {}                                                  # task t2: bad twice -> rejected
    out = tmp_path / "out"
    r = generate(str(_inputs(tmp_path)), str(out), fake, "fake-model")
    rows = [json.loads(x) for x in (out / "generated.jsonl").read_text().splitlines()]
    assert [x["accepted"] for x in rows] == [True, False]
    assert [len(x["attempts"]) for x in rows] == [2, 2]
    assert r["accepted"] == 1 and r["rejected"] == 1 and r["flagged"] == 2
    assert (out / "review_sample.md").exists() and "REJECTED" in (out / "review_flagged.md").read_text()
    again = generate(str(_inputs(tmp_path)), str(out), fake, "fake-model")    # resume: nothing redone
    assert again["new"] == 0 and len(calls) == 4


def test_dense_build_dedupes_and_resumes(tmp_path):
    import json
    import subprocess
    import numpy as np
    from harness.experiments.r4.noanchor import dense_index as DI
    repo = tmp_path / "clones" / "r"
    repo.mkdir(parents=True)
    git = lambda *a: subprocess.run(["git", "-C", str(repo), *a], check=True, capture_output=True, text=True)  # noqa
    git("init", "-q")
    (repo / "m.py").write_text("def a():\n    return 1\n\n\ndef b():\n    return 2\n")
    git("add", ".")
    git("-c", "user.email=x@y", "-c", "user.name=x", "commit", "-qm", "1")
    r1 = git("rev-parse", "HEAD").stdout.strip()
    (repo / "m.py").write_text("def a():\n    return 1\n\n\ndef b():\n    return 3\n")
    git("-c", "user.email=x@y", "-c", "user.name=x", "commit", "-qam", "2")
    r2 = git("rev-parse", "HEAD").stdout.strip()
    plan = tmp_path / "plan.json"
    plan.write_text(json.dumps({"states": {"r": [r1, r2]}, "n_states": 2, "task_files": []}))

    class Fake:
        providers = ["fake"]
        n = 0

        def encode(self, texts):
            Fake.n += len(texts)
            v = np.array([[len(t), 1.0] + [0.0] * (DI.DIM - 2) for t in texts], dtype=np.float32)
            return v / np.linalg.norm(v, axis=1, keepdims=True)
    out = tmp_path / "idx"
    m = DI.build(str(plan), str(tmp_path / "clones"), str(out), Fake(), {"repo": "fake"})
    assert m["complete"] and Fake.n == 3                    # a() is shared by both revisions: embedded once
    V = np.load(out / "r" / "vectors.f16.npy")
    assert V.shape == (3, DI.DIM)
    rows1 = [json.loads(x) for x in (out / "r" / f"chunks_{r1[:12]}.jsonl").read_text().splitlines()]
    rows2 = [json.loads(x) for x in (out / "r" / f"chunks_{r2[:12]}.jsonl").read_text().splitlines()]
    assert {x["name"] for x in rows1} == {"a", "b"} and rows1[0]["row"] == rows2[0]["row"]
    DI.build(str(plan), str(tmp_path / "clones"), str(out), Fake(), {"repo": "fake"})
    assert Fake.n == 3                                       # resumed: nothing embedded again


def test_neutral_names_share_nothing_with_the_target():
    from harness.experiments.r4.noanchor.rederive import neutral, MODULE_NAMES, CLASS_NAMES
    never = lambda n: False                                            # noqa: E731
    assert neutral(["Transform", "src", "fastmcp", "server", "transforms", "__init__"], CLASS_NAMES, never) == "Conduit"
    assert neutral(["local_time", "src", "pendulum", "_helpers"], MODULE_NAMES, never) == "shared_ops"  # "loca"
    assert neutral(["Beacon"], CLASS_NAMES, lambda n: n == "Conduit") == "Keystone"                    # taken


def test_v4_noanchor_file_keeps_tasks_v4_and_hides_the_targets():
    import json
    import os
    from harness.experiments.r4.noanchor.prompts import ROOT, mechanical_flags, requested_names, _leaf_names
    v4 = {t["id"]: t for t in json.load(open(os.path.join(ROOT, "harness/experiments/r4/breadth/tasks_v4.json")))["tasks"]}
    na = json.load(open(os.path.join(ROOT, "harness/experiments/r4/noanchor/tasks_v4_noanchor.json")))["tasks"]
    assert len(na) == 30 and sum(t["id"].endswith("-na") for t in na) == 14
    for t in na:
        if not t["id"].endswith("-na"):
            assert t == v4[t["id"]]                                     # the 16 others are unchanged
            continue
        o = v4[t["id"][:-3]]
        assert (t["anchor"], t["parent"], t["visible_tests"]) == (o["anchor"], o["parent"], o["visible_tests"])
        leaf = _leaf_names(t["anchor"])[0].lower()
        assert all(leaf not in n.lower() for n in requested_names(t)), t["id"]


# ---------------------------------------------------------------------------------------------- Pass 2
PG = ["pendulum/datetime.py::DateTime.add", "src/http.py::Request.close", "src/x.py::GenerateJsonSchema.field_title"]
PF = ["pendulum/datetime.py", "src/http.py", "src/x.py"]


def _p2(text, gold):
    from harness.experiments.r4.noanchor.prompts import scrub
    return scrub(text, anchors=[gold], gold_functions=[gold], gold_files=[], repo_defs={"DateTime", "GenerateJsonSchema"},
                 class_rule="verbatim")


def test_relaxed_rule_allows_domain_words_but_bans_class_names_as_written():
    ok = ("When a period is shifted across a daylight saving time change the resulting date and time are an hour off. "
          "I expect the local clock time to be kept.")
    assert _p2(ok, PG[0])["ok"]                                     # "date" and "time": domain words, allowed now
    from harness.experiments.r4.noanchor.prompts import scrub
    strict = scrub(ok, anchors=[PG[0]], gold_functions=[PG[0]], gold_files=[], repo_defs=set())
    assert not strict["ok"]                                         # Pass 1's rule rejected it
    bad = _p2("Calling the shift on a DateTime across a daylight saving time change gives a result an hour off from "
              "what I expect to see.", PG[0])
    assert not bad["ok"] and any("DateTime" in v for v in bad["violations"])
    start = _p2("Request bodies are dropped when the connection ends early; I expect the remaining bytes to be kept "
                "and the stream to report the error.", PG[1])
    assert start["ok"], start                                       # an English word at a sentence start
    mid = _p2("When the connection ends early the Request keeps its socket open and leaks it, so later calls hang "
              "until a timeout.", PG[1])
    assert not mid["ok"]                                            # the identifier in mid-sentence
    leaf = _p2("When the connection ends early I expect the stream to close cleanly instead of hanging until the "
               "timeout fires for every call.", PG[1])
    assert not leaf["ok"] and any("`close`" in v for v in leaf["violations"])   # the method's own name: still banned
    assert _p2("Generated JSON schemas lose the title of a field when the model sets one explicitly; I expect the "
               "title to be kept in the output.", PG[2])["violations"] == ["names the target `field_title` "
                                                                            "(every word of it)"]


def test_pass2_keeps_the_104_accepted_pass1_rows(tmp_path):
    import json
    import os
    from harness.experiments.r4.noanchor.prompts import ROOT, generate_pass2, scrub_row, REPO_DEFS
    base = os.path.join(ROOT, "reports/task_general/phase4/noanchor")
    p1_path = os.path.join(base, "kaggle_run/generated.jsonl")
    p1 = [json.loads(x) for x in open(p1_path)]
    acc = [r for r in p1 if r["accepted"]]
    assert len(p1) == 157 and len(acc) == 104
    defs = json.load(open(os.path.join(base, "inputs", REPO_DEFS)))
    rows = {r["id"]: r for r in map(json.loads, open(os.path.join(base, "inputs/writer_inputs.jsonl")))}
    for r in acc:                                     # the relaxed rule is weaker: every accepted prompt still passes
        assert scrub_row(r["prompt"], rows[r["id"]], defs[r["repo"]], class_rule="verbatim")["ok"], r["id"]
    calls = []

    def fake(messages):
        calls.append(len(messages))
        return json.dumps({"prompt": "", "ambiguous": False}), {}   # always fails: exercises every retry
    over = acc[0]["id"]
    res = generate_pass2(os.path.join(base, "inputs"), p1_path, str(tmp_path), fake, "fake", override_ids=[over])
    merged = [json.loads(x) for x in open(tmp_path / "generated.jsonl")]
    assert [r["id"] for r in merged] == [r["id"] for r in p1]
    for old, new in zip(p1, merged):
        if old["accepted"] and old["id"] != over:
            assert new == {**old, "prompt_pass": 1}               # untouched, only labelled
        else:
            assert new["prompt_pass"] == 2 and new["pass1"]["prompt"] == old["prompt"]
            assert new["retry_count"] == 2 and new["banned_hint_shown"] and len(new["attempts"]) == 3
            assert not new["attempts"][0]["hint_shown"] and new["attempts"][1]["hint_shown"]
    assert res["pass2_targets"] == 54 and len(calls) == 54 * 3
    assert (tmp_path / "review_pass2.md").exists()
    again = generate_pass2(os.path.join(base, "inputs"), p1_path, str(tmp_path), fake, "fake", override_ids=[over])
    assert len(calls) == 54 * 3 and again["pass2_done"] == 54     # resumed: nothing redone
