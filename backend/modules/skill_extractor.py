"""Skill extractor — text → SkillPassport with evidence-cited ESCO skills.

Phase 1 deliverable. Two-pass design (BRIEF §9.1):

Pass 1 — Claude extracts phrases (skills, activities, credentials, languages)
         from messy free-text, each with a verbatim evidence quote + char span.

Pass 2 — For each "skill" or "activity" phrase, embed → top-K ESCO candidates,
         then ask Claude (batched in ONE call) to pick the best ESCO match
         per phrase or "none". Confidence is taken from the model.

Uncertainty buckets are derived from the confidence distribution and the set
of phrases Claude refused to map.
"""

from __future__ import annotations

import hashlib
import json
import logging
from datetime import UTC, datetime
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

from backend.core.claude_client import claude_json
from backend.core.embeddings import cosine_topk, embed_texts, load_npy
from backend.core.schemas import (
    EvidenceSpan,
    ExtractedPhrase,
    Skill,
    SkillPassport,
    Uncertainty,
)

log = logging.getLogger(__name__)

DATA = Path(__file__).resolve().parents[1] / "data"
ESCO_PARQUET = DATA / "esco_skills.parquet"
ESCO_EMB = DATA / "esco_skills_emb.npy"


# ---------- ESCO loader (cached) ----------


@lru_cache(maxsize=1)
def _load_esco() -> tuple[pd.DataFrame, np.ndarray]:
    if not ESCO_PARQUET.exists() or not ESCO_EMB.exists():
        raise FileNotFoundError(
            "ESCO precompute outputs missing — run scripts/precompute_esco.py "
            f"to populate {ESCO_PARQUET} and {ESCO_EMB}"
        )
    df = pd.read_parquet(ESCO_PARQUET)
    emb = load_npy(ESCO_EMB)
    log.info("ESCO loaded: %d skills, embeddings shape=%s", len(df), emb.shape)
    return df, emb


# ---------- Pass 1: phrase extraction ----------

PASS1_SYSTEM = """You extract skill phrases, activities, credentials, and languages from informal life-experience text written by youth in low- and middle-income countries. Input may be broken English, mixed-language, fragmented bullets, or voice-transcribed.

Extract aggressively but cleanly:
- "skill": a transferable competency the user has (e.g. "phone repair", "negotiation")
- "activity": a concrete thing the user does or has done (e.g. "fix phone screens", "help aunt's shop on whatsapp")
- "credential": education or certification (e.g. "secondary school certificate", "high school diploma")
- "language": a language they speak (e.g. "Twi", "English", "French")

For each item, return the EXACT quote that appears verbatim in the input, and the [start, end) character offsets in the input.

CRITICAL RULES:
- evidence_quote MUST appear character-for-character somewhere in the input. Do not paraphrase.
- spans must point to that exact substring. Use 0-indexed [start, end).
- Skip generic filler ("hi", "ok"). Skip emotions / opinions.
- Prefer activities over abstract skill nouns when the user describes a concrete action.

Respond with JSON only, in this exact shape:
{"items": [{"type": "...", "phrase": "...", "evidence_quote": "...", "span": [start, end]}]}"""

PASS1_USER_TEMPLATE = """Input text:
<<<
{text}
>>>

Extract phrases now."""


def _validate_span(text: str, quote: str, span: list[int] | tuple[int, int]) -> tuple[int, int]:
    """Snap span to verifiable position. If quote not at span, search for it."""
    s, e = int(span[0]), int(span[1])
    if 0 <= s <= e <= len(text) and text[s:e] == quote:
        return (s, e)
    idx = text.find(quote)
    if idx >= 0:
        return (idx, idx + len(quote))
    # last resort: case-insensitive
    idx = text.lower().find(quote.lower())
    if idx >= 0:
        return (idx, idx + len(quote))
    return (s, e)  # leave as-is; UI may show with caveat


