# UNMAPPED

> Open, country-agnostic infrastructure for turning a young person's messy, informal life-experience text into a portable skills passport, an honest task-level automation-risk read, and a feasibility-filtered list of *real local* opportunities.

Built for Hack-Nation × World Bank Youth Summit Global AI Hackathon 2026, Challenge 05.

---

## What it does

Three modules behind one input box:

1. **`/api/extract`** — messy free-text in, ESCO-grounded skills out, with **verbatim evidence quotes and character spans** for every claim.
2. **`/api/risk`** — decomposes the user's described work into ~5–8 tasks, scores each against curated O*NET task statements with Frey-Osborne-derived risk, applies a **country calibration factor**, returns a weighted exposure number.
3. **`/api/opportunities`** — ranks real local opportunities (hand-seeded per country with cited wages and growth) against the passport, labels each `feasible | stretch | unrealistic` with a one-line reason.

Country-specific assumptions live entirely in YAML (`configs/ghana.yaml`, `configs/india_rural.yaml`). Adding a country is a config edit, not a code change.

---

## The 5 differentiators

1. **Evidence layer** — every extracted skill cites the exact text spans in user input that justified it.
2. **Task-level automation risk** — methodology aligned with Arntz-Gregory-Zierahn 2016 (task-based gives ~9% high-risk vs whole-occupation 47%); we surface the breakdown, not just a single number.
3. **Feasibility filter** — `✅ Feasible / ⚠️ Stretch / ❌ Unrealistic` with one-line reason each. No aspirational matching.
4. **Country config visibility** — a persistent panel showing the active country's data sources, calibration factor, and currency. Switch country, see the values flip live.
5. **Uncertainty honesty** — three-bucket panel: *We're confident about / We're unsure about / Missing info that would improve this.*

---

## Architecture

```
┌────────────────────┐         ┌────────────────────────────────────┐
│  Next.js frontend  │         │              FastAPI                │
│  (app router)      │  HTTP   │                                     │
│                    │ ──────▶ │  /api/extract  ──┐                  │
│  - input form      │         │  /api/risk     ──┤                  │
│  - passport view   │ ◀────── │  /api/opportunities ──┐             │
│  - compare page    │         │  /api/config?country  ─┤            │
│  - config panel    │         │                       ▼             │
└────────────────────┘         │   ┌──────────────────────────┐      │
                               │   │ skill_extractor (Claude) │      │
                               │   │ task_risk (embeddings)   │      │
                               │   │ feasibility (rules)      │      │
                               │   └──────────────────────────┘      │
                               │                       │             │
                               │   ┌───────────────────▼───────────┐ │
                               │   │ data/                          │ │
                               │   │  esco_skills.parquet + .npy    │ │
                               │   │  onet_tasks_curated.json + .npy│ │
                               │   │  frey_osborne.csv              │ │
                               │   │  ilo_youth_employment.csv      │ │
                               │   │  opportunities_<country>.json  │ │
                               │   └────────────────────────────────┘ │
                               │   ┌────────────────────────────────┐ │
                               │   │ configs/                       │ │
                               │   │  <country>.yaml  ◀─ swap here  │ │
                               │   └────────────────────────────────┘ │
                               └────────────────────────────────────┘
```

All data is precomputed and committed; no live ESCO/ILOSTAT calls during a demo.

---

## Quickstart

```bash
# 1. Python backend
python -m venv .venv && source .venv/bin/activate
pip install -e .

# 2. Environment
cp .env.example .env
# edit .env and set ANTHROPIC_API_KEY

# 3. Precompute (one-time; commits to backend/data/)
python scripts/precompute_esco.py
python scripts/precompute_onet.py
python scripts/seed_opportunities.py

# 4. Backend (port 8000)
uvicorn backend.main:app --reload

# 5. Frontend (port 3000, separate terminal)
cd frontend
npm ci
npm run dev
```

Visit `http://localhost:3000`. Try the **country switcher** in the top-right.

---

## Adding a country

This is the win condition of the project. Reconfiguring for a new country should be a YAML edit, not a code change.

