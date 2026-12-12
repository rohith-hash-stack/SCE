"""breadth/main_preflight.py on the repository's own task file, freeze package and main cell (no agent, no model)."""
import json
import os

from harness.experiments.r4.breadth import main_preflight as mp

SRC = open(mp.CELL).read()
DOC = json.load(open(mp.TASKS))
PKG = json.load(open(mp.PACKAGE))
RT = {"python_executable": "/x/py/cpython-3.12.13-linux-x86_64-gnu/bin/python3.12",
      "sys_version": "3.12.13 (main, ...) [Clang]"}
REC = {"python_executable_version": "3.12.13", "python": RT["sys_version"],
       "python_base_executable": RT["python_executable"]}


def test_task_file_and_shards():
    p, info = mp.check_tasks(DOC, PKG)
    assert p == []
    assert info["answer_keys_checked"] == 32 and info["first_arm_total"] == {"BASELINE_LSP": 48, "PRISM_GW_C": 48}
    assert all(s["ok"] and s["runs"] == 24 for s in info["shards"].values()) and len(info["shards"]) == 8


def test_cell_configuration_matches_the_package():
    g = mp.cell_config(SRC)
    p, info = mp.check_cell_config(g, PKG)
    assert p == []
    assert info["config_sha256_unpinned"] == PKG["main_cell"]["config_sha256_unpinned"]
    assert info["config_sha256_without_code"] == PKG["main_cell"]["config_sha256_without_code"]
    if info["pinned"]:
        assert info["config_sha256"] == PKG["main_cell"]["config_sha256_pinned"]


def test_a_pin_that_changes_more_than_the_pin_is_refused():
    g = mp.cell_config(SRC.replace('TURN_CAP = 60', 'TURN_CAP = 61'))
    assert any("TURN_CAP" in x for x in mp.check_cell_config(g, PKG)[0])
    bad = dict(mp.cell_config(SRC), CODE_COMMIT="0" * 40)
    assert mp.check_pin(bad)


def test_the_cell_builds_every_shard_as_planned():
    p, res = mp.run_cell_shards(SRC, mp.cell_config(SRC), DOC)
    assert p == [] and sorted(res) == [str(k) for k in range(1, 9)]
    assert all(r["matches_plan"] and r["blocks"] == 12 for r in res.values())


def test_order_of_operations_and_stopped_notes():
    p, pos = mp.check_order(SRC)
    assert p == [] and pos["stops_without_a_pushed_note"] == []


def test_resume_never_repeats_a_finished_run():
    p, res = mp.simulate_resume(SRC, mp.cell_config(SRC), DOC, REC, RT)
    assert p == [] and res["duplicates"] == 0 and res["started_in_plan_order"]
    assert res["first_session"] == {"started": 5, "rc": 3, "done": 5} and res["resume"]["done"] == 24


def test_stop_writes_and_pushes_a_note(tmp_path):
    pushed = []

    def abort(msg):
        raise mp.Stop(msg)
    g = dict(os=os, json=json, time=__import__("time"), OUT=str(tmp_path), SHARD_ID=3, STAGE="s", CODE_COMMIT="c",
             push_results=lambda m: pushed.append(m), abort=abort)
    exec(mp._section(SRC, "def stop(", 'print("\\n[setup] GitHub token"'), g)
    try:
        g["stop"]("the task file is not the frozen one")
        raise AssertionError("stop() returned")
    except mp.Stop:
        pass
    note = json.load(open(tmp_path / "STOPPED.json"))
    assert note["shard"] == 3 and "task file" in note["stopped"] and len(pushed) == 1 and "STOPPED" in pushed[0]