def pass1_extract_phrases(text: str) -> list[ExtractedPhrase]:
    raw = claude_json(
        system=PASS1_SYSTEM,
        user=PASS1_USER_TEMPLATE.format(text=text),
        max_tokens=2000,
    )
    items_raw = raw.get("items") if isinstance(raw, dict) else raw
    if not isinstance(items_raw, list):
        log.warning("pass1: unexpected shape, got %r", type(items_raw))
        return []

    out: list[ExtractedPhrase] = []
    for it in items_raw:
        try:
            quote = it["evidence_quote"]
            span = _validate_span(text, quote, it["span"])
            out.append(
                ExtractedPhrase(
                    type=it["type"],
                    phrase=it["phrase"],
                    evidence_quote=quote,
                    span=span,
                )
            )
        except (KeyError, ValueError, TypeError) as e:  # noqa: BLE001
            log.warning("pass1: dropping malformed item %r: %s", it, e)
    return out


# ---------- Pass 2: ESCO disambiguation (batched) ----------

PASS2_SYSTEM = """You disambiguate user-extracted skill phrases against the ESCO taxonomy.

For each input phrase you'll see up to 5 candidate ESCO skills (uri + label + description). Pick the BEST match for the phrase, or return null if none of the candidates is a reasonable match.

Return a confidence score in [0.0, 1.0] reflecting how certain you are the picked candidate is correct. If you return null, set confidence to 0.

Be honest. It is better to return null than to force a poor match — we want a HIGH-PRECISION skill list. The user's reputation depends on it.

Respond with JSON only, in this exact shape:
{"matches": [{"phrase_id": "...", "esco_uri": "..." or null, "confidence": 0.0_to_1.0, "reasoning": "one short sentence"}]}"""

PASS2_USER_TEMPLATE = """Disambiguate the following phrases. For each, pick the best candidate URI or null.

{blocks}

Return JSON now."""


def _format_pass2_user(phrases: list[ExtractedPhrase], candidates_per_phrase: list[list[dict]]) -> str:
    blocks: list[str] = []
    for i, (p, cands) in enumerate(zip(phrases, candidates_per_phrase, strict=True)):
        cand_lines = "\n".join(
            f'  - uri: {c["esco_uri"]}\n    label: {c["label"]}\n    description: {(c.get("description") or "")[:240]}'
            for c in cands
        )
        blocks.append(
            f'phrase_id: p{i}\nphrase ({p.type}): "{p.phrase}"\ncontext_quote: "{p.evidence_quote}"\ncandidates:\n{cand_lines}'
        )
    return PASS2_USER_TEMPLATE.format(blocks="\n\n".join(blocks))


def pass2_disambiguate(
    skill_or_activity_phrases: list[ExtractedPhrase], df: pd.DataFrame, emb: np.ndarray
) -> list[Skill]:
    if not skill_or_activity_phrases:
        return []

    texts = [p.phrase for p in skill_or_activity_phrases]
    query_emb = embed_texts(texts)
    indices, scores = cosine_topk(query_emb, emb, k=5)

    candidates_per_phrase: list[list[dict]] = []
    for row in indices:
        cands = []
        for idx in row:
            r = df.iloc[int(idx)]
            cands.append(
                {
                    "esco_uri": r["esco_uri"],
                    "label": r["label"],
                    "description": r.get("description") or "",
                }
            )
        candidates_per_phrase.append(cands)

    raw = claude_json(
        system=PASS2_SYSTEM,
        user=_format_pass2_user(skill_or_activity_phrases, candidates_per_phrase),
        max_tokens=2000,
    )
    matches_raw = raw.get("matches") if isinstance(raw, dict) else raw
    if not isinstance(matches_raw, list):
        log.warning("pass2: unexpected shape %r", type(matches_raw))
        return []

    skills: list[Skill] = []
    by_uri: dict[str, Skill] = {}

    for m in matches_raw:
        try:
            pid = m["phrase_id"]
            i = int(pid.lstrip("p"))
            phrase = skill_or_activity_phrases[i]
            uri = m.get("esco_uri")
            conf = float(m.get("confidence") or 0.0)
        except (KeyError, ValueError, TypeError, IndexError) as e:
            log.warning("pass2: dropping match %r: %s", m, e)
            continue
        if not uri or conf <= 0.0:
            continue

        evidence = EvidenceSpan(quote=phrase.evidence_quote, span=phrase.span)
        if uri in by_uri:
            existing = by_uri[uri]
            existing.evidence.append(evidence)
            # take max confidence
            if conf > existing.confidence:
                existing.confidence = conf
            continue

        row = df[df["esco_uri"] == uri]
        if row.empty:
            log.warning("pass2: URI %s not in ESCO df, skipping", uri)
            continue
        r = row.iloc[0]
        sk = Skill(
            esco_uri=uri,
            label=str(r["label"]),
            description=(r.get("description") or None),
            isco_groups=list(r.get("isco_groups") or []),
            confidence=round(conf, 3),
            evidence=[evidence],
        )
        by_uri[uri] = sk
        skills.append(sk)

    skills.sort(key=lambda s: s.confidence, reverse=True)
    return skills


