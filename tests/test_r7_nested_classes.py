"""R7: Python nested classes are classes named by their full class path, their inheritance is linked, unresolved
bases are recorded as discovery limits, and an unresolved `self.m()` is never a confident edge to a guessed node
(`src/prism/graph/concrete_builder.py`; `docs/R1_R7_IMPLEMENTATION.md`, R7)."""
import pytest

from prism.cli import build_pipeline

FILES = {
    "pkg/__init__.py": "",
    "pkg/base.py": """
class Dialect:
    class Parser:
        def bound(self):
            return 1

        def rng(self):
            return self.bound()

    class Tokenizer:
        def tok(self):
            return 0


class Top:
    def bound(self):
        return 2


class A:
    class B:
        class C:
            def deep(self):
                return 3
""",
    "pkg/child.py": """
import typing

from pkg import base
from pkg.base import A, Dialect, Top


class Child(Dialect):
    class Parser(Dialect.Parser):
        def rng(self):
            return self.bound()


class Flat(Top):
    def go(self):
        return self.bound()


class Mod(base.Top):
    def go(self):
        return self.bound()


class Deeper(A.B.C):
    def run(self):
        return self.deep()


class One:
    class Meta:
        def m(self):
            return 1


class Two:
    class Meta:
        def m(self):
            return 2
""",
    "pkg/limits.py": """
import typing

from pkg import base


class Unknown(NotDefinedAnywhere):
    def go(self):
        return self.only_elsewhere()


class MissingInRepo(base.Missing):
    def go(self):
        return self.only_elsewhere()


class Ext(Exception):
    def go(self):
        return self.with_traceback(None)


class Tuple3(typing.NamedTuple):
    a: int


class Hooked:
    def run(self):
        return self.process()


class Impl(Hooked):
    def process(self):
        return 1
""",
    "pkg/other.py": """
class Elsewhere:
    def only_elsewhere(self):
        return 0
""",
}


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    root = tmp_path_factory.mktemp("r7")
    for rel, text in FILES.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text.lstrip("\n"))
    builder, _tags = build_pipeline(str(root), None, use_cache=False)
    return builder


def _edges(b, src, relation):
    return {d: e for _s, d, e in b.graph.out_edges(src, data=True) if e.get("relation") == relation}


def test_nested_classes_are_classes_with_full_paths(built):
    st = built.symbol_table
    for q in ("pkg.base.Dialect.Parser", "pkg.base.Dialect.Tokenizer", "pkg.child.Child.Parser", "pkg.base.A.B",
              "pkg.base.A.B.C"):
        assert st.get(q) is not None and st.get(q).kind == "class", q
    assert st.get("pkg.base.Dialect.Parser.bound").kind == "method"
    assert st.get("pkg.base.A.B.C.deep").kind == "method"
    assert st.get("pkg.base.Parser.bound") is None                     # the old, never-registered owner


def test_nested_class_inheritance_and_self_call(built):
    assert "pkg.base.Dialect.Parser" in _edges(built, "pkg.child.Child.Parser", "EXTENDS")
    calls = _edges(built, "pkg.child.Child.Parser.rng", "CALLS")
    assert "pkg.base.Dialect.Parser.bound" in calls and calls["pkg.base.Dialect.Parser.bound"].get("kind") is None


def test_inheritance_through_multiple_nesting_levels(built):
    assert "pkg.base.A.B.C" in _edges(built, "pkg.child.Deeper", "EXTENDS")
    assert "pkg.base.A.B.C.deep" in _edges(built, "pkg.child.Deeper.run", "CALLS")


def test_attribute_qualified_and_flat_bases_regression(built):
    assert "pkg.base.Top" in _edges(built, "pkg.child.Mod", "EXTENDS")
    assert "pkg.base.Top" in _edges(built, "pkg.child.Flat", "EXTENDS")
    assert "pkg.base.Top.bound" in _edges(built, "pkg.child.Flat.go", "CALLS")
    assert "pkg.base.Top.bound" in _edges(built, "pkg.child.Mod.go", "CALLS")


