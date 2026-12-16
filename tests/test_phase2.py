"""Phase 2 (docs/r4/phase2/PHASE2_VERIFY.md; the PRISM_GW_S arm): the wiring graph (`prism.graph.wiring`), the two-way
slicer (`prism.slicer.bidirectional`), the four-axis sibling exemplar (`prism.impact.exemplar`) and their surfacing in
the menu tools. Every switch is off by default; the other arms are unchanged."""
import os
import subprocess

import pytest

from prism.cli import build_pipeline

FILES = {
    # a decorator registry, a call registry and signals with constant keys
    "app/registry.py": ("HANDLERS = {}\n\n\n"
                        "def route(path):\n    def wrap(fn):\n        HANDLERS[path] = fn\n        return fn\n    return wrap\n\n\n"
                        "def register_hook(kind, fn):\n    HANDLERS[kind] = fn\n"),
    "app/signals.py": "item_saved = object()\nitem_dropped = object()\n",
    "app/bus.py": ("class Bus:\n    def __init__(self):\n        self.listeners = {}\n\n"
                   "    def connect(self, handler, signal):\n        self.listeners.setdefault(signal, []).append(handler)\n\n"
                   "    def send(self, signal, **kw):\n        for h in self.listeners.get(signal, []):\n            h(**kw)\n"),
    "app/models.py": ("from dataclasses import dataclass\n\n\n"
                      "@dataclass\nclass User:\n    name: str\n    email: str\n    age: int = 0\n\n\n"
                      "class Order:\n    total: float\n    note: str = ''\n\n    def describe(self):\n        return self.note\n"),
    "app/views.py": ("from app.registry import route, register_hook\nfrom app.models import User\n"
                     "from app import signals\nfrom app.bus import Bus\n\n"
                     "bus = Bus()\n\n\n"
                     "@route('/users')\ndef list_users(user: User):\n    return user.name\n\n\n"
                     "@route('/users/<id>')\ndef get_user(user: User):\n    check_email(user)\n    return user.email\n\n\n"
                     "def check_email(user: User):\n    if '@' not in user.email:\n        raise ValueError(user.email)\n\n\n"
                     "def save(user: User):\n    user.email = user.email.lower()\n    bus.send(signals.item_saved, user=user)\n\n\n"
                     "def on_saved(user):\n    return user\n\n\n"
                     "bus.connect(on_saved, signal=signals.item_saved)\n"
                     "register_hook('audit', on_saved)\n"),
    "app/serializers.py": ("from app.models import User\n\n\n"
                           "def dump_user(u):\n    return {'name': u.name, 'email': getattr(u, 'email')}\n\n\n"
                           "def load_user(data):\n    return User(name=data['name'], email=data['email'])\n\n\n"
                           "def other(thing):\n    return thing.total\n"),
    "app/__init__.py": "from app.models import User, Order\n\n__all__ = ['User', 'Order']\n",
    "app/factory.py": ("from app.registry import route\nfrom pydantic import field_validator\n\n\n"
                       "def make_app():\n    @route('/health')\n    def health():\n        return 'ok'\n    return health\n\n\n"
                       "class Model:\n    x: int\n\n    @field_validator('x')\n    def check_x(cls, v):\n        return v\n"),
    "app/http.py": "def get(path):\n    def wrap(fn):\n        return fn\n    return wrap\n",
    "app/api.py": "from app.http import get\n\n\n@get('/items')\ndef items():\n    return []\n",
    "app/wrappers.py": "def audited(fn):\n    return fn\n",
    "app/ops.py": ("from app.wrappers import audited\n\n\n@audited\ndef op_one():\n    return 1\n\n\n"
                   "@audited\ndef op_two():\n    return 2\n\n\n@property\ndef plain():\n    return 3\n\n\n"
                   "@audited\nclass OpThree:\n    pass\n"),
    "tests/test_ops.py": "from app.ops import op_one\n\n\ndef test_op_one():\n    assert op_one() == 1\n",
    "tests/test_api.py": "def test_items(client):\n    assert client.get('/items').json() == []\n",
    "app/store.py": "class Store:\n    def route(self, key):\n        return key\n",
    "docs/example_app.py": ("from app.registry import route\n\n\n"
                            "@route('/docs')\ndef doc_example():\n    return 'doc'\n"),
    "tests/test_views.py": ("from app.views import list_users, get_user, save\nfrom app.models import User\n\n\n"
                            "def test_list_users():\n    assert list_users(User('a', 'a@x')) == 'a'\n\n\n"
                            "def test_get_user():\n    assert get_user(User('a', 'a@x')) == 'a@x'\n"),
}


