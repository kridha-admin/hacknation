"""UNMAPPED FastAPI entrypoint."""

from __future__ import annotations

import logging
import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.core.config_loader import list_available_countries
from backend.core.schemas import SCHEMA_VERSION

REPO_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(REPO_ROOT / ".env")

logging.basicConfig(
    level=os.environ.get("UNMAPPED_LOG_LEVEL", "INFO"),
    format="%(asctime)s %(levelname)s %(name)s :: %(message)s",
)
log = logging.getLogger("unmapped")

app = FastAPI(title="UNMAPPED", version="0.1.0")

# Permissive CORS for the hackathon; tighten later if needed.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health() -> dict:
    return {
        "ok": True,
        "version": "0.1.0",
        "schema_version": SCHEMA_VERSION,
        "countries": list_available_countries(),
    }


# Routers — each module mounts under /api. Stubs included so the surface area
# is visible from minute one; real handlers ship per phase.

try:
    from backend.api import extract as extract_api  # Window A

    app.include_router(extract_api.router, prefix="/api", tags=["extract"])
except Exception as e:  # noqa: BLE001
    log.warning("extract router not yet available: %s", e)

try:
    from backend.api import risk as risk_api  # Window B

    app.include_router(risk_api.router, prefix="/api", tags=["risk"])
except Exception as e:  # noqa: BLE001
    log.warning("risk router not yet available: %s", e)

try:
    from backend.api import opportunities as opp_api  # Window B

    app.include_router(opp_api.router, prefix="/api", tags=["opportunities"])
except Exception as e:  # noqa: BLE001
    log.warning("opportunities router not yet available: %s", e)

try:
    from backend.api import config as config_api  # Window A

    app.include_router(config_api.router, prefix="/api", tags=["config"])
except Exception as e:  # noqa: BLE001
    log.warning("config router not yet available: %s", e)


@app.get("/")
def root() -> dict:
    return {
        "ok": True,
        "service": "unmapped",
        "endpoints": [
            "/health",
            "/api/extract",
            "/api/risk",
            "/api/opportunities",
            "/api/config",
        ],
    }
