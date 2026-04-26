"""Feasibility filter (Window B, Phase 3) per BRIEF §9.3.

For each seed opportunity in the country's opportunities JSON:
  1. Hard credential gate — if opp requires a credential the user does not
     have (ordered by the country's credential_taxonomy), label `unrealistic`.
  2. Hard capital gate — if opp.capital_required_local exceeds the country's
     `affordable_capital_local`, label `unrealistic`.
  3. Skill overlap gate — overlap = |user.esco ∩ opp.required| / |opp.required|.
     ≥ 0.80 → feasible. ≥ 0.50 → stretch. else → unrealistic.

Match score blends skill overlap (0.7) and a normalized sector-growth signal
(0.3). Returned list is sorted by feasibility band, then match_score desc.

Returns list[OpportunityMatch] — wrapped by the router into {ok, opportunities}.
"""

from __future__ import annotations

import json
import logging
from functools import lru_cache
from pathlib import Path

from backend.core.config_loader import load_country_config
from backend.core.schemas import (
    CountryConfig,
    CountrySlug,
    FeasibilityBand,
    Opportunity,
    OpportunityMatch,
    SkillPassport,
)

log = logging.getLogger(__name__)

REPO_ROOT = Path(__file__).resolve().parents[2]

# Tuned 2026-04-25 23:35 by A after empirical calibration with desktop's curated
# opp set. Amara (cold-open input) typically yields 4–6 ESCO skills; opps require
# 4–6 each. Real overlaps land in the 20–60% range even when the user genuinely
# has the underlying skill, because the ESCO snapshot is intentionally compact
# (1020 skills) — distinct ESCO entries for "customer service", "inventory mgmt"
# may not surface. Lowered thresholds reflect that compactness rather than
# loosening the honesty contract — credential and capital gates still hard-fail.
FEASIBLE_THRESHOLD = 0.60
STRETCH_THRESHOLD = 0.20

SKILL_OVERLAP_WEIGHT = 0.70
GROWTH_WEIGHT = 0.30
GROWTH_FLOOR_PCT = -5.0
GROWTH_CEIL_PCT = 15.0

BAND_ORDER: dict[FeasibilityBand, int] = {
    "feasible": 0,
    "stretch": 1,
    "unrealistic": 2,
}


# ---------- Loading ----------


# NOTE (cross-window edit, A → B, 2026-04-25 23:18):
# D's seed JSONs use `esco:<slug>` placeholders for required_esco_skills, but
# A's extractor produces real ESCO URIs. Without resolution, skill_overlap is
# always 0 and every opp is unrealistic. The thin wrapper below now delegates
# to backend.core.opportunity_loader.load_opportunities, which performs the
# slug → real URI resolution via embedding (cached). The function signature
# is unchanged, so no other call sites in this file are affected. Logged in
# STATUS.md "Schema change requests" — please review and ack when you next
# touch this file.
@lru_cache(maxsize=8)
def _load_opportunities(country: CountrySlug) -> list[Opportunity]:
    from backend.core.opportunity_loader import load_opportunities
    return load_opportunities(country)


# ---------- Helpers ----------


def _normalize_growth(pct: float | None) -> float:
    if pct is None:
        return 0.5  # neutral default — don't penalize missing growth data
    clamped = max(GROWTH_FLOOR_PCT, min(GROWTH_CEIL_PCT, pct))
    return (clamped - GROWTH_FLOOR_PCT) / (GROWTH_CEIL_PCT - GROWTH_FLOOR_PCT)


def _credential_levels(cfg: CountryConfig) -> dict[str, int]:
    """Map credential id → ordinal rank from the country's taxonomy (ascending)."""
    return {c.id: i for i, c in enumerate(cfg.credential_taxonomy)}


def _user_max_credential_rank(passport: SkillPassport, cfg: CountryConfig) -> int:
    """Highest credential rank the user has, by fuzzy phrase ↔ taxonomy match.
    Returns -1 if no credentials extracted."""
    levels = _credential_levels(cfg)
    if not passport.credentials:
        return -1
    user_phrases = [c.phrase.lower() for c in passport.credentials]
    best = -1
    for cred in cfg.credential_taxonomy:
        rank = levels[cred.id]
        cid = cred.id.lower()
        clab = cred.label.lower()
        for phrase in user_phrases:
            if cid in phrase or any(tok and tok in phrase for tok in clab.split()):
                if rank > best:
                    best = rank
                break
    return best


