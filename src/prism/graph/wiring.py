"""Framework, field and re-export edges: the wiring graph (TASK_GENERAL_PRISM_AUDIT.md section 4.3, Proposal 3;
docs/r4/phase2/PHASE2_VERIFY.md).

A separate graph next to `builder.graph` (calls) and `builder.reference_graph` (uses): nothing here changes how a
call resolves, and it is built only when asked for (`wiring_of`), so an index that never asks pays nothing. Every
edge carries where it was read (`file`, `line`), how (`provenance`: `ast` = resolved through the index, `lexical` =
matched by name or string key only) and a `confidence` in (0, 1].

| relation | from -> to | read from |
|---|---|---|
| `REGISTERS` | `reg:<registry>` -> handler | a decorator `prism.graph.entry_points` classifies as registering (its own source says it hands the function to a registry, or route evidence); a call whose callee is a registration verb (`REGISTER_VERBS`) given a repository function or class |
| `ROUTES` | `key:<literal>` -> handler | the path / name literal of such a registration (`"/users/<id>"`, `"user.created"`) |
| `EMITS` | function -> `key:<signal>` | a call whose callee leaf is an emission verb (`EMIT_VERBS`) with a string literal or a resolved constant as the signal |
| `LISTENS` | `key:<signal>` -> handler | a call whose callee leaf is a subscription verb (`LISTEN_VERBS`) given a handler and a signal |
| `DECLARES_FIELD` | class -> `field:<class>.<name>` | class-level annotated assignments (not `ClassVar`, `Final` or upper-case constants), `name = field(...)` / `Field(...)` / `fields.X(...)` / `attr.ib(...)`-shaped assignments, and `self.name = ...` in the class's own methods |
| `READS_FIELD` / `WRITES_FIELD` | function -> `field:...` | `self.f` / `cls.f`; `x.f` where `x`'s class is known (a parameter annotation, `x = C(...)` in the same function); `C(f=...)` (a write); string keys `x["f"]`, `getattr(x, "f")`, `setattr(...)`, `.get("f")`, `data_key="f"`, `@validates("f")` (lexical); `x.f` on an unknown receiver (lexical) |
| `REEXPORTS` | `module:<file>` -> symbol | `ExportRegistry` entries of package `__init__` modules and of names in a module's `__all__` |

**Lexical matches are bounded** (the audit's "name-only field matches explode on common names"): a name-only field
read counts only when the reader's file imports or names the declaring class or its module, and only for a field
name at most `MAX_DECLARERS` classes declare; dunder names never count.

Python only for now. The JS/TS registrations `prism.graph.registrations` reads (Express, tRPC) become `REGISTERS` /
`ROUTES` edges through `find_entry_points`; JS/TS fields are not read.
"""
from __future__ import annotations

import ast
import os
from collections import defaultdict
from dataclasses import dataclass

REGISTERS, ROUTES, EMITS, LISTENS = "REGISTERS", "ROUTES", "EMITS", "LISTENS"
DECLARES_FIELD, READS_FIELD, WRITES_FIELD, REEXPORTS = "DECLARES_FIELD", "READS_FIELD", "WRITES_FIELD", "REEXPORTS"
RELATIONS = (REGISTERS, ROUTES, EMITS, LISTENS, DECLARES_FIELD, READS_FIELD, WRITES_FIELD, REEXPORTS)

#: The one configurable table (the audit's mitigation for framework variety): callee leaves that register,
#: emit or subscribe. Everything else is read from the code.
REGISTER_VERBS = ("register", "add_url_rule", "add_route", "add_api_route", "add_handler", "add_middleware",
                  "add_tool", "add_resource", "add_prompt", "add_command", "add_hook", "add_plugin", "add_view",
                  "add_websocket_route", "include_router", "route", "mount", "hook", "use", "attach")
EMIT_VERBS = ("emit", "send", "send_catch_log", "send_catch_log_deferred", "send_robust", "dispatch", "publish",
              "fire", "trigger", "notify")
#: decorator leaves that register what they decorate, when the entry-point reader could not read the decorator's own
#: source (an instance method of a framework object, `@mcp.tool`, `@app.command`)
DECORATOR_VERBS = ("tool", "resource", "prompt", "command", "task", "handler", "middleware", "plugin", "listener",
                   "subscriber", "on_event", "exception_handler", "websocket", "event", "hookimpl", "callback")
