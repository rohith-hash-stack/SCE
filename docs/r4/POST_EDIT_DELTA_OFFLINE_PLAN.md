# Post-edit graph-delta guidance: offline evaluation plan (2026-12-04)

**Status: plan only. Nothing here has been run.**
- Everything planned is read-only: no model call, no benchmark run, no change to harness V2 or any frozen artifact.
- **Priorities are unchanged:** duplicate-call re-sampling remains the first V3 candidate
  (`docs/r4/NEXT_CONTROLLED_STUDY_DESIGN_PROPOSAL.md`, section 7).
- This evaluates a **PRISM-arm** feature, never a shared-harness one.

**Labels:**

| Label | Meaning |
|---|---|
| **[F]** | verified fact |
| **[P]** | proposed protocol detail |
| **[Q]** | needs your decision before the pilot |

## 1. The hypothesis

After an agent's edit that changes structure (in any task family), PRISM compares its graph before and after the edit.
The harness then reports **one** fact, the top-ranked site the edit left broken or inconsistent. The agent decides
what to do.

**Questions:**
1. Does the top-1 fact point at real remaining work, in every family?
2. Does PRISM add signal beyond **(Tier 1)** single-file checkers and **(Tier 2)** a cross-file static checker?
3. Is per-edit graph comparison fast enough for an interactive loop?

**[F] Context:**
- **Consumption:** single specific items are acted on; generic text is not (refusals followed 0.08–0.15; `stall` 0.34;
  R3's single finding fixed at once).
- **Turns:** turn exhaustion dominates the failing runs (43% of turns refused repeats or failed edits in the 28
  seen-but-unedited runs).
- **Deletions:** 78% of the answer key's change blocks lie outside PRISM's starting worklist (CRUD feasibility check).
- **This plan measures signal, not agent benefit.** A positive result would justify a later, separately switchable
  PRISM-arm treatment, after re-sampling.

## 2. Inputs (all frozen, read-only)

- The 192 V1 turn logs (`reports/r4/breadth_shard*/*.jsonl`), which record each applied edit's full arguments.
- The recorded start and final states (`final_state/*.final.json`, start and final patches, tree hashes).
- `tasks.json` and the answer keys (`gold/*.patch`), excluding scoring test files and the audit's documented
  artifacts, as in `crud_eval.py`.
- `reports/r4/retrospective_audit/*.json` and `docs/r4/consumption_audit/*.json`.

## 3. Replay method [P]

**1. Edit replay.**
- For each pilot run, create a scratch worktree at the task's parent, apply the recorded start patch, then re-apply
  the run's **applied** edits in order. Failed edits are skipped; the log records each edit's outcome.
- The replay uses the harness's own edit functions (`SharedTools` `edit_file`/`edit_lines` and the `edit_fix`
  whitespace rule), called directly with the recorded arguments. No model is involved.
- **Fidelity check:** the replayed final tree must equal the recorded `final_tree` hash. A run that fails this is
  excluded and counted.

**2. Structural vs non-structural edits.** For each applied edit, compare the edited file's summary before and after
(Python `ast`). The summary is:
- the defined names (module, class and function level) and their qualified paths;
- each definition's signature (parameter names, kinds, defaults present);
- class bases;
- the import set (module and imported names, with aliases);
- `__all__`.

The edit is **structural** if any of these changed, **or** if Tier 1 reports a new undefined name. Otherwise (only
whitespace, comments, docstrings, or body logic with unchanged definitions and imports) it is **non-structural**: PRISM
re-indexing and the Tier 2 pass are skipped, and Tier 1 still runs (it is cheap).

**Validating the skip rule:** on a deterministic 10% sample of skipped edits (every 10th by run and turn order), run the
full PRISM re-index and Tier 2 anyway. Record whether the top-1 item would have changed.

**3. Per structural edit, compute:**
- **PRISM delta:**
  - full `build_pipeline` before and after, as V1 does (section 6);
  - **broken items** = references, calls or imports in the after-graph whose target resolved before and no longer
    resolves;
  - callers of a definition whose signature changed, where the call site no longer fits the new signature (AST check
    of positional/keyword arity);
  - R2 possible references to a removed or renamed name, marked uncertain.
