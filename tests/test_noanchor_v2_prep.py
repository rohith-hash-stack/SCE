"""§16.19: the v2 prep job's picker, freeze, gate, leak check, index plan and Move Option (a) dry check. No GPU, no
network."""
import json
import os
import subprocess

import pytest

from harness.experiments.r4.noanchor import v2_prep as VP
from harness.experiments.r4.noanchor import v2_select as VS


def _row(repo, family, kind=None, n=0, callers=2):
    return {"repo": repo, "family": family, "kind": kind or family, "target": f"{repo}.{family}.{kind}.{n}",
            "callers": callers}


# ------------------------------------------------------------------------------------------------ picker tie-breaks
def test_pilot_bucket_runs_out_falls_back_to_held_out():
    rows = [_row("cattrs", "move", n=0)] + [_row(r, "move", n=i) for r in ("fastmcp", "werkzeug") for i in range(3)]
    q = VS.family_queue(rows)
    assert q[0]["repo"] == "cattrs"                             # the only pilot candidate first
    assert [r["repo"] for r in q[1:]] == ["fastmcp", "werkzeug"] * 3   # then held-out fills every pilot turn


def test_repos_interleave_inside_a_side():
    rows = [_row(r, "delete", n=i) for r in ("fastmcp", "pydantic-ai", "werkzeug") for i in range(3)]
    q = [r["repo"] for r in VS.family_queue(rows)]
    assert q == ["fastmcp", "pydantic-ai", "werkzeug"] * 3          # no repository clusters


def test_alternates_pilot_and_held_out():
    rows = [_row(r, "signature", n=i) for r in ("arrow", "cattrs", "fastmcp", "instructor") for i in range(2)]
    q = [r["repo"] in VS.PILOT for r in VS.family_queue(rows)]
    assert q == [True, False] * 4


def test_renames_take_hidden_first():
    rows = [_row("cattrs", "rename", "rename", n=i) for i in range(3)] + \
           [_row("fastmcp", "rename", "rename_hidden", n=i) for i in range(2)]
    order = [r for r in VS.pick_order(rows) if r["family"] == "rename"]
    assert [r["kind"] for r in order] == ["rename_hidden"] * 2 + ["rename"] * 3


def test_freeze_quotas_and_spill():
    rows = [_row("cattrs", f, n=i) for f in VS.FAMILY_ORDER for i in range(15)]
    order = VS.pick_order(rows)
    picked = VS.freeze(order, lambda r: True)
    assert len(picked) == 45 and [sum(r["family"] == f for r in picked) for f in VS.FAMILY_ORDER] == [12, 11, 11, 11]
    # moves run out after 5 passes: their 6 slots spill to the other families, round-robin
    picked = VS.freeze(order, lambda r: r["family"] != "move" or int(r["target"].rsplit(".", 1)[1]) < 5)
    n = {f: sum(r["family"] == f for r in picked) for f in VS.FAMILY_ORDER}
    assert len(picked) == 45 and n["move"] == 5 and n == {"rename": 14, "signature": 13, "move": 5, "delete": 13}
    # the gate is called in order and only as far as needed
    seen = []
    VS.freeze(order, lambda r: seen.append(r["target"]) or True)
    assert len(seen) == 45


def test_freeze_on_the_real_candidates_is_balanced():
    p = os.path.join(VP.V2_DIR, "v2_candidates.json")
    if not os.path.exists(p):
        pytest.skip("v2 candidates not built")
    order = json.load(open(p))["candidates"]
    picked = VS.freeze(order, lambda r: True)
    assert [sum(r["family"] == f for r in picked) for f in VS.FAMILY_ORDER] == [12, 11, 11, 11]
    assert all(r["kind"] == "rename_hidden" for r in picked if r["family"] == "rename")
    assert len({(r["repo"], r["target"]) for r in order}) == len(order)


# ------------------------------------------------------------------------------------------------ gate
TASK = {"id": "v2-move-01", "v2_family": "move", "family": "signature", "repo": "cattrs", "pick_rank": 3,
        "fail_to_pass": {"tests/test_phase2_move_deep_copy_with.py": [
            "tests.test_phase2_move_deep_copy_with::test_moved_to_new_module"]},
        "tests_run": ["tests/test_gen.py", "tests/test_phase2_move_deep_copy_with.py"], "visible_tests": ["tests/test_gen.py"]}


