# Phase 1 — build and offline verification (arm PRISM_GW_R)

Phase 1 implements W1–W4 from `docs/architecture/PRISM_WIRING_INVENTORY.md` and Proposals 1–2 from
`docs/architecture/TASK_GENERAL_PRISM_AUDIT.md`. It was verified entirely offline: no Kaggle or GPU jobs were run.

- **One new arm:** every change sits behind switches that only the new arm **PRISM_GW_R** turns on.
  - PRISM_GW_R is PRISM_GW_Q (PRISM_GW_N plus the D3 timeout warning) with Phase 1 added.
  - BASELINE_LSP, PRISM_GW_N, PRISM_GW_P and PRISM_GW_Q are unchanged. Re-replaying PRISM_GW_N trajectories as N gives rows
    identical to the earlier N replay.
- **Frozen records untouched:** the frozen R4 records (`e2c1afbe`, `731eb225`, `b9c82637`, `154fbd11`) are not modified.

Commits: `951ca868`, `01d05581`, `a7b7d0a8`, `22ea2bfc`, `0306575c`, and this report.

## Results at a glance

| Check | Result |
|---|---|
| W3 parity: incremental vs full rebuild after each edit (111 PRISM replays) | **1233 / 1233 identical** |
| Re-index per edit, median (p95) | **2.9 s (11.6 s)** incremental vs 9.8 s full: **×3.4**; median 3.2 % of files re-resolved |
| W1: `prism_change_context` rejected as "invalid symbol name" | **0 / 157** under R (63 / 157 in the logged runs) |
| Prompt tokens per turn, R vs N (90 N runs, same scripted actions) | 6,269 → 5,775: **−494 / turn** (estimate was −1.0K to −1.4K; see below) |
| Persisted static/syntax errors in the 222 trajectories (audit list) | 23 entries. **21 / 21 real ones flagged in the same turn, flagged earlier, or refused**; the other 2 are audit artifacts |
| Guardrail notes still open at the end of a *resolved* run | PRISM 0; BASELINE 2 runs, both true positives |
| Unit tests | `tests/test_phase1.py` 15; with the related gateway/loop/menu suites, 126 pass |

## What was built

### W1 — `prism_change_context` accepts what the other tools accept

`ToolLayer.route_symbols` (`harness/experiments/r3/tools.py`, `_route_symbol`) resolves the symbol argument the same way as
`prism_find_references` and `prism_read_code`. All of these forms reach the same symbol:

- `path:line`
- `module:name`
- `path:name`
- a dotted qualified name

Before W1, 63 of the 157 change-context calls in the logged runs were rejected with "invalid symbol name". Under R none are.

### W2 — lazy post-rebuild setup

Two pieces of setup used to run after every rebuild. Both now run lazily, on first read for the current index.

- **Stage 3 tagging** (`WorkingIndex(lazy_tags=True)`): `build_pipeline(..., tag=False)`, and the tag matrix is computed on
  first read.
- **The MCP repository context** (`ToolLayer(lazy_install=True)`, `_lazy_repo_context`): the behavioural contracts,
  flow/hierarchy profile, metamodel, tag matrix and distance engine are built only when an attribute is first read.

No tool the menu arms use reads them during a run, so in the replays this setup never runs after an edit.

### W3 — incremental per-file re-index

`prism/graph/incremental.py` `build_incremental(prev, files, changed)` takes these steps:

1. Re-parse all files, using the existing content-hash cache.
2. Work out the *dirty* set:
   - the changed files;
   - files within one import/reference hop of them;
   - files whose tokens name a definition the edit added, removed or changed (`changed_names` / `name_dependents`);
   - module/symbol owners that share a qualified name (`_shared_owners` / `_close_shared`).
3. Re-run pass 2b (call resolution) and pass 2d (references) only for the dirty files. Every other file's resolution and
   reference edges are copied from the previous index (`copy_resolution`, `copy_references`).
4. Pass 2a (imports, exports, class relations) and 2c (virtual dispatch) are global and cheap, so they run in full.

