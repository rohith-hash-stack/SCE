"""PRISM-only graph test picker (`test_picker.py`, UGateway `graph_test_picker`; Track B). On a real PRISM index of a
small repository (WorkingIndex, as the harness builds it)."""
from __future__ import annotations

import os
import subprocess

import pytest

from harness.experiments.r4.noanchor import test_picker as TP
from harness.experiments.r4.noanchor.ugateway import UGateway
from prism.scanner.entrypoint_gate import is_test_file

CHAIN = "".join(f"def c{i}(x):\n    return {'helper' if i == 1 else f'c{i - 1}'}(x)\n\n\n" for i in range(1, 8))
FILES = {
    "pkg/__init__.py": "from .core import helper\n",
    "pkg/core.py": "def helper(x):\n    return x\n\n\n" + CHAIN,
    "pkg/other.py": "def unrelated():\n    return 1\n",
    "tests/test_direct.py": "from pkg.core import helper\n\n\ndef test_h():\n    assert helper(1) == 1\n",
    "tests/test_alias.py": "import pkg\n\n\ndef test_a():\n    assert pkg.helper(2) == 2\n",
    "tests/test_import_only.py": "from pkg.core import helper\n\nH = helper\n",
    "tests/test_hop3.py": "from pkg.core import c2\n\n\ndef test_c2():\n    assert c2(1) == 1\n",
    "tests/test_hop6.py": "from pkg.core import c5\n\n\ndef test_c5():\n    assert c5(1) == 1\n",
    "tests/test_hop8.py": "from pkg.core import c7\n\n\ndef test_c7():\n    assert c7(1) == 1\n",
    "tests/test_other.py": "from pkg.other import unrelated\n\n\ndef test_u():\n    assert unrelated() == 1\n",
    "tests/test_scratch_mine.py": "from pkg.core import helper\n\n\ndef test_s():\n    assert helper(3) == 3\n",
    "tests/test_graded_new.py": "from pkg.core import helper\n\n\ndef test_g():\n    assert helper(4) == 4\n",
}
GRADING_ONLY = {"tests/test_graded_new.py"}            # stands for a file only the grading patch adds


