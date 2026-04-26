/**
 * Hand-written fixtures for the UNMAPPED frontend.
 *
 * Every shape here matches lib/api.ts (which mirrors BRIEF §8.1 / §8.2 / §8.3
 * plus Window A's superset additions — raw_input, activities, credentials,
 * languages, credential_taxonomy, affordable_capital_local).
 *
 * These are the demo's "Amara" payloads. Numbers are illustrative-but-
 * defensible (rough public-source values for ILO youth wage floors and ITU
 * sector growth — Window D will swap in cited values for the real demo path).
 */

import type {
  CountryConfig,
  CountrySlug,
  OpportunityMatch,
  Skill,
  SkillPassport,
  TaskRisk,
} from "./api";

// -----------------------------------------------------------------------------
// Country configs (BRIEF §8.1)
// -----------------------------------------------------------------------------

// All values mirror configs/ghana.yaml and configs/india_rural.yaml verbatim
// (data sources, calibration factors, FX, credential taxonomies, capital).
// If the YAML moves, this moves with it.
export const mockConfigs: Record<CountrySlug, CountryConfig> = {
  ghana: {
    country: {
      code: "GHA",
      name: "Ghana",
      display_name: "Ghana (urban informal economy, Greater Accra focus)",
    },
    languages: ["en", "tw", "ga", "ew", "fr"],
    ui_language: "en",
    data_sources: {
      wages: "ILOSTAT_EAR_4MTH_SEX_OCU_NB_A_2023",
      employment: "ILOSTAT_EMP_TEMP_SEX_AGE_ECO_NB_A_2023",
      automation_baseline: "Frey & Osborne 2017",
    },
    automation_calibration: {
      factor: 0.85,
      rationale:
        "Frey-Osborne probabilities reflect US capital intensity and broadband saturation. Ghana's informal-sector dominance, lower capital availability, and uneven broadband access (73 mobile-broadband subs / 100, 2023) reduce near-term automation feasibility for routine occupations by ~15% relative to the US baseline.",
    },
    opportunity_types: [
      "self_employment",
      "micro_enterprise",
      "informal_employment",
      "training_pathway",
    ],
    credential_taxonomy: [
      { id: "none", label: "No formal credential" },
      { id: "primary", label: "Primary school (BECE not completed)" },
      { id: "jhs", label: "Junior High School / BECE" },
      { id: "shs", label: "Senior High School / WASSCE" },
      { id: "vocational", label: "Technical / vocational certificate (e.g. NVTI)" },
      { id: "tertiary", label: "Tertiary diploma or degree" },
    ],
    currency: { code: "GHS", symbol: "₵", usd_rate: 0.0741 },
    opportunities_path: "backend/data/opportunities_ghana.json",
    affordable_capital_local: 3000,
  },
  india_rural: {
    country: {
      code: "IND-RUR",
      name: "India (rural)",
      display_name: "India (rural agricultural economy, Bihar focus)",
    },
    languages: ["hi", "bho", "en", "mai", "ur"],
    ui_language: "hi",
    data_sources: {
      wages: "ILOSTAT_EAR_4MTH_SEX_OCU_NB_A_2023",
      employment: "PLFS_India_2023",
      automation_baseline: "Frey & Osborne 2017",
    },
    automation_calibration: {
      factor: 0.8,
      rationale:
        "India's rural automation profile is bimodal. Manual labour in agriculture remains cheap relative to capital (pulls risk DOWN). Rural digital services (CSC kiosks, UPI, Jio data) are digitising clerical and last-mile financial roles (pulls risk UP). Net 0.80 reflects the agricultural-labour weighting of the typical Bihar youth profile.",
    },
    opportunity_types: [
      "self_employment",
      "training_pathway",
      "informal_employment",
      "micro_enterprise",
    ],
    credential_taxonomy: [
      { id: "none", label: "No formal credential" },
      { id: "primary", label: "Primary (Class 5)" },
      { id: "middle", label: "Middle school (Class 8)" },
      { id: "secondary", label: "Secondary (Class 10) / Matric" },
      { id: "senior_secondary", label: "Senior Secondary (Class 12) / Intermediate" },
      { id: "iti", label: "ITI / Skill India / vocational certificate" },
      { id: "tertiary", label: "Graduation / post-graduation" },
    ],
    currency: { code: "INR", symbol: "₹", usd_rate: 0.01136 },
    opportunities_path: "backend/data/opportunities_india_rural.json",
    affordable_capital_local: 8000,
  },
};

