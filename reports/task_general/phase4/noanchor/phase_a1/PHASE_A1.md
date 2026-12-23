# Phase A1: no-anchor discovery (offline)

17 tasks scored (frozen prompts v1; tasks with no anchor at their revision are left out: none). Ranking unit: best chunk per file. Recall within 4,000 tokens.

### All tasks

| engine | n | top-1 | top-5 | MRR | recall@4K | top-5 (chunks) |
|---|---|---|---|---|---|---|
| grep | 17 | 0.0 | 0.118 | 0.073 | 0.041 | 0.059 |
| bm25 | 17 | 0.0 | 0.059 | 0.036 | 0.129 | 0.059 |
| dense | 17 | 0.059 | 0.353 | 0.157 | 0.265 | 0.176 |
| hybrid | 17 | 0.118 | 0.353 | 0.203 | 0.269 | 0.294 |
| prism_t | 17 | 0.118 | 0.294 | 0.183 | 0.196 | 0.294 |

## Paired (rank of the first anchor; top-5 difference with a 95% CI resampled within repository)

| comparison | better | worse | ties | sign p | top-5 diff | 95% CI |
|---|---|---|---|---|---|---|
| dense vs bm25 | 7 | 4 | 6 | 0.5488 | 0.294 | (0.118, 0.471) |
| hybrid vs bm25 | 8 | 1 | 8 | 0.0391 | 0.294 | (0.118, 0.471) |
| hybrid vs dense | 7 | 4 | 6 | 0.5488 | 0.0 | (-0.294, 0.294) |
| bm25 vs grep | 2 | 5 | 10 | 0.4531 | -0.059 | (-0.235, 0.118) |
| prism_t vs bm25 | 7 | 1 | 9 | 0.0703 | 0.235 | (0.059, 0.412) |
| hybrid vs prism_t | 5 | 3 | 9 | 0.7266 | 0.059 | (0.0, 0.118) |

## Expansion from each engine's own top-1

| engine | seeded | seed is an anchor | plain recall / precision / size | PRISM resolved | PRISM + possible | plain when seed is anchor | PRISM resolved when seed is anchor | PRISM + possible when seed is anchor |
|---|---|---|---|---|---|---|---|---|
| grep | 4 | 0 | 0.05 / 0.005 / 49 | 0.05 / 0.011 / 23 | 0.05 / 0.011 / 23 | - | - | - |
| bm25 | 8 | 0 | 0.25 / 0.003 / 1 | 0.062 / 0.002 / 1 | 0.125 / 0.005 / 1 | - | - | - |
| dense | 15 | 1 | 0.077 / 0.014 / 1 | 0.04 / 0.01 / 1 | 0.074 / 0.011 / 1 | 0.158 / 0.188 (n 1) | 0.105 / 0.133 (n 1) | 0.105 / 0.133 (n 1) |
| hybrid | 15 | 2 | 0.204 / 0.004 / 1 | 0.122 / 0.075 / 1 | 0.204 / 0.014 / 1 | 1.0 / 0.013 (n 2) | 0.667 / 0.556 (n 2) | 1.0 / 0.075 (n 2) |
| prism_t | 15 | 2 | 0.227 / 0.007 / 62 | 0.142 / 0.015 / 8 | 0.175 / 0.015 / 8 | 0.562 / 0.025 (n 2) | 0.562 / 0.094 (n 2) | 0.562 / 0.056 (n 2) |

## Splits

### prompt_pass=1

| engine | n | top-1 | top-5 | MRR | recall@4K | top-5 (chunks) |
|---|---|---|---|---|---|---|
| grep | 12 | 0.0 | 0.167 | 0.089 | 0.058 | 0.083 |
| bm25 | 12 | 0.0 | 0.083 | 0.048 | 0.183 | 0.083 |
| dense | 12 | 0.083 | 0.417 | 0.201 | 0.354 | 0.25 |
| hybrid | 12 | 0.167 | 0.417 | 0.265 | 0.371 | 0.417 |
| prism_t | 12 | 0.083 | 0.333 | 0.172 | 0.267 | 0.333 |

### prompt_pass=2

