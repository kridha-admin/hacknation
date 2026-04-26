"""POST /api/risk — passport → passport with task-level risk populated (Window B).

OWNED BY WINDOW B. Window A scaffolded this stub so the router mounts and
/health stays green during Phase 0. Window B replaces the body in Phase 2.

Contract:
- Request: RiskRequest (passport + country)
- Response: {ok: True, passport: SkillPassport with tasks[] + weighted_automation_exposure}
- See backend/core/schemas.py for models, BRIEF.md §9.2 for logic.
"""

from __future__ import annotations

import logging

from fastapi import APIRouter

from backend.core.schemas import RiskRequest

log = logging.getLogger(__name__)
router = APIRouter()


@router.post("/risk")
def risk(req: RiskRequest) -> dict:
    try:
        from backend.modules.task_risk import score_passport
    except ImportError:
        return {
            "ok": False,
            "error": "task_risk not yet implemented (Phase 2 — Window B)",
        }
    try:
        passport = score_passport(req.passport, req.country)
        return {"ok": True, "passport": passport.model_dump()}
    except Exception as e:  # noqa: BLE001
        log.exception("risk scoring failed")
        return {"ok": False, "error": f"risk failed: {e}"}
