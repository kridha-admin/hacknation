"""Task-level automation risk (Window B, Phase 2) per BRIEF §9.2.

Pipeline:
  1. Load country config → calibration factor.
  2. Pull user's `activities` (concrete doings) off the passport. If empty,
     fall back to the passport's skill labels and flag this in uncertainty.
  3. Embed each activity once with the cached MiniLM wrapper.
  4. Cosine top-3 against the pre-computed O*NET task index
     (`backend/data/onet_tasks_curated.json` + `onet_tasks_emb.npy`).
  5. Dedupe matched tasks across activities, keeping max similarity.
  6. weight = normalized similarity, risk = pre-computed Frey-Osborne-derived
     score × country calibration factor (clamped to [0, 1]).
  7. weighted_automation_exposure = Σ weight_i × calibrated_risk_i.

Returns the same SkillPassport with `tasks[]` and
`weighted_automation_exposure` populated. Never raises to the user — the
router wraps and returns {ok: False, error: str} per the contract.
"""

from __future__ import annotations

import json
import logging
from functools import lru_cache
from pathlib import Path

import numpy as np

from backend.core.config_loader import load_country_config
from backend.core.embeddings import cosine_topk, embed_texts, load_npy
from backend.core.schemas import (
    CountrySlug,
    SkillPassport,
    TaskRisk,
)

log = logging.getLogger(__name__)

DATA_DIR = Path(__file__).resolve().parents[1] / "data"
TASKS_JSON = DATA_DIR / "onet_tasks_curated.json"
TASKS_EMB = DATA_DIR / "onet_tasks_emb.npy"

TOP_K_TASKS_PER_ACTIVITY = 3
SUPPORTING_SKILL_THRESHOLD = 0.40
SUPPORTING_SKILLS_PER_TASK = 2

# Similarity floor for an activity→task match to count toward the user's task list.
# Tuned 2026-04-26 00:30 by A (cross-window): was effectively 0 (took top-3 always),
# which produced food-service / tutoring / image-tagging false positives for Amara
# whose actual work is phone repair + retail support. 0.45 keeps 5–6 strong tasks
# instead of 9 mixed ones; if everything filters, the single strongest match is kept
# as a fallback so the risk panel is never empty.
TASK_MATCH_THRESHOLD = 0.45


# ---------- Index loading ----------


@lru_cache(maxsize=1)
def _load_onet_index() -> tuple[list[dict], np.ndarray]:
    """Load curated O*NET tasks + parallel embedding matrix. Cached for process lifetime."""
    if not TASKS_JSON.exists() or not TASKS_EMB.exists():
        raise FileNotFoundError(
            f"O*NET task index missing — expected {TASKS_JSON} and {TASKS_EMB}. "
            "Run `python -m scripts.precompute_onet` first."
        )
    with TASKS_JSON.open() as f:
        tasks = json.load(f)
    emb = load_npy(TASKS_EMB)
    if emb.shape[0] != len(tasks):
        raise ValueError(
            f"O*NET index length mismatch: {len(tasks)} tasks vs {emb.shape[0]} embeddings."
        )
    log.info("loaded %d O*NET tasks (emb dim=%d)", len(tasks), emb.shape[1])
    return tasks, emb


# ---------- Helpers ----------


def _risk_band(score: float) -> str:
    if score < 0.30:
        return "low"
    if score < 0.70:
        return "medium"
    return "high"


def _activity_strings(passport: SkillPassport) -> tuple[list[str], bool]:
    """Returns (strings_to_embed, used_skills_fallback).

    Tuned 2026-04-26: when pass-1 extraction classifies more user input as
    composite skills (not activities), we have few activities but many skills.
    Use BOTH so the task index is hit from both angles. The fallback flag is
    raised only when there are no activities at all.
    """
    acts = [a.phrase.strip() for a in passport.activities if a.phrase.strip()]
    skills = [s.label for s in passport.skills if s.label]
    combined = list(dict.fromkeys(acts + skills))  # dedup, preserve order
    return combined, len(acts) == 0


