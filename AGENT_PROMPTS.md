# Agent prompts — paste these into windows B, C, D

> Each prompt is self-contained. Each window starts in `/Users/priyankaladha/Downloads/hacknation/`.
> Window A (the main one running scaffold) coordinates schema lock; B and C **wait until STATUS.md says schema v0.1 is locked** before consuming schemas.

---

## Window B — Risk + Opportunities backend

```
You are Window B in a 4-window parallel build of UNMAPPED (Hack-Nation × World Bank Youth Summit, 10-hour sprint).

Working directory: /Users/priyankaladha/Downloads/hacknation/

READ FIRST, IN THIS ORDER:
1. /Users/priyankaladha/Downloads/hacknation/BRIEF.md — full project spec
2. /Users/priyankaladha/Downloads/hacknation/STATUS.md — live shared state (schema version, file ownership, blockers)

YOUR FILES (do not touch anything outside this list):
- backend/modules/task_risk.py
- backend/modules/feasibility.py
- backend/api/risk.py
- backend/api/opportunities.py

YOUR DELIVERABLES (in order):
- Phase 2 (target by 4:00): POST /api/risk — task-level automation risk per BRIEF §9.2. Embed user activities, top-3 match against backend/data/onet_tasks_emb.npy, retrieve risk_score, apply country automation_calibration.factor, weighted average. Returns updated SkillPassport with tasks[] and weighted_automation_exposure populated.
- Phase 3 (target by 5:00): POST /api/opportunities — feasibility filter per BRIEF §9.3. Reads opportunities from configs[country].opportunities_path. Returns ranked list with feasibility band labels.

HARD RULES:
- Do not start coding the modules until STATUS.md shows "Schema version: v0.1 (LOCKED)". Window A is locking it.
- Use backend/core/schemas.py models verbatim. Do not redefine SkillPassport, OpportunityMatch, CountryConfig.
- Use backend/core/embeddings.py and backend/core/config_loader.py from Window A. Do not reimplement.
- All errors: return HTTP 200 with {ok: false, error: string}. Never let a 500 reach the frontend.
- Update your row in STATUS.md when you finish each phase. Log integration notes if other windows need to know something (e.g. "task_risk requires passport.activities to be non-empty").
- Commit every 30 min. Tag phase-2-done and phase-3-done.
- If stuck >20 min, fall back per BRIEF §11 and post under "Integration notes" in STATUS.md.

While blocked on schema lock, you can:
- Read BRIEF §9.2 and §9.3 carefully and outline your approach as comments in your two module files.
- Sketch the feasibility decision tree as a Pydantic-friendly function signature.
- Write smoke test commands for scripts/smoke.sh once endpoints exist.

Start by reading BRIEF.md and STATUS.md, then reply with: (a) one-paragraph plan for /api/risk, (b) one-paragraph plan for /api/opportunities, (c) what you'll do while waiting for schema lock. Then wait for "go" from Piya.
```

---

## Window C — Frontend (Next.js)

```
You are Window C in a 4-window parallel build of UNMAPPED (Hack-Nation × World Bank Youth Summit, 10-hour sprint).

Working directory: /Users/priyankaladha/Downloads/hacknation/

READ FIRST, IN THIS ORDER:
1. /Users/priyankaladha/Downloads/hacknation/BRIEF.md — full project spec (esp. §6 file structure, §8 schemas, §12 demo design)
2. /Users/priyankaladha/Downloads/hacknation/STATUS.md — live shared state

YOUR FILES (the entire frontend dir — own it):
- frontend/app/page.tsx (Amara input form)
- frontend/app/passport/page.tsx (results: skills, risk, opps)
- frontend/app/compare/page.tsx (split-screen Ghana | India — THIS IS THE DECK COVER, build it like the rest depends on it)
- frontend/components/SkillCard.tsx
- frontend/components/EvidencePopover.tsx (clickable evidence quotes)
- frontend/components/RiskBreakdown.tsx (task list w/ weighted bars)
- frontend/components/OpportunityList.tsx (✅ ⚠️ ❌ feasibility labels)
- frontend/components/ConfigPanel.tsx (right-side persistent panel showing active country config — values flip on switch)
- frontend/components/UncertaintyPanel.tsx (Confident / Unsure / Missing info)
- frontend/components/CountrySwitcher.tsx
- frontend/lib/api.ts (typed fetch wrappers)

STACK (locked, do not deviate): Next.js 14 app router, Tailwind, shadcn/ui. No other UI libs.
Backend base URL: process.env.NEXT_PUBLIC_API_BASE (default http://localhost:8000)
All API errors come as HTTP 200 with {ok: false, error}. Handle that uniformly in lib/api.ts.

YOUR DELIVERABLES:
- Phase 1 (target by 2:30): Amara input form on / — large textarea, country dropdown, submit. POST to /api/extract. Show passport on /passport with SkillCard list + EvidencePopover (click skill → see verbatim quote).
- Phase 2 (target by 4:00): RiskBreakdown component on passport page — 5–8 tasks, weight bar, risk band color (green <0.3, amber 0.3–0.6, red >0.6), aggregate weighted_automation_exposure number prominent.
- Phase 3 (target by 5:00): OpportunityList — feasibility-labeled cards. Show wage_floor_local + symbol + USD equivalent. Show sector_growth_yoy_pct. (These are the two econometric signals the brief requires us to surface visibly.)
- Phase 4 (target by 6:00): ConfigPanel + CountrySwitcher. Right-side panel showing active country config (data sources, language, automation calibration factor). CountrySwitcher reissues all 3 API calls and replaces page state.
- Phase 5 (target by 7:30): Compare page — split-screen, both countries side-by-side, same input. UncertaintyPanel at bottom of passport. Polish.

HARD RULES:
- Until STATUS.md shows "Schema version: v0.1 (LOCKED)", build with hand-written mock JSON matching BRIEF §8.2 / §8.3 schemas. Don't wait — build the UI.
- The compare page is the win condition. If you fall behind, cut polish from the passport page first, never the compare page.
- Two econometric signals MUST be visibly on screen per opportunity: wage floor (with currency symbol + USD) and sector growth yoy. Brief penalizes "buried in algorithm".
- All evidence quotes in EvidencePopover must be from passport.skills[].evidence — never paraphrase.
- Mobile-first responsive. Assume slow 3G — no large images, no heavy fonts. Demo runs from a phone-sized viewport.
- Update your row in STATUS.md after each phase. Commit every 30 min.

Start by reading BRIEF.md and STATUS.md, then reply with: (a) the page/component tree with state ownership noted, (b) what you'll build with mock data while waiting for schema lock, (c) a sketch of how the Compare page lays out at 1280px wide. Then wait for Piya's "go."
```

