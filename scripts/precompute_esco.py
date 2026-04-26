"""Precompute a curated ESCO skills snapshot for LMIC-relevant occupations.

Strategy:
- ESCO publishes a public REST search API with no auth required:
  https://ec.europa.eu/esco/api/search?language=en&type=skill&text=...
- We query ~80 LMIC-relevant terms, dedup by URI, save the union as our
  taxonomy snapshot. This produces ~400–800 real ESCO skills with real URIs.
- This runs ONCE; results are committed to git. No live API calls at demo time.

Outputs:
- backend/data/esco_skills.parquet  (uri, label, description, alt_labels, isco_groups)
- backend/data/esco_skills_emb.npy  (n × 384, MiniLM embeddings)
"""

from __future__ import annotations

import logging
import time
from pathlib import Path

import httpx
import numpy as np
import pandas as pd

from backend.core.embeddings import embed_texts

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s :: %(message)s")
log = logging.getLogger(__name__)

DATA = Path(__file__).resolve().parents[1] / "backend/data"
PARQUET_OUT = DATA / "esco_skills.parquet"
EMB_OUT = DATA / "esco_skills_emb.npy"

ESCO_SEARCH = "https://ec.europa.eu/esco/api/search"
ESCO_RESOURCE = "https://ec.europa.eu/esco/api/resource/skill"

QUERIES = [
    # phone / electronics repair
    "mobile phone repair", "electronics repair", "soldering", "circuit board diagnostics",
    "screen replacement", "battery replacement", "firmware flashing",
    # retail & customer service
    "retail sales", "customer service", "cash handling", "point of sale", "stock display",
    "inventory management", "merchandising", "complaint handling",
    # mobile money / financial
    "mobile money", "agent banking", "cash float reconciliation", "KYC verification",
    "microfinance", "bookkeeping", "invoicing",
    # tailoring / garment
    "tailoring", "sewing", "garment cutting", "pattern making", "alterations",
    "hand stitching", "overlock machine",
    # agriculture
    "crop cultivation", "harvesting", "livestock care", "irrigation", "fertilizer application",
    "post-harvest handling", "agricultural marketing", "pesticide application",
    # food prep & hospitality
    "food preparation", "cooking", "food safety", "menu planning", "waiting tables",
    "barista", "kitchen management",
    # transport & logistics
    "motorcycle riding", "delivery driving", "route planning", "vehicle maintenance",
    "ride-hailing", "parcel delivery", "warehouse operations",
    # construction & trades
    "bricklaying", "carpentry", "electrical wiring", "plumbing", "drywall installation",
    "concrete pouring", "blueprint reading",
    # light manufacturing
    "assembly line work", "quality inspection", "packaging", "machine operation",
    # personal services / beauty
    "hair styling", "makeup application", "skincare treatment", "salon management",
    # admin
    "filing", "data entry", "appointment scheduling", "reception",
    "document formatting", "office administration",
    # teaching & childcare
    "tutoring", "early childhood education", "literacy teaching", "lesson planning",
    "child supervision",
    # digital / web
    "social media management", "content creation", "video editing", "photo editing",
    "digital marketing", "web design", "Python programming", "JavaScript programming",
    "spreadsheet skills", "data labeling", "translation", "transcription",
    "search engine optimisation", "remote technical support",
    # cleaning & manual
    "cleaning", "laundry", "waste collection",
    # healthcare auxiliary
    "patient vital signs measurement", "instrument sterilisation", "community health outreach",
    "first aid",
    # security
    "security patrol", "access control",
    # business / micro-enterprise
    "pricing strategy", "negotiation", "supplier management", "team supervision",
    "conflict resolution", "business planning", "record keeping",
    # languages
    "multilingual communication", "interpreting",
    # generic transferable
    "problem solving", "time management", "active listening", "teamwork",
    "verbal communication", "written communication",
]


