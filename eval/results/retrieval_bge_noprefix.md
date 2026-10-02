# Retrieval evaluation

Ground-truth pairs: **750** · embedding model: `BAAI/bge-base-en-v1.5`

## Exact chunk match

A hit requires the one ~350-token passage the question was written from.

| Approach | HR@1 | HR@3 | HR@5 | HR@10 | MRR |
|---|---|---|---|---|---|
| keyword | 0.172 | 0.3173 | 0.384 | 0.4653 | 0.2608 |
| vector | 0.1933 | 0.352 | 0.3973 | 0.456 | 0.2824 |
| hybrid | 0.212 | 0.3853 | 0.4787 | 0.5787 | 0.3211 |
| hybrid+rerank | 0.344 | 0.512 | 0.5667 | 0.636 | 0.4416 |

Reference: a retriever with **perfect chapter localization** but no ability to tell that chapter's sub-chunks apart would score **HR@1 0.2221 · MRR 0.4621** here. Beating it means discriminating between siblings, not merely finding the right neighbourhood.

## Chapter match

A hit requires any sub-chunk of the right chapter. The gap against the table above is the sibling lottery, not a retrieval failure.

| Approach | HR@1 | HR@3 | HR@5 | HR@10 | MRR |
|---|---|---|---|---|---|
| keyword | 0.2533 | 0.392 | 0.4587 | 0.5413 | 0.3381 |
| vector | 0.3053 | 0.412 | 0.44 | 0.4973 | 0.3665 |
| hybrid | 0.3333 | 0.4813 | 0.5547 | 0.6413 | 0.4254 |
| hybrid+rerank | 0.464 | 0.608 | 0.64 | 0.6987 | 0.5436 |

**Winner by MRR: `hybrid+rerank`**
