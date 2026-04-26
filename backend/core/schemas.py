"""UNMAPPED Pydantic schemas — schema_version = 0.1 (LOCKED).

Authority for all API contracts. Owned by Window A.
Other windows: read this file, do not redefine these models.
Schema change protocol: log under "Schema change requests" in STATUS.md, ping Piya.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

SCHEMA_VERSION = "0.1"

CountrySlug = Literal["ghana", "india_rural"]
RiskBand = Literal["low", "medium", "high"]
FeasibilityBand = Literal["feasible", "stretch", "unrealistic"]
ExtractedType = Literal["skill", "activity", "credential", "language"]
EmploymentType = Literal[
    "informal_employment",
    "self_employment",
    "micro_enterprise",
    "training_pathway",
    "formal_employment",
    "gig",
]


# ---------- Evidence + extraction ----------


class EvidenceSpan(BaseModel):
    """Verbatim quote from user input that justifies an extracted skill/task."""

    model_config = ConfigDict(extra="forbid")

    quote: str = Field(..., description="Verbatim substring from input. No paraphrasing.")
    span: tuple[int, int] = Field(..., description="[start, end) char offsets into raw input.")


class ExtractedPhrase(BaseModel):
    """Pass-1 extraction output (raw phrase + type + evidence)."""

    model_config = ConfigDict(extra="forbid")

    type: ExtractedType
    phrase: str
    evidence_quote: str
    span: tuple[int, int]
    # Set only on credential phrases by normalize_credentials — the universal
    # ISCED 2011 level the credential corresponds to. Lets the feasibility
    # gate compare across country taxonomies (WASSCE ↔ Class 12 ↔ HSC).
    isced_level: int | None = Field(default=None, ge=0, le=8)


# ---------- Skill ----------


class Skill(BaseModel):
    model_config = ConfigDict(extra="forbid")

    esco_uri: str
    label: str
    description: str | None = None
    isco_groups: list[str] = Field(default_factory=list)
    confidence: float = Field(..., ge=0.0, le=1.0)
    evidence: list[EvidenceSpan] = Field(default_factory=list)


# ---------- Task-level risk ----------


class TaskRisk(BaseModel):
    model_config = ConfigDict(extra="forbid")

    task_id: str
    statement: str
    weight: float = Field(..., ge=0.0, le=1.0)
    risk_score: float = Field(..., ge=0.0, le=1.0, description="Country-calibrated risk in [0,1].")
    risk_band: RiskBand
    supporting_skills: list[str] = Field(
        default_factory=list, description="ESCO skill URIs that support this task."
    )


class Uncertainty(BaseModel):
    model_config = ConfigDict(extra="forbid")

    confident_about: list[str] = Field(default_factory=list)
    unsure_about: list[str] = Field(default_factory=list)
    missing_info: list[str] = Field(default_factory=list)


# ---------- Skill Passport (the main output) ----------


class SkillPassport(BaseModel):
    model_config = ConfigDict(extra="forbid")

    passport_version: str = SCHEMA_VERSION
    user_input_hash: str
    raw_input: str = Field(..., description="Original user text — needed for risk pass.")
    country_config: CountrySlug
    extracted_at: str  # ISO-8601 UTC string

    # Activities are the user's described concrete doings (e.g. "fix phone screens").
    # Window B (risk module) consumes activities to do task-level matching.
    activities: list[ExtractedPhrase] = Field(default_factory=list)
    credentials: list[ExtractedPhrase] = Field(default_factory=list)
    languages: list[ExtractedPhrase] = Field(default_factory=list)

    skills: list[Skill] = Field(default_factory=list)
    tasks: list[TaskRisk] = Field(default_factory=list)
    weighted_automation_exposure: float | None = Field(default=None, ge=0.0, le=1.0)
    uncertainty: Uncertainty = Field(default_factory=Uncertainty)


# ---------- Opportunity match ----------


class Opportunity(BaseModel):
    """Source-of-truth opportunity record (in seed JSON)."""

    model_config = ConfigDict(extra="forbid")

    id: str
    country: CountrySlug
    title: str
    description: str
    sector: str
    isco_group: str | None = None
    required_esco_skills: list[str] = Field(default_factory=list)
    # Human-readable skill labels — populated by opportunity_loader from the
    # original slug text (e.g. "esco:repair-mobile-devices" → "repair mobile
    # devices"). Used by feasibility for semantic match because the resolved
    # ESCO labels can be off-target when the ideal entry is missing from the
    # compact snapshot.
    required_skill_labels: list[str] = Field(default_factory=list)
    wage_floor_local: float
    wage_currency: str
    sector_growth_yoy_pct: float | None = None
    employment_type: EmploymentType
    capital_required_local: float = 0.0
    credential_required: str | None = None
    source_note: str | None = Field(default=None, description="Citation for wage / growth values.")


class OpportunityMatch(BaseModel):
    """Opportunity ranked + labeled for a specific passport."""

    model_config = ConfigDict(extra="forbid")

    opportunity_id: str
    title: str
    description: str
    sector: str
    feasibility: FeasibilityBand
    feasibility_reason: str
    match_score: float = Field(..., ge=0.0, le=1.0)
    wage_floor_local: float
    wage_currency: str
    wage_floor_usd: float
    sector_growth_yoy_pct: float | None = None
    skills_you_have: list[str] = Field(default_factory=list)
    skills_you_need: list[str] = Field(default_factory=list)
    employment_type: EmploymentType


# ---------- Country config ----------


class CredentialLevel(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    label: str
    # UNESCO ISCED 2011 level: 0 pre-primary, 1 primary, 2 lower-secondary,
    # 3 upper-secondary, 4 post-secondary non-tertiary, 5 short-cycle tertiary,
    # 6 bachelor, 7 master, 8 doctorate. Used for cross-country credential
    # comparison: a user's WASSCE (ISCED 3, Ghana) satisfies an Indian opp
    # requiring "Class 10 / Matric" (ISCED 2). Optional for backward compat.
    isced_level: int | None = Field(default=None, ge=0, le=8)


class DataSources(BaseModel):
    model_config = ConfigDict(extra="forbid")

    wages: str
    employment: str
    automation_baseline: str


class AutomationCalibration(BaseModel):
    model_config = ConfigDict(extra="forbid")

    factor: float = Field(..., ge=0.0, le=1.5)
    rationale: str


class Currency(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: str
    symbol: str
    usd_rate: float


class CountryMeta(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: str
    name: str
    display_name: str


class CountryConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    country: CountryMeta
    languages: list[str]
    ui_language: str
    data_sources: DataSources
    automation_calibration: AutomationCalibration
    opportunity_types: list[EmploymentType]
    credential_taxonomy: list[CredentialLevel]
    currency: Currency
    opportunities_path: str
    affordable_capital_local: float = Field(
        default=0.0, description="Capital ceiling above which an opp is unrealistic for the user."
    )


# ---------- API request / response wrappers ----------


class ExtractRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    text: str
    country: CountrySlug


class RiskRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    passport: SkillPassport
    country: CountrySlug


class OpportunitiesRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    passport: SkillPassport
    country: CountrySlug


class OkResponse(BaseModel):
    """All endpoints return this. Errors come back as ok=False with HTTP 200."""

    model_config = ConfigDict(extra="allow")
    ok: bool
    error: str | None = None
