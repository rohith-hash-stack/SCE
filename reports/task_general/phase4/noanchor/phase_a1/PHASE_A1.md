# Phase A1: no-anchor discovery (offline)

33 tasks scored (frozen prompts v1; tasks with no anchor at their revision are left out: ['bf-arrow-016fb9eb']). Ranking unit: best chunk per file. Recall within 4,000 tokens.

### All tasks

| engine | n | top-1 | top-5 | MRR | recall@4K | top-5 (chunks) |
|---|---|---|---|---|---|---|
| grep | 33 | 0.0 | 0.091 | 0.052 | 0.036 | 0.061 |
| bm25 | 33 | 0.061 | 0.091 | 0.082 | 0.127 | 0.091 |
| dense | 33 | 0.061 | 0.242 | 0.13 | 0.273 | 0.152 |
| hybrid | 33 | 0.091 | 0.333 | 0.169 | 0.29 | 0.273 |
| prism_t | 33 | 0.091 | 0.303 | 0.162 | 0.298 | 0.303 |

## Paired (rank of the first anchor; top-5 difference with a 95% CI resampled within repository)

| comparison | better | worse | ties | sign p | top-5 diff | 95% CI |
|---|---|---|---|---|---|---|
| dense vs bm25 | 12 | 7 | 14 | 0.3593 | 0.152 | (0.0, 0.303) |
| hybrid vs bm25 | 13 | 3 | 17 | 0.0213 | 0.242 | (0.121, 0.394) |
| hybrid vs dense | 11 | 6 | 16 | 0.3323 | 0.091 | (-0.061, 0.242) |
| bm25 vs grep | 6 | 6 | 21 | 1.0 | 0.0 | (-0.091, 0.091) |
| prism_t vs bm25 | 12 | 3 | 18 | 0.0352 | 0.212 | (0.091, 0.364) |
| hybrid vs prism_t | 7 | 8 | 18 | 1.0 | 0.03 | (-0.061, 0.121) |

## Expansion from each engine's own top-1

| engine | seeded | seed is an anchor | plain recall / precision / size | PRISM resolved | PRISM + possible | plain when seed is anchor | PRISM resolved when seed is anchor | PRISM + possible when seed is anchor |
|---|---|---|---|---|---|---|---|---|
| grep | 7 | 0 | 0.118 / 0.009 / 49 | 0.046 / 0.009 / 23 | 0.046 / 0.009 / 23 | - | - | - |
| bm25 | 13 | 2 | 0.279 / 0.086 / 1 | 0.115 / 0.098 / 1 | 0.154 / 0.099 / 1 | 0.5 / 0.542 (n 2) | 0.5 / 0.625 (n 2) | 0.5 / 0.625 (n 2) |
| dense | 31 | 2 | 0.07 / 0.007 / 1 | 0.052 / 0.008 / 1 | 0.068 / 0.008 / 1 | 0.579 / 0.095 (n 2) | 0.553 / 0.112 (n 2) | 0.553 / 0.112 (n 2) |
| hybrid | 24 | 3 | 0.169 / 0.003 / 1 | 0.118 / 0.051 / 1 | 0.169 / 0.012 / 1 | 1.0 / 0.009 (n 3) | 0.778 / 0.401 (n 3) | 1.0 / 0.08 (n 3) |
| prism_t | 29 | 3 | 0.273 / 0.008 / 46 | 0.125 / 0.017 / 8 | 0.142 / 0.017 / 8 | 0.542 / 0.044 (n 3) | 0.542 / 0.146 (n 3) | 0.542 / 0.12 (n 3) |

## Splits

### prompt_pass=1

| engine | n | top-1 | top-5 | MRR | recall@4K | top-5 (chunks) |
|---|---|---|---|---|---|---|
| grep | 26 | 0.0 | 0.115 | 0.056 | 0.046 | 0.077 |
| bm25 | 26 | 0.077 | 0.115 | 0.102 | 0.162 | 0.115 |
| dense | 26 | 0.077 | 0.269 | 0.153 | 0.337 | 0.192 |
| hybrid | 26 | 0.115 | 0.385 | 0.202 | 0.363 | 0.346 |
| prism_t | 26 | 0.077 | 0.346 | 0.161 | 0.335 | 0.346 |

