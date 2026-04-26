"""GET /api/config?country=ghana — used by ConfigPanel in frontend."""

from __future__ import annotations

import logging

from fastapi import APIRouter

from backend.core.config_loader import load_country_config

log = logging.getLogger(__name__)
router = APIRouter()


@router.get("/config")
def get_config(country: str = "ghana") -> dict:
    try:
        cfg = load_country_config(country)  # type: ignore[arg-type]
        return {"ok": True, "config": cfg.model_dump()}
    except FileNotFoundError as e:
        return {"ok": False, "error": str(e)}
    except Exception as e:  # noqa: BLE001
        log.exception("config load failed")
        return {"ok": False, "error": f"config load failed: {e}"}
