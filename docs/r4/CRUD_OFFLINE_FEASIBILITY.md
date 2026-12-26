# Ranked CRUD guidance: offline feasibility check (2026-12-03)

**Read-only:**
- no model call, no run, no benchmark;
- no V2 or frozen artifact changed;
- the breadth verdict stays **INCONCLUSIVE**.

**Inputs:**
- `harness/experiments/r4/breadth/tasks.json` and `gold/*.patch` (the 32 answer keys);
- PRISM's recorded starting worklist per task (`gateway.start_places` in the frozen PRISM_GW_C score files; V1 graph);
- `reports/r4/retrospective_audit/failure_attribution.json`;
- the consumption audit (`docs/r4/OFFLINE_CONSUMPTION_AUDIT.md`, `docs/r4/consumption_audit/audit.json`).

**Script and data:** `docs/r4/consumption_audit/crud_eval.py`, `crud.json`. **[F]** marks verified counts; **[I]**
marks interpretation.

## Verdict

**[I] Do not give ranked CRUD suggestions a V3 ablation slot. Drop the idea in this form.**
1. **Where the labels are accurate, they add nothing.** Renames and moves are labelled perfectly, but the verb follows
   from the task statement. On the unresolved runs, the places were already listed by the gateway, or already edited or
   read.
2. **Where they would add something, they are unreliable.** On deletions, PRISM's nodes cover **22%** of the answer
   key's change blocks, and the Update/Delete verb is ambiguous (precision 0.39–0.88 depending on the rule).
3. **The failure they would address is turn exhaustion,** which a hint does not fix (consumption audit).
4. **A CRUD hint from PRISM's graph is PRISM intelligence.** It cannot be a shared-harness (V3) feature without
   breaking BASELINE_LSP's independence. It could only be part of the PRISM bundle.

## 1. Oracle CRUD label accuracy

**Method:**
- **Nodes:** PRISM's rank-1 nodes, the gateway's recorded start worklist (`file:line`; a new module appears as
  `file:0`).
- **Ground truth:** the answer key's **change blocks** (contiguous edits):
  - **Delete:** removal only;
  - **Update:** removal plus replacement;
  - **Create:** pure addition, or a new file;
  - **Read:** a listed line the answer key does not change.
- **Excluded from the ground truth:**
  - the scorer's own test files every answer key creates (`tests/**/test_phase2_*`, `test_phase3_*`);
  - the audit's documented artifacts (`noxfile.py` on bd-signature-07, `_ranges.py` on bd-delete-05).
- **Rules** (task family plus node role only):
  - **renames and signatures:** every node Update;
  - **moves:** the definition Delete, the `:0` module Create, everything else Update;
  - **deletions:** the definition Delete, and uses either Update (**D-upd**) or Delete (**D-del**).

**[F] Results:**

| Family | PRISM nodes / answer-key blocks | Listed but no change (false positives) | Precision by label | Recall by label |
|---|---|---|---|---|
| Renames | 169 / 169 | 0 | Update 1.00 | Update 1.00 |
| Moves | 48 / 49 | 0 | Create 1.00 · Delete 1.00 · Update 1.00 | Create 0.89 · Delete 1.00 · Update 1.00 |
| Signatures | 83 nodes; 76 of 100 blocks | **7** (6 on bd-signature-07, 1 on bd-signature-01) | Update **0.92** | Update **0.76** (missed: bd-signature-03 11, -07 8, -02 4, -01 1) |
| Deletions, D-upd | 36 nodes; 36 of 166 blocks | 0 | Update **0.75** · Delete 0.88 | Update **0.19** · Delete 0.21 · Create **0.00** (25 blocks) |
| Deletions, D-del | same | 0 | Delete **0.39** | Delete 0.42 · Update 0.00 · Create 0.00 |

**[F] The wrong-verb cases (D-upd):**
- **7 use sites the answer key deletes outright, predicted Update:**
  - bd-delete-01 `_generate_schema.py` (×2);
  - bd-delete-04 `schema.py:38`;
  - bd-delete-07 `mysql.py:761`;
  - bd-delete-08 `test_serving.py` (×2);
  - bd-delete-10 `test_utils.py:135`.
- **1 definition-adjacent line the key updates, predicted Delete:** bd-delete-06 `wsgi.py:209`.
- The move miss is one Create block inside `cols.py` (a new import line) on bd-move-02.

**[I] Reading:**
- **Renames and moves:** the labels are trivially correct, because the verb is fixed by the task (rename = Update
  everywhere; move = Create the module, Delete the definition, Update importers). They carry no information beyond the
  prompt.
