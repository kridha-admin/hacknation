# UNMAPPED — Project Brief for Claude Code

> **Read this entire document before taking any action.** This is the complete context for the project. The user (Piya) has a parallel strategic conversation with another Claude — for *what to build / what to cut* questions, ask Piya. For *how to build it* questions, just build.

---

## 0. First actions (do these in order)

1. Read this document fully.
2. Reply with: (a) the 5 differentiators in one line each, (b) the locked file structure, (c) what you'll do in the first 60 minutes.
3. Wait for Piya's "go."
4. Begin Phase 0: scaffold + data ingest.
5. Do **not** start the skill extractor until scaffolding runs cleanly and `/health` returns 200.

---

## 1. Mission (one sentence)

Build an open, country-agnostic infrastructure layer that takes a young person's messy informal life-experience text and outputs (a) a portable, evidence-cited skills passport grounded in real taxonomies, (b) a task-level honest assessment of automation risk, and (c) a feasibility-filtered list of real local opportunities.

## 2. Hackathon context

- **Event:** Hack-Nation × World Bank Youth Summit Global AI Hackathon 2026
- **Challenge:** 05 — UNMAPPED
- **Deadline:** ~10 hours from project start
- **Persona:** Amara, 22, outside Accra, Ghana. Secondary school cert. Speaks Twi, English, some French. Phone repair business since 17. Self-taught Python from YouTube on shared mobile data. Has real skills, zero formal market visibility. Represents ~600M+ unmapped LMIC youth.

## 3. Judging — what wins / what loses

**Strong submissions:**
- Surface ≥2 econometric signals visibly to the user (not hidden in algorithm)
- Design for constraint (low bandwidth, shared devices, incomplete credentials)
- Demonstrate localizability with real evidence, not just a slide
- Be honest about limits

**Weak submissions (avoid at all costs):**
- "Beautiful dashboard that tells you things you already knew"
- Generic 'youth' user instead of specific constrained one
- Localizability as a slide, not a design feature
- Overengineered tech stack, underengineered UX

The brief specifically asks for **infrastructure, not an app**. Country-specific parameters must be **inputs to the system, not hardcoded assumptions**. This is non-negotiable.

## 4. The 5 differentiators (DO NOT CUT)

These are what take us from "decent submission" to "top 1%." Every one is locked in.

1. **Evidence layer** — every extracted skill cites the specific text span(s) in user input that justified it. JSON shape includes `evidence: [{quote, span: [start, end]}]`.
2. **Task-level automation risk** — decompose user's work into ~5–8 tasks, score each against curated O*NET task statements with Frey-Osborne-derived risk, display weighted breakdown. Methodologically aligned with Arntz-Gregory-Zierahn 2016 (task-based gives 9% high-risk vs whole-occupation 47%).
3. **Feasibility filter** — opportunities labeled `✅ Feasible | ⚠️ Stretch | ❌ Unrealistic` with one-line reason each. Directly answers brief's "not aspirational matching" requirement.
4. **Country config visibility** — small persistent right-side panel showing active config (data sources, language, calibration factor). Values flip when country switches. Demonstrates localizability *as a design feature*.
5. **Uncertainty honesty** — three-bucket panel at bottom of passport: *We're confident about / We're unsure about / Missing info that would improve this.*

---

## 5. Locked stack

**Do not change any of this without asking Piya first.**

| Layer | Choice |
|---|---|
| Frontend | Next.js 14 (app router) + Tailwind + shadcn/ui |
| Backend | FastAPI (Python 3.11) + Pydantic v2 |
| Embeddings | `sentence-transformers/all-MiniLM-L6-v2` (cached to disk) |
| LLM | `claude-sonnet-4-5-20250929` via Anthropic API |
| Vector store | numpy + cosine similarity (in-memory, no FAISS) |
| Configs | YAML, validated by Pydantic models |
| Hosting | Render (single full-stack service); ngrok fallback if Render fails |
| Repo | GitHub `unmapped` |

**Hard nos:** no Pinecone, no LangChain, no FAISS, no Docker (locally), no auth, no DB, no fine-tuning, no voice input. We will be tempted by these. Refuse.

---

## 6. Repo structure