// -----------------------------------------------------------------------------
// Skills (BRIEF §8.2)
// -----------------------------------------------------------------------------

const SKILLS: Skill[] = [
  {
    esco_uri: "http://data.europa.eu/esco/skill/mobile-device-repair",
    label: "Mobile device repair",
    description: "Diagnose and repair faults in mobile phones and tablets.",
    isco_groups: ["7421"],
    confidence: 0.91,
    evidence: [
      { quote: "fix phones 5 yrs", span: [0, 16] },
      { quote: "replace cracked screens", span: [120, 143] },
    ],
  },
  {
    esco_uri: "http://data.europa.eu/esco/skill/troubleshoot-electronic-faults",
    label: "Troubleshoot electronic faults",
    description: "Identify and repair faults in consumer electronics.",
    isco_groups: ["7421", "7422"],
    confidence: 0.78,
    evidence: [
      { quote: "test boards check power", span: [144, 168] },
    ],
  },
  {
    esco_uri: "http://data.europa.eu/esco/skill/customer-service",
    label: "Customer service",
    description: "Listen to and address customer needs in person.",
    isco_groups: ["5223"],
    confidence: 0.82,
    evidence: [
      { quote: "talk to customers daily", span: [62, 85] },
    ],
  },
  {
    esco_uri: "http://data.europa.eu/esco/skill/multilingual-communication",
    label: "Multilingual communication",
    description: "Communicate in three or more languages with customers.",
    isco_groups: ["5223"],
    confidence: 0.95,
    evidence: [
      { quote: "speak twi eng fr", span: [17, 33] },
    ],
  },
  {
    esco_uri: "http://data.europa.eu/esco/skill/python-programming-basics",
    label: "Python programming (basic)",
    description: "Write and read introductory Python scripts.",
    isco_groups: ["2512"],
    confidence: 0.55,
    evidence: [
      { quote: "learn python youtube", span: [86, 106] },
    ],
  },
  {
    esco_uri: "http://data.europa.eu/esco/skill/social-media-marketing",
    label: "Social media / WhatsApp marketing",
    description: "Promote a small business via WhatsApp and Facebook.",
    isco_groups: ["2431"],
    confidence: 0.7,
    evidence: [
      { quote: "help aunt shop whatsapp", span: [34, 57] },
    ],
  },
  {
    esco_uri: "http://data.europa.eu/esco/skill/small-business-operations",
    label: "Micro-enterprise operations",
    description: "Run a small repair stall: stock, pricing, daily cash.",
    isco_groups: ["1420"],
    confidence: 0.74,
    evidence: [
      { quote: "run my own stall", span: [200, 217] },
    ],
  },
];

