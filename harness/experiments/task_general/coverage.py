"""Graph coverage before and after the wiring graph (TASK_GENERAL_PRISM_AUDIT.md section 3.2 and Proposal 3's
verification step 2; docs/r4/phase2/PHASE2_VERIFY.md).

    python -B -m harness.experiments.task_general.coverage CLONES_DIR OUT.json [REPO ...]

Per repository (each clone as checked out): the non-test functions and methods with no incoming call or reference
edge (the audit's "unreached" upper bound), how many of them are decorated, and how many of those the wiring graph
now reaches (`REGISTERS` / `ROUTES` / `LISTENS` into the function, or a `READS_FIELD` / `WRITES_FIELD` / `EMITS`
out of it that connects it to a field or signal someone else touches). Also the wiring graph's edge counts and its
build time.
"""
from __future__ import annotations

import argparse
import json
import os
import time

DEFAULT_REPOS = ("werkzeug", "scrapy", "fastmcp", "marshmallow")
BUILTIN = {"property", "setter", "getter", "deleter", "staticmethod", "classmethod", "cached_property", "abstractmethod",
           "overload", "override", "final", "wraps", "contextmanager", "asynccontextmanager", "lru_cache", "cache",
           "dataclass", "total_ordering", "singledispatch", "singledispatchmethod", "deprecated",
           "no_type_check", "runtime_checkable", "abstractproperty", "typing.overload"}


def measure(path: str) -> dict:
    from prism.cli import build_pipeline
    from prism.graph.wiring import EMITS, LISTENS, READS_FIELD, REGISTERS, ROUTES, WRITES_FIELD, wiring_of
    b, _ = build_pipeline(path, None, use_cache=False, tag=False)
    t0 = time.time()
    w = wiring_of(b, path)
    secs = time.time() - t0
    st = b.symbol_table
    funcs = [s for s in st if s.kind in ("function", "method") and not b._in_test_file(s.file)]
    incoming = set()
    for u, v, d in b.graph.edges(data=True):
        if d.get("relation") in ("CALLS", "INSTANTIATES", "OVERRIDES"):
            incoming.add(v)
    for _u, v in b.reference_graph.edges():
        incoming.add(v)
    orphans = [s for s in funcs if s.qualified_name not in incoming]

    def decorators(s) -> list[str]:
        parsed = b.parsed_file(s.file)
        if parsed is None:
            return []
        lines = parsed.source.decode("utf8", "replace").splitlines()
        lo = s.line_range[0]
        return [lines[i].strip()[1:].split("(", 1)[0] for i in range(max(0, lo - 4), min(lo + 1, len(lines)))
                if lines[i].lstrip().startswith("@")]
    deco = [s for s in orphans if decorators(s)]
    # language machinery (`@property`, `@classmethod`, ...): called through attribute access or by the runtime,
    # never registered; counted apart so "decorated" means a framework or library decorator
    builtin = [s for s in deco if all(d.rsplit(".", 1)[-1] in BUILTIN for d in decorators(s))]
    framework = [s for s in deco if s not in builtin]

    def wired(q: str) -> bool:
        if w.wires_in(q, (REGISTERS, ROUTES, LISTENS)):
            return True
        for x in w.wires_out(q, (EMITS, READS_FIELD, WRITES_FIELD)):
            if len({y.src for y in w.wires_in(x.dst)}) > 1:
                return True
        return False
    reached = [s for s in framework if w.wires_in(s.qualified_name, (REGISTERS, ROUTES, LISTENS))]
    reached_any = [s for s in orphans if wired(s.qualified_name)]
    from collections import Counter
    left = Counter(d for s in framework if s not in reached for d in decorators(s)
                   if d.rsplit(".", 1)[-1] not in BUILTIN)
    return {"functions": len(funcs), "no_incoming_edge": len(orphans), "decorated": len(deco),
            "decorated_builtin_only": len(builtin), "decorated_framework": len(framework),
            "framework_decorated_now_registered": len(reached),
            "framework_decorated_still_unreached": len(framework) - len(reached),
            "still_unreached_top_decorators": left.most_common(8),
            "orphans_now_wired": len(reached_any),
            "wiring_edges": w.stats(), "wiring_seconds": round(secs, 1)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("clones")
    ap.add_argument("out")
    ap.add_argument("repos", nargs="*")
    a = ap.parse_args(argv)
    res = {r: measure(os.path.join(a.clones, r)) for r in (a.repos or DEFAULT_REPOS)}
    json.dump(res, open(a.out, "w"), indent=1)
    print(json.dumps(res, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
