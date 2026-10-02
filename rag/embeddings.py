"""
Module 2: local text embeddings for vector search.

Uses a local sentence-transformers model so embedding the 35k chunks is free and
offline — answer generation stays on OpenAI. Vectors are L2-normalized so cosine
similarity is a dot product, which is what both vector backends expect.
"""
import numpy as np
from sentence_transformers import SentenceTransformer

EMBEDDING_MODEL = "multi-qa-MiniLM-L6-cos-v1"
EMBEDDING_DIM = 384

# (query prefix, passage prefix) per model.
#
# Modern retrieval models are asymmetric: the query and the passage are encoded under
# different prefixes so the model knows which side it is embedding. multi-qa-MiniLM was
# symmetric and took neither. Omitting them for BGE or E5 costs recall *silently* —
# nothing raises, the numbers are just worse — so every model in use is listed
# explicitly. An unlisted model gets no prefix, which is the safe default: a missing
# prefix is a smaller error than a wrong one.
_PREFIXES = {
    "BAAI/bge-base-en-v1.5": ("", ""),
    "intfloat/e5-base-v2": ("query: ", "passage: "),
    "multi-qa-MiniLM-L6-cos-v1": ("", ""),
}
QUERY_PREFIX, PASSAGE_PREFIX = _PREFIXES.get(EMBEDDING_MODEL, ("", ""))

# Reuse a single model across calls (first access downloads to the HF cache).
_model = None


def get_model() -> SentenceTransformer:
    global _model
    if _model is None:
        _model = SentenceTransformer(EMBEDDING_MODEL)
    return _model


def embed_texts(
    texts: list[str], batch_size: int = 64, show_progress: bool = True
) -> np.ndarray:
    """
    Embed a list of texts -> (len(texts), EMBEDDING_DIM) float32 array.

    Passage side of the asymmetric pair — see _PREFIXES. Use embed_query for queries;
    embedding a query through here would prefix it as a passage and lose accuracy.

    `show_progress` drives tqdm, which is useful in a terminal but renders as unreadable
    carriage-return spam in container logs — callers that print their own progress pass False.
    """
    return get_model().encode(
        [PASSAGE_PREFIX + t for t in texts] if PASSAGE_PREFIX else texts,
        batch_size=batch_size,
        normalize_embeddings=True,
        show_progress_bar=show_progress,
        convert_to_numpy=True,
    )


def embed_query(text: str) -> np.ndarray:
    """Embed a single query -> (EMBEDDING_DIM,) float32 array (query side of _PREFIXES)."""
    return get_model().encode(
        QUERY_PREFIX + text, normalize_embeddings=True, convert_to_numpy=True
    )


def doc_embed_text(flat: dict) -> str:
    """Text fed to the embedder for a chunk: title + chapter carry topical signal."""
    parts = [flat.get("title") or "", flat.get("chapter_title") or "", flat.get("text") or ""]
    return ". ".join(p for p in parts if p)
