# UNMAPPED — slides

> Hack-Nation × World Bank Youth Summit Global AI Hackathon 2026 — Challenge 05
> Markdown source for the 10-slide deck. Render with [Marp](https://marp.app/) or paste into Slidev / Pitch / Keynote.

---

## Slide 1 — Cover

**UNMAPPED**

Open infrastructure for the 600 million youth the formal economy can't see.

> *Same input. Two countries. Two futures. Zero code changes.*

[Background image: split-screen Compare page — Ghana on left, India rural on right, same Amara input box at top centre.]

---

## Slide 2 — The problem

**Amara, 22, peri-urban Accra.**

Repairs phones since 17. Speaks Twi, English, some French. Self-taught Python from YouTube on shared mobile data.

To LinkedIn, the World Bank skills index, ILOSTAT — she does not exist.

She is one of an estimated **~600M LMIC youth** outside formal credentialing systems (ILO World Employment & Social Outlook 2024 — Youth).

---

## Slide 3 — What UNMAPPED is

A **country-agnostic infrastructure layer**, not an app. Three modules, one input.

| Module | In | Out |
|---|---|---|
| `/api/extract` | Messy free-text | ESCO-grounded skills, with **verbatim evidence quotes + char spans** |
| `/api/risk` | Skills + activities | Task-level automation risk, country-calibrated, weighted exposure |
| `/api/opportunities` | Passport + country | Real local opportunities, labelled `feasible / stretch / unrealistic` |

Country-specific assumptions live in YAML. To deploy in a new country: edit one file.

---

## Slide 4 — Differentiator 1: Evidence layer

Every extracted skill cites the **exact text spans** in user input that justified it.

```
Skill: Mobile device repair  (confidence 0.87)
  ↳ "I've fixed phone screens for 5 years"           [42:78]
  ↳ "I troubleshoot software issues"                 [180:211]
```

Click any skill in the passport → popover shows the source quote highlighted in the user's own input. No black-box scoring.

---

## Slide 5 — Differentiator 2: Task-level automation risk

Frey & Osborne (2017) on whole occupations: **47%** of US jobs at high risk.

Arntz, Gregory, Zierahn (OECD, 2016) on tasks within those occupations: **9%**.

We use the task-based methodology. We decompose Amara's work into 5–8 concrete tasks, score each against curated O*NET task statements with Frey-Osborne-derived risk, apply a country **calibration factor**, and surface the breakdown.

For Amara on Ghana config: **weighted exposure 0.47** (medium), driven by repetitive screen replacement and basic phone diagnostics — *not* by multilingual customer service. Switching to India rural recalibrates to **0.45** (factor 0.80) with a different task mix surfacing.

---

## Slide 6 — Differentiator 3: Feasibility filter

The brief explicitly penalizes aspirational matching. Each opportunity gets a one-line reason.

| | Opportunity (Ghana) | Reason |
|---|---|---|
| ✅ | Phone repair micro-enterprise | All required skills covered · capital ₵2,500 within ₵3,000 ceiling |
| ⚠️ | Digital sales assistant for small shops | 3 of 5 skills · training needed for spreadsheets and online payment tools |
| ❌ | Software engineer (formal sector) | Credential gate: requires tertiary; user has secondary |

No "you could be a software engineer at Google!"

---

## Slide 7 — Differentiator 4: Country config visibility

A persistent right-side panel exposes the active country's parameters.

```yaml
country:        Ghana (urban informal economy, Greater Accra focus)
calibration:    × 0.85   # Lower fixed broadband + capital intensity
ui_language:    en       # tw, ga, ew, fr also declared
currency:       ₵ GHS @ 0.0741 USD
data sources:   ILOSTAT_EAR_4MTH_SEX_OCU_NB_A_2023 · FreyOsborne2017_US
```

Switch the country → values flip live. Localizability **as a design feature**, not a slide.

---

## Slide 8 — Differentiator 5: Uncertainty honesty

Bottom of every passport, three buckets:

> **We're confident about:** Mobile device repair, multilingual customer service, Twi-language sales.
> **We're unsure about:** Python proficiency level (self-taught, no project artefacts).
> **Missing info that would improve this:** Formal certifications, monthly income range, business years operational.

Honest infrastructure trusts the user enough to admit what it doesn't know.

---

## Slide 9 — The country switch (the money slide)

[Compare page screenshot — full-width, no bullets.]

Same Amara input. Different country YAML.

| | Ghana | India rural |
|---|---|---|
| Top match (band) | Phone repair micro-enterprise (✅ feasible) | Tailoring at home (⚠️ stretch) |
| Band distribution (Amara) | 4 feasible · 5 stretch · 3 unrealistic | 2 feasible · 6 stretch · 4 unrealistic |
| Risk calibration | × 0.85 | × 0.80 |
| UI language | en | hi |
| Currency | ₵ GHS @ 0.0741 USD | ₹ INR @ 0.01136 USD |
| Capital ceiling | ₵3,000 | ₹8,000 |
| Credential vocab | jhs / shs / vocational | secondary / iti / senior_secondary |
| Opportunity types | self / micro / informal / training | self / micro / informal / training |

Every value above flips from a YAML edit. Zero backend changes.

---

## Slide 10 — Limits + roadmap

**What we don't claim:**

- Hand-curated O*NET subset (~150 tasks), not full coverage
- English UI in v1; YAML language plumbing exists, localized strings out of scope
- Frey-Osborne baseline is US-derived; we calibrate, but the underlying model is the same
- No live ILOSTAT/ESCO calls — all data precomputed, dated, committed
- No persistence; stateless by design

**Roadmap:**

1. Voice input (literacy is uneven; we already accept messy text)
2. UI string localization (`ui_language` is wired; needs translations)
3. Country YAML repository — community-contributed, peer-reviewed configs
4. Government / NGO / training-provider deploy as a hosted service or SDK
5. Add post-2017 risk models (Acemoglu-Restrepo task-level routine vs non-routine)

> **UNMAPPED is infrastructure. Honest about what it doesn't know. Open for any government, NGO, or training provider to deploy.**

---

## Appendix slide — sources

- ESCO v1.2.1 — European Skills/Competences taxonomy (CC-BY 4.0)
- O*NET 28.1 — US Department of Labor task statements (CC-BY 4.0)
- Frey & Osborne, *The Future of Employment* (2017)
- Arntz, Gregory, Zierahn, *The Risk of Automation for Jobs in OECD Countries* (OECD, 2016)
- ILOSTAT bulk download — `EMP_TEMP_SEX_AGE_ECO_NB_A`, country profiles GHA + IND rural 2023
- Ghana: GSS Labour Force Report 2022, GLSS7, MASLOC, NVTI, GSMA SoTI Mobile Money 2024, Bank of Ghana
- India: NSO PLFS 2022-23, MGNREGA notified rates 2024-25, NDDB, RBI BC programme reports, NABARD, NSDC, MNRE PM-KUSUM

Per-opportunity citations: `backend/data/opportunities_<country>.json :: source_note`.
Per-config citations: YAML comments alongside each numeric value.