```
unmapped/
├── README.md
├── BRIEF.md                          # this file
├── .env.example                      # ANTHROPIC_API_KEY
├── pyproject.toml
├── render.yaml                       # single-service deploy
│
├── backend/
│   ├── main.py                       # FastAPI app
│   ├── api/
│   │   ├── extract.py                # POST /api/extract  (Module 1)
│   │   ├── risk.py                   # POST /api/risk     (Module 2)
│   │   └── opportunities.py          # POST /api/opportunities (Module 3)
│   ├── core/
│   │   ├── config_loader.py          # load + validate country YAML
│   │   ├── embeddings.py             # sentence-transformers wrapper
│   │   ├── claude_client.py          # Anthropic SDK wrapper
│   │   └── schemas.py                # Pydantic models (passport, opp, etc.)
│   ├── modules/
│   │   ├── skill_extractor.py        # text → ESCO skills + evidence
│   │   ├── task_risk.py              # skills + activities → task-level risk
│   │   └── feasibility.py            # filter + gap analysis
│   └── data/
│       ├── esco_skills.parquet       # pre-computed (precompute script)
│       ├── esco_skills_emb.npy
│       ├── onet_tasks_curated.json   # ~150 hand-curated tasks w/ risk
│       ├── onet_tasks_emb.npy
│       ├── frey_osborne.csv          # SOC + automation prob + wage
│       └── ilo_youth_employment.csv  # GHA + IND, by sector
│
├── configs/
│   ├── ghana.yaml
│   └── india_rural.yaml
│
├── scripts/
│   ├── precompute_esco.py            # downloads + embeds ESCO once
│   ├── precompute_onet.py            # embeds curated tasks
│   └── seed_opportunities.py         # writes seed opps per country
│
├── frontend/
│   ├── app/
│   │   ├── page.tsx                  # Amara input form
│   │   ├── passport/page.tsx         # results: skills, risk, opps
│   │   └── compare/page.tsx          # split-screen Ghana | India
│   ├── components/
│   │   ├── SkillCard.tsx
│   │   ├── EvidencePopover.tsx
│   │   ├── RiskBreakdown.tsx
│   │   ├── OpportunityList.tsx
│   │   ├── ConfigPanel.tsx
│   │   ├── UncertaintyPanel.tsx
│   │   └── CountrySwitcher.tsx
│   └── lib/api.ts
│
└── deck/
    ├── slides.md                     # pitch deck source
    └── demo_script.md                # 90-sec recording script
```

---

## 7. Phase 0 — data ingest (first ~45 min)

Pre-compute everything offline. **No live API calls to ESCO/ILOSTAT/etc. during demo.**

### 7.1 ESCO v1.2.1
- Download CSV bundle: https://esco.ec.europa.eu/en/use-esco/download (English, CSV format)
- Use `skills_en.csv` and `occupations_en.csv`
- For each skill: `{uri, label, description, alt_labels, isco_groups}`
- Embed `f"{label}. {description}"` with MiniLM-L6-v2
- Save to `data/esco_skills.parquet` + `data/esco_skills_emb.npy` (~13.8K vectors × 384 dims, fits easily in memory)

### 7.2 Frey-Osborne automation probabilities
- CSV: https://github.com/plotly/datasets/blob/master/job-automation-probability.csv (raw URL: https://raw.githubusercontent.com/plotly/datasets/master/job-automation-probability.csv)
- Has SOC code, occupation, automation probability, US median wage
- Save raw to `data/frey_osborne.csv`

### 7.3 O*NET tasks — CURATED (don't dump everything)
- Source: https://www.onetcenter.org/database.html (Tasks file)
- **Hand-curate ~150 task statements** weighted toward LMIC-relevant occupations: phone/electronics repair, retail/sales, customer service, agriculture, food prep, tailoring, transport/driving, construction trades, light manufacturing, hospitality, beauty/personal services, basic admin, basic digital/web work, teaching/childcare
- For each task: derive a risk score from the parent SOC's Frey-Osborne probability (simple lookup; if multiple SOCs, take median)
- Save to `data/onet_tasks_curated.json`: `[{task_id, statement, soc_codes, risk_score, category}]`
- Embed task statements → `data/onet_tasks_emb.npy`

### 7.4 ILOSTAT youth employment by sector
- Bulk download: https://ilostat.ilo.org/data/bulk/
- Want: `EMP_TEMP_SEX_AGE_ECO_NB_A` (employment by sex, age, economic activity, annual)
- Filter: GHA + IND, age 15–24, latest year available
- Save lean CSV to `data/ilo_youth_employment.csv`: `country, sector, employment_thousands, year, growth_yoy_pct`