- **Tier 1:** `pyflakes` (3.2.0, the version the harness already pins) and `ruff` (`F` rules), on the edited files and
  on every file the edit could affect (the files with a reference to a changed name).
- **Tier 2:** `pyright` in basic mode, run on the whole tree. Diagnostics are compared before vs after, and only **new**
  diagnostics are kept.

**4. Location of an item:** (file, enclosing qualified symbol), recomputed on the replayed tree. Line numbers are kept
for reporting only, since edits shift them.

## 4. Fixed top-1 ranking rule [P]

When an edit leaves several items, exactly one is reported. Candidates are sorted by these keys in order; the first key
that differs decides:

| # | Key | Order (first wins) | Why |
|---|---|---|---|
| 1 | **Certainty** | certain edge (resolved before the edit) → R2-possible | never lead with an unconfirmed reference |
| 2 | **Kind** | broken **import** of a removed, moved or renamed name → broken **reference or call** to a removed or renamed symbol → **signature mismatch** at a call site → **unused import** or dead reference | a broken import fails the whole module and every test importing it; unused imports break nothing |
| 3 | **Proximity** | direct dependent (depth 1) → transitive | direct sites are where the break manifests |
| 4 | **Novelty** | a location the agent has **not** read or edited in this run → one it has | **[F]** 79% of unfinished places had already been seen; repeating them is the ignored-text pattern |
| 5 | **Scope** | non-test source → test file | source breaks cascade into tests |
| 6 | **Deterministic tie-break** | file path ascending → line ascending | reproducibility |

**[F]** Novelty (key 4) uses only the run's own logged reads and edits up to that turn: deterministic, with no answer-key
information.

The rule is frozen before the pilot. It is **not tuned** on pilot results; any change is a new, versioned rule
evaluated on fresh runs.

## 5. Metrics (per family, per arm, per tier) [P]

| Metric | Definition |
|---|---|
| **Precision@1 (gold)** | share of structural edits whose top-1 item lies in a (file, symbol) where the answer key has a change block |
| **Headroom hit** | share of **unresolved** runs where, at some structural edit, the top-1 item pointed at an answer-key location that was **still unfinished at the run's end** and **not yet read or edited** by the agent at that turn |
| **False alarm** | top-1 in a location the answer key leaves unchanged **and** the final tree leaves unchanged |
| **Transient** | top-1 in a location the agent fixed later anyway (reported separately; not counted as signal) |
| **Unique over Tier 1** | share of PRISM's **correct** top-1 items (Precision@1 hits) with no Tier 1 diagnostic at the same (file, symbol) |
| **Unique over Tier 2** | the same against Tier 2's new diagnostics. **This is PRISM's creditable signal** |
| **Tier precision** | each tier's own top-1 (same ranking keys where applicable), for comparison |
| **Empty rate** | structural edits where PRISM reports no item (not an error; reported) |
| **Coverage** | share of answer-key change blocks ever hit by a top-1 item during the run, by family |

**Breakdowns:**
- **Family:** renames, signatures, moves, deletions.
- **Arm of the recorded run:** PRISM's delta is computed for BASELINE runs too, offline only; nothing is shown to any
  agent.
- **Run outcome:** resolved or unresolved.

## 6. Re-index latency logging [P]

**[F] What V1 already shows:**
- the index is a full rebuild by design (`WorkingIndex.refresh`; never patched);
- recorded PRISM-arm refreshes with changed files: n = 190 (189 rebuilds), **median 14.2 s, p95 17.8 s, maximum
  73.1 s**.

**Logged per structural edit in the pilot:**
- PRISM rebuild seconds;
- delta computation seconds;
- Tier 1 seconds;
- Tier 2 seconds (`pyright`);
- each reported as median and p95, per repository and overall;
- also the number of structural edits per run, and the skip rate.

**Live-feasibility reading [P]:**
- **Practical as is:** median ≤ 2 s and p95 ≤ 10 s per structural edit, PRISM plus diff.
- **Otherwise:** live use requires **incremental, file-level re-indexing first**. That is a separate engineering
  prerequisite, reported with the expected per-run overhead (structural edits per run × median).

