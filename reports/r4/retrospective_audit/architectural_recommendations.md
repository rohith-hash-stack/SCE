# Architectural recommendations (retrospective; for planning only; nothing here is implemented or approved)

Evidence: `failure_attribution.json` (53 unresolved runs; contributing causes are observations, a run can have several;
primary causes are unique runs), `case_studies.md`, `information_parity_matrix.md`. Counts are BASELINE_LSP /
PRISM_GW_C.

## What the failures were (verified)

| Primary cause of the unresolved runs | BASELINE_LSP (32) | PRISM_GW_C (21) | All (53) |
|---|---|---|---|
| Discovered, not completed (places visible to the agent remained at the end) | 19 | 9 | 28 (53%) |
| Incorrect semantic repair (right places, wrong behaviour) | 12 | 7 | 19 (36%) |
| Incomplete discovery (places the agent had no evidence of) | 0 | 5 | 5 (9%) |
| Task/scorer artifact | 1 | 0 | 1 (2%) |

Contributing: tool-use failures (failed-edit streaks, read loops, repeated calls) 23 / 16; test feedback present but
not effective 11 / 7; no tests after the last edit 10 / 5; failures not observable by the agent's tests 4 / 3;
premature acceptance 1 / 3 (all four only on a hidden test version).

## The proposed capabilities, against that evidence

| Capability | Failure mechanism it addresses | Evidence it would have mattered | Verdict | Owner |
|---|---|---|---|---|
| **1. Behavioural feedback** (map changes to tests, run them, feed failures back) | missing feedback (15 unresolved runs had no test run after the last edit); hidden behaviour changes | partial: in 18 unresolved runs the failures *were* shown and not fixed (bd-move-02, bd-delete-05, -01); in 7 the failure was not observable with the visible tests at all (bd-delete-07, p3-hidden-11) | **addresses a minority; the larger gap is acting on feedback, not getting it.** Test selection beyond the visible tests would only help where the agent can see the failing behaviour | **neutral harness** for running and reporting tests (both arms); test *selection by dependency* is PRISM-graph knowledge, so treatment if it uses PRISM's graph |
| **2. Coverage uncertainty** (say what the graph cannot resolve; candidates by text) | PRISM's list treated as exhaustive | 5 PRISM discovery failures (bd-delete-07 x3: a `self.` call in a subclass; bd-signature-07 x2: calls through an untyped receiver); bd-signature-03: PRISM recall 0.1, resolved only after the done gate's count made the agents search the text | **addresses a verified, PRISM-specific mechanism** | **PRISM graph / PRISM tools** (report unresolved calls with reasons) and **gateway** (never present "0 pending" as completeness when unresolved candidates exist) |
| **3. Validation-aware completion** | done accepted while the work is unfinished | already largely present: the neutral done gate rejected 44 done calls, the gateway blocked 5; only 4 accepted unresolved runs, all on a hidden test version the agent could not run; 2 accepted runs (baseline, both resolved) had no test after the last edit | **mostly exists**; the residual gap (hidden behaviour) cannot be closed with the agent's own tests | **neutral harness** (keep it identical in both arms); requiring a post-edit test run is a cheap neutral addition |
| **4. Semantic refactoring support** | incorrect repair: moves (the moved code's own dependencies: bd-move-02's `NamedTuple`), deletions needing a replacement (bd-delete-05 relocation, -01 inlining, -08 replacement that hangs) | 19 unresolved runs primarily; mechanisms shared by both arms | **separate capability from discovery**; addresses the second-largest category. Moves: check that the new module resolves every name the old code used to the same objects (PRISM's graph knows outgoing dependencies). Deletions: show what each caller relied on (return contract, callers' expectations) | **PRISM graph** (outgoing dependencies, identity-sensitive names) as treatment; **agent reasoning** for the replacement design |
| **5. Execution support (not in the original proposal)** | discovered, not completed: places known, edits fail or the agent loops (p3-hidden-12: 35-37 failed edits; bd-signature-05/402: 21; bd-delete-01 PRISM: 50+ reads, 1-2 edits) | the largest category (28 runs, 53%), in both arms; the gateway's `stall` notes were ignored 257 of 282 times | **addresses the largest verified category** | split: a robust edit primitive (place-addressed or multi-place edits) is **neutral harness** if given to both arms; edits driven by PRISM's place list (e.g. "apply the rename at these places") are **treatment** |

## Responsibility boundaries

| Owner | Should own | Must not |
|---|---|---|
| Neutral harness (both arms) | running tests and reporting failures; a post-edit-test requirement at done; edit robustness; syntax safety (today `block_syntax` is PRISM-only: move it to the harness or keep it explicitly as treatment); per-test timeouts that name the hanging test | use PRISM's graph to select tests or places for the baseline; name places; show hidden tests or answer keys; expose repository history beyond the start state |
| BASELINE_LSP | an IDE-assisted agent's tools: references, definitions, workspace symbols, diagnostics (currently missing) | PRISM-derived information |
| PRISM graph / tools | complete-or-explicitly-uncertain reference lists; outgoing dependencies for moves; callers' expectations for deletions | presenting a partial list as complete |
| PRISM gateway | guidance from the graph (worklists, pending places, uncertainty) | generic harness features that the baseline lacks, unless declared as treatment |
| Agent reasoning | the semantic repair itself | |

## What should be separated in any future comparison (interpretation)

- **Graph quality vs guidance:** PRISM_GW_C's agent was told to use its reference tool (86 of 91 first queries
  followed a `suggest_tool` note) and was given worklists; the baseline was never prompted to use `find_references`
  and used it in 23 of 96 runs. An arm with the baseline's tools plus the same guidance (or a reference-tool nudge)
  would separate the two.
- **Generic safety vs graph intelligence:** `block_syntax` should be shared or reported apart.