### 7.5 Seed opportunities
- Hand-write ~12 opportunities per country in `scripts/seed_opportunities.py`
- Each opp: `{id, country, title, description, sector, isco_group, required_esco_skills:[uris], wage_floor_local, wage_currency, employment_type, capital_required, credential_required}`
- Examples for Ghana: phone repair shop owner, mobile money agent, digital marketing for small shops, motorcycle courier, tailoring with WhatsApp orders, mid-tier farm hand, etc.
- Write JSON to `data/opportunities_ghana.json`, `data/opportunities_india_rural.json`

---

## 8. Schemas (LOCK these early — many modules depend on them)

### 8.1 Country config YAML
```yaml
country:
  code: GHA
  name: Ghana
  display_name: Ghana (urban informal economy)

languages: [en, tw, fr]
ui_language: en

data_sources:
  wages: ILOSTAT_GHA_2023
  employment: ILOSTAT_EMP_TEMP_SEX_AGE_ECO_NB_A
  automation_baseline: FreyOsborne2017_US

automation_calibration:
  factor: 0.85    # discount US-derived risk by infra constraints
  rationale: "Lower broadband + capital intensity reduces near-term automation in informal sectors"

opportunity_types: [informal_employment, self_employment, micro_enterprise, training_pathway]

credential_taxonomy:
  - id: none
    label: No formal credential
  - id: primary
    label: Primary education
  - id: secondary
    label: Secondary school certificate
  - id: vocational
    label: Vocational training certificate
  - id: tertiary
    label: Tertiary degree

currency:
  code: GHS
  symbol: ₵
  usd_rate: 0.083

opportunities_path: data/opportunities_ghana.json
```

### 8.2 Skill Passport JSON (the main output)
```json
{
  "passport_version": "0.1",
  "user_input_hash": "sha256:...",
  "country_config": "ghana",
  "extracted_at": "2026-04-25T12:00:00Z",
  "skills": [
    {
      "esco_uri": "http://data.europa.eu/esco/skill/...",
      "label": "Mobile device repair",
      "isco_groups": ["7421"],
      "confidence": 0.87,
      "evidence": [
        {"quote": "I've fixed phone screens for 5 years", "span": [42, 78]},
        {"quote": "I troubleshoot software issues", "span": [180, 211]}
      ]
    }
  ],
  "tasks": [
    {
      "task_id": "onet_49-2022.00_T1",
      "statement": "Test electrical circuits and components for continuity using electrical test equipment",
      "weight": 0.30,
      "risk_score": 0.42,
      "risk_band": "medium",
      "supporting_skills": ["http://data.europa.eu/esco/skill/..."]
    }
  ],
  "weighted_automation_exposure": 0.38,
  "uncertainty": {
    "confident_about": ["Mobile device repair", "Multilingual customer service"],
    "unsure_about": ["Python proficiency level", "Business management depth"],
    "missing_info": ["Formal certifications", "Years of monthly income data"]
  }
}
```

### 8.3 Opportunity match JSON
```json
{
  "opportunity_id": "gha_006",
  "title": "Digital sales assistant for small shops",
  "feasibility": "stretch",
  "feasibility_reason": "You have 4 of 6 required skills; need spreadsheet basics and online payment tools",
  "match_score": 0.74,
  "wage_floor_local": 800,
  "wage_currency": "GHS",
  "wage_floor_usd": 66,
  "sector_growth_yoy_pct": 6.2,
  "skills_you_have": ["esco:...", "esco:..."],
  "skills_you_need": ["esco:...", "esco:..."],
  "employment_type": "informal_employment"
}
```

---

## 9. Module specs (API contracts)

### 9.1 `POST /api/extract`
Body: `{text: string, country: "ghana"|"india_rural"}`
Returns: skill list with evidence (see schema 8.2). Use Claude with structured output. Prompt template stored in `backend/modules/skill_extractor.py`.

**Extraction prompt strategy:** Two-pass.
- Pass 1: Claude extracts `[{phrase, type: skill|activity|credential|language, evidence_quote, span}]` from raw user input. Robust to messy/broken English.
- Pass 2: For each phrase, embed → top-5 ESCO matches → Claude picks best match with confidence (0–1) or "none" if no good match.

