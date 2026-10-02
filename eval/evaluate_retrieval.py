"""
Evaluate retrieval approaches against the ground-truth set.

For every ground-truth (question -> chunk_id) pair, retrieve the top-10 with each approach
and record the rank of the known-relevant chunk, then report hit-rate@k and MRR. This is the
"multiple approaches evaluated, best one used" evidence for the rubric.

    uv run eval/evaluate_retrieval.py                              # free approaches, all 750 pairs
    uv run eval/evaluate_retrieval.py --approaches hybrid,hybrid+rewrite --limit 250

`hybrid+rewrite` costs one LLM call per question, so it's excluded by default — run it
explicitly with --limit to control spend.
"""
import argparse
import json
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # repo root
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "rag"))

from retrieve import retrieve
from embeddings import EMBEDDING_MODEL
from metrics import hit_rate, mrr, rank_of, rank_of_chapter

GROUND_TRUTH_PATH = "eval/ground_truth.jsonl"
DOCUMENTS_PATH = "data/documents.jsonl"
RESULTS_DIR = "eval/results"
K_VALUES = [1, 3, 5, 10]
TOP_K = 10
SEED = 42

# label -> retrieve() kwargs.
# Every flag is pinned explicitly — never rely on retrieve()'s defaults here. Those defaults
# track whichever configuration currently wins, so an approach that omitted `rerank` would
# silently change meaning the moment the production default flipped, making old and new runs
# incomparable while still looking like valid numbers.
ALL_APPROACHES = {
    "keyword": {"method": "keyword", "rerank": False, "rewrite": False},
    "vector": {"method": "vector", "rerank": False, "rewrite": False},
    "hybrid": {"method": "hybrid", "rerank": False, "rewrite": False},
    "hybrid+rerank": {"method": "hybrid", "rerank": True, "rewrite": False},
    "hybrid+rewrite": {"method": "hybrid", "rerank": False, "rewrite": True},
    "hybrid+rerank+rewrite": {"method": "hybrid", "rerank": True, "rewrite": True},
}
# Everything except the one that makes an LLM call per question.
DEFAULT_APPROACHES = ["keyword", "vector", "hybrid", "hybrid+rerank"]


def summarize(ranks: list[int | None]) -> dict:
    row = {f"hr@{k}": round(hit_rate(ranks, k), 4) for k in K_VALUES}
    row["mrr"] = round(mrr(ranks), 4)
    row["n"] = len(ranks)
    return row


