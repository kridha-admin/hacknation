"""Precompute O*NET task index from the canonical curation file.

Pipeline:
  1. Read backend/data/onet_tasks_curation.json (canonical source — has full
     methodology metadata: SOC lineage, parent FO probability, per-task
     adjustment, sources for the deck).
  2. Write a flat tasks list to backend/data/onet_tasks_curated.json.
     Window B's task_risk.py loads this directly (it expects a top-level list).
  3. Embed the `statement` of each task with MiniLM-L6-v2.
  4. Save embeddings to backend/data/onet_tasks_emb.npy.

The curation file is the source of truth. Re-run this script if you edit it.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path

import numpy as np

from backend.core.embeddings import embed_texts

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s :: %(message)s")
log = logging.getLogger(__name__)

DATA = Path(__file__).resolve().parents[1] / "backend/data"
CURATION_SOURCE = DATA / "onet_tasks_curation.json"
TASKS_OUT = DATA / "onet_tasks_curated.json"
EMB_OUT = DATA / "onet_tasks_emb.npy"


def main() -> None:
    if not CURATION_SOURCE.exists():
        raise SystemExit(f"missing canonical source: {CURATION_SOURCE}")
    with CURATION_SOURCE.open() as f:
        curation = json.load(f)

    tasks = curation.get("tasks", [])
    if not tasks:
        raise SystemExit("no tasks found in curation file")
    log.info("loaded %d tasks across %d categories from canonical source", len(tasks), len(curation.get("categories", [])))

    TASKS_OUT.write_text(json.dumps(tasks, indent=2))
    log.info("wrote flat tasks list to %s", TASKS_OUT)

    log.info("embedding %d task statements with MiniLM-L6-v2", len(tasks))
    embeddings = embed_texts([t["statement"] for t in tasks])
    np.save(EMB_OUT, embeddings)
    log.info("wrote %s shape=%s", EMB_OUT, embeddings.shape)


if __name__ == "__main__":
    main()
