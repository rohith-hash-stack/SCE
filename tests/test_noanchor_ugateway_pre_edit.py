"""UGateway `pre_edit_start` (Track B; §16.28 Check 5): a signature change found only after the edit was applied.

Modeled on `v2-delete-11__PRISM_GW_U__912` turn 18: the agent removed the `cleanup_group: DependencyCleanupGroup,`
line from `resolve_dependency`'s multi-line header with the wrong indentation, so the edit could not be simulated and
was applied with the harness's whitespace fix. The change was classified from the real result, and the family gateway,
started on the post-edit file, found no positional `cleanup_group` ("found no target in the statement").
"""
from __future__ import annotations

import os

from harness.experiments.r4.noanchor.ugateway import UGateway

DEPS = '''class DependencyCleanupGroup:
    pass


async def resolve_dependency(
    dependency,
    cleanup_group: DependencyCleanupGroup,
    signature_model,
    kwargs,
):
    return dependency, cleanup_group, signature_model, kwargs
'''
CALLER = '''from deps import DependencyCleanupGroup, resolve_dependency


async def handle(dep, model, kwargs):
    group = DependencyCleanupGroup()
    return await resolve_dependency(dep, group, model, kwargs)
'''
OLD = "        cleanup_group: DependencyCleanupGroup,\n"       # 8 spaces: the file has 4, as the agent's edit did


def _repo(tmp_path):
    (tmp_path / "deps.py").write_text(DEPS)
    (tmp_path / "caller.py").write_text(CALLER)
    return str(tmp_path)


def _refs(sym):
    if sym.startswith("deps.py:") or sym == "deps.resolve_dependency":
        return {"target": "deps.resolve_dependency", "leaf": "resolve_dependency", "file": "deps.py",
                "rows": [("deps.py", 5, "async def resolve_dependency("),
                         ("caller.py", 6, "    return await resolve_dependency(dep, group, model, kwargs)")],
                "possible": {}}
    raise KeyError(sym)


def _edit(root: str, fixes: bool, pre_edit_start: bool):
    gw = UGateway(root, _refs, fixes=fixes, pre_edit_start=pre_edit_start)
    args = {"path": "deps.py", "old": OLD, "new": ""}
    assert not gw.before(18, "edit_file", args).block
    p = os.path.join(root, "deps.py")
    text = open(p).read()
    assert OLD not in text                                # the simulation cannot apply it: the whitespace-fix path
    open(p, "w").write(text.replace(OLD.replace("        ", "    ", 1), "", 1))
    gw.after(18, "edit_file", args, "edited deps.py at line 7: replaced 1 lines with 0.", False)
    return gw


def test_pinned_behaviour_is_unchanged_without_the_switch(tmp_path):
    gw = _edit(_repo(tmp_path), fixes=True, pre_edit_start=False)
    assert gw.targets == []
    ev = [e for e in gw.events if e["type"] == "target_unresolved"]
    assert ev and ev[0]["qual"] == "resolve_dependency" and "found no target" in ev[0]["error"]


def test_the_header_parameter_line_maps_to_its_function(tmp_path):
    gw = _edit(_repo(tmp_path), fixes=True, pre_edit_start=True)
    assert not [e for e in gw.events if e["type"] == "target_unresolved"]
    assert [(t["q"], t["family"]) for t in gw.targets] == [("deps.resolve_dependency", "signature")]
    g = gw.targets[0]["gw"]
    assert g.param == "cleanup_group" and g.limit == 1
    assert ("caller.py", 6) in set(g.pending())           # the call still passing it positionally is a place
    assert g._pre_start is None                           # later reads are of the file on disk


def test_the_switch_reads_the_pre_edit_text_only_for_the_edited_file(tmp_path):
    gw = _edit(_repo(tmp_path), fixes=True, pre_edit_start=True)
    g = gw.targets[0]["gw"]
    assert "cleanup_group" not in g._text("deps.py").split("):", 1)[0]       # now: the live, edited file