# ---------- Uncertainty heuristic ----------


def compute_uncertainty(
    phrases: list[ExtractedPhrase], skills: list[Skill]
) -> Uncertainty:
    confident = [s.label for s in skills if s.confidence >= 0.75]
    unsure = [s.label for s in skills if 0.4 <= s.confidence < 0.75]

    skill_phrases = [p.phrase for p in phrases if p.type in ("skill", "activity")]
    matched_phrases: set[str] = set()
    for s in skills:
        for ev in s.evidence:
            for p in phrases:
                if p.evidence_quote == ev.quote:
                    matched_phrases.add(p.phrase)
    unmatched = [p for p in skill_phrases if p not in matched_phrases]

    missing: list[str] = []
    if unmatched:
        missing.append(
            "Phrases we could not confidently map to ESCO: "
            + ", ".join(unmatched[:5])
        )
    if not any(p.type == "credential" for p in phrases):
        missing.append("Formal credentials (school certificate, vocational training)")
    if not skills:
        missing.append("Specific examples of work (years of experience, scale, outcomes)")

    return Uncertainty(
        confident_about=confident[:6],
        unsure_about=unsure[:6],
        missing_info=missing,
    )


# ---------- Public entrypoint ----------


def extract_passport(text: str, country: str) -> SkillPassport:
    if not text or len(text.strip()) < 4:
        raise ValueError("text too short — provide at least a few words of life experience")

    df, emb = _load_esco()

    log.info("pass1: extracting phrases from %d-char input", len(text))
    phrases = pass1_extract_phrases(text)
    log.info("pass1: extracted %d phrases", len(phrases))

    sk_phrases = [p for p in phrases if p.type in ("skill", "activity")]
    log.info("pass2: disambiguating %d skill/activity phrases against ESCO", len(sk_phrases))
    skills = pass2_disambiguate(sk_phrases, df, emb)
    log.info("pass2: produced %d unique ESCO skills", len(skills))

    activities = [p for p in phrases if p.type == "activity"]
    credentials = [p for p in phrases if p.type == "credential"]
    languages = [p for p in phrases if p.type == "language"]

    return SkillPassport(
        passport_version="0.1",
        user_input_hash="sha256:" + hashlib.sha256(text.encode("utf-8")).hexdigest(),
        raw_input=text,
        country_config=country,  # type: ignore[arg-type]
        extracted_at=datetime.now(UTC).isoformat().replace("+00:00", "Z"),
        activities=activities,
        credentials=credentials,
        languages=languages,
        skills=skills,
        tasks=[],
        weighted_automation_exposure=None,
        uncertainty=compute_uncertainty(phrases, skills),
    )
