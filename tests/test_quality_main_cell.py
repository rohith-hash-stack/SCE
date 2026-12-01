"""kaggle/r4_quality_eval_cell.py, the main-study quality cell: its own code executed with git, GitHub and the evaluator
stubbed. The earlier-evaluation gate (a complete evaluation is never repeated; an incomplete one is kept) and the
completeness verdict written to cell_run.json. No network, no uv, no evaluation."""
import json
import os
import shutil
import types

import pytest

CELL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "kaggle", "r4_quality_eval_cell.py")
SRC = open(CELL).read()


def _section(start, end):
    i = SRC.index(start)
    return SRC[i:SRC.index(end, i)]


def _config(k=3, **over):
    g = {"__name__": "cell"}
    exec("import os, time\n" + _section("# ---------- Config", "GIT_ENV = ").replace("SHARD_ID = None",
                                                                                     f"SHARD_ID = {k}"), g)
    g.update(over)
    return g


class Abort(Exception):
    pass


def _abort(msg):
    raise Abort(msg)


def test_config_derives_every_shard():
    for k in range(1, 9):
        g = _config(k)
        assert g["STAGE"] == f"breadth_shard{k}" and g["SHARD"] == str(k)
        assert g["OUT_PATH"] == f"reports/r4/breadth_shard{k}_quality"
        assert g["TASKS"] == "harness/experiments/r4/breadth/tasks.json"
        assert g["GOLD"] == "harness/experiments/r4/breadth/gold"
    g = _config()
    assert g["EVAL_COMMIT"] == g["MAIN_CODE_COMMIT"] == "394b44f39ad291c37b35affcb9de7396954092dc"
    assert g["PYTHON_PINNED"] == "3.12.13" and g["UV_PINNED"] == "0.13.10" and g["TOOL_PYTHON"] == "3.12"


def _earlier_gate(tmp_path, earlier):
    sect = _section('print(f"[check] an earlier quality evaluation', 'print(f"[setup] the results to evaluate')
    extracted = []

    def run(cmd, cwd=None, **kw):
        extracted.append(cmd)
        os.makedirs(g["PREV"], exist_ok=True)
        json.dump(earlier, open(os.path.join(g["PREV"], "cell_run.json"), "w"))
        return types.SimpleNamespace(returncode=0, stdout="")
    g = _config(PREV=str(tmp_path / "prev"))
    g.update(json=json, os=os, shutil=shutil, print=lambda *a, **k: None, abort=_abort, run=run, SCE_DIR=".",
             show=lambda spec: json.dumps(earlier).encode() if earlier is not None else None,
             rev=lambda spec: "x" if earlier is not None else "")
    exec(sect, g)
    return g, extracted


def test_a_complete_evaluation_is_never_repeated(tmp_path):
    with pytest.raises(Abort, match="already holds a complete evaluation"):
        _earlier_gate(tmp_path, {"evaluation_complete": True, "results_commit": "r", "eval_commit": "e"})


def test_an_incomplete_evaluation_is_kept_and_none_is_fine(tmp_path):
    g, extracted = _earlier_gate(tmp_path, {"evaluation_complete": False, "incomplete_reasons": ["deadline"]})
    assert extracted and os.path.isdir(g["PREV"])
    g, extracted = _earlier_gate(tmp_path / "b", None)
    assert not extracted and not os.path.isdir(g["PREV"])


def _verdict(tmp_path, quality, rc=0, runs=24, prev=False):
    """The cell's post-evaluation section, from the evaluation's return to cell_run.json."""
    out = tmp_path / "out"
    out.mkdir(parents=True)
    if quality is not None:
        json.dump(quality, open(out / "quality.json", "w"))
    sect = _section("PY_RUNTIME_AFTER, incomplete = None, []", 'print(f"[push] {OUT_PATH}"')
    sect = sect.replace("r = subprocess.run(cmd, cwd=SCE_DIR, env=env, timeout=int(DEADLINE_H * 3600) + 1800)",
                        f"r = types.SimpleNamespace(returncode={rc})")
    if prev:
        (tmp_path / "prev" / "previous_attempts" / "1").mkdir(parents=True)
        (tmp_path / "prev" / "cell_run.json").write_text("{}")
    rt = {"python_executable_sha256": "abc", "ok": True}
    g = _config(RUNS_PER_SHARD=runs, OUT=str(out), PREV=str(tmp_path / "prev"), PENDING_STOP=[], PY_RUNTIME=rt,
                env={}, quality_tree="t", results_commit="r", TOOLS={}, MAX_FILES=12, MYPY=False, FREEZE_BEFORE={},
                PLANNED=[], cmd=[], t=0, T0=0, rc="not run")
    g.update(json=json, os=os, shutil=shutil, types=types, subprocess=None, sys=__import__("sys"),
             time=__import__("time"), print=lambda *a, **k: None,
             pyruntime=types.SimpleNamespace(verify=lambda d, e: {"python_executable_sha256": "abc"}))
    exec(sect, g)
    return json.load(open(out / "cell_run.json")), out


def _quality(status="ok", freeze="match", planned=24, unchanged=True, tpv="3.12.13"):
    return {"versions": {"tool_python_version": tpv}, "freeze_check": {"status": freeze}, "inputs_unchanged": unchanged,
            "planned_runs": planned, "coverage": {"artifact_states": {"complete": planned}},
            "runs": {f"r{i}": {"checks": {"A1": {"status": "ok"}, "A2": {"status": status}}} for i in range(planned)}}


def test_a_complete_evaluation(tmp_path):
    rec, _ = _verdict(tmp_path, _quality())
    assert rec["evaluation_complete"] is True and rec["incomplete_reasons"] == []
    assert rec["check_status"] == {"ok": 48} and rec["python_runtime_after"]["ok"]


@pytest.mark.parametrize("kw, reason", [({"status": "skipped"}, "skipped (deadline)"),
                                        ({"freeze": "DEVIATION"}, "freeze check DEVIATION"),
                                        ({"planned": 23}, "planned runs 23"),
                                        ({"unchanged": False}, "inputs changed"),
                                        ({"tpv": "3.12.3"}, "runtime mismatch")])
def test_an_incomplete_evaluation_is_marked(tmp_path, kw, reason):
    rec, out = _verdict(tmp_path, _quality(**kw))
    assert rec["evaluation_complete"] is False and any(reason in x for x in rec["incomplete_reasons"])
    if reason == "runtime mismatch":
        assert (out / "RUNTIME_MISMATCH.json").exists()


def test_an_evaluator_failure_is_marked(tmp_path):
    rec, _ = _verdict(tmp_path, None, rc=1)
    assert rec["evaluation_complete"] is False
    assert any("exit status 1" in x for x in rec["incomplete_reasons"])
    assert any("no readable quality.json" in x for x in rec["incomplete_reasons"])


def test_an_earlier_attempt_is_carried_into_the_new_folder(tmp_path):
    rec, out = _verdict(tmp_path, _quality(), prev=True)
    assert (out / "previous_attempts" / "1").is_dir() and (out / "previous_attempts" / "2" / "cell_run.json").exists()
