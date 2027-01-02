"""§16.21: the 72 × 3 sweep's logic (`sweep.py`) and its Kaggle cell, locally: the task set, the paired schedule, the
dual-index lookup (and the abort on a missing start state), the expected-test filter (once per task, parity), resume,
the soft stop, the diagnostics, and the audit's non-overwriting report path. No GPU, no network."""
import collections
import json
import os
import subprocess
import sys

import pytest

from harness.experiments.r4.noanchor import smoke_audit as SA
from harness.experiments.r4.noanchor import sweep as SW
from harness.experiments.r4.noanchor.refactor_inventory import PILOT

ROOT = SW.ROOT
CANDS = os.path.join(ROOT, "reports/task_general/phase4/noanchor/v2/tasks_v2_candidates.json")
SMOKE = os.path.join(ROOT, "reports/task_general/phase4/noanchor/phase_b/smoke")


@pytest.fixture(scope="module")
def v2_files(tmp_path_factory):
    """A stand-in for the prep job's frozen 45: the first 45 candidates in pick order, their own prompts."""
    d = tmp_path_factory.mktemp("v2")
    c = sorted(json.load(open(CANDS))["tasks"], key=lambda t: t["pick_rank"])[:45]
    rows = [{"id": t["id"], "family": t["family"], "v2_family": t["v2_family"], "repo": t["repo"],
             "prompt": f"blind prompt {t['id']}", "prompt_pass": 1, "banned_hint_shown": False,
             "class_rule": "every_word", "mechanical_flags": [], "pick_rank": t["pick_rank"]} for t in c]
    json.dump({"prompts": rows}, open(d / "frozen_prompts_v2.json", "w"))
    json.dump({"tasks": c}, open(d / "tasks_v2.json", "w"))
    return str(d / "frozen_prompts_v2.json"), str(d / "tasks_v2.json")


@pytest.fixture(scope="module")
def tasks(v2_files):
    return SW.sweep_tasks(SW.v1_tasks(), SW.v2_tasks(*v2_files))


# ------------------------------------------------------------------------------------------------ the task set
def test_v2_tasks_take_the_frozen_prompt_and_a_noanchor_block(v2_files):
    v2 = SW.v2_tasks(*v2_files)
    assert len(v2) == 45 and all(t["prompt"] == f"blind prompt {t['id']}" for t in v2)
    assert all(t["noanchor"]["set"] == "v2" and t["noanchor"]["family"] == t["family"] for t in v2)
    assert all(not t["a1_scored"] and len(t["original_prompt_sha"]) == 64 for t in v2)


def test_sweep_tasks_are_27_plus_45_refactors(tasks):
    assert len(tasks) == 72 and len({t["id"] for t in tasks}) == 72
    assert collections.Counter(t["noanchor"]["set"] for t in tasks) == {"v1": 27, "v2": 45}
    assert {SW.family_of(t) for t in tasks} == set(SW.FAMILY_ORDER)


def test_sweep_tasks_refuse_a_wrong_count_or_a_duplicate(v2_files):
    v1, v2 = SW.v1_tasks(), SW.v2_tasks(*v2_files)
    with pytest.raises(SW.SweepError, match="27 \\+ 45"):
        SW.sweep_tasks(v1, v2[:-1])
    with pytest.raises(SW.SweepError, match="duplicate"):
        SW.sweep_tasks(v1, v2[:-1] + [dict(v2[0])])


# ------------------------------------------------------------------------------------------------ the schedule
def test_schedule_is_seed_major_with_every_task_once_per_seed(tasks):
    p = SW.schedule(tasks)
    assert len(p) == 216 and len(p) * 2 == 432
    assert [x["seed"] for x in p] == [911] * 72 + [912] * 72 + [913] * 72
    for s in SW.SEEDS:
        assert sorted(x["task"] for x in p if x["seed"] == s) == sorted(t["id"] for t in tasks)
    assert all(sorted(x["arms"]) == sorted(SW.ARMS) for x in p)            # a pair: both arms back-to-back