@pytest.fixture(scope="module")
def idx(tmp_path_factory):
    from harness.experiments.r3.working_index import WorkingIndex
    root = tmp_path_factory.mktemp("picker")
    work = str(root / "work")
    for p, text in FILES.items():
        os.makedirs(os.path.dirname(os.path.join(work, p)), exist_ok=True)
        open(os.path.join(work, p), "w").write(text)
    subprocess.run(["git", "init", "-q"], cwd=work, check=True)
    subprocess.run(["git", "add", "-A"], cwd=work, check=True)
    subprocess.run(["git", "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "x"], cwd=work, check=True)
    wi = WorkingIndex(work, str(root / "shadow"))
    yield wi, work
    wi.close()


def _start_text(rel):
    return None if rel in GRADING_ONLY else FILES.get(rel)


def _rank(wi, work, seeds, **kw):
    return TP.rank_tests(wi.builder, wi.shadow, seeds, is_test=lambda r: is_test_file(r, work), start_text=_start_text,
                         **kw)


def _files(res):
    return [e["file"] for e in res["selected"]]


def test_direct_callers_first_then_importers_then_transitive(idx):
    wi, work = idx
    res = _rank(wi, work, ["pkg.core.helper"], k=20)
    got = {e["file"]: (e["tier"], e["hop"]) for e in res["selected"]}
    assert got["tests/test_direct.py"][0] == 0 and got["tests/test_alias.py"][0] == 0   # direct, incl. the alias
    assert got["tests/test_import_only.py"] == (1, 1)                                   # imports / value use only
    assert got["tests/test_hop3.py"] == (2, 3)                                          # helper <- c1 <- c2 <- test
    assert got["tests/test_hop6.py"] == (2, 6)
    assert "tests/test_hop8.py" not in got                                              # past 6 hops
    assert "tests/test_other.py" not in got
    tiers = [(e["tier"], e["hop"]) for e in res["selected"]]
    assert tiers == sorted(tiers)


def test_reexport_alias_call_is_a_direct_caller(idx):
    wi, work = idx
    e = next(e for e in _rank(wi, work, ["pkg.core.helper"], k=20)["selected"] if e["file"] == "tests/test_alias.py")
    assert (e["tier"], e["hop"]) == (0, 1)                                              # `import pkg; pkg.helper()`


def test_cap_k_counts_the_rest(idx):
    wi, work = idx
    res = _rank(wi, work, ["pkg.core.helper"], k=2)
    assert len(res["selected"]) == 2 and res["beyond"] == res["candidates"] - 2 >= 3
    assert all(e["tier"] == 0 for e in res["selected"])


def test_grading_only_and_scratch_files_are_never_selected(idx):
    wi, work = idx
    got = set(_files(_rank(wi, work, ["pkg.core.helper"], k=50)))
    assert "tests/test_graded_new.py" not in got and "tests/test_scratch_mine.py" not in got


def test_unvetted_marking_and_baseline(idx):
    wi, work = idx
    res = _rank(wi, work, ["pkg.core.helper"], k=20, visible=["tests/test_direct.py"],
                baseline=lambda r: r == "tests/test_alias.py")
    v = {e["file"]: e["unvetted"] for e in res["selected"]}
    assert v["tests/test_direct.py"] is False and v["tests/test_alias.py"] is False
    assert v["tests/test_import_only.py"] is True


def test_auto_runs_only_vetted_files_and_reports_no_test_names(idx):
    wi, work = idx
    res = _rank(wi, work, ["pkg.core.helper"], k=3, visible=["tests/test_direct.py"])
    calls = []

    def run_file(rel):
        calls.append(rel)
        return {"parsed": True, "passed": 0, "failed": 1, "tail": "E   assert 2 == 1"}
    note, ran = TP.auto_note(res, run_file)
    assert calls == ran == ["tests/test_direct.py"]
    assert "tests/test_direct.py: 0 passed, 1 failed" in note and "assert 2 == 1" in note


def _picker(wi, work, mode_run=None):
    return {"graph": lambda: wi.builder, "index_root": wi.shadow, "is_test": lambda r: is_test_file(r, work),
            "start_text": _start_text, "visible": ["tests/test_direct.py"], "run_file": mode_run, "k": 3}


def _edit(gw, work, old, new, turn=1):
    args = {"path": "pkg/core.py", "old": old, "new": new}
    gw.before(turn, "edit_file", args)
    p = os.path.join(work, "pkg/core.py")
    text = open(p).read()
    open(p, "w").write(text.replace(old, new, 1))
    out = gw.after(turn, "edit_file", args, "edited pkg/core.py at line 2", False)
    open(p, "w").write(text)                                                           # restore for the next test
    return out


def _no_refs(s):
    raise KeyError(s)


def test_default_off_is_unchanged(idx):
    wi, work = idx
    gw = UGateway(work, _no_refs)
    assert gw.graph_test_picker is None
    assert "test files that exercise" not in _edit(gw, work, "    return x\n", "    return x + 0\n")
    with pytest.raises(ValueError):
        UGateway(work, _no_refs, graph_test_picker="suggest")                          # needs its picker config


def test_suggest_mode_after_an_edit(idx):
    wi, work = idx
    gw = UGateway(work, _no_refs, graph_test_picker="suggest", picker=_picker(wi, work))
    out = _edit(gw, work, "    return x\n", "    return x + 0\n")
    assert "test files that exercise what you changed" in out
    assert "`tests/test_direct.py` (calls `helper`)" in out
    assert "more not shown" in out
    assert gw.picker_log[-1]["seeds"] == ["pkg.core.helper"]
    assert "test files that exercise" not in _edit(gw, work, "    return x\n", "    return x + 0\n", turn=2)  # same set


def test_auto_mode_runs_vetted_top_k(idx):
    wi, work = idx
    ran = []
    gw = UGateway(work, _no_refs, graph_test_picker="auto",
                  picker=_picker(wi, work, lambda r: ran.append(r) or {"parsed": True, "passed": 1, "failed": 0}))
    out = _edit(gw, work, "    return x\n", "    return x + 0\n")
    assert ran == ["tests/test_direct.py"] and "tests/test_direct.py: 1 passed, 0 failed" in out
