# Hop-by-hop push vs pull: a read-only assessment (2026-12-07)

**Read-only:**
- no code change, no model run;
- PRISM tool outputs were reproduced offline on the tasks' start trees (`ToolLayer` on a local clone, no model);
- the breadth verdict stays **INCONCLUSIVE**.

**Inputs:**
- the V2 breadth PRISM_GW_C runs (`reports/r4/v2_breadth_shard*`, 96 runs);
- the answer keys (`harness/experiments/r4/breadth/gold/`);
- `r4/inject.py` and `PHASE2_RESULTS.md` (INJECTED);
- `GATEWAY.md`, `CRUD_OFFLINE_FEASIBILITY.md`, `POST_EDIT_DELTA_PILOT_REPORT.md`;
- `r4/binding_check.py`.

**Labels:** **[F]** verified in logs, code or a reproduction; **[I]** interpretation.

## Verdict

**[I] Do not build the full hop-by-hop push arm on the current task set.**

1. **Its specific part, waves beyond hop 1, has nothing to act on here.** Every task in the set propagates in one hop
   (§3.5). The parts that are not new (pushing the place list, then the tests) already exist: the gateway's worklist
   and `done` block.
2. **Of the 8 "wrong edit" runs:**
   - **3 are a task defect.** `bd-delete-07` cannot be passed; it fails in 18 of 18 runs in every study, both arms
     (§1).
   - **3 lacked context**, all `bd-move-02`. The missing piece is a *name binding*, which PRISM's digest does not
     carry. A neutral check that already exists (`binding_check`) would flag it, but only fires at `done`.
   - **2 saw the exact right code and still mis-copied it.** Push cannot add information there; it can only change
     proximity and focus.
3. **Up-front pushed context has been tried (INJECTED) and did not help:** −0.020 against BASELINE, −0.050 against
   PRISM, at the highest token cost (§2).
4. **The 9 "stopped before finishing PRISM's list" runs already had the list pushed.** The gateway's worklist names the
   pending places after every edit. Those runs were lost to loops: 7 of 9 had 28–47 refused turns. V3-S1 (accepted as
   a loop limiter) targets exactly that.

**What is worth a prototype, narrowly:** a **post-edit contract push**, at most one hop deep (§4). Check it first with
an offline replay of the logged runs, at zero model cost.

## 1. The 8 "wrong edit" runs (V2 breadth, PRISM_GW_C)

Each of these runs edited every place PRISM listed (gateway: "0 of N left") and was still unresolved.

| Run(s) | What was wrong in the final code | Did the agent see the right information before the wrong edit? | Category |
|---|---|---|---|
| `bd-delete-07` 401, 402, 403 | Nothing a removal can fix. The hidden test `test_starrocks::test_partition` expects `PARTITION BY col1` without parentheses. That output comes from an unrelated StarRocks change in the answer-key commit (`partitionedbyproperty_sql`). **18 of 18** bd-delete-07 runs in V1, V2 and Stage B fail this test, in both arms | – | **task defect** (flagged, `TASK_FLAGS.md`) |
| `bd-move-02` 401, 402, 403 | The new module was written from memory with `from typing_extensions import NamedTuple` (the original binds `typing.NamedTuple`) and `from .gen import is_subclass` (the original binds `._compat.is_subclass`). The import error was fixed later, but the NamedTuple one stayed, so 6 tests fail | **No.** At turn 1 `prism_read_code` showed the function body (lines 76–84) only, not the module's imports. Reproduced offline: `prism_digest` and `prism_change_context` resolve `is_subclass → src.cattrs._compat.is_subclass` (the digest lists calls), but **say nothing about `NamedTuple`**, which is used as a value | **lacked context.** The missing contract is the moved code's free-name bindings |
| `bd-delete-05` 403 | Inlining the removed `_coerce_version` dropped its first branch (`if not isinstance(version, Version)`), so `Version(Version)` is called and 334 tests fail | **Yes.** `prism_change_context` (turn 1, anchor code plus digest) and `prism_read` lines 79–86 (turns 9 and 19) both showed the full body. 33 turns were spent reading before the first edit; the tests failed at turn 56 with 4 turns left | **saw it, mis-copied it** (also out of turns) |
| `bd-delete-08` 401 | `[sys.executable] + sys.argv[1:]` written in place of `[sys.executable, *sys.orig_argv[1:]]`, so 3 reloader tests fail. Then 41 refused re-reads of `test_serving.py:1–25` | **Yes.** Turn 2 read lines 169–180, which contain `return [sys.executable, *sys.orig_argv[1:]]` verbatim; the wrong edit was at turn 9 | **saw it, mis-copied it** |

**[F] Counts:**
- 3 task defect;
- **3 lacked context** (one task, all 3 seeds);
- **2 saw and mis-copied.**

The 2 mis-copies were both *inlining a removed function's logic* at its call site.