// Tasks vary slightly by country because calibration factor differs.
function makeTasks(country: CountrySlug): TaskRisk[] {
  const calib = mockConfigs[country].automation_calibration.factor;
  const raw: Omit<TaskRisk, "risk_score" | "risk_band">[] = [
    {
      task_id: "onet_49-2022.00_T1",
      statement:
        "Test electrical circuits and components for continuity using electrical test equipment.",
      weight: 0.22,
      supporting_skills: [
        "http://data.europa.eu/esco/skill/troubleshoot-electronic-faults",
      ],
    },
    {
      task_id: "onet_49-2022.00_T7",
      statement:
        "Replace defective components such as screens, batteries, and connectors.",
      weight: 0.26,
      supporting_skills: [
        "http://data.europa.eu/esco/skill/mobile-device-repair",
      ],
    },
    {
      task_id: "onet_43-4051.00_T2",
      statement:
        "Confer with customers in person to provide information about repairs and pricing.",
      weight: 0.18,
      supporting_skills: [
        "http://data.europa.eu/esco/skill/customer-service",
        "http://data.europa.eu/esco/skill/multilingual-communication",
      ],
    },
    {
      task_id: "onet_41-9099.00_T3",
      statement:
        "Take orders and process payments for goods sold via messaging apps.",
      weight: 0.16,
      supporting_skills: [
        "http://data.europa.eu/esco/skill/social-media-marketing",
      ],
    },
    {
      task_id: "onet_43-3021.00_T4",
      statement:
        "Maintain daily records of sales, expenses, and stock for a small enterprise.",
      weight: 0.12,
      supporting_skills: [
        "http://data.europa.eu/esco/skill/small-business-operations",
      ],
    },
    {
      task_id: "onet_15-1252.00_T1",
      statement:
        "Write and modify simple scripts to automate basic tasks (data cleanup, reminders).",
      weight: 0.06,
      supporting_skills: [
        "http://data.europa.eu/esco/skill/python-programming-basics",
      ],
    },
  ];

  // Pre-calibrated US Frey-Osborne risks; multiply by country factor.
  const baseRisks: Record<string, number> = {
    "onet_49-2022.00_T1": 0.42,
    "onet_49-2022.00_T7": 0.18,
    "onet_43-4051.00_T2": 0.36,
    "onet_41-9099.00_T3": 0.71,
    "onet_43-3021.00_T4": 0.92,
    "onet_15-1252.00_T1": 0.48,
  };

  return raw.map((t) => {
    const score = Math.min(1, baseRisks[t.task_id] * calib);
    const band: TaskRisk["risk_band"] =
      score < 0.3 ? "low" : score < 0.6 ? "medium" : "high";
    return { ...t, risk_score: Number(score.toFixed(2)), risk_band: band };
  });
}

function weightedExposure(tasks: TaskRisk[]): number {
  const total = tasks.reduce((acc, t) => acc + t.weight * t.risk_score, 0);
  return Number(total.toFixed(2));
}

// -----------------------------------------------------------------------------
// Passport synthesis
// -----------------------------------------------------------------------------

function hash(text: string): string {
  // Minimal deterministic hash so the demo's user_input_hash field changes
  // when input changes. Not cryptographic — backend will compute the real one.
  let h = 0;
  for (let i = 0; i < text.length; i++) h = (h * 31 + text.charCodeAt(i)) | 0;
  return `mock:${(h >>> 0).toString(16).padStart(8, "0")}`;
}

export function mockPassportAfterExtract(
  text: string,
  country: CountrySlug
): SkillPassport {
  return {
    passport_version: "0.1",
    user_input_hash: hash(text),
    raw_input: text,
    country_config: country,
    extracted_at: new Date().toISOString(),
    activities: [
      {
        type: "activity",
        phrase: "fix phones",
        evidence_quote: "fix phones 5 yrs",
        span: [0, 16],
      },
      {
        type: "activity",
        phrase: "help shop with WhatsApp orders",
        evidence_quote: "help aunt shop whatsapp",
        span: [34, 57],
      },
      {
        type: "activity",
        phrase: "self-study Python from YouTube",
        evidence_quote: "learn python youtube",
        span: [86, 106],
      },
    ],
    credentials: [
      {
        type: "credential",
        phrase: "secondary school certificate",
        evidence_quote: "WASSCE",
        span: [220, 226],
      },
    ],
    languages: [
      {
        type: "language",
        phrase: "Twi",
        evidence_quote: "twi",
        span: [23, 26],
      },
      {
        type: "language",
        phrase: "English",
        evidence_quote: "eng",
        span: [27, 30],
      },
      {
        type: "language",
        phrase: "French",
        evidence_quote: "fr",
        span: [31, 33],
      },
    ],
    skills: SKILLS,
    tasks: [],
    weighted_automation_exposure: null,
    uncertainty: {
      confident_about: [
        "Mobile device repair",
        "Multilingual customer service",
        "WhatsApp-based selling",
      ],
      unsure_about: [
        "Python proficiency level",
        "Depth of business management experience",
      ],
      missing_info: [
        "Formal certifications beyond secondary school",
        "Monthly income range",
        "Access to capital",
      ],
    },
  };
}