def test_schedule_interleaves_families_and_pilot_held_out(tasks):
    p = [x for x in SW.schedule(tasks) if x["seed"] == 911]
    assert [x["family"] for x in p[:24]] == list(SW.FAMILY_ORDER) * 6     # round-robin while every family has tasks
    for f in SW.FAMILY_ORDER:
        sides = ["P" if x["repo"] in PILOT else "H" for x in p if x["family"] == f]
        k = 2 * min(sides.count("P"), sides.count("H"))                  # strictly alternating until a side runs
        assert all(sides[i] != sides[i + 1] for i in range(k - 1))         # out (then the other continues, locked)


def test_first_arm_is_balanced_per_family_and_flips_by_seed(tasks):
    p = SW.schedule(tasks)
    for s in SW.SEEDS:
        for f in SW.FAMILY_ORDER:
            firsts = collections.Counter(x["arms"][0] for x in p if x["seed"] == s and x["family"] == f)
            assert abs(firsts["BASE_IDE"] - firsts["PRISM_GW_U"]) <= 1
    by = {(x["seed"], x["task"]): x["arms"][0] for x in p}
    assert all(by[(911, t["id"])] != by[(912, t["id"])] and by[(911, t["id"])] == by[(913, t["id"])] for t in tasks)


def test_schedule_is_deterministic(tasks):
    assert SW.schedule(tasks) == SW.schedule(list(reversed(tasks)))


# ------------------------------------------------------------------------------------------------ the two indexes
def _index(d, states):
    for repo, parent in states:
        os.makedirs(d / repo, exist_ok=True)
        (d / repo / f"chunks_{parent[:12]}.jsonl").write_text("")
        (d / repo / "vectors.f16.npy").write_bytes(b"")
    (d / "manifest.json").write_text("{}")


def test_dual_index_lookup_resolves_each_task_v1_first(tmp_path, tasks):
    v1d, v2d = tmp_path / "noanchor-index-jina-v2", tmp_path / "noanchor-index-v2-refactor"
    v1t = [t for t in tasks if t["noanchor"]["set"] == "v1"]
    v2t = [t for t in tasks if t["noanchor"]["set"] == "v2"]
    _index(v1d, [(t["repo"], t["parent"]) for t in v1t] + [(v2t[0]["repo"], v2t[0]["parent"])])
    _index(v2d, [(t["repo"], t["parent"]) for t in v2t])
    dirs = SW.index_dirs(str(tmp_path))
    a, b = SW.pick_index_dirs(dirs, "noanchor-index-jina-v2", "noanchor-index-v2-refactor")
    got = SW.resolve_indexes(tasks, [a, b])
    in_v1 = {(t["repo"], t["parent"][:12]) for t in v1t + v2t[:1]}
    assert all(got[t["id"]] == a for t in v1t) and got[v2t[0]["id"]] == a      # a state in both: v1's
    assert all(got[t["id"]] == (a if (t["repo"], t["parent"][:12]) in in_v1 else b) for t in v2t)
    assert 0 < sum(got[t["id"]] == b for t in v2t) < len(v2t)               # both datasets used


def test_missing_start_state_aborts_naming_the_task(tmp_path, tasks):
    v1d, v2d = tmp_path / "noanchor-index-jina-v2", tmp_path / "x-v2"
    _index(v1d, [(t["repo"], t["parent"]) for t in tasks if t["noanchor"]["set"] == "v1"])
    gone = [t for t in tasks if t["noanchor"]["set"] == "v2"][3]
    _index(v2d, [(t["repo"], t["parent"]) for t in tasks if t["noanchor"]["set"] == "v2" and t is not gone])
    with pytest.raises(SW.SweepError, match=gone["id"]):
        SW.resolve_indexes(tasks, [str(v1d), str(v2d)])


def test_pick_index_dirs_needs_both_and_distinct_datasets(tmp_path):
    _index(tmp_path / "noanchor-index-jina-v2", [("rich", "a" * 40)])
    dirs = SW.index_dirs(str(tmp_path))
    with pytest.raises(SW.SweepError, match="attach the dataset v2-new"):
        SW.pick_index_dirs(dirs, "noanchor-index-jina-v2", "v2-new")
    with pytest.raises(SW.SweepError, match="new dataset"):
        SW.pick_index_dirs(dirs, "noanchor-index-jina-v2", "noanchor-index-jina-v2")


