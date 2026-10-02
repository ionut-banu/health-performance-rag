"""
Module 4: retrieval metrics.

Two families of pure function, no I/O, so both are trivially unit-testable:

  rank_of / rank_of_chapter   find a 1-based rank in a result list (None = not found)
  hit_rate / mrr              aggregate a list of those ranks into a score

Ranks are scored at two granularities. Exact chunk matching asks "did we find *the*
passage"; chapter matching asks "did we find the right neighbourhood". The gap between
them is the sibling lottery — a chapter is sub-chunked into ~4 overlapping windows that
all discuss the same material, so a retriever that nails the topic still has to pick the
right window to score under exact matching. See docs/evaluation.md.
"""


def hit_rate(ranks: list[int | None], k: int) -> float:
    """Fraction of queries whose relevant chunk appeared in the top-k."""
    if not ranks:
        return 0.0
    hits = sum(1 for r in ranks if r is not None and r <= k)
    return hits / len(ranks)


def mrr(ranks: list[int | None]) -> float:
    """Mean reciprocal rank: average of 1/rank (0 for misses)."""
    if not ranks:
        return 0.0
    return sum((1.0 / r) if r is not None else 0.0 for r in ranks) / len(ranks)


def rank_of(chunk_id: str, results: list[dict]) -> int | None:
    """
    1-based rank of the relevant chunk in the results, or None if absent.

    Matching is exact on the chunk id: ground truth targets one specific ~350-token
    passage, so retrieving a neighbouring passage from the same chapter is a miss.
    """
    for i, r in enumerate(results, 1):
        if r.get("id") == chunk_id:
            return i
    return None


def rank_of_chapter(parent_chunk_id: str, results: list[dict]) -> int | None:
    """
    1-based rank of the first result from the relevant chunk's parent chapter.

    The lenient counterpart to rank_of: any sub-chunk of the right chapter counts.
    A blank parent never matches — flatten() defaults a missing parent_chunk_id to "",
    so matching on it would score every such result as a hit.
    """
    if not parent_chunk_id:
        return None
    for i, r in enumerate(results, 1):
        if r.get("parent_chunk_id") == parent_chunk_id:
            return i
    return None
