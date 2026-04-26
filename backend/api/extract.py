"""POST /api/extract — text → SkillPassport with evidence (Window A).

Phase 1 deliverable. Stubbed here so the router mounts cleanly during Phase 0.
Real implementation lands in backend/modules/skill_extractor.py.
"""

from __future__ import annotations

import logging

from fastapi import APIRouter

from backend.core.schemas import ExtractRequest

log = logging.getLogger(__name__)
router = APIRouter()


@router.post("/extract")
def extract(req: ExtractRequest) -> dict:
    try:
        from backend.modules.skill_extractor import extract_passport
    except ImportError:
        return {
            "ok": False,
            "error": "skill_extractor not yet implemented (Phase 1 — Window A)",
        }
    try:
        passport = extract_passport(req.text, req.country)
        return {"ok": True, "passport": passport.model_dump()}
    except Exception as e:  # noqa: BLE001
        log.exception("extract failed")
        return {"ok": False, "error": f"extract failed: {e}"}