System prompt for Pass 1:
```
You extract skill phrases, activities, credentials, and languages from informal life-experience text written by youth in low- and middle-income countries. Input may be broken English, mixed-language, fragmented bullets, or voice-transcribed. Extract aggressively. For each extracted item, return the exact quote and character span from the input.

Output schema: [{type: "skill"|"activity"|"credential"|"language", phrase, evidence_quote, span: [start, end]}]

Do not paraphrase the evidence_quote — it must appear verbatim in the input.
```

### 9.2 `POST /api/risk`
Body: `{passport: SkillPassport, country: "ghana"|"india_rural"}`
Returns: passport with `tasks` and `weighted_automation_exposure` populated.

**Logic:**
1. Take the user's `activities` (from extraction) — these are concrete things they do
2. Embed activities, match top-3 against `onet_tasks_emb.npy`
3. For matched tasks, retrieve `risk_score` (already pre-computed)
4. Apply country `automation_calibration.factor`
5. Weights = normalized similarity scores
6. `weighted_automation_exposure = sum(weight_i × calibrated_risk_i)`

### 9.3 `POST /api/opportunities`
Body: `{passport: SkillPassport, country: "ghana"|"india_rural"}`
Returns: ranked list of opportunities with feasibility labels.

**Feasibility logic:**
- Compute `skill_overlap = |passport.skills ∩ opp.required_esco_skills| / |opp.required_esco_skills|`
- If `opp.credential_required` not in passport credentials → unrealistic
- If `opp.capital_required > config.affordable_capital` → unrealistic
- Else if `skill_overlap >= 0.8` → feasible
- Else if `skill_overlap >= 0.5` → stretch (with gap list)
- Else → unrealistic
- Sort by (feasibility band, then match_score)

---

## 10. Build order (timeline — be ruthless)

```
0:00–0:45   Phase 0  Scaffold, run precompute scripts, /health green
0:45–2:30   Phase 1  /api/extract WITH evidence layer + frontend input form
2:30–4:00   Phase 2  /api/risk task-level + RiskBreakdown component
4:00–5:00   Phase 3  /api/opportunities + feasibility filter + OpportunityList
5:00–6:00   Phase 4  Country configs (Ghana + India rural) + ConfigPanel + CountrySwitcher
6:00–7:30   Phase 5  Compare page (split-screen), UncertaintyPanel, polish
7:30–8:30   Phase 6  Messy-input demo path + first end-to-end dry run + deploy to Render
8:30–10:00  Phase 7  Pitch deck + README + 90-sec demo video + second dry run
```

Commit every 30 minutes minimum. Push every hour. Tag `phase-0-done`, `phase-1-done`, etc.

---

## 11. Hard fallback rules

If you find yourself stuck for >20 minutes, fall back. Do not fight.

| Trigger (by time) | Fallback |
|---|---|
| Phase 1 not done by 2:45 | Drop two-pass extraction, use single Claude call with looser schema validation |
| Phase 2 not done by 4:30 | Skip task-level risk; use whole-occupation Frey-Osborne via embedded ESCO occupation match. Note the methodological compromise in the deck. |
| ESCO download fails | Use the cached snapshot at https://huggingface.co/datasets/jjzha/esco (or any public mirror). If all fail, fall back to O*NET-only as the taxonomy. |
| Render deploy fails by 8:00 | Switch to local + ngrok. Don't fight Render. |
| Any UI component blocking | Ship with default shadcn styles. Polish is the LAST thing, not the first. |
| LLM returning bad JSON | Use `instructor` library or repeated retry with schema-in-prompt. Don't write a parser. |

---

## 12. The demo (design backwards from this)

**90-second video, recorded twice. Final cut goes in the deck.**

Beat 1 (0:00–0:15) — Cold open on the messy input box:
```
fix phones 5 yrs
speak twi eng fr
help aunt shop whatsapp
learn python youtube
```
Voiceover: *"This is Amara. To the formal economy, she's invisible."*

Beat 2 (0:15–0:40) — Submit. Show the passport materializing:
- 7 ESCO skills with confidence
- Click one → evidence popover shows the exact quote it came from
- Risk breakdown: 5 tasks, weighted exposure 38%
- Opportunities: 3 ✅, 4 ⚠️, 5 ❌
Voiceover: *"Real skills. Real evidence. Real automation risk at the task level. Honest matching."*

