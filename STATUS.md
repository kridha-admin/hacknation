# UNMAPPED — Live Status (the shared brain)

> **Every agent reads this before doing anything. Every agent updates this after every meaningful change.**
> Truth source for: phase progress, schema version, file ownership, blockers, integration contracts.
> If this file disagrees with code, code wins — fix this file.

**Last updated:** 2026-04-25 22:30 by Window A — schema v0.1 LOCKED, Phase 0 wrapping
**Schema version:** **v0.1 (LOCKED)** — read `backend/core/schemas.py`
**Repo root:** `/Users/priyankaladha/Downloads/hacknation/`

---

## Phase tracker

| Phase | Owner | Status | ETA |
|---|---|---|---|
| 0 — scaffold + data ingest | A | 🟢 done (ESCO precompute still running in bg) | 0:45 |
| 1 — `/api/extract` + input form | A (backend) + C (frontend) | 🟡 unblocked, in progress | 2:30 |
| 2 — `/api/risk` + RiskBreakdown | B (backend) + C (frontend) | 🟡 unblocked | 4:00 |
| 3 — `/api/opportunities` + feasibility | B (backend) + C (frontend) | 🟡 unblocked (still needs D's seed opps for `/api/opportunities` to return data) | 5:00 |
| 4 — country configs + ConfigPanel | D (configs) + C (frontend) | 🟡 unblocked | 6:00 |
| 5 — Compare page + UncertaintyPanel + polish | C | ⏳ blocked on phases 1–4 | 7:30 |
| 6 — demo path + dry run + Render deploy | A | ⏳ | 8:30 |
| 7 — pitch deck + README + 90s video | D | ⏳ | 10:00 |

Legend: ⏳ pending · 🟡 in-progress · 🟢 done · 🔴 blocked

---

## File ownership map (do NOT edit files outside your column)

| Window A (Lead — scaffold/core/extract) | Window B (Risk + Opps backend) | Window C (Frontend) | Window D (Configs + Deck) |
|---|---|---|---|
| `backend/main.py` | `backend/modules/task_risk.py` | `frontend/**/*` | `configs/ghana.yaml` |
| `backend/core/**` | `backend/modules/feasibility.py` | (entire frontend dir is yours) | `configs/india_rural.yaml` |
| `backend/api/extract.py` | `backend/api/risk.py` | | `scripts/seed_opportunities.py` |
| `backend/modules/skill_extractor.py` | `backend/api/opportunities.py` | | `backend/data/opportunities_*.json` |
| `scripts/precompute_*.py` | | | `deck/**` |
| `backend/data/esco_*` | | | `README.md` |
| `backend/data/onet_*` | | | `.env.example` |
| `backend/data/frey_osborne.csv` | | | |
| `backend/data/ilo_*` | | | |
| `pyproject.toml` | | | |
| `render.yaml` | | | |
| `.gitignore` | | | |
| `BRIEF.md` (schema authority) | | | |
| `STATUS.md` (everyone updates own row) | (everyone updates own row) | (everyone updates own row) | (everyone updates own row) |

**Shared / read-only after lock:** `backend/core/schemas.py` — Window A owns. B and C read via API contract only. If you need a schema change, post under "Schema change requests" below and ping Piya.

---

## Locked decisions (don't ask, don't deviate)

- **Model:** `claude-sonnet-4-6` (NOT 4-5; brief outdated)
- **Stack:** FastAPI + Pydantic v2 + sentence-transformers MiniLM-L6-v2 + numpy cosine + Next.js 14 app router + Tailwind + shadcn/ui
- **No:** FAISS, LangChain, Pinecone, Docker locally, auth, DB, voice, fine-tuning
- **Backend port:** 8000
- **Frontend port:** 3000
- **Frontend → backend base URL:** read from `NEXT_PUBLIC_API_BASE` (default `http://localhost:8000`)
- **All `/api/*` errors return HTTP 200 with `{ok: false, error: string}`** (never 500 to the frontend)
- **Country slugs:** `ghana`, `india_rural` (lowercase, snake_case — used in API + filenames)

---

## API contracts (frozen at schema v0.1)

All payloads validated by `backend/core/schemas.py`. Read schemas straight from that file — don't reinvent.

### `GET /health` → `{ok: true, version: "0.1", schema_version: "0.1"}`

### `POST /api/extract`
Request: `{text: string, country: "ghana" | "india_rural"}`
Response: `{ok: true, passport: SkillPassport}` — see BRIEF.md §8.2. `tasks` and `weighted_automation_exposure` will be empty/null after this stage; risk endpoint fills them.

### `POST /api/risk`
Request: `{passport: SkillPassport, country: "ghana" | "india_rural"}`
Response: `{ok: true, passport: SkillPassport}` — same shape, with `tasks[]` and `weighted_automation_exposure` populated.

### `POST /api/opportunities`
Request: `{passport: SkillPassport, country: "ghana" | "india_rural"}`
Response: `{ok: true, opportunities: OpportunityMatch[]}` — see BRIEF.md §8.3. Sorted by feasibility band, then match_score desc.

### `GET /api/config?country=ghana`
Response: `{ok: true, config: CountryConfig}` — flattened YAML, used by ConfigPanel.

---

## Schema version log

- **v0.0** — initial draft per BRIEF §8.
- **v0.1 (LOCKED 2026-04-25 22:30 by Window A)** — frozen. See `backend/core/schemas.py`. Notable additions vs. BRIEF §8.2: `raw_input` is now a required field on `SkillPassport` (Window B's risk module needs it) and `activities`/`credentials`/`languages` are split into separate top-level lists alongside `skills`. All windows: align to this. If a change is needed, post under "Schema change requests" first.

When a schema changes after lock: bump version, write the diff under "Schema change requests" below, ping Piya, then update.

### Schema change requests
*(empty — log here if you need a change)*

---

## Integration notes (post discoveries here)

- **2026-04-25 22:30 (A):** Schema v0.1 locked. `SkillPassport.raw_input` is required (str). Window B: use it to derive activities for risk if `passport.activities` is empty. Window C: don't display it; it's plumbing.
- **2026-04-25 22:30 (A):** ESCO precompute uses ESCO's public search API (no zip download). Output: `backend/data/esco_skills.parquet` + `esco_skills_emb.npy`. Expect ~400–800 skills. Source query is preserved in `source_query` column for transparency in the deck.
- **2026-04-25 22:30 (A):** O*NET curated tasks live at `backend/data/onet_tasks_curated.json` (91 tasks). Risk scores derived from Frey-Osborne via SOC code lookup; risk distribution mean=0.63, range 0.004–0.99. Window B reads this directly.
- **2026-04-25 22:30 (A):** ILO youth employment lives at `backend/data/ilo_youth_employment.csv` — 12 sectors × 2 countries, 2023, with `growth_yoy_pct`. **Window B and D: this is the source for `sector_growth_yoy_pct` on opportunities.** Match on the `sector` column (free-text, broad ISIC categories).

---

## Per-window status updates

### Window A (lead — scaffold/core/extract)
- **Now:** Phase 0 done. ESCO precompute running in background. Starting Phase 1 — skill_extractor with two-pass Claude → ESCO disambiguation.
- **Next:** Wire `/api/extract` to real handler, smoke-test with Amara input, commit `phase-0-done` and `phase-1-done` tags.
- **Blockers:** none — ESCO will finish before extractor needs it

### Window B (Risk + Opportunities)
- **Now:** *(not started)*
- **Next:**
- **Blockers:** schema lock v0.1

### Window C (Frontend)
- **Now:** *(not started)*
- **Next:**
- **Blockers:** schema lock v0.1

### Window D (Configs + Deck)
- **Now:** *(not started)*
- **Next:**
- **Blockers:** schema lock v0.1

---

## Hard rules for ALL windows

1. Read this file at the start of every turn. Update your row when you finish a meaningful unit of work.
2. Don't touch files outside your column in the ownership map. If you need to, ask Piya.
3. Don't change the locked stack, model, or schemas without writing under "Schema change requests" and getting Piya's go.
4. Commit every 30 min minimum. Conventional commits (`feat:`, `fix:`, `chore:`). Tag phase completions: `phase-0-done`, etc.
5. If stuck for >20 min on the same issue, fall back per BRIEF §11 and log it under "Integration notes."
6. Demo backwards from BRIEF §12 — every decision must serve the country-switch demo.
7. Run end-to-end on both `ghana.yaml` and `india_rural.yaml` before declaring any phase done.
