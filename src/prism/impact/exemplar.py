"""The four-axis sibling exemplar (TASK_GENERAL_PRISM_AUDIT.md section 4.4, Proposal 4; docs/r4/phase2/PHASE2_VERIFY.md):
when a component is added next to existing ones (a route, handler, plugin, converter hook), one complete working
sibling, packed under a token budget: its definition, the line that registers it, a test that exercises it and the
barrel line that re-exports it.

**Candidates** (`candidates`), strongest evidence first:
1. handlers registered through the anchor, when the anchor is a registry (a function / method other code registers
   handlers with; `prism.graph.wiring.Wiring.handlers_of`);
2. handlers registered the same way as the anchor, when the anchor is itself registered (`Wiring.peers`);
3. `prism.impact.style.siblings` (same class, file or directory), when neither applies.

**Ranking** (`pick_exemplar`): the slice has to be complete to be worth copying, so candidates that are registered
come first (a wrong exemplar teaches the wrong wiring: the audit's mitigation), then those a test reaches; within
those, the four-axis distance to the anchor (or, for a registry anchor, to the candidates' most common shape): the
Hamming distance of the Form, Output and Role bits of `prism.semantics.extractor.compute_feature_masks`, Substance
bits as the tie-break; then size (at most 80 lines first) and the name.

**Packing** (`pack_exemplar`): the parts in precedence order (definition, registration, test, re-export), each priced
in tokens and valued with the knapsack's own `compute_candidate_value` (a part's precedence rank is its distance and
its four-axis bits its novelty), admitted greedily by value per token under `budget`. A part that does not fit whole
is admitted in its compressed form (the definition's header and first lines; the test's first lines) when that fits;
the definition is never dropped.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field

from prism.graph.wiring import LISTENS, REEXPORTS, REGISTERS, ROUTES, wiring_of
from prism.semantics.bitmask import FORM_BITS, OUTPUT_BITS, ROLE_BITS, SUBSTANCE_BITS
from prism.slicer.tokenizer import count_tokens

DEFAULT_BUDGET = 1500
MAX_CANDIDATES = 24
COMPRESSED_LINES = {"definition": 14, "test": 18}


def _mask(bits) -> int:
    m = 0
    for b in bits:
        m |= int(b)
    return m


SHAPE = _mask(FORM_BITS) | _mask(OUTPUT_BITS) | _mask(ROLE_BITS)
SUBST = _mask(SUBSTANCE_BITS)


@dataclass
class Part:
    kind: str           # "definition" | "registration" | "decorator" | "test" | "reexport"
    where: str          # file:line(-line)
    text: str
    tokens: int
    compressed: bool = False


@dataclass
class Exemplar:
    sibling: str
    reason: str
    parts: list[Part] = field(default_factory=list)
    budget: int = DEFAULT_BUDGET
    tokens: int = 0
    considered: int = 0
    #: the test search behind the test part (`test_search`): tests found, and whether its caller walk was cut
    tests_found: int = 0
    tests_cut: bool = False

    def covers(self) -> set[str]:
        return {p.kind for p in self.parts}

    def files(self) -> list[str]:
        out = []
        for p in self.parts:
            f = p.where.split(":", 1)[0]
            if f not in out:
                out.append(f)
        return out


def feature_masks(builder) -> dict[str, int]:
    m = getattr(builder, "_prism_feature_masks", None)
    if m is None:
        try:
            from prism.semantics.extractor import compute_feature_masks
            m = compute_feature_masks(builder)
        except Exception:  # noqa: BLE001 - no masks: ranking falls back to registration, tests and names
            m = {}
        builder._prism_feature_masks = m
    return m


def _rel(builder, root, q) -> tuple[str, tuple[int, int]]:
    s = builder.symbol_table.get(q)
    f = os.path.relpath(s.file, root) if os.path.isabs(s.file) else s.file
    return f, tuple(s.line_range)


def _lines(builder, q) -> list[str]:
    s = builder.symbol_table.get(q)
    parsed = builder.parsed_file(s.file) if s is not None else None
    return parsed.source.decode("utf8", "replace").splitlines() if parsed is not None else []


def candidates(builder, root: str, anchor: str) -> list[tuple[str, str]]:
    """`[(qname, why)]` in evidence order, the anchor itself excluded."""
    root = os.path.abspath(root)
    w = wiring_of(builder, root)
    out: list[tuple[str, str]] = []

    def add(q, why):
        if q != anchor and q in builder.symbol_table and q not in [x for x, _ in out]:
            out.append((q, why))
    for wire in w.handlers_of(anchor):
        add(wire.dst, f"registered through `{anchor.rsplit('.', 1)[-1]}` ({wire.file}:{wire.line})")
    for q in w.peers(anchor):
        reg = next((x for x in w.registrations_of(q) if x.relation in (REGISTERS, LISTENS)), None)
        add(q, "registered the same way" + (f" ({reg.src.split(':', 1)[-1]})" if reg else ""))
    # a decorator that wraps rather than registers (`@unsupported_args(...)`, `@implements_iterator`): the
    # definitions it decorates are the family; likewise the families the anchor itself is decorated into
    for q, f, ln in w.decorated_with(anchor):
        add(q, f"decorated with `@{anchor.rsplit('.', 1)[-1]}` ({f}:{ln})")
    for key, _ln in w.decorator_families(anchor):
        for q, f, ln in w.decorated.get(key, ()):
            add(q, f"decorated like it, with `@{key.split(':', 1)[-1].rsplit('.', 1)[-1]}` ({f}:{ln})")
    if not out:
        from prism.impact.style import siblings
        s = builder.symbol_table.get(anchor)
        if s is not None:
            for sib in siblings(builder, anchor, lambda q: os.path.dirname(builder.symbol_table.get(q).file)
                                if builder.symbol_table.get(q) else None, k=MAX_CANDIDATES):
                add(sib.qname, sib.reason)
    return out[:MAX_CANDIDATES]


#: The test search's caller-walk cap (`test_search`): an example needs one test near the code, not all of them.
TEST_SEARCH_MAX_HOPS = 3


@dataclass
class TestSearch:
    tests: list[str]
    found: int               # test functions found (before `limit`)
    max_hops: int
    cut: bool                # the caller walk stopped at `max_hops` with callers beyond it

    __test__ = False         # not a pytest class


def tests_of(builder, root: str, q: str, limit: int = 3) -> list[str]:
    """Test functions that exercise `q`: transitive callers in test files (nearest first), then test functions whose
    code uses it (imports aside). `test_search` says how many were found and whether the search was cut."""
    return test_search(builder, root, q, limit).tests


def test_search(builder, root: str, q: str, limit: int = 3, max_hops: int = TEST_SEARCH_MAX_HOPS) -> TestSearch:
    """`tests_of` with its totals: the tests found within `max_hops` callers (and by direct use), and whether callers
    exist past the cap, where more tests may be."""
    from prism.packer.candidate_index import walk_callers
    st = builder.symbol_table
    walk = walk_callers(builder, q, max_hops=max_hops, include_tests=True)
    walked = walk.hops
    out = [t for t, _h in sorted(walked.items(), key=lambda kv: (kv[1], kv[0]))
           if (s := st.get(t)) is not None and builder._in_test_file(s.file) and s.kind in ("function", "method")]
    if len(out) < limit and q in builder.reference_graph:
        for src, _dst in builder.reference_graph.in_edges(q):
            s = st.get(src)
            if s is not None and builder._in_test_file(s.file) and s.kind in ("function", "method") and src not in out:
                out.append(src)
    return TestSearch(sorted(out[:12], key=lambda t: (walked.get(t, 9), _size(builder, t), t))[:limit], len(out),
                      max_hops, walk.truncated)


def _size(builder, q) -> int:
    s = builder.symbol_table.get(q)
    return s.line_range[1] - s.line_range[0] if s is not None else 10 ** 6


NON_PRODUCT_DIRS = {"docs", "doc", "docs_src", "examples", "example", "samples", "test_apps", "benchmarks"}


def _outside_product(builder, root: str, q: str) -> bool:
    """A definition in a test, docs or examples tree: a worse pattern to copy than one in the product's own code."""
    s = builder.symbol_table.get(q)
    if s is None:
        return True
    rel = os.path.relpath(s.file, root) if os.path.isabs(s.file) else s.file
    parts = rel.replace(os.sep, "/").split("/")[:-1]
    return bool(builder._in_test_file(s.file)) or any(p in NON_PRODUCT_DIRS or p.startswith("test") for p in parts)


