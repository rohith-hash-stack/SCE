"""How much a task's text names the code that must change (docs/r4/phase3/FAIRNESS_AND_BENCHMARK_AUDIT.md §1a).

`classify(text, gold_functions, gold_files)`:

- **The targets.** Each gold function (`file::Qual.name`) contributes its leaf name and its enclosing class names. A
  dunder leaf (`__init__`) counts through its class. Each gold file contributes its module stem (not `__init__`).
- **Words.** Text and names are split into words at non-identifier characters, `_` and CamelCase boundaries, and
  lowercased. Words shorter than 3 characters are dropped.
- **The labels:**

| Label | Rule |
|---|---|
| `exact_symbol` | some target name (leaf or class) occurs in the text as a whole identifier, as a contiguous run of its words inside one identifier (`test_parse_version_x` spells `parse_version`), or with its words run together as one word (`timedelta` for `TimeDelta`) |
| `partial_hint` | no exact name, but at least half the words of some target name occur among the text's words, or a gold module stem occurs as a word |
| `no_hint` | neither |

The result also gives the share of gold functions named exactly, and which names matched.
"""
from __future__ import annotations

import re

IDENT = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
CAMEL = re.compile(r"[A-Z]+(?=[A-Z][a-z])|[A-Z]?[a-z]+|[A-Z]+|\d+")
GENERIC = {"test", "tests", "self", "init", "call", "get", "set", "new", "the", "and", "for", "with", "from", "none",
           "true", "false", "str", "int", "dict", "list", "run", "main", "base", "utils", "util", "helpers", "core"}


def words(name: str) -> list[str]:
    out = []
    for part in re.split(r"[^A-Za-z0-9]+|_", name):
        out += [w.lower() for w in CAMEL.findall(part)]
    return [w for w in out if len(w) >= 3]


def targets(gold_functions: list[str], gold_files: list[str]) -> tuple[list[str], list[str]]:
    """(symbol names, module stems)."""
    names = []
    for g in gold_functions:
        qual = g.split("::", 1)[-1]
        parts = [p for p in qual.split(".") if p]
        if not parts:
            continue
        leaf = parts[-1]
        if not (leaf.startswith("__") and leaf.endswith("__")):
            names.append(leaf)
        names += [p for p in parts[:-1] if p[:1].isupper()]
    stems = []
    for f in gold_files:
        stem = f.rsplit("/", 1)[-1].rsplit(".", 1)[0].lstrip("_")
        if stem and stem != "init" and stem.lower() not in GENERIC and len(stem) >= 3:
            stems.append(stem)
    return sorted(set(names)), sorted(set(stems))


def _contains_run(seq: list[str], run: list[str]) -> bool:
    n = len(run)
    return n > 0 and any(seq[i:i + n] == run for i in range(len(seq) - n + 1))


def classify(text: str, gold_functions: list[str], gold_files: list[str]) -> dict:
    names, stems = targets(gold_functions, gold_files)
    idents = set(IDENT.findall(text))
    ident_words = [words(i) for i in idents]
    text_words = {w for ws in ident_words for w in ws}
    exact, partial = [], []
    for n in names:
        nw = words(n)
        meaningful = [w for w in nw if w not in GENERIC]
        if not meaningful:
            continue
        joined = "".join(nw)                         # `TimeDelta` spelled as one word: `timedelta`
        if n in idents or any(_contains_run(iw, nw) for iw in ident_words) or \
                (len(nw) > 1 and len(joined) >= 6 and joined in text_words):
            exact.append(n)
        elif len([w for w in meaningful if w in text_words]) * 2 >= len(meaningful):
            partial.append(n)
    stem_hits = [s for s in stems if s.lower() in text_words or s in idents]
    leafs = []
    for g in gold_functions:
        leaf = g.split("::", 1)[-1].split(".")[-1]
        leafs.append(leaf in exact)
    label = "exact_symbol" if exact else "partial_hint" if (partial or stem_hits) else "no_hint"
    return {"label": label, "exact": sorted(exact), "partial": sorted(partial), "module_stems": sorted(stem_hits),
            "share_gold_functions_named": round(sum(leafs) / len(leafs), 3) if leafs else None}
