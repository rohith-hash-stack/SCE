# Information and capability parity: BASELINE_LSP against PRISM_GW_C (retrospective)

From the implementation (`harness/experiments/r3/loop.py` `index_doc` / `shared_doc` / `SYSTEM`, `runner.py`,
`shared_tools.py`, `lsp_tools.py`, `baseline_tools.py`, `tools.py`, `src/prism/gateway/gateway.py`,
`harness/experiments/r4/done_gate.py`, `progress_ledger.py`, `r3/feedback.py`) and the 192 transcripts. The system
prompt is identical except for the tool list (`loop.system_prompt`). Usage: calls (runs using) out of 96 runs per arm.
Full inventory: `tool_inventory.json`; usage by family and outcome: `tool_usage_by_arm.csv`.

| Capability | BASELINE_LSP | PRISM_GW_C | Kind of difference | Assessment |
|---|---|---|---|---|
| Repository files (read) | `read_file` 1,010 (96) | `read_file` 122 (26), `prism_read` 922 (51) | equivalent | shared capability |
| Text search | `grep` 849 (96); `run_shell` grep/rg | `grep` 27 (14); `prism_search` 9 (6) | equivalent; PRISM's labels hits | shared |
| Editing | `edit_file` with guards, whitespace fix, parse warning | same | none | shared harness |
| Test execution | `run_tests` 162 (86) | `run_tests` 134 (89) | none | shared |
| Test failure summaries | counts, failing names, tail, first error | same | none | shared harness |
| General terminal | read-only `run_shell` (no python, no writes; git history readable): 3 calls (2), all refused `python` | none | baseline only | infrastructure difference; restricted below real terminal agents |
| Reference list | `find_references` (jedi): 26 (23) | `prism_find_references` (graph, + "possible" unresolved calls, + start snapshot on deletes): 101 (91) | **treatment** | intentional |
| Symbol and context information | none dedicated (`find_references` lists candidate definitions) | `prism_change_context` 51 (51), `prism_read_code` 48 (44), `prism_blast_radius`, `prism_ask`, `prism_digest`, `prism_new_function_context` | treatment | intentional |
| Semantic / structural search | `semantic_search` (BM25, described as "by meaning"), `ast_search`: 0 calls each | none | baseline only | intentional (IDE-agent tools); never used |
| Diagnostics | parse-only edit warning | parse-only edit warning | none; neither arm has LSP name/type diagnostics | shared |
| Context supplied without a request | progress ledger every turn; done-gate messages | the same **plus PRISM's gateway** (worklists 1,045; stall 282; suggest_tool 98; exact_fix 54; search_augment 5) | **treatment** | intentional; it is also proactive *guidance*, a confounder when attributing effects to graph quality |
| Automatic edit validation | parse warning after the edit (edit applied) | the same **plus `block_syntax`** (edit not applied): 19 blocks in 8 runs, all move tasks | PRISM only | **potential confounder**: generic edit safety, not graph intelligence; plausibly part of PRISM's 0 new syntax errors (BASELINE_LSP: 9, in bd-delete-05 and bd-move-02) |
| Completion validation | done gate (derived check counts; visible tests) | done gate **plus gateway `block_done`** (5 blocks) | treatment add-on | intentional |
| Retry and loop prevention | repeated identical calls refused | same; gateway `stall` notes in addition | treatment add-on | intentional |
| Places named for the agent | never by the harness | the gateway names pending places | treatment | intentional |
| Historical information | none | start-state index snapshot on delete tasks | treatment | start state only: no leakage |
| Hidden scoring tests | never shown | never shown | none | the done gate and ledger never use them |
| Answer keys | never shown | never shown | none | |
| Scoring criterion (static part) | the done gate's derived check states what is unmet and how many places | same | none (shared) | **research instrumentation that influences decisions:** it is the scorer's own static check at count level; ordinary agents have no such oracle (external validity) |
| Future repository history | readable through `run_shell` `git log/show` (the 8 delete tasks were mined from upstream commits present in the clones) | not reachable | baseline only | **potential leakage channel, never used** (0 `git` calls in 96 runs) |

## Categories

1. **Shared by both arms:** files, text search, editing (with guards, whitespace fix, parse warning), tests and their
   summaries, the done gate, the progress ledger, the repeated-call refusal, limits (60 turns, 1,000,000 tokens,
   20,480-token window).
2. **BASELINE_LSP only:** `find_references` (jedi), `semantic_search` (BM25), `ast_search` (ast-grep), `run_shell`
   (read-only). Of these, only `find_references` was used (23 runs).
3. **PRISM_GW_C only:** PRISM's 9 tools; the gateway (guidance, worklists, blocks including `block_syntax`,
   `exact_fix`); the deletion snapshot.
4. **Harness-level for both:** the done gate, ledger, feedback C1-C2, guards, edit fix, loop breaker.
5. **Research instrumentation that influences decisions:** the done gate's derived-check messages (both arms), the
   ledger (both). Neither names places; the gate reveals counts of a scoring criterion.
6. **Possible leakage:** baseline `run_shell` git history on the delete tasks (unused). None found for PRISM.

## Verdict per difference

| Difference | Classification |
|---|---|
| PRISM's tools and gateway guidance | intentional treatment |
| BASELINE_LSP's four IDE-style tools | intentional (the comparator's definition) |
| Gateway `block_syntax` | potential confounder (generic edit safety bundled into the treatment) |
| Proactive guidance (suggest_tool, worklist) | intentional, but it confounds "graph intelligence" with "being told to use a reference tool" |
| Baseline git-history access | potential fairness violation in principle (leakage), not realized |
| Shared done gate with the scorer's derived check | not a fairness violation (symmetric); an external-validity limitation |
