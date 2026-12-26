"""§16.23: the index-only Kaggle cell (`kaggle/noanchor_v2_index_only_cell.py`): its pins match the repository and the
sweep cell, its checks accept the prep job's own manifest and refuse a wrong one, and it writes nothing under
/kaggle/working but the index. No GPU, no network."""
import ast
import json
import os

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CELL = os.path.join(ROOT, "kaggle/noanchor_v2_index_only_cell.py")
SWEEP = os.path.join(ROOT, "kaggle/noanchor_v2_sweep_cell.py")
PREP = os.path.join(ROOT, "reports/task_general/phase4/noanchor/v2/kaggle_prep")
V1_MAN = os.path.join(ROOT, "reports/task_general/phase4/noanchor/kaggle_run/dense/manifest.json")


@pytest.fixture(scope="module")
def cell():
    """The cell's definitions (it stops right after them under NOANCHOR_CELL_DEFS_ONLY)."""
    g = {"__name__": "__main__"}
    os.environ["NOANCHOR_CELL_DEFS_ONLY"] = "1"
    try:
        exec(compile(open(CELL).read(), CELL, "exec"), g)
    except SystemExit as exc:
        assert exc.code == 0
    finally:
        del os.environ["NOANCHOR_CELL_DEFS_ONLY"]
    return g


def _sweep(name):
    tree = ast.parse(open(SWEEP).read())
    return next(ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign)
                and getattr(n.targets[0], "id", None) == name)


def test_pins_match_the_repository_and_the_sweep_cell(cell):
    man = json.load(open(os.path.join(PREP, "dense/manifest.json")))
    v1 = json.load(open(V1_MAN))
    assert cell["sha256"](os.path.join(ROOT, cell["PLAN"])) == cell["PLAN_SHA"]
    plan = json.load(open(os.path.join(ROOT, cell["PLAN"])))
    assert plan == man["plan"] and cell["plan_sha"](plan["states"]) == cell["V2_PLAN_SHA"] == _sweep("V2_PLAN_SHA")
    st = man["stats"]
    assert cell["EXPECT"] == {"states": st["states"], "chunks": st["chunks"], "embedded": st["embedded"],
                              "per_repo": {r: v["vectors"] for r, v in st["per_repo"].items()}}
    assert (cell["EXPECT"]["states"], cell["EXPECT"]["embedded"]) == _sweep("V2_INDEX") == (11, 75850)
    assert all(v1["model"]["sha256"][f] == h == man["model"]["sha256"][f] for f, h in cell["ENCODER_SHA"].items())
    assert cell["MODEL_REV"] == _sweep("MODEL_REV") == v1["model"]["revision"]
    assert (cell["CODE_COMMIT"], cell["CODE_TREES"]) == (_sweep("CODE_COMMIT"), _sweep("CODE_TREES"))
    assert sorted(cell["REPO_URLS"]) == sorted(plan["states"])
    assert cell["REPO_URLS"].items() <= _sweep("REPO_URLS").items()


def _disk(tmp_path, cell, vectors=None, states=None):
    out = tmp_path / "working" / "noanchor_index_v2"
    per = vectors or cell["EXPECT"]["per_repo"]
    plan = json.load(open(os.path.join(ROOT, cell["PLAN"])))["states"]
    for repo, n in per.items():
        (out / repo).mkdir(parents=True)
        (out / repo / "texts.jsonl").write_text("{}\n" * n)
        for rev in (states or plan)[repo]:
            (out / repo / f"chunks_{rev[:12]}.jsonl").write_text("")
    return str(out)


def test_verify_accepts_the_prep_jobs_index_and_refuses_a_wrong_one(tmp_path, cell):
    man = json.load(open(os.path.join(PREP, "dense/manifest.json")))
    v1 = json.load(open(V1_MAN))
    fid = json.load(open(os.path.join(PREP, "dense/fp16_index_vs_fp32.json")))
    out = _disk(tmp_path, cell)
    assert cell["verify"](man, out, v1, fid) == [] and cell["stray"](out) == []
    bad = json.loads(json.dumps(man))
    bad["stats"]["per_repo"]["sqlglot"]["vectors"] -= 1
    bad["complete"] = False
    bad["model"]["sha256"]["onnx/model_fp16.onnx"] = "0" * 64
    p = cell["verify"](bad, out, v1, {"n": 256, "cosine_min": 0.98})
    assert any("not complete" in x for x in p) and any("per repository" in x for x in p)
    assert any("model_fp16" in x for x in p) and any("fp16 index vs fp32" in x for x in p)
    (tmp_path / "working" / "SCE").mkdir()
    assert cell["stray"](out) == ["SCE"]


def test_verify_counts_what_is_on_disk_as_the_sweep_cell_does(tmp_path, cell):
    man = json.load(open(os.path.join(PREP, "dense/manifest.json")))
    fid = {"n": 256, "cosine_min": 0.99996}
    short = dict(cell["EXPECT"]["per_repo"], marshmallow=1587)
    out = _disk(tmp_path, cell, vectors=short)
    assert any(x.startswith("on disk: 11 states, 75849 vectors") for x in cell["verify"](man, out, json.load(open(V1_MAN)),
                                                                                           fid))


def test_only_the_index_is_written_under_kaggle_working():
    src = open(CELL).read()
    assert src.count('f"{WORK}/') == 1 and 'INDEX_OUT = f"{WORK}/noanchor_index_v2"' in src
    assert 'BIG = "/tmp/nbidx"' in src and 'SCE_DIR = f"{BIG}/SCE"' in src and 'CLONES = f"{BIG}/repos"' in src
    code = "\n".join(ln.split("#")[0] for ln in src.splitlines())
    assert '"push"' not in code and "git push" not in code                 # reads GitHub, never writes to it
    assert 'subprocess.run(["ls", "-lh", INDEX_OUT])' in src
    assert src.index("verify(manifest") < src.index("=== INDEX OK")


def test_cell_without_definitions_only_needs_no_token_to_start(tmp_path):
    """It compiles and its first network step is the read-only clone (no token required for a public repository)."""
    src = open(CELL).read()
    compile(src, CELL, "exec")
    head = src[:src.index("# ---------- Packages and the encoder")]
    assert "x-access-token" in head and "else REPO_URL" in head and "UserSecretsClient" in head
