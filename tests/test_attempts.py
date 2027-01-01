"""Earlier attempts kept, and the resume rule (`harness/experiments/r3/attempts.py`, used by `runner.run_task`)."""
import json
import os

import pytest

from harness.experiments.r3.attempts import ResumeError, prepare, run_files

RUN = "t__PRISM_GW_C__1"


def _write(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as fh:
        fh.write(obj if isinstance(obj, str) else json.dumps(obj))


def test_nothing_left_is_a_fresh_start(tmp_path):
    assert prepare(str(tmp_path), RUN) == {"kind": "fresh"}
    assert not (tmp_path / "attempts").exists()


def test_an_attempt_that_died_in_its_loop_is_moved_and_the_run_starts_again(tmp_path):
    out = str(tmp_path)
    _write(f"{out}/{RUN}.jsonl", '{"turn": 1}\n')
    _write(f"{out}/{RUN}.error.json", {"run": RUN, "stage": "loop", "error": "boom"})
    _write(f"{out}/final_state/{RUN}.error.json", {"run": RUN, "errors": []})
    start = prepare(out, RUN)
    assert start["kind"] == "fresh" and start["kept"].endswith(f"attempts/{RUN}.1")
    assert run_files(out, RUN) == []                              # nothing of the old attempt left in place
    att = json.load(open(f"{start['kept']}/attempt.json"))
    assert att["kind"] == "rerun" and att["reason"] == "loop" and att["moved"]
    assert sorted(att["files"]) == sorted([f"{RUN}.jsonl", f"{RUN}.error.json", f"final_state/{RUN}.error.json"])
    assert open(f"{start['kept']}/{RUN}.jsonl").read() == '{"turn": 1}\n'


def test_a_run_cut_off_with_no_error_record_is_kept_as_cut_off(tmp_path):
    out = str(tmp_path)
    _write(f"{out}/{RUN}.jsonl", '{"turn": 1}\n')
    start = prepare(out, RUN)
    assert json.load(open(f"{start['kept']}/attempt.json"))["reason"] == "no summary and no error record: cut off"


def test_attempts_are_numbered_up_and_never_overwritten(tmp_path):
    out = str(tmp_path)
    for i in (1, 2, 3):
        _write(f"{out}/{RUN}.jsonl", f'{{"turn": {i}}}\n')
        assert prepare(out, RUN)["kept"].endswith(f"{RUN}.{i}")
    assert [open(f"{out}/attempts/{RUN}.{i}/{RUN}.jsonl").read() for i in (1, 2, 3)] == \
        ['{"turn": 1}\n', '{"turn": 2}\n', '{"turn": 3}\n']


def test_a_finished_loop_with_its_record_is_resumed_and_its_files_are_copied(tmp_path):
    out = str(tmp_path)
    rec = {"run": RUN, "start_tree": "a", "final_tree": "b"}
    _write(f"{out}/{RUN}.jsonl", '{"turn": 1}\n')
    _write(f"{out}/{RUN}.json", {"run": RUN, "end": "done"})
    _write(f"{out}/{RUN}.error.json", {"run": RUN, "stage": "scoring", "error": "boom"})
    _write(f"{out}/final_state/{RUN}.final.json", rec)
    start = prepare(out, RUN)
    assert start["kind"] == "resume" and start["record"] == rec
    assert os.path.exists(f"{out}/{RUN}.json") and os.path.exists(f"{out}/final_state/{RUN}.final.json")
    att = json.load(open(f"{start['kept']}/attempt.json"))
    assert att["kind"] == "resume" and att["reason"] == "scoring" and not att["moved"]
    assert os.path.exists(f"{start['kept']}/{RUN}.error.json")


@pytest.mark.parametrize("record_error", [False, True])
def test_a_finished_loop_without_its_record_is_refused_never_scored(tmp_path, record_error):
    out = str(tmp_path)
    _write(f"{out}/{RUN}.jsonl", '{"turn": 1}\n')
    _write(f"{out}/{RUN}.json", {"run": RUN, "end": "done"})
    if record_error:                                              # the record itself failed
        _write(f"{out}/final_state/{RUN}.error.json", {"run": RUN, "errors": [{"part": "final_state"}]})
    with pytest.raises(ResumeError, match="could only be scored on its start state"):
        prepare(out, RUN)
    kept = [d for d in os.listdir(f"{out}/attempts")]
    assert json.load(open(f"{out}/attempts/{kept[0]}/attempt.json"))["kind"] == "resume_refused"


def test_run_task_refuses_before_it_builds_anything(tmp_path):
    """The resume defect: a run whose loop finished, with no final-state record, must never reach scoring. run_task
    stops before it makes a worktree (the clone does not even exist here), writes why, and writes no score file."""
    from harness.experiments.r3.runner import run_task
    out = str(tmp_path / "out")
    _write(f"{out}/{RUN}.json", {"run": RUN, "end": "done", "turns": 5})
    _write(f"{out}/{RUN}.jsonl", '{"turn": 1, "tool": "edit_file"}\n')
    task = {"id": "t", "parent": "0" * 40, "repo": "r"}
    with pytest.raises(ResumeError):
        run_task(task, "PRISM_GW_C", 1, str(tmp_path / "no_such_clone"), out, str(tmp_path / "cache"), None, 60,
                 record_final=True)
    assert not os.path.exists(f"{out}/{RUN}.score.json")
    assert json.load(open(f"{out}/{RUN}.error.json"))["stage"] == "resume"
