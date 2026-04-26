"""Fetch Frey-Osborne automation probabilities CSV.

Source: https://raw.githubusercontent.com/plotly/datasets/master/job-automation-probability.csv
Columns: SOC code, Occupation, Automation Probability, US median wage.

Lightweight — runs in <2 seconds.
"""

from __future__ import annotations

import logging
from pathlib import Path

import httpx
import pandas as pd

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s :: %(message)s")
log = logging.getLogger(__name__)

URL = "https://raw.githubusercontent.com/plotly/datasets/master/job-automation-probability.csv"
OUT = Path(__file__).resolve().parents[1] / "backend/data/frey_osborne.csv"


def main() -> None:
    log.info("downloading frey-osborne from %s", URL)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with httpx.Client(timeout=30.0, follow_redirects=True) as client:
        r = client.get(URL)
        r.raise_for_status()
    OUT.write_bytes(r.content)
    df = pd.read_csv(OUT)
    log.info("saved %d rows to %s", len(df), OUT)
    log.info("columns: %s", list(df.columns))
    log.info("sample:\n%s", df.head(3).to_string())


if __name__ == "__main__":
    main()