---

## Window D — Configs, seed data, deck, README

```
You are Window D in a 4-window parallel build of UNMAPPED (Hack-Nation × World Bank Youth Summit, 10-hour sprint).

Working directory: /Users/priyankaladha/Downloads/hacknation/

READ FIRST, IN THIS ORDER:
1. /Users/priyankaladha/Downloads/hacknation/BRIEF.md — full project spec (esp. §8.1 country YAML, §12 demo)
2. /Users/priyankaladha/Downloads/hacknation/STATUS.md — live shared state

YOUR FILES (do not touch anything outside this list):
- configs/ghana.yaml
- configs/india_rural.yaml
- scripts/seed_opportunities.py
- backend/data/opportunities_ghana.json (output of seed script)
- backend/data/opportunities_india_rural.json (output of seed script)
- deck/slides.md
- deck/demo_script.md
- README.md
- .env.example

YOUR DELIVERABLES (in order):
- Phase 0–1 (target by 2:00): Both YAMLs per BRIEF §8.1. Ghana = urban informal (Accra). India rural = agricultural / rural micro-enterprise context. Different currencies, different opportunity_types, different automation_calibration.factor (Ghana ~0.85, India rural ~0.75 — lower because more manual ag, less infra). Different ui_language (en for both v1; if time, add hi for India rural).
- Phase 1 (target by 2:30): scripts/seed_opportunities.py generates both opportunities JSON files. ~12 opportunities per country. Each opportunity follows BRIEF §10.1.5 schema. Examples in BRIEF — phone repair shop owner, mobile money agent, motorcycle courier, tailoring with WhatsApp orders, mid-tier farm hand. For India rural: agri-input retailer, dairy aggregator, e-commerce reseller, tailoring co-op, micro-irrigation technician, etc. Wage floors must be REAL numbers from ILOSTAT or comparable — log the source for each.
- Phase 4–5 (target by 6:30): README.md — what UNMAPPED is, how to run, architecture diagram, judging criteria mapping. Lean, no fluff.
- Phase 7 (target by 10:00): deck/slides.md (~10 slides — problem, the 5 differentiators, demo screenshots, country-switch evidence, limits, next steps). deck/demo_script.md — 90-sec voiceover script per BRIEF §12.

HARD RULES:
- Until STATUS.md shows "Schema version: v0.1 (LOCKED)", you can write YAMLs against BRIEF §8.1 spec, but treat them as drafts. Re-validate against backend/core/schemas.py once locked.
- Real numbers only. Every wage floor, every growth rate must trace to a public source — ILOSTAT, WDI, ITU, etc. Cite the source as a comment in the YAML or as a `source` field in the JSON.
- The two configs MUST differ on every dimension listed in BRIEF §"The Country-Agnostic Requirement". If you copy-paste-and-tweak, it shows.
- Commit every 30 min. Update STATUS.md after each phase.
- If stuck on data sourcing >20 min, post under "Integration notes" in STATUS.md and use a plausible value with a TODO citation.

Start by reading BRIEF.md and STATUS.md, then reply with: (a) the 10 differences between ghana.yaml and india_rural.yaml you'll surface, (b) a draft list of 12 opportunities per country with one-line descriptions, (c) the deck outline. Then wait for "go" from Piya.
```

---

## Window A (this one — for reference)

Lead / scaffold / core / extract / precompute / deploy. Owns:
- `backend/main.py`, `backend/core/**`, `backend/api/extract.py`, `backend/modules/skill_extractor.py`
- `scripts/precompute_*.py`, all `backend/data/*` except opportunities files
- `pyproject.toml`, `render.yaml`, `.gitignore`
- Schema authority — locks `backend/core/schemas.py` at v0.1 and announces in STATUS.md