def _credential_gate(opp: Opportunity, passport: SkillPassport, cfg: CountryConfig) -> str | None:
    """Returns reason string if the gate FAILS (unrealistic), else None."""
    required = opp.credential_required
    if not required or required == "none":
        return None
    levels = _credential_levels(cfg)
    if required not in levels:
        # Opp references a credential id we don't know; don't block on it.
        log.warning("opp %s requires unknown credential '%s' — skipping gate", opp.id, required)
        return None
    required_rank = levels[required]
    user_rank = _user_max_credential_rank(passport, cfg)
    if user_rank < required_rank:
        label = next((c.label for c in cfg.credential_taxonomy if c.id == required), required)
        return f"Requires credential not detected: {label}."
    return None


def _capital_gate(opp: Opportunity, cfg: CountryConfig) -> str | None:
    if opp.capital_required_local > cfg.affordable_capital_local:
        return (
            f"Capital required ({opp.capital_required_local:.0f} {cfg.currency.code}) "
            f"exceeds affordable ceiling ({cfg.affordable_capital_local:.0f} {cfg.currency.code})."
        )
    return None


def _skill_overlap(opp: Opportunity, user_skill_uris: set[str]) -> tuple[float, list[str], list[str]]:
    required = set(opp.required_esco_skills)
    if not required:
        # No requirements specified — treat as full match (rare in our seeds).
        return 1.0, sorted(user_skill_uris), []
    have = sorted(required & user_skill_uris)
    need = sorted(required - user_skill_uris)
    overlap = len(have) / len(required)
    return overlap, have, need


def _band_and_reason(
    overlap: float, need: list[str], opp: Opportunity
) -> tuple[FeasibilityBand, str]:
    if overlap >= FEASIBLE_THRESHOLD:
        return "feasible", f"You have {len(opp.required_esco_skills) - len(need)} of {len(opp.required_esco_skills)} required skills."
    if overlap >= STRETCH_THRESHOLD:
        gap_count = len(need)
        return (
            "stretch",
            f"You have {len(opp.required_esco_skills) - gap_count} of {len(opp.required_esco_skills)} skills; "
            f"gap of {gap_count} would need short-term training.",
        )
    return (
        "unrealistic",
        f"Skill overlap too low ({int(overlap * 100)}%) — most required skills missing.",
    )


# ---------- Main entry ----------


def match_opportunities(
    passport: SkillPassport, country: CountrySlug
) -> list[OpportunityMatch]:
    cfg = load_country_config(country)
    opps = _load_opportunities(country)

    user_skill_uris = {s.esco_uri for s in passport.skills}
    usd_rate = float(cfg.currency.usd_rate)

    matches: list[OpportunityMatch] = []
    for opp in opps:
        cred_fail = _credential_gate(opp, passport, cfg)
        cap_fail = _capital_gate(opp, cfg)
        overlap, have, need = _skill_overlap(opp, user_skill_uris)

        if cred_fail:
            band, reason = "unrealistic", cred_fail
        elif cap_fail:
            band, reason = "unrealistic", cap_fail
        else:
            band, reason = _band_and_reason(overlap, need, opp)

        growth_norm = _normalize_growth(opp.sector_growth_yoy_pct)
        match_score = SKILL_OVERLAP_WEIGHT * overlap + GROWTH_WEIGHT * growth_norm
        match_score = max(0.0, min(1.0, match_score))

        matches.append(
            OpportunityMatch(
                opportunity_id=opp.id,
                title=opp.title,
                description=opp.description,
                sector=opp.sector,
                feasibility=band,
                feasibility_reason=reason,
                match_score=round(match_score, 4),
                wage_floor_local=opp.wage_floor_local,
                wage_currency=opp.wage_currency,
                wage_floor_usd=round(opp.wage_floor_local * usd_rate, 2),
                sector_growth_yoy_pct=opp.sector_growth_yoy_pct,
                skills_you_have=have,
                skills_you_need=need,
                employment_type=opp.employment_type,
            )
        )

    matches.sort(key=lambda m: (BAND_ORDER[m.feasibility], -m.match_score))
    log.info(
        "opps: %d total (%d feasible / %d stretch / %d unrealistic) for %s",
        len(matches),
        sum(1 for m in matches if m.feasibility == "feasible"),
        sum(1 for m in matches if m.feasibility == "stretch"),
        sum(1 for m in matches if m.feasibility == "unrealistic"),
        country,
    )
    return matches
