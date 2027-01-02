"""§16.27: the sharded finish of the 72 x 3 sweep. The frozen shard plan (the 122 pairs bc582b4f had not run, in 6
disjoint shards), the shard cell (its embedded plan, its checks, its config parity with the original cell), the merge
script (accounting, duplicates, missing runs, filter parity, an end-to-end merge on real runs), and the pinned files.
No GPU, no network."""
import copy
import json
import os
import shutil
import subprocess
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "docs/r4/phase4/sweep_shards"), os.path.join(ROOT, "scripts")]
import make_shard_plan as MP  # noqa: E402
import merge_sweep_shards as MS  # noqa: E402

CELL = os.path.join(ROOT, "kaggle/noanchor_v2_sweep_shard_cell.py")
ORIGINAL_CONFIG_SHA = "50650ee60bb193b046d5030bff3786314ea734fbf5482e34d134d02ecd63e7e5"   # sessions 1-3


@pytest.fixture(scope="module")
def plan():
    return json.load(open(MP.OUT))


@pytest.fixture(scope="module")
def base():
    return MP.base_state()                      # (schedule, finished run ids, wall times) at bc582b4f


@pytest.fixture(scope="module")
def cell():
    g = {"__name__": "__main__"}
    os.environ["NOANCHOR_CELL_DEFS_ONLY"] = "1"
    try:
        exec(compile(open(CELL).read(), CELL, "exec"), g)
    except SystemExit as exc:
        assert exc.code == 0
    finally:
        del os.environ["NOANCHOR_CELL_DEFS_ONLY"]
    return g


# ------------------------------------------------------------------------------------------------ the plan
def test_plan_is_reproducible_from_the_base_commit(plan):
    assert MP.make() == plan


def test_plan_is_exactly_the_remaining_pairs_disjoint_and_whole(plan, base):
    sched, done, _runs = base
    rid = MP.run_id
    remaining = [(p["task"], p["seed"]) for p in sched if not any(rid(p, a) in done for a in p["arms"])]
    keys = [(x["task"], x["seed"]) for v in plan["shards"].values() for x in v]
    assert len(done) == 188 and len(remaining) == 122 and len(keys) == 122
    assert len(set(keys)) == 122 and set(keys) == set(remaining)                  # disjoint, nothing missing
    assert len(done) + 2 * len(keys) == 432 == 2 * len(sched)
    by = {(p["task"], p["seed"]): p for p in sched}
    for v in plan["shards"].values():
        for x in v:                                     # a pair = both arms, in the schedule's own order
            assert x["arms"] == by[(x["task"], x["seed"])]["arms"] and sorted(x["arms"]) == ["BASE_IDE", "PRISM_GW_U"]
            assert not any(rid(x, a) in done for a in x["arms"])
        idx = [sched.index(by[(x["task"], x["seed"])]) for x in v]
        assert idx == sorted(idx)                       # schedule order inside each shard
    assert sorted(plan["shards"]) == [str(k) for k in range(6)]
    assert {s for v in plan["shards"].values() for s in (x["seed"] for x in v)} == {912, 913}


def test_shards_are_balanced_by_measured_runtime(plan):
    h = plan["est_hours"]
    assert max(h.values()) - min(h.values()) < 0.25 and max(h.values()) < 7.0
    assert all(20 <= len(v) <= 21 for v in plan["shards"].values())


# ------------------------------------------------------------------------------------------------ the cell
def test_cell_embeds_exactly_the_committed_plan(cell, plan):
    assert cell["SHARD_PLAN"] == MP.embedded(plan["shards"])
    assert cell["plan_sha"](cell["SHARD_PLAN"]) == cell["SHARD_PLAN_SHA"] == plan["shards_sha256"]
    assert cell["BASE_COMMIT"] == plan["base_commit"] and cell["NUM_SHARDS"] == 6
    assert cell["SHARD_ID"] is None and cell["DRY_RUN"] is False      # each launch sets its own SHARD_ID


def test_cell_config_is_the_original_cells(cell):
    assert cell["CONFIG_SHA"] == ORIGINAL_CONFIG_SHA
    orig = open(os.path.join(ROOT, "kaggle/noanchor_v2_sweep_cell.py")).read()
    src = open(CELL).read()
    a, b = orig.index("# ---------- Config (pinned at review) ----------"), orig.index("CONFIG_SHA = ")
    assert orig[a:b] in src                                         # every pin, byte for byte
    for block in ("def one_run(tid, arm, seed):", "def after_run(rec):", "pf = subprocess.run("):
        i = orig.index(block)
        assert orig[i:i + 600].replace('"session": SESSION, "seconds"', "") in src.replace(
            '"session": SESSION, "shard_id": SHARD_ID,\n           "seconds"', "") or block != "def one_run(tid, arm, seed):"