**[I] What push could gain here:**
- **The 3 `bd-move-02` runs:** yes, but only if the push carries **bindings of every free name** of the moved code,
  not PRISM's digest. The neutral `binding_check` (R3, every arm, `r4/binding_check.py`) already reports this exact
  case: it lists `typing.NamedTuple → typing_extensions.NamedTuple` as "uncertain". It ran only at `done`, which these
  runs reached at turns 59–60.
  - Their test failure (`assert NT(a=1, c=1) == ...`) was shown at turns 22–34, and 25+ turns followed without the
    cause being found.
  - **Running the binding check right after the edit, as a pushed item, would have pointed at the line.**
- **The 2 mis-copies:** at most a proximity effect. The right text was 7 and 8–47 turns back in the history. Placing
  the removed body next to the call site might help; there is no evidence either way.
  - A *mechanical* inline (the harness writes the replacement) would fix both, but that is the harness solving the
    task, not a context push.

## 2. The existing INJECTED arm

**How it works [F]** (`harness/experiments/r4/inject.py`; `runner.py:316`):
- Before turn 1, the harness calls `prism_change_context` on the target the prompt names, and prepends the output
  (≤ 4,000 tokens) to the task message under "Context from the code index (PRISM) ...".
  - Feature tasks use `prism_ask` instead.
  - If PRISM cannot resolve the symbol, `prism_ask` is the fallback.
- Otherwise the arm is PRISM's: the same tools and the same prompt. The agent still pulls everything else.

**How it did [F]** (`PHASE2_RESULTS.md`; 20 tasks × 10 seeds × 4 arms, 800 runs):

| | Mean score | vs BASELINE | vs PRISM | Tokens per run |
|---|---|---|---|---|
| BASELINE | 0.695 | – | – | 78K |
| PRISM | 0.725 | +0.030 | – | 121K |
| **INJECTED** | **0.675** | **−0.020** (CI −0.135 to +0.120) | **−0.050** (CI −0.135 to +0.030) | **165K**; hit the 300K budget in 11 of 200 runs (Phase 1: 30 of 200) |

**How it differs from hop-by-hop push:**

| | INJECTED | Hop-by-hop push (proposed) |
|---|---|---|
| When | once, before turn 1 | after each edit, per hop |
| What it is about | the task's target, as it stood at the start | the agent's actual edit (its diff) and the places that edit affects |
| Unit | one block of up to 4,000 tokens, including codebase overview and style sections | one place (or one file) at a time, with its own context |
| Afterwards | stays in the history; nothing tracks it | a work item that clears, then the next |
| Skip | – | explicit `no_change_needed` |

**[I] What INJECTED's failure says about push:**
- Volume without focus costs tokens and does not help. The 4,000-token block is mostly codebase overview, groups and
  siblings (reproduced offline for `is_namedtuple`: §1 to §6 of the change context; the anchor and digest are about a
  quarter of it).
- A push design must stay **small, specific and pruned once used**. The project's own evidence agrees:
  - **single, specific items** are followed well: R3's one finding, the worklist 0.99–1.00 within 3 turns;
  - **generic or long text** is followed poorly: `stall` 0.34; refusals 0.08–0.15 (`CRUD_OFFLINE_FEASIBILITY.md` §3).

## 3. Feasibility and edge cases on the current PRISM graph and harness

### 3.1 Unaffected 1st-hop nodes (`no_change_needed`)

**Needed.** [F] PRISM's 1st-hop lists contain places that must not change, or must change in a way the agent cannot
infer:
- **signature tasks:** 7 of 83 listed nodes are false positives (6 on `bd-signature-07`);
- **deletions:** the verb is ambiguous. In 7 use sites the answer key deletes the line outright where an "update" was
  predicted, for example `bd-delete-08`'s test, which must be removed, not rewritten. Seed 401 rewrote it instead;
- **renames and deletes of methods:** the gateway's look-alike rule exists because name-matched places can be other
  objects.

**[I] Design implication:**
- A skip must be allowed but **checked**: accept `no_change_needed` silently only where the gateway's own static
  predicate says the place is no longer pending, or the place is a PRISM "possible" reference. Otherwise require the
  existing `"confirm": true`.
- The risk to measure is a small model over-skipping.

### 3.2 Contract visibility (attach the exact Turn-1 diff)

**Necessary but not sufficient.** [F] In both mis-copy runs the exact contract text was already in the agent's
context, so a diff alone would have repeated it.

**[I] What could add something:**
- **Placement:** the removed or changed lines directly beside each pushed call site, as the item to act on, not in
  the history.
- **Bindings, for moves:** the free-name binding table (§1), which PRISM's digest lacks. It resolves calls only, not
  names used as values (`NamedTuple`), decorators or base classes.
- **Size:** the diff can be large. bd-delete-05's removed function was 7 lines, but its answer key's replacement
  logic spans 18 hunks, so the push should carry the removed definition, not the whole diff.

### 3.3 Bad Turn-1 edits (backtracking)

