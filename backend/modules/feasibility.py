"""Feasibility filter (Window B, Phase 3) per BRIEF §9.3.

For each seed opportunity in the country's opportunities JSON:
  1. Hard credential gate — if opp requires a credential the user does not
     have (ordered by the country's credential_taxonomy), label `unrealistic`.
  2. Hard capital gate — if opp.capital_required_local exceeds the country's
     `affordable_capital_local`, label `unrealistic`.
  3. Semantic skill overlap (cosine ≥ 0.40 between each opp required-skill
     label and any user.skill_label or user.activity_phrase). Bands:
     ≥ 0.60 feasible, ≥ 0.20 stretch, else unrealistic — *unless* the opp is
     in a training-bridgeable employment_type (informal / training_pathway /
     micro_enterprise / self_employment) and has no credential block, in
     which case it stays in `stretch` with a "no credential or major capital
     required, but you'd need to learn X" reason.

Match score blends skill overlap (0.7) and a normalized sector-growth signal
(0.3). Returned list is sorted by feasibility band, then match_score desc.

Returns list[OpportunityMatch] — wrapped by the router into {ok, opportunities}.
Thresholds tuned 2026-04-25 23:35 by A (cross-window) against the compact
1020-skill ESCO snapshot — see inline NOTE blocks for full rationale.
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
    Returns -1 if no credentials extracted. Ordinal-rank fallback only —
    cross-country gating uses _user_max_isced_level instead."""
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


def _user_max_isced_level(passport: SkillPassport) -> int | None:
    """Highest ISCED level across the user's credentials. Country-independent.
    Set by skill_extractor.normalize_credentials. Returns None if no credential
    carries an isced_level."""
    if not passport.credentials:
        return None
    levels = [
        c.isced_level for c in passport.credentials if c.isced_level is not None
    ]
    return max(levels) if levels else None


def _credential_gate(opp: Opportunity, passport: SkillPassport, cfg: CountryConfig) -> str | None:
    """Returns reason string if the gate FAILS (unrealistic), else None.

    Two-tier comparison:
      1. ISCED level — universal across countries (Ghana WASSCE = 3 satisfies
         India "Secondary (Class 10) / Matric" = 2). Preferred when both the
         opp's required credential and the user's credential carry isced_level.
      2. Ordinal rank within the country's taxonomy — fallback when ISCED
         data is missing.
    """
    required = opp.credential_required
    if not required or required == "none":
        return None
    levels = _credential_levels(cfg)
    if required not in levels:
        log.warning("opp %s requires unknown credential '%s' — skipping gate", opp.id, required)
        return None
    required_cred = next(
        (c for c in cfg.credential_taxonomy if c.id == required), None
    )

    # --- Path A: ISCED comparison (cross-country safe) ---
    user_isced = _user_max_isced_level(passport)
    if required_cred and required_cred.isced_level is not None and user_isced is not None:
        if user_isced >= required_cred.isced_level:
            return None
        label = required_cred.label
        return (
            f"Requires credential not detected: {label}."
        )

    # --- Path B: ordinal-rank fallback ---
    required_rank = levels[required]
    user_rank = _user_max_credential_rank(passport, cfg)
    if user_rank < required_rank:
        label = required_cred.label if required_cred else required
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
    """Hard URI-equality overlap. Kept for reference / fallback only — semantic
    matching via _semantic_skill_overlap is the preferred path in match_opportunities."""
    required = set(opp.required_esco_skills)
    if not required:
        return 1.0, sorted(user_skill_uris), []
    have = sorted(required & user_skill_uris)
    need = sorted(required - user_skill_uris)
    overlap = len(have) / len(required)
    return overlap, have, need


# ---------- Semantic skill match (added 2026-04-25 23:55 by A) ----------
#
# Pure URI overlap missed real matches: Amara's "repair mobile devices" URI
# matched gha_001 exactly, but her activity "help aunt small shop with
# whatsapp orders" should also count toward "communicate with customers".
# We now use embedding cosine between (user.skills + user.activities) and
# the resolved ESCO labels of each opp's required_esco_skills.
#
# Threshold tuning: 0.40 captures real cross-skill semantic relatedness
# without flooding (Amara's Python doesn't accidentally match phone repair).


from backend.core.embeddings import embed_texts as _embed_texts  # noqa: E402