@pytest.fixture(scope="module")
def repo(tmp_path_factory):
    root = tmp_path_factory.mktemp("p2") / "repo"
    for rel, text in FILES.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    subprocess.run(["git", "-C", str(root), "add", "-A"], check=True)
    subprocess.run(["git", "-C", str(root), "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "x"],
                   check=True)
    return root


@pytest.fixture(scope="module")
def built(repo):
    b, _ = build_pipeline(str(repo), None, use_cache=False, tag=False)
    from prism.graph.wiring import wiring_of
    return b, wiring_of(b, str(repo)), str(repo)


def _q(b, leaf):
    hits = [s.qualified_name for s in b.symbol_table if s.qualified_name.endswith("." + leaf)]
    assert hits, leaf
    return sorted(hits, key=len)[0]


# ---------------------------------------------------------------- the wiring graph
def test_registrations_from_decorators_and_calls(built):
    from prism.graph.wiring import REGISTERS, ROUTES
    b, w, _ = built
    lu, gu, on = _q(b, "list_users"), _q(b, "get_user"), _q(b, "on_saved")
    regs = {(x.src, x.relation) for x in w.registrations_of(lu)}
    assert ("key:/users", ROUTES) in regs and any(r == REGISTERS for _s, r in regs)
    assert gu in w.peers(lu)                                             # registered the same way
    hooks = [x for x in w.registrations_of(on) if x.relation == REGISTERS]
    assert any(x.file == "app/views.py" and x.line == 35 for x in hooks)  # register_hook('audit', on_saved)


def test_nested_handlers_and_model_validators_are_registered(built):
    from prism.graph.wiring import READS_FIELD, REGISTERS, field_node
    b, w, _ = built
    health = _q(b, "health")
    assert [(x.src, x.file) for x in w.registrations_of(health) if x.relation == REGISTERS] == [
        ("reg:route", "app/factory.py")]                                  # defined inside make_app
    assert not [x for x in w.registrations_of(_q(b, "make_app")) if x.relation == REGISTERS]
    chk = _q(b, "check_x")
    assert [x.src for x in w.registrations_of(chk)] == ["reg:Model.field_validator"]
    assert any(x.dst == field_node(_q(b, "Model"), "x") and x.relation == READS_FIELD for x in w.wires_out(chk))


def test_signals_resolve_constants_not_strings(built):
    from prism.graph.wiring import EMITS, LISTENS
    b, w, _ = built
    sv, on = _q(b, "save"), _q(b, "on_saved")
    emitted = [x.dst for x in w.wires_out(sv, (EMITS,))]
    assert emitted == [f"key:{_q(b, 'item_saved')}"]                    # the constant, resolved to its symbol
    assert any(x.src == emitted[0] and x.provenance == "ast" for x in w.wires_in(on, (LISTENS,)))
    assert not w.wires_in(on, (LISTENS,))[0].src.endswith("item_dropped")


def test_fields_declared_read_and_written(built):
    from prism.graph.wiring import READS_FIELD, WRITES_FIELD, field_node
    b, w, _ = built
    user = _q(b, "User")
    assert set(w.fields_of(user)) == {"name", "email", "age"}
    email = field_node(user, "email")
    readers = {(x.src.rsplit(".", 1)[-1], x.relation, x.provenance) for x in w.wires_in(email)}
    assert ("check_email", READS_FIELD, "ast") in readers                # `user: User` annotation
    assert ("save", WRITES_FIELD, "ast") in readers
    assert ("dump_user", READS_FIELD, "lexical") in readers              # getattr(u, 'email'): a string key
    assert ("load_user", WRITES_FIELD, "ast") in readers                 # User(email=...)


def test_same_field_name_on_another_model_is_not_matched(built):
    from prism.graph.wiring import field_node
    b, w, _ = built
    order = _q(b, "Order")
    # serializers.py names `total` on an untyped receiver but never imports Order: no lexical match
    assert not [x for x in w.wires_in(field_node(order, "total")) if x.file == "app/serializers.py"]


def test_reexports_from_package_barrel(built):
    b, w, _ = built
    user = _q(b, "User")
    assert [(x.file, x.line) for x in w.reexports_of(user)] == [("app/__init__.py", 1)]


def test_wiring_is_not_built_unless_asked(repo):
    b, _ = build_pipeline(str(repo), None, use_cache=False, tag=False)
    assert getattr(b, "_prism_wiring", None) is None


# ---------------------------------------------------------------- two-way slicing
TRACE = """Traceback (most recent call last):
  File "/ci/checkout/tests/test_views.py", line 10, in test_get_user
    assert get_user(User('a', 'a@x')) == 'a@x'
  File "/ci/checkout/app/views.py", line 16, in get_user
    check_email(user)
  File "/ci/checkout/app/views.py", line 21, in check_email
    raise ValueError(user.email)
ValueError: a@x
"""


def test_traceback_frames_map_to_definitions(built):
    from prism.slicer.bidirectional import parse_traceback
    b, _w, root = built
    frames = parse_traceback(TRACE, b, root)
    assert [(f.file, f.line, f.qname.rsplit(".", 1)[-1], f.is_test) for f in frames] == [
        ("tests/test_views.py", 10, "test_get_user", True), ("app/views.py", 16, "get_user", False),
        ("app/views.py", 21, "check_email", False)]
    short = parse_traceback("app/views.py:21: in check_email\n    raise ValueError(user.email)\nE   ValueError", b, root)
    assert short and short[0].qname.endswith("check_email")


def test_backward_slice_reaches_the_writer_of_the_state_read(built):
    from prism.slicer.bidirectional import traceback_slice
    b, _w, root = built
    sl = traceback_slice(b, root, TRACE)
    names = [it.qname.rsplit(".", 1)[-1] for it in sl.items]
    assert names[0] == "check_email"                         # the innermost frame first
    assert names.index("get_user") < names.index("save")     # an outer frame before a writer of `email`
    assert "save" in names and "load_user" in names          # who wrote the field the failing frame reads


def test_forward_slice_from_a_field_groups_consumers_by_role(built):
    from prism.graph.wiring import field_node
    from prism.slicer.bidirectional import forward_slice
    b, _w, root = built
    sl = forward_slice(b, root, field_node(_q(b, "User"), "email"))
    roles = {it.qname.rsplit(".", 1)[-1]: it.role for it in sl.items}
    assert roles["check_email"] == "validation" and roles["dump_user"] == "serialization"
    assert roles["get_user"] == "handler"                    # a reader that is registered
    assert roles.get("test_get_user") == "test"              # one call hop beyond the reader


# ---------------------------------------------------------------- the exemplar
def test_exemplar_for_a_registry_packs_definition_registration_and_test(built):
    from prism.impact.exemplar import exemplar_for
    b, _w, root = built
    ex = exemplar_for(b, root, _q(b, "route"), budget=600)
    assert ex.sibling.rsplit(".", 1)[-1] in ("list_users", "get_user")
    assert ex.covers() == {"definition", "registration", "test"}
    assert ex.tokens <= 600
    assert any(p.kind == "test" and p.where.startswith("tests/test_views.py") for p in ex.parts)


def test_exemplar_prefers_a_registered_sibling_with_a_test(built):
    from prism.impact.exemplar import pick_exemplar
    b, _w, root = built
    ranked = pick_exemplar(b, root, _q(b, "list_users"))
    assert ranked[0][0].endswith("get_user")                 # registered the same way, and tested


def test_exemplar_respects_a_tight_budget(built):
    from prism.impact.exemplar import exemplar_for
    b, _w, root = built
    ex = exemplar_for(b, root, _q(b, "route"), budget=60)
    assert "definition" in ex.covers()                       # never dropped: compressed instead
    assert ex.tokens <= 60 or all(p.compressed for p in ex.parts if p.kind == "definition")


# ---------------------------------------------------------------- surfacing (PRISM_GW_S) and the other arms
def _layer(tmp_path, root, phase2):
    from harness.experiments.r3.tools import ToolLayer
    from harness.experiments.r3.working_index import WorkingIndex
    wi = WorkingIndex(str(root), str(tmp_path / ("s" if phase2 else "r")), incremental=True, lazy_tags=True)
    layer = ToolLayer(wi, lazy_install=True)
    layer.menu, layer.route_symbols = True, True
    if phase2:
        from harness.experiments.r3.runner import phase2_tools
        phase2_tools(layer)
    return wi, layer


def test_change_context_sections_only_in_phase2(tmp_path, repo):
    outs = {}
    for p2 in (False, True):
        wi, layer = _layer(tmp_path, repo, p2)
        try:
            outs[p2] = (layer.call("prism_change_context", symbol="app.views.get_user"),
                        layer.call("prism_change_context", symbol="app.models.User"),
                        layer.call("prism_find_references", symbol="app.models.User"),
                        layer.failure_slice(TRACE))
        finally:
            layer.close()
            wi.close()
    r, s = outs[False], outs[True]
    assert "What it relies on" not in r[0] and "Wiring" not in r[0] and "Example to follow" not in r[0]
    assert "`app.views.check_email` can raise `ValueError`" in s[0]               # section 5, back
    assert "registered by `" in s[0] and "Example to follow: `app.views.list_users`" in s[0]
    assert "Who reads, writes or builds its fields" in s[1] and "re-exported by app/__init__.py:1" in s[1]
    assert "Also connected" in s[2] and "app/serializers.py" in s[2] and "Also connected" not in r[2]
    assert s[0].startswith(r[0].split("Every place to change")[0][:200])  # the Phase 1 answer is kept, in front
    assert s[3].startswith("PRISM slice from this failure") and "`app.views.check_email`" in s[3]


def test_gateway_failure_slice_off_by_default():
    from prism.gateway.gateway import Gateway
    assert Gateway.__init__.__code__.co_varnames  # constructed by the runner; the attribute defaults to None
    src = open(os.path.join(os.path.dirname(__file__), "..", "src", "prism", "gateway", "gateway.py")).read()
    assert "self.failure_slice = None" in src


def test_arm_registered_as_a_menu_and_gateway_variant():
    from harness.experiments.r3 import loop, runner
    assert "PRISM_GW_S" in loop.MENU_ARMS and loop.GW_VARIANTS["PRISM_GW_S"] == "PRISM_GW"
    assert "PRISM_GW_S" in runner.HISTORY_ARMS
    src = open(runner.__file__).read()
    assert 'if version == "PRISM_GW_S":' in src and "phase2_gateway(gateway, layer)" in src


def test_line_kinds_tolerates_a_line_past_the_end(tmp_path):
    """A reference whose line is past the end of the file (seen on pendulum in the benchmark) gets the edge's kinds
    instead of an IndexError."""
    from types import SimpleNamespace
    from harness.experiments.r3.tools import ToolLayer
    (tmp_path / "m.py").write_text("import os\nx = 1\n")
    layer = object.__new__(ToolLayer)
    layer.wi = SimpleNamespace(shadow=str(tmp_path))
    layer._view = None
    layer._lines = lambda p: open(p).read().splitlines()
    assert layer._line_kinds(["call"], "m.py", 9) == ["call"]
    assert layer._line_kinds(["import", "call"], "m.py", 1) == ["import"]


def test_single_name_registry_matches_its_handlers_only(built):
    """`@route` makes a `reg:route` node: a query about the decorator finds its handlers; a method that happens to
    be called `route` does not."""
    b, w, root = built
    handlers = {x.dst for x in w.handlers_of(_q(b, "registry.route"))}
    assert {_q(b, "list_users"), _q(b, "get_user"), _q(b, "health")} <= handlers
    assert w.handlers_of(_q(b, "Store.route")) == []


def test_exemplar_prefers_product_code_over_docs(built):
    from prism.impact.exemplar import _outside_product, pick_exemplar
    b, _w, root = built
    assert _outside_product(b, root, _q(b, "doc_example")) and not _outside_product(b, root, _q(b, "list_users"))
    ranked = [q for q, _why, _k in pick_exemplar(b, root, _q(b, "registry.route"))]
    assert _q(b, "doc_example") in ranked and ranked.index(_q(b, "doc_example")) == len(ranked) - 1


def test_http_verb_route_registration(built):
    from prism.graph.wiring import REGISTERS, ROUTES
    b, w, _ = built
    regs = {(x.src, x.relation) for x in w.registrations_of(_q(b, "api.items"))}
    assert ("key:/items", ROUTES) in regs and ("reg:get", REGISTERS) in regs
    assert [x.dst for x in w.handlers_of(_q(b, "http.get"))] == [_q(b, "api.items")]
    assert w.handlers_of(_q(b, "Store.route")) == []


def test_wrapper_decorator_family_and_its_exemplar(built):
    """A decorator that wraps rather than registers groups the definitions it decorates; builtins (`property`) do
    not; the exemplar for it shows the decorator line as such, never as a registration."""
    from prism.impact.exemplar import exemplar_for
    b, w, root = built
    fam = [q for q, _f, _ln in w.decorated_with(_q(b, "audited"))]
    assert fam == [_q(b, "op_one"), _q(b, "op_two"), _q(b, "OpThree")]   # functions and classes alike
    assert not w.decorator_families(_q(b, "plain"))
    ex = exemplar_for(b, root, _q(b, "audited"))
    assert ex.sibling == _q(b, "op_one")                               # the one a test reaches
    assert ex.covers() == {"definition", "decorator", "test"} and "registration" not in ex.covers()


def test_route_handler_test_found_by_its_path(built):
    from prism.impact.exemplar import exemplar_for, tests_by_route
    b, _w, root = built
    assert tests_by_route(b, root, _q(b, "api.items")) == [_q(b, "test_items")]
    ex = exemplar_for(b, root, _q(b, "http.get"))
    assert ex.sibling == _q(b, "api.items") and {"definition", "registration", "test"} <= ex.covers()
