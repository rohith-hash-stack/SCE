"""The PRISM_GW_N arm (docs/r4/main_menu/LOOP_AUDIT.md): F1 failed-edit recovery, F2 pre-edit snapshot and the
self-edit checklist, F3 the numeric-argument loop guard, F4 the high fan-out form of `prism_find_references`.
Every switch is off by default: PRISM_GW_M and the other arms are unchanged."""
import subprocess

import pytest

from prism.gateway import Gateway

# `load` is called from pkg/v.py on the same text twice (a repeated line) and once elsewhere
U = "def load(path, mode):\n    return (path, mode)\n"
V = ("from pkg.u import load\n\n\n"
     "def run():\n    a = load('p', 'r')\n    a = load('p', 'r')\n    b = load('q', 'w')\n    return a, b\n")


def _refs(sym):
    if sym in ("pkg/u.py:1", "pkg.u.load"):
        rows = {("pkg/u.py", 1, 4): ("definition", "pkg.u"), ("pkg/v.py", 1, 18): ("import", "<module>"),
                ("pkg/v.py", 5, 8): ("call", "pkg.v.run"), ("pkg/v.py", 6, 8): ("call", "pkg.v.run"),
                ("pkg/v.py", 7, 8): ("call", "pkg.v.run")}
        return {"target": "pkg.u.load", "leaf": "load", "rows": rows, "possible": {}, "file": "pkg/u.py",
                "def_line": 1}
    raise KeyError(sym)


SIG = ("Make the parameter `mode` of the function `load` in `pkg/u.py` (it is defined at line 1) keyword-only: callers "
       "must pass it as `mode=...`. Update every call that passes it positionally.")
DELETE = "Remove the function `load` from `pkg/u.py` (it is defined at line 1). Remaining tests must still pass."


@pytest.fixture
def repo(tmp_path):
    (tmp_path / "pkg").mkdir()
    (tmp_path / "pkg" / "u.py").write_text(U)
    (tmp_path / "pkg" / "v.py").write_text(V)
    (tmp_path / "pkg" / "__init__.py").write_text("")
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    return tmp_path


def _gw(repo, prompt, on=True):
    gw = Gateway(str(repo), prompt, _refs, exact_fix=True, families=True)
    gw.uncertainty, gw.live_worklist = True, True
    if on:
        gw.loop_fixes = True
        gw.capture_pre_snapshot()
    return gw


def _call(gw, repo, turn, path, old, new, occurrence=None):
    """edit_file as the harness runs it: the gateway's verdict, then the tool (edit_file's own error rules)."""
    args = {"path": path, "old": old, "new": new, **({"occurrence": occurrence} if occurrence is not None else {})}
    d = gw.before(turn, "edit_file", args)
    if d.block:
        return d.message + gw.after(turn, "edit_file", args, d.message, blocked=True)
    p = repo / path
    text = p.read_text()
    n = text.count(old)
    if n == 0:
        out = f"error: the text to replace was not found in {path}"
    elif occurrence is None and n > 1:
        out = f"error: the text to replace occurs {n} times in {path}; pass `occurrence`"
    elif occurrence is not None and occurrence > n:
        out = f"error: the text to replace occurs {n} time in {path}; `occurrence` must be {n}"
    else:
        k = (occurrence or 1)
        i = -1
        for _ in range(k):
            i = text.find(old, i + 1)
        line = text.count("\n", 0, i) + 1
        p.write_text(text[:i] + new + text[i + len(old):])
        out = f"edited {path} at line {line}: replaced 1 lines with 1"
    return out + gw.after(turn, "edit_file", args, out)


def test_f1_names_the_remaining_copy_and_the_nearest_place(repo):
    gw = _gw(repo, SIG)
    _call(gw, repo, 1, "pkg/u.py", "def load(path, mode):", "def load(path, *, mode):")
    _call(gw, repo, 2, "pkg/v.py", "load('p', 'r')", "load('p', mode='r')", occurrence=1)
    out = _call(gw, repo, 3, "pkg/v.py", "load('p', 'r')", "load('p', mode='r')", occurrence=2)
    assert out.startswith("error") and "occurs 1 time(s) in pkg/v.py now (line(s) 6)" in out
    assert "1 copy remains, at line 6" in out
    assert "nearest place still to change is pkg/v.py:6" in out and "leave `occurrence` out" in out
    assert 'old: "    a = load(\'p\', \'r\')"' in out


