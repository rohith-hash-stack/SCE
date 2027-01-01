# Option A: build and verification

This implements the recommendation of `docs/architecture/SINGLE_VS_MULTI_TURN_AUDIT.md`:

- **Option (A):** a shared graph core with a separate multi-turn session interface;
- **from (B):** explicit hop caps that report truncation;
- **conflicts addressed:** C1–C6 from the audit.

Everything was built and verified locally. No Kaggle or GPU job was run, and the frozen R4 records (`e2c1afbe`,
`731eb225`, `b9c82637`, `154fbd11`) are untouched.

## Results at a glance

| Check | Result |
|---|---|
| `_scan_string` (sqlglot) live impact line | Was "59 transitive caller(s); tests that reach it: 37". Now "59 static transitive caller(s) within 6 hops (…); cut at hop 6: 2520 more caller(s) beyond it (1652 of them tests), so these counts are not the total; tests that reach it within 6 hops: 37." |
| Zero-caller symbols from the audit (6) | Each now names why it may run: 2 f-string `getattr` lookups, 2 protocol methods, 1 `partial(...)` value use. `msgspec_attrs_unstructure_factory` also gains 12 callers reached through that value use, 9 of them tests |
| Dead helpers | "0 static callers … no indirect use found …: likely unused", with its caveat. A generic `getattr(mod, f"_{name}")` does not mark every private name |
| The harness's writes into the MCP server's private caches | Gone. `ToolLayer` answers through its own `prism.session.Session`, passed as `session_id` |
| Shipped MCP server | New `prism.session_open` / `prism.session_refresh` / `prism.session_close`. `session_id` on the five surface tools. Incremental re-index and the post-edit guardrail available to any client |
| Lazy change-context sections | The menu answer computes 4 of 10 sections, plus 2 more in arm S. With a fresh builder: werkzeug 0.21–0.45 s → 0.06–0.10 s; sqlglot 0.87–2.41 s → 0.29–1.11 s. With the reused builder: most calls ≤ 0.05 s |
| Arms M–Q | Byte-identical. Q: 225/225 calls on werkzeug, cattrs and pendulum, outside a pre-existing nondeterministic cache mention |
| Arms R and S | Identical outside the intended wording. 450/450 calls, including an edit, the guardrail note and the post-edit answers |
| Tests | `tests/test_option_a.py` 24/24; regression set 195/195; golden 82/82 (18 `prism_change_context` files re-recorded, section 8 only); full suite: see [Tests](#tests) |

## What changed

### 1. Explicit caps and truncation flags (C3)

**`prism.packer.candidate_index.walk_callers(builder, seed, max_hops, include_tests, count_beyond, indirect)`**
returns a `CallerWalk`:

- `hops`: the same `{caller: hop}` that `upstream_callers_by_hop` returns, so the dict API is unchanged;
- `truncated`: callers exist past `max_hops`;
- `beyond` / `beyond_tests`: what lies past the cap. With `count_beyond`, the walk counts on, uncapped up to hop 64,
  without listing;
- `indirect`: see step 2.

The capped walk itself is unchanged. Its cut detection notes callers one step past the cap that pass the same
filters.

**Where the new fields surface:**

| Surface | Change |
|---|---|
| `prism.impact.context` (shipped `prism.change_context`, section 8) | "N static transitive callers within 6 hops", a "Cut at hop 6: M more callers beyond it (T of them tests) … not the total" line, and "Tests that reach it within 6 hops" when cut. `ChangeContextBuilder.impact()` returns `max_hops`, `truncated`, `beyond`, `beyond_tests` |
| `prism.blast_radius` | Adds `callers_max_hops`, `callers_cut_at_cap`, `callers_beyond_cap`, `callers_beyond_cap_tests`. Existing keys unchanged |
| Live menu impact line, R and S (`ToolLayer.honest_impact`, set by `phase1_gateway`) | The same facts in one line (`_impact_menu_lines`). Other arms keep their line |
| Arm S forward slice (`Slice.total`, `.d_max`, `.beyond`) | "(forward slice, nearest first, by role; 12 of 30 within distance 3; 41 more past distance 3, not listed)" |
| Arm S exemplar test (`exemplar.test_search`) | "Its test (f:l) [1 of 4 found within 3 hops; search cut at hop 3: more tests may reach it]" |

### 2. The "no static call path" note, and value-use edges in the walk (C4)

**`prism.impact.reachability.indirect_cues`** lists the static cues that a definition with no static caller runs
anyway. Each cue names where it was found.

| Cue | Signal |
|---|---|
| `protocol` | A dunder other than `__init__` (`__iter__`: `for`, `iter()`; `__deepcopy__`: `copy.deepcopy()`; …) |
| `value` | A `value` edge in the reference graph: `partial(f)`, `register(T, f)`, `{"k": f}` |
| `decorator_use` | It is itself used as a decorator, so it runs at import |
| `decorated` | A non-builtin decorator on it |
| `registered` | A registration in the wiring graph, when that graph is already built (arm S) |
| `exported` | In `__all__` or imported by a package `__init__.py` |
| `dynamic_name` | A `getattr` whose name is built from literal pieces the name fits (`f"_first_of_{unit}"`, `x + "_sql"`), or names it exactly. At least 3 fixed characters are required, so `f"_{name}"` matches nothing |

**How the note reads.** With no cue, the note says "likely unused". It adds the one blind spot no static cue
covers: a lookup with a fully computed name (`getattr(obj, name)`, a framework proxy). For a non-Python file, where
uses other than calls are not indexed, it says PRISM *cannot tell*, instead of "likely unused".

**Value-use edges in the walk.** `walk_callers(indirect=True)` follows the reference graph's `value` edges, from the
seed and from each caller, then the callers of those users. This covers `partial(...)`, registration calls and
dispatch tables already in the graph. Tentative dispatch edges were already followed. These callers are kept apart
(`CallerWalk.indirect`) and reported as "+K more reached through value uses … e.g. …", never mixed into the static
count.

### 3. `prism.session` (C1, C2)

| Part | What it is |
|---|---|
| `prism/session/workspace.py` | `WorkspaceIndex`: the R3 harness's `WorkingIndex` moved into PRISM unchanged (shadow tree, edit gating, incremental re-index), plus a plain-copy shadow for a workspace outside git. `harness/experiments/r3/working_index.py` re-exports it as `WorkingIndex` |
| `prism/session/session.py` | `Session`: owns its index, a `RepoContext` per index (lazy by default), the `StaticGuard`, and per-index services. `refresh()`; `notify_edit(paths)` → `EditReport{changed, gated, rebuilt, seconds, notes}`; `close()` drops its context and parse-cache entries and removes the shadow it owns. `SessionRegistry` keys sessions by an opaque `session_id` (LRU, 16 by default); `SESSIONS` is the process's registry. Workspace paths are checked: an absolute path outside the workspace, or any `..`, is refused |
| `RepoContext.services` (`prism/mcp/cache.py`) | The change-context builder and the question index, held per context. A reindex or refresh makes a new context, so they never go stale, and nothing is process-global |
| MCP server (`prism/mcp/server.py`) | `prism.session_open(repo_path, auto_refresh=True, incremental=True)`, `prism.session_refresh(session_id, paths)`, `prism.session_close(session_id)`. `session_id` is accepted by `prism.slice`, `prism.explain`, `prism.blast_radius`, `prism.change_context` and `prism.ask` (error `-32004` for an unknown or closed session; `-32602` if `repo_path` is not the session's workspace). `prism.ask`'s question index moved onto its context (`_nlq_indexes` is kept, empty, for callers that clear it) |
| Harness (`harness/experiments/r3/tools.py`) | `ToolLayer` makes a `Session` over its `WorkingIndex` (not owned; guard off) and attaches it under a handle. `_sync` is `session.refresh()`; MCP tools are called with `session_id`; `static_check` runs through `session.notify_edit`. It no longer touches `server._cache._entries` or `server._nlq_indexes`, and never calls the process-wide `evict_derived_caches()` (derived caches are content-keyed and LRU-bounded) |

**Handles, not connections.** The client passes `session_id` with every call; nothing is tied to a transport
connection. That works the same over stdio, from the CLI, and under stateless Streamable HTTP. The session itself
lives in the serving process's memory, so a deployment with several server processes needs requests for one session
routed to the same process (see [Limits](#limits)).

### 4. Lazy change-context sections (C5)

`ChangeContextBuilder.build(..., sections=...)`:

- **Sections:** any of `codebase`, `group`, `anchor`, `callers`, `references`, `callees`, `conventions`, `siblings`,
  `caller_code`, `impact`. `anchor` is always included; the default is all of them, so the output is unchanged.
- **What is skipped:** unrequested sections are left empty and are not computed. The directory groups are built on
  first use only.
- **Rendering** drops the empty overview and group sections.
- **MCP:** `prism.change_context(sections=[...])` validates the names.
- **Builder reuse:** the server reuses one `ChangeContextBuilder` per context, with its entry points, digests and
  groups.
- **The menu answer** asks for `anchor`, `callers`, `references` and `impact`, plus `callees` and `conventions` in
  arm S: exactly the fields it reads.

## Backwards compatibility of the arms

A parity script (run locally, not committed) ran the same calls through the code at `6af71381` and through the new
code, on throwaway worktrees of werkzeug, cattrs and pendulum. The calls were:

- `prism_change_context`, `prism_find_references` and `prism_read_code` on 24 sampled symbols;
- then an edit (a new module with a broken import and a call that no longer binds);
- `static_check`;
- `prism_change_context` and `prism_find_references` again.

| Arm configuration | Calls | Identical | Differences |
|---|---|---|---|
| Q (menu; full rebuild; eager context) | 225 | 225, ignoring `.prism/` cache mentions | Only `prism_find_references` text mentions inside the generated `.prism/flow_cache.json`. The **old code against itself** differs in the same way (21 of 75 calls on pendulum): pre-existing nondeterminism, not this change |
| R (W1, lazy, incremental, guardrail, honest impact) | 225 | 225 outside the intended wording | 69 calls: the impact line and its cue / value-use lines |
| S (R + Phase 2) | 225 | 225 outside the intended wording | As R, plus the forward-slice header (3 calls) and the exemplar's test note (3 calls) |

"Outside the intended wording" means each output is identical once these are removed:

- the impact block (the `Impact:` line and its indented lines);
- the forward-slice header;
- the exemplar test line;
- `.prism/` mentions.

That covers the guardrail note after the edit and every post-edit answer. Through the session, `ToolLayer` answers
exactly as before. The menu answer's lazy sections produce the same text as the full package.

**Intended wording changes, R and S only:**

1. The impact line:
   - "Impact: N static transitive caller(s) within 6 hops (…)";
   - when cut: "; cut at hop 6: M more caller(s) beyond it (T of them tests), so these counts are not the total;
     tests that reach it within 6 hops: K";
   - an indented "+K more reached through value uses …" line;
   - "Impact: 0 static callers." followed by the indented cue or "likely unused" lines.
2. Arm S's forward-slice header gains "N of M within distance 3; K more past distance 3, not listed".
3. Arm S's exemplar test line gains "[1 of N found within 3 hops; search cut at hop 3: more tests may reach it]",
   placed after the location so the benchmark's exemplar parser still reads it.

**Shipped `prism.change_context` (not an arm switch):** section 8 uses the wording of `impact_lines`. 18 golden
files were re-recorded, section 8 only. `tests/golden/KNOWN_DEFECTS.md` records it.

## The audit's symbols after Option A

The menu impact line, measured on the R4 / Phase 2 clones at their checked-out HEADs:

| Symbol | Before | After |
|---|---|---|
| sqlglot `TokenizerCore._scan_string` | 59 callers; tests: 37 | 59 within 6 hops; cut: 2,520 more (1,652 tests); +2 through value uses (2 tests) |
| werkzeug `EnvironBuilder.get_environ` | 240 callers; tests: 197 | 240 within 6 hops; cut: 26 more (1 test) |
| pendulum `_parse_iso8601_interval` | 43 callers; tests: 37 | 43 within 6 hops; cut: 14 more (13 tests); +1 through value uses (1 test) |
| pendulum `Date._first_of_month` | 0; tests: 0 | 0 static callers; fits `getattr(self, f"_first_of_{unit}")` (`date.py:522`) |
| pendulum `Duration.__deepcopy__` | 0; tests: 0 | 0 static callers; protocol method (`copy.deepcopy()`) |
| werkzeug `MultiDict.__iter__` | 0; tests: 0 | 0 static callers; protocol method (`for`, `iter()`, unpacking) |
| sqlglot `DorisGenerator.filter_sql` | 0; tests: 0 | 0 static callers; fits `getattr(self, f"{node.key}_sql")` (`generator.py:4466`) |
| cattrs `msgspec_attrs_unstructure_factory` | 0; tests: 0 | 0 static callers; +12 through value uses (9 tests, e.g. `configure_converter`, `make_converter`); passed as a value in `configure_passthroughs` |
| werkzeug `http.parse_options_header` | 30; tests: 14 | 30 within 6 hops (not cut); +15 through value uses (2 tests) |
| sqlglot `Generator.sql` | 1,128; tests: 0 | 1,128 within 6 hops (not cut); tests: 0 (its tests reach it through dispatch, which this does not cover) |

**Per-call cost** of the change context, in seconds:

| Symbol | All sections, new builder | Menu sections, new builder | Menu sections, reused builder (1st / 2nd) |
|---|---|---|---|
| werkzeug `parse_options_header` | 0.45 | 0.10 | 0.045 / 0.027 |
| werkzeug `get_environ` | 0.31 | 0.09 | 0.026 / 0.024 |
| werkzeug `MultiDict.__iter__` | 0.21 | 0.06 | 0.010 / 0.008 |
| pendulum `_first_of_month` | 0.24 | 0.03 | 0.008 / 0.006 |
| cattrs `msgspec_attrs_unstructure_factory` | 0.16 | 0.02 | 0.007 / 0.004 |
| sqlglot `_scan_string` | 0.92 | 0.33 | 0.05 / 0.69 |
| sqlglot `filter_sql` | 0.87 | 0.29 | 0.010 / 0.007 |
| sqlglot `Generator.sql` | 2.41 | 1.11 | 0.83 / 1.38 |

The "all sections" column already includes the new uncapped count and the value-use walk. On hubs, those two walks
dominate what remains (`_scan_string`, `Generator.sql`).

## Tests

`tests/test_option_a.py` has 24 tests:

**Truncation on a `_scan_string`-shaped hub** (a 10-level call chain with tests at levels 1 and 7–10):
- `walk_callers` counts and flags what lies past the cap, and `upstream_callers_by_hop` is unchanged;
- section 8 says "within 6 hops" and "Cut at hop 6: 8 more callers beyond it (4 of them tests)";
- `prism.blast_radius` reports its cap;
- the menu line wording.

**Indirect dispatch vs dead helpers:**
- one test per cue kind: f-string `getattr`, protocol, `partial(...)`, decorated, used as a decorator, `__all__`;
- three dead helpers get no cue and read "likely unused", including one next to a generic `getattr(mod, f"_{name}")`;
- the value-use walk reaches `configure → setup → test_setup` apart from the static callers.

**`prism.session`:**
- two sessions on two workspaces: an edit in one leaves the other's index unchanged;
- the server's snapshot cache is untouched, and `evict_derived_caches` is never called;
- closing one session leaves the other working;
- LRU eviction;
- a plain-directory workspace, with a guardrail note and a refused `..` path;
- `ToolLayer` answers through its session without touching the server cache.

**The MCP edit-refresh flow:**
- `prism.session_open`;
- `prism.change_context(session_id=…)`;
- an edit not seen without a refresh;
- `prism.session_refresh` with the guardrail's notes (the broken import and the call that no longer binds), then
  the new caller;
- path, workspace and unknown-session errors (`-32004`);
- `auto_refresh` picking up an edit on its own.

**Lazy change context:**
- unrequested sections are never computed (patched `GroupIndex` and `caller_excerpt` fail if called), and requested
  fields equal the full build's;
- MCP `sections` validation;
- builder reuse across calls;
- the forward slice's totals.

| Set | Result |
|---|---|
| `tests/test_option_a.py` | 24 / 24 |
| Regression set: phase 1/2, gateway, loopfix, history, families, menu, R3 loop, shared-tools edit, test-file rule, query routing, CLI/MCP surface, snapshot caches | 195 / 195 |
| Golden (`tests/golden`) | 82 / 82 (18 re-recorded, section 8 only) |
| Change-context neighbours: `test_b10_surfacing`, `test_grouped_dependents`, `test_breaks`, `test_blast_radius_upstream`, `test_testcontext`, `test_r2`, `test_impact` | all pass |
| Full suite, top-level files one at a time (303: `tests/test_*.py`, golden, `phase_k`) | 300 pass. `test_r3_equivalence.py` holds only a skipped test. `test_debug_logger.py` has 4 setup errors, the same on the pre-change tree (`6af71381`): it predates this work. `test_mcp_server.py` pinned the server's tool list at nine tools; it now lists the three session tools too (25/25) |
| Test subdirectories (`benchmarks`, `graph`, `integration`, `phase_a`–`phase_j`, `surface`) | 380 passed, 5 skipped, 1 xfailed |

## Limits

- **Sessions live in one process.** The handle is transport-independent. But a session's index is in the memory of
  the server process that opened it, so several server processes behind a load balancer need requests for one
  `session_id` routed to the same process. Sessions are not persisted across restarts.
- **Value-use edges are broad.** The reference graph's `value` kind covers passed, stored, returned *and compared*
  uses. A comparison (`if handler is f`) can add an "indirect" caller. These are kept apart from the static count and
  labelled as such, never mixed in.
- **Dispatch that no static cue shows stays invisible.** `getattr(obj, name)` with a fully computed `name`
  (pendulum's manager proxies, golden K3) and dispatch tables keyed by class (sqlglot's tests reaching `Generator.sql`)
  are not followed. The "likely unused" note says so.
- **Non-Python files** get "PRISM cannot tell", because the reference pass is Python-only (golden K8).
- **The `registered` cue** reads the wiring graph only when it is already built (arm S, or a caller that built it).
  Elsewhere, a decorated definition still gets the `decorated` cue.
- **Cost on hubs.** The uncapped count and the value-use walk add up to about 1 s on sqlglot's `Generator.sql`.
- **Pre-existing, not fixed here:** `prism_find_references` text mentions can point into the generated
  `.prism/flow_cache.json`, whose content varies between runs.
