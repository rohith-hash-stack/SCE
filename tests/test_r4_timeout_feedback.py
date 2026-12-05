"""R4 (harness version 2, every arm): a test run stopped by its timeout keeps stderr, names the test that was running
and shows where it was (pytest's own `faulthandler_timeout` and a tiny local plugin; no new dependency). Version 1's
output is unchanged (`docs/R1_R7_IMPLEMENTATION.md`, R4)."""
import os
import sys

import pytest

from harness.experiments.r3 import pybuild
from harness.experiments.r3.shared_tools import SharedTools

HANG = "import time\n\n\ndef test_fast():\n    assert True\n\n\ndef test_hangs():\n    time.sleep(60)\n"
OK = "def test_a():\n    assert True\n\n\ndef test_b():\n    assert 1 == 2\n"


def _env(tmp_path, feedback):
    e = pybuild.PyEnv(str(tmp_path), "HEAD", str(tmp_path), str(tmp_path / "cache"))
    e.py, e.env = sys.executable, dict(os.environ)
    e.timeout_feedback = feedback
    return e


@pytest.fixture
def short(monkeypatch):
    monkeypatch.setattr(pybuild, "TEST_TIMEOUT", 8)
    monkeypatch.setattr(pybuild, "FAULTHANDLER_SECONDS", 2)


def test_v1_timeout_is_unchanged(tmp_path, short):
    (tmp_path / "test_hang.py").write_text(HANG)
    r = _env(tmp_path, False).run_test("test_hang.py")
    assert r["rc"] == 124 and r["tail"].startswith("timeout after 8s")
    assert "running_test" not in r and "stack" not in r and "timeout" not in r


def test_v2_timeout_names_the_running_test_and_its_stack(tmp_path, short):
    (tmp_path / "test_hang.py").write_text(HANG)
    r = _env(tmp_path, True).run_test("test_hang.py")
    assert r["rc"] == 124 and r["timeout"] == 8
    assert r["running_test"] == "test_hang.py::test_hangs"
    assert r["stack"] is not None and "test_hang.py:9 in test_hangs" in r["stack"]
    assert "--- stderr" not in r["tail"]                                   # stderr is parsed, not dumped
    assert not (tmp_path / ".r3-running-test").exists()                    # the marker never stays in the tree


def test_v2_normal_run_is_unchanged(tmp_path):
    (tmp_path / "test_ok.py").write_text(OK)
    a = _env(tmp_path, False).run_test("test_ok.py")
    b = _env(tmp_path, True).run_test("test_ok.py")
    for k in ("passed", "failed", "skipped", "parsed", "tests"):
        assert a[k] == b[k]
    assert b["passed"] == 1 and b["failed"] == 1 and "running_test" not in b


def test_faulthandler_needs_pytest_5(tmp_path, monkeypatch):
    e = _env(tmp_path, True)
    e.pytest_version = "4.6"
    assert not e._faulthandler_ok()
    e.pytest_version = "8.3"
    assert e._faulthandler_ok()
    e.pytest_version = None
    assert e._faulthandler_ok() and e.pytest_version.split(".")[0].isdigit()   # this interpreter's pytest


def test_timeout_stack_keeps_repository_frames_innermost_last():
    work = "/w/repo"
    err = ("noise\nTimeout (0:02:00)!\nThread 0x1 (most recent call first):\n"
           '  File "/w/repo/src/pkg/serve.py", line 40 in wait\n'
           '  File "/w/repo/.venv/lib/python3.12/site-packages/x.py", line 9 in y\n'
           '  File "/w/repo/tests/test_s.py", line 12 in test_serve\n'
           '  File "/usr/lib/python3/pluggy/_hooks.py", line 3 in call\n'
           "Thread 0x2 (most recent call first):\n"
           '  File "/w/repo/other.py", line 1 in z\n')
    assert pybuild.timeout_stack(err, work) == "  tests/test_s.py:12 in test_serve\n  src/pkg/serve.py:40 in wait"
    assert pybuild.timeout_stack("nothing", work) is None


class _FakeEnv:
    def __init__(self, r):
        self.r = r

    def run_test(self, rel, ids=None):
        return self.r


def test_agent_sees_the_test_and_its_stack(tmp_path):
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_s.py").write_text("")
    r = {"rc": 124, "parsed": False, "timeout": 600, "running_test": "tests/test_s.py::test_serve",
         "stack": "  tests/test_s.py:12 in test_serve", "tail": "timeout after 600s: '..F'"}
    out = SharedTools(str(tmp_path), _FakeEnv(r), ["tests/test_s.py"]).call("run_tests")
    assert out.startswith("tests/test_s.py: the test run produced no results (exit 124): it was stopped after 600s")
    assert "while running `tests/test_s.py::test_serve`" in out and "tests/test_s.py:12 in test_serve" in out
    r1 = {"rc": 124, "parsed": False, "tail": "timeout after 600s: '..F'"}   # version 1's record: the old text
    old = SharedTools(str(tmp_path), _FakeEnv(r1), ["tests/test_s.py"]).call("run_tests")
    assert old.startswith("tests/test_s.py: the test run produced no results (exit 124)\n")
