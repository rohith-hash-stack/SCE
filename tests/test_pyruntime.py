"""r4/pyruntime.py: the main study's interpreter pin (uv-managed CPython 3.12.13 only, fail-closed)."""
import json
import os

from harness.experiments.r4 import pyruntime as pr

RT = {"python_executable": "/x/py/cpython-3.12.13-linux-x86_64-gnu/bin/python3.12",
      "sys_version": "3.12.13 (main, ...) [Clang]"}


def _rec(**kw):
    rec = {"python_executable_version": "3.12.13", "python": RT["sys_version"],
           "python_base_executable": RT["python_executable"]}
    rec.update(kw)
    return rec


def test_child_env_restricts_uv_and_clears_overrides():
    base = {"PATH": "/bin", "UV_PYTHON": "3.11", "UV_SYSTEM_PYTHON": "1", "UV_NO_MANAGED_PYTHON": "1",
            "UV_PYTHON_PREFERENCE": "system", "UV_PYTHON_DOWNLOADS": "automatic", "UV_PYTHON_INSTALL_DIR": "/else"}
    env = pr.child_env("/x/py", base)
    assert env["UV_MANAGED_PYTHON"] == "1" and env["UV_PYTHON_DOWNLOADS"] == "never"
    assert env["UV_PYTHON_INSTALL_DIR"] == os.path.abspath("/x/py")
    for k in ("UV_PYTHON", "UV_SYSTEM_PYTHON", "UV_NO_MANAGED_PYTHON", "UV_PYTHON_PREFERENCE"):
        assert k not in env
    assert env["PATH"] == "/bin" and base["UV_PYTHON"] == "3.11"      # the caller's dict is not changed


def test_pins():
    assert pr.PYTHON == "3.12.13" and pr.UV == "0.13.10" and pr.REQUEST == "3.12"
    assert "3.12.3" in pr.REFUSED


def test_check_record_accepts_the_pinned_interpreter():
    assert pr.check_record(_rec(), RT) == []


def test_check_record_rejects_system_python():
    p = pr.check_record(_rec(python_executable_version="3.12.3", python="3.12.3 (main, Aug 31 2026) [GCC 13.3.0]",
                             python_base_executable="/usr/bin/python3.12"), RT)
    assert len(p) == 3


def test_check_record_rejects_another_build_of_the_same_version():
    assert pr.check_record(_rec(python="3.12.13 (other build)"), RT)


def test_check_records_missing_and_unreadable(tmp_path):
    d = tmp_path / "final_state"
    d.mkdir()
    (d / "a.env.json").write_text(json.dumps(_rec()))
    (d / "b.env.json").write_text("{")
    res = pr.check_records(str(tmp_path), RT, ["a", "b", "c"])
    assert res["a"] == [] and res["b"] and res["c"] == ["no environment record"]
