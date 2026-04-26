"""Drop-in loader for opportunity JSON files with slug → real-URI resolution.

D's seed JSONs use `esco:<slug>` placeholders for human readability.
A's extractor produces real URIs like `http://data.europa.eu/esco/skill/...`.
This loader bridges the two: it loads the JSON and rewrites every slug in
`required_esco_skills` to its nearest real ESCO URI via embedding.

Window B integration (one-line change in feasibility.py):

    # before:
    raw = json.load(open(cfg.opportunities_path))
    opps = [Opportunity.model_validate(o) for o in raw]

    # after:
    from backend.core.opportunity_loader import load_opportunities
    opps = load_opportunities(country)

The returned objects are valid `Opportunity` Pydantic models with
`required_esco_skills` containing real URIs only (unresolvable slugs are
dropped, with a warning logged). The loader is cached per country.
"""

from __future__ import annotations

import json
import logging
from functools import lru_cache
from pathlib import Path

from backend.core.config_loader import load_country_config
from backend.core.esco_resolver import resolve_slugs_to_uris
from backend.core.schemas import CountrySlug, Opportunity

log = logging.getLogger(__name__)

REPO_ROOT = Path(__file__).resolve().parents[2]


@lru_cache(maxsize=4)
def load_opportunities(country: CountrySlug) -> list[Opportunity]:
    cfg = load_country_config(country)
    path = REPO_ROOT / cfg.opportunities_path
    if not path.exists():
        raise FileNotFoundError(f"opportunities file missing: {path}")

    with path.open() as f:
        raw = json.load(f)

    # Collect all slugs across all opportunities to resolve in one batch
    all_slugs: list[str] = []
    for o in raw:
        all_slugs.extend(o.get("required_esco_skills") or [])
    unique_slugs = list(dict.fromkeys(all_slugs))  # dedup, preserve order
    resolved = resolve_slugs_to_uris(unique_slugs)

    def _slug_to_text(s: str) -> str:
        """`esco:repair-mobile-devices` → `repair mobile devices`."""
        s = s[len("esco:") :] if s.startswith("esco:") else s
        if s.startswith(("http://", "https://")):
            return s  # already a URI; leave as-is
        return s.replace("-", " ").replace("_", " ").strip()

    out: list[Opportunity] = []
    dropped = 0
    for o in raw:
        slugs = o.get("required_esco_skills") or []
        real_uris: list[str] = []
        labels: list[str] = []
        for s in slugs:
            uri = resolved.get(s)
            label = _slug_to_text(s)
            if uri:
                real_uris.append(uri)
            else:
                dropped += 1
            # Always keep the human-readable label, even if URI didn't resolve —
            # feasibility uses these for semantic match (more robust than the
            # resolver's nearest-neighbor pick when the ideal ESCO entry is
            # missing from the compact snapshot).
            labels.append(label)
        o = {**o, "required_esco_skills": real_uris, "required_skill_labels": labels}
        try:
            out.append(Opportunity.model_validate(o))
        except Exception as e:  # noqa: BLE001
            log.warning("opportunity %s failed validation: %s", o.get("id"), e)

    log.info(
        "loaded %d opportunities for %s (resolved %d/%d slug refs, %d dropped)",
        len(out),
        country,
        len(unique_slugs) - sum(1 for u in resolved.values() if u is None),
        len(unique_slugs),
        dropped,
    )
    return out