def pick_exemplar(builder, root: str, anchor: str) -> list[tuple[str, str, tuple]]:
    """Candidates ranked: `[(qname, why, sort key)]`."""
    root = os.path.abspath(root)
    return rank_candidates(builder, root, candidates(builder, root, anchor), anchor)


def rank_candidates(builder, root: str, cands: list[tuple[str, str]], anchor: str | None = None
                    ) -> list[tuple[str, str, tuple]]:
    """`pick_exemplar`'s ranking of given candidates: against the anchor's four-axis shape, or - with no anchor, or a
    registry or class anchor - against the candidates' most common shape."""
    w = wiring_of(builder, root)
    masks = feature_masks(builder)
    if not cands:
        return []
    target = masks.get(anchor) if anchor else None
    if target is None or anchor not in builder.symbol_table or builder.symbol_table.get(anchor).kind == "class":
        # a registry (or a class) is not the shape to copy: the candidates' most common shape is
        from collections import Counter
        common = Counter(masks.get(q, 0) & SHAPE for q, _ in cands).most_common(1)
        target = common[0][0] if common else 0
    ranked = []
    for q, why in cands:
        m = masks.get(q, 0)
        registered = bool(w.registrations_of(q))
        has_test = bool(tests_of(builder, root, q, limit=1)) or bool(tests_by_route(builder, root, q, limit=1))
        key = (_outside_product(builder, root, q), not registered, not has_test, bin((m ^ target) & SHAPE).count("1"),
               bin((m ^ target) & SUBST).count("1"), _size(builder, q) > 80, q)
        ranked.append((q, why, key))
    ranked.sort(key=lambda t: t[2])
    return ranked