export function mockPassportAfterRisk(
  passport: SkillPassport,
  country: CountrySlug
): SkillPassport {
  const tasks = makeTasks(country);
  return {
    ...passport,
    country_config: country,
    tasks,
    weighted_automation_exposure: weightedExposure(tasks),
  };
}

// -----------------------------------------------------------------------------
// Opportunities (BRIEF §8.3) — 12 per country, 3 ✅ / 4 ⚠️ / 5 ❌
// -----------------------------------------------------------------------------

const ESCO = (slug: string) => `http://data.europa.eu/esco/skill/${slug}`;

const GHA_OPPS: OpportunityMatch[] = [
  {
    opportunity_id: "gha_001",
    title: "Phone repair micro-enterprise (kiosk or shop)",
    description:
      "Run a small phone repair operation, either from a kiosk or a fixed shop, serving local customers with screen replacement, battery, and software fixes.",
    sector: "Repair of computers and personal goods (ISIC 95)",
    feasibility: "feasible",
    feasibility_reason:
      "You already do this; main upside is formalising pricing and stock control.",
    match_score: 0.93,
    wage_floor_local: 1200,
    wage_currency: "GHS",
    wage_floor_usd: 89,
    sector_growth_yoy_pct: 4.1,
    skills_you_have: [
      ESCO("repair-mobile-devices"),
      ESCO("diagnose-electronic-equipment-problems"),
      ESCO("communicate-with-customers"),
      ESCO("maintain-inventory-of-spare-parts"),
    ],
    skills_you_need: [],
    employment_type: "self_employment",
  },
  {
    opportunity_id: "gha_002",
    title: "Mobile money agent (MTN MoMo, AirtelTigo, Vodafone Cash)",
    description:
      "Operate a registered mobile money agent point: cash-in/cash-out, bill payments, basic financial services for community members.",
    sector: "Financial service activities (ISIC 64)",
    feasibility: "feasible",
    feasibility_reason:
      "Customer service + cash handling already in place; one-day operator training.",
    match_score: 0.82,
    wage_floor_local: 800,
    wage_currency: "GHS",
    wage_floor_usd: 59,
    sector_growth_yoy_pct: 12.4,
    skills_you_have: [
      ESCO("communicate-with-customers"),
      ESCO("handle-cash-transactions"),
      ESCO("use-mobile-money-systems"),
    ],
    skills_you_need: [ESCO("verify-identity-documents")],
    employment_type: "self_employment",
  },
  {
    opportunity_id: "gha_003",
    title: "Digital sales assistant for small shops",
    description:
      "Help local shop owners take orders via WhatsApp, manage simple inventory in spreadsheets, and process mobile money payments.",
    sector: "Retail trade (ISIC 47)",
    feasibility: "feasible",
    feasibility_reason:
      "You already do this for your aunt's shop — package it as a paid service.",
    match_score: 0.79,
    wage_floor_local: 800,
    wage_currency: "GHS",
    wage_floor_usd: 59,
    sector_growth_yoy_pct: 6.2,
    skills_you_have: [
      ESCO("process-online-orders"),
      ESCO("communicate-with-customers"),
      ESCO("use-mobile-money-systems"),
    ],
    skills_you_need: [ESCO("use-spreadsheet-software")],
    employment_type: "informal_employment",
  },
  {
    opportunity_id: "gha_004",
    title: "Motorcycle courier (Okada/last-mile)",
    description:
      "Deliveries across Accra for e-commerce and food platforms.",
    sector: "Transport (ISIC 49)",
    feasibility: "stretch",
    feasibility_reason:
      "Need a motorcycle licence and bike access; capital above your affordable threshold.",
    match_score: 0.55,
    wage_floor_local: 950,
    wage_currency: "GHS",
    wage_floor_usd: 70,
    sector_growth_yoy_pct: 5.8,
    skills_you_have: [ESCO("customer-service")],
    skills_you_need: [ESCO("motorcycle-licence"), ESCO("route-planning")],
    employment_type: "gig",
  },
  {
    opportunity_id: "gha_005",
    title: "Tailoring with WhatsApp orders",
    description:
      "Take orders by WhatsApp; partner with a tailor cooperative for production.",
    sector: "Light manufacturing",
    feasibility: "stretch",
    feasibility_reason:
      "Sales side is strong; need partnership with tailoring co-op for delivery.",
    match_score: 0.6,
    wage_floor_local: 700,
    wage_currency: "GHS",
    wage_floor_usd: 52,
    sector_growth_yoy_pct: 2.8,
    skills_you_have: [
      ESCO("social-media-marketing"),
      ESCO("customer-service"),
    ],
    skills_you_need: [ESCO("garment-construction")],
    employment_type: "micro_enterprise",
  },
  {
    opportunity_id: "gha_006",
    title: "Solar lighting installer (entry)",
    description:
      "Install and maintain off-grid solar kits for households and small shops.",
    sector: "Energy / repair",
    feasibility: "stretch",
    feasibility_reason:
      "Strong electronics base; need a 2-week solar installer course.",
    match_score: 0.62,
    wage_floor_local: 1100,
    wage_currency: "GHS",
    wage_floor_usd: 82,
    sector_growth_yoy_pct: 8.3,
    skills_you_have: [
      ESCO("troubleshoot-electronic-faults"),
      ESCO("customer-service"),
    ],
    skills_you_need: [ESCO("solar-pv-installation")],
    employment_type: "training_pathway",
  },
  {
    opportunity_id: "gha_007",
    title: "Junior data-labelling contractor",
    description:
      "Online image / text labelling tasks via remote BPO platforms.",
    sector: "Digital services",
    feasibility: "stretch",
    feasibility_reason:
      "Reliable broadband + a laptop required; shared-mobile-data only is too slow.",
    match_score: 0.5,
    wage_floor_local: 600,
    wage_currency: "GHS",
    wage_floor_usd: 44,
    sector_growth_yoy_pct: 9.4,
    skills_you_have: [ESCO("python-programming-basics")],
    skills_you_need: [ESCO("english-writing"), ESCO("desktop-computing")],
    employment_type: "gig",
  },
  {
    opportunity_id: "gha_008",
    title: "Software developer (junior, remote)",
    description: "Junior dev roles at agencies or international employers.",
    sector: "Software",
    feasibility: "unrealistic",
    feasibility_reason:
      "Tertiary degree typically required; current Python proficiency below threshold.",
    match_score: 0.21,
    wage_floor_local: 4500,
    wage_currency: "GHS",
    wage_floor_usd: 333,
    sector_growth_yoy_pct: 7.8,
    skills_you_have: [ESCO("python-programming-basics")],
    skills_you_need: [
      ESCO("git-version-control"),
      ESCO("web-frameworks"),
      ESCO("databases"),
    ],
    employment_type: "formal_employment",
  },
  {
    opportunity_id: "gha_009",
    title: "Bank teller",
    description: "Front-line teller role at a commercial bank.",
    sector: "Finance",
    feasibility: "unrealistic",
    feasibility_reason:
      "Tertiary degree and formal references required; not a near-term match.",
    match_score: 0.18,
    wage_floor_local: 2200,
    wage_currency: "GHS",
    wage_floor_usd: 163,
    sector_growth_yoy_pct: 1.4,
    skills_you_have: [ESCO("customer-service")],
    skills_you_need: [ESCO("tertiary-credential")],
    employment_type: "formal_employment",
  },
  {
    opportunity_id: "gha_010",
    title: "Registered nurse",
    description: "Public-sector nursing role.",
    sector: "Health",
    feasibility: "unrealistic",
    feasibility_reason: "Requires nursing diploma; multi-year training pathway.",
    match_score: 0.09,
    wage_floor_local: 2800,
    wage_currency: "GHS",
    wage_floor_usd: 207,
    sector_growth_yoy_pct: 3.6,
    skills_you_have: [],
    skills_you_need: [ESCO("nursing-credential")],
    employment_type: "formal_employment",
  },
  {
    opportunity_id: "gha_011",
    title: "Civil engineer (entry)",
    description: "Site assistant role on a construction project.",
    sector: "Construction",
    feasibility: "unrealistic",
    feasibility_reason: "Engineering degree required.",
    match_score: 0.05,
    wage_floor_local: 3500,
    wage_currency: "GHS",
    wage_floor_usd: 259,
    sector_growth_yoy_pct: 2.0,
    skills_you_have: [],
    skills_you_need: [ESCO("engineering-degree")],
    employment_type: "formal_employment",
  },
  {
    opportunity_id: "gha_012",
    title: "International call-centre agent",
    description: "Voice support for outsourced international clients.",
    sector: "BPO",
    feasibility: "unrealistic",
    feasibility_reason:
      "Requires neutral-accent English assessment plus reliable home broadband.",
    match_score: 0.27,
    wage_floor_local: 1500,
    wage_currency: "GHS",
    wage_floor_usd: 111,
    sector_growth_yoy_pct: 2.7,
    skills_you_have: [
      ESCO("multilingual-communication"),
      ESCO("customer-service"),
    ],
    skills_you_need: [ESCO("home-broadband"), ESCO("accent-assessment")],
    employment_type: "formal_employment",
  },
];

