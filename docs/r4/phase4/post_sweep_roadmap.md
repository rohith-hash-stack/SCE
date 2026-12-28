# Post-sweep roadmap: target discovery first, then agent toggles

Planning only. No code changes until the 72 × 3 sweep (`kaggle/noanchor_v2_sweep_cell.py`, pinned to `d67c1d5b`) has
finished. Grounded in the repository as of 2026-12-28; background in `NO_ANCHOR_DESIGN.md` §16.24–§16.26.

## Why this order

Session 1 shows the bottleneck is **choosing the target from a blind description**, not finding its uses (§16.24,
§16.26):
- 11 of 33 PRISM_GW_U runs and 7 of 33 BASE_IDE runs changed a different existing definition;
- 9 and 11 runs never changed a definition at all;
- every U run that called done had 0 tracked places left.

So Track A measures and improves target discovery **offline**, cheaply, with no editing loop. Track B tests agent
changes one at a time, in a separate study against the frozen arms. Every idea below is kept and tested in isolation;
none is dropped silently.

## Boundaries (documented, not silently discarded)

- **Confirmed versus possible.** PRISM's confirmed structural edges (resolved references, `A_conf`; the places the
  gateway tracks, `A_res`) stay deterministic, unranked and complete. Semantic scoring is used only for **target
  discovery**, and for hits labelled `possible` or ambiguous (`A_poss`, today's `possible` references). A score never
  removes or reorders a confirmed place.
- **Parked, with reasons:**
  - **Training a query encoder from scratch, or a PRISM neural decoder.** Out of scope: PRISM stays a model-agnostic
    retrieval layer for any external LLM, and 72 labelled tasks cannot train one.
  - **`prism.slice` maths** (`src/prism/slicer/distance.py` `DistanceEngine` / D_hybrid,
    `src/prism/traversal/continuous_dijkstra.py`, `src/prism/slicer/knapsack.py` `ContextKnapsackPacker`,
    `src/prism/packer/submodular_knapsack.py`). These pack a token budget of context around a *known* symbol; they do
    not choose the symbol. They are not wired into PRISM_GW_U (contract test
    `tests/test_noanchor_mechanisms.py::test_inactive_prism_mechanisms_are_never_called_in_u`). Documented
    separately as context packing; revisit only if Track B gives the agent a context-budget tool.

## Repository facts and blockers to know before coding

1. **The dense index is not a drop-in encoder swap.** `harness/experiments/r4/noanchor/dense_index.py` hard-codes:
   - one ONNX file run with `onnxruntime` (no PyTorch), with mean pooling over the attention mask and L2
     normalisation;
   - `DIM = 768`, `MAX_TOKENS = 1024` (the head of a longer chunk is embedded), `BATCH = 32`;
   - no query or document prefix.

   Models that need instruction prefixes, last-token pooling or another dimension need an `Encoder` interface with
   pooling, prefixes, dim, max tokens and backend as parameters. Today `build` and `Encoder` would both have to
   change.
2. **One vector per chunk text, one view.** Vectors are keyed by the chunk text's sha256, one
   `<repo>/vectors.f16.npy` per repository, and each chunk's text is `path\nname\nlines`. A second view (code
   vs card) needs its own index folder per view (simplest), or a view key in `texts.jsonl`.