def test_prompt_leaks():
    assert VP.prompt_leaks(TASK, "Move the deep copy helper into its own module named shared_ops.") == []
    assert VP.prompt_leaks(TASK, "Make test_moved_to_new_module pass.")
    assert VP.prompt_leaks(TASK, "Edit src/cattrs/gen.py so it moves.")


def test_gate_one_order_and_reasons():
    calls = []
    iso_ok = lambda t, c: calls.append("iso") or {"ok": True, "tools": {"ok": True}}     # noqa: E731
    env_ok = lambda *a: calls.append("env") or {"ok": True, "setup_ok": True}           # noqa: E731
    row = {"accepted": True, "prompt": "Move the deep copy helper into a module named shared_ops."}
    assert VP.gate_one(TASK, row, "c", "k", None, env_ok, iso_ok)["ok"] and calls == ["iso", "env"]
    calls.clear()
    assert VP.gate_one(TASK, {"accepted": False}, "c", "k", None, env_ok, iso_ok)["reason"] == "prompt not accepted"
    assert VP.gate_one(TASK, {"accepted": True, "prompt": "run test_moved_to_new_module"}, "c", "k", None, env_ok,
                       iso_ok)["reason"] == "prompt leak"
    assert calls == []                                          # no isolation / set-up work for a failed prompt
    r = VP.gate_one(TASK, row, "c", "k", None, lambda *a: {"ok": False, "setup_ok": False}, iso_ok)
    assert not r["ok"] and r["reason"] == "set-up / start check"
    pre = {"ok": True, "reason": None}                         # the start-state half already run by the job
    assert VP.gate_one(TASK, row, "c", "k", None, setup=pre)["ok"]
    r = VP.gate_one(TASK, row, "c", "k", None, env_ok, lambda t, c: {"ok": False, "tools": {"ok": False}})
    assert r["reason"] == "isolation"


# ------------------------------------------------------------------------------------------------ index plan
def test_dense_plan_v2_only_new_states(tmp_path):
    v1 = tmp_path / "plan.json"
    v1.write_text(json.dumps({"states": {"cattrs": ["aaa"], "fastmcp": ["bbb"]}}))
    tasks = [{"repo": "cattrs", "parent": "aaa"}, {"repo": "cattrs", "parent": "ccc"}, {"repo": "pydantic", "parent": "ddd"},
             {"repo": "pydantic", "parent": "ddd"}]
    p = VP.dense_plan_v2(tasks, str(v1))
    assert p["states"] == {"cattrs": ["ccc"], "pydantic": ["ddd"]} and p["n_states"] == 2


def test_index_dir_for(tmp_path):
    a, b = tmp_path / "v1", tmp_path / "v2"
    (a / "cattrs").mkdir(parents=True)
    (b / "cattrs").mkdir(parents=True)
    (a / "cattrs" / "chunks_aaaaaaaaaaaa.jsonl").write_text("")
    (b / "cattrs" / "chunks_cccccccccccc.jsonl").write_text("")
    assert VP.index_dir_for({"repo": "cattrs", "parent": "a" * 40}, [str(a), str(b)]) == str(a)
    assert VP.index_dir_for({"repo": "cattrs", "parent": "c" * 40}, [str(a), str(b)]) == str(b)
    assert VP.index_dir_for({"repo": "cattrs", "parent": "e" * 40}, [str(a), str(b)]) is None