**This is not hypothetical: it is the `bd-move-02` failure** [F].
- The Turn-1 edit (creating the module) was wrong.
- Every downstream import update was correct; the gateway reached "0 of 8".
- The tests then failed on behaviour inside the Turn-1 code, and the agent never traced it back.

**[I]:**
- A push loop that runs waves first and tests last would make this worse: test feedback arrives later, with fewer
  turns left.
- **Run cheap static checks on the Turn-1 edit before any wave:** the binding check, and a parse/import check. Tier 1
  checks cost 0.1–0.3 s; the binding check is `ast` only.
- If tests fail after the waves, the backtrack item should name the Turn-1 edit's file and the binding finding, not
  only the failing test.

### 3.4 Static-graph blind spots

**A final pull and verification phase is required** [F]:
- **Signatures:** PRISM's lists recall **76%** of the answer key's change blocks. The misses are untyped receivers and
  test call sites; `bd-signature-07` has 2 real `collector.error` places PRISM never listed.
- **Deletions: 78% of the answer key's work is not at PRISM's nodes** (130 of 166 change blocks), mostly replacement
  logic.
- **Post-edit delta:** PRISM's delta fires only when an edit removes or renames a definition, or changes a
  signature. It was empty on 117 of 144 structural edits. Pyright flagged the consequences on 58 of those, 57 at
  answer-key places (`POST_EDIT_DELTA_PILOT_REPORT.md`).

**[I]** Keep the tests, the `done` gate and the pull tools as the last phase. Under the layer rules, any pyright-style
check would be a shared-harness (both arms) candidate, not a PRISM feature.

### 3.5 Hop depth on this task set

[F] Start worklists in the V2 PRISM runs, per family, median places (files):
- delete 4.5 (2);
- move 6.5 (6.5);
- signature 10 (4);
- hidden renames 21.5 (6), with a maximum of 25 places.

CRUD's check found renames and moves complete at rank 1, and deletion misses are replacement logic, not dependents.

**[I]**
- No task here needs a 2nd hop. A hop loop would run one wave and stop.
- Evaluating hops ≥ 2 needs new tasks whose 1st-hop edits change a second contract, for example inlining that changes
  a caller's signature, or a re-export chain.

### 3.6 Constraints the design must meet

| Constraint | Evidence [F] | Implication [I] |
|---|---|---|
| **Task-agnostic detection** | the gateway recognises the family from the prompt text ("Rename ...", "Remove ...", "Make the parameter ..."); PRISM's delta covers definition removal, rename and signature change only | a truly task-agnostic loop needs a diff classifier; feature tasks have no target node |
| **Latency** | PRISM full rebuild per structural edit: median 24.9 s, p95 41.1 s (4-CPU pilot); V1's live refreshes: median 14.2 s | a per-hop push needs incremental, file-level updates first |
| **Turn budget** | one item per turn: a 25-place rename needs ≥ 25 edit turns of 60 (Phase 2: "renames fail by running out of turns, not by missing places") | push per file, not per place |
| **Tokens** | INJECTED: 165K a run, 11 of 200 runs at the budget | prune each pushed item from the history once it clears (V3's pruning mechanism already does this for refusals) |
| **Layer boundary** | PRISM-derived lists are PRISM-bundle features (`CRUD_OFFLINE_FEASIBILITY.md` §4) | a push arm is a PRISM-arm variant. The binding check is neutral (every arm); moving it earlier applies to both arms |

## 4. If anything is prototyped: a narrow "post-edit contract push"

**[I]** A PRISM-arm variant of the gateway, one hop deep, with no waves. After a **structural** edit (one that removes,
moves or changes the signature of a definition), the next turn's tool output carries **one** item:
1. **the affected place** next in the gateway's worklist (file and line), with only that place's lines;
2. **the contract:**
   - for a removal, the removed definition's body;
   - for a signature change, the old and new signature;
   - for a move, the binding table of the moved code (`binding_check`'s before/after);
3. **an explicit choice:** edit it, or `no_change_needed`, checked as in §3.1;
4. **binding and parse findings on the edit itself, immediately** (§3.3).

After that come the existing worklist and `done` gate, and the tests.

**Zero-cost check before any model run:** replay the 96 V2 PRISM runs and the 96 BASELINE runs offline.
- For each structural edit, compute what the push would have shown.
- Count the runs where the item contained the fix the agent then got wrong or never made. Today's count: 3 move runs
  certain, 2 mis-copies possible.
- Count how many places the push would have presented with a contract that was wrong: false positives and verb
  errors.
- **Go to a model pilot only if** the addressable runs exceed what V3-S1's loop limiter already recovers, and false
  positives stay below the CRUD study's 8%.

**Fix the task set first:**
- `bd-signature-07` and `bd-delete-07` are defects (6 of the 20 V2 PRISM failures);
- with V3-S1 in place, re-baseline before measuring any push variant.
