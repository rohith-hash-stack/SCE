# Post-edit graph-delta pilot (Pilot B): report (2026-12-04)

**Read-only:**
- no model call, no benchmark run;
- harness V2 and every frozen artifact unchanged;
- the breadth verdict stays **INCONCLUSIVE**.

**Protocol:** `docs/r4/POST_EDIT_DELTA_OFFLINE_PLAN.md`, frozen before the run:
- run list, selection script and replay script: commit `f7c4d62b`;
- analysis script: commit `072bd0c3`, written before any result was read.

**Stopped after the pilot,** as instructed: no 192-run replay.

| | |
|---|---|
| **PRISM** | head `e534fb55` (`src` tree `8948c741`, identical to the reviewed `6518539d`; includes R7) |
| **Tools** (scratch environment only) | pyflakes 3.2.0 · ruff 0.17.6 (`F` rules) · pyright 1.1.414 (basic, Python 3.12, each repository's package root in `include`/`extraPaths`, configured outside the worktree) |
| **Runs** | Pilot B, 24 runs: 6 per family, 3 per arm, unresolved first (16 unresolved, 8 resolved) |
| **Edits** | 276 applied, 144 structural |
| **Outputs** | `docs/r4/post_edit_delta/pilot_out/*.json` (per run), `pilot_summary.json` |

**Labels:** **[F]** verified result; **[I]** interpretation.

## Verdict: NO-GO under the frozen rule (G4 fails)

| Gate | Threshold | Result | |
|---|---|---|---|
| G1 replay fidelity | ≥ 0.95 | **1.00** (24/24 final trees reproduced; 24/24 start trees) | PASS |
| G2 skip-rule validity | ≥ 0.95 | **1.00** (7/7 sampled non-structural edits had an empty PRISM delta) | PASS (small n) |
| G3 signal | ≥ 0.50 overall and ≥ 0.40 in 3 of 4 families | **0.852** overall (23/27); all four families ≥ 0.40 | PASS |
| **G4 unique over Tier 2** | ≥ 0.20 | **0.00** (0 of 23 correct items unique) | **FAIL** |
| G5 headroom | ≥ 2 unresolved runs | **4** of 16 | PASS |
| G6 false alarms | ≤ 0.30 (same denominator as G3; transient excluded) | **0.148** (4/27) | PASS |

**The method gates pass (G1, G2).** The hypothesis fails on the decisive criterion. PRISM's post-edit delta is accurate
when it fires, but **pyright, a standard cross-file static checker, catches every correct item PRISM reports, at the
same place**. It also catches **57 further answer-key locations on edits where PRISM reports nothing.** Under the
frozen rule this is **NO-GO**: no 192-run replay, and no PRISM-arm treatment built on this mechanism.

## 1. Results [F]

**Overall** (structural edits where PRISM produced a top-1 item; n = 27):

| | PRISM | Tier 1 (pyflakes + ruff) | Tier 2 (pyright) |
|---|---|---|---|
| Precision@1 (on these edits) | **0.852** (23/27) | 0.688 (11/16) | **0.885** (23/26) |
| False alarm / transient | 0.148 / 0.000 | — | — |
| PRISM correct items also flagged at the same (file, symbol) | — | 0 of 23 (unique over Tier 1: **1.00**) | **23 of 23** (unique over Tier 2: **0.00**) |
| Same line (±1) as the tier's top-1 | — | — | 19 of 23 |

**Per family:**

| Family | Structural edits | PRISM item | PRISM empty | Precision | False alarm | Unique over T1 | Unique over T2 | T2 precision |
|---|---|---|---|---|---|---|---|---|
| Deletions | 15 | 6 | 9 | 0.833 | 0.167 | 1.00 | **0.00** | 1.00 |
| Moves | 44 | 9 | 35 | 0.667 | 0.333 | 1.00 | **0.00** | 0.667 |
| Renames | 79 | 6 | 73 | 1.000 | 0.000 | 1.00 | **0.00** | 1.00 |
| Signatures | 6 | 6 | 0 | 1.000 | 0.000 | 1.00 | **0.00** | 1.00 |

**Where PRISM said nothing** (117 structural edits):
- pyright had new diagnostics on **58**;
- its top-1 was at an answer-key location on **57**.

**Why PRISM's delta is empty there (checked):** PRISM's delta fires only when an edit removes or renames a definition,
or changes a signature. It did so on every such edit (0 exceptions). The 117 empty edits changed imports or usages
without removing a definition. Pyright flags the consequences of those edits too: unknown import symbols, unresolved
attributes.

**Headroom (G5):** in 4 of 16 unresolved runs, PRISM's top-1 pointed at an answer-key location that was still
unfinished at the end and not yet read or edited by the agent:
- `bd-delete-01` PRISM_GW_C 402;
- `bd-move-02` BASELINE_LSP 401;
- `bd-signature-07` BASELINE_LSP 401;
- `p3-hidden-05` BASELINE_LSP 401.

Given G4, pyright points at the same places.

## 2. Latency [F]

Per structural edit, 151 measurements, including the sampled non-structural edits:

| Step | Median | p95 | Max |
|---|---|---|---|
| PRISM full rebuild | **24.9 s** | **41.1 s** | 50.5 s |
| PRISM delta computation | 0.0 s | 0.2 s | 13.1 s |
| Tier 2 (pyright, whole tree) | **15.5 s** | **43.2 s** | 52.6 s |
| Tier 1 (pyflakes + ruff, edited file) | 0.13 s | 0.33 s | 0.61 s |

**By task** (PRISM median / pyright median):

| Task (repository) | PRISM median | pyright median |
|---|---|---|
| `bd-delete-01` (pydantic) | 42.1 s | 44.0 s |
| `bd-signature-01` (aiohttp) | 34.8 s | 15.6 s |
| `p3-hidden-05` (fastmcp) | 25.3 s | 17.3 s |
| `p3-hidden-12` (aiohttp) | 27.5 s | 13.9 s |
| cattrs tasks | 2.8 s | 5.1 s |

**[I] Reading:**
- Neither PRISM's full rebuild nor whole-tree pyright meets the live bar (median ≤ 2 s, p95 ≤ 10 s).
- The pilot's PRISM rebuilds were slower than V1's recorded refreshes (median 14.2 s), because of this machine (4
  CPUs) and the repository mix.
- **Any live use of either needs incremental, file-level analysis first.**
- Tier 1 is effectively free.

## 3. Interpretation [I]

1. **The mechanism works, but it isn't PRISM's.** Post-edit "what did this edit break" is accurate (85% at top-1)
   across all four families. In this pilot, though, it is fully covered by a standard cross-file checker. Crediting
   PRISM for it would credit PRISM for pyright's work. That is exactly what the two-tier baseline was designed to
   prevent.
2. **Where PRISM's distinct value lies is unchanged:** discovery before editing, especially hidden dependencies (the
   rename family in the breadth study). The cases where static type checkers fail (name collisions, untyped
   receivers, dynamic references, nested-class inheritance) are where PRISM might add something after an edit too.
   **None appeared in this 24-run sample.** A targeted sample would be needed to test that narrower claim, and it is
   not approved.
