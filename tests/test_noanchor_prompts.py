"""The no-anchor prompt scrubber (docs/r4/phase4/NO_ANCHOR_DESIGN.md §3)."""
from harness.experiments.r4.noanchor.prompts import scrub

GOLD = ["src/fastmcp/server/transforms/__init__.py::Transform", "src/fastmcp/server/server.py::FastMCP.add_transform"]
FILES = ["src/fastmcp/server/transforms/__init__.py", "src/fastmcp/server/server.py"]
DEFS = {"Transform", "add_transform", "FastMCP", "wrap_transform", "TransformImpl_old"}
KW = dict(anchors=GOLD[:1], gold_functions=GOLD, gold_files=FILES, repo_defs=DEFS)


def test_a_behavioural_rename_request_passes():
    text = ("The base class for objects that rewrite the tools, prompts and resources a server exposes should be "
            "called TransformImpl from now on. Update every place in the project that refers to it, tests included.")
    s = scrub(text, allowed=["TransformImpl"], **KW)
    assert s["ok"], s


def test_names_paths_lines_and_backticks_are_rejected():
    assert not scrub("Rename the Transform class used by the server so that it reads better for new users of the "
                     "project and its tests.", allowed=["TransformImpl"], **KW)["ok"]
    bad = scrub("In src/fastmcp/server.py at line 68 the `add_transform` helper of FastMCP misbehaves when called "
                "twice in a row by a provider.", **KW)
    assert not bad["ok"]
    joined = " ".join(bad["violations"])
    for part in ("file path", "line number", "backticks", "add_transform", "FastMCP"):
        assert part in joined, (part, joined)


def test_copied_docstring_is_rejected():
    s = scrub("When the server starts it should apply each registered change to the list of exposed components in "
              "order and report failures clearly.", copy_sources=["Apply each registered change to the list of exposed"
                                                                  " components."], **KW)
    assert not s["ok"] and any("copies" in v for v in s["violations"])
