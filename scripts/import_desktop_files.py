"""One-shot adapter — translates desktop-Claude's richer schema into our v0.1.

Desktop's files (dropped at repo root) use a more elaborate schema than the one
we locked in `backend/core/schemas.py` v0.1. Rather than schema-bump (which would
invalidate Windows B, C, and downstream code), this script down-converts the
desktop versions to the v0.1 shape, preserving the well-curated content
(wage floors, realism_notes, story arc) where possible.

Mappings:
  ghana.yaml / india_rural.yaml (root) → configs/{country}.yaml
    - country.{region, income_classification} dropped (kept in sidecar)
    - languages.expected_input → languages (flat list)
    - languages.ui_language    → ui_language (top-level)
    - data_sources.{wages, employment, automation_baseline} flattened to strings
    - opportunity_types validated against EmploymentType literal (renamed where needed)
    - narrative → sidecar configs/{country}.narrative.md (not in schema)

  opportunities_{country}.json (root) → backend/data/opportunities_{country}.json
    - top-level wrapper {opportunities: [...]} unwrapped to flat list (B's loader expects this)
    - country: 'GHA' → 'ghana', 'IND' → 'india_rural'
    - required_skills (labels) → required_esco_skills (resolver handles label→URI)
    - relevant_task_categories appended into source_note
    - realism_notes → source_note
    - employment_type validated against EmploymentType literal
"""

from __future__ import annotations

import json
import logging
from pathlib import Path

import yaml

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s :: %(message)s")
log = logging.getLogger(__name__)

REPO = Path(__file__).resolve().parents[1]
CONFIGS = REPO / "configs"
BACKEND_DATA = REPO / "backend/data"

# Country code (desktop) → slug (ours)
COUNTRY_CODE_TO_SLUG = {"GHA": "ghana", "IND": "india_rural"}

# Schema's EmploymentType literal — anything outside this we coerce or drop.
ALLOWED_EMPLOYMENT = {
    "informal_employment",
    "self_employment",
    "micro_enterprise",
    "training_pathway",
    "formal_employment",
    "gig",
}
EMPLOYMENT_ALIAS = {
    "apprenticeship": "training_pathway",
    "government_scheme": "training_pathway",
    "shg_microenterprise": "micro_enterprise",
    "shg": "micro_enterprise",
    "agriculture_owner": "self_employment",
    "agriculture_wage_labor": "informal_employment",
    "wage_labor": "informal_employment",
    "vendor": "self_employment",
    "informal": "informal_employment",
    "freelance": "gig",
    "platform_work": "gig",
    "tutoring": "self_employment",
}


def _coerce_employment(et: str) -> str:
    et_l = et.strip().lower().replace("-", "_").replace(" ", "_")
    if et_l in ALLOWED_EMPLOYMENT:
        return et_l
    if et_l in EMPLOYMENT_ALIAS:
        log.info("  employment_type %r → %r", et, EMPLOYMENT_ALIAS[et_l])
        return EMPLOYMENT_ALIAS[et_l]
    log.warning("  unknown employment_type %r — defaulting to informal_employment", et)
    return "informal_employment"


def _flatten_data_source(value, fallback: str) -> str:
    """Desktop nests data_sources.wages = {primary, series, year, url}. We need a string."""
    if isinstance(value, dict):
        primary = value.get("primary") or fallback
        series = value.get("series") or ""
        year = value.get("year") or ""
        return f"{primary}_{series}_{year}".strip("_") if series else f"{primary}_{year}".strip("_")
    if isinstance(value, str):
        return value
    return fallback


