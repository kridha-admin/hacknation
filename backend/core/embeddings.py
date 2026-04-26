"""Sentence-transformers wrapper. Singleton model + simple cosine top-k."""

from __future__ import annotations

import logging
from functools import lru_cache
from pathlib import Path

import numpy as np

log = logging.getLogger(__name__)

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
EMBED_DIM = 384


@lru_cache(maxsize=1)
def get_model():
    from sentence_transformers import SentenceTransformer  # heavy import — lazy

    log.info("loading embedding model %s", MODEL_NAME)
    return SentenceTransformer(MODEL_NAME)


def embed_texts(texts: list[str]) -> np.ndarray:
    """Returns L2-normalized embeddings, shape (n, EMBED_DIM)."""
    model = get_model()
    vecs = model.encode(texts, normalize_embeddings=True, convert_to_numpy=True, show_progress_bar=False)
    return vecs.astype(np.float32)


def cosine_topk(query: np.ndarray, corpus: np.ndarray, k: int = 5) -> tuple[np.ndarray, np.ndarray]:
    """query: (d,) or (n, d). corpus: (m, d). Both must be L2-normalized.

    Returns (indices, scores), each shaped (n, k) where n = num queries.
    """
    if query.ndim == 1:
        query = query[None, :]
    sims = query @ corpus.T  # cosine since both normalized
    k = min(k, sims.shape[1])
    idx = np.argpartition(-sims, kth=k - 1, axis=1)[:, :k]
    # sort the k partition descending
    row_idx = np.arange(sims.shape[0])[:, None]
    top_scores = sims[row_idx, idx]
    order = np.argsort(-top_scores, axis=1)
    idx_sorted = idx[row_idx, order]
    scores_sorted = top_scores[row_idx, order]
    return idx_sorted, scores_sorted


def load_npy(path: Path | str) -> np.ndarray:
    return np.load(str(path))