`diff_indexes` compares two indexes on symbols, nodes (tags excluded), edges and reference edges.
`WorkingIndex(verify_parity=True)` (set with `PRISM_VERIFY_PARITY=1`) runs a full build next to each incremental one and
records the diff.

The replays found two parity bugs, both now fixed and covered by regression tests:

1. **A module whose name equals a symbol's qualified name.** In pendulum, `def datetime` in `__init__.py` shares its
   qualified name with the module `datetime.py`.
   - Symptom: in bd-move-04, 2 of 79 builds differed in module-level reference edges.
   - Fix: both owners are dirty together. Test: `test_w3_module_name_shared_with_a_symbol`.
2. **Calls that resolve by name.** Some calls resolve through the repo-wide fallbacks: unique name, scored polysemy, or
   `<ambiguous:…>` candidate lists.
   - Symptom: after a class rename (aiohttp `RouteTableDef`) or a barrel re-export change, these calls kept stale
     candidates. In the full 111-run replay, 183 builds differed. All 183 trace back to 10 first divergences in four
     p3-hidden tasks; the rest are later builds of the same runs inheriting the divergence.
   - Fix: files whose tokens mention a changed definition name are re-resolved.
     Test: `test_w3_name_resolved_calls_follow_a_renamed_definition`.

After both fixes, the full re-run of all 111 PRISM replays is **1233 / 1233 identical**.

Timing comes from the same parity run, with 4 replays sharing the CPU. Each edit is re-indexed twice:

- incremental: median 2.93 s, p95 11.6 s;
- full: median 9.76 s.

The speedup is ×3.4 at the median, and the median edit re-resolves 3.2 % of files. The name-dependency rule is a
deliberate superset: it re-resolves any file that *mentions* a changed name. This is the main reason the p95 stays high on
large repositories with common method names (`get`, `run`).

### W4 + Proposal 1 — the post-edit static guardrail

`prism/gateway/static_guard.py` `StaticGuard` runs after every **applied** edit and adds a short note to that turn's tool
output. The note is not blocking. It is called from `Gateway.after()` → `ToolLayer.static_check`, using the index from just
before the edit and the index just after it. It looks at the edited file plus its direct importers (`importers()`), and
reports only problems the edit introduced:

| Check | How |
|---|---|
| syntax | tree-sitter parse of the new text (an edit the existing parse gate refuses is not applied, so it is not checked) |
| undefined names | pyflakes on the new text minus the old text (Python; pyflakes is optional, and if absent the check is skipped) |
| broken imports | each `from X import n` in scope must resolve through the symbol table, the repository's modules, `impact/breaks.py`'s `resolve_export` (PRISM's re-export resolver) or the target package's own import map (`from pkg import mod` where `pkg/__init__` binds `mod`) |
| call-site arity | `impact/breaks.py` `signature` / `bind` on each CALLS edge into or out of a changed function. A problem is reported only if the edit wrote that call, or it changed the signature of a callee the call already resolved to |

**Recovery targets.** For an undefined name the note lists up to 3 matching definitions from PRISM's symbol index, written
as `` `from mod import name` (file:line) ``. Exact names come first, then close spellings.

**Problem tracking.** Problems stay open until an edit fixes them, and later notes report "N earlier problem(s) fixed; M
open". A note shows at most 6 new problems.

Three false-alarm causes showed up in the BASELINE and PRISM replays. All are fixed, each with a test:

1. **Arity drift after an unrelated change** (fastmcp `provider.list_tools()`). Name-based resolution moved an untouched
   call to another `list_tools`.
2. **The same drift inside an edited function** (p3-hidden-05). After a test renamed `Transform`, an untouched call in that
   same test resolved elsewhere. Test: `test_guard_arity_ignores_a_call_that_only_resolves_elsewhere_in_an_edited_function`.
3. **`from sqlglot import exp`.** The module alias is bound in the package's `__init__`. Test:
   `test_guard_no_false_alarm_for_a_module_the_package_binds`.

### Proposal 2 — delta-only worklist state and reference pointers

**Delta status** (`Gateway.delta_status`). After each call the live worklist status shows only what changed: places
newly added, resolved, or broken, plus how many remain.

- The full list is re-sent every `STATUS_FULL_EVERY = 8` calls, and whenever new places appear.
- Over the replays, the status block averages **168 tokens / turn less** than under N.

**Reference pointers** (`Gateway.compact_references`, `compact_reference_outputs`). Once the worklist tracks a reference
list, earlier copies of that list in the history become a one-line pointer to the worklist. Notes that a later output
supersedes are dropped (`_drop_superseded_notes`).

## The replay

**Setup.**

- **Runs:** the 222 saved R4 trajectories.
  - 111 PRISM: 90 confirmation PRISM_GW_N and 21 delete-ablation PRISM_GW_P.
  - 111 BASELINE_LSP: 90 confirmation and 21 ablation.
- **How:** each was replayed under PRISM_GW_R with `docs/r4/output_audit/replay_menu.py`, harness v3, turn cap 60.
- **Scripted model:** every logged action is re-issued, and the tools, gateway and index run for real.
- **Token count:** prompt tokens are counted with the same tokenizer as the earlier output audits.

The numbers come from three passes:

| Pass | Code | Contents |
|---|---|---|
| parity run | `22ea2bfc` | 111 PRISM runs with `PRISM_VERIFY_PARITY=1`: parity and timing |
| final | `0306575c` | 111 PRISM + 111 BASELINE without the parity rebuild: notes, tokens and catches |

Their summaries are in `docs/r4/phase1/replay_summary.json`. The `0306575c` fix only changes guardrail notes, not the
index, so the parity and timing numbers still hold.

### Tokens: −494 / turn, not −1.0K to −1.4K

R is compared with N's replay of the same 90 runs (3,511 turns R vs N, same actions): **6,269 → 5,775 prompt tokens per
turn (−494, −7.9 %).**

| Family | Runs | Saving / turn |
|---|---|---|
| bd-delete | 21 | −12 |
| bd-move | 24 | −569 |
| bd-signature | 21 | −642 |
| p3-hidden | 24 | −703 |

The audit expected −1.0K to −1.4K per turn. The saving is smaller for three reasons:

1. **Delta status saves only ~170 / turn.** The full worklist has to come back every 8 calls and whenever new places
   appear, and in these tasks new places appear often.
2. **Pointers only pay off where a tracked reference list is read more than once.** There they save 500–1,300 tokens per
   turn. In delete tasks the list is usually read once.
3. **W1 adds tokens.** The 63 change-context calls that used to be rejected now return their ~600-token context. That is
   information the model asked for, not overhead, but it offsets the savings. It is also why bd-delete is roughly flat.

### W1

All 157 `prism_change_context` calls in the PRISM replays resolve under R. None return "invalid symbol name", against 63
in the logged runs.

### Guardrail catches on the persisted errors

The quality audit (`docs/r4/confirm/QUALITY_AND_DELETE_AUDIT.md`) lists the trajectories whose final repository still
had a static or syntax error. Some trajectories have several, so there are 23 entries across the 222 runs:

- **11 in PRISM runs:** 10 are flagged in the same turn they were introduced.
- **12 in BASELINE runs:**
  - 9 flagged in the same turn.
  - 1 flagged at its first occurrence, earlier in the replay: bd-delete-05 ablation/904, `_coerce_version`. The guard
    flags it at turn 17, and under R the gateway refuses the turn-38 edit that re-introduces it.
  - 1 refused before it was applied (bd-delete-05 confirm/905). The edit would leave a parse error, so the existing parse
    gate refuses it.

**Two misses, both audit artifacts** (p3-hidden-09 PRISM_GW_N/906 and bd-signature-04 BASELINE/906). The audit's
re-application script pastes the `new` text without re-indenting it when the harness reports "matched except for its
leading whitespace", and that produces a "syntax" error. The harness itself re-indents, so these errors never existed in
the runs. Both runs are resolved, and their reviews show `new_syntax_errors []`.

So every real persisted error is either flagged on the edit that caused it or refused before it applies.

### Note volume and precision

| | PRISM (111) | BASELINE (111) |
|---|---|---|
| Applied edits / notes | 1,233 / 504 | 1,218 / 504 |
| Notes reporting new problems | 234 | 227 |
| Notes that only report fixes | 270 | 277 |
| Problems reported: import / undefined / arity | 158 / 161 / 114 | 179 / 150 / 118 |
| Resolved runs with problems still open at the end | 0 | 2 |

Most new-problem notes are transient: the model is part-way through a multi-file change, and a later note in the same run
reports the problem fixed.

The two BASELINE runs left open are cattrs bd-signature-04/904 and /905. These are **true positives**: the model changed
`fields`'s signature and never updated the calls `fields(cl)` and `fields(int)` in `tests/test_gen_dict.py`. That test
module imports `cattrs._compat.fields`. The runs still score as resolved because the hidden tests do not exercise those
calls.

## Task-general offline benchmark (scaffold for Phase 2)

`harness/experiments/task_general/` mines a deterministic benchmark from the git history of the indexed repositories; see
`docs/r4/phase1/BENCHMARK.md`.

- **108 instances from 15 repositories** in `reports/task_general/instances.jsonl`:
  - 45 bug-fix commits;
  - 37 model/schema field edits;
  - 26 new route/handler/plugin additions.
- Two mining runs produce byte-identical output.
- A BM25 localisation baseline is in `reports/task_general/baseline_bm25.json`. Mean file recall at k = 1 / 3 / 5 / 10:

| Track | @1 | @3 | @5 | @10 |
|---|---|---|---|---|
| bug-fix | 0.46 | 0.74 | 0.80 | 0.87 |
| field | 0.12 | 0.26 | 0.34 | 0.52 |
| feature | 0.20 | 0.34 | 0.39 | 0.41 |

## Tests

`tests/test_phase1.py` has 15 tests:

- **W3 parity:**
  - six edit kinds: body, signature, caller, deleted definition, unrelated file, class hierarchy;
  - the module/symbol name collision;
  - name-resolved calls after a rename;
  - an unrelated edit dirties only its own file.
- **W2:** tags and the MCP context stay unbuilt until first read.
- **W1:** routing of `path:line`, `module:name`, `path:name` and dotted names.
- **Guardrail:**
  - undefined name with suggestions, then its fix;
  - broken import, with no false alarm through a re-export;
  - a module the package binds;
  - arity after a signature change;
  - arity drift inside an edited function;
  - syntax error;
  - notes only on applied edits.
- **Proposal 2:** delta status, and the reference pointer.

Run together with `test_prism_gateway`, `test_prism_loopfix`, `test_prism_history` (now covering PRISM_GW_R),
`test_gateway_families`, `test_prism_menu`, `test_r3_loop`, `test_r3_shared_tools_edit` and `test_tools_test_file_rule`:
**126 pass**.

## Limits

- **Offline only.** This replay shows the tools behave correctly and stay fast and cheap on real trajectories. It cannot
  show whether a model *acts* on the notes, and with scripted actions the resolve rate cannot change. That needs a live
  study.
- **Undefined names are checked in Python only.** The check depends on pyflakes; without it, it is skipped. JS/TS files
  get only the syntax, import and arity checks.
- **Suggestions match on names, not meaning.** A close spelling can be the wrong symbol, for example `get_ref` for `ref`.
- **Arity and import checks inherit PRISM's call resolution.** The drift cases above are filtered out, but a call that
  resolves wrongly *and* is rewritten by the edit can still be misreported.
- **W3's name-dependency rule is a superset.** It keeps parity, but on repositories full of common method names it widens
  the dirty set. This is the p95 of 11–13 s.
- **Timing is from a shared 4-process replay machine.** Use the ratio, not the absolute seconds.