# ------------------------------------------------------------------------------------------------ the filter
def _filter(d, tid, after=3):
    json.dump({"task": tid, "before": 4, "after": after, "expected": {}, "dropped": [{"id": "x", "status": "missing"}]},
              open(os.path.join(d, tid + ".json"), "w"))


def test_collect_expected_copies_once_and_lists_the_missing(tmp_path, tasks):
    src, exp = tmp_path / "prep", tmp_path / "exp"
    src.mkdir()
    some = tasks[:5]
    for t in some:
        _filter(str(src), t["id"])
    missing = SW.collect_expected(tasks, str(exp), [str(src)])
    assert sorted(missing) == sorted(t["id"] for t in tasks[5:])
    _filter(str(src), some[0]["id"], after=1)                              # a later source change is not taken
    SW.collect_expected(tasks, str(exp), [str(src)])
    assert json.load(open(exp / (some[0]["id"] + ".json")))["after"] == 3


def _score(out, rid, **res):
    json.dump(res, open(os.path.join(out, rid + ".score.json"), "w"))


def test_filter_parity_flags_in_run_filters_and_arm_differences(tmp_path):
    out, exp = str(tmp_path), str(tmp_path / "exp")
    os.makedirs(exp)
    _filter(exp, "t1")
    f = json.load(open(os.path.join(exp, "t1.json")))
    good = dict({k: f[k] for k in ("before", "after", "dropped")}, source="pre-step")
    for a in SW.ARMS:
        _score(out, SW.run_id("t1", a, 911), expected_filter=good)
    assert SW.filter_parity(out, exp, "t1", 911)["ok"]
    _score(out, SW.run_id("t1", "PRISM_GW_U", 911), expected_filter=dict(good, source="in_run", after=2))
    par = SW.filter_parity(out, exp, "t1", 911)
    assert not par["ok"] and any("in_run" in p for p in par["problems"]) and "the arms differ" in par["problems"]


# ------------------------------------------------------------------------------------------------ resume / stop
def _attempt(out, rid, rc, killed=False, seconds=600):
    with open(os.path.join(out, "pilot_runs.jsonl"), "a") as fh:
        fh.write(json.dumps({"run": rid, "rc": rc, "killed": killed, "seconds": seconds}) + "\n")


def test_resume_continues_with_the_first_unfinished_run(tmp_path, tasks):
    out = str(tmp_path)
    pairs = SW.schedule(tasks)
    p0, p1 = pairs[0], pairs[1]
    for a in p0["arms"]:
        _score(out, SW.run_id(p0["task"], a, p0["seed"]))
    _score(out, SW.run_id(p1["task"], p1["arms"][0], p1["seed"]))
    todo = SW.runs_to_do(pairs, out)
    assert todo[0] == (p1, p1["arms"][1]) and len(todo) == 432 - 3


def test_a_run_is_given_up_after_two_failures_but_a_kill_does_not_count(tmp_path, tasks):
    out = str(tmp_path)
    pairs = SW.schedule(tasks)
    rid = SW.run_id(pairs[0]["task"], pairs[0]["arms"][0], 911)
    _attempt(out, rid, -9, killed=True)
    _attempt(out, rid, 1)
    assert (pairs[0], pairs[0]["arms"][0]) in SW.runs_to_do(pairs, out)      # one failure + one kill: retry
    _attempt(out, rid, 1)
    assert (pairs[0], pairs[0]["arms"][0]) not in SW.runs_to_do(pairs, out)
    assert SW.given_up(pairs, out) == [rid]


def test_soft_stop_and_the_run_estimate(tmp_path):
    h = 3600
    assert SW.may_start(5 * h, 2, 1800)
    assert not SW.may_start(10.6 * h, 1, 60)                                 # past the soft stop
    assert not SW.may_start(10.2 * h, 2, 1800)                               # would end after 11 h
    assert SW.may_start(10.2 * h, 1, 1800)                                   # the rest of a pair fits
    out = str(tmp_path)
    assert SW.run_estimate(out) == SW.DEFAULT_RUN_S
    _attempt(out, "a__BASE_IDE__911", 0, seconds=700)
    _attempt(out, "b__BASE_IDE__911", 0, seconds=1300)
    _attempt(out, "c__BASE_IDE__911", 1, seconds=5000)                       # failures do not set the estimate
    assert SW.run_estimate(out) == 1300
    assert SW.KILL_H > SW.HARD_STOP_H > SW.SOFT_STOP_H and SW.KILL_H <= 11.5


