# Retrieval evaluation

Ground-truth pairs: **750** · embedding model: `BAAI/bge-base-en-v1.5`

## Exact chunk match

A hit requires the one ~350-token passage the question was written from.

| Approach | HR@1 | HR@3 | HR@5 | HR@10 | MRR |
|---|---|---|---|---|---|
| keyword | 0.172 | 0.3173 | 0.384 | 0.4653 | 0.2608 |
| vector | 0.1893 | 0.3173 | 0.3627 | 0.416 | 0.2625 |
| hybrid | 0.2253 | 0.3693 | 0.4533 | 0.5653 | 0.32 |
| hybrid+rerank | 0.34 | 0.5067 | 0.56 | 0.6187 | 0.436 |

Reference: a retriever with **perfect chapter localization** but no ability to tell that chapter's sub-chunks apart would score **HR@1 0.2221 · MRR 0.4621** here. Beating it means discriminating between siblings, not merely finding the right neighbourhood.

## Chapter match

A hit requires any sub-chunk of the right chapter. The gap against the table above is the sibling lottery, not a retrieval failure.

| Approach | HR@1 | HR@3 | HR@5 | HR@10 | MRR |
|---|---|---|---|---|---|
| keyword | 0.2533 | 0.392 | 0.4587 | 0.5413 | 0.3381 |
| vector | 0.2813 | 0.3773 | 0.408 | 0.452 | 0.3356 |
| hybrid | 0.3293 | 0.4533 | 0.5347 | 0.6307 | 0.4143 |
| hybrid+rerank | 0.4613 | 0.5987 | 0.6387 | 0.688 | 0.5384 |

**Winner by MRR: `hybrid+rerank`**