| engine | n | top-1 | top-5 | MRR | recall@4K | top-5 (chunks) |
|---|---|---|---|---|---|---|
| grep | 5 | 0.0 | 0.0 | 0.033 | 0.0 | 0.0 |
| bm25 | 5 | 0.0 | 0.0 | 0.005 | 0.0 | 0.0 |
| dense | 5 | 0.0 | 0.2 | 0.052 | 0.05 | 0.0 |
| hybrid | 5 | 0.0 | 0.2 | 0.057 | 0.025 | 0.0 |
| prism_t | 5 | 0.2 | 0.2 | 0.208 | 0.025 | 0.2 |

### hint_shown

| engine | n | top-1 | top-5 | MRR | recall@4K | top-5 (chunks) |
|---|---|---|---|---|---|---|
| grep | 5 | 0.0 | 0.0 | 0.033 | 0.0 | 0.0 |
| bm25 | 5 | 0.0 | 0.0 | 0.005 | 0.0 | 0.0 |
| dense | 5 | 0.0 | 0.2 | 0.052 | 0.05 | 0.0 |
| hybrid | 5 | 0.0 | 0.2 | 0.057 | 0.025 | 0.0 |
| prism_t | 5 | 0.2 | 0.2 | 0.208 | 0.025 | 0.2 |

### no_hint_shown

| engine | n | top-1 | top-5 | MRR | recall@4K | top-5 (chunks) |
|---|---|---|---|---|---|---|
| grep | 12 | 0.0 | 0.167 | 0.089 | 0.058 | 0.083 |
| bm25 | 12 | 0.0 | 0.083 | 0.048 | 0.183 | 0.083 |
| dense | 12 | 0.083 | 0.417 | 0.201 | 0.354 | 0.25 |
| hybrid | 12 | 0.167 | 0.417 | 0.265 | 0.371 | 0.417 |
| prism_t | 12 | 0.083 | 0.333 | 0.172 | 0.267 | 0.333 |

### class_word_subset

| engine | n | top-1 | top-5 | MRR | recall@4K | top-5 (chunks) |
|---|---|---|---|---|---|---|
| grep | 0 | None | None | None | None | None |
| bm25 | 0 | None | None | None | None | None |
| dense | 0 | None | None | None | None | None |
| hybrid | 0 | None | None | None | None | None |
| prism_t | 0 | None | None | None | None | None |

### not_class_word

| engine | n | top-1 | top-5 | MRR | recall@4K | top-5 (chunks) |
|---|---|---|---|---|---|---|
| grep | 17 | 0.0 | 0.118 | 0.073 | 0.041 | 0.059 |
| bm25 | 17 | 0.0 | 0.059 | 0.036 | 0.129 | 0.059 |
| dense | 17 | 0.059 | 0.353 | 0.157 | 0.265 | 0.176 |
| hybrid | 17 | 0.118 | 0.353 | 0.203 | 0.269 | 0.294 |
| prism_t | 17 | 0.118 | 0.294 | 0.183 | 0.196 | 0.294 |

## Families

### bugfix

| engine | n | top-1 | top-5 | MRR | recall@4K | top-5 (chunks) |
|---|---|---|---|---|---|---|
| grep | 12 | 0.0 | 0.167 | 0.097 | 0.058 | 0.083 |
| bm25 | 12 | 0.0 | 0.083 | 0.043 | 0.1 | 0.083 |
| dense | 12 | 0.0 | 0.25 | 0.084 | 0.125 | 0.167 |
| hybrid | 12 | 0.083 | 0.333 | 0.163 | 0.215 | 0.25 |
| prism_t | 12 | 0.167 | 0.333 | 0.231 | 0.194 | 0.333 |

### rename_hidden

| engine | n | top-1 | top-5 | MRR | recall@4K | top-5 (chunks) |
|---|---|---|---|---|---|---|
| grep | 2 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| bm25 | 2 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| dense | 2 | 0.5 | 0.5 | 0.5 | 0.5 | 0.5 |
| hybrid | 2 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| prism_t | 2 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |

### signature

| engine | n | top-1 | top-5 | MRR | recall@4K | top-5 (chunks) |
|---|---|---|---|---|---|---|
| grep | 3 | 0.0 | 0.0 | 0.022 | 0.0 | 0.0 |
| bm25 | 3 | 0.0 | 0.0 | 0.028 | 0.333 | 0.0 |
| dense | 3 | 0.0 | 0.667 | 0.222 | 0.667 | 0.0 |
| hybrid | 3 | 0.333 | 0.667 | 0.5 | 0.667 | 0.667 |
| prism_t | 3 | 0.0 | 0.333 | 0.111 | 0.333 | 0.333 |