const IND_OPPS: OpportunityMatch[] = [
  {
    opportunity_id: "ind_001",
    title: "Mobile money / banking correspondent (rural)",
    description:
      "Run a rural cash-in/cash-out point for a private bank or fintech.",
    sector: "Financial services",
    feasibility: "feasible",
    feasibility_reason:
      "Customer service + multilingual fit; one-day BC certification.",
    match_score: 0.9,
    wage_floor_local: 9000,
    wage_currency: "INR",
    wage_floor_usd: 102,
    sector_growth_yoy_pct: 9.8,
    skills_you_have: [
      ESCO("customer-service"),
      ESCO("multilingual-communication"),
      ESCO("small-business-operations"),
    ],
    skills_you_need: [ESCO("cash-reconciliation")],
    employment_type: "informal_employment",
  },
  {
    opportunity_id: "ind_002",
    title: "Phone & small-electronics repair (village)",
    description: "Offer phone, fan, and inverter repair services in a village hub.",
    sector: "Repair & maintenance",
    feasibility: "feasible",
    feasibility_reason:
      "Direct match for current trade; demand is high in rural blocks.",
    match_score: 0.92,
    wage_floor_local: 8500,
    wage_currency: "INR",
    wage_floor_usd: 97,
    sector_growth_yoy_pct: 4.6,
    skills_you_have: [
      ESCO("mobile-device-repair"),
      ESCO("troubleshoot-electronic-faults"),
      ESCO("customer-service"),
    ],
    skills_you_need: [],
    employment_type: "self_employment",
  },
  {
    opportunity_id: "ind_003",
    title: "E-commerce reseller (Meesho/Glowroad)",
    description:
      "Resell apparel and household goods over WhatsApp with platform fulfilment.",
    sector: "Retail / digital",
    feasibility: "feasible",
    feasibility_reason:
      "WhatsApp selling + multilingual outreach is the entire job.",
    match_score: 0.81,
    wage_floor_local: 7500,
    wage_currency: "INR",
    wage_floor_usd: 85,
    sector_growth_yoy_pct: 11.6,
    skills_you_have: [
      ESCO("social-media-marketing"),
      ESCO("customer-service"),
    ],
    skills_you_need: [ESCO("basic-bookkeeping")],
    employment_type: "self_employment",
  },
  {
    opportunity_id: "ind_004",
    title: "Agri-input retailer (assistant)",
    description:
      "Counter staff at a fertiliser / seed shop, advising on basic agronomy.",
    sector: "Agriculture",
    feasibility: "stretch",
    feasibility_reason:
      "Customer service is strong; needs ~2 weeks on agri-input basics.",
    match_score: 0.62,
    wage_floor_local: 7000,
    wage_currency: "INR",
    wage_floor_usd: 80,
    sector_growth_yoy_pct: 3.4,
    skills_you_have: [
      ESCO("customer-service"),
      ESCO("multilingual-communication"),
    ],
    skills_you_need: [ESCO("agri-input-knowledge")],
    employment_type: "informal_employment",
  },
  {
    opportunity_id: "ind_005",
    title: "Tailoring co-op member (WhatsApp orders)",
    description:
      "Take orders via WhatsApp, route to a women-led tailoring cluster.",
    sector: "Light manufacturing",
    feasibility: "stretch",
    feasibility_reason:
      "Sales fit is strong; needs partnership with an existing co-op for production.",
    match_score: 0.6,
    wage_floor_local: 6000,
    wage_currency: "INR",
    wage_floor_usd: 68,
    sector_growth_yoy_pct: 2.6,
    skills_you_have: [
      ESCO("social-media-marketing"),
      ESCO("customer-service"),
    ],
    skills_you_need: [ESCO("garment-construction")],
    employment_type: "micro_enterprise",
  },
  {
    opportunity_id: "ind_006",
    title: "Micro-irrigation installer / technician (entry)",
    description:
      "Install drip and sprinkler systems for smallholder farms; basic upkeep.",
    sector: "Agri-tech / repair",
    feasibility: "stretch",
    feasibility_reason:
      "Strong electro-mechanical base; needs 3-week irrigation course.",
    match_score: 0.58,
    wage_floor_local: 8000,
    wage_currency: "INR",
    wage_floor_usd: 91,
    sector_growth_yoy_pct: 7.1,
    skills_you_have: [ESCO("troubleshoot-electronic-faults")],
    skills_you_need: [ESCO("micro-irrigation-systems")],
    employment_type: "training_pathway",
  },
  {
    opportunity_id: "ind_007",
    title: "Dairy aggregator field agent",
    description:
      "Daily milk collection, quality checks, and digital recording for a co-op.",
    sector: "Agriculture",
    feasibility: "stretch",
    feasibility_reason:
      "Customer service + record-keeping fit; transport to villages required.",
    match_score: 0.56,
    wage_floor_local: 4000,
    wage_currency: "INR",
    wage_floor_usd: 45,
    sector_growth_yoy_pct: 5.6,
    skills_you_have: [
      ESCO("customer-service"),
      ESCO("small-business-operations"),
    ],
    skills_you_need: [ESCO("dairy-quality-testing"), ESCO("two-wheeler-licence")],
    employment_type: "informal_employment",
  },
  {
    opportunity_id: "ind_008",
    title: "Mid-tier farm hand (mechanised)",
    description: "Tractor / harvester operator on consolidated farms.",
    sector: "Agriculture",
    feasibility: "unrealistic",
    feasibility_reason:
      "Requires tractor licence and 6+ months operator training.",
    match_score: 0.23,
    wage_floor_local: 6500,
    wage_currency: "INR",
    wage_floor_usd: 78,
    sector_growth_yoy_pct: 2.4,
    skills_you_have: [],
    skills_you_need: [ESCO("tractor-licence")],
    employment_type: "informal_employment",
  },
  {
    opportunity_id: "ind_009",
    title: "Software developer (junior, remote)",
    description: "Junior dev role at an Indian product or services firm.",
    sector: "Software",
    feasibility: "unrealistic",
    feasibility_reason:
      "Bachelor's degree typically required; Python skill below entry threshold.",
    match_score: 0.19,
    wage_floor_local: 25000,
    wage_currency: "INR",
    wage_floor_usd: 300,
    sector_growth_yoy_pct: 12.6,
    skills_you_have: [ESCO("python-programming-basics")],
    skills_you_need: [
      ESCO("git-version-control"),
      ESCO("web-frameworks"),
      ESCO("databases"),
    ],
    employment_type: "formal_employment",
  },
  {
    opportunity_id: "ind_010",
    title: "Bank teller (rural branch)",
    description: "Counter teller at a public sector or rural bank.",
    sector: "Finance",
    feasibility: "unrealistic",
    feasibility_reason:
      "Bachelor's degree + IBPS exam typically required; multi-year pathway.",
    match_score: 0.16,
    wage_floor_local: 22000,
    wage_currency: "INR",
    wage_floor_usd: 264,
    sector_growth_yoy_pct: 2.1,
    skills_you_have: [ESCO("customer-service")],
    skills_you_need: [ESCO("tertiary-credential"), ESCO("ibps-exam")],
    employment_type: "formal_employment",
  },
  {
    opportunity_id: "ind_011",
    title: "Registered nurse (rural posting)",
    description: "Public health nursing role at a primary health centre.",
    sector: "Health",
    feasibility: "unrealistic",
    feasibility_reason: "Requires GNM/B.Sc Nursing; multi-year programme.",
    match_score: 0.07,
    wage_floor_local: 28000,
    wage_currency: "INR",
    wage_floor_usd: 336,
    sector_growth_yoy_pct: 5.4,
    skills_you_have: [],
    skills_you_need: [ESCO("nursing-credential")],
    employment_type: "formal_employment",
  },
  {
    opportunity_id: "ind_012",
    title: "BPO voice agent (international)",
    description: "Voice-based customer support for international clients.",
    sector: "BPO",
    feasibility: "unrealistic",
    feasibility_reason:
      "Neutral-accent assessment + reliable home broadband required.",
    match_score: 0.26,
    wage_floor_local: 18000,
    wage_currency: "INR",
    wage_floor_usd: 216,
    sector_growth_yoy_pct: 3.7,
    skills_you_have: [
      ESCO("multilingual-communication"),
      ESCO("customer-service"),
    ],
    skills_you_need: [ESCO("home-broadband"), ESCO("accent-assessment")],
    employment_type: "formal_employment",
  },
];