def _supporting_skills_for_task(
    task_vec: np.ndarray,
    skill_vecs: np.ndarray,
    skill_uris: list[str],
) -> list[str]:
    """Return up to SUPPORTING_SKILLS_PER_TASK ESCO URIs whose label embeddings
    are closest (above threshold) to the task statement embedding."""
    if skill_vecs.size == 0 or not skill_uris:
        return []
    sims = task_vec @ skill_vecs.T  # (m,)
    k = min(SUPPORTING_SKILLS_PER_TASK, len(skill_uris))
    top_idx = np.argsort(-sims)[:k]
    return [skill_uris[i] for i in top_idx if float(sims[i]) >= SUPPORTING_SKILL_THRESHOLD]


# ---------- Main entry ----------


def score_passport(passport: SkillPassport, country: CountrySlug) -> SkillPassport:
    """Populate passport.tasks and passport.weighted_automation_exposure."""
    cfg = load_country_config(country)
    factor = float(cfg.automation_calibration.factor)

    activity_strs, used_skill_fallback = _activity_strings(passport)
    if not activity_strs:
        log.info("passport has no activities or skills — returning empty risk")
        passport.tasks = []
        passport.weighted_automation_exposure = None
        passport.uncertainty.missing_info.append(
            "No activities or skills extracted — task-level risk unavailable."
        )
        return passport

    tasks_meta, tasks_emb = _load_onet_index()

    # Embed activities and find top-K tasks per activity.
    act_emb = embed_texts(activity_strs)
    idx, sims = cosine_topk(act_emb, tasks_emb, k=TOP_K_TASKS_PER_ACTIVITY)

    # Dedupe across activities: keep the highest similarity for each task.
    # Only count matches >= TASK_MATCH_THRESHOLD — drops weak conceptual overlaps
    # (e.g. "speak languages" → "tutor students") that are wrong domain.
    best_sim: dict[int, float] = {}
    for row_i in range(idx.shape[0]):
        for col_j in range(idx.shape[1]):
            s = float(sims[row_i, col_j])
            if s < TASK_MATCH_THRESHOLD:
                continue
            t_i = int(idx[row_i, col_j])
            if s > best_sim.get(t_i, -1.0):
                best_sim[t_i] = s

    # If everything got filtered out (very weak input), keep the single
    # strongest match so we don't return an empty risk panel.
    if not best_sim:
        flat = sims.flatten()
        if flat.size:
            best_idx = int(flat.argmax())
            row_i, col_j = divmod(best_idx, idx.shape[1])
            best_sim[int(idx[row_i, col_j])] = float(sims[row_i, col_j])

    # Weights = similarity normalized to sum to 1.
    total = sum(best_sim.values()) or 1.0

    # Pre-embed skill labels once for supporting_skills lookup.
    skill_uris = [s.esco_uri for s in passport.skills]
    skill_labels = [s.label for s in passport.skills]
    skill_vecs = embed_texts(skill_labels) if skill_labels else np.zeros((0, 0), dtype=np.float32)

    tasks: list[TaskRisk] = []
    weighted = 0.0
    for t_i, sim in best_sim.items():
        meta = tasks_meta[t_i]
        weight = sim / total
        raw_risk = float(meta.get("risk_score", 0.0))
        calibrated = max(0.0, min(1.0, raw_risk * factor))
        supporting = _supporting_skills_for_task(tasks_emb[t_i], skill_vecs, skill_uris)
        tasks.append(
            TaskRisk(
                task_id=str(meta.get("task_id", f"onet_{t_i}")),
                statement=str(meta["statement"]),
                weight=round(weight, 4),
                risk_score=round(calibrated, 4),
                risk_band=_risk_band(calibrated),
                supporting_skills=supporting,
            )
        )
        weighted += weight * calibrated

    tasks.sort(key=lambda t: -t.weight)

    passport.tasks = tasks
    passport.weighted_automation_exposure = round(weighted, 4)

    if used_skill_fallback:
        passport.uncertainty.unsure_about.append(
            "Risk derived from extracted skills, not stated activities — accuracy is lower."
        )

    log.info(
        "risk: %d tasks, weighted exposure %.3f (factor=%.2f, fallback=%s)",
        len(tasks),
        weighted,
        factor,
        used_skill_fallback,
    )
    return passport
