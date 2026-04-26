"""Country config loader — single source of truth for per-country parameters."""

from __future__ import annotations

import logging
from functools import lru_cache
from pathlib import Path

import yaml

from backend.core.schemas import CountryConfig, CountrySlug

log = logging.getLogger(__name__)

REPO_ROOT = Path(__file__).resolve().parents[2]
CONFIGS_DIR = REPO_ROOT / "configs"


@lru_cache(maxsize=8)
def load_country_config(country: CountrySlug) -> CountryConfig:
    path = CONFIGS_DIR / f"{country}.yaml"
    if not path.exists():
        raise FileNotFoundError(f"Country config not found: {path}")
    with path.open() as f:
        raw = yaml.safe_load(f)
    cfg = CountryConfig.model_validate(raw)
    log.info("loaded config for %s (calibration factor %s)", country, cfg.automation_calibration.factor)
    return cfg


def list_available_countries() -> list[CountrySlug]:
    return [p.stem for p in CONFIGS_DIR.glob("*.yaml")]  # type: ignore[return-value]
