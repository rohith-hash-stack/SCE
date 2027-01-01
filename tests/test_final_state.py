"""The final-state record (`harness/experiments/r4/final_state.py`): what a run leaves behind, rebuilt from its patches."""
import json
import os
import subprocess

import pytest

from harness.experiments.r3.runner import snapshot_tree
from harness.experiments.r4.final_state import SUBDIR, environment, reconstruct, record, record_or_note, restore, verify


def _git(cwd, *args):
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


@pytest.fixture
def repo(tmp_path):
    r = tmp_path / "clone"
    r.mkdir()
    _git(r, "init", "-q")
    _git(r, "config", "user.email", "t@t")
    _git(r, "config", "user.name", "t")
    (r / "a.py").write_text("def f():\n    return 1\n")
    (r / "gone.py").write_text("x = 1\n")
    (r / "tool.sh").write_text("echo hi\n")
    (r / ".gitignore").write_text("*.log\nbuild/\n")
    _git(r, "add", "-A")
    _git(r, "commit", "-qm", "parent")
    return r


def _worktree(repo, path, rev):
    _git(repo, "worktree", "add", "-q", "--detach", str(path), rev)
    return path


def _start(work):
    """The start state: a start patch, a set-up file that is not ignored, and one that is."""
    (work / "a.py").write_text("def f():\n    return 2\n")
    (work / "setup_made.cfg").write_text("[x]\n")
    (work / "run.log").write_text("ignored\n")
    return snapshot_tree(str(work))


def _agent(work):
    """Every kind of change a run can make."""
    (work / "a.py").write_text("def g():\n    return 2\n")
    (work / "new" ).mkdir()
    (work / "new" / "b.py").write_text("from a import g\n")
    (work / "gone.py").unlink()
    (work / "blob.bin").write_bytes(bytes(range(256)) * 4)
    (work / "latin.py").write_bytes("s = 'caf\xe9'\n".encode("latin-1"))
    os.chmod(work / "tool.sh", 0o755)
    (work / "build").mkdir()
    (work / "build" / "out.txt").write_text("ignored\n")
    (work / ".r3-progress").write_text("harness file\n")


def test_every_kind_of_change_is_rebuilt_to_the_same_trees(repo, tmp_path):
    parent = _git(repo, "rev-parse", "HEAD")
    work = _worktree(repo, tmp_path / "w", parent)
    start = _start(work)
    _agent(work)
    out = tmp_path / "out"
    task = {"id": "t1", "parent": parent}
    rec = record(str(work), str(out), "t1__BASELINE_LSP__1", task, "BASELINE_LSP", 1, start)
    assert rec["start_tree"] == start and rec["final_tree"] == snapshot_tree(str(work))
    assert rec["final_files"] == ["a.py", "blob.bin", "gone.py", "latin.py", "new/b.py", "tool.sh"]
    saved = json.load(open(out / SUBDIR / "t1__BASELINE_LSP__1.final.json"))
    assert saved == rec and saved["format"] == 1
    res = reconstruct(str(repo), str(out), rec, str(tmp_path / "r"))
    assert res == {"run": "t1__BASELINE_LSP__1", "start_patch_sha_ok": True, "final_patch_sha_ok": True,
                   "start_tree_ok": True, "final_tree_ok": True, "ok": True}
    assert (tmp_path / "r" / "blob.bin").read_bytes() == bytes(range(256)) * 4
    assert os.access(tmp_path / "r" / "tool.sh", os.X_OK)
    assert not (tmp_path / "r" / "gone.py").exists()


def test_the_record_changes_nothing_in_the_worktree(repo, tmp_path):
    parent = _git(repo, "rev-parse", "HEAD")
    work = _worktree(repo, tmp_path / "w", parent)
    start = _start(work)
    _agent(work)
    before = (_git(work, "status", "--porcelain", "--untracked-files=all", "--ignored"), snapshot_tree(str(work)),
              _git(work, "write-tree"))
    record(str(work), str(tmp_path / "out"), "r", {"id": "t", "parent": parent}, "PRISM_GW_C", 1, start)
    after = (_git(work, "status", "--porcelain", "--untracked-files=all", "--ignored"), snapshot_tree(str(work)),
             _git(work, "write-tree"))
    assert before == after


