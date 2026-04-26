# UNMAPPED — Likely judge Q&A

> Pre-baked concise answers to the questions judges are most likely to ask after the demo.
> Order is roughly: methodology → scope → ethics → product → engineering → roadmap.
> Read once before judging starts; don't recite. Pick the answer that fits the actual question.

---

## Methodology

**Q. Why ESCO and not O*NET as the primary skills taxonomy?**
ESCO is multilingual (27 EU languages + alt-labels), continuously maintained, and explicitly designed to be portable across labour markets. O*NET is excellent for *task* statements — which we use — but it's US-occupation-coded and doesn't translate cleanly to LMIC informal sectors. ESCO for skills, O*NET for tasks: each does what it's best at.

**Q. Frey & Osborne is from 2017 and US-based. Why use it at all?**
Two reasons. First, it's still the most cited automation-risk dataset with public SOC mappings — judges and policymakers know it, which makes our calibration story legible. Second, we don't use it raw: every value passes through a country-specific calibration factor with a stated rationale (Ghana 0.85, India rural 0.80). The slide explicitly contrasts whole-occupation Frey-Osborne (47% high-risk) against task-based Arntz-Gregory-Zierahn (9%) — we adopted the latter's methodology. The number on screen for Amara is closer to 0.47, not 0.47 × 47%.

**Q. How is the calibration factor chosen — is it just a guess?**
It's defended in the YAML's `rationale` field, with a public source. Ghana 0.85: lower fixed broadband (~22% per ITU 2023) and capital intensity reduce near-term automation in informal urban services. India rural 0.80: bimodal — manual ag suppresses automation (pulls down), while CSC/UPI/Jio digitize clerical roles fast (pulls up). Net 0.80 reflects the agricultural-labor weighting of the Bihar persona. A clerical-weighted profile would warrant a different factor — the YAML rationale flags this explicitly.

**Q. Where do the wage floors come from?**
Each opportunity has a `source_note` citing a public dataset: ILOSTAT GHA 2023, Ghana Statistical Service GLSS7, MGNREGA notified rates 2024-25 (Bihar), NDDB / Amul cooperative reports, NSDC Sector Skill Council wage tables, RBI Banking Correspondent reports, MNRE PM-KUSUM, MoHFW ASHA programme. Citations are in the JSON, visible to anyone auditing.

**Q. Are the sector growth numbers real?**
Yes. They come from `backend/data/ilo_youth_employment.csv` — ILOSTAT EMP_TEMP_SEX_AGE_ECO_NB_A bulk indicator, GHA + IND rural disaggregation, 2023 vs 2022. Each opportunity's `sector` string matches one of 12 ISIC categories in that csv exactly, and `sector_growth_yoy_pct` is denormalised at seed time so there's no drift.

**Q. Why hand-curated O*NET tasks instead of the full set?**
Full O*NET is ~17,000 tasks, dominated by US white-collar occupations irrelevant to a Ghanaian phone-repair worker. We hand-curated 151 task statements weighted toward LMIC-relevant occupations: phone/electronics repair, retail, customer service, agriculture, food prep, tailoring, transport, construction trades, basic digital. The curation provenance (SOC code, Frey-Osborne mapping, per-task adjustment) lives at `backend/data/onet_tasks_curation.json` for inspection.

---

## Scope and ethics

**Q. Could this make Amara feel worse — telling her things have automation risk?**
It can, and that's why the uncertainty panel and the feasibility filter matter. We don't say "your job will go away in 5 years." We say "these 3 tasks are exposed, these 2 are not." We surface what would *reduce* her risk (training pathways, opportunity diversification) alongside the risk number. We tested with informal-economy framing precisely so the read isn't "you're doomed" but "here's where to invest your effort."

**Q. Aren't you just reinforcing existing labour patterns by recommending phone repair, mobile money, and tailoring?**
The `feasibility filter` is the answer. Stretch and unrealistic bands surface explicitly — including the upward path. For the Amara fixture, "Software engineer (formal sector)" appears as ❌ unrealistic with the reason "credential gate: requires tertiary; user has secondary." That's not aspirational fluff, it's a navigable signal. *Then* the system proposes feasible / stretch options that build toward the unrealistic ones (training_pathway opps like Skill India PMKVY are first-class).

**Q. What about gender, caste, disability, language status — those affect opportunity access more than skills.**
Acknowledged limit. The current YAML schema captures `languages` and `credential_taxonomy`, but not gender / caste / disability / migration status. These could be additional gates in the feasibility module — the architecture supports it; we deliberately scoped them out of v1 because mishandled they create harm. Adding them requires real-world co-design with affected populations, not a 10-hour build. It's in the roadmap.

**Q. Could a government use this to restrict opportunity rather than expand it?**
Any tool can be misused. Three things mitigate: the source code and configs are open, the data sources and calibration rationale are auditable in plain text, and the system never returns a single ranked list — it returns three explicit bands with reasons. A government deploying UNMAPPED can't quietly hide options; the unrealistic band makes them visible *with the reason*.

