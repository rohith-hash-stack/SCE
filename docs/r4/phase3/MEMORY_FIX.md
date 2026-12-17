# Step 2: memory fix (lean trees)

Phase 2.5 measured a **5.8 GB** peak while indexing pydantic-ai at `682bb8e33` (2,864 files, 64 MB of Python). The
syntax trees held about 2.2 GB of it. This change releases them **during** the build and keeps them released after
it. The index it builds is unchanged.

No model, Kaggle or GPU hours were used. The frozen R4 records are untouched.

## Summary

Same-day measurements on pydantic-ai: the old behaviour (`PRISM_LEAN_TREES=0`) and the new default, on one machine.

| pydantic-ai | Before (eager) | **After (lean, default 16 MB budget)** |
|---|---|---|
| **Peak RSS during build** | 5,791 MB (pass 2) | **1,649 MB** (−72%) |
| Peak RSS, pass 1 | 4,233 MB | **992 MB** |
| **RSS after indexing** (index in memory, after `gc.collect()`) | 5,792 MB | **1,650 MB** |
| Build time | 582 s | 709 s (+22%); 11,557 files parsed again, 4.0 per file |
| Incremental re-index of one edit (236 files re-resolved) | 108 s, peak 6,997 MB | 243 s, peak 2,060 MB (measured after every tree was dropped) |
| Incremental index = full build of the edited tree | – | **identical** (`diff_indexes`); the new call edge is there |
| Index parity, 14 other benchmark repositories, 2 lean settings | – | **identical**: symbols, graph, reference graph, every definition node, tags, import maps, dispatch sites |
| Build time, the 14 repositories that fit the budget | – | within noise of eager (no file parsed twice) |

**The trade-off is time, and only on repositories larger than the budget.**

- **Where it applies.** Only pydantic-ai, of the 15 benchmark repositories, is larger than the 16 MB budget. There
  the bounded memory costs +22% build time and about 2.3× per incremental re-index, because files are parsed again.
- **Restoring the old speed.** `PRISM_TREE_BUDGET_MB=80` holds all of pydantic-ai's trees: 612 s, 5,826 MB, no
  re-parse. The old memory comes back with it.
- **For the study.** The plan should state the budget explicitly in its configuration
  (`docs/r4/phase3/STUDY_PLAN.md`).

## 1. What held the trees, and what changed

**What held the trees.** A tree-sitter tree, with the Python node objects that cache its children, takes about 30
times its source in memory. Three references kept every file's tree alive for the whole build and for as long as the
index lived:

| Holder | Before | Now |
|---|---|---|
| `ConcreteGraphBuilder._parsed_files` | `ParsedFile.root_node` per file | `LazyParsedFile`: source bytes kept; the tree lives in a bounded store (`TREES`) and is parsed again from the same bytes when read after being dropped |
| `ConcreteGraphBuilder._def_nodes` | a `Node` per definition (119,247 here). A node pins its whole tree | `DefNodeMap`: a span per definition: (file, start byte, end byte, levels above the smallest node covering the range) |
| The process-wide parse cache (`prism.parser.cache`) | a second reference to every `ParsedFile`, and **one more entry per edit** (old content keys were never removed) | holds the `LazyParsedFile`, so no tree. **One entry per path**: an edited file's new entry replaces the old one |

**The span map.**

- **Where a span is made.** A span is made in pass 1, right after each file's definitions are collected. It is
  checked when it is made: it is kept only if it locates the very same node in the file's tree. Otherwise the node
  itself is kept, as before; this never happened on any of the 14 repositories (`kept_nodes = 0`).
- **What a read returns.** Reading a definition returns a `Node` in the file's current tree. While that tree is held,
  it is the same object on every read, so walks keep the node's cached children.

**The store (`prism.parser.lean.TREES`).**

- **Budget.** Trees are held within a budget of source bytes (`PRISM_TREE_BUDGET_MB`, default 16). Every repository
  in the benchmark except pydantic-ai fits in it (the largest, fastmcp, is 12 MB), so none of them ever parses a file
  twice.
- **Eviction.** Over budget, the tree dropped is the most recently used one other than the one just read.
  - Each pass walks every file in the same order. Under least-recently-used eviction, a walk over more files than the
    budget holds would find none of them still parsed on the next pass.
  - With this rule, the trees held across a pass stay held.
  - On instructor at a 3 MB budget (its source is 3.8 MB, 686 files), 518 files are parsed again over the whole
    build.
  - On pydantic-ai, the first version of this change, with LRU eviction, parsed 16,021 files again (5.6 per file) and
    took 845 s. This one parses 11,557 (4.0 per file) and takes 709 s files again.