def test_sessions_are_numbered(tmp_path):
    assert SW.start_session(str(tmp_path)) == 1 and SW.start_session(str(tmp_path), {"code": "x"}) == 2
    assert [s["session"] for s in SW.session_log(str(tmp_path))] == [1, 2]


# ------------------------------------------------------------------------------------------------ diagnostics
def test_run_record_and_summary_on_smoke_1():
    recs = [SW.run_record(SMOKE, f[: -len(".score.json")]) for f in sorted(os.listdir(SMOKE))
            if f.endswith(".score.json")]
    s = SW.summarize(recs, [])
    assert s["runs"] == len(recs) and s["BASE_IDE"]["runs"] + s["PRISM_GW_U"]["runs"] == len(recs)
    u = {r["run"]: r for r in recs if r["arm"] == "PRISM_GW_U"}
    m5 = u["bd-move-05-na__PRISM_GW_U__910"]
    assert m5["gateway"]["done_blocks"] >= 30 and m5["end"] == "turn_cap" and not m5["resolved"]
    assert m5["gateway"]["spurious"] == 0          # smoke 1 predates `in_start`: check 5's created_file rule flags it
    md = SW.status_markdown({"session": 1, "code": "c" * 40, "config_sha256": "d" * 64, "runs_done": 30,
                             "runs_total": 432, "stopped": None, "given_up": [], "cell_seconds": 3600,
                             "checks_by_seed": {910: {"3_context": {"pass": True}, "4_leaks": {"pass": True},
                                                      "5_gateway": {"pass": False, "runs_failing": ["x"]}}},
                             "session_summary": s, "cumulative": s})
    assert "| 910 | PASS | PASS | FAIL ['x'] |" in md and "PRISM_GW_U gateway:" in md


def test_run_record_counts_gateway_events_cycles_mismatches_and_scratch(tmp_path):
    out, rid = str(tmp_path), "t__PRISM_GW_U__911"
    ev = [{"type": "target_commit", "in_start": False}, {"type": "target_commit", "in_start": True},
          {"type": "def_change", "status": "not_in_start"}, {"type": "target_unresolved"},
          {"type": "blocked_done_cap"}]
    _score(out, rid, outcome="resolved", end="done", stop="done", done_called=True, score={"resolved": True},
           gateway={"events": ev}, prompt_guard={"max_prompt": 20000}, scratch_removed=["tests/test_scratch_a.py"],
           cycle={"triggers": [{"turn": 3, "compacted": True}, {"turn": 20, "compacted": False}]})
    log = [{"turn": 2, "tool": "edit_file", "args": {"path": "a.py"}, "output": "the text to replace was not found in a.py"},
           {"turn": 5, "tool": "edit_file", "args": {"path": "a.py"}, "output": "edited a.py at line 3"},
           {"turn": 6, "tool": "edit_file", "args": {"path": "tests/test_scratch_a.py", "old": ""},
            "output": "created tests/test_scratch_a.py"},
           {"turn": 7, "tool": "run_tests", "args": {"files": ["tests/test_scratch_a.py"]}, "output": "1 passed"},
           {"turn": 8, "tool": "done", "gateway_blocked": True, "output": "blocked"}]
    open(os.path.join(out, rid + ".jsonl"), "w").write("".join(json.dumps(x) + "\n" for x in log))
    r = SW.run_record(out, rid)
    assert r["gateway"] == {"commits": 2, "spurious": 1, "not_in_start": 1, "target_unresolved": 1,
                            "blocked_done_cap": 1, "done_blocks": 1}
    assert r["cycle"] == {"fired": 2, "on_compacted": 1, "uncompacted": 1, "edit_within_5": 1}
    assert (r["edit_mismatches"], r["edit_calls"], r["scratch_created"], r["scratch_runs"], r["scratch_removed"]) == \
        (1, 3, 1, 1, 1)
    assert r["resolved"] and SW.summarize([r])["gateway"]["runs_with_spurious"] == [rid]