def fetch_query(client: httpx.Client, q: str, limit: int = 10) -> list[dict]:
    """Hit ESCO search API. Returns list of {uri, title, description}."""
    try:
        r = client.get(
            ESCO_SEARCH,
            params={"language": "en", "type": "skill", "text": q, "limit": limit},
            timeout=20.0,
        )
        r.raise_for_status()
        data = r.json()
    except Exception as e:  # noqa: BLE001
        log.warning("query failed %r: %s", q, e)
        return []

    results = (data.get("_embedded") or {}).get("results") or []
    out = []
    for item in results:
        uri = item.get("uri") or item.get("href") or item.get("_links", {}).get("self", {}).get(
            "href"
        )
        title = item.get("title") or item.get("preferredLabel") or item.get("label")
        desc = item.get("description")
        if isinstance(desc, dict):  # ESCO sometimes wraps description in language dict
            desc = (desc.get("en") or {}).get("literal") or desc.get("en-us") or ""
        if uri and title:
            out.append({"uri": uri, "label": title, "description": (desc or "").strip()})
    return out


def fetch_skill_detail(client: httpx.Client, uri: str) -> dict:
    """Fetch alt_labels + ISCO context for a specific URI when we want richer text."""
    try:
        r = client.get(ESCO_RESOURCE, params={"uri": uri, "language": "en"}, timeout=20.0)
        r.raise_for_status()
        data = r.json()
    except Exception as e:  # noqa: BLE001
        log.debug("detail fetch failed %s: %s", uri, e)
        return {"alt_labels": [], "isco_groups": [], "description_full": ""}

    alt_labels: list[str] = []
    alt = data.get("alternativeLabel") or {}
    if isinstance(alt, dict):
        for lst in alt.values():
            if isinstance(lst, list):
                alt_labels.extend(s for s in lst if isinstance(s, str))
    desc = data.get("description") or {}
    description_full = ""
    if isinstance(desc, dict):
        description_full = (desc.get("en") or {}).get("literal") or ""
    # ISCO groups: deferred — not always cleanly returned via this endpoint;
    # leaving as empty list to keep precompute fast. Acceptable for MVP.
    return {
        "alt_labels": alt_labels[:5],
        "isco_groups": [],
        "description_full": description_full,
    }


def main() -> None:
    DATA.mkdir(parents=True, exist_ok=True)
    skills: dict[str, dict] = {}

    with httpx.Client(follow_redirects=True, headers={"User-Agent": "unmapped/0.1"}) as client:
        for i, q in enumerate(QUERIES):
            results = fetch_query(client, q, limit=10)
            for r in results:
                uri = r["uri"]
                if uri in skills:
                    continue
                skills[uri] = {
                    "uri": uri,
                    "label": r["label"],
                    "description": r["description"],
                    "alt_labels": [],
                    "isco_groups": [],
                    "source_query": q,
                }
            log.info("[%d/%d] %r → %d total unique", i + 1, len(QUERIES), q, len(skills))
            time.sleep(0.05)  # be polite

        # Enrich a sample with alt_labels (top 200 for embedding context)
        items = list(skills.values())
        log.info("enriching %d skills with alt-labels", min(200, len(items)))
        for i, s in enumerate(items[:200]):
            detail = fetch_skill_detail(client, s["uri"])
            s["alt_labels"] = detail["alt_labels"]
            if detail["description_full"] and len(detail["description_full"]) > len(s["description"]):
                s["description"] = detail["description_full"]
            if i % 25 == 0:
                log.info("  enriched %d / %d", i, min(200, len(items)))
            time.sleep(0.03)

    if not skills:
        raise SystemExit(
            "ESCO API returned no results — check network. Re-run scripts/precompute_esco.py."
        )

    df = pd.DataFrame(list(skills.values()))
    df["esco_uri"] = df["uri"]
    df = df[["esco_uri", "label", "description", "alt_labels", "isco_groups", "source_query"]]
    df.to_parquet(PARQUET_OUT, index=False)
    log.info("wrote %s (%d skills)", PARQUET_OUT, len(df))

    log.info("embedding %d skills with MiniLM", len(df))

    def _text_for(row: pd.Series) -> str:
        parts = [row["label"]]
        if row["description"]:
            parts.append(row["description"])
        if row["alt_labels"]:
            parts.append(" / ".join(row["alt_labels"]))
        return ". ".join(parts)

    texts = [_text_for(row) for _, row in df.iterrows()]
    embeddings = embed_texts(texts)
    np.save(EMB_OUT, embeddings)
    log.info("wrote %s shape=%s", EMB_OUT, embeddings.shape)


if __name__ == "__main__":
    main()
