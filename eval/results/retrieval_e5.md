# Retrieval evaluation

Ground-truth pairs: **750** · embedding model: `intfloat/e5-base-v2`

## Exact chunk match

A hit requires the one ~350-token passage the question was written from.

| Approach | HR@1 | HR@3 | HR@5 | HR@10 | MRR |
|---|---|---|---|---|---|
| keyword | 0.172 | 0.3173 | 0.384 | 0.4653 | 0.2608 |
| vector | 0.192 | 0.312 | 0.3507 | 0.3987 | 0.261 |
| hybrid | 0.2133 | 0.3813 | 0.464 | 0.556 | 0.3164 |
| hybrid+rerank | 0.336 | 0.5013 | 0.5507 | 0.6107 | 0.4293 |

Reference: a retriever with **perfect chapter localization** but no ability to tell that chapter's sub-chunks apart would score **HR@1 0.2221 · MRR 0.4621** here. Beating it means discriminating between siblings, not merely finding the right neighbourhood.

## Chapter match

A hit requires any sub-chunk of the right chapter. The gap against the table above is the sibling lottery, not a retrieval failure.

| Approach | HR@1 | HR@3 | HR@5 | HR@10 | MRR |
|---|---|---|---|---|---|
| keyword | 0.2533 | 0.392 | 0.4587 | 0.5413 | 0.3381 |
| vector | 0.2853 | 0.3773 | 0.408 | 0.4547 | 0.3379 |
| hybrid | 0.32 | 0.4747 | 0.5507 | 0.6387 | 0.4148 |
| hybrid+rerank | 0.4693 | 0.604 | 0.6427 | 0.6933 | 0.5441 |

**Winner by MRR: `hybrid+rerank`**
