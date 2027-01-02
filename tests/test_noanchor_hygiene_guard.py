"""Track B hygiene guard (`post_edit_checks.new_hygiene_issues`, UGateway `hygiene_guard`; §16.28)."""
from __future__ import annotations

import os

from harness.experiments.r4.noanchor import post_edit_checks as PC
from harness.experiments.r4.noanchor.ugateway import UGateway


def _write(root, rel, text):
    p = os.path.join(root, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "w").write(text)


def _no_refs(_sym):
    raise KeyError(_sym)


# ------------------------------------------------------------------------------------------------ hygiene F401 / F822
COLS_BEFORE = '''from typing import NamedTuple, Any

__all__ = ["is_namedtuple", "other"]


def is_namedtuple(t: Any) -> bool:
    return isinstance(t, type) and issubclass(t, tuple) and hasattr(t, "_fields") and NamedTuple is not None


def other():
    return 1
'''
COLS_AFTER = '''from typing import NamedTuple, Any

__all__ = ["is_namedtuple", "other"]


def other():
    return 1
'''                                                             # bd-move-02-na PRISM 911: moved out, import + __all__ left


def test_new_dead_import_and_stale_all_entry_are_reported():
    got = {(x["code"], x["name"]) for x in PC.new_hygiene_issues(COLS_BEFORE, COLS_AFTER, "src/cattrs/cols.py")}
    assert got == {("F401", "typing.NamedTuple"), ("F401", "typing.Any"), ("F822", "is_namedtuple")}


def test_pre_existing_issues_are_not_reported():
    before = "import os\nimport sys\n\n__all__ = ['gone']\n\nx = sys.argv\n"
    after = "import os\nimport sys\n\n__all__ = ['gone']\n\n\nx = sys.argv  # moved a line\n"
    assert PC.new_hygiene_issues(before, after, "m.py") == []


def test_init_reexports_and_aliases_are_not_reported(tmp_path):
    before = "from .a import f\n"
    assert PC.new_hygiene_issues(before, "from .a import f\nfrom .b import g\n", "pkg/__init__.py") == []
    assert PC.new_hygiene_issues("", "from m import g as g\n", "pkg/mod.py") == []      # explicit re-export idiom
    assert PC.new_hygiene_issues("", "from m import g\n__all__ = ['g']\n", "pkg/mod.py") == []


def test_all_of_a_lazy_module_and_implicit_submodules_are_not_reported(tmp_path):
    lazy = "__all__ = ['later']\n\n\ndef __getattr__(name):\n    raise AttributeError(name)\n"
    assert PC.new_hygiene_issues("", lazy, "pkg/mod.py") == []
    root = str(tmp_path)
    _write(root, "pkg/sub.py", "")
    assert PC.new_hygiene_issues("", "__all__ = ['sub']\n", "pkg/__init__.py", root) == []
    got = PC.new_hygiene_issues("", "__all__ = ['nothing']\n", "pkg/__init__.py", root)
    assert [(x["code"], x["name"]) for x in got] == [("F822", "nothing")]


def test_ugateway_hygiene_note_only_with_the_switch_and_only_on_change(tmp_path):
    root = str(tmp_path)
    _write(root, "src/cattrs/cols.py", COLS_BEFORE)
    for switch in (False, True):
        _write(root, "src/cattrs/cols.py", COLS_BEFORE)
        gw = UGateway(root, _no_refs, fixes=False, hygiene_guard=switch)
        args = {"path": "src/cattrs/cols.py", "old": COLS_BEFORE, "new": COLS_AFTER}
        gw.before(1, "edit_file", args)
        _write(root, "src/cattrs/cols.py", COLS_AFTER)
        out = gw.after(1, "edit_file", args, "edited src/cattrs/cols.py at line 1", False)
        assert ("`typing.NamedTuple` imported but unused" in out) is switch
        assert ("`is_namedtuple` is listed in `__all__` but not defined" in out) is switch
        if switch:
            args2 = {"path": "src/cattrs/cols.py", "old": "    return 1", "new": "    return 2"}
            gw.before(2, "edit_file", args2)
            _write(root, "src/cattrs/cols.py", COLS_AFTER.replace("    return 1", "    return 2"))
            out2 = gw.after(2, "edit_file", args2, "edited src/cattrs/cols.py at line 6", False)
            assert "imported but unused" not in out2                          # same issues: not repeated
