# Phase 2.5 — budgeted BM25 vs PRISM_GW_S, deterministic hybrids, external-decorator siblings

This is an offline check on the 108-task benchmark (`docs/r4/phase1/BENCHMARK.md`). No model, embeddings, Kaggle or
GPU hours were used. The frozen R4 records (`e2c1afbe`, `731eb225`, `b9c82637`, `154fbd11`) are untouched. Arms R
and S are unchanged: the hybrids and the decorator fallback below are measured offline and wired into no arm.

## Summary

| Question | Answer |
|---|---|
| Nondeterminism from `.prism/` | Fixed: 0 of 75 calls differ between two runs, in each of Q, R and S (was 21 of 75 in Q) |
| BM25 vs S **inside 4,000 tokens** | BM25 wins on every track. Bug-fix: 0.894 (BM25, best chunk per file) vs 0.507 (S). Field: 0.628 vs 0.338. Feature: 0.474 vs 0.106 |
| Complementarity at 4K (BM25 best chunk) | Gold files only S finds: 2 of 62 (bug-fix), 8 of 133 (field). Only BM25 finds: 25 and 43. On the 14 bug-fix tasks without a traceback: 0 only-S, 9 only-BM25 |
| BM25-seeded S | Best of all systems on **bug-fix ranking when a traceback exists**: 0.879 at 5 files vs BM25's 0.790 (0.831 when BM25 is also given the traceback). Not better within the 4K budget (0.890 vs 0.927 / 0.922). Without a traceback, below BM25 everywhere |
| RRF (k = 60) of BM25 + S | Below BM25 on bug-fix and feature ranking. On field edits it ties BM25 within 4K (0.635 vs 0.628) and ranks slightly worse at 10 |
| External-decorator sibling fallback | 7 of 26 feature tasks have a decorator imported from outside the repository and no exemplar from S. The fallback finds one for 5 (3 complete). Overall: shown **14 → 19** of 26, complete **8 → 11** of 26 |
| pydantic-ai peak RSS while indexing | **5.8 GB**. Hot spot: the tree-sitter syntax trees, about **2.2 GB** (38%), kept alive by `ParsedFile.root_node`, the parse cache and the builder's per-definition `Node`s |

**Bottom line for a budgeted prompt.**

- A deterministic lexical retriever that packs one best definition per file into 4,000 tokens is the strongest single
  system on this benchmark.
- PRISM S's structure adds the most when it starts from a **real failing traceback**. There, fusing its backward
  slice with BM25's definitions puts more gold files in the first five than BM25 alone does, even when BM25 also gets
  the traceback.
- Without a traceback, PRISM's tools add almost nothing that the same budget of BM25 does not already reach.
- These are retrieval numbers from a scripted policy, not task success with a model: a file in the prompt is a
  precondition for a fix, not the fix.

## 1. Hygiene: `.prism/` is never indexed nor reported as a text mention

**The problem.** The Option A replay found that `prism_find_references`' text mentions could point into the generated
`.prism/flow_cache.json`. Its content varies between runs, so the old code disagreed with itself on 21 of 75 calls on
pendulum (`docs/architecture/OPTION_A_VERIFY.md`).

**The fix:**

- `prism.gateway.text_mentions.mentions` excludes `GENERATED_DIRS = (".prism",)` at any depth. It does this both in the
  `git grep` pathspec and on the paths it reads back. The tracked-and-untracked search is otherwise unchanged.
- File discovery already skipped every dot-directory. `.prism` is now also named in `prism.cli.IGNORED_DIRS` and in
  the disk-signature walk (`prism.traversal._cache_keys._IGNORED_DIRS`), so a later change to the dot-directory rule
  cannot bring it back.

**Test.** `tests/test_generated_dirs_excluded.py` (2 tests) builds a repository with untracked
`.prism/flow_cache.json` and `pkg/.prism/cached.py` that both mention the target:

- the mention counts hold only the real mentions (`notes.md` and the definition's own file);
- discovery skips the directory.

The mention test fails on the code before the fix.

**Result.** The same parity script, run twice on pendulum with the new code: **0 of 75** calls differ in each of the
Q, R and S configurations (it was 21 of 75 in Q before), and no output mentions `.prism/`.

**Effect on the arms.** For every arm, this removes `.prism/` lines from `prism_find_references`' text-mention
section, the only output that could show them. These lines were run-dependent noise; nothing else in the arms'
outputs changes.

## 2. Apples-to-apples: BM25 vs S inside a 4,000-token budget

**Setup.** `harness/experiments/task_general/hybrid.py` runs everything per instance at its parent commit, on one
index (`prism_bench`'s), in one process. All 108 instances ran: 0 errors.

**Checks on the setup:**

- **BM25 matches the committed baseline.** The recomputed BM25 top 10 equals `reports/task_general/baseline_bm25.json`
  on **108 of 108** instances.
- **S matches Phase 2.** S's ranking matches the frozen Phase 2 S rows (`reports/task_general/phase2/bench_S.json`).
  Its recall differs on 1 of 82 bug-fix and field rows and 4 feature rows, all from the denominator below. Its token
  totals move slightly with the Option A impact wording (pydantic-ai `0a6aca75`: 6,179 → 6,563).
- **The denominator follows BM25.** The gold denominator is BM25's: gold files present at the parent. That includes
  gold files under `.github/`, which PRISM never indexes: all of the gold for 3 fastmcp feature tasks and pydantic-ai
  `0a6aca75`. The Phase 2 report left those out for S; here they count as misses.

**BM25 within a budget** comes in three forms, so the budget is not just "whole files until the cap":

| System | What reaches the prompt |
|---|---|
| `bm25_file` | Whole files in BM25 order. A file counts when its first token is inside 4K |
| `bm25_chunk` | BM25 over definition chunks (each function, class header and method, at most 60 lines), packed whole |
| `bm25_best_chunk` | BM25's file ranking, one best-scoring chunk per file, packed |

**S counts generously.** S counts a file when its first mention (often just a path in a listed line) is inside 4K.
That is more generous than the packers, which count a file only when code from it is in the budget.

**Recall** (mean per instance; scored instances: bug-fix 45, field 36, feature 26):

| Track | System | @1 | @3 | @5 | @10 | within 4K tokens |
|---|---|---|---|---|---|---|
| bugfix | `bm25_file` | 0.456 | 0.743 | **0.800** | 0.872 | 0.539 |
| bugfix | `bm25_chunk` | 0.393 | 0.539 | 0.650 | 0.852 | 0.831 |
| bugfix | `bm25_best_chunk` | 0.456 | 0.743 | **0.800** | 0.872 | **0.894** |
| bugfix | **S** | 0.280 | 0.385 | 0.496 | 0.570 | 0.507 |
| bugfix | RRF (BM25 + S) | 0.359 | 0.567 | 0.672 | 0.767 | 0.787 |
| bugfix | **BM25-seeded S** | 0.443 | 0.650 | 0.739 | **0.874** | 0.791 |
| bugfix | slice only | 0.339 | 0.411 | 0.444 | 0.489 | 0.467 |
| field | `bm25_file` | 0.121 | 0.257 | 0.336 | **0.523** | 0.195 |
| field | `bm25_chunk` | 0.087 | 0.250 | 0.356 | 0.503 | 0.496 |
| field | `bm25_best_chunk` | 0.121 | 0.257 | 0.336 | **0.523** | 0.628 |
| field | **S** | 0.106 | 0.172 | 0.248 | 0.320 | 0.338 |
| field | RRF (BM25 + S) | 0.132 | 0.297 | **0.376** | 0.492 | **0.635** |
| field | **BM25-seeded S** | **0.140** | 0.243 | 0.372 | 0.499 | 0.479 |
| field | slice only | 0.116 | 0.165 | 0.222 | 0.238 | 0.213 |
| feature | `bm25_best_chunk` | 0.196 | 0.336 | **0.392** | 0.408 | **0.474** |
| feature | `bm25_chunk` | 0.203 | 0.328 | 0.359 | **0.443** | 0.448 |
| feature | **S** | 0.044 | 0.044 | 0.049 | 0.062 | 0.106 |
| feature | RRF (BM25 + S) | 0.068 | 0.221 | 0.269 | 0.292 | 0.424 |

**Bug-fix, split by where S's slice starts:**

| Bug-fix subset | System | @5 | @10 | within 4K |
|---|---|---|---|---|
| With a real traceback (31) | `bm25_best_chunk` | 0.790 | 0.895 | **0.927** |
| | BM25 given the traceback too (query + the traceback's identifiers) | 0.831 | 0.911 | 0.922 |
| | S | 0.640 | 0.699 | 0.640 |
| | RRF | 0.766 | 0.823 | 0.884 |
| | **BM25-seeded S** | **0.879** | **0.914** | 0.890 |
| | slice only (the traceback slice) | 0.452 | 0.484 | 0.484 |
| Without a traceback (14) | `bm25_best_chunk` | **0.821** | **0.821** | **0.821** |
| | S | 0.179 | 0.286 | 0.214 |
| | RRF | 0.464 | 0.643 | 0.571 |
| | BM25-seeded S | 0.429 | 0.786 | 0.571 |

**Token use.** The packed systems fill the budget: their median is 3,983–3,997 of 4,000 tokens. S's median output
for its whole scripted session is 9,444 tokens on bug-fix and 3,815 on field; its 4K column counts what reaches the
first 4,000.

### Complementarity

Gold files, summed over instances, by which system has them **within 4,000 tokens** (or in its top 10 where marked):

| Track | Compared | Gold files | Only S | Only BM25 | Both | Neither |
|---|---|---|---|---|---|---|
| bugfix | S vs `bm25_best_chunk` | 62 | **2** | **25** | 26 | 9 |
| bugfix | S vs `bm25_chunk` | 62 | 3 | 21 | 25 | 13 |
| bugfix | S vs `bm25_file` (whole files) | 62 | 14 | 15 | 14 | 19 |
| bugfix | S vs `bm25_file`, top 10 | 62 | 3 | 21 | 29 | 9 |
| bugfix | BM25-seeded S vs `bm25_best_chunk` | 62 | 2 | 9 | 42 | 9 |
| bugfix, no traceback (14) | S vs `bm25_best_chunk` | 16 | **0** | **9** | 4 | 3 |
| bugfix, no traceback (14) | S vs `bm25_file`, top 10 | 16 | 0 | 8 | 5 | 3 |
| bugfix, with traceback (31) | S vs `bm25_best_chunk` | 46 | 2 | 16 | 22 | 6 |
| field | S vs `bm25_best_chunk` | 133 | **8** | **43** | 32 | 50 |
| field | S vs `bm25_chunk` | 133 | 11 | 24 | 29 | 69 |
| field | S vs `bm25_file` (whole files) | 133 | 26 | 7 | 14 | 86 |
| field | S vs `bm25_file`, top 10 | 133 | 11 | 35 | 25 | 62 |
| field | BM25-seeded S vs `bm25_best_chunk` | 133 | 7 | 29 | 46 | 51 |

The 14 bug-fix tasks without a usable traceback are:

- arrow `05cd9b47`, litestar `a29d0a12`, marshmallow `902f99c4`, pendulum `b45e22d8`;
- pydantic `fe5b5ce5`, `9fcca16f`, `dabcc646`;
- pydantic-ai `7d718110`, `0a6aca75`, `26af64a2`;
- rich `7022e202`, sqlglot `70a5027e`, werkzeug `0fff5272`, `f18b06a1`.

On these, S finds **no** gold file that BM25 misses, at 4K or at 10.

**Reading:**

- **Against whole-file BM25, S looks complementary** (14 only-S bug-fix files). But that is BM25 wasting the budget on
  whole files. Against a budget-aware BM25, S's unique contribution is 2 bug-fix and 8 field gold files.
- **Field edits are where structure helps most in absolute terms** (8 files that a lexical retriever cannot reach:
  consumers that never name the field's class). 50 of 133 gold files are still found by neither.

## 3. Deterministic hybrids: BM25-seeded S and RRF

Neither hybrid uses a model or embeddings.

**RRF (k = 60).** It fuses BM25's file ranking with S's first-mention ranking. Within the budget, each fused file
contributes its best BM25 chunk. Its fusion-free reference is `bm25_best_chunk`, the same packer on BM25's ranking.

**BM25-seeded S:**

1. **Seeds:** BM25's top 3 definition chunks, mapped to index definitions.
2. **The PRISM slice:**
   - bug-fix with a traceback: S's traceback slice;
   - bug-fix without one: S's backward slice from the BM25 seeds (offsets 0, 0.35, 0.70);
   - field: S's forward field-edge slice of the class.
3. **Fusion:** the slice's definitions are fused (RRF) with BM25's top 40 chunk definitions.
4. **Packing:** greedily in fused order into 4,000 tokens, each definition's code at most 60 lines.

`slice_only` packs the PRISM slice alone: what the slicer contributes by itself.

**Results:**

| | @5 | @10 | within 4K |
|---|---|---|---|
| Bug-fix, all 45: BM25 (`bm25_best_chunk`) | **0.800** | 0.872 | **0.894** |
| Bug-fix, all 45: BM25-seeded S | 0.739 | **0.874** | 0.791 |
| Bug-fix, all 45: RRF | 0.672 | 0.767 | 0.787 |
| Bug-fix, all 45: **routed** (BM25-seeded S when a traceback exists, else `bm25_best_chunk`) | **0.861** | **0.885** | 0.869 |
| Field, all 36: BM25 | 0.336 | **0.523** | 0.628 |
| Field, all 36: BM25-seeded S | 0.372 | 0.499 | 0.479 |
| Field, all 36: RRF | **0.376** | 0.492 | **0.635** |

**Reading:**

- **Fusion helps when the structure starts from evidence.**
  - With a real traceback, BM25-seeded S is the best ranking of any system: 0.879 at 5 against BM25's 0.790, and
    against 0.831 for BM25 given the same traceback.
  - That last comparison separates what the traceback brings (+0.041 at 5) from what PRISM's slice adds on top
    (+0.048 at 5, +0.003 at 10).
- **Within a 4K budget, the hybrids lose.**
  - BM25 best chunk scores 0.927 on the traceback tasks; BM25-seeded S scores 0.890.
  - The fused list spends budget on whole definitions from the slice (callees, callers) that are not gold. One
    best-matching chunk per file reaches more files.
- **From BM25 seeds alone (no traceback), the slice drifts away from the gold files**: 0.429 at 5 against BM25's 0.821.
- **RRF of two ranked lists mostly dilutes BM25's.** S's list is weaker on every track. The one exception is the field
  track within the budget (0.635 vs 0.628), within noise on 36 instances.
- **The routed policy** decides from what the task supplies (a traceback or not), not from the gold files. It has
  the best bug-fix ranking (0.861 at 5, 0.885 at 10), at a cost of 0.025 within the 4K budget.

## 4. External-decorator sibling fallback

**The gap.** In Phase 2, S's exemplar needs an anchor: a registry, a registered handler or a decorator family the
index resolves. A new definition whose decorator comes from outside the repository has none.

**The fallback.** `prism.impact.exemplar.exemplar_for_decorator_head(builder, root, head, file, origin=)` groups
siblings by the decorator's leaf name (the wiring graph's unresolved-head families). It keeps those whose head names
**the same thing through their own file's imports** (`decorator_origin`):

- `from twisted.internet.defer import inlineCallbacks` matches `twisted.internet.defer.inlineCallbacks`;
- the same leaf name imported from another package does not match.

It then ranks them as `pick_exemplar` does: product code, registered, tested, four-axis shape. The fallback is a
library function measured here; no arm calls it.

**Which tasks are "external".** A decorator is external when its head's first name is imported, in the new
definition's own file at the commit, from a top-level package that is not in the repository
(`hybrid.head_origin`, `hybrid.is_external`). That is stricter than "no anchor resolved", which the Option A audit
counted as 5. Two of those five (marshmallow `@NumberSchema.validator` / `.preprocessor`) are local classes, not
external packages. By the import rule, **7 of 26** feature tasks have an external decorator, all without an exemplar
from S:

| Task | Decorator → origin | Fallback sibling | Parts |
|---|---|---|---|
| scrapy `b48959ac` | `@inlineCallbacks` → `twisted.internet.defer.inlineCallbacks` | `scrapy.crawler.CrawlerRunner.join` | definition, decorator, **test** |
| scrapy `48590c10` | `@implementer` → `zope.interface.implementer` | `scrapy.core._http2.protocol.H2ClientFactory` | definition, decorator, **test** |
| pydantic-ai `b4a2846e` | `@pydantic.with_config` → `pydantic.with_config` | `…_deferred_capabilities.LoadCapabilityArgs` | definition, decorator, **test** |
| packaging `029f4158` | `@nox.session` → `nox.session` | `noxfile.lint` | definition, decorator |
| fastmcp `858210cc` | `@model_validator` → `pydantic.model_validator` (its second new definition; the first, `@flow` → `prefect.flow`, has none) | `…skills.skill.SkillManifest.validate_files` | definition, registration |
| fastmcp `a19dc7a2` | `@flow` → `prefect.flow` | none: the only other uses are under `.github/`, which is not indexed | — |
| instructor `9fe3c83e` | `@validate_call` → `pydantic.validate_call` | none: no other definition in the repository uses it | — |

**Exemplar coverage on the 26 feature tasks:**

| | Shown | Complete (definition + registration or shared decorator + test) |
|---|---|---|
| S (Phase 2 exemplar, this run) | 14 | 8 |
| S + external-decorator fallback | **19** | **11** |

The audit's 70% target is 18.2 tasks. With the fallback, 19 of 26 (73%) get an exemplar, and 11 (42%) get a complete
one.

## Tests

| File | Tests | Covers |
|---|---|---|
| `tests/test_generated_dirs_excluded.py` | 2 | `.prism/` is never a text mention nor an indexed file. The mention test fails before the fix |
| `tests/test_phase2_5.py` | 9 | Definition chunks (class headers, methods, decorators, unparsable files); the chunk header and cap; RRF scores and ties; the packer skipping what does not fit; recall at rank and in budget; `decorator_origin` through aliases and module imports; the fallback grouping by imported origin (a same-named decorator from another package excluded), with definition, decorator and test parts; the origin override; `head_origin` / `is_external` on a real commit |

Regression set (golden, find-references, Option A, phase 1/2, menu, gateway, families, MCP server and the new tests):
**235 / 235**. Full suite, one file at a time (305 top-level files): 303 pass; `test_r3_equivalence.py` holds only a
skipped test; `test_debug_logger.py` keeps its 4 setup errors, the same on the code before this work (see
`docs/architecture/OPTION_A_VERIFY.md`). Test subdirectories: 380 passed, 5 skipped, 1 xfailed.

## Files

| Path | Content |
|---|---|
| `src/prism/gateway/text_mentions.py` | `GENERATED_DIRS`; `.prism/` excluded |
| `src/prism/cli.py`, `src/prism/traversal/_cache_keys.py` | `.prism` named in the ignore lists |
| `src/prism/impact/exemplar.py` | `rank_candidates`, `decorator_origin`, `exemplar_for_decorator_head` |
| `harness/experiments/task_general/hybrid.py` | The Phase 2.5 benchmark and report |
| `harness/experiments/task_general/prism_bench.py` | The checkpointed runner takes any per-instance function |
| `reports/task_general/phase2_5/` | `hybrid.json` (per-instance rows), `summary.json`, `fallback.json`, `bm25_traceback.json`, `rss_by_stage.json`, `rss_release.json`, `rss_pinning.json` |

## 4b. `pydantic-ai`: peak memory while indexing

**Setup.** pydantic-ai at `682bb8e33` has 2,864 indexed files (60.8 MB of source) and 119,247 symbols. The graph has
159,397 nodes, 333,142 call/structure edges and 132,262 reference edges. `build_pipeline(tag=False)` (what the
session index runs) takes 540–575 s on this machine.

**RSS by stage** (sampled every 0.25 s):

| Stage | Max RSS |
|---|---|
| Pass 1 (definitions: every file parsed) | 4,239 MB |
| Pass 2 (calls, dispatch, references) | 5,796 MB |
| Built | **5,797 MB (peak)** |

The benchmark's per-instance peak of about 8 GB on pydantic-ai, seen in Phase 2, is this plus the tool layer's own
structures: the wiring graph, the slice graphs and the change-context builder.

**Where the memory is.** A release experiment after the build cleared parts of the index one at a time. After each,
`gc.collect()` and `malloc_trim(0)` returned the freed pages, and the drop in RSS was recorded:

| Released, in order | RSS after | Freed |
|---|---|---|
| (built) | 5,793 MB | — |
| The builder's containers of tree-sitter nodes (`_parsed_files`, `_def_nodes`: 119,070 `Node`s) | 5,741 MB | 52 MB |
| The **tree-sitter syntax trees** (`ParsedFile.root_node`, and the process-wide parse cache `prism.parser.cache`, which holds every file's `ParsedFile` a second time) | 3,545 MB | **2,197 MB** |
| Every other builder container (dispatch sites, the span index, the symbol and graph structures, the per-class indexes) | 2,029 MB | 1,515 MB |

**The hot spot is the tree-sitter trees: about 2.2 GB, 38% of the peak.**

- **What keeps them alive.** Every `ParsedFile` keeps its tree (`root_node`). The parse cache keeps every
  `ParsedFile` again. The builder's `_def_nodes` keeps a `Node` per definition, and a node keeps its whole tree alive.
- **Why release order matters.** A first run released the trees and the parse cache *before* `_def_nodes`: it freed
  only 225 MB, because the definition nodes still pinned the trees.
- **The next largest part** is the builder's own Python structures, about 1.5 GB.
- **What remains** (about 2.0 GB) is the interpreter, the modules, the allocator's retained arenas, and caches outside
  the builder.

**What drives the size.** The largest sources are tests: `tests/models/test_openai_responses.py` (1.0 MB),
`tests/models/test_anthropic.py` (0.9 MB), `tests/test_agent.py` (0.6 MB). One file is a bundled JavaScript asset
(`…/web/static/assets/app.js`, 0.5 MB), indexed as JavaScript.

**Options** (proposed, none applied):

1. **Drop the trees after pass 2,** keeping only what later passes and the tools read: spans and sources. This needs
   `_def_nodes` to hold spans instead of `Node`s, and the incremental re-index to re-parse the files it marks dirty
   (it does already).
2. **Do not keep the parse cache's second reference** once the builder owns the `ParsedFile`.
3. **Skip vendored or built assets** (`static/assets/*.js`) by default.

`tracemalloc` (Python-heap attribution) could not be measured at the same time: the instrumented build was killed for
memory while the benchmark ran beside it. The release experiment attributes the native and Python parts directly
instead.

## Limits

- **Retrieval, not resolution.** A scripted policy and fixed packers, no model. A gold file in the prompt is a
  precondition for a fix.
- **Unequal counting rules.** S counts a file at its first mention; the packers count it only when code from it is
  in the budget. Both rules favour S, and S is still behind.
- **Small subsets.** 31 traceback tasks, 14 without; 36 field and 26 feature tasks. Differences of a few hundredths
  are within noise.
- **One chunking scheme.** Definition chunks at most 60 lines, one best chunk per file for the file-ranked packers.
  Another chunking would move the BM25 numbers; it would not give S its missing files.
- **The traceback advantage.** The seeded hybrid gets the traceback, and BM25's own query does not. The "BM25 given
  the traceback" row is the fair comparison.
- **The fallback's reach.** It sees only indexed code: `.github/` workflows and installed packages are outside it.