def test_a_run_that_changes_nothing_has_an_empty_final_patch(repo, tmp_path):
    parent = _git(repo, "rev-parse", "HEAD")
    work = _worktree(repo, tmp_path / "w", parent)
    start = _start(work)
    rec = record(str(work), str(tmp_path / "out"), "e", {"id": "t", "parent": parent}, "BASELINE_LSP", 1, start)
    assert rec["final_tree"] == rec["start_tree"] and rec["final_patch"]["bytes"] == 0 and rec["final_files"] == []
    assert reconstruct(str(repo), str(tmp_path / "out"), rec, str(tmp_path / "r"))["ok"]


def test_a_changed_patch_fails_verification(repo, tmp_path):
    parent = _git(repo, "rev-parse", "HEAD")
    work = _worktree(repo, tmp_path / "w", parent)
    start = _start(work)
    (work / "a.py").write_text("def h():\n    return 3\n")
    out = tmp_path / "out"
    rec = record(str(work), str(out), "x", {"id": "t", "parent": parent}, "BASELINE_LSP", 1, start)
    p = out / SUBDIR / "x.final.patch"
    p.write_text(p.read_text().replace("return 3", "return 4"))
    res = reconstruct(str(repo), str(out), rec, str(tmp_path / "r"))
    assert not res["ok"] and not res["final_patch_sha_ok"] and not res["final_tree_ok"]
    assert res["start_tree_ok"]


def test_verify_checks_every_record_in_a_folder(repo, tmp_path):
    parent = _git(repo, "rev-parse", "HEAD")
    out = tmp_path / "out"
    for i in range(2):
        work = _worktree(repo, tmp_path / f"w{i}", parent)
        start = _start(work)
        (work / "a.py").write_text(f"def f{i}():\n    return {i}\n")
        record(str(work), str(out), f"t__BASELINE_LSP__{i}", {"id": "t", "parent": parent}, "BASELINE_LSP", i, start)
    res = verify(str(out), {"repo": str(repo)})
    assert [r["run"] for r in res] == ["t__BASELINE_LSP__0", "t__BASELINE_LSP__1"] and all(r["ok"] for r in res)


def test_a_failed_record_is_noted_and_never_raises(repo, tmp_path):
    parent = _git(repo, "rev-parse", "HEAD")
    work = _worktree(repo, tmp_path / "w", parent)
    start = _start(work)
    out = tmp_path / "out"
    record_or_note(str(work), str(out), "bad", {"id": "t", "parent": "0" * 40}, "BASELINE_LSP", 1, start)
    err = json.load(open(out / SUBDIR / "bad.error.json"))
    assert err["run"] == "bad" and [e["part"] for e in err["errors"]] == ["final_state"]
    assert "CalledProcessError" in err["errors"][0]["error"]
    assert not (out / SUBDIR / "bad.final.json").exists()


def test_compare_ignores_timings_and_scratch_names_but_nothing_else(tmp_path):
    from harness.experiments.r4.final_state import compare
    a, b = tmp_path / "a", tmp_path / "b"
    a.mkdir(), b.mkdir()
    (a / SUBDIR).mkdir()
    run = {"run": "t__BASELINE_LSP__1", "outcome": "resolved", "seconds": 12.5, "turns": 4,
           "score": {"tests": {"/tmp/x/r3run_abc123xy/w/t.py::a": "passed"}}}
    (a / "t__BASELINE_LSP__1.score.json").write_text(json.dumps(run))
    (b / "t__BASELINE_LSP__1.score.json").write_text(json.dumps(
        {**run, "seconds": 99.0, "score": {"tests": {"/tmp/x/r3run_zz9876qq/w/t.py::a": "passed"}}}))
    (a / "t__BASELINE_LSP__1.jsonl").write_text(json.dumps({"turn": 1, "model_seconds": 1.0, "tool": "done"}) + "\n")
    (b / "t__BASELINE_LSP__1.jsonl").write_text(json.dumps({"turn": 1, "model_seconds": 3.0, "tool": "done"}) + "\n")
    rep = compare(str(a), str(b))
    assert rep["files"] == 2 and rep["equal"] == 2 and not rep["only_on_one_side"]
    (b / "t__BASELINE_LSP__1.score.json").write_text(json.dumps({**run, "outcome": "unresolved"}))
    (b / "t__BASELINE_LSP__1.jsonl").write_text(json.dumps({"turn": 1, "model_seconds": 1.0, "tool": "edit_file"}) + "\n")
    rep = compare(str(a), str(b))
    assert rep["equal"] == 0 and len(rep["different"]) == 2