def adapt_yaml(slug: str) -> dict:
    src = REPO / f"{slug}.yaml"
    if not src.exists():
        raise SystemExit(f"missing source: {src}")
    raw = yaml.safe_load(src.read_text())

    country = raw.get("country", {})

    # Languages
    langs_block = raw.get("languages", {})
    if isinstance(langs_block, dict):
        flat_langs = list(langs_block.get("expected_input") or langs_block.get("languages") or ["en"])
        ui_lang = str(langs_block.get("ui_language") or "en")
    else:  # already flat
        flat_langs = list(langs_block or ["en"])
        ui_lang = str(raw.get("ui_language") or "en")

    # Data sources — flatten nested → strings
    ds = raw.get("data_sources", {}) or {}
    data_sources = {
        "wages": _flatten_data_source(ds.get("wages"), "ILOSTAT"),
        "employment": _flatten_data_source(ds.get("employment"), "ILOSTAT_EMP"),
        "automation_baseline": _flatten_data_source(ds.get("automation_baseline"), "FreyOsborne2017_US"),
    }

    # Opportunity types — coerce
    opp_types_raw = raw.get("opportunity_types", []) or []
    opp_types = []
    for t in opp_types_raw:
        coerced = _coerce_employment(str(t))
        if coerced not in opp_types:
            opp_types.append(coerced)
    if not opp_types:
        opp_types = ["informal_employment", "self_employment"]

    cfg = {
        "country": {
            "code": str(country.get("code", slug.upper())),
            "name": str(country.get("name", slug.title())),
            "display_name": str(country.get("display_name", country.get("name", slug.title()))),
        },
        "languages": flat_langs,
        "ui_language": ui_lang,
        "data_sources": data_sources,
        "automation_calibration": {
            "factor": float((raw.get("automation_calibration") or {}).get("factor", 0.85)),
            "rationale": str((raw.get("automation_calibration") or {}).get("rationale", "")),
        },
        "opportunity_types": opp_types,
        "credential_taxonomy": [
            {"id": str(c["id"]), "label": str(c["label"])}
            for c in (raw.get("credential_taxonomy") or [])
        ],
        "currency": {
            "code": str((raw.get("currency") or {}).get("code", "USD")),
            "symbol": str((raw.get("currency") or {}).get("symbol", "$")),
            # Desktop uses "1 USD = X LOCAL" (e.g. 13.5 GHS, 88 INR). Our schema
            # uses "1 LOCAL = X USD" (e.g. 0.074 USD/GHS). Detect direction by
            # magnitude — rates > 1 are inverted; rates < 1 are already in our form.
            "usd_rate": (
                1.0 / float((raw.get("currency") or {}).get("usd_rate", 1.0))
                if float((raw.get("currency") or {}).get("usd_rate", 1.0)) > 1.0
                else float((raw.get("currency") or {}).get("usd_rate", 1.0))
            ),
        },
        # Force our canonical path; desktop's value is pointed at `data/...` which doesn't exist in this repo.
        "opportunities_path": f"backend/data/opportunities_{slug}.json",
        "affordable_capital_local": float(raw.get("affordable_capital_local", 5000.0)),
    }

    # Sidecar: preserve narrative + dropped richness
    sidecar = {
        "country_extras": {
            "region": country.get("region"),
            "income_classification": country.get("income_classification"),
        },
        "narrative": raw.get("narrative"),
    }
    sidecar_path = CONFIGS / f"{slug}.narrative.md"
    if sidecar["narrative"]:
        sidecar_path.write_text(
            f"# {cfg['country']['display_name']} — narrative\n\n"
            f"Region: {sidecar['country_extras']['region']}\n"
            f"Income class: {sidecar['country_extras']['income_classification']}\n\n"
            f"---\n\n{sidecar['narrative']}\n"
        )
        log.info("wrote narrative sidecar → %s", sidecar_path)

    return cfg


def adapt_opportunities(slug: str) -> list[dict]:
    src = REPO / f"opportunities_{slug}.json"
    if not src.exists():
        raise SystemExit(f"missing source: {src}")
    raw = json.load(src.open())
    opps_in = raw["opportunities"] if isinstance(raw, dict) else raw

    out: list[dict] = []
    for o in opps_in:
        country_code = o.get("country", "")
        country_slug = COUNTRY_CODE_TO_SLUG.get(country_code, slug)

        et = _coerce_employment(str(o.get("employment_type", "informal_employment")))

        notes_parts = []
        if o.get("realism_notes"):
            notes_parts.append(str(o["realism_notes"]))
        if o.get("relevant_task_categories"):
            notes_parts.append("Task categories: " + ", ".join(o["relevant_task_categories"]))
        source_note = " · ".join(notes_parts) if notes_parts else None

        out.append(
            {
                "id": str(o["id"]),
                "country": country_slug,
                "title": str(o["title"]),
                "description": str(o["description"]),
                "sector": str(o.get("sector", "")),
                "isco_group": str(o["isco_group"]) if o.get("isco_group") else None,
                "required_esco_skills": list(o.get("required_skills") or o.get("required_esco_skills") or []),
                "wage_floor_local": float(o.get("wage_floor_local", 0)),
                "wage_currency": str(o.get("wage_currency", "")),
                "sector_growth_yoy_pct": (
                    float(o["sector_growth_yoy_pct"])
                    if o.get("sector_growth_yoy_pct") is not None
                    else None
                ),
                "employment_type": et,
                "capital_required_local": float(o.get("capital_required_local", 0)),
                "credential_required": (
                    o["credential_required"]
                    if o.get("credential_required") and o["credential_required"] != "none"
                    else None
                ),
                "source_note": source_note,
            }
        )
    return out


def validate_outputs() -> None:
    """Round-trip through Pydantic to catch shape errors early."""
    from backend.core.schemas import CountryConfig, Opportunity

    for slug in ("ghana", "india_rural"):
        cfg_path = CONFIGS / f"{slug}.yaml"
        cfg_data = yaml.safe_load(cfg_path.read_text())
        CountryConfig.model_validate(cfg_data)
        log.info("✓ %s validates as CountryConfig", cfg_path)

        opp_path = BACKEND_DATA / f"opportunities_{slug}.json"
        opps = json.load(opp_path.open())
        for o in opps:
            Opportunity.model_validate(o)
        log.info("✓ %s — %d opportunities validate", opp_path, len(opps))


def main() -> None:
    CONFIGS.mkdir(parents=True, exist_ok=True)
    BACKEND_DATA.mkdir(parents=True, exist_ok=True)

    for slug in ("ghana", "india_rural"):
        log.info("== adapting %s ==", slug)
        cfg = adapt_yaml(slug)
        out_yaml = CONFIGS / f"{slug}.yaml"
        out_yaml.write_text(yaml.safe_dump(cfg, sort_keys=False, allow_unicode=True))
        log.info("wrote %s", out_yaml)

        opps = adapt_opportunities(slug)
        out_json = BACKEND_DATA / f"opportunities_{slug}.json"
        out_json.write_text(json.dumps(opps, indent=2, ensure_ascii=False))
        log.info("wrote %s (%d opps)", out_json, len(opps))

    log.info("== validating ==")
    validate_outputs()
    log.info("✓ all good")


if __name__ == "__main__":
    main()
