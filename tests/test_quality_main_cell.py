"""kaggle/r4_quality_eval_cell.py, the main-study quality cell for a group of shards: its own code executed with git,
GitHub, the evaluator and pushing stubbed. No network, no uv, no evaluation."""
import json
import os
import shutil
import time
import types

import pytest

CELL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "kaggle", "r4_quality_eval_cell.py")
SRC = open(CELL).read()


def _section(start, end):
    i = SRC.index(start)
    return SRC[i:SRC.index(end, i)]


class Abort(Exception):
    pass


def _abort(msg):
    raise Abort(msg)


def _ns(tmp_path, group=(3,), **over):
    g = {"__name__": "cell"}
    exec("import os, time\n" + _section("# ---------- Config", "GIT_ENV = ").replace(
        "SHARD_IDS = []", f"SHARD_IDS = {list(group)!r}"), g)
    g.update(json=json, os=os, shutil=shutil, time=time, types=types, sys=__import__("sys"), abort=_abort,
             print=lambda *a, **k: None, BIG=os.path.join(str(tmp_path), "big"), T0=time.time(), SCE_DIR=".", GIT_ENV={})
    exec(_section("def paths(", "def mask("), g)
    exec(_section("def verdict(", "SUMMARY = []"), g)
    g.update(over)
    return g


def _quality(status="ok", freeze="match", planned=24, unchanged=True, tpv="3.12.13"):
    return {"versions": {"tool_python_version": tpv}, "freeze_check": {"status": freeze}, "inputs_unchanged": unchanged,
            "planned_runs": planned, "coverage": {"artifact_states": {"BASELINE_LSP": {"complete": ["r"]}}},
            "runs": {f"r{i}": {"checks": {"A1": {"status": "ok"}, "A2": {"status": status}}} for i in range(planned)}}


def test_config_and_paths():
    g = _ns("/tmp/x")
    assert g["EVAL_COMMIT"] == g["MAIN_CODE_COMMIT"] == "394b44f39ad291c37b35affcb9de7396954092dc"
    assert g["PYTHON_PINNED"] == "3.12.13" and g["UV_PINNED"] == "0.13.10" and g["TOOL_PYTHON"] == "3.12"
    assert g["SHARD_LIMIT_H"] == g["DEADLINE_H"] + 0.5 == 3.5
    for k in range(1, 9):
        p = g["paths"](k)
        assert p["STAGE"] == f"breadth_shard{k}" and p["SHARD"] == str(k)
        assert p["OUT_PATH"] == f"reports/r4/breadth_shard{k}_quality"


@pytest.mark.parametrize("group", [[], [0], [9], [1, 1]])
def test_a_bad_group_is_refused(group):
    g = {"__name__": "cell"}
    exec("import os, time\n" + _section("# ---------- Config", "GIT_ENV = ").replace("SHARD_IDS = []",
                                                                                     f"SHARD_IDS = {group!r}"), g)
    g.update(abort=_abort, print=lambda *a, **k: None)
    with pytest.raises(Abort, match="set SHARD_IDS"):
        exec(_section("if not SHARD_IDS", 'print("[setup] GitHub token"'), g)


def test_verdict(tmp_path):
    g = _ns(tmp_path)
    for q, rc, problems, want in [(_quality(), 0, [], []),
                                  (_quality(status="skipped"), 0, [], ["skipped (deadline)"]),
                                  (_quality(freeze="DEVIATION"), 0, [], ["freeze check DEVIATION"]),
                                  (_quality(planned=23), 0, [], ["planned runs 23"]),
                                  (_quality(unchanged=False), 0, [], ["inputs changed"]),
                                  (_quality(), 0, ["x"], ["runtime mismatch"]),
                                  (None, 1, [], ["exit status 1", "no readable quality.json"])]:
        out = tmp_path / f"v{len(os.listdir(tmp_path))}"
        out.mkdir()
        if q is not None:
            json.dump(q, open(out / "quality.json", "w"))
        incomplete, statuses, _ = g["verdict"](str(out), rc, problems)
        assert len(incomplete) == len(want) and all(any(w in x for x in incomplete) for w in want), incomplete
        if not want:
            assert statuses == {"ok": 48}


