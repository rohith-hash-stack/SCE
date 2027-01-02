# PRISM-only graph test picker (branch `track-b/graph-test-picker`)

0 GPU. `harness/experiments/r4/noanchor/test_picker.py`, used only through
`UGateway(graph_test_picker="suggest" | "auto", picker=...)`. The switch is off by default, and no BASE_IDE path
builds a picker. `phase_b.run(graph_test_picker=...)` wires it for PRISM_GW_U only.

## What it does

After an applied edit of a non-test file, it takes the definitions the edit changed, reading the pre-edit index
before the static guard re-indexes, and ranks the start-tree test files that exercise them from PRISM's existing
graph:
- **Tier 0:** a test that calls the definition directly (`walk_callers` hop 1), including through a re-export alias
  (`import pkg; pkg.fn()`).
- **Tier 1:** a test that only imports or uses it (`references_to`).
- **Tier 2:** a test reaching it through production callers, 2 to 6 hops away.

At most `k` files (default 5) are shown; the rest are counted.

**Isolation.** Only test files that existed in the start tree are candidates, read from the working tree, never
from the grading patch. `tests/test_scratch_*.py` files are excluded. The picker reads no task data, so it cannot
name a hidden test.

**Vetting.** A non-visible file is marked "not checked at the start" unless a start baseline says it passed. Suggest
mode lists it with that mark; auto mode never runs it.

**Auto mode.** It runs through the tool layer's test environment from the gateway, not through `r3`'s `run_tests`,
which is frozen. So its results are not in `SharedTools.last_results`, and they appear inside the edit's answer
rather than as a `run_tests` call in the turn log.

## Offline evaluation (live PRISM graph)

**Method.**
- A real `WorkingIndex` was built on each task's start tree: the `.py` files of the start commit, fetched from
  codeload.
- Each run's seeds are the start-tree definitions whose lines its final diff changes (old side).
- The eval covers 116 PRISM_GW_U runs: 32 never-tested edited runs, 7 that missed every covering file, and 77
  resolved runs as a sanity check.

**Proxy.** "Graded-failing file" means a selected start-tree file that is among the graded files that failed at the
end. The grading patch changes some of those files, so it is a proxy for "running it would have shown a failure", not
proof.

**Cost.**
- Ranking takes at most 0.16 s per run.
- Index builds take 5–373 s per tree (sqlglot 373 s, fastmcp 129 s). The PRISM arm already builds that index.
- Candidates per run: median 13, maximum 195 (`v2-rename-10`). 78 of the 116 runs had more than 5, so the cap is
  needed.
- sqlglot runs had at most 13 candidates.

| | Never tested (32) | Missed covering (7) | Resolved (77) |
|---|---|---|---|
| The picker selects at least 1 file | 30 | 6 | 74 |
| The top 5 include a file the AST import scan also finds | 30 | 6 | 70 |
| The top 5 include a file the agent never ran | 30 | 6 | 69 |
| The top 5 include a graded-failing file | 16 | **0** | 0 |

**The 12 hardest runs** (5 never-tested runs whose only covering tests are non-visible, plus the 7 missed):
- the top 5 contain a covering file in **11 of 12**;
- they contain a graded-failing file in **0 of 12**.

The miss is `v2-move-15` PRISM 911. Its covering test, `test_command_startproject.py`, drives the code through the
CLI, so there are no graph edges to it. The AST import scan finds it only because the test imports the module.

**Wrong targets.** Of the 13 wrong-target never-tested runs, 7 have a graded-failing file in the top 5. Of the 8
right-target runs whose graded tests fail, 7 do.

**Graph vs the AST import scan.** The graph adds tests the import scan cannot see: files reached only transitively or
through aliases appear in the top 5 of 16 never-tested and 39 resolved runs. The import scan flags many more files,
because a test importing the module need not touch the changed definition: it has covering files the graph never
selects in 21 never-tested and 60 resolved runs.

**Verdict.**
- **This benchmark:** suggest mode at most. The visible tests already cover most never-tested runs, and on the 12
  runs where the picker adds files, none of its picks is a graded-failing file.
- **Auto mode** is not justified here: it costs runtime, and non-visible files have no start baseline.
- **Product value:** large repositories with no curated visible list.
