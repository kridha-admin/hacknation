// Typed API client for the UNMAPPED backend.
// All endpoints return HTTP 200 with {ok: false, error} on failure — handled here.
//
// While STATUS.md still shows schema v0.0 (NOT LOCKED), `NEXT_PUBLIC_USE_MOCKS`
// is on by default so the UI can be built end-to-end against fixtures that
// match this exact contract. Flip the flag to "false" once schema v0.1 lands
// and the backend is up — no component changes required.

import {
  mockConfigs,
  mockOpportunities,
  mockPassportAfterExtract,
  mockPassportAfterRisk,
} from "./mocks";

export const API_BASE =
  process.env.NEXT_PUBLIC_API_BASE ?? "http://localhost:8000";

export const USE_MOCKS =
  (process.env.NEXT_PUBLIC_USE_MOCKS ?? "true").toLowerCase() !== "false";

export type CountrySlug = "ghana" | "india_rural";
export type RiskBand = "low" | "medium" | "high";
export type FeasibilityBand = "feasible" | "stretch" | "unrealistic";
export type EmploymentType =
  | "informal_employment"
  | "self_employment"
  | "micro_enterprise"
  | "training_pathway"
  | "formal_employment"
  | "gig";

export interface EvidenceSpan {
  quote: string;
  span: [number, number];
}

export interface ExtractedPhrase {
  type: "skill" | "activity" | "credential" | "language";
  phrase: string;
  evidence_quote: string;
  span: [number, number];
}

export interface Skill {
  esco_uri: string;
  label: string;
  description?: string | null;
  isco_groups: string[];
  confidence: number;
  evidence: EvidenceSpan[];
}

export interface TaskRisk {
  task_id: string;
  statement: string;
  weight: number;
  risk_score: number;
  risk_band: RiskBand;
  supporting_skills: string[];
}

export interface Uncertainty {
  confident_about: string[];
  unsure_about: string[];
  missing_info: string[];
}

export interface SkillPassport {
  passport_version: string;
  user_input_hash: string;
  raw_input: string;
  country_config: CountrySlug;
  extracted_at: string;
  activities: ExtractedPhrase[];
  credentials: ExtractedPhrase[];
  languages: ExtractedPhrase[];
  skills: Skill[];
  tasks: TaskRisk[];
  weighted_automation_exposure: number | null;
  uncertainty: Uncertainty;
}

export interface OpportunityMatch {
  opportunity_id: string;
  title: string;
  description: string;
  sector: string;
  feasibility: FeasibilityBand;
  feasibility_reason: string;
  match_score: number;
  wage_floor_local: number;
  wage_currency: string;
  wage_floor_usd: number;
  sector_growth_yoy_pct: number | null;
  skills_you_have: string[];
  skills_you_need: string[];
  employment_type: EmploymentType;
}

export interface CountryConfig {
  country: { code: string; name: string; display_name: string };
  languages: string[];
  ui_language: string;
  data_sources: { wages: string; employment: string; automation_baseline: string };
  automation_calibration: { factor: number; rationale: string };
  opportunity_types: EmploymentType[];
  credential_taxonomy: { id: string; label: string }[];
  currency: { code: string; symbol: string; usd_rate: number };
  opportunities_path: string;
  affordable_capital_local: number;
}

type Ok<T> = { ok: true } & T;
type Err = { ok: false; error: string };
type ApiResult<T> = Ok<T> | Err;

async function post<T>(path: string, body: unknown): Promise<ApiResult<T>> {
  try {
    const res = await fetch(`${API_BASE}${path}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
      cache: "no-store",
    });
    const data = (await res.json()) as ApiResult<T>;
    return data;
  } catch (e) {
    return { ok: false, error: `network: ${(e as Error).message}` };
  }
}

async function get<T>(path: string): Promise<ApiResult<T>> {
  try {
    const res = await fetch(`${API_BASE}${path}`, { cache: "no-store" });
    const data = (await res.json()) as ApiResult<T>;
    return data;
  } catch (e) {
    return { ok: false, error: `network: ${(e as Error).message}` };
  }
}

// Tiny delay so loading states are visible in mock mode during the demo.
const tick = (ms = 220) => new Promise((r) => setTimeout(r, ms));

export async function extract(
  text: string,
  country: CountrySlug
): Promise<ApiResult<{ passport: SkillPassport }>> {
  if (USE_MOCKS) {
    await tick();
    return { ok: true, passport: mockPassportAfterExtract(text, country) };
  }
  return post<{ passport: SkillPassport }>("/api/extract", { text, country });
}

export async function risk(
  passport: SkillPassport,
  country: CountrySlug
): Promise<ApiResult<{ passport: SkillPassport }>> {
  if (USE_MOCKS) {
    await tick();
    return { ok: true, passport: mockPassportAfterRisk(passport, country) };
  }
  return post<{ passport: SkillPassport }>("/api/risk", { passport, country });
}

export async function opportunities(
  passport: SkillPassport,
  country: CountrySlug
): Promise<ApiResult<{ opportunities: OpportunityMatch[] }>> {
  if (USE_MOCKS) {
    await tick();
    return { ok: true, opportunities: mockOpportunities(country) };
  }
  return post<{ opportunities: OpportunityMatch[] }>("/api/opportunities", {
    passport,
    country,
  });
}

export async function getConfig(
  country: CountrySlug
): Promise<ApiResult<{ config: CountryConfig }>> {
  if (USE_MOCKS) {
    await tick(60);
    return { ok: true, config: mockConfigs[country] };
  }
  return get<{ config: CountryConfig }>(`/api/config?country=${country}`);
}

export async function health() {
  return get<{ version: string; schema_version: string; countries: CountrySlug[] }>(
    "/health"
  );
}

// Convenience: chain extract → (risk ‖ opportunities) + config in one call.
// Used by passport page on mount and by Compare page (twice in parallel).
//
// Parallelization: config can run alongside extract; risk and opportunities both
// depend only on the post-extract passport (opps doesn't need passport.tasks),
// so we fire those concurrently. Cuts ~3–5s off the demo path.
export async function runPipeline(text: string, country: CountrySlug) {
  const [cfgRes, exRes] = await Promise.all([
    getConfig(country),
    extract(text, country),
  ]);
  if (!cfgRes.ok)
    return { ok: false as const, error: cfgRes.error, stage: "config" };
  if (!exRes.ok)
    return { ok: false as const, error: exRes.error, stage: "extract" };

  const [rkRes, opRes] = await Promise.all([
    risk(exRes.passport, country),
    opportunities(exRes.passport, country),
  ]);
  if (!rkRes.ok)
    return { ok: false as const, error: rkRes.error, stage: "risk" };
  if (!opRes.ok)
    return { ok: false as const, error: opRes.error, stage: "opportunities" };

  return {
    ok: true as const,
    config: cfgRes.config,
    passport: rkRes.passport,
    opportunities: opRes.opportunities,
  };
}

export const COUNTRY_LABEL: Record<CountrySlug, string> = {
  ghana: "Ghana (urban informal)",
  india_rural: "India rural",
};

export const COUNTRY_FLAG: Record<CountrySlug, string> = {
  ghana: "🇬🇭",
  india_rural: "🇮🇳",
};