## 7. Pilot design [P]

**[Q] Choose one** (recommended: B):

| | A: the 53 unresolved runs | **B: 24-run stratified subset** |
|---|---|---|
| **Families** | delete- and rename-heavy; few signature runs | **6 per family** |
| **Arms** | both | **3 BASELINE_LSP + 3 PRISM_GW_C per family** |
| **Outcomes** | unresolved only, so false alarms on correct work can't be judged | **per family and arm: 2 unresolved, 1 resolved where available**, so both headroom and false alarms are measurable |
| **Cost** | about 2× B | lower |

**Selecting B, deterministically:**
- within each (family, arm), take unresolved runs first, ordered by run id, up to 2;
- then resolved runs by run id, up to the 3 per cell;
- if a cell has fewer than 2 unresolved runs, fill with resolved runs and record the shortfall;
- the list is generated by a committed script **before** any replay.

**Go/no-go before scaling to 192 runs** (all must hold; thresholds frozen before the pilot):

| # | Criterion | Threshold |
|---|---|---|
| G1 | Replay fidelity | ≥ 95% of pilot runs reproduce the recorded final tree hash |
| G2 | Skip-rule validity | ≥ 95% of sampled skipped edits leave the top-1 item unchanged under a full re-index |
| G3 | Signal | PRISM Precision@1 ≥ 0.50 overall **and** ≥ 0.40 in at least 3 of 4 families |
| G4 | Unique value | Unique over **Tier 2** ≥ 20% of PRISM's correct top-1 items |
| G5 | Headroom | top-1 headroom hit in ≥ 2 of the pilot's unresolved runs |
| G6 | False alarms | false-alarm rate ≤ 0.30 |

- **If G1 or G2 fails:** fix the method (replay or skip rule) and re-pilot. That is not a verdict on the hypothesis.
- **If G3–G6 fail:** **no-go**. Report and stop; there is no 192-run replay.
- **Latency** is reported, not gating. It decides only whether a later treatment needs incremental indexing first.

## 8. Prerequisites and boundaries

- **Tools,** installed in a scratch environment only, never in the repository or harness:
  - `pyflakes` 3.2.0;
  - `ruff` and `pyright`, with exact versions pinned and recorded; `pyright` needs Node via its pip wrapper, which needs
    network access to fetch it.
  - **[Q]** Approve these installs.
- **Scratch only:** worktrees in the scratchpad, from the existing scratch clones of the 14 repositories; nothing
  written under `reports/` or the frozen study's folders.
- **Committed afterwards:** only the pilot script, its frozen rule and thresholds (before running), and the result
  report, under `docs/r4/`.
- **Fairness:** the PRISM delta is computed for both arms' recorded runs, offline only. If it ever becomes a treatment,
  it belongs to the PRISM arm; generic Tier 1 and Tier 2 checks, if adopted, would belong to the neutral harness for
  both arms.

## 9. Interpretation limits (stated in advance)

- **Signal, not benefit.** Agents that loop (most unresolved runs) may not act on a correct item. Agent benefit needs a
  separate, approved treatment arm, after re-sampling.
- **One answer key per task:** another correct solution could differ, especially on deletions, where most of the work
  is replacement logic a dependency fact cannot specify.
- **V1 graph:** without R7's nested-class fix; the pilot uses head's PRISM, so it reflects R7. **[Q]** Use head
  (recommended) or the frozen `394b44f3` graph?
- **Family differences are expected.** "Works in every family" means the mechanism applies everywhere, not that the
  benefit is equal.

## 10. Decisions needed before the pilot [Q]

1. Pilot B (24 stratified runs, recommended) or A (53 unresolved).
2. The go/no-go thresholds G1–G6 as stated, or adjusted, then frozen.
3. Tool installs (`ruff`, `pyright`) in a scratch environment, with versions pinned.
4. PRISM version for the delta: head (with R7, recommended) or frozen V1.
5. Confirmation that the ranking rule (section 4) is frozen as written.