3. **The chunker is the lexical tool's** (`harness/experiments/r3/baseline_tools.py` `BaselineTools._chunk`): every
   Python function, method and class head, module code between them, and other files in 40-line windows. Track A
   should score at the **symbol** level (a definition's chunk), and keep `_chunk` unchanged for comparability.
4. **The offline evaluation already exists.** `harness/experiments/r4/noanchor/phase_a1.py` provides:
   - the engines: `grep`, `bm25`, `dense`, `hybrid` (RRF k = 60), `prism_t`;
   - the gold-matching rule, and top-1/5, MRR and recall within 4,000 tokens;
   - paired better / worse counts with a confidence interval resampled within each repository.

   Its v1 result on 142 tasks, mostly bug-fixes, is in `reports/task_general/phase4/noanchor/phase_a1/PHASE_A1.md`:
   dense top-1 0.155, hybrid top-5 0.338. v2's 45 refactors have never been scored. Track A extends this harness; it
   does not start a new one.
5. **Labels.**
   - **Refactors:** the 72 sweep tasks, each with one exact target (`anchor_qname`, or the backticked name in
     `target_display`).
   - **Bug-fixes:** Phase A1's 142 tasks add multi-anchor gold functions (about 115 of them bug-fixes).
   - **Leave-one-repo-out over 15 repositories:** a held-out fold has 2–9 refactor tasks. That is enough for
     paired rank comparisons. It is **not** enough to fit an MLP without overfitting: ~200 labelled tasks and about
     15 folds support at most a handful of linear weights (Exp 3c).
6. **Start states for Track A:** the 72 tasks use 32 start states. All are in the two existing indexes: 57 tasks in
   `noanchor-index-jina-v2`, 15 in `noanchor-index-jina-v2-refactor`.

   | repo | tasks | states | vectors in v1's index (all its states) | in v2's |
   |---|---|---|---|---|
   | aiohttp | 4 | 3 | 10,908 | 7,146 |
   | arrow | 3 | 1 | 1,628 | – |
   | cattrs | 8 | 1 | 2,422 | – |
   | fastmcp | 6 | 3 | 28,331 | 18,125 |
   | instructor | 9 | 1 | 12,176 | – |
   | litestar | 6 | 2 | 11,063 | 12,575 |
   | marshmallow | 4 | 4 | 3,834 | 1,588 |
   | packaging | 3 | 2 | 3,930 | – |
   | pendulum | 3 | 1 | 3,468 | – |
   | pydantic | 2 | 2 | 13,080 | 8,273 |
   | pydantic-ai | 5 | 2 | 153,722 | 18,453 |
   | rich | 3 | 1 | 5,231 | – |
   | scrapy | 3 | 1 | 15,383 | – |
   | sqlglot | 7 | 5 | 10,706 | 9,690 |
   | werkzeug | 6 | 3 | 5,937 | – |

   **Throughput:** v1's index embedded 281,819 distinct chunks in 5,489 s and v2's 75,850 in 989 s, both on a T4 in
   fp16, about 50–75 chunks/s for this 161M-parameter model.
7. **The four-axis tags** (`src/prism/semantics/`, Substance / Form / Output / Role bitmask in `bitmask.py`, computed
   by `src/prism/tagger/engine.py` `TaggingEngine`) are never computed in PRISM_GW_U (`lazy_tags=True`; contract
   test). Exp 2c must compute them for every symbol of the 32 states: cost not yet measured (`pydantic-ai` is the
   heavy case).
8. **1-hop callers and callees for cards:** `WorkingIndex` (`harness/experiments/r3/working_index.py`) and its
   `ConcreteGraphBuilder` give resolved edges; `walk_callers`
   (`src/prism/packer/candidate_index.py`) gives callers by hop.
9. **The gateway's commit point:** `UGateway._candidates` / `before` for edit tools
   (`harness/experiments/r4/noanchor/ugateway.py`) is where Track B's pre-commit check would hook. The live worklist
   is the frozen `Gateway._status_full` / `_status_compact`. `harness/experiments/r4/noanchor/gateway_replay.py`
   already replays a logged run through a fresh gateway on CPU.
10. **The edit budget:** 60 turns; `edit_file` replaces one `old` text, so one edit can cover several sites only
    when they are contiguous.
11. **Encoders to check at implementation** (licences, sizes and APIs are to be verified then, not assumed):
    - **CodeRankEmbed** (~137M parameters, long context, a query prefix): fits a T4 easily.
    - **`jina-code-embeddings-0.5b` / `1.5b`** (decoder-based, last-token pooling, task prefixes; the licence must
      be checked for research use): ~1 / ~3 GB of fp16 weights, but T4s have no FlashAttention-2, so long chunks
      need small batches.
    - **Rough cost** for the 72 tasks' 32 states, on the order of 10^5 distinct chunks (to be measured; the table above counts all of v1's states): under an hour for a ~137M model;
      a few hours for 1.5B, more if the 1,024-token cap is lifted. Measure on 2 repositories first.

## Track A: offline target discovery (no agent loop, no GPU for the LLM, no hidden answer key)