3. **A neutral-harness option the pilot surfaced:** a single surgical pyright item after structural edits has high
   precision (0.885 on PRISM-item edits; 57/58 where PRISM was empty). By the layer rules, that would be a
   **shared-harness** candidate for both arms, not a PRISM feature. It would compete with re-sampling for a V3 slot
   and would need incremental checking for latency. It is noted, not proposed. Re-sampling stays the first V3
   priority.
4. **The consumption caveat still applies:** this measures signal, not benefit. Agents in loops (most unresolved runs)
   may not act on a correct item.

## 4. Limitations

- **Small samples:** 27 PRISM items, 6–9 per family; G2's skip check covered 7 edits.
- **Coarse location match:** (file, enclosing symbol). Module-level items (imports) match any module-level change in
  that file. The line-level check (19/23 same line) does not change the G4 conclusion.
- **Pyright without third-party packages:** unresolved third-party imports are present before and after every edit,
  so they cancel; only new diagnostics count.
- **One answer key per task;** the V1 runs' edit sequences (one model, temperature 0.2).
- **PRISM's delta covers** removed or renamed definitions and signature changes only. Edits that add references to
  names that don't exist yet are left to the tiers by design.

## 5. Next steps (for your review; nothing started)

- **Per the frozen rule:** do not scale to 192 runs, and do not build a PRISM post-edit delta treatment.
- **Optional, needs approval:** a targeted read-only check of PRISM's post-edit value on edits where pyright is blind
  (name collisions, untyped receivers, dynamic or string references), sampled from the breadth runs that touch them.
- **Optional, needs approval:** record "single pyright item after structural edits" as a possible later
  shared-harness V3 candidate, behind re-sampling.
