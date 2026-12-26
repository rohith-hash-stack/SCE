# PRISM known bugs (deferred)

Bugs in the engine under test, found during the harness work. They are
deferred so that the benchmark's subject does not change mid-study.

## 1. Demoted overload stub loses its def-node on a fresh build

- **Found:** M4 pre-run, while investigating
  `tests/test_index_cache_consistency.py::test_cache_hit_rehydrates_every_def_node`.
  The test is marked `xfail(strict=True)` with this reference.
- **Status:** fix deferred to post-M4.

`symbol_table.add()` renames a demoted overload stub to `#N` but does not
move its def-node entry. The steps:

1. A stub (`pass`/`...` body, role INTERFACE) is registered first under the
   canonical name.
2. A later real definition with the same qualified name promotes into the
   canonical slot (`src/prism/graph/symbol_table.py:212`, `227–229`). The
   stub is renamed to `<name>#2`.
3. `ConcreteGraphBuilder` then writes `self._def_nodes[key] = node` with the
   key `add()` returned, which is the canonical one
   (`src/prism/graph/concrete_builder.py:602–603`).

On a fresh build, the stub's def-node is overwritten under the canonical
key. The real definition ends up with its own, correct node, and the stub
`#2` has no entry. The cache rebuild (`src/prism/runtime/index_cache.py`,
lines 415 and 485) replays the already-suffixed keys and is correct; the
fresh build is not.

Reproduction (10 lines, `pkg/mod.py` in an otherwise empty package):

```python
def a():
    class R:
        def new(self):
            pass


def b():
    class R:
        def new(self):
            return 1
```

On a fresh build, `pkg.mod.R.new#2` (lines 3–4) is in the symbol table but
not in `_def_nodes`. On a cache hit it is in both.

- **Django instance:** `tests.deprecation.tests.Renamed.new`. Line 83's
  `pass` body is demoted to `#2` by line 116's real body.
- **Impact:** not in any task's gold set; no M4 impact.

## 2. String literals lose leading `r`/`b`/`u` letters of their own text (`digest.py:1604`)

- **Found:** 2026-12-24, during the no-anchor A2 follow-up (`docs/r4/phase4/NO_ANCHOR_DESIGN.md` §14.2, §15.1).
- **Status:** fix deferred until the no-anchor study is finished, because `src/prism` is frozen for it. Fix it then.
- **Severity:** production bug. It changes the text that v2 cards, and so their summaries, are built from.

`_literal_text` (`src/prism/summaries/digest.py:1604`) does
`_text(node).strip("\"'").lstrip("rbuRBU").strip("\"'")`.

The `lstrip("rbuRBU")` is meant for a string *prefix* (`r"..."`, `b'...'`). It runs after the quotes are removed, so
it strips the leading r/b/u letters of the string's own content, all of them:
- `"""Returns the jar."""` → `eturns the jar.`
- `"""Run it."""` → `n it.`
- `"""update x"""` → `pdate x`

**Measured on the 9 pilot repositories:**
- 762 of 2,644 docstrings (29%) are affected.
- 25 of the 160 gold functions present at their revisions are affected (24 confirmed letter-for-letter against the
  card), in 18 of the 91 pilot tasks.

**What it reaches:** the docstring field of every v2 card. That means the summarizer's input and the card key, plus the
A2 no-LLM control (signature + docstring). It may also reach any other literal read through `_literal_text`, such as
route strings starting with r/b/u.

**Fix:** strip a prefix only before the opening quote, for example with `re.match(r"(?i)^[rbuf]{0,2}(['\"])", text)`.
Then strip the quotes. Add a regression test for docstrings starting with R, B, U and Ru.

**Consequence:** the fix changes the key of every affected card. Any card table built before it (`a2_pilot/table`,
13,888 keys) has to be regenerated for its affected keys.

**Reporting:** state this as a limitation of the A2 and navigation results. The summaries were built from partly
mangled docstrings, so a negative card result does not show that LLM summaries fail in general.
