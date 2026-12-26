"""The breadth study's main-study run plan (`breadth/main_shards.py`), on the frozen task file."""
import copy
import json
import os

from harness.experiments.r4.breadth import main_shards as ms

TASKS = os.path.join(os.path.dirname(ms.__file__), "tasks.json")


def _doc():
    return json.load(open(TASKS))


def test_plan_is_192_runs_in_8_shards_of_one_task_per_family():
    doc = ms.build(_doc())
    assert ms.verify(doc) == [] and doc["expected_runs"] == 192 and len(doc["shards"]) == 8
    fam = {t["id"]: t["family"] for t in doc["tasks"]}
    for runs in doc["shards"].values():
        assert len(runs) == 24 and sorted(fam[t] for t in {r[0] for r in runs}) == sorted(ms.FAMILIES)


def test_shard_k_takes_the_kth_task_of_each_family():
    doc = ms.build(_doc())
    by = {f: [t["id"] for t in doc["tasks"] if t["family"] == f] for f in ms.FAMILIES}
    for k in range(8):
        assert [r[0] for r in doc["shards"][str(k + 1)][::6]] == [by[f][k] for f in ms.FAMILIES]


def test_blocks_alternate_the_first_arm():
    runs = ms.build(_doc())["shards"]["1"]
    firsts = [runs[i][2] for i in range(0, 24, 2)]
    assert firsts == ["BASELINE_LSP", "PRISM_GW_C"] * 6
    assert [runs[i][1] for i in range(0, 24, 2)] == [401, 402, 403] * 4


def test_the_task_list_is_untouched_and_the_plan_is_deterministic():
    doc = _doc()
    a, b = ms.build(copy.deepcopy(doc)), ms.build(copy.deepcopy(doc))
    assert a["tasks"] == doc["tasks"] and ms.list_sha(a["tasks"]) == doc["tasks_sha256"]
    assert json.dumps(a, indent=1) == json.dumps(b, indent=1)


def test_verify_catches_a_missing_or_duplicated_run():
    doc = ms.build(_doc())
    doc["shards"]["3"][5] = doc["shards"]["3"][4]
    assert ms.verify(doc)