# ------------------------------------------------------------------------------------------------ Move Option (a)
@pytest.fixture
def nested_repo(tmp_path):
    """A pydantic-ai-like layout: the package lives under `pydantic_ai_slim/pydantic_ai/`."""
    r = tmp_path / "repo"
    pkg = r / "pydantic_ai_slim" / "pydantic_ai" / "profiles"
    pkg.mkdir(parents=True)
    (r / "pydantic_ai_slim" / "pydantic_ai" / "__init__.py").write_text("")
    (pkg / "__init__.py").write_text("")
    (pkg / "amazon.py").write_text("def amazon_model_profile(name):\n    return name\n")
    subprocess.run(["git", "init", "-q", str(r)], check=True)
    subprocess.run(["git", "-C", str(r), "add", "-A"], check=True)
    subprocess.run(["git", "-C", str(r), "-c", "user.email=a@b", "-c", "user.name=a", "commit", "-qm", "s"], check=True)
    rev = subprocess.run(["git", "-C", str(r), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    hidden = ("diff --git a/tests/test_phase2_move_amazon_model_profile.py b/tests/test_phase2_move_amazon_model_profile.py\n"
              "new file mode 100644\n--- /dev/null\n+++ b/tests/test_phase2_move_amazon_model_profile.py\n@@ -0,0 +1,3 @@\n"
              "+from pydantic_ai.profiles.relocated_ops import amazon_model_profile\n"
              "+import pydantic_ai.profiles.relocated_ops as m\n"
              "+def test_moved_to_new_module():\n")
    task = {"id": "v2-move-09", "repo": "pydantic-ai", "parent": rev, "hidden_patch": hidden,
            "derived": {"kind": "move", "file": "pydantic_ai_slim/pydantic_ai/profiles/amazon.py",
                        "name": "amazon_model_profile",
                        "new_file": "pydantic_ai_slim/pydantic_ai/profiles/relocated_ops.py"}}
    return str(r), task


def test_move_dry_check_nested_pydantic_ai_layout(nested_repo):
    clone, task = nested_repo
    r = VP.move_dry_check(task, clone)
    assert r["expected_module"] == "pydantic_ai.profiles.relocated_ops"
    assert r["alt_module"] == "pydantic_ai.profiles.sibling_ops"
    assert r["ok"] and r["retarget"]["lines_rewritten"] == 2 and r["still_naming_expected"] == 0


def test_move_dry_check_on_built_v2_moves():
    """Every built v2 move task (real hidden patches, local clones when present)."""
    p = VP.CANDIDATES
    clones = os.environ.get("NOANCHOR_CLONES")
    if not os.path.exists(p) or not clones:
        pytest.skip("v2 candidates or clones not present")
    moves = [t for t in VP.load_candidates(p) if t["family"] == "move"]
    bad = [VP.move_dry_check(t, os.path.join(clones, t["repo"])) for t in moves]
    assert moves and all(r["ok"] for r in bad), [r for r in bad if not r["ok"]]


def test_freeze_files_writes_v2_only(tmp_path):
    picked = [{"id": "v2-move-01", "family": "move", "v2_family": "move", "repo": "cattrs", "pick_rank": 3,
               "parent": "a" * 40}]
    prompts = {"v2-move-01": {"prompt": "Move the helper into a module named shared_ops.", "prompt_pass": 2,
                              "banned_hint_shown": True, "class_rule": "verbatim", "mechanical_flags": []}}
    r = VP.freeze_files(picked, prompts, str(tmp_path), "c0ffee", "gemma3:27b")
    doc = json.load(open(tmp_path / "frozen_prompts_v2.json"))
    assert r["n"] == 1 and doc["version"] == "noanchor_prompts_v2" and doc["prompts"][0]["prompt_pass"] == 2
    assert json.load(open(tmp_path / "tasks_v2.json"))["tasks"][0]["id"] == "v2-move-01"
    assert sorted(os.listdir(tmp_path)) == ["frozen_prompts_v2.json", "tasks_v2.json"]


def test_prep_cell_is_pinned_or_refuses():
    src = open(os.path.join(VP.ROOT, "kaggle/noanchor_v2_prep_cell.py")).read()
    assert "noanchor-index-jina-v2-refactor" in src and "never as a version of noanchor-index-jina-v2" in src
    assert "frozen_prompts_v1" not in src                           # v1 is never read or written by this job
    i_a, i_b, i_c = src.index("# ---------- A."), src.index("# ---------- B."), src.index("# ---------- C.")
    assert i_a < i_b < i_c                                          # prompts, then freeze, then index
    assert src.index("VS.freeze(") < src.index("DI.build(")         # only the frozen tasks' states are indexed


def test_reveals_target_flag_fails_the_prompt_gate():
    row = {"accepted": True, "prompt": "Make the second argument keyword-only.",
           "mechanical_flags": ["reveals the target: the requested name `error` contains it; ..."]}
    assert VP.prompt_gate(TASK, row)["reason"] == "the requested name reveals the target"