def test_same_named_nested_classes_stay_distinct(built):
    st = built.symbol_table
    assert st.get("pkg.child.One.Meta.m") is not None and st.get("pkg.child.Two.Meta.m") is not None
    assert not [q for q in st.all_qualified_names() if q.startswith("pkg.child.Meta")]


def test_nested_classes_are_not_overrides_of_each_other(built):
    assert "pkg.base.Dialect.Parser" not in _edges(built, "pkg.child.Child.Parser", "OVERRIDES")


def test_unresolved_bases_are_recorded_as_limits(built):
    nodes = built.graph.nodes
    assert nodes["pkg.limits.Unknown"].get("unresolved_bases") == ["NotDefinedAnywhere"]
    assert nodes["pkg.limits.MissingInRepo"].get("unresolved_bases") == ["base.Missing"]
    for external in ("pkg.limits.Ext", "pkg.limits.Tuple3", "pkg.child.Flat", "pkg.child.Child.Parser"):
        assert not nodes[external].get("unresolved_bases"), external


def test_unresolved_self_call_is_a_possible_edge_with_a_reason(built):
    for cls in ("Unknown", "MissingInRepo"):
        calls = _edges(built, f"pkg.limits.{cls}.go", "CALLS")
        e = calls.get("pkg.other.Elsewhere.only_elsewhere")
        assert e is not None and e["kind"] == "TENTATIVE_CALL" and e["via"] == "name_match"
        assert "could not resolve" in e["reason"] and f"pkg.limits.{cls}" in e["reason"]


def test_no_phantom_confident_references(built):
    """A confident call to a name the index does not define is allowed only for a method inherited from an external
    base (`Ext(Exception)`'s `self.with_traceback()`: the external node `pkg.limits.Ext.with_traceback`, as before R7;
    the offline summaries resolve it through the base's headers). Never for a guess inside the repository."""
    st = set(built.symbol_table.all_qualified_names())
    nodes = built.graph.nodes
    for src, dst, e in built.graph.edges(data=True):
        if e.get("relation") == "CALLS" and src.startswith("pkg.") and e.get("kind") != "TENTATIVE_CALL" \
                and dst.startswith("pkg.") and dst not in st:
            owner = dst.rsplit(".", 1)[0]
            assert nodes[dst].get("external") and nodes[owner].get("external_bases"), (src, dst)
    assert "pkg.limits.Unknown.only_elsewhere" not in built.graph
    assert "pkg.limits.MissingInRepo.only_elsewhere" not in built.graph
    assert list(_edges(built, "pkg.limits.Ext.go", "CALLS")) == ["pkg.limits.Ext.with_traceback"]
    assert built.graph.nodes["pkg.limits.Ext.with_traceback"]["external"] is True


def test_legacy_nested_names_still_resolve(built):
    from prism.graph.legacy_names import legacy_form, resolve_legacy
    st = built.symbol_table
    assert legacy_form(st.get("pkg.base.Dialect.Parser.bound")) == "pkg.base.Parser.bound"
    assert legacy_form(st.get("pkg.base.Top.bound")) is None                      # not nested: unchanged
    assert resolve_legacy(st, "pkg.base.Parser.bound") == "pkg.base.Dialect.Parser.bound"
    assert resolve_legacy(st, "pkg.child.Meta.m") is None                         # One.Meta and Two.Meta: never guessed
    assert resolve_legacy(st, "pkg.base.Top.bound") is None                       # exists: exact lookup wins


def test_hook_defined_only_in_subclasses_stays_possible(built):
    e = _edges(built, "pkg.limits.Hooked.run", "CALLS").get("pkg.limits.Impl.process")
    assert e is not None and e["kind"] == "TENTATIVE_CALL" and e["reason"] == "defined only in subclasses"