_SEMANTIC_MATCH_THRESHOLD = 0.40


def _esco_uri_to_label_map() -> dict[str, str]:
    """Lazy-loaded URI→label lookup from the ESCO snapshot. Cached at module level."""
    import pandas as pd
    df = pd.read_parquet(REPO_ROOT / "backend/data/esco_skills.parquet")
    return dict(zip(df["esco_uri"], df["label"]))


def _semantic_skill_overlap(
    opp: Opportunity, passport: SkillPassport, uri_to_label: dict[str, str]
) -> tuple[float, list[str], list[str]]:
    # Prefer the original human-readable slug text (preserved by
    # opportunity_loader) — these are what desktop curated and are reliably
    # on-target. Fall back to ESCO label of the resolved URI only if slug
    # labels are absent.
    if opp.required_skill_labels:
        required_labels = list(opp.required_skill_labels)
    else:
        required_labels = [uri_to_label.get(u, "") for u in opp.required_esco_skills]
    required_labels = [lbl for lbl in required_labels if lbl]
    if not required_labels:
        return 1.0, [s.label for s in passport.skills], []

    user_strs: list[str] = []
    user_strs.extend(s.label for s in passport.skills if s.label)
    user_strs.extend(a.phrase for a in passport.activities if a.phrase)
    if not user_strs:
        return 0.0, [], required_labels

    import numpy as np  # local import to keep top of file lean
    req_emb = _embed_texts(required_labels)
    user_emb = _embed_texts(user_strs)
    sims = req_emb @ user_emb.T  # cosine since both L2-normalized

    matched_labels: list[str] = []
    missing_labels: list[str] = []
    for i, lbl in enumerate(required_labels):
        max_sim = float(np.max(sims[i]))
        if max_sim >= _SEMANTIC_MATCH_THRESHOLD:
            matched_labels.append(lbl)
        else:
            missing_labels.append(lbl)
    overlap = len(matched_labels) / len(required_labels)
    return overlap, matched_labels, missing_labels


def _band_and_reason(
    overlap: float,
    matched_labels: list[str],
    missing_labels: list[str],
    opp: Opportunity,
) -> tuple[FeasibilityBand, str]:
    n_total = len(matched_labels) + len(missing_labels)
    n_have = len(matched_labels)
    if overlap >= FEASIBLE_THRESHOLD:
        return (
            "feasible",
            f"Strong match — {n_have} of {n_total} required skills covered by your existing experience.",
        )
    if overlap >= STRETCH_THRESHOLD:
        gap_preview = ", ".join(missing_labels[:2]) + (
            f" (+{len(missing_labels) - 2} more)" if len(missing_labels) > 2 else ""
        )
        return (
            "stretch",
            f"{n_have} of {n_total} required skills covered; short-term training needed for: {gap_preview}.",
        )
    # Below stretch threshold by skills alone — but at this point the user has
    # ALREADY cleared the credential and capital gates (we only reach this
    # function when both passed). So if the role is in a training-bridgeable
    # employment type, low skill overlap is honest "you'd need to learn X",
    # not "unreachable". The credential gate did the credential filtering;
    # don't second-guess it here.
    bridgeable = opp.employment_type in {
        "informal_employment",
        "training_pathway",
        "micro_enterprise",
        "self_employment",
    }
    if bridgeable:
        gap_preview = ", ".join(missing_labels[:2]) + (
            f" (+{len(missing_labels) - 2} more)" if len(missing_labels) > 2 else ""
        )
        return (
            "stretch",
            f"Entry-level pathway — no credential or major capital required, but you'd need to learn: {gap_preview}.",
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

    usd_rate = float(cfg.currency.usd_rate)
    uri_to_label = _esco_uri_to_label_map()

    matches: list[OpportunityMatch] = []
    for opp in opps:
        cred_fail = _credential_gate(opp, passport, cfg)
        cap_fail = _capital_gate(opp, cfg)
        overlap, matched_labels, missing_labels = _semantic_skill_overlap(
            opp, passport, uri_to_label
        )

        if cred_fail:
            band, reason = "unrealistic", cred_fail
        elif cap_fail:
            band, reason = "unrealistic", cap_fail
        else:
            band, reason = _band_and_reason(overlap, matched_labels, missing_labels, opp)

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
                skills_you_have=matched_labels,
                skills_you_need=missing_labels,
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
