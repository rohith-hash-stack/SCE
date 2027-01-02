"""`edit_file_tolerant` (Track B, `tolerant_edit.py`): a rejected multi-line `old` that matches one whole-line window
up to a constant indentation shift is applied with `new` shifted alike; everything else is rejected as before."""
from __future__ import annotations

import os

import pytest

from harness.experiments.r3.shared_tools import SharedTools
from harness.experiments.r4.noanchor.tolerant_edit import TolerantTools, indent_shift_fix

SRC = '''class Group:
    def close(self):
        if self.open:
            self.open = False
            return True
        return False


def other():
    if x:
        return 1
'''


def _tools(tmp_path, cls, text=SRC, name="m.py"):
    (tmp_path / name).write_text(text)
    return cls(str(tmp_path), None, [], None, explicit=True, guards=True, edit_fix=True, edit_feedback=True)


SHIFTED_OLD = "    if self.open:\n        self.open = False\n        return True\n"      # 4 spaces too shallow
SHIFTED_NEW = "    if self.open:\n        self.open = False\n        self.closed = True\n        return True\n"


def test_uniform_shift_is_applied_with_new_shifted(tmp_path):
    t = _tools(tmp_path, TolerantTools)
    out = t.call("edit_file", path="m.py", old=SHIFTED_OLD, new=SHIFTED_NEW)
    assert out.startswith("edited m.py at line 3: replaced 3 lines with 4") and "4 spaces deeper" in out
    text = (tmp_path / "m.py").read_text()
    assert "            self.closed = True\n            return True\n        return False" in text
    assert t.tolerant_fixes == 1


def test_trailing_whitespace_only_is_a_zero_shift(tmp_path):
    t = _tools(tmp_path, TolerantTools)
    out = t.call("edit_file", path="m.py", old="def other():   \n    if x:\n", new="def other():\n    if y:\n")
    assert out.startswith("edited m.py at line 9") and "if y:" in (tmp_path / "m.py").read_text()


def test_default_sharedtools_still_rejects(tmp_path):
    t = _tools(tmp_path, SharedTools)
    assert t.call("edit_file", path="m.py", old=SHIFTED_OLD, new=SHIFTED_NEW).startswith("error: the text to replace "
                                                                                           "was not found")
    assert (tmp_path / "m.py").read_text() == SRC


@pytest.mark.parametrize("old,new,why", [
    ("if a:\n    return 1\n", "if a:\n    return 2\n", "two windows"),                      # ambiguous
    ("    if self.open:\n      self.open = False\n", "x\ny\n", "non-uniform shift"),
    ("    if self.open:\n        self.open = True\n", "x\ny\n", "text differs"),          # wrong text
    ("\tif self.open:\n\t    self.open = False\n", "x\ny\n", "tab indentation"),
    ("    if self.open:\n        self.open = False\n", "    if z:\n        pass", "newline ending differs"),
])
def test_negative_cases_still_reject(tmp_path, old, new, why):
    text = SRC + "\n\ndef dup():\n    if a:\n        return 1\n\n\ndef dup2():\n    if a:\n        return 1\n"
    t = _tools(tmp_path, TolerantTools, text)
    assert t.call("edit_file", path="m.py", old=old, new=new).startswith("error:"), why
    assert (tmp_path / "m.py").read_text() == text and t.tolerant_fixes == 0


def test_one_line_slips_stay_with_edit_fix(tmp_path):
    t = _tools(tmp_path, TolerantTools)
    out = t.call("edit_file", path="m.py", old="            if self.open:\n", new="            if not self.open:\n")
    assert "except for its leading whitespace" in out and t.tolerant_fixes == 0 and t.edit_fixes == 1


def test_wrong_file_and_occurrence_are_untouched(tmp_path):
    t = _tools(tmp_path, TolerantTools)
    assert t.call("edit_file", path="nope.py", old=SHIFTED_OLD, new=SHIFTED_NEW).startswith("error: no file")
    assert t.call("edit_file", path="m.py", old=SHIFTED_OLD, new=SHIFTED_NEW, occurrence=1).startswith("error:")


def test_a_shift_that_would_break_parsing_is_refused(tmp_path):
    t = _tools(tmp_path, TolerantTools)
    bad = "    if self.open:\n        self.open = False\n        return True\n"
    assert t.call("edit_file", path="m.py", old=bad, new="    if self.open:\n").startswith("error:")
    assert (tmp_path / "m.py").read_text() == SRC


def test_negative_shift_cannot_remove_more_than_a_line_has():
    text = "def f():\n    if a:\n        b()\n"
    assert indent_shift_fix(text, "        if a:\n            b()\n", "        if a:\n  c()\n") is None


def test_exact_matches_never_take_the_tolerant_path(tmp_path):
    t = _tools(tmp_path, TolerantTools)
    out = t.call("edit_file", path="m.py", old="            return True\n", new="            return 1\n")
    assert out.startswith("edited") and t.tolerant_fixes == 0


def test_pre_edit_start_attributes_a_tolerant_header_edit(tmp_path):
    """With `pre_edit_start`, a signature change applied by the tolerant rule (so not predictable before the edit) is
    committed to its function, not left `target_unresolved`."""
    from harness.experiments.r4.noanchor.ugateway import UGateway
    deps = ("async def resolve_dependency(\n    dependency,\n    cleanup_group,\n    signature_model,\n):\n"
            "    return dependency\n")
    (tmp_path / "deps.py").write_text(deps)
    (tmp_path / "caller.py").write_text("from deps import resolve_dependency\n\n\nasync def h(d, g, m):\n"
                                        "    return await resolve_dependency(d, g, m)\n")

    def refs(sym):
        if sym.startswith("deps.py:") or sym == "deps.resolve_dependency":
            return {"target": "deps.resolve_dependency", "leaf": "resolve_dependency", "file": "deps.py",
                    "rows": [("caller.py", 5, "x")], "possible": {}}
        raise KeyError(sym)
    tools = TolerantTools(str(tmp_path), None, [], None, explicit=True, guards=True, edit_fix=True,
                          edit_feedback=True)
    old = "        dependency,\n        cleanup_group,\n"                                  # 4 spaces too deep
    for pre, want in ((False, []), (True, [("deps.resolve_dependency", "signature")])):
        (tmp_path / "deps.py").write_text(deps)
        gw = UGateway(str(tmp_path), refs, fixes=True, pre_edit_start=pre)
        args = {"path": "deps.py", "old": old, "new": "        dependency,\n"}
        assert not gw.before(1, "edit_file", args).block
        out = tools.call("edit_file", **args)
        assert "shallower" in out
        gw.after(1, "edit_file", args, out, False)
        assert [(t["q"], t["family"]) for t in gw.targets] == want
    assert os.path.exists(tmp_path / "deps.py")