# decorators that say how a definition behaves, not how it is hooked in: never a sibling family
DECORATOR_NOISE = {"property", "setter", "getter", "deleter", "staticmethod", "classmethod", "cached_property",
                   "abstractmethod", "overload", "override", "final", "wraps", "contextmanager", "asynccontextmanager",
                   "lru_cache", "cache", "dataclass", "total_ordering", "singledispatch", "singledispatchmethod",
                   "deprecated", "no_type_check", "runtime_checkable", "abstractproperty", "fixture", "mark",
                   "parametrize", "skip", "skipif", "xfail", "usefixtures"}
# route decorators named by the HTTP method (`@get("/x")`, `@app.post("/x")`): a registration only with a path argument
HTTP_VERBS = ("get", "post", "put", "patch", "delete", "head", "options", "trace", "api_route")
LISTEN_VERBS = ("connect", "on", "subscribe", "add_listener", "listen", "receiver", "add_signal_handler")
FIELD_CALL_LEAVES = ("field", "Field", "ib", "attrib", "Column", "mapped_column", "PrivateAttr", "Attribute",
                     "relationship", "ForeignKey")
FIELD_CALL_BASES = ("fields", "attr", "attrs", "dataclasses", "pydantic", "models", "sa", "orm", "msgspec")
STRING_KEY_CALLS = ("getattr", "setattr", "hasattr", "delattr")
STRING_KEY_KWARGS = ("data_key", "attribute", "load_from", "dump_to", "alias", "validation_alias",
                     "serialization_alias", "field_name")
FIELD_DECORATORS = ("validates", "validator", "field_validator", "field_serializer", "root_validator")
MODEL_DECORATORS = ("model_validator", "model_serializer", "validates_schema", "pre_load", "post_load", "pre_dump",
                    "post_dump", "computed_field")
MAX_DECLARERS = 3
CONF = {"ast": 0.9, "registration": 0.85, "instance": 0.8, "constructor": 0.8, "string": 0.5, "name": 0.35}


@dataclass(frozen=True)
class Wire:
    src: str
    dst: str
    relation: str
    file: str          # repository-relative
    line: int
    provenance: str    # "ast" | "lexical"
    confidence: float
    detail: str = ""


def field_node(cls: str, name: str) -> str:
    return f"field:{cls}.{name}"


def split_field(node: str) -> tuple[str, str]:
    cls, _, name = node[len("field:"):].rpartition(".")
    return cls, name


def _leaf(func: ast.AST) -> str:
    return func.attr if isinstance(func, ast.Attribute) else func.id if isinstance(func, ast.Name) else ""


def _dotted(node: ast.AST) -> str | None:
    parts = []
    while isinstance(node, ast.Attribute):
        parts.append(node.attr)
        node = node.value
    if isinstance(node, ast.Name):
        parts.append(node.id)
        return ".".join(reversed(parts))
    return None


def _str(node: ast.AST | None) -> str | None:
    return node.value if isinstance(node, ast.Constant) and isinstance(node.value, str) else None


def _annotation_names(node: ast.AST | None) -> list[str]:
    """Class names an annotation can bind a variable to: `C`, `Optional[C]`, `C | None`, `"C"`, `list[C]` (no)."""
    if node is None:
        return []
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        try:
            return _annotation_names(ast.parse(node.value, mode="eval").body)
        except SyntaxError:
            return []
    if isinstance(node, (ast.Name, ast.Attribute)):
        d = _dotted(node)
        return [d] if d else []
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.BitOr):
        return _annotation_names(node.left) + _annotation_names(node.right)
    if isinstance(node, ast.Subscript) and _leaf(node.value) in ("Optional", "Union", "Annotated", "Type", "type"):
        sl = node.slice
        items = sl.elts if isinstance(sl, ast.Tuple) else [sl]
        return [n for it in (items[:1] if _leaf(node.value) == "Annotated" else items) for n in _annotation_names(it)]
    return []


def _is_field_value(value: ast.AST | None) -> bool:
    if not isinstance(value, ast.Call):
        return False
    f = value.func
    if _leaf(f) in FIELD_CALL_LEAVES:
        return True
    return isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name) and f.value.id in FIELD_CALL_BASES


