"""Phase 2.5 (docs/r4/phase2/PHASE2_5_HYBRID_CHECK.md): the hybrid benchmark's pure parts (definition chunks, RRF,
the budget packer, recall) and the external-decorator sibling fallback (`prism.impact.exemplar.
exemplar_for_decorator_head`)."""
import subprocess

import pytest

from harness.experiments.task_general.hybrid import CHUNK_MAX_LINES, chunk_text, file_chunks, pack, recall, rrf
from prism.cli import build_pipeline


# ---------------------------------------------------------------- chunks, fusion, packing
def test_file_chunks_split_functions_class_headers_and_methods():
    text = ("import os\n\n\n@decorate\ndef top():\n    return 1\n\n\nclass C:\n    x = 1\n\n"
            "    @property\n    def a(self):\n        return 2\n\n    def b(self):\n        return 3\n")
    assert file_chunks("m.py", text) == [("m.py", 4, 6), ("m.py", 9, 11), ("m.py", 12, 14), ("m.py", 16, 17)]
    assert file_chunks("cfg.py", "A = 1\nB = 2\n") == [("cfg.py", 1, 2)]          # no definition: the whole file
    assert file_chunks("bad.py", "def (:\n") == [("bad.py", 1, 1)]                # does not parse: the whole file


def test_chunk_text_has_a_header_and_a_cap():
    lines = [f"line {i}" for i in range(1, 101)]
    t = chunk_text(lines, 1, 100, "big.py")
    assert t.startswith("# big.py:1-100\nline 1\n")
    assert len(t.splitlines()) == 1 + CHUNK_MAX_LINES + 1 and "40 more lines" in t


def test_rrf_scores_by_reciprocal_rank_and_breaks_ties_by_first_list():
    # a: 1/61 + 1/62, c: 1/63 + 1/61, b: 1/62
    assert rrf([["a", "b", "c"], ["c", "a"]], k=60) == ["a", "c", "b"]
    assert rrf([["x"], ["y"]], k=60) == ["x", "y"]                                    # equal scores: list order
    assert rrf([[], ["only"]]) == ["only"]


def test_pack_skips_what_does_not_fit_and_keeps_going():
    units = [("f1", 3000), ("f2", 2000), ("f3", 900), ("f1", 50)]
    order, admitted, spent = pack(units, cost=lambda u: u[1], file_of=lambda u: u[0], budget=4000)
    assert order == ["f1", "f2", "f3"]
    assert admitted == {"f1", "f3"} and spent == 3950                                # f2 skipped, f3 and f1 again fit


def test_recall_counts_rank_and_budget_separately():
    r = recall({"g1", "g2"}, ["x", "g1", "y", "g2"], {"g2"})
    assert r["recall@1"] == 0 and r["recall@3"] == 0.5 and r["recall@5"] == 1.0 and r["recall@4k"] == 0.5
    assert recall(set(), ["x"], set())["recall@5"] is None


# ---------------------------------------------------------------- the external-decorator sibling fallback
FILES = {
    "app/__init__.py": "",
    "app/jobs.py": ("from twisted.internet.defer import inlineCallbacks\n\n\n@inlineCallbacks\ndef fetch(url):\n"
                    "    yield url\n\n\n@inlineCallbacks\ndef store(item):\n    yield item\n"),
    "app/other.py": ("from mylib.defer import inlineCallbacks\n\n\n@inlineCallbacks\ndef unrelated():\n"
                     "    yield 1\n\n\n@inlineCallbacks\ndef unrelated_too():\n    yield 2\n"),
    "app/models.py": ("import pydantic\n\n\n@pydantic.with_config(pydantic.ConfigDict(extra='allow'))\n"
                      "class A:\n    x: int = 0\n\n\n@pydantic.with_config(pydantic.ConfigDict(extra='forbid'))\n"
                      "class B:\n    y: int = 0\n"),
    "app/new_home.py": "from twisted.internet.defer import inlineCallbacks\n",
    "tests/test_jobs.py": "from app.jobs import fetch\n\n\ndef test_fetch():\n    assert list(fetch('u')) == ['u']\n",
}