def load_chapter_map(path: str = DOCUMENTS_PATH) -> tuple[dict, dict]:
    """
    Read the corpus once for (chunk_id -> parent_chunk_id, parent_chunk_id -> sub-chunk count).

    Read from the corpus rather than parsed out of the id string: the id scheme is an
    ingestion detail, and deriving it here would silently rot if that scheme ever changed.
    """
    parent_of, chapter_size = {}, {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            doc = json.loads(line)
            parent = (doc.get("metadata") or {}).get("parent_chunk_id") or ""
            parent_of[doc["id"]] = parent
            chapter_size[parent] = chapter_size.get(parent, 0) + 1
    return parent_of, chapter_size


def sibling_reference(gt: list[dict], parent_of: dict, chapter_size: dict) -> dict:
    """
    Score a retriever with *perfect* chapter localization but no within-chapter skill.

    It finds the right chapter every time, then orders that chapter's k sub-chunks at
    random: HR@1 = 1/k and expected reciprocal rank = H_k / k. Averaged over the
    evaluated pairs, this is the score to beat before a retriever can be said to
    discriminate between siblings rather than merely find the neighbourhood.
    """
    hr1, rr = [], []
    for row in gt:
        k = chapter_size.get(parent_of.get(row["chunk_id"], ""), 0)
        if k:
            hr1.append(1.0 / k)
            rr.append(sum(1.0 / r for r in range(1, k + 1)) / k)
    if not rr:
        return {}
    return {"hr@1": round(sum(hr1) / len(hr1), 4), "mrr": round(sum(rr) / len(rr), 4)}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--approaches",
        default=",".join(DEFAULT_APPROACHES),
        help=f"Comma-separated. Available: {','.join(ALL_APPROACHES)}",
    )
    parser.add_argument("--limit", type=int, default=None, help="Evaluate on a random subsample.")
    parser.add_argument("--out", default="retrieval", help="Basename under eval/results/.")
    args = parser.parse_args()

    approaches = [a.strip() for a in args.approaches.split(",") if a.strip()]
    unknown = [a for a in approaches if a not in ALL_APPROACHES]
    if unknown:
        parser.error(f"Unknown approaches: {unknown}. Available: {list(ALL_APPROACHES)}")

    gt = [json.loads(l) for l in open(GROUND_TRUTH_PATH, encoding="utf-8") if l.strip()]
    if args.limit and args.limit < len(gt):
        gt = random.Random(SEED).sample(gt, args.limit)
    print(f"Evaluating {approaches} on {len(gt)} ground-truth pairs")

    parent_of, chapter_size = load_chapter_map()
    missing = [r["chunk_id"] for r in gt if r["chunk_id"] not in parent_of]
    if missing:
        parser.error(
            f"{len(missing)} ground-truth chunk ids are absent from {DOCUMENTS_PATH} "
            f"(e.g. {missing[0]}). The corpus was rebuilt without regenerating ground "
            f"truth — the two must match or every score is meaningless."
        )

    ranks = {a: [] for a in approaches}
    chapter_ranks = {a: [] for a in approaches}
    for i, row in enumerate(gt, 1):
        for a in approaches:
            results = retrieve(row["question"], num_results=TOP_K, **ALL_APPROACHES[a])
            ranks[a].append(rank_of(row["chunk_id"], results))
            chapter_ranks[a].append(rank_of_chapter(parent_of[row["chunk_id"]], results))
        if i % 50 == 0 or i == len(gt):
            print(f"  evaluated {i}/{len(gt)}")

    overall = {a: summarize(ranks[a]) for a in approaches}
    overall_chapter = {a: summarize(chapter_ranks[a]) for a in approaches}
    winner = max(approaches, key=lambda a: overall[a]["mrr"])

    results = {
        "ground_truth_pairs": len(gt),
        "embedding_model": EMBEDDING_MODEL,
        "approaches": approaches,
        "overall": overall,
        "overall_chapter": overall_chapter,
        "sibling_reference": sibling_reference(gt, parent_of, chapter_size),
        "winner_by_mrr": winner,
    }

    os.makedirs(RESULTS_DIR, exist_ok=True)
    with open(os.path.join(RESULTS_DIR, f"{args.out}.json"), "w") as f:
        json.dump(results, f, indent=2)
    _write_markdown(results, args.out)

    print(f"\nWinner by MRR: {winner}")
    for a in approaches:
        print(f"  {a:16s} exact {overall[a]['mrr']:.4f}  chapter {overall_chapter[a]['mrr']:.4f}")
    if ref := results["sibling_reference"]:
        print(f"  {'(chapter-perfect)':16s} exact {ref['mrr']:.4f}  <- score to beat")


def _table(results: dict, key: str) -> list[str]:
    lines = [
        "| Approach | HR@1 | HR@3 | HR@5 | HR@10 | MRR |",
        "|---|---|---|---|---|---|",
    ]
    for a in results["approaches"]:
        o = results[key][a]
        lines.append(f"| {a} | {o['hr@1']} | {o['hr@3']} | {o['hr@5']} | {o['hr@10']} | {o['mrr']} |")
    return lines


def _write_markdown(results: dict, out: str) -> None:
    ref = results.get("sibling_reference") or {}
    lines = [
        "# Retrieval evaluation",
        "",
        f"Ground-truth pairs: **{results['ground_truth_pairs']}** · "
        f"embedding model: `{results['embedding_model']}`",
        "",
        "## Exact chunk match",
        "",
        "A hit requires the one ~350-token passage the question was written from.",
        "",
        *_table(results, "overall"),
        "",
    ]
    if ref:
        lines += [
            f"Reference: a retriever with **perfect chapter localization** but no ability to "
            f"tell that chapter's sub-chunks apart would score **HR@1 {ref['hr@1']} · "
            f"MRR {ref['mrr']}** here. Beating it means discriminating between siblings, "
            f"not merely finding the right neighbourhood.",
            "",
        ]
    lines += [
        "## Chapter match",
        "",
        "A hit requires any sub-chunk of the right chapter. The gap against the table "
        "above is the sibling lottery, not a retrieval failure.",
        "",
        *_table(results, "overall_chapter"),
        "",
        f"**Winner by MRR: `{results['winner_by_mrr']}`**",
        "",
    ]
    with open(os.path.join(RESULTS_DIR, f"{out}.md"), "w") as f:
        f.write("\n".join(lines))


if __name__ == "__main__":
    main()