- **Pinning.** The file being processed is pinned during each pass's per-file work, so its tree is never dropped
  mid-file, and at least 8 trees are always held.

**During resolution, not only after.**

- **Pass 1.** Each file's tree can go as soon as its definitions are collected.
- **Passes 2a–2d.** Each pass walks the files in order, each file pinned only while it is processed. So at most the
  budget's worth of trees is alive at any time.
- **Arity checks.** Arity checks (`_resolve_ambiguous_call` → `_param_count`) read candidate definitions all over the
  repository. Their parameter counts are now noted in pass 1, while the tree is held. In a stress test, this cut
  re-parses on pendulum from 14,585 to 1,458.

**The switch.** `PRISM_LEAN_TREES=0` restores the old behaviour exactly: plain dict, `ParsedFile`, every tree held.
The cache-hit path (`prism.runtime.index_cache`) rehydrates lean files and spans in the same way.

## 2. pydantic-ai: peak and post-index RSS

**Measurement** (`reports/task_general/phase3/rss_lean.py`):

- `/proc/self/status` VmRSS is sampled every 0.25 s.
- Stages are marked by wrapping pass 1 and pass 2.
- The build is `build_pipeline(use_cache=False, tag=False)`, as the working index builds it (tags are lazy).

| pydantic-ai at `682bb8e33` | Eager (`PRISM_LEAN_TREES=0`) | **Lean, 16 MB (default)** | Lean, LRU eviction (first version) | Lean, 80 MB (all trees held) |
|---|---|---|---|---|
| Peak RSS, pass 1 | 4,233 MB | **992 MB** | 1,348 MB | 3,723 MB |
| Peak RSS, pass 2 (= build peak) | 5,791 MB | **1,649 MB** | 1,860 MB | 5,826 MB |
| RSS after indexing | 5,792 MB | **1,650 MB** | 1,860 MB | 5,826 MB |
| RSS after dropping every held tree | (nothing to drop) | 1,642 MB | 1,860 MB | 5,290 MB |
| Trees held after the build | 2,864 | 638 (16 MB of source) | 343 | 2,864 |
| Files parsed again during the build | 0 | 11,557 | 16,021 | 0 |
| Build time | 582 s | 709 s | 845 s | 612 s |
| Definitions held as spans / as nodes | – | 119,070 / 0 | 119,070 / 0 | 119,070 / 0 |
| Parse-cache entries | 2,864 (with trees) | 2,864 (source only) | 2,864 | 2,864 |

**Reading:**

- **Memory during resolution is bounded.** Pass 1 stays under 1 GB, against 4.2 GB eager. Pass 2 adds the graph, the
  symbol table and resolution state (about 650 MB), and nothing grows with the number of trees.
- **What a held tree costs.** 80 MB, holding every tree, is as large as eager: the trees, not the containers, are the
  memory.
- **RSS does not fall when held trees are dropped after the build** (1,650 → 1,642 MB). The C allocator keeps freed
  pages for reuse. The bound that matters is the peak: nothing after the build grows it.
- **Timing caveat.** Timings are wall-clock on a 4-core machine. Other jobs (parity runs, the test suite) ran beside
  some measurements, so differences of about 10% are within noise.

## 3. Parity

**Method** (`reports/task_general/phase3/parity.py`): for each of the 14 benchmark repositories other than
pydantic-ai, three builds are compared:

1. eager (`PRISM_LEAN_TREES=0`, the old code path);
2. lean at the default budget;
3. lean at a stress budget of 0 MB, where only 8 trees are held and the rest are parsed again on every read.

**What is compared:**

- `diff_indexes`: symbols, graph nodes and edges with attributes, and reference edges;
- every definition's (start byte, end byte, node type);
- the tag matrix;
- every import map;
- the dispatch sites;
- the index errors.