def test_f3_blocks_the_third_numeric_variant_and_says_where_the_text_is(repo):
    gw = _gw(repo, SIG)
    _call(gw, repo, 1, "pkg/v.py", "load('p', 'r')", "load('p', mode='r')", occurrence=1)
    a = _call(gw, repo, 2, "pkg/v.py", "load('p', 'r')", "load('p', mode='r')", occurrence=3)
    b = _call(gw, repo, 3, "pkg/v.py", "load('p', 'r')", "load('p', mode='r')", occurrence=4)
    assert a.startswith("error") and b.startswith("error")
    c = _call(gw, repo, 4, "pkg/v.py", "load('p', 'r')", "load('p', mode='r')", occurrence=5)
    assert c.startswith("PRISM gateway: not sent") and "only occurrence changed" in c and "line 6" in c
    # a different edit is never blocked, and a success clears the streak
    assert _call(gw, repo, 5, "pkg/v.py", "load('p', 'r')", "load('p', mode='r')").startswith("edited")


def test_f2_snapshot_is_served_once_the_definition_is_gone_and_the_checklist_lists_own_edits(repo):
    gw = _gw(repo, DELETE)
    p = gw.pre_snapshot
    assert p["qname"] == "pkg.u.load" and p["code"] == "def load(path, mode):\n    return (path, mode)"
    assert p["lo"] == 1 and p["hi"] == 2 and len(p["callers"]) == 3
    assert gw.pre_snapshot_pointer() == ""                       # unchanged: nothing shown
    _call(gw, repo, 1, "pkg/u.py", "def load(path, mode):\n    return (path, mode)\n", "")
    for t in (2, 3):
        _call(gw, repo, t, "pkg/v.py", "    a = load('p', 'r')\n", "    a = ('p', 'r')\n", occurrence=1)
    _call(gw, repo, 4, "pkg/v.py", "    b = load('q', 'w')\n", "    b = ('w', 'q')\n")
    _call(gw, repo, 5, "pkg/v.py", "from pkg.u import load\n", "")
    ptr = gw.pre_snapshot_pointer()
    assert "Pre-edit snapshot: `pkg.u.load` is no longer in pkg/u.py" in ptr and 'prism_read_code("pkg.u.load")' in ptr
    assert gw.pending() == [] and ptr in gw.status()
    note = gw.after_rejection(6, "Done rejected: the task is not complete.\n- 1 test that passed at the start now "
                                 "fails: tests/test_v.py::test_run")
    assert "Your own edits, as they read now" in note and "pkg/v.py:" in note and "b = ('w', 'q')" in note
    assert "`pkg.u.load` as it was before your edits (pkg/u.py:1-2" in note and "  1\tdef load(path, mode):" in note
    assert gw.after_rejection(7, "Done rejected: `load` is still defined") == ""     # not a test failure


def test_f2_tool_serves_the_snapshot_only_for_the_target_after_it_changed(repo):
    from harness.experiments.r3 import tools as T
    gw = _gw(repo, DELETE)

    class Stub:
        pre_gateway = gw
    get = lambda t: T.ToolLayer._pre_snapshot_for(Stub(), t)
    assert get("pkg.u.load") is None                             # still as it was: the normal answer
    (repo / "pkg" / "u.py").write_text("")
    out = get("pkg.u.load")
    assert out.startswith("pkg/u.py:1-2: `pkg.u.load` as it was before your edits") and "1\tdef load(path, mode):" in out
    (repo / "pkg" / "u.py").write_text("def load(path, *, mode):\n    return 1\n")
    assert get("pkg.u.load") is None                             # still defined (edited): read from the file
    (repo / "pkg" / "u.py").write_text("")
    assert "pkg/v.py:5 in `pkg.v.run`" in out
    assert get("pkg.u.other") is None