@pytest.fixture(scope="module")
def repo(tmp_path_factory):
    root = tmp_path_factory.mktemp("p25") / "repo"
    for rel, text in FILES.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    subprocess.run(["git", "-C", str(root), "add", "-A"], check=True)
    subprocess.run(["git", "-C", str(root), "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "x"],
                   check=True)
    b, _ = build_pipeline(str(root), None, use_cache=False, tag=False)
    return b, str(root)


def test_decorator_origin_reads_the_files_imports(repo):
    from prism.impact.exemplar import decorator_origin
    b, root = repo
    assert decorator_origin(b, root, "app/jobs.py", "@inlineCallbacks") == "twisted.internet.defer.inlineCallbacks"
    assert decorator_origin(b, root, "app/other.py", "inlineCallbacks") == "mylib.defer.inlineCallbacks"
    assert decorator_origin(b, root, "app/models.py", "pydantic.with_config(x)") == "pydantic.with_config"
    assert decorator_origin(b, root, None, "inlineCallbacks") == "inlineCallbacks"   # no file: as written


def test_fallback_groups_siblings_by_the_imported_decorator(repo):
    from prism.impact.exemplar import exemplar_for_decorator_head
    b, root = repo
    ex = exemplar_for_decorator_head(b, root, "@inlineCallbacks", "app/new_home.py")
    assert ex is not None and ex.sibling == "app.jobs.fetch"                         # the tested one of the twisted two
    assert ex.considered == 2                                                        # mylib's look-alikes left out
    assert {"definition", "decorator", "test"} <= ex.covers()
    cls = exemplar_for_decorator_head(b, root, "pydantic.with_config(pydantic.ConfigDict(extra='allow'))")
    assert cls is not None and cls.sibling in ("app.models.A", "app.models.B")
    assert exemplar_for_decorator_head(b, root, "@no_such_decorator") is None


def test_head_origin_and_external_classification(tmp_path):
    from harness.experiments.task_general.hybrid import head_origin, is_external
    root = tmp_path / "w"
    (root / "app").mkdir(parents=True)
    (root / "app" / "jobs.py").write_text(
        "from twisted.internet.defer import inlineCallbacks as ic\nimport pydantic\nfrom app.registry import route\n"
        "\n\nclass Local:\n    pass\n")
    (root / "app" / "registry.py").write_text("def route(p):\n    return lambda f: f\n")
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    subprocess.run(["git", "-C", str(root), "add", "-A"], check=True)
    subprocess.run(["git", "-C", str(root), "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "x"],
                   check=True)
    sha = subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    inst = {"commit": sha}
    docs = {"app/jobs.py": "", "app/registry.py": ""}

    def origin(dec):
        return head_origin(str(root), inst, {"file": "app/jobs.py", "decorator": dec})
    assert origin("@ic") == "twisted.internet.defer.inlineCallbacks"            # through the alias
    assert origin("@pydantic.with_config(pydantic.ConfigDict())") == "pydantic.with_config"
    assert origin("@route('/x')") == "app.registry.route"
    assert origin("@Local.validator") is None                                     # a local class: not imported
    assert is_external("twisted.internet.defer.inlineCallbacks", docs)
    assert is_external("pydantic.with_config", docs)
    assert not is_external("app.registry.route", docs) and not is_external(None, docs)


def test_fallback_origin_override_matches_through_the_siblings_imports(repo):
    from prism.impact.exemplar import exemplar_for_decorator_head
    b, root = repo
    ex = exemplar_for_decorator_head(b, root, "@ic", origin="twisted.internet.defer.inlineCallbacks")
    assert ex is None                                                              # no sibling writes `@ic`
    ex = exemplar_for_decorator_head(b, root, "@inlineCallbacks", origin="mylib.defer.inlineCallbacks")
    assert ex is not None and ex.sibling.startswith("app.other.")                  # the other origin's family
