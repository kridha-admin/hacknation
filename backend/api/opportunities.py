"""POST /api/opportunities — passport → ranked, feasibility-labeled opportunities (Window B).

OWNED BY WINDOW B. Window A scaffolded this stub so the router mounts and
/health stays green during Phase 0. Window B replaces the body in Phase 3.

Contract:
- Request: OpportunitiesRequest (passport + country)
- Response: {ok: True, opportunities: OpportunityMatch[]}
- See backend/core/schemas.py for models, BRIEF.md §9.3 for logic.
"""

from __future__ import annotations

import logging

from fastapi import APIRouter

from backend.core.schemas import OpportunitiesRequest

log = logging.getLogger(__name__)
router = APIRouter()


@router.post("/opportunities")
def opportunities(req: OpportunitiesRequest) -> dict:
    try:
        from backend.modules.feasibility import match_opportunities
    except ImportError:
        return {
            "ok": False,
            "error": "feasibility not yet implemented (Phase 3 — Window B)",
        }
    try:
        opps = match_opportunities(req.passport, req.country)
        return {"ok": True, "opportunities": [o.model_dump() for o in opps]}
    except Exception as e:  # noqa: BLE001
        log.exception("opportunity match failed")
        return {"ok": False, "error": f"opportunities failed: {e}"}