def test_switches_off_by_default(repo):
    gw = Gateway(str(repo), SIG, _refs, exact_fix=True, families=True)
    assert gw.loop_fixes is False and gw.pre_snapshot is None
    gw.uncertainty, gw.live_worklist = True, True
    out = _call(gw, repo, 1, "pkg/v.py", "load('p', 'r')", "load('p', mode='r')", occurrence=9)
    assert "nearest place" not in out
    for t in (2, 3, 4):
        out = _call(gw, repo, t, "pkg/v.py", "load('p', 'r')", "load('p', mode='r')", occurrence=9 + t)
        assert out.startswith("error")                          # never blocked without the switch


def test_f4_fanout_lists_test_files_as_line_numbers_above_40(monkeypatch):
    from harness.experiments.r3 import tools as T

    class Sym:
        kind = "class"

    rows = {("pkg/a.py", 1, 0): ("definition", "pkg.a")}
    rows.update({("pkg/b.py", 3, 0): ("import", "<module>")})
    rows.update({(f"tests/test_{i % 3}.py", 10 + i, 0): ("call", f"tests.test_{i % 3}.t") for i in range(45)})
    texts = {"pkg/a.py": "class A:\n    pass\n", "pkg/b.py": "\n\nfrom pkg.a import A\n"}
    for k in range(3):
        texts[f"tests/test_{k}.py"] = "\n" * 9 + "".join(f"A({i})\n" for i in range(45))

    class Stub:
        fanout_compact = True
        shared = None
        last_text_mentions = last_pointers = None

        class wi:
            shadow = "/nonexistent"
        _work_text = staticmethod(lambda f: texts[f])
        _ref_label = staticmethod(lambda k: k)
        _is_test = staticmethod(lambda f: f.startswith("tests/"))
        _toks = staticmethod(lambda s: len(s) // 4)

    d = {"target": "pkg.a.A", "sym": Sym(), "leaf": "A", "rows": rows, "possible": {}, "file": "pkg/a.py",
         "def_line": 1, "truncated": 0, "limits": []}
    out = T.ToolLayer._menu_find_references(Stub(), d)
    assert "more than 40 references" in out and "tests/test_0.py [test]: 10, 13, 16" in out
    assert "3\tfrom pkg.a import A" in out                       # non-test places stay whole statements
    Stub.fanout_compact = False
    assert "[test]: 10" not in T.ToolLayer._menu_find_references(Stub(), d)


def test_f3_never_blocks_a_call_that_would_succeed(repo):
    gw = _gw(repo, SIG)
    _call(gw, repo, 1, "pkg/v.py", "load('p', 'r')", "load('p', mode='r')", occurrence=3)
    _call(gw, repo, 2, "pkg/v.py", "load('p', 'r')", "load('p', mode='r')", occurrence=4)
    out = _call(gw, repo, 3, "pkg/v.py", "load('p', 'r')", "load('p', mode='r')", occurrence=2)   # 2 copies: valid
    assert out.startswith("edited")


RENAME = ("Rename the function `load` in `pkg/u.py` (it is defined at line 1) to `load_all`. Update every use of it "
          "across the repository and its tests. When your changes are complete, call done.")


def test_f2_pointer_is_not_shown_for_a_renamed_definition(repo):
    gw = _gw(repo, RENAME)
    assert gw.pre_snapshot is not None
    _call(gw, repo, 1, "pkg/u.py", "def load(path, mode):", "def load_all(path, mode):")
    assert gw.pre_snapshot_pointer() == "" and not gw._pre_changed()     # same body, new name: not gone


# F5: a signature change whose calls PRISM could not resolve; one receiver is a standard-library name
U5 = "class Clock:\n    def shift(self, tz):\n        return self._dt.shift(tz)\n"
V5 = ("from datetime import datetime as dt_datetime\nfrom pkg.u import Clock\n\n\n"
      "def run(c, x):\n    a = c.shift(1)\n    b = dt_datetime.now().shift(2)\n    return x.shift(3)\n")
SIG5 = ("Make the parameter `tz` of the method `Clock.shift` in `pkg/u.py` (it is defined at line 2) keyword-only: "
        "callers must pass it as `tz=...`. Update every call that passes it positionally.")


def _refs5(sym):
    if sym in ("pkg/u.py:2", "pkg.u.Clock.shift"):
        rows = {("pkg/u.py", 2, 8): ("definition", "pkg.u.Clock")}
        possible = {("pkg/v.py", 6, 8): ("possible", "pkg.v.run"), ("pkg/v.py", 8, 13): ("possible", "pkg.v.run")}
        return {"target": "pkg.u.Clock.shift", "leaf": "shift", "rows": rows, "possible": possible,
                "file": "pkg/u.py", "def_line": 2}
    raise KeyError(sym)


def test_f5_lists_unresolved_calls_and_leaves_out_standard_library_receivers(tmp_path):
    (tmp_path / "pkg").mkdir()
    (tmp_path / "pkg" / "u.py").write_text(U5)
    (tmp_path / "pkg" / "v.py").write_text(V5)
    (tmp_path / "pkg" / "__init__.py").write_text("")
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    gw = Gateway(str(tmp_path), SIG5, _refs5, exact_fix=True, families=True)
    gw.uncertainty, gw.live_worklist, gw.loop_fixes = True, True, True
    gw.capture_pre_snapshot()
    _call(gw, tmp_path, 1, "pkg/u.py", "    def shift(self, tz):", "    def shift(self, *, tz):")
    assert gw.pending() == []
    note = gw.after_rejection(2, "Done rejected: the task is not complete.\n- 4 call(s) still pass `tz` positionally")
    assert "the done check still counts calls of `shift` that pass `tz` positionally" in note
    assert "pkg/u.py:3: return self._dt.shift(tz)" in note             # inside the target's own body (self: kept)
    assert "pkg/v.py:6: a = c.shift(1)" in note and "pkg/v.py:8: return x.shift(3)" in note
    head, _, apart = note.partition("Apart: 1 call(s) on standard-library names (dt_datetime)")
    assert "dt_datetime.now().shift(2)" not in head and "pkg/v.py:7: b = dt_datetime.now().shift(2)" in apart
    assert gw.after_rejection(3, "Done rejected: `tz` is not keyword-only") == ""     # not a count of calls


# ---------------------------------------------------------------- the Delete-packet prototype (D1-D3)
CORE = ("import os\nfrom pkg.util import norm as _norm\n\nLIMIT = 3\n\n\n"
        "def _helper(x):\n    return x * 2\n\n\n"
        "def build(x, y=None):\n    \"\"\"Join and normalise.\"\"\"\n    if y is None:\n        y = LIMIT\n"
        + "".join(f"    y = y + {i}\n" for i in range(40))
        + "    return _norm(os.path.join(x, str(_helper(y))))\n\n\n"
        "def get(s):\n    return s\n")
USER = "from pkg.core import build\n\n\ndef run():\n    return build('a')\n"
DELETE_BUILD = "Remove the function `build` from `pkg/core.py` (it is defined at line 11). Remaining tests must still pass."
BUILD_END = 11 + 3 + 40 + 1


def _refs_build(sym):
    if sym in ("pkg/core.py:11", "pkg.core.build"):
        rows = {("pkg/core.py", 11, 4): ("definition", "pkg.core"), ("pkg/user.py", 1, 21): ("import", "<module>"),
                ("pkg/user.py", 5, 11): ("call", "pkg.user.run")}
        return {"target": "pkg.core.build", "leaf": "build", "rows": rows, "possible": {}, "file": "pkg/core.py",
                "def_line": 11}
    raise KeyError(sym)


@pytest.fixture
def drepo(tmp_path):
    for d in ("pkg", "tests"):
        (tmp_path / d).mkdir()
    (tmp_path / "pkg" / "__init__.py").write_text("")
    (tmp_path / "pkg" / "core.py").write_text(CORE)
    (tmp_path / "pkg" / "user.py").write_text(USER)
    (tmp_path / "pkg" / "util.py").write_text("def norm(p):\n    return p\n")
    (tmp_path / "pkg" / "other.py").write_text("def build(spec):\n    return spec\n")
    (tmp_path / "tests" / "test_core.py").write_text("def build():\n    pass\n")
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    subprocess.run(["git", "-C", str(tmp_path), "add", "-A"], check=True)
    return tmp_path


def _dgw(drepo, packet=True, facts=None):
    gw = Gateway(str(drepo), DELETE_BUILD, _refs_build, exact_fix=True, families=True)
    gw.uncertainty, gw.live_worklist, gw.loop_fixes = True, True, True
    gw.capture_pre_snapshot()
    gw.delete_packet = packet
    gw.symbol_facts = facts
    gw.capture_delete_facts()
    return gw


def _run(gw, turn, output):
    """run_tests as the harness runs it: the gateway's verdict, then its note on the recorded answer."""
    gw.before(turn, "run_tests", {})
    return gw.after(turn, "run_tests", {}, output)


def _delete_build(gw, drepo, turn):
    text = (drepo / "pkg" / "core.py").read_text()
    lines = text.splitlines(keepends=True)
    return _call(gw, drepo, turn, "pkg/core.py", "".join(lines[10:BUILD_END]), "")


def test_d1_packet_on_the_deleting_edit_has_the_full_code_and_what_it_used(drepo):
    gw = _dgw(drepo)
    out = _call(gw, drepo, 1, "pkg/core.py", "    return s\n", "    return s.strip()\n")   # not a use of it
    assert "no longer in pkg/core.py" not in out                     # not before the target is gone
    out = _delete_build(gw, drepo, 2)
    assert "`pkg.core.build` is no longer in pkg/core.py" in out
    assert "    y = y + 39" in out and "return _norm(os.path.join" in out     # whole: no 30-line cut
    assert "more line(s)" not in out
    assert "`os`: imported at pkg/core.py:1: import os" in out
    assert "`_norm`: imported at pkg/core.py:2: from pkg.util import norm as _norm" in out
    assert "`LIMIT`: defined at pkg/core.py:4: LIMIT = 3" in out
    assert "`_helper`: a helper in the same file, pkg/core.py:7:" in out and "return x * 2" in out
    assert "def get" not in out                                    # not used by the target
    assert "pkg/other.py:1: def build(spec):" in out               # D2, the text fallback (no index given)
    assert "tests/test_core.py" not in out                         # test files left out
    assert "return s.strip()" in out.split("Your edits so far")[1]   # the agent's own edits so far
    assert [iv["type"] for iv in gw.interventions].count("delete_packet") == 1
    again = _call(gw, drepo, 3, "pkg/user.py", "    return build('a')", "    return 'a'")
    assert "no longer in pkg/core.py" not in again and "which this task removes" not in again   # once


def test_d1_d2_use_prism_index_facts_when_given(drepo):
    facts = lambda q: {"callees": [{"qname": "pkg.util.norm", "kind": "function", "file": "pkg/util.py", "line": 1},
                                   {"qname": "pkg.core._helper", "kind": "function", "file": "pkg/core.py", "line": 7}],
                       "homonyms": [{"qname": "pkg.other.build", "kind": "function", "file": "pkg/other.py", "line": 1},
                                    {"qname": "tests.test_core.build", "kind": "function",
                                     "file": "tests/test_core.py", "line": 1}]}
    gw = _dgw(drepo, facts=facts)
    out = _delete_build(gw, drepo, 1)
    assert "calls `pkg.util.norm`, pkg/util.py:1: def norm(p):" in out
    assert out.count("_helper`") == 1                              # a same-file helper is listed once
    assert "pkg/other.py:1: def build(spec):" in out and "tests/test_core.py" not in out


def test_d3_timeout_after_source_edits_names_the_changed_source_lines(drepo):
    gw = _dgw(drepo)
    stopped = "pkg/test_x.py: the test run produced no results (exit 124): it was stopped after 60s while running `t`"
    assert "stopped (timeout)" not in _run(gw, 1, stopped)   # nothing changed yet: no note
    _call(gw, drepo, 2, "tests/test_core.py", "    pass", "    return 1")
    assert "timeout" not in _run(gw, 3, stopped)  # only a test file changed
    _call(gw, drepo, 4, "pkg/user.py", "    return build('a')", "    return 'a'")
    out = _run(gw, 5, stopped)
    assert "stopped (timeout) after you changed source files" in out
    assert "pkg/user.py:5:" in out and "return 'a'" in out and "tests/test_core.py" not in out
    assert "not that the test file is wrong" in out
    out2 = _run(gw, 6, stopped)
    assert "same source changes" in out2 and "pkg/user.py:5" not in out2
    assert "stopped" not in _run(gw, 7, "pkg/test_x.py: 3 passed, 0 failed, 0 skipped")


def test_d3_applies_to_every_family(repo):
    gw = _gw(repo, SIG)
    gw.delete_packet = True
    _call(gw, repo, 1, "pkg/u.py", "def load(path, mode):", "def load(path, *, mode):")
    out = _run(gw, 2, "t.py: the test run produced no results (exit 124): it was stopped after 9s")
    assert "pkg/u.py:1:" in out


def test_d1_d3_are_off_by_default(drepo):
    off = _dgw(drepo, packet=False)
    assert off.del_facts is None
    assert "no longer in pkg/core.py" not in _delete_build(off, drepo, 1)
    assert "stopped (timeout)" not in _run(off, 2, "t.py: the test run produced no results (exit 124): it was stopped after 9s")


def test_d1_checklist_shows_the_deleted_code_whole(drepo):
    gw = _dgw(drepo)
    _delete_build(gw, drepo, 1)
    _call(gw, drepo, 2, "pkg/user.py", "    return build('a')", "    return 'a'")
    _call(gw, drepo, 3, "pkg/user.py", "from pkg.core import build\n", "")
    note = gw.after_rejection(3, "Done rejected: the task is not complete.\n- test file tests/test_core.py now fails")
    assert "    y = y + 39" in note and "more line(s)" not in note


def test_d1_packet_fires_on_the_first_call_site_edit_before_the_deletion(drepo):
    gw = _dgw(drepo)
    out = _call(gw, drepo, 1, "pkg/core.py", "def get(s):", "def get(s, t=None):")   # not a use of the target
    assert "which this task removes" not in out and "no longer in" not in out
    out = _call(gw, drepo, 2, "pkg/user.py", "    return build('a')", "    return 'a'")       # its call site
    assert "you are replacing a use of `pkg.core.build`, which this task removes" in out
    assert "    y = y + 39" in out and "pkg/other.py:1: def build(spec):" in out
    assert "pkg/user.py:5: return 'a'" in out                       # the edit just made, to compare
    assert gw.interventions[-1]["type"] == "delete_packet" and gw.interventions[-1]["trigger"] == "call site"
    assert "no longer in" not in _delete_build(gw, drepo, 3)        # once per target


def test_d1_an_import_edit_alone_does_not_fire_the_packet(drepo):
    gw = _dgw(drepo)
    out = _call(gw, drepo, 1, "pkg/user.py", "from pkg.core import build\n", "from pkg import core\n")
    assert "which this task removes" not in out
    out = _delete_build(gw, drepo, 2)
    assert "`pkg.core.build` is no longer in pkg/core.py" in out and gw.interventions[-1]["trigger"] == "deletion"


def test_d3_alone_warns_on_a_timeout_and_never_sends_the_packet(drepo):
    gw = _dgw(drepo, packet=False)
    gw.timeout_warning = True
    out = _call(gw, drepo, 1, "pkg/user.py", "    return build('a')", "    return 'a'")
    assert "which this task removes" not in out
    assert "no longer in" not in _delete_build(gw, drepo, 2)
    stopped = "t.py: the test run produced no results (exit 124): it was stopped after 60s"
    note = _run(gw, 3, stopped)
    assert "stopped (timeout) after you changed source files" in note and "pkg/user.py:5" in note
    assert "pkg/core.py:11" in note                                   # the removed definition's range
    assert not any(iv["type"] == "delete_packet" for iv in gw.interventions)
    note = gw.after_rejection(4, "Done rejected: the task is not complete.\n- test file t.py now fails")
    assert "more line(s)" in note or "y = y + 39" not in note        # F2's checklist keeps its 30-line excerpt