def _shard_ns(tmp_path, ready=True, earlier=None, quality=None, verify_sha="abc", left_h=None, eval_rc=0):
    calls = {"push": [], "push_stopped": [], "evaluator": 0}
    g = _ns(tmp_path)
    out_dir = g["paths"](3)["OUT"]
    prev_dir = g["paths"](3)["PREV"]

    def run(cmd, cwd=None, **kw):
        if isinstance(cmd, str) and "_quality |" in cmd:     # the earlier evaluation, extracted
            os.makedirs(prev_dir, exist_ok=True)
            json.dump(earlier, open(os.path.join(prev_dir, "cell_run.json"), "w"))
        return types.SimpleNamespace(returncode=0, stdout="")

    def evaluator(cmd, **kw):
        calls["evaluator"] += 1
        json.dump(quality if quality is not None else _quality(), open(os.path.join(out_dir, "quality.json"), "w"))
        return types.SimpleNamespace(returncode=eval_rc)

    g.update(run=run, rev=lambda spec: "c0ffee" if (earlier is not None or "_quality" not in spec) else "",
             show=lambda spec: json.dumps(earlier).encode() if earlier is not None else None,
             shard_ready=lambda k: ([f"t__A__{i}" for i in range(24)], [] if ready else ["progress 3/24"]),
             TASK_BY_ID={"t": {"repo": "r"}}, doc={"repo_urls": {"r": "u"}}, quality_tree="q", TOOLS={},
             MAX_FILES=12, MYPY=False, FREEZE_BEFORE={"status": "match"}, env={},
             PY_RUNTIME={"python_executable_sha256": "abc", "ok": True},
             pyruntime=types.SimpleNamespace(verify=lambda d, e: {"python_executable_sha256": verify_sha}),
             subprocess=types.SimpleNamespace(run=evaluator, TimeoutExpired=TimeoutError),
             push=lambda out, path, msg, k: calls["push"].append(path) or True,
             push_stopped=lambda k, problems, stopped: calls["push_stopped"].append((k, problems)) or True)
    os.makedirs(f"{g['BIG']}/repos/r/.git", exist_ok=True)
    if left_h is not None:
        g["T0"] = time.time() - (g["SESSION_HOURS"] - left_h) * 3600
    return g, calls, out_dir


def test_a_shard_not_ready_is_skipped_without_a_push(tmp_path):
    g, calls, _ = _shard_ns(tmp_path, ready=False)
    line = g["evaluate_shard"](3)
    assert line["status"] == "skipped: not ready" and calls == {"push": [], "push_stopped": [], "evaluator": 0}


def test_a_complete_evaluation_is_never_repeated(tmp_path):
    g, calls, _ = _shard_ns(tmp_path, earlier={"evaluation_complete": True, "results_commit": "r"})
    line = g["evaluate_shard"](3)
    assert line["status"] == "skipped: already complete" and not calls["evaluator"] and not calls["push"]


def test_no_shard_starts_without_time_to_finish(tmp_path):
    g, calls, _ = _shard_ns(tmp_path, left_h=3.0)
    assert g["evaluate_shard"](3)["status"] == "not started: session time" and not calls["evaluator"]


def test_a_runtime_change_before_a_shard_stops_it(tmp_path):
    g, calls, _ = _shard_ns(tmp_path, verify_sha="other")
    line = g["evaluate_shard"](3)
    assert line["status"] == "STOPPED: Python runtime" and line["stop_group"]
    assert calls["push_stopped"] and not calls["evaluator"]


def test_a_shard_evaluated_completely(tmp_path):
    g, calls, out = _shard_ns(tmp_path)
    line = g["evaluate_shard"](3)
    rec = json.load(open(os.path.join(out, "cell_run.json")))
    assert line["status"] == "evaluated: complete" and calls["evaluator"] == 1
    assert calls["push"] == ["reports/r4/breadth_shard3_quality"]
    assert rec["evaluation_complete"] is True and rec["group"] == [3] and len(rec["planned_runs"]) == 24
    assert rec["python_runtime_after"]["ok"] and rec["check_status"] == {"ok": 48}


def test_an_incomplete_shard_keeps_the_earlier_attempt(tmp_path):
    g, calls, out = _shard_ns(tmp_path, earlier={"evaluation_complete": False, "incomplete_reasons": ["deadline"]},
                              quality=_quality(status="skipped"))
    line = g["evaluate_shard"](3)
    assert line["status"] == "evaluated: INCOMPLETE" and calls["push"]
    assert os.path.exists(os.path.join(out, "previous_attempts", "1", "cell_run.json"))
    assert json.load(open(os.path.join(out, "cell_run.json")))["evaluation_complete"] is False


def _loop(tmp_path, lines, group):
    g = _ns(tmp_path, group=group)
    it = iter(lines)
    g["evaluate_shard"] = lambda k: dict(next(it), shard=k)
    exec(_section("SUMMARY = []", "print(f\"\\n{'=' * 64}\\nQuality"), g)
    return [(x["shard"], x["status"]) for x in g["SUMMARY"]]


def test_the_group_stops_after_a_runtime_stop_or_without_time():
    got = _loop("/tmp/x", [{"status": "evaluated: complete"}, {"status": "STOPPED: Python runtime", "stop_group": True}],
                [1, 3, 4])
    assert got == [(1, "evaluated: complete"), (3, "STOPPED: Python runtime"),
                   (4, "not started: the group stopped (Python runtime)")]
    got = _loop("/tmp/x", [{"status": "not started: session time"}], [5, 6])
    assert got == [(5, "not started: session time"), (6, "not started: session time")]
    got = _loop("/tmp/x", [{"status": "skipped: not ready"}, {"status": "evaluated: complete"}], [2, 7])
    assert got == [(2, "skipped: not ready"), (7, "evaluated: complete")]