def test_ollama_logs_join_in_session_order(tmp_path):
    d = tmp_path / "ollama"
    d.mkdir()
    for n in (10, 2, 1):
        (d / f"server_session{n}.log").write_text(f"log {n}: truncating input prompt\n" if n == 2 else f"log {n}\n")
    assert SW.merge_ollama_logs(str(tmp_path)) == 3
    text = (tmp_path / "ollama_server.log").read_text()
    assert text.index("log 1") < text.index("log 2") < text.index("log 10")
    assert text.count("truncating input prompt") == 1


# ------------------------------------------------------------------------------------------------ the audit's path
def test_audit_never_overwrites_a_committed_report():
    before = {f: open(os.path.join(SMOKE, f), "rb").read() for f in SA.REPORT_FILES}
    with pytest.raises(FileExistsError, match="report_dir"):
        SA.audit(SMOKE, [], 910)
    assert {f: open(os.path.join(SMOKE, f), "rb").read() for f in SA.REPORT_FILES} == before


def test_audit_writes_to_the_callers_report_dir(tmp_path):
    from harness.experiments.r4.noanchor.phase_b import smoke_tasks
    rep = SA.audit(SMOKE, smoke_tasks(), 910, v2=True, report_dir=str(tmp_path / "re"))
    assert rep["runs"] == 30 and sorted(os.listdir(tmp_path / "re")) == sorted(SA.REPORT_FILES)
    SA.audit(SMOKE, smoke_tasks(), 910, v2=True, report_dir=str(tmp_path / "re"))      # its own: replaced


# ------------------------------------------------------------------------------------------------ the cell
CELL = os.path.join(ROOT, "kaggle/noanchor_v2_sweep_cell.py")


def test_cell_stops_before_any_network_or_gpu_step_without_a_token(tmp_path):
    """Pinned (§16.22): with no GITHUB_TOKEN and no Kaggle secrets the cell stops at its first step, before any
    network call (no clone, no download, no GPU)."""
    r = subprocess.run([sys.executable, CELL], cwd=tmp_path, capture_output=True, text=True, timeout=60,
                       env={"PATH": os.environ["PATH"]})
    assert r.returncode == 1 and "GITHUB_TOKEN unavailable" in r.stderr
    assert "$ git" not in r.stdout and "$ curl" not in r.stdout


def _cell_value(name):
    import ast
    tree = ast.parse(open(CELL).read())
    return next(ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign)
                and getattr(n.targets[0], "id", None) == name)


def test_cell_pins_match_the_repository():
    import hashlib
    sha = lambda p: hashlib.sha256(open(os.path.join(ROOT, p), "rb").read()).hexdigest()  # noqa: E731
    assert sha(_cell_value("FROZEN_V1")) == _cell_value("FROZEN_V1_SHA")
    assert sha(_cell_value("FROZEN_V2")) == _cell_value("FROZEN_V2_SHA")
    assert sha(_cell_value("TASKS_V2")) == _cell_value("TASKS_V2_SHA")
    prep = "reports/task_general/phase4/noanchor/v2/kaggle_prep/"
    for f in ("frozen_prompts_v2.json", "tasks_v2.json"):                  # copied unchanged from the prep job
        assert sha(prep + f) == sha("harness/experiments/r4/noanchor/" + f)
    v1m, v2m = json.load(open(V1_MAN)), json.load(open(V2_MAN))
    assert SW.plan_sha(v1m["plan"]["states"]) == _cell_value("V1_PLAN_SHA")
    assert SW.plan_sha(v2m["plan"]["states"]) == _cell_value("V2_PLAN_SHA")
    assert v1m["plan"]["states"] == json.load(open(os.path.join(ROOT, "harness/experiments/r4/noanchor/"
                                                                      "dense_plan.json")))["states"]
    assert _cell_value("V2_INDEX") == (v2m["stats"]["states"], v2m["stats"]["embedded"]) == (11, 75850)
    assert _cell_value("V1_INDEX") == (v1m["stats"]["states"], v1m["stats"]["embedded"])
    assert v2m["complete"] and v2m["model"]["revision"] == _cell_value("MODEL_REV")
    commit, trees = _cell_value("CODE_COMMIT"), _cell_value("CODE_TREES")
    git = lambda *a: subprocess.run(["git", "-C", ROOT, *a], capture_output=True, text=True).stdout.strip()  # noqa
    assert {k: git("rev-parse", f"{commit}:{k}") for k in trees} == trees
    assert git("rev-parse", f"{commit}:harness/experiments/r4/noanchor/tasks_v2.json") == \
        git("rev-parse", "HEAD:harness/experiments/r4/noanchor/tasks_v2.json")
    assert git("rev-parse", "HEAD:src") == trees["src"]                   # nothing the runs read changed since,
    from tests.test_noanchor_shards import TRACK_B_FILES                  # except Track B's own, off-by-default files
    changed = set(git("diff", "--name-only", commit, "--", "harness").split())
    assert changed <= TRACK_B_FILES, sorted(changed - TRACK_B_FILES)