def test_restore_makes_a_fresh_start_the_recorded_final_state(repo, tmp_path):
    parent = _git(repo, "rev-parse", "HEAD")
    work = _worktree(repo, tmp_path / "w", parent)
    start = _start(work)
    _agent(work)
    out = tmp_path / "out"
    rec = record(str(work), str(out), "r", {"id": "t", "parent": parent}, "PRISM_GW_C", 1, start,
                 post_loop={"edit_fixes": 2, "history": {"answers": 3}})
    assert json.load(open(out / SUBDIR / "r.final.json"))["post_loop"] == {"edit_fixes": 2, "history": {"answers": 3}}
    assert not list((out / SUBDIR).glob("*.tmp"))                # written whole
    fresh = _worktree(repo, tmp_path / "fresh", parent)
    assert _start(fresh) == start
    restore(str(fresh), str(out), rec, start)
    assert snapshot_tree(str(fresh)) == rec["final_tree"]


def test_restore_refuses_a_wrong_start_or_a_changed_patch(repo, tmp_path):
    parent = _git(repo, "rev-parse", "HEAD")
    work = _worktree(repo, tmp_path / "w", parent)
    start = _start(work)
    (work / "a.py").write_text("def h():\n    return 3\n")
    out = tmp_path / "out"
    rec = record(str(work), str(out), "r", {"id": "t", "parent": parent}, "BASELINE_LSP", 1, start)
    fresh = _worktree(repo, tmp_path / "fresh", parent)            # the start patch not applied: a wrong start
    with pytest.raises(RuntimeError, match="start tree"):
        restore(str(fresh), str(out), rec, snapshot_tree(str(fresh)))
    p = out / SUBDIR / "r.final.patch"
    p.write_text(p.read_text().replace("return 3", "return 4"))
    fresh2 = _worktree(repo, tmp_path / "fresh2", parent)
    with pytest.raises(RuntimeError, match="final patch"):
        restore(str(fresh2), str(out), rec, _start(fresh2))


def test_the_environment_record(tmp_path):
    import sys

    class Env:
        py, python_version, strategy = sys.executable, "3.11", "uv.lock"
        d = {"python_spec": ">=3.10"}
        log = [{"step": "venv 3.11", "rc": 0, "seconds": 1.0, "tail": "x" * 50}]
    e = environment(Env(), str(tmp_path))
    assert e["python_executable_version"] == ".".join(map(str, sys.version_info[:3]))
    assert e["uv"] and e["uv"].startswith("uv ")
    assert e["install_strategy"] == "uv.lock" and e["install_steps"] == [{"step": "venv 3.11", "rc": 0}]
    assert e["python_requested"] == "3.11" and e["python_spec"] == ">=3.10" and e["platform"]["machine"]
    assert e["freeze_sha256"] is None or len(e["freeze_sha256"]) == 64
    assert not any(ln.startswith("-e ") for ln in (e["freeze"] or "").splitlines())


def test_the_freeze_hash_leaves_out_the_runs_own_checkout(tmp_path, monkeypatch):
    """Two runs from one start differ only in their scratch path: their hash must be the same."""
    import subprocess as sp
    from harness.experiments.r4 import final_state

    def fake(work):
        def run(cmd, **kw):
            text = f"-e file://{work}\nattrs==23.2.0\npytest==8.3.3\n" if cmd[:3] == ["uv", "pip", "freeze"] else "x"
            return sp.CompletedProcess(cmd, 0, stdout=text, stderr="")
        return run

    class Env:
        py, log = "/bin/python", []
    shas = []
    for name in ("r3run_aaaa1111", "r3run_bbbb2222"):
        work = str(tmp_path / name / "work")
        os.makedirs(work)
        monkeypatch.setattr(final_state.subprocess, "run", fake(work))
        e = environment(Env(), work)
        assert e["editable"] == ["-e file://<worktree>"] and e["freeze"] == "attrs==23.2.0\npytest==8.3.3"
        shas.append(e["freeze_sha256"])
    assert shas[0] == shas[1]


def test_the_environment_and_final_state_records_fail_independently(repo, tmp_path):
    parent = _git(repo, "rev-parse", "HEAD")
    work = _worktree(repo, tmp_path / "w", parent)
    start = _start(work)
    out = tmp_path / "out"

    class Broken:
        @property
        def py(self):
            raise OSError("no python")
    record_or_note(str(work), str(out), "x", {"id": "t", "parent": parent}, "BASELINE_LSP", 1, start, env=Broken())
    assert (out / SUBDIR / "x.final.json").exists()                # the final state recorded all the same
    err = json.load(open(out / SUBDIR / "x.error.json"))
    assert [e["part"] for e in err["errors"]] == ["environment"]