### prompt_pass=2

| engine | n | top-1 | top-5 | MRR | recall@4K | top-5 (chunks) |
|---|---|---|---|---|---|---|
| grep | 7 | 0.0 | 0.0 | 0.037 | 0.0 | 0.0 |
| bm25 | 7 | 0.0 | 0.0 | 0.007 | 0.0 | 0.0 |
| dense | 7 | 0.0 | 0.143 | 0.042 | 0.036 | 0.0 |
| hybrid | 7 | 0.0 | 0.143 | 0.044 | 0.018 | 0.0 |
| prism_t | 7 | 0.143 | 0.143 | 0.169 | 0.161 | 0.143 |

### hint_shown

| engine | n | top-1 | top-5 | MRR | recall@4K | top-5 (chunks) |
|---|---|---|---|---|---|---|
| grep | 7 | 0.0 | 0.0 | 0.037 | 0.0 | 0.0 |
| bm25 | 7 | 0.0 | 0.0 | 0.007 | 0.0 | 0.0 |
| dense | 7 | 0.0 | 0.143 | 0.042 | 0.036 | 0.0 |
| hybrid | 7 | 0.0 | 0.143 | 0.044 | 0.018 | 0.0 |
| prism_t | 7 | 0.143 | 0.143 | 0.169 | 0.161 | 0.143 |

### no_hint_shown

| engine | n | top-1 | top-5 | MRR | recall@4K | top-5 (chunks) |
|---|---|---|---|---|---|---|
| grep | 26 | 0.0 | 0.115 | 0.056 | 0.046 | 0.077 |
| bm25 | 26 | 0.077 | 0.115 | 0.102 | 0.162 | 0.115 |
| dense | 26 | 0.077 | 0.269 | 0.153 | 0.337 | 0.192 |
| hybrid | 26 | 0.115 | 0.385 | 0.202 | 0.363 | 0.346 |
| prism_t | 26 | 0.077 | 0.346 | 0.161 | 0.335 | 0.346 |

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
| grep | 33 | 0.0 | 0.091 | 0.052 | 0.036 | 0.061 |
| bm25 | 33 | 0.061 | 0.091 | 0.082 | 0.127 | 0.091 |
| dense | 33 | 0.061 | 0.242 | 0.13 | 0.273 | 0.152 |
| hybrid | 33 | 0.091 | 0.333 | 0.169 | 0.29 | 0.273 |
| prism_t | 33 | 0.091 | 0.303 | 0.162 | 0.298 | 0.303 |

## Families

### bugfix

| engine | n | top-1 | top-5 | MRR | recall@4K | top-5 (chunks) |
|---|---|---|---|---|---|---|
| grep | 25 | 0.0 | 0.12 | 0.065 | 0.048 | 0.08 |
| bm25 | 25 | 0.08 | 0.12 | 0.102 | 0.088 | 0.12 |
| dense | 25 | 0.0 | 0.16 | 0.063 | 0.2 | 0.12 |
| hybrid | 25 | 0.04 | 0.32 | 0.121 | 0.223 | 0.24 |
| prism_t | 25 | 0.12 | 0.36 | 0.198 | 0.313 | 0.36 |

### move

| engine | n | top-1 | top-5 | MRR | recall@4K | top-5 (chunks) |
|---|---|---|---|---|---|---|
| grep | 2 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| bm25 | 2 | 0.0 | 0.0 | 0.032 | 0.5 | 0.0 |
| dense | 2 | 0.5 | 0.5 | 0.513 | 0.5 | 0.5 |
| hybrid | 2 | 0.5 | 0.5 | 0.525 | 1.0 | 0.5 |
| prism_t | 2 | 0.0 | 0.0 | 0.038 | 0.5 | 0.0 |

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
| grep | 4 | 0.0 | 0.0 | 0.017 | 0.0 | 0.0 |
| bm25 | 4 | 0.0 | 0.0 | 0.021 | 0.25 | 0.0 |
| dense | 4 | 0.0 | 0.5 | 0.167 | 0.5 | 0.0 |
| hybrid | 4 | 0.25 | 0.5 | 0.375 | 0.5 | 0.5 |
| prism_t | 4 | 0.0 | 0.25 | 0.083 | 0.25 | 0.25 |