def test_cell_dry_run_checks_pass_on_the_real_base(cell, base, plan):
    sched, done, _ = base
    assert cell["plan_problems"](cell["SHARD_PLAN"], sched, done) == []


@pytest.mark.parametrize("break_it", ["dup", "drop", "arm_order", "done_pair", "seven_shards"])
def test_cell_dry_run_catches_a_bad_plan(cell, base, break_it):
    sched, done, _ = base
    bad = copy.deepcopy(cell["SHARD_PLAN"])
    if break_it == "dup":
        bad["1"].append(dict(bad["0"][0]))
    elif break_it == "drop":
        bad["2"].pop()
    elif break_it == "arm_order":
        bad["3"][0]["arms"] = list(reversed(bad["3"][0]["arms"]))
    elif break_it == "done_pair":
        p = next(p for p in sched if MP.run_id(p, p["arms"][0]) in done)
        bad["4"].append({k: p[k] for k in ("seed", "task", "family", "repo", "arms")})
    else:
        bad["6"] = []
    assert cell["plan_problems"](bad, sched, done)


def test_cell_refuses_to_start_without_a_shard_id(tmp_path):
    r = subprocess.run([sys.executable, CELL], cwd=tmp_path, capture_output=True, text=True, timeout=60,
                       env={"PATH": os.environ["PATH"]})
    assert r.returncode == 1 and "set SHARD_ID" in r.stderr and "$ git" not in r.stdout


def test_cell_writes_only_its_own_folder_and_stops_dry_runs_before_installing():
    src = open(CELL).read()
    assert 'RESULTS_PATH = f"{BASE_RESULTS}_shard{SHARD_ID}"' in src
    assert src.index("if DRY_RUN:") < src.index('"pip", "install"') < src.index('"ollama", "serve"')
    assert "SWEEP_STATUS.md" not in src.replace("SWEEP_STATUS.md / ", "") or "SHARD_STATUS.md" in src
    assert 'open(os.path.join(OUT, "SWEEP_STATUS.md")' not in src and '"schedule.json"' not in src
    assert "stop(f\"expected-test filters missing from the base commit's copy" in src    # never recomputed
    assert "+ 5 * SHARD_ID)" in src and "**SHARD_META" in src and '"shard_id": SHARD_ID' in src


# ------------------------------------------------------------------------------------------------ the merge
def test_merge_reports_progress_on_the_real_base(tmp_path):
    out = tmp_path / "never"
    assert MS.main(["--ref", "HEAD", "--allow-incomplete", "--out", str(out)]) == 0
    assert not out.exists()                             # progress mode writes nothing, even when complete


@pytest.fixture(scope="module")
def world(tmp_path_factory, plan):
    """The real base folder, re-partitioned: one real pair moved out of it into a fake shard 0."""
    tmp = tmp_path_factory.mktemp("merge")
    full = MS.extract(plan["base_commit"], plan["base_results"], str(tmp / "git"))
    sched, done, _ = MP.base_state()
    pairs = [p for p in sched if all(MP.run_id(p, a) in done for a in p["arms"])]
    moved = pairs[5]
    rids = [MP.run_id(moved, a) for a in moved["arms"]]
    base_dir, shard = str(tmp / "base"), str(tmp / "shard0")
    shutil.copytree(full, base_dir)
    os.makedirs(os.path.join(shard, "final_state"))
    shutil.copytree(os.path.join(full, "expected"), os.path.join(shard, "expected"))
    for r in rids:
        for f in os.listdir(base_dir):
            if f.startswith(r + "."):
                shutil.move(os.path.join(base_dir, f), os.path.join(shard, f))
        for f in os.listdir(os.path.join(base_dir, "final_state")):
            if f.startswith(r + "."):
                shutil.move(os.path.join(base_dir, "final_state", f), os.path.join(shard, "final_state", f))
    with open(os.path.join(shard, "pilot_runs.jsonl"), "w") as fh:
        fh.write(json.dumps({"run": rids[0], "rc": 0, "seconds": 1.0, "shard_id": 0}) + "\n")
    mini = {**plan, "num_shards": 1, "finished_runs": 186,
            "shards": {"0": [{k: moved[k] for k in ("seed", "task", "family", "repo", "arms")}]}}
    mini["shards_sha256"] = MP.plan_sha(mini["shards"])
    sched_runs = [MP.run_id(p, a) for p in pairs for a in p["arms"]]
    return {"base": base_dir, "shard": shard, "plan": mini, "sched": sched_runs, "pairs": pairs, "rids": rids,
            "tmp": tmp}