export function mockOpportunities(country: CountrySlug): OpportunityMatch[] {
  return country === "ghana" ? GHA_OPPS : IND_OPPS;
}

// Convenience for the demo: a pre-seeded "Amara" raw input.
//
// Demo-arc engineered (cross-window edit by Window A 2026-04-26 00:25):
// - Line 1: core trade ("phone repair") with concrete sub-tasks → mobile repair + diagnostics ESCO matches.
// - Line 2: multilingual ability stated explicitly → triggers "multilingual customer service" extraction.
// - Line 3: family business + WhatsApp orders → triggers "digital communication for business" + "family business operations".
// - Line 4: self-taught Python → triggers "self-directed online learning" + Python ESCO match.
// - Line 5: explicit credential → credential normalizer maps to shs_wassce → unblocks WASSCE-gated opps.
//
// With these 5 lines we expect ~6–7 ESCO skills extracted, 5–6 strong O*NET task matches,
// and a feasibility distribution like 3 feasible / 4 stretch / 5 unrealistic for Ghana.
export const SAMPLE_INPUT_AMARA = `fix phones 5 yrs - screens batteries charging ports, also reflash software when boot stuck
speak twi english some french for cross-border customers
help aunt small shop with whatsapp orders and mobile money payments
learn python from youtube, write basic scripts on shared phone
finished secondary school 2022, have WASSCE certificate`;