class Wiring:
    """The wiring graph of one index (`builder`, rooted at `root`)."""

    def __init__(self, builder, root: str):
        self.b, self.root = builder, os.path.abspath(root)
        self.edges: list[Wire] = []
        self.out: dict[str, list[Wire]] = defaultdict(list)
        self.inc: dict[str, list[Wire]] = defaultdict(list)
        self.fields: dict[str, dict[str, tuple[str, int, str]]] = defaultdict(dict)   # class -> name -> (file, line, how)
        self._seen: set[tuple] = set()
        self._modules: dict[str, str] = {}          # file (abs) -> module
        self._by_module: dict[str, str] = {}        # module -> file (abs)
        self._bases: dict[str, list[str]] = {}
        self._declarers: dict[str, set[str]] = defaultdict(set)   # field name -> classes
        self.registry_targets: dict[str, set[str]] = defaultdict(set)   # `reg:` node -> symbols its head resolves to
        # decorator families: decorator (its symbol, or `head:<leaf>` when unresolved) -> [(definition, file, line)]
        self.decorated: dict[str, list[tuple[str, str, int]]] = defaultdict(list)
        self.decorations: dict[str, list[tuple[str, int]]] = defaultdict(list)   # definition -> [(decorator, line)]
        self._build()

    # ------------------------------------------------------------------ helpers
    def rel(self, path: str) -> str:
        return os.path.relpath(path, self.root) if path and os.path.isabs(path) else path

    def _add(self, src, dst, relation, file, line, provenance, confidence, detail="") -> None:
        key = (src, dst, relation, file, line)
        if key in self._seen or src == dst:
            return
        self._seen.add(key)
        w = Wire(src, dst, relation, self.rel(file), int(line or 0), provenance, round(confidence, 2), detail)
        self.edges.append(w)
        self.out[src].append(w)
        self.inc[dst].append(w)

    def _note_registry(self, node: str, file: str, head: str) -> None:
        """Record what a `reg:` node's decorator / call head (`get`, `app.register`) resolves to in `file`, so a
        query about one registry does not also match another registry of the same leaf name."""
        head = (head or "").lstrip("@").split("(", 1)[0].strip()
        if not head:
            return
        try:
            q = self._qualify(file, head)
        except Exception:  # noqa: BLE001 - unresolved: the node keeps leaf matching only
            q = None
        if q:
            self.registry_targets[node].add(q)

    def _note_decoration(self, path: str, fq: str, dec: ast.AST) -> None:
        head = _dotted(dec.func if isinstance(dec, ast.Call) else dec) or ""
        leaf = head.rsplit(".", 1)[-1]
        if not head or leaf in DECORATOR_NOISE:
            return
        try:
            key = self._qualify(path, head) or f"head:{leaf}"
        except Exception:  # noqa: BLE001 - unresolved: grouped by its leaf name
            key = f"head:{leaf}"
        if (fq, self.rel(path), dec.lineno) not in self.decorated[key]:
            self.decorated[key].append((fq, self.rel(path), dec.lineno))
            self.decorations[fq].append((key, dec.lineno))

    def _qualify(self, file: str, dotted: str) -> str | None:
        """A dotted name as written in `file`, resolved to a symbol of the index (or None)."""
        from prism.graph.symbol_table import resolve_export
        st = self.b.symbol_table
        head, _, rest = dotted.partition(".")
        imap = self.b._import_maps.get(file)
        module = self._modules.get(file, "")
        cands = []
        bound = imap.aliases.get(head) if imap is not None else None
        if bound:
            cands.append(f"{bound}.{rest}" if rest else bound)
        if module:
            cands.append(f"{module}.{dotted}")
            pkg = module.rsplit(".", 1)[0] if "." in module else ""
            if pkg:
                cands.append(f"{pkg}.{dotted}")
        cands.append(dotted)
        for c in cands:
            for v in (c, "src." + c, c[4:] if c.startswith("src.") else None):
                if v and v in st:
                    return v
            if "." in c:
                m, n = c.rsplit(".", 1)
                for mm in (m, "src." + m):
                    if mm in self._by_module:
                        try:
                            r = resolve_export(mm, n, self.b.export_registry, st)
                        except Exception:  # noqa: BLE001 - an unresolvable chain: not resolved
                            r = None
                        if r and r in st:
                            return r
        return None

    def _class_fields(self, cls: str, depth: int = 0) -> dict[str, tuple[str, int, str]]:
        out = dict(self.fields.get(cls, {}))
        if depth < 5:
            for base in self._bases.get(cls, ()):
                for k, v in self._class_fields(base, depth + 1).items():
                    out.setdefault(k, v)
        return out

    def _owner_of(self, cls: str, name: str, depth: int = 0) -> str | None:
        if name in self.fields.get(cls, {}):
            return cls
        if depth < 5:
            for base in self._bases.get(cls, ()):
                o = self._owner_of(base, name, depth + 1)
                if o:
                    return o
        return None

    # ------------------------------------------------------------------ build
    def _build(self) -> None:
        b = self.b
        trees: dict[str, ast.Module] = {}
        for path in sorted(b._import_maps):
            if not path.endswith(".py"):
                continue
            parsed = b.parsed_file(path)
            if parsed is None:
                continue
            try:
                self._modules[path] = b._module_for_file(parsed)
                trees[path] = ast.parse(parsed.source.decode("utf8", "replace"))
            except Exception:  # noqa: BLE001 - a file that does not parse adds no wiring
                continue
        self._by_module = {m: p for p, m in self._modules.items()}
        for u, v, d in b.graph.edges(data=True):
            if d.get("relation") == "EXTENDS":
                self._bases.setdefault(u, []).append(v)
        for path, tree in trees.items():
            self._declare(path, tree)
        for cls, fs in self.fields.items():
            for name in fs:
                self._declarers[name].add(cls)
        self._entry_points()
        for path, tree in trees.items():
            self._scan(path, tree)
        self._reexports(trees)

    def _class_qname(self, path: str, chain: list[str]) -> str | None:
        q = ".".join([self._modules.get(path, "")] + chain)
        return q if q in self.b.symbol_table else None

    def _declare(self, path: str, tree: ast.Module) -> None:
        def visit(body, chain):
            for node in body:
                if isinstance(node, ast.ClassDef):
                    cls = self._class_qname(path, chain + [node.name])
                    if cls:
                        for st in node.body:
                            self._declare_stmt(path, cls, st)
                        for fn in node.body:
                            if isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
                                for sub in ast.walk(fn):
                                    for t in (sub.targets if isinstance(sub, ast.Assign) else
                                              [sub.target] if isinstance(sub, (ast.AnnAssign, ast.AugAssign)) else []):
                                        if isinstance(t, ast.Attribute) and isinstance(t.value, ast.Name) \
                                                and t.value.id == "self" and not t.attr.startswith("__"):
                                            if t.attr not in self.fields[cls]:
                                                self.fields[cls][t.attr] = (path, t.lineno, "instance")
                    visit(node.body, chain + [node.name])
        visit(tree.body, [])
        for cls, fs in self.fields.items():
            for name, (file, line, how) in fs.items():
                if file == path:
                    self._add(cls, field_node(cls, name), DECLARES_FIELD, file, line, "ast",
                              CONF["instance"] if how == "instance" else CONF["ast"], how)

    def _declare_stmt(self, path: str, cls: str, st: ast.stmt) -> None:
        name = None
        if isinstance(st, ast.AnnAssign) and isinstance(st.target, ast.Name):
            ann = ast.unparse(st.annotation)
            if not (st.target.id.isupper() or "ClassVar" in ann or "Final" in ann):
                name = st.target.id
        elif isinstance(st, ast.Assign) and len(st.targets) == 1 and isinstance(st.targets[0], ast.Name) \
                and _is_field_value(st.value):
            name = st.targets[0].id
        if name and not name.startswith("__"):
            self.fields[cls][name] = (path, st.lineno, "class")

    def _entry_points(self) -> None:
        from prism.graph.entry_points import find_entry_points
        try:
            entries = find_entry_points(self.b)
        except Exception:  # noqa: BLE001 - no entry points: no registration edges from them
            return
        for q, e in entries.items():
            s = self.b.symbol_table.get(q)
            if s is None:
                continue
            line = s.line_range[0]
            self._add(f"reg:{_registry_name(e.decorator)}", q, REGISTERS, s.file, line, "ast", CONF["registration"],
                      e.label())
            self._note_registry(f"reg:{_registry_name(e.decorator)}", s.file, e.decorator)
            if e.path:
                self._add(f"key:{e.path}", q, ROUTES, s.file, line, "ast", CONF["registration"], e.label())

    def _def_at(self, path: str, node: ast.AST) -> str | None:
        """The index's definition starting at `node` (its first decorator or its `def` line): how a nested function,
        which the index names after its enclosing scope's parent, is found."""
        if not hasattr(self, "_by_line"):
            self._by_line = {}
            for s in self.b.symbol_table:
                if s.kind in ("function", "method", "class"):
                    self._by_line.setdefault((s.file, s.line_range[0]), s.qualified_name)
        lines = [d.lineno for d in getattr(node, "decorator_list", [])] + [node.lineno]
        for ln in lines:
            q = self._by_line.get((path, ln))
            if q:
                return q
        return None

    def _function_qname(self, path: str, chain: list[str]) -> str | None:
        st = self.b.symbol_table
        q = ".".join([self._modules.get(path, "")] + chain)
        while q and q not in st:
            q = q.rsplit(".", 1)[0] if "." in q else ""
        return q or None

    def _scan(self, path: str, tree: ast.Module) -> None:
        """Calls (registration, emission, subscription, constructor writes) and field reads / writes, per function."""
        # what the file names (its imports' local names, every Name it uses) and the modules it imports whole: a
        # name-only field use counts only for a class the file names, or a class of a module it imports as a module
        imports_text = set()
        imap = self.b._import_maps.get(path)
        if imap is not None:
            for local, target in imap.aliases.items():
                imports_text.add(local)
                if target in self._by_module or "src." + target in self._by_module:
                    imports_text.add("module:" + target.removeprefix("src."))
        for node in ast.walk(tree):
            if isinstance(node, ast.Name):
                imports_text.add(node.id)

        def visit(body, chain, cls):
            for node in body:
                if isinstance(node, ast.ClassDef):
                    c = self._class_qname(path, chain + [node.name])
                    if c:
                        for dec in node.decorator_list:   # class decorators form families too (`@implementer(I)`)
                            self._note_decoration(path, c, dec)
                    visit(node.body, chain + [node.name], c or cls)
                elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    fq = self._def_at(path, node) or self._function_qname(path, chain + [node.name])
                    if fq:
                        self._function(path, node, fq, cls, imports_text)
                    # nested definitions too (a handler registered inside a factory or an app builder); they keep
                    # the enclosing class, if any
                    visit([n for n in node.body if isinstance(n, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))],
                          chain + [node.name], cls)
        visit(tree.body, [], None)
        # module-level registrations and emissions (`app.add_url_rule(...)`, `signals.connect(...)` at import time)
        mod = self._modules.get(path)
        if mod:
            top = [n for n in tree.body if not isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))]
            for st in top:
                for sub in ast.walk(st):
                    if isinstance(sub, ast.Call):
                        self._call(path, sub, f"module:{self.rel(path)}", None, {})

    def _types(self, path: str, fn: ast.AST, cls: str | None) -> dict[str, str]:
        """Variable -> class, inside one function: parameter annotations and `x = C(...)` assignments."""
        out: dict[str, str] = {}
        args = fn.args
        for a in args.posonlyargs + args.args + args.kwonlyargs:
            for name in _annotation_names(a.annotation):
                q = self._qualify(path, name)
                if q and self._is_class(q):
                    out[a.arg] = q
                    break
        for sub in ast.walk(fn):
            if isinstance(sub, ast.Assign) and isinstance(sub.value, ast.Call):
                d = _dotted(sub.value.func)
                q = self._qualify(path, d) if d else None
                if q and self._is_class(q):
                    for t in sub.targets:
                        if isinstance(t, ast.Name):
                            out.setdefault(t.id, q)
            elif isinstance(sub, ast.AnnAssign) and isinstance(sub.target, ast.Name):
                for name in _annotation_names(sub.annotation):
                    q = self._qualify(path, name)
                    if q and self._is_class(q):
                        out.setdefault(sub.target.id, q)
                        break
        if cls:
            out["self"] = cls
            out["cls"] = cls
        return out

    def _is_class(self, q: str) -> bool:
        s = self.b.symbol_table.get(q)
        return s is not None and s.kind == "class"

    def _lexical_field(self, path: str, name: str, imports_text: set[str]) -> list[str]:
        """Classes a name-only field use may mean: few declarers, and the reader's file names the class or its
        module."""
        if name.startswith("__"):
            return []
        decl = self._declarers.get(name, set())
        if not decl or len(decl) > MAX_DECLARERS:
            return []
        out = []
        for c in sorted(decl):
            leaf, mod = c.rsplit(".", 1)[-1], self.b.symbol_table.get(c).module or ""
            if leaf in imports_text or "module:" + mod.removeprefix("src.") in imports_text \
                    or self._modules.get(path) == mod:
                out.append(c)
        return out

    def _function(self, path: str, fn: ast.AST, fq: str, cls: str | None, imports_text: set[str]) -> None:
        types = self._types(path, fn, cls)
        for dec in fn.decorator_list:
            self._note_decoration(path, fq, dec)
            # a decorator whose verb registers (`@bus.subscribe("x")`, `@converter.register_hook`), when the entry-point
            # reader did not classify it: lexical, the verb only
            head = _dotted(dec.func if isinstance(dec, ast.Call) else dec) or ""
            dl = head.rsplit(".", 1)[-1]
            path_arg = _str(dec.args[0]) if isinstance(dec, ast.Call) and dec.args else None
            http_route = dl in HTTP_VERBS and bool(path_arg) and path_arg.startswith("/")
            if head and (dl in REGISTER_VERBS or dl.startswith("register") or dl in LISTEN_VERBS or dl in DECORATOR_VERBS
                         or http_route) and not self.wires_in(fq, (REGISTERS,)):
                self._add(f"reg:{_registry_name(head)}", fq, REGISTERS, path, dec.lineno, "lexical", CONF["string"], head)
                self._note_registry(f"reg:{_registry_name(head)}", path, head)
                key = _str(dec.args[0]) if isinstance(dec, ast.Call) and dec.args else None
                if key:
                    self._add(f"key:{key}", fq, ROUTES, path, dec.lineno, "lexical", CONF["string"], head)
            # a validator / serializer the model class collects (`@field_validator("x")`, `@model_validator`): the
            # class registers it
            if cls and dl in FIELD_DECORATORS + MODEL_DECORATORS and not self.wires_in(fq, (REGISTERS,)):
                self._add(f"reg:{cls.rsplit('.', 1)[-1]}.{dl}", fq, REGISTERS, path, dec.lineno, "lexical",
                          CONF["string"], head)
            # decorators that name a field by string: `@validates("email")`
            if isinstance(dec, ast.Call) and _leaf(dec.func) in FIELD_DECORATORS:
                for a in dec.args:
                    k = _str(a)
                    if k:
                        owners = ([self._owner_of(cls, k)] if cls and self._owner_of(cls, k) else
                                  self._lexical_field(path, k, imports_text))
                        for c in owners:
                            self._add(fq, field_node(c, k), READS_FIELD, path, dec.lineno, "lexical", CONF["string"],
                                      f"@{_leaf(dec.func)}({k!r})")
        for sub in ast.walk(fn):
            if isinstance(sub, ast.Call):
                self._call(path, sub, fq, cls, types, imports_text)
            elif isinstance(sub, ast.Attribute) and not sub.attr.startswith("__"):
                rel = WRITES_FIELD if isinstance(sub.ctx, (ast.Store, ast.Del)) else READS_FIELD
                recv = sub.value
                if isinstance(recv, ast.Name) and recv.id in types:
                    owner = self._owner_of(types[recv.id], sub.attr)
                    if owner:
                        self._add(fq, field_node(owner, sub.attr), rel, path, sub.lineno, "ast", CONF["ast"],
                                  f"{recv.id}.{sub.attr}")
                        continue
                if isinstance(recv, ast.Name) and recv.id in ("self", "cls"):
                    continue                           # an own attribute that is not a field (a method, a property)
                for c in self._lexical_field(path, sub.attr, imports_text):
                    self._add(fq, field_node(c, sub.attr), rel, path, sub.lineno, "lexical", CONF["name"],
                              f"<?>.{sub.attr}")
            elif isinstance(sub, ast.Subscript):
                k = _str(sub.slice)
                if k:
                    rel = WRITES_FIELD if isinstance(sub.ctx, (ast.Store, ast.Del)) else READS_FIELD
                    for c in self._lexical_field(path, k, imports_text):
                        self._add(fq, field_node(c, k), rel, path, sub.lineno, "lexical", CONF["string"], f"[{k!r}]")

    def _handler(self, path: str, node: ast.AST, cls: str | None) -> str | None:
        d = _dotted(node)
        if not d:
            return None
        if cls and d.startswith(("self.", "cls.")):
            q = f"{cls}.{d.split('.', 1)[1]}"
            return q if q in self.b.symbol_table else None
        q = self._qualify(path, d)
        s = self.b.symbol_table.get(q) if q else None
        return q if s is not None and s.kind in ("function", "method", "class") else None

    def _signal(self, path: str, node: ast.AST | None) -> tuple[str, str] | None:
        if node is None:
            return None
        k = _str(node)
        if k:
            return f"key:{k}", "lexical"
        d = _dotted(node)
        if d:
            q = self._qualify(path, d)
            if q:
                return f"key:{q}", "ast"
            if "." in d:
                return f"key:{d.rsplit('.', 1)[-1]}", "lexical"
        return None

    def _call(self, path: str, call: ast.Call, owner: str, cls: str | None, types: dict,
              imports_text: set[str] | None = None) -> None:
        leaf = _leaf(call.func)
        if not leaf:
            return
        kw = {k.arg: k.value for k in call.keywords if k.arg}
        line = call.lineno
        if leaf in EMIT_VERBS:
            sig = self._signal(path, kw.get("signal") or kw.get("event") or (call.args[0] if call.args else None))
            if sig:
                self._add(owner, sig[0], EMITS, path, line, sig[1], CONF["ast"] if sig[1] == "ast" else CONF["string"],
                          ast.unparse(call.func))
        if leaf in LISTEN_VERBS:
            handler, signal = None, kw.get("signal") or kw.get("event") or kw.get("sender")
            rest = []
            for a in call.args:
                h = self._handler(path, a, cls) if handler is None else None
                if h:
                    handler = h
                else:
                    rest.append(a)
            if handler is None and "receiver" in kw:
                handler = self._handler(path, kw["receiver"], cls)
            sig = self._signal(path, signal if signal is not None else (rest[0] if rest else None))
            if handler and sig:
                self._add(sig[0], handler, LISTENS, path, line, sig[1], CONF["registration"],
                          ast.unparse(call.func))
            elif handler:
                self._add(f"reg:{ast.unparse(call.func)}", handler, REGISTERS, path, line, "ast",
                          CONF["registration"], ast.unparse(call.func))
                self._note_registry(f"reg:{ast.unparse(call.func)}", path, ast.unparse(call.func))
        if leaf in REGISTER_VERBS or leaf.startswith("register"):
            head = ast.unparse(call.func)
            key = next((k for k in (_str(a) for a in call.args) if k), None)
            for a in list(call.args) + list(kw.values()):
                h = self._handler(path, a, cls)
                if h:
                    self._add(f"reg:{_registry_name(head)}", h, REGISTERS, path, line, "ast", CONF["registration"],
                              head)
                    self._note_registry(f"reg:{_registry_name(head)}", path, head)
                    if key:
                        self._add(f"key:{key}", h, ROUTES, path, line, "ast", CONF["registration"], head)
        # a constructor's keywords write the class's fields
        d = _dotted(call.func)
        q = self._qualify(path, d) if d else None
        if q and self._is_class(q) and kw:
            for k in kw:
                o = self._owner_of(q, k)
                if o:
                    self._add(owner, field_node(o, k), WRITES_FIELD, path, line, "ast", CONF["constructor"],
                              f"{d}({k}=...)")
        # string-keyed field access: getattr(x, "f"), x.get("f"), data_key="f"
        if imports_text is not None:
            keys = []
            if leaf in STRING_KEY_CALLS and len(call.args) >= 2:
                keys.append((_str(call.args[1]), WRITES_FIELD if leaf in ("setattr", "delattr") else READS_FIELD))
            if leaf == "get" and call.args:
                keys.append((_str(call.args[0]), READS_FIELD))
            for k in STRING_KEY_KWARGS:
                if k in kw:
                    keys.append((_str(kw[k]), READS_FIELD))
            for k, rel in keys:
                if not k:
                    continue
                for c in ([self._owner_of(cls, k)] if cls and self._owner_of(cls, k) else
                          self._lexical_field(path, k, imports_text)):
                    self._add(owner, field_node(c, k), rel, path, line, "lexical", CONF["string"], f"{leaf}({k!r})")

    def _reexports(self, trees: dict[str, ast.Module]) -> None:
        from prism.graph.symbol_table import resolve_export
        reg, st = self.b.export_registry, self.b.symbol_table
        for (module, name), (om, on) in sorted(reg._explicit.items()):
            path = self._by_module.get(module)
            if path is None:
                continue
            allowed = reg._all_whitelist.get(module)
            if not (module.endswith("__init__") or os.path.basename(path) == "__init__.py"
                    or (allowed is not None and name in allowed)):
                continue
            target = None
            for m in (om, "src." + om):
                if f"{m}.{on}" in st:
                    target = f"{m}.{on}"
                    break
                try:
                    r = resolve_export(m, on, reg, st)
                except Exception:  # noqa: BLE001
                    r = None
                if r and r in st:
                    target = r
                    break
            if target is None:
                continue
            line = 0
            for node in ast.walk(trees.get(path) or ast.Module(body=[], type_ignores=[])):
                if isinstance(node, ast.ImportFrom) and any((a.asname or a.name) == name for a in node.names):
                    line = node.lineno
                    break
            self._add(f"module:{self.rel(path)}", target, REEXPORTS, path, line, "ast", CONF["ast"],
                      f"{name} from {om}")

    # ------------------------------------------------------------------ queries
    def wires_in(self, node: str, relations=None) -> list[Wire]:
        return [w for w in self.inc.get(node, ()) if relations is None or w.relation in relations]

    def wires_out(self, node: str, relations=None) -> list[Wire]:
        return [w for w in self.out.get(node, ()) if relations is None or w.relation in relations]

    def fields_of(self, cls: str) -> dict[str, tuple[str, int, str]]:
        return self._class_fields(cls)

    def consumers(self, cls: str, name: str | None = None) -> list[Wire]:
        """Reads and writes of a class's fields (one field, or all of them, inherited ones included)."""
        out = []
        for n in ([name] if name else sorted(self._class_fields(cls))):
            owner = self._owner_of(cls, n) or cls
            out += self.wires_in(field_node(owner, n), (READS_FIELD, WRITES_FIELD))
        return out

    def registrations_of(self, handler: str) -> list[Wire]:
        return self.wires_in(handler, (REGISTERS, ROUTES, LISTENS))

    def peers(self, handler: str) -> list[str]:
        """Handlers registered the same way (the same registry, route family or signal) as `handler`."""
        out = []
        for w in self.registrations_of(handler):
            if w.relation == ROUTES:
                continue
            for p in self.wires_out(w.src, (REGISTERS, LISTENS)):
                if p.dst != handler and p.dst not in out:
                    out.append(p.dst)
        return out

    def handlers_of(self, registry_symbol: str) -> list[Wire]:
        """Handlers registered through `registry_symbol` (a function / method that registers).

        The `reg:` nodes whose head resolves to it; failing those, the nodes of its leaf name (`reg:get`,
        `reg:bus.on`) whose head did not resolve, or resolved to a method of that name when it is a method too (an
        inherited `register_hook`). A module function never matches a method of its name (`get` vs `Store.get`)."""
        leaf = registry_symbol.rsplit(".", 1)[-1]
        regs = [n for n in self.out if n.startswith("reg:")]
        exact = [n for n in regs if registry_symbol in self.registry_targets.get(n, ())]
        if not exact:
            mine = self.b.symbol_table.get(registry_symbol)
            is_method = mine is not None and mine.kind == "method"

            def loose(n):
                if n[4:].rsplit(".", 1)[-1] != leaf:
                    return False
                targets = self.registry_targets.get(n)
                if not targets:
                    return True
                return is_method and any(t.rsplit(".", 1)[-1] == leaf and (s := self.b.symbol_table.get(t)) is not None
                                         and s.kind == "method" for t in targets)
            exact = [n for n in regs if loose(n)]
        return [w for n in exact for w in self.out[n] if w.relation == REGISTERS]

    def decorated_with(self, decorator: str) -> list[tuple[str, str, int]]:
        """Definitions carrying `decorator` (a function or class used as a decorator, registering or not):
        `[(definition, file, line)]`. By the decorator's own symbol; failing that, by its leaf name among the uses
        whose head did not resolve (never for a method: `Store.get` is not `@get`)."""
        hits = list(self.decorated.get(decorator, ()))
        s = self.b.symbol_table.get(decorator)
        if not hits and (s is None or s.kind != "method"):
            hits = list(self.decorated.get(f"head:{decorator.rsplit('.', 1)[-1]}", ()))
        return hits

    def decorator_families(self, definition: str) -> list[tuple[str, int]]:
        """The decorators on `definition` that group it with others: `[(decorator key, line)]`."""
        return [(k, ln) for k, ln in self.decorations.get(definition, ()) if len(self.decorated.get(k, ())) > 1]

    def reexports_of(self, qname: str) -> list[Wire]:
        return self.wires_in(qname, (REEXPORTS,))

    def stats(self) -> dict:
        c = defaultdict(int)
        for w in self.edges:
            c[w.relation] += 1
        return dict(c)


def _registry_name(head: str) -> str:
    """`self.app.router.add_route` -> `router.add_route`: the registry's own name and verb, the receiver's path
    dropped (it differs by call site, the registry does not)."""
    parts = head.split(".")
    return ".".join(parts[-2:]) if len(parts) >= 2 else head


def wiring_of(builder, root: str) -> Wiring:
    """The builder's wiring graph, built once per index."""
    w = getattr(builder, "_prism_wiring", None)
    if w is None or w.root != os.path.abspath(root):
        w = Wiring(builder, root)
        builder._prism_wiring = w
    return w