1. Copy `configs/ghana.yaml` to `configs/<your_country>.yaml`.
2. Edit:
   - `country.code / name / display_name`
   - `languages`, `ui_language`
   - `data_sources` (label your real ILOSTAT / national-stats source)
   - `automation_calibration.factor` (and **state your reason** in `rationale`)
   - `opportunity_types` (which employment types are real where you are)
   - `credential_taxonomy` (the local credential ladder; ids referenced from opportunities)
   - `currency` (`code`, `symbol`, `usd_rate`)
   - `affordable_capital_local` (capital ceiling for the persona)
3. Add ~12 opportunities to `scripts/seed_opportunities.py` under a new list, with **cited wage floors** in `source_note`. Re-run the script.
4. Add the country slug to `backend/core/schemas.py :: CountrySlug` and to the country switcher.
5. Smoke-test end-to-end before declaring it done.

---

## Judging criteria mapping

| Criterion in the brief | Where to look |
|---|---|
| Surface ≥2 econometric signals visibly | `RiskBreakdown` (Frey-Osborne calibrated) + `ConfigPanel` (sector growth from ILOSTAT) + `OpportunityList` (wage floors) |
| Design for constraint | Single-page form, no auth, works on shared phones, all data offline-cached |
| Demonstrate localizability with real evidence | Two YAMLs differ on every dimension; **same input** produces different passports + different opportunities — see `compare` page |
| Honest about limits | `UncertaintyPanel` + Limits section below |
| Infrastructure not app | Country-specific values live in `configs/*.yaml`; backend is country-agnostic |

---

## Limits

We are honest about what this is not.

- **Hand-curated O*NET subset** (~150 tasks). Better than dumping everything; weaker than full coverage. Documented in `data/onet_tasks_curated.json`.
- **English UI only in v1.** `ui_language` exists in the YAML and is plumbed through; localized strings are out of scope for the 10-hour build.
- **No live ILOSTAT/ESCO calls during demo.** All numbers are precomputed, committed, and dated. Refresh requires re-running scripts.
- **Slug-form ESCO URIs in seed opps.** Resolved to real URIs at runtime via embedding match. Window B documented in `STATUS.md`.
- **No persistence.** No accounts, no history. Each run is stateless.
- **Frey-Osborne baseline is US-derived.** We calibrate per country (factor + rationale) but the underlying model is the same; we surface this in the deck.

---

## Repo layout

```
unmapped/
├── backend/                    # FastAPI + Pydantic v2
│   ├── api/                    # extract, risk, opportunities, config
│   ├── core/                   # schemas, config_loader, embeddings, claude_client
│   ├── modules/                # skill_extractor, task_risk, feasibility
│   └── data/                   # precomputed taxonomies + opportunities
├── configs/                    # ghana.yaml, india_rural.yaml — the country layer
├── frontend/                   # Next.js 14 app router + Tailwind + shadcn/ui
├── scripts/                    # precompute_esco, precompute_onet, seed_opportunities
├── deck/                       # slides.md + demo_script.md
├── BRIEF.md                    # full project spec
└── STATUS.md                   # live build status
```

---

## Sources used

- ESCO v1.2.1 (European Skills/Competences taxonomy)
- O*NET 28.1 task statements
- Frey & Osborne (2017) US SOC automation probabilities
- ILOSTAT bulk download — `EMP_TEMP_SEX_AGE_ECO_NB_A`
- Ghana: GSS Labour Force Report 2022, GLSS7, MASLOC, NVTI, GSMA SoTI Mobile Money 2024, Bank of Ghana
- India: NSO PLFS 2022-23, MGNREGA notified rates 2024-25, NDDB, RBI, NABARD, NSDC, MNRE PM-KUSUM, MoHFW

Per-opportunity citations live in `backend/data/opportunities_<country>.json` under `source_note`. Per-config citations live as YAML comments next to each value.

---

## License

MIT for code. Data files redistributed under their original licenses (ESCO CC-BY 4.0, O*NET CC-BY 4.0, ILOSTAT permitted re-use with attribution).