def _part_definition(builder, root, q) -> tuple[Part, Part]:
    f, (lo, hi) = _rel(builder, root, q)
    lines = _lines(builder, q)
    body = lines[lo - 1:hi]
    full = Part("definition", f"{f}:{lo}-{hi}", "\n".join(body), count_tokens("\n".join(body)))
    n = COMPRESSED_LINES["definition"]
    short = body[:n] + ([f"    ... ({len(body) - n} more lines, {f}:{lo + n}-{hi})"] if len(body) > n else [])
    return full, Part("definition", f"{f}:{lo}-{hi}", "\n".join(short), count_tokens("\n".join(short)), True)


def _parts_registration(builder, root, q) -> list[Part]:
    w = wiring_of(builder, root)
    f, (lo, hi) = _rel(builder, root, q)
    out, seen = [], set()
    for wire in w.registrations_of(q):
        if (wire.file, wire.line) in seen:
            continue
        seen.add((wire.file, wire.line))
        lines = _lines_of_file(builder, root, wire.file)
        ln = wire.line
        if wire.file == f and lo <= ln <= hi:
            # a decorator: the definition shows it; name the registry anyway, briefly
            text = lines[ln - 1].strip() if 0 < ln <= len(lines) else wire.detail
            out.append(Part("registration", f"{wire.file}:{ln}", f"{text}    # the decorator registers it",
                            count_tokens(text) + 8))
        else:
            a, z = max(1, ln - 1), min(len(lines), ln + 1)
            text = "\n".join(lines[a - 1:z])
            out.append(Part("registration", f"{wire.file}:{a}-{z}", text, count_tokens(text)))
        if len(out) >= 2:
            break
    if not out:
        # not registered: the decorator lines that group it with its family (how it is hooked in, not a registry)
        for key, ln in w.decorator_families(q)[:2]:
            lines = _lines_of_file(builder, root, f)
            text = lines[ln - 1].strip() if 0 < ln <= len(lines) else "@" + key.split(":", 1)[-1]
            out.append(Part("decorator", f"{f}:{ln}", f"{text}    # the decorator its family shares",
                            count_tokens(text) + 8))
    return out


def _lines_of_file(builder, root, rel) -> list[str]:
    path = os.path.join(root, rel)
    parsed = builder.parsed_file(path)
    if parsed is not None:
        return parsed.source.decode("utf8", "replace").splitlines()
    try:
        with open(path, encoding="utf8", errors="replace") as fh:
            return fh.read().splitlines()
    except OSError:
        return []


def tests_by_route(builder, root: str, q: str, limit: int = 2) -> list[str]:
    """Test functions that request one of `q`'s routes (its `key:` path's static prefix, quoted, in their body):
    a route handler is reached through the HTTP client, not called."""
    w = wiring_of(builder, root)
    prefixes = []
    for wire in w.registrations_of(q):
        if wire.relation == ROUTES:
            path = wire.src.split(":", 1)[1]
            static = path.split("{", 1)[0].split("<", 1)[0]
            if static.startswith("/") and len(static) > 2 and static not in prefixes:
                prefixes.append(static)
    if not prefixes:
        return []
    out = [(size, t) for t, size, text in _test_bodies(builder)
           if any(f'"{p}' in text or f"'{p}" in text for p in prefixes)]
    return [t for _n, t in sorted(out)[:limit]]