Beat 3 (0:40–1:05) — The country switch. Click "Switch to India Rural."
- Same input, same backend
- ConfigPanel values flip live
- Wages change, opportunities change (now agriculture appears), risk recalibrates
Voiceover: *"Same person. Different country. Different future. Zero code changes."*

Beat 4 (1:05–1:30) — UncertaintyPanel + closing.
- *We're confident about... We're unsure about... Missing info..."*
Voiceover: *"This is infrastructure, not an app. Honest about what it doesn't know. Open for any government, NGO, or training provider to deploy. UNMAPPED."*

**The split-screen Compare page is the deck cover slide.** Build it like the rest of the product depends on it — it does.

---

## 13. Anti-patterns (do NOT do these)

- ❌ Build a policymaker dashboard (module 03 of the brief). It's a trap. Ours is youth-only.
- ❌ Add user accounts, login, persistent storage, DB
- ❌ Try to do live ILOSTAT API calls during demo
- ❌ Add voice input, multilingual UI translation, SMS gateway (mention in "next steps" only)
- ❌ Hand-write a JSON parser instead of using Pydantic + retry
- ❌ Generate aspirational opportunities ("you could be a software engineer at Google!"). The brief explicitly penalizes this.
- ❌ Use synthetic / mocked data anywhere in the actual demo path. Every number on screen must trace to a real source.
- ❌ Polish the UI before all 3 modules return correct JSON end-to-end
- ❌ Add features beyond the 5 differentiators without asking Piya

---

## 14. Operating rules

- **Commit cadence:** every 30 min minimum. Conventional commits (`feat:`, `fix:`, `chore:`). Tag phase completions.
- **Asking vs proceeding:** strategic / scope = ask Piya. Implementation = proceed. If you've debugged the same issue for 20 minutes, ask.
- **Code style:** Black + Ruff for Python (line length 100). Prettier defaults for TS/TSX. Type hints everywhere in Python. Pydantic v2 idioms.
- **Tests:** skip unit tests for hackathon. Smoke tests only — one curl per endpoint, captured in `scripts/smoke.sh`.
- **Errors:** all `/api/*` endpoints return `{ok: false, error: string}` with HTTP 200 (no 500s reaching the frontend) — keeps the demo from crashing.
- **Logs:** use Python `logging`, INFO level by default. No `print`s.
- **Secrets:** only `ANTHROPIC_API_KEY` should be a secret. Everything else committable.
- **Pre-deploy checklist:** before deploying, run end-to-end with both `ghana.yaml` and `india_rural.yaml`. If either is broken, fix before deploying.
- **Demo data freshness:** all data files in `data/` are committed (small enough). Demo must work offline if WiFi flakes.

---

## 15. Quick links

- ESCO download: https://esco.ec.europa.eu/en/use-esco/download
- ESCO API docs: https://esco.ec.europa.eu/en/use-esco/use-esco-services-api
- Frey-Osborne CSV: https://raw.githubusercontent.com/plotly/datasets/master/job-automation-probability.csv
- Frey-Osborne paper: https://oms-www.files.svdcdn.com/production/downloads/academic/The_Future_of_Employment.pdf
- Arntz-Gregory-Zierahn (task-based) paper: https://www.oecd.org/content/dam/oecd/en/publications/reports/2016/05/the-risk-of-automation-for-jobs-in-oecd-countries_g17a27d8/5jlz9h56dvq7-en.pdf
- O*NET tasks: https://www.onetcenter.org/database.html
- ILOSTAT bulk download: https://ilostat.ilo.org/data/bulk/
- Sentence-transformers MiniLM: https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2
- Anthropic Python SDK: https://github.com/anthropics/anthropic-sdk-python
- Reference repo (skill extraction pattern, do not copy wholesale): https://github.com/KonstantinosPetrakis/esco-skill-extractor

---

## 16. Final reminder

The brief asks for **infrastructure**, not an app. Every design decision should be answerable to: *"What does it take to reconfigure this for a different country?"* If the answer is "edit a YAML file" — good. If the answer is "edit code" — wrong, fix it now.

The win condition is the country-switch demo. Everything else serves it.

Now go build.