**Common protocol for every experiment.**
- **Inputs:** the 72 frozen blind prompts and their start states. Phase A1's 142 tasks are a second, bug-fix table.
- **Unit:** the symbol (the target definition's chunk), ranked over all symbols of the start state.
- **Scoring:** against the task's target only; prompts and gold never enter the index.
- **Metrics:** symbol Recall@1 and @5, MRR, and the **wrong-function rate** (Rank-1 is an existing definition other
  than the target). Also indexing time per 10k chunks, and the incremental cost per edited file.
- **Statistics:** per task, paired against the previous stage. McNemar on Recall@1 hits; Wilcoxon signed-rank on
  reciprocal ranks; 95 % CI resampled within each repository; helped / hurt / neutral counts.
- **Cross-validation:** leave-one-repo-out wherever anything is fitted or tuned (fusion weights, thresholds).
- **Go/no-go for every stage:** go if Recall@1 improves by at least 5 points with a McNemar p < 0.05 on the 72, no
  repository loses more than 1 task, and the indexing cost stays within 3× the baseline. Otherwise record the result
  and stop that branch.

| Exp | Change (only this) | Grounding | Extra go/no-go |
|---|---|---|---|
| **1** baseline | jina-v2-base-code over `_chunk` chunks (`path + name + lines`, 1,024-token head), and BM25 alone | the existing indexes; `phase_a1.py` engines | the reference numbers for everything below |
| **2a** encoder | CodeRankEmbed; then `jina-code-embeddings-0.5b`, and `1.5b` if 0.5b helps; same chunks; lifting the 1,024 cap tested separately | needs the `Encoder` interface (blocker 1) | Recall@1 gain ≥ 5 points at an indexing cost the sweep machines can pay |
| **2b** cards | two vectors per symbol: `code`, and a deterministic `card` (signature, split identifiers, docstring, types, imports, 1-hop callers and callees); fused by RRF | blockers 2 and 8 | the gain is in the opaque / undocumented split, not only in documented functions |
| **2c** 4-axis tags | 2b plus the Substance / Form / Output / Role tags as card tokens (an explicit toggle) | blocker 7 | improves Recall@1 over 2b without raising the wrong-function rate; tagging cost per state reported |
| **3a** fusion and calibration | BM25 + every view, by RRF k = 60. Ambiguity from the top-2 margin Δ and the normalized entropy H̃ of the top-k scores | `phase_a1.py` hybrid | AUROC of Δ and H̃ for predicting a Rank-1 miss ≥ 0.70 (it decides when Track B warns) |
| **3b** graph | degree-damped Personalized PageRank from the top-k seeds, or graph-smoothed neighbour embeddings | `WorkingIndex` graph | net helped − hurt > 0 and no hub leakage (a hub moving into Rank-1 counts as hurt) |
| **3c** narrow rankers (optional) | a cross-encoder reranker (e.g. `bge-reranker-base`) on the top 20–50; a frozen small MLP vs linear RRF weights | labels in blocker 5 | MLP only if leave-one-repo-out shows it beats the linear weights on held-out repositories; with ~200 labels, the expectation is it will not |
| **4** LLM node cards (gated) | only if Exp 3 leaves many misses on opaque functions: 4a flat vs 4b bottom-up hierarchical 6-field cards, on `sqlglot`, `instructor`, `rich` first | cards cached per symbol | Recall@1 lift on opaque functions; faithfulness: hallucinated facts in a sampled audit < 5 %; incremental cost: re-card only when `ast_hash_self` or `ast_hash_interface` changes, or a semantic-delta threshold is passed |

## Track B: agent toggles (a separate study against the frozen BASE_IDE and PRISM_GW_U)

Each toggle is first checked offline, by replaying logged runs with `gateway_replay.py` or on fixtures. It then runs
as its own arm on a pre-registered subset, with every other setting identical. Primary outcome: outcome-gated
resolved, as in the sweep. One toggle at a time.

| Toggle | What it adds | Offline feasibility check first | Go/no-go |
|---|---|---|---|
| **Pre-commit target check** | before a classified edit becomes a target: an advisory card with the candidate's signature and docstring, and its near ties from Track A's ranking, when Δ or H̃ says the choice is ambiguous; it never blocks | replay session 1's 11 U wrong-target runs: would the card have named the right target among the near ties (`_urlencode` vs `dump_header`, `require_auth` vs `run_auth_checks`)? | the right target is among the shown ties in ≥ 50 % of wrong-target runs, and the card fires on < 20 % of correct commits |
| **Finish signal `Done(Δ, s)`** | when the committed targets' tracked places reach 0: "all tracked places are updated: run the tests and call done" | replay `bd-delete-04` (U: 49 / 49 places, hidden tests passing, never called done) and every stuck run with 0 pending | fires only with 0 pending; in replay, it would have ended ≥ 1 stuck-but-complete run per seed |
| **Exploration saturation** | after N lookups with no edit (`bd-signature-01`: 36 PRISM lookups, 0 edits), a one-line nudge to act or to say what is unclear | count lookup-only streaks in the logged runs of both arms | fires in < 10 % of resolved runs |
| **Atomic rewrite `A_res`** | one tool call applies a mechanical rename or keyword-ification to every confirmed place; possible places are listed, not applied | apply it offline to `v2-rename-13`'s `Field` (69 sites by the scoring's count) and check the derived check passes | the derived check passes on the replay; no edit outside the confirmed places |

**The order:** the pre-commit check and the finish signal first (cheapest, and aimed at the two largest failure
groups), then exploration saturation, then the atomic rewrite.

## What stays manual
- Paper wording against the live architecture (§16.20).
- Reading every failing post-run checklist row.
- The Exp 4 faithfulness audit.
