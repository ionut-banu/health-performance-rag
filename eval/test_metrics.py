"""Unit tests for the pure retrieval metrics.

Run with pytest if installed (`uv run python -m pytest eval/ -q`), or standalone
with no dependencies: `uv run eval/test_metrics.py`.
"""
from metrics import hit_rate, mrr, rank_of, rank_of_chapter

RANKS = [1, 2, None, 5]  # relevant chunk found at rank 1, 2, missed, and 5


def test_hit_rate_at_k():
    assert hit_rate(RANKS, 1) == 0.25   # only the rank-1 hit
    assert hit_rate(RANKS, 3) == 0.50   # ranks 1 and 2
    assert hit_rate(RANKS, 5) == 0.75   # ranks 1, 2, 5
    assert hit_rate(RANKS, 10) == 0.75  # None never counts


def test_mrr():
    # (1/1 + 1/2 + 0 + 1/5) / 4 = 1.7 / 4
    assert abs(mrr(RANKS) - 0.425) < 1e-9


def test_empty():
    assert hit_rate([], 5) == 0.0
    assert mrr([]) == 0.0


def test_all_missed():
    assert hit_rate([None, None], 10) == 0.0
    assert mrr([None, None]) == 0.0


# Retrieved results, in rank order. Two sub-chunks of chapter "s_v_1" appear before
# the one the ground truth actually targets — the sibling case the chapter-level
# metric exists to measure.
RESULTS = [
    {"id": "s_v_1_0", "parent_chunk_id": "s_v_1"},
    {"id": "s_v_9_2", "parent_chunk_id": "s_v_9"},
    {"id": "s_v_1_3", "parent_chunk_id": "s_v_1"},
]


def test_rank_of_exact():
    assert rank_of("s_v_1_0", RESULTS) == 1
    assert rank_of("s_v_1_3", RESULTS) == 3
    assert rank_of("s_v_4_0", RESULTS) is None


def test_rank_of_chapter_finds_first_sibling():
    # Target is at rank 3, but a sibling from the same chapter sits at rank 1.
    assert rank_of("s_v_1_3", RESULTS) == 3
    assert rank_of_chapter("s_v_1", RESULTS) == 1


def test_rank_of_chapter_missing():
    assert rank_of_chapter("s_v_7", RESULTS) is None


def test_rank_of_chapter_ignores_blank_parents():
    # flatten() defaults an absent parent_chunk_id to "" — that must never match.
    assert rank_of_chapter("", [{"id": "x", "parent_chunk_id": ""}]) is None


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print(f"ok  {name}")
    print("all metrics tests passed")
