# Retrieval evaluation

Ground-truth pairs: **750** · embedding model: `multi-qa-MiniLM-L6-cos-v1`

## Exact chunk match

A hit requires the one ~350-token passage the question was written from.

| Approach | HR@1 | HR@3 | HR@5 | HR@10 | MRR |
|---|---|---|---|---|---|
| keyword | 0.172 | 0.3173 | 0.384 | 0.4653 | 0.2608 |
| vector | 0.184 | 0.316 | 0.3747 | 0.4413 | 0.2626 |
| hybrid | 0.224 | 0.396 | 0.4827 | 0.5747 | 0.3308 |
| hybrid+rerank | 0.3307 | 0.508 | 0.5547 | 0.612 | 0.4286 |

Reference: a retriever with **perfect chapter localization** but no ability to tell that chapter's sub-chunks apart would score **HR@1 0.2221 · MRR 0.4621** here. Beating it means discriminating between siblings, not merely finding the right neighbourhood.

## Chapter match

A hit requires any sub-chunk of the right chapter. The gap against the table above is the sibling lottery, not a retrieval failure.

| Approach | HR@1 | HR@3 | HR@5 | HR@10 | MRR |
|---|---|---|---|---|---|
| keyword | 0.2533 | 0.392 | 0.4587 | 0.5413 | 0.3381 |
| vector | 0.2827 | 0.3973 | 0.452 | 0.5133 | 0.3544 |
| hybrid | 0.3387 | 0.4987 | 0.564 | 0.6573 | 0.4363 |
| hybrid+rerank | 0.4493 | 0.6013 | 0.6333 | 0.688 | 0.5323 |

**Winner by MRR: `hybrid+rerank`**