def _test_bodies(builder) -> list[tuple[str, int, str]]:
    """Every test function's `(qname, lines, source)`, read once per index."""
    cached = getattr(builder, "_prism_test_bodies", None)
    if cached is not None:
        return cached
    by_file: dict[str, list] = {}
    for s in builder.symbol_table:
        if s.kind in ("function", "method") and builder._in_test_file(s.file):
            by_file.setdefault(s.file, []).append(s)
    out = []
    for f, syms in by_file.items():
        parsed = builder.parsed_file(f)
        if parsed is None:
            continue
        lines = parsed.source.decode("utf8", "replace").splitlines()
        for s in syms:
            lo, hi = s.line_range
            out.append((s.qualified_name, hi - lo, "\n".join(lines[lo - 1:hi])))
    builder._prism_test_bodies = out
    return out


def _parts_test(builder, root, q, search: TestSearch | None = None) -> list[tuple[Part, Part]]:
    out = []
    search = search or test_search(builder, root, q)
    for t in search.tests or tests_by_route(builder, root, q):
        f, (lo, hi) = _rel(builder, root, t)
        body = _lines(builder, t)[lo - 1:hi]
        full = Part("test", f"{f}:{lo}-{hi}", "\n".join(body), count_tokens("\n".join(body)))
        n = COMPRESSED_LINES["test"]
        short = body[:n] + ([f"    ... ({len(body) - n} more lines)"] if len(body) > n else [])
        out.append((full, Part("test", f"{f}:{lo}-{hi}", "\n".join(short), count_tokens("\n".join(short)), True)))
    return out


def _parts_reexport(builder, root, q) -> list[Part]:
    w = wiring_of(builder, root)
    out = []
    for wire in w.reexports_of(q)[:2]:
        lines = _lines_of_file(builder, root, wire.file)
        text = lines[wire.line - 1].strip() if 0 < wire.line <= len(lines) else wire.detail
        out.append(Part("reexport", f"{wire.file}:{wire.line}", text, count_tokens(text) + 4))
    return out


def pack_exemplar(builder, root: str, sibling: str, reason: str = "", budget: int = DEFAULT_BUDGET) -> Exemplar:
    """One sibling's slice under `budget` tokens, parts in precedence order (see the module docstring)."""
    from prism.packer.submodular_knapsack import compute_candidate_value
    root = os.path.abspath(root)
    ex = Exemplar(sibling, reason, budget=budget)
    mask = feature_masks(builder).get(sibling, 0)
    full_def, short_def = _part_definition(builder, root, sibling)
    options: list[tuple[int, list[Part]]] = [(0, [full_def, short_def])]
    for p in _parts_registration(builder, root, sibling):
        options.append((1, [p]))
    search = test_search(builder, root, sibling)
    ex.tests_found, ex.tests_cut = search.found, search.cut
    for full, short in _parts_test(builder, root, sibling, search):
        options.append((2, [full, short]))
    for p in _parts_reexport(builder, root, sibling):
        options.append((3, [p]))
    ex.considered = sum(len(o) for _r, o in options)
    spent, covered, kinds = 0, 0, set()
    # the definition first, always (compressed if need be)
    for p in options[0][1]:
        if spent + p.tokens <= budget or p.compressed:
            ex.parts.append(p)
            spent += p.tokens
            covered |= mask
            kinds.add("definition")
            break
    rest = []
    for rank, alts in options[1:]:
        for p in alts:
            value = compute_candidate_value(float(rank), mask if p.kind == "definition" else (1 << (rank + 1)),
                                            covered)
            rest.append((-(value / max(p.tokens, 1)), rank, p))
    for _density, _rank, p in sorted(rest, key=lambda t: (t[1], t[0])):
        if p.kind in kinds and p.kind not in ("registration", "decorator"):
            continue                                   # one test, one re-export: the best that fits
        if spent + p.tokens > budget:
            continue
        ex.parts.append(p)
        spent += p.tokens
        kinds.add(p.kind)
    ex.parts.sort(key=lambda p: ("definition", "registration", "decorator", "test", "reexport").index(p.kind))
    ex.tokens = spent
    return ex


def exemplar_for(builder, root: str, anchor: str, budget: int = DEFAULT_BUDGET) -> Exemplar | None:
    ranked = pick_exemplar(builder, root, anchor)
    if not ranked:
        return None
    q, why, _key = ranked[0]
    ex = pack_exemplar(builder, root, q, why, budget)
    ex.considered = len(ranked)
    return ex