| Repository | eager (s) | lean (s) | stress (s) | stress: files parsed again | definitions as spans | kept as nodes | lean = eager | stress = eager |
|---|---|---|---|---|---|---|---|---|
| aiohttp | 33.8 | 35.1 | 48.4 | 1,433 | 9,710 | 0 | yes | yes |
| arrow | 7.4 | 8.0 | 9.9 | 113 | 1,928 | 0 | yes | yes |
| cattrs | 3.1 | 3.3 | 4.5 | 975 | 2,247 | 0 | yes | yes |
| fastmcp | 73.8 | 83.5 | 115.3 | 9,111 | 25,553 | 0 | yes | yes |
| instructor | 18.4 | 18.6 | 27.6 | 5,834 | 9,396 | 0 | yes | yes |
| litestar | 25.4 | 24.5 | 32.8 | 8,851 | 14,094 | 0 | yes | yes |
| marshmallow | 7.3 | 7.5 | 9.6 | 250 | 2,663 | 0 | yes | yes |
| packaging | 10.7 | 11.9 | 15.3 | 636 | 3,425 | 0 | yes | yes |
| pendulum | 5.4 | 5.6 | 6.9 | 1,406 | 1,932 | 0 | yes | yes |
| pydantic | 119.5 | 106.3 | 123.6 | 20,302 | 48,010 | 0 | yes | yes |
| rich | 10.5 | 8.5 | 13.5 | 1,637 | 3,197 | 0 | yes | yes |
| scrapy | 32.6 | 33.5 | 46.4 | 4,873 | 12,641 | 0 | yes | yes |
| sqlglot | 162.7 | 162.7 | 211.8 | 2,253 | 11,414 | 0 | yes | yes |
| werkzeug | 7.7 | 7.6 | 10.7 | 1,163 | 3,632 | 0 | yes | yes |

**Reading:**

- **Identical everywhere.** All 14 repositories match on every compared field, in both lean settings. Every
  definition became a verified span; none had to be kept as a node.
- **Time.** Lean at the default budget runs within noise of eager on repositories that fit the budget (all 14 do).
  The stress setting, which parses files again constantly, costs 1.0–1.6× eager.

**The same checks as unit tests** (`tests/test_lean_trees.py`, 7):

- eager = lean = stress;
- definitions read correctly after every tree is dropped;
- an incremental re-index after dropping every tree equals a full build, and the previous index still reads its own
  pre-edit code;
- one parse-cache entry per path, with no tree in it;
- the store's budget, pinning and minimum;
- a node that cannot be verified is kept as a node;
- the index-cache hit path rehydrates spans.

## 4. Incremental re-index after the trees are cleared

**On pydantic-ai** (`rss_lean.py --edit --full-check`):

- every held tree is dropped (`TREES.clear()`);
- a function that calls an existing one is appended to `pydantic_ai_slim/pydantic_ai/_utils.py`;
- the index is re-built incrementally (`build_incremental`, as W3 does);
- the result is compared with a full build of the edited tree.

| | Eager | **Lean, 16 MB** | Lean, 80 MB |
|---|---|---|---|
| Trees held when the edit arrives | all (pinned by nodes and the parse cache) | **none** (`TREES.clear()`) | none (`TREES.clear()`) |
| Files re-resolved (dirty) | 236 of 2,864 | 236 | 236 |
| Time | 108 s | 243 s | 157 s |
| Files parsed again | 0 | 10,237 | 2,863 |
| Peak RSS | 6,997 MB | **2,060 MB** | 5,385 MB |
| The new edge `_lean_probe_caller → abandon_threads_on_cancel` | yes | **yes** | yes |
| Incremental index vs a full build of the edited tree | – | **identical** (`diff_indexes`: symbols, nodes, edges, reference edges) | – |

The same check on a small repository, with a body edit and an added caller, is a unit test
(`test_incremental_reindex_after_clearing_trees_matches_a_full_build`).

The previous index keeps its own source bytes. When asked after the edit, it parses its own pre-edit text again,
which is what the static guard compares against.

## 5. Files

- `src/prism/parser/lean.py` (new): `TreeStore` / `TREES`, `LazyParsedFile`, `DefNodeMap`, `parse_lazy`, the
  switches.
- `src/prism/parser/cache.py`:
  - lean entries;
  - one entry per path;
  - `clear_cache` also clears `TREES`.
- `src/prism/graph/concrete_builder.py`:
  - `DefNodeMap` when lean;
  - per-file pinning in passes 1 and 2a–2d;
  - `seal` after each file's pass 1;
  - `_note_param_counts`;
  - two whole-map loops that now read only the definitions they need.
- `src/prism/summaries/digest.py`: `_indexed_defs` reads only the file's definitions.
- `src/prism/runtime/index_cache.py`: the cache-hit path builds lean files and spans.
- `tests/test_lean_trees.py` (new, 7).
- `tests/phase_h/test_engine_extensibility.py`: an edited file's entry replaces its old one (was: both kept).
- `reports/task_general/phase3/`:
  - `lean_parity.jsonl`;
  - `rss_pydantic_ai_lean.json`;
  - the scripts.