def test_pinned_tasks_resolve_in_the_two_indexes():
    t = SW.sweep_tasks(SW.v1_tasks(), SW.v2_tasks())
    v1s = json.load(open(V1_MAN))["plan"]["states"]
    v2s = json.load(open(V2_MAN))["plan"]["states"]
    where = collections.Counter("v1" if x["parent"] in v1s.get(x["repo"], []) else
                                "v2" if x["parent"] in v2s.get(x["repo"], []) else "none" for x in t)
    assert where == {"v1": 57, "v2": 15}


def test_cell_runs_every_run_with_v2_and_the_pinned_settings():
    src = open(CELL).read()
    assert '"--v2"]' in src and '"--loop-mask", "off"' in src and "TURN_CAP = 60" in src
    assert "NUM_CTX = 32768" in src and "SEEDS = (911, 912, 913)" in src
    assert "--expected-dir\", EXP_DIR" in src and "INDEX_FOR[tid]" in src
    assert src.index("SW.resolve_indexes") < src.index('"ollama", "serve"')      # states resolved before the model
    assert src.index("collect_expected") < src.index('"ollama", "serve"')        # filters before either arm
    assert "report_dir=" in src and "SMOKE_AUDIT.md" not in src


def test_env_check_cli_accepts_a_task_record(tmp_path, monkeypatch, tasks):
    from harness.experiments.r4.noanchor import env_check as EC
    t = next(x for x in tasks if x["noanchor"]["set"] == "v2")
    tj = tmp_path / "t.json"
    json.dump(t, open(tj, "w"))
    seen = []
    monkeypatch.setattr(EC, "check", lambda task, *a, **k: seen.append(task["id"]) or {"id": task["id"], "ok": True})
    assert EC.main([str(tj), "--clone", str(tmp_path), "--cache", str(tmp_path), "--out",
                    str(tmp_path / "rows.jsonl")]) == 0
    assert seen == [t["id"]]


# ------------------------------------------------------------------------------------------------ §16.22 pre-pin fixes
V1_MAN = os.path.join(ROOT, "reports/task_general/phase4/noanchor/kaggle_run/dense/manifest.json")
V2_MAN = os.path.join(ROOT, "reports/task_general/phase4/noanchor/v2/kaggle_prep/dense/manifest.json")


def _attach(root, slug, manifest):
    d = root / slug
    (d / "rich").mkdir(parents=True)
    (d / "rich" / "vectors.f16.npy").write_bytes(b"")
    (d / "manifest.json").write_text(open(manifest).read())
    return str(d)


def test_indexes_are_found_by_their_manifest_whatever_the_slug(tmp_path):
    v1m, v2m = json.load(open(V1_MAN)), json.load(open(V2_MAN))
    a = _attach(tmp_path, "noanchor-index-jina-v2", V1_MAN)
    b = _attach(tmp_path, "any-slug-the-user-chose", V2_MAN)
    p1, p2 = SW.plan_sha(v1m["plan"]["states"]), SW.plan_sha(v2m["plan"]["states"])
    assert SW.identify_indexes(SW.index_dirs(str(tmp_path)), p1, p2) == (a, b)
    with pytest.raises(SW.SweepError, match="v2's"):
        SW.identify_indexes([a], p1, p2)                                   # v2's dataset not attached
    c = _attach(tmp_path, "a-second-copy", V2_MAN)
    with pytest.raises(SW.SweepError, match="exactly once"):
        SW.identify_indexes([a, b, c], p1, p2)