def decorator_origin(builder, root: str, rel: str | None, head: str) -> str:
    """What a decorator head (`pydantic.with_config`, `inlineCallbacks`, `NumberSchema.validator`) names in file
    `rel`, through that file's imports: `from twisted.internet.defer import inlineCallbacks` makes
    `inlineCallbacks` `twisted.internet.defer.inlineCallbacks`; `import pydantic` keeps `pydantic.with_config`. The head
    as written when the file is not indexed or does not import its first name."""
    head = head.lstrip("@").split("(", 1)[0].strip()
    if not rel:
        return head
    imap = builder._import_maps.get(os.path.join(os.path.abspath(root), rel))
    first, _, rest = head.partition(".")
    bound = imap.aliases.get(first) if imap is not None else None
    if not bound:
        return head
    return f"{bound}.{rest}" if rest else bound


def _decorator_line_head(builder, root: str, rel: str, line: int) -> str | None:
    lines = _lines_of_file(builder, root, rel)
    if not 0 < line <= len(lines):
        return None
    text = lines[line - 1].strip()
    return text.lstrip("@").split("(", 1)[0].strip() if text.startswith("@") else None


def exemplar_for_decorator_head(builder, root: str, head: str, file: str | None = None,
                                budget: int = DEFAULT_BUDGET, origin: str | None = None) -> Exemplar | None:
    """The sibling exemplar for a new definition decorated with `head` when the decorator is defined outside the
    repository, so no anchor symbol exists (docs/r4/phase2/PHASE2_5_HYBRID_CHECK.md, section 4): the definitions
    carrying a decorator of the same leaf name (`prism.graph.wiring` groups unresolved heads by leaf) whose head names
    the same thing through its own file's imports (`decorator_origin`), ranked as `pick_exemplar` ranks. `file` is
    where the new definition goes (repository-relative), when it exists, to read its imports; else the head is matched
    as written. `origin` (what the head names, e.g. `twisted.internet.defer.inlineCallbacks`) overrides both, for a
    caller that read the new definition's imports itself. None when no definition carries it."""
    root = os.path.abspath(root)
    head = head.lstrip("@").split("(", 1)[0].strip()
    leaf = head.rsplit(".", 1)[-1]
    if not leaf:
        return None
    w = wiring_of(builder, root)
    want = origin or decorator_origin(builder, root, file, head)
    cands: list[tuple[str, str]] = []
    keys = [f"head:{leaf}"] + [k for k in w.decorated if not k.startswith("head:") and k.rsplit(".", 1)[-1] == leaf]
    for key in keys:
        for q, f, ln in w.decorated.get(key, ()):
            h = _decorator_line_head(builder, root, f, ln)
            if h is None or q not in builder.symbol_table:
                continue
            got = decorator_origin(builder, root, f, h)
            same = got == want or (want == head and (h == head or got.endswith("." + head)))
            if same and q not in [c for c, _ in cands]:
                cands.append((q, f"decorated with `@{h}` like the new definition ({f}:{ln})"))
    ranked = rank_candidates(builder, root, cands[:MAX_CANDIDATES * 4])
    if not ranked:
        return None
    q, why, _key = ranked[0]
    ex = pack_exemplar(builder, root, q, why, budget)
    ex.considered = len(ranked)
    return ex


def render(ex: Exemplar) -> list[str]:
    head = {"definition": "Definition", "registration": "Registered", "decorator": "Decorated",
            "test": "Its test", "reexport": "Re-exported"}
    out = [f"Example to follow: `{ex.sibling}` ({ex.reason}; best of {ex.considered} by registration, four-axis shape "
           f"and tests; {ex.tokens} tokens):"]
    for p in ex.parts:
        tag = " (shortened)" if p.compressed else ""
        note = []
        if p.kind == "test" and ex.tests_found > 1:
            note.append(f"1 of {ex.tests_found} found within {TEST_SEARCH_MAX_HOPS} hops")
        if p.kind == "test" and ex.tests_cut:
            note.append(f"search cut at hop {TEST_SEARCH_MAX_HOPS}: more tests may reach it")
        note_text = f" [{'; '.join(note)}]" if note else ""
        if "\n" in p.text or p.kind in ("definition", "test"):
            out.append(f"  {head[p.kind]}{tag} ({p.where}){note_text}:")
            out += [f"    {ln}" for ln in p.text.splitlines()]
        else:
            out.append(f"  {head[p.kind]} ({p.where}): {p.text}")
    return out


# relations a registry anchor exposes, for callers that want to say why no exemplar was found
REGISTRY_RELATIONS = (REGISTERS, ROUTES, LISTENS, REEXPORTS)