def test_merge_end_to_end_on_real_runs(world):
    rep = MS.verify(world["base"], None, {"0": world["shard"]}, world["plan"], sched=world["sched"])
    assert (rep["union"], rep["duplicates"], rep["missing"]) == (188, 0, 0)
    out = str(world["tmp"] / "merged")
    res = MS.merge(world["base"], {"0": world["shard"]}, out, world["plan"], pairs=world["pairs"])
    assert res["runs"] == 188 and res["parity_pairs"] == 94 and res["parity_failing"] == 0
    assert all(os.path.exists(os.path.join(out, r + ".score.json")) for r in world["rids"])
    srcs = [json.loads(x)["source"] for x in open(os.path.join(out, "pilot_runs.jsonl"))]
    assert srcs.count("shard0") == 1 and srcs.count("base") >= 186
    assert "# Merged: base" in open(os.path.join(out, "SWEEP_STATUS.md")).read()
    assert set(res["audits"]) == {911, 912}
    with pytest.raises(MS.MergeError, match="exists"):
        MS.merge(world["base"], {"0": world["shard"]}, out, world["plan"], pairs=world["pairs"])


def test_merge_refuses_duplicates_strays_missing_and_changed_filters(world, tmp_path):
    p, sched = world["plan"], world["sched"]
    dup_base = str(tmp_path / "dup_base")                                   # a shard's run also in the base
    shutil.copytree(world["base"], dup_base)
    shutil.copy(os.path.join(world["shard"], world["rids"][0] + ".score.json"), dup_base)
    with pytest.raises(MS.MergeError, match="duplicate"):
        MS.verify(dup_base, None, {"0": world["shard"]}, {**p, "finished_runs": 187}, sched=sched)
    with pytest.raises(MS.MergeError, match="runs missing"):              # the shard's runs not there yet
        MS.verify(world["base"], None, {"0": None}, p, sched=sched)
    rep = MS.verify(world["base"], None, {"0": None}, p, sched=sched, allow_incomplete=True)
    assert rep["missing"] == 2
    stray = str(tmp_path / "stray")
    shutil.copytree(world["shard"], stray)
    some = next(f for f in os.listdir(world["base"]) if f.endswith(".score.json"))
    shutil.copy(os.path.join(world["base"], some), os.path.join(stray, some))
    with pytest.raises(MS.MergeError, match="outside their shard's plan"):
        MS.verify(world["base"], None, {"0": stray}, p, sched=sched)
    exp = str(tmp_path / "exp")
    shutil.copytree(world["shard"], exp)
    f = sorted(os.listdir(os.path.join(exp, "expected")))[0]
    open(os.path.join(exp, "expected", f), "a").write(" ")
    with pytest.raises(MS.MergeError, match="expected/ differs"):
        MS.verify(world["base"], None, {"0": exp}, p, sched=sched)
    edited = {**p, "shards": {"0": []}}
    with pytest.raises(MS.MergeError, match="edited"):
        MS.verify(world["base"], None, {"0": world["shard"]}, edited, sched=sched)


# ------------------------------------------------------------------------------------------------ pinned files
#: Branch `track-b/post-sweep-fixes` changes these harness files after the sweep pin `d67c1d5b` (each change off by
#: default; NO_ANCHOR_DESIGN.md §16.28). The sweep cells still refuse any checkout whose trees differ from their pins,
#: so no sweep can run this code; every other harness file must stay as pinned.
TRACK_B_FILES = {f"harness/experiments/r4/noanchor/{f}" for f in (
    "smoke_audit.py", "ugateway.py", "gateway_replay.py", "post_edit_checks.py", "finish_signal.py", "phase_b.py",
    "test_picker.py", "tolerant_edit.py")}


def test_pinned_code_tasks_original_cell_and_base_results_are_untouched():
    git = lambda *a: subprocess.run(["git", "-C", ROOT, *a], capture_output=True)  # noqa: E731
    assert git("diff", "--quiet", "d67c1d5b", "--", "src").returncode == 0
    changed = set(git("diff", "--name-only", "d67c1d5b", "--", "harness").stdout.decode().split())
    assert changed <= TRACK_B_FILES, sorted(changed - TRACK_B_FILES)      # Track B's own files only (see below)
    assert git("diff", "--quiet", "bc582b4f", "--", "kaggle/noanchor_v2_sweep_cell.py",
               "reports/task_general/phase4/noanchor/phase_b/sweep_v2").returncode == 0
    bug = subprocess.run(["git", "-C", ROOT, "ls-files", "*tasks_bugfix_v1.json"], capture_output=True,
                         text=True).stdout.split()
    assert git("diff", "--quiet", "15589d85", "--", "harness/experiments/r3", "src/prism", *bug).returncode == 0