def test_encoder_check_compares_only_the_files_the_runs_use():
    v1m, v2m = json.load(open(V1_MAN)), json.load(open(V2_MAN))
    assert v1m["model"]["sha256"] != v2m["model"]["sha256"]               # v1 also lists the unused quantized model
    assert SW.encoder_mismatch(v1m, v2m) == []
    bad = json.loads(json.dumps(v2m))
    bad["model"]["sha256"]["onnx/model_fp16.onnx"] = "0" * 64
    assert SW.encoder_mismatch(v1m, bad) == ["onnx/model_fp16.onnx"]


def test_a_guard_error_run_is_flagged_and_quarantined_to_run_fresh(tmp_path, tasks):
    from harness.experiments.r3.attempts import prepare
    out = str(tmp_path)
    pairs = SW.schedule(tasks)
    rid = SW.run_id(pairs[0]["task"], pairs[0]["arms"][0], 911)
    end = "model_error: PromptShortfall: the server counted 5356 prompt tokens, 0.95 of the 5643 sent"
    _score(out, rid, end=end, stop="error", outcome="error")
    for f in (rid + ".json", rid + ".jsonl"):
        open(os.path.join(out, f), "w").write("{}")
    os.makedirs(os.path.join(out, "final_state"))
    open(os.path.join(out, "final_state", rid + ".final.json"), "w").write("{}")
    _attempt(out, rid, 0)
    assert SW.run_failure(out, rid) == ("guard", end) and rid in SW.done_runs(out)   # counted as done, unless...
    dest = SW.quarantine(out, rid, "check3_guard")
    assert rid not in SW.done_runs(out) and (pairs[0], pairs[0]["arms"][0]) in SW.runs_to_do(pairs, out)
    assert sorted(os.listdir(dest)) == sorted(["attempt.json", rid + ".json", rid + ".jsonl", rid + ".score.json",
                                               "final_state"])
    assert prepare(out, rid) == {"kind": "fresh"}                          # not resumed from the guard-error loop
    _score(out, rid, end="model_error: ConnectionError: Ollama gone")
    assert SW.run_failure(out, rid)[0] == "model"
    _score(out, rid, end="done")
    assert SW.run_failure(out, rid) == (None, "")


def test_truncations_are_counted_in_the_server_log(tmp_path):
    p = tmp_path / "ollama.log"
    assert SW.truncations(str(p)) == 0 and SW.truncations(None) == 0
    p.write_text("ok\nlevel=WARN msg=\"truncating input prompt\" limit=32768\nok\n")
    assert SW.truncations(str(p)) == 1


def test_cell_pushes_every_run_halts_on_check_3_and_pushes_new_filters():
    src = open(CELL).read()
    loop = src[src.index("    for arm in arms:"):src.index("    par = SW.filter_parity")]
    assert "after_run(rec)" in loop and "push_results(" in loop             # every finished arm pushed at once
    assert loop.index("if rec[\"killed\"]") < loop.index("push_results(")  # ... and the kill path breaks to the
    tail = src[src.index("    par = SW.filter_parity"):src.index('record_ps("end of session")')]
    assert "push_results(" in tail                                          # pair push before the session ends
    body = src[src.index("def after_run"):src.index("for i, (p, arms) in enumerate(pairs_todo")]
    assert 'kind == "guard"' in body and "halt(" in body and "SW.quarantine" in body and "truncations" in body
    assert 'os.path.exists(os.path.join(OUT, "HALT.json"))' in src           # sticky until a person removes it
    exp = src[src.index("# ---------- The expected-test filter"):src.index("# ---------- The model")]
    assert "if MISSING:" in exp and "push_results(" in exp
    assert "SW.identify_indexes" in src and "SW.encoder_mismatch" in src and "pick_index_dirs" not in src


def test_push_retries_transient_failures():
    src = open(CELL).read()
    fn = src[src.index("def push_results"):src.index("def stop(")]
    assert "for attempt in range(max_attempts)" in fn and "max_attempts=10" in fn and "time.sleep(min(2 **" in fn
    assert '"fetch", "origin", BRANCH], cwd=SCE_DIR, check=False' in fn      # a failed fetch is retried, not fatal