**Q. The user inputs free text. How do you handle PII / privacy?**
There's no persistence. No accounts, no DB, no log retention beyond the FastAPI standard request log (which doesn't include the body). Each request is stateless. The only outbound call is to the Anthropic API for the extractor pass; we use Claude Sonnet 4.6 with no fine-tuning and no training-on-content opt-in. For a production deployment, the deployer is responsible for adding consent + data-handling appropriate to their jurisdiction.

---

## Product

**Q. What does an actual deployment look like — is this a SaaS, an SDK, a hosted demo?**
Infrastructure layer. The realistic deployment is: (a) a national skills agency or NGO clones the repo, (b) writes a country YAML using their local taxonomies and wage data, (c) writes their seed opportunities with cited wages, (d) runs it as an internal API. The frontend is a reference UI; partners would skin it. The 5 differentiators are non-negotiable for the methodology to hold.

**Q. Why isn't this just a job board?**
A job board is matching, not infrastructure. Job boards don't expose calibration factors, don't surface evidence per skill, don't tell you what they don't know. They optimise for engagement, we optimise for honest signal. The country-switch demo is the clearest distinction: the same input produces different outputs because the *infrastructure* is parameterised — not because we tagged opportunities by region.

**Q. How does someone actually get a job through this — there's no application flow?**
Out of scope by design. UNMAPPED produces a portable skills passport (JSON) and an honest opportunity match. The application flow belongs to the deploying partner: an agency feeds these into existing case-management software, an NGO uses them in counselling sessions, a training provider uses them to recommend cohorts. We're the layer below those products.

**Q. The compare page shows Amara's Ghana profile doesn't fit India rural — isn't that a failure?**
No, it's the point. Same input, different country, **honest mismatch**. India rural's feasibility output for Amara is mostly stretch / unrealistic because she's a Ghanaian urban informal-services profile. A system that returned 12 confident matches everywhere would be lying. The country-agnostic infrastructure has to be *honest about country-fit*, not just multilingual.

---

## Engineering

**Q. Why FastAPI + numpy cosine instead of a vector DB?**
ESCO is ~1,020 skills, O*NET curation is 151 tasks, opportunities are 24. That's ~1,200 vectors total at 384 dims — 1.8 MB. A vector DB is overhead; numpy cosine is faster, deterministic, and keeps the deploy footprint to one Render service. If we scaled to 100K vectors we'd revisit, but for the canonical taxonomies this is the right call.

**Q. Why MiniLM-L6-v2 over a bigger embedding model?**
384 dims, ~80 MB on disk, runs CPU-only on Render's starter plan, English-good-enough-for-ESCO-labels. Bigger models give marginal gains on label-to-label match and would 5x the deploy footprint. Locked stack decision.

**Q. The ESCO snapshot is only 1,020 skills, not the full 13.8K. Why?**
We use ESCO's public search API (no full zip download — that path was unreliable in our build window). Each query persists in `source_query` for transparency. 1,020 is enough to cover the LMIC-relevant skill space for our two reference countries. Production would either pull the full zip or use ESCO's bulk download.

**Q. What's the latency / cost?**
Cold ~37s (most of which is the Claude two-pass extraction); warm ~22s after Anthropic prompt caching kicks in. Caching pays back at the 3rd request. Anthropic per-call cost is well under 1¢ at the prompt sizes we're using.

**Q. How is the country YAML actually validated?**
Pydantic v2 (`backend/core/schemas.py :: CountryConfig`) with `extra="forbid"` and field-level constraints (`automation_calibration.factor` ∈ [0, 1.5], `confidence` ∈ [0, 1], etc.). The config loader fails loud on schema drift; we'd rather a deploy fail at startup than serve mis-calibrated risk to users.

---

## Roadmap

**Q. What would v2 look like?**
Five priorities, in order:
1. **Voice input** — literacy is uneven; messy text is a half-measure.
2. **Localized UI strings** — `ui_language` is wired in YAML; needs translation work.
3. **Country YAML repository** — community-contributed, peer-reviewed configs (peer review is the load-bearing word).
4. **Demographic gates** — gender / caste / disability / migration status, designed *with* affected populations, not for them.
5. **Acemoglu-Restrepo task-level model** — newer than Frey-Osborne (2017), distinguishes routine vs. non-routine tasks within occupations.

**Q. Why isn't the user input multilingual?**
The Claude extractor handles broken English, mixed-language phrases, and voice-transcribed text robustly today. What we *don't* have is multilingual *UI* (button labels, headings, error messages). That's a translation problem, not an AI problem, and we scoped it out of the 10-hour build with the plumbing in place.

**Q. Does this generalise beyond youth?**
The architecture generalises. The seed opportunities and the curated O*NET task list are both weighted toward youth-relevant occupations and entry-level wage bands. For older workers we'd revisit those two artefacts; the schema, the calibration model, and the evidence layer are population-agnostic.

---

## If you only have 30 seconds

> "We're an open infrastructure layer. Three modules — extract, risk, opportunities — each parameterised by a country YAML. Honest evidence, task-level risk methodology, feasibility-banded matching, and an uncertainty panel that admits what we don't know. The country-switch demo is the differentiator: same input, different YAML, different output, zero code changes. Built for the 600 million LMIC youth the formal economy can't see."
