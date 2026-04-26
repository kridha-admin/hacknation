"""Resolve opportunity-side ESCO slugs to canonical ESCO URIs.

D's seed opportunities use human-readable placeholders like
`esco:repair-mobile-devices` for clarity. The extractor produces real URIs
like `http://data.europa.eu/esco/skill/55cd5608-...`. Without resolution,
skill_overlap on opportunities is always 0.

This module performs a one-time resolution: each slug is matched to the
nearest ESCO skill in our snapshot via embedding, and the result is cached.

Usage (Window B in `feasibility.py`):

    from backend.core.esco_resolver import resolve_slugs_to_uris

    resolved = resolve_slugs_to_uris(opp.required_esco_skills)
    required_uris = [resolved[s] for s in opp.required_esco_skills if resolved[s]]

`resolve_slugs_to_uris` accepts a list and returns a dict keyed by the
original slug. Slugs that already look like real URIs (start with http) are
passed through unchanged.
"""

from __future__ import annotations

import logging
import re
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

from backend.core.embeddings import cosine_topk, embed_texts, load_npy

log = logging.getLogger(__name__)

DATA = Path(__file__).resolve().parents[1] / "data"
ESCO_PARQUET = DATA / "esco_skills.parquet"
ESCO_EMB = DATA / "esco_skills_emb.npy"

# Confidence threshold below which we report a slug as unresolvable.
# 0.45 is empirically just above noise on MiniLM cosine for this domain.
MIN_RESOLUTION_SCORE = 0.45


def _slug_to_query(slug: str) -> str:
    """`esco:repair-mobile-devices` → `repair mobile devices`."""
    s = slug
    if s.startswith("esco:"):
        s = s[len("esco:") :]
    s = re.sub(r"[-_]+", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def _is_real_uri(s: str) -> bool:
    return s.startswith("http://") or s.startswith("https://")


@lru_cache(maxsize=1)
def _esco_index() -> tuple[pd.DataFrame, np.ndarray]:
    if not ESCO_PARQUET.exists() or not ESCO_EMB.exists():
        raise FileNotFoundError(
            "ESCO precompute outputs missing — run scripts/precompute_esco.py"
        )
    df = pd.read_parquet(ESCO_PARQUET)
    emb = load_npy(ESCO_EMB)
    return df, emb


@lru_cache(maxsize=1024)
def _resolve_one(query: str) -> tuple[str | None, float]:
    df, emb = _esco_index()
    qvec = embed_texts([query])
    idx, scores = cosine_topk(qvec, emb, k=1)
    score = float(scores[0, 0])
    if score < MIN_RESOLUTION_SCORE:
        return None, score
    uri = str(df.iloc[int(idx[0, 0])]["esco_uri"])
    return uri, score


def resolve_slugs_to_uris(slugs: list[str]) -> dict[str, str | None]:
    """Returns a dict mapping each slug to a real ESCO URI (or None if unresolvable).

    Real URIs in the input are returned unchanged — caller can pass mixed lists.
    """
    out: dict[str, str | None] = {}
    for s in slugs:
        if _is_real_uri(s):
            out[s] = s
            continue
        q = _slug_to_query(s)
        if not q:
            out[s] = None
            continue
        uri, score = _resolve_one(q)
        out[s] = uri
        if uri is None:
            log.warning("could not resolve slug %r (best score %.2f)", s, score)
        else:
            log.debug("resolved %r → %s (score %.2f)", s, uri, score)
    return out


def stats() -> dict:
    """Diagnostic — used by /health or a script."""
    df, _ = _esco_index()
    return {"esco_skills": len(df), "min_resolution_score": MIN_RESOLUTION_SCORE}
