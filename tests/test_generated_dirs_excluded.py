"""PRISM's generated `.prism/` caches are never indexed nor reported as text mentions (docs/r4/phase2/
PHASE2_5_HYBRID_CHECK.md, section 1): their contents vary between runs, which made `prism_find_references` answers
nondeterministic (docs/architecture/OPTION_A_VERIFY.md)."""
import subprocess


def _repo(tmp_path):
    root = tmp_path / "r"
    (root / "pkg").mkdir(parents=True)
    (root / "pkg" / "__init__.py").write_text("")
    (root / "pkg" / "core.py").write_text("def frobnicate(x):\n    return x\n")
    (root / "notes.md").write_text("Call frobnicate before saving.\n")
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    subprocess.run(["git", "-C", str(root), "add", "-A"], check=True)
    subprocess.run(["git", "-C", str(root), "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "x"],
                   check=True)
    # generated after the commit, untracked, as PRISM writes them
    for d in (root / ".prism", root / "pkg" / ".prism"):
        d.mkdir()
        (d / "flow_cache.json").write_text('{"pkg.core.frobnicate": ["frobnicate"]}\n')
        (d / "cached.py").write_text("frobnicate = 1\n")
    return root


def test_text_mentions_skip_generated_dirs(tmp_path):
    from prism.gateway.text_mentions import mentions
    root = _repo(tmp_path)
    m = mentions(str(root), "pkg/core.py", "frobnicate", None, set())
    assert ".prism" not in repr(m)
    assert m["bare"] == {"docs": 1}                     # notes.md only: no `other` (json) mention from .prism/
    assert m["code_unresolved"][1] == 1                 # pkg/core.py only: not .prism/cached.py nor pkg/.prism/


def test_indexing_skips_generated_dirs(tmp_path):
    from prism.cli import IGNORED_DIRS, discover_files
    root = _repo(tmp_path)
    found = discover_files(str(root))
    assert ".prism" in IGNORED_DIRS
    assert not any("/.prism/" in f for f in found) and any(f.endswith("pkg/core.py") for f in found)