- **Signatures:** a label would steer about 8% of listed nodes (7 of 83) toward an unnecessary edit, and miss about 24%
  of the real changes (untyped receivers, test call sites).
- **Deletions:** the only family where the verb is a real decision.
  - Static rules get it wrong 22–61% of the time on listed sites.
  - **78% of the answer key's work is not at PRISM's nodes at all:** 130 of 166 blocks, mostly replacement logic (108
    Update, 25 Create).
  - Too low to trust: a confident "Delete" or "Update" here could steer agents into wrong edits.

## 2. Headroom on the unresolved V1 runs

**[F] The 53 unresolved runs by primary cause:** 28 `discovered_not_completed`, 19 `incorrect_repair`, 5
`incomplete_discovery`, 1 artifact.

| Group | What a CRUD hint could add | **[F]** Evidence |
|---|---|---|
| **28 seen but unedited** | the unfinished place and its verb | Every run had an unfinished file in PRISM's worklist. In **19 of 28**, every such file was already **edited or read** at those lines. In the other **9**: **7 are BASELINE_LSP** (a PRISM-derived hint is not allowed there), and **2 are PRISM_GW_C** whose unfinished files were **already on the gateway's pending list** (`bd-signature-05` seed 402: `typealiases.py`; `p3-hidden-12` seed 403: `client_proto.py`, `test_client_functional.py`), so a hint would add only the verb "Update". All 28 hit the turn cap, with 43% of their turns refused repeats or failed edits; 28 of 28 had more wasted turns than unfinished places |
| **19 wrong behaviour** | nothing at node level: their places were all changed | The failure is the content of the change. On deletions, the needed replacement blocks are mostly **not** in PRISM's nodes (recall 22%) |
| **5 incomplete discovery** | nothing: PRISM did not know the places | by definition |

**[I] Real headroom for ranked CRUD guidance: about 0 runs that are fairly addressable.**
- The only new information would go to baseline runs, where it is not allowed.
- In the PRISM arm, the gateway already provided the place, without a verb that would have changed anything.

## 3. Delivery and risk

| Option | What exists already | Consumption evidence | Risk **[I]** |
|---|---|---|---|
| **A: per-turn ranked CRUD list** | the gateway's **worklist** is already a per-change ranked place list (PRISM_GW_C); it fired 873 times in V1 | worklist items were followed 0.99–1.00 within 3 turns, a timing-confounded figure, yet the 9 PRISM turn-capped runs still ended with places pending | **prompt growth and text blindness:** a list every turn competes with the outputs the agent needs; generic or long feedback is followed poorly (`stall` 0.34; refusals 0.08–0.15). Adding verbs changes nothing for renames and moves, and is unreliable for deletions |
| **B: single surgical item at `done` or a stall** | the gateway's `block_done` already names pending places at `done`; `stall` names up to 5 | specific single items are followed well (R3's one finding fixed at once; one test failure fixed more often than several) | the useful core is **already present**. The marginal addition is one verb, wrong 12–61% of the time on deletions |

**[I] Families where static CRUD is too unreliable to show:**
- **deletions:** low recall, ambiguous verb;
- **signatures:** 8% false positives, 24% missed.

**Families where it is redundant:** renames and moves.

## 4. Recommendation

1. **No V3 slot for ranked CRUD guidance.** The V3 candidate stays **duplicate-call re-sampling**, which targets the
   measured bottleneck (turns lost to refused repeats) without relying on the agent heeding text.
2. **Respect the layer boundary.** Any graph-derived "what to do here" signal belongs in the **PRISM bundle**
   (gateway), never in a shared harness version. BASELINE_LSP must not receive it.
3. **If revisited later, only in this narrow form:**
   - a PRISM-arm gateway refinement for **single-item** delivery at `done`, which mostly exists already;
   - **no verbs on deletion or signature tasks** unless a future method raises verb precision and node recall well
     above what is measured here;
   - test it only as a separately switchable PRISM feature, never bundled.

## Limitations

- **V1 graph and worklists:** R7 changed the graph for nested classes (bd-delete-07). The counts here use the frozen V1
  start worklists.
- **Block matching:** places are matched to change blocks by line, and the block boundaries come from the answer key's
  hunks. A multi-line statement can straddle blocks.
- **One answer key per task:** other correct solutions could use different verbs, especially on deletions.
- **Rank-2 nodes not evaluated:** blast-radius dependents beyond the worklist were not scored. On this task set,
  renames and moves are already complete at rank 1, and deletion misses are replacement logic, not dependents.
- **Associations, not effects:** consumption rates are associations with timing confounds; the headroom counts are
  capacity, not effect.
