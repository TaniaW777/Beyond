"""Core data structures for Beyond.

Privacy rule encoded here: everything user-related exists only inside a session.
Verification rule encoded here: every factual claim carries provenance and a
status; nothing is ever a bare "fact".
"""
from __future__ import annotations

import re
import unicodedata
from datetime import datetime, timezone
from enum import Enum, StrEnum
from typing import Any, Optional

from pydantic import BaseModel, Field, ValidationInfo, field_validator


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


# --- Phase 2B B1: profile input normalization and caps (spec §4.3) ------------

_NEWLINE_RUNS = re.compile(r"\n{3,}")
_WORD = re.compile(r"[^\W\d_]{2,}")


def normalize_text(value: str) -> Optional[str]:
    """Strip; remove control characters except newline and tab; collapse 3 or
    more newlines into 2; an empty result becomes None."""
    cleaned = "".join(ch for ch in value
                      if ch in "\n\t" or unicodedata.category(ch) != "Cc")
    cleaned = _NEWLINE_RUNS.sub("\n\n", cleaned.strip())
    return cleaned or None


# Caps for the fields the UI sends follow §4.1; every other ProfileInput field
# gets the generic caps, which keep oversized requests away from the LLM.
PROFILE_STRING_CAPS = {"personal_story_background": 6_000, "immediate_priority": 500}
PROFILE_ITEM_CAPS = {"career_goals": 2_000}
PROFILE_STRING_CAP = 2_000
PROFILE_LIST_MAX_ITEMS = 20
PROFILE_ITEM_CAP = 500


def is_valid_priority(value: str) -> bool:
    """immediate_priority rule (§4.2): at least 10 characters and at least 2
    words of 2+ letters."""
    return len(value) >= 10 and len(_WORD.findall(value)) >= 2


# --- verification -----------------------------------------------------------

class ClaimStatus(str, Enum):
    VERIFIED = "verified"            # supported by a verbatim quote from an authoritative source
    UNVERIFIED = "unverified"        # appeared in discovery, but authoritative evidence not established
    MISSING = "missing"              # not encountered anywhere (legacy alias, kept for 2A/2B compat)
    NOT_FOUND = "not_found"          # verification looked for this and could not establish it
    CONFLICTING = "conflicting"      # credible sources disagree — preserved, never silently resolved
    STALE = "stale"                  # evidence indicates an outdated cycle / superseded info


class ClaimCategory(str, Enum):
    """Phase 2C claim taxonomy. Claims are only created for information
    actually encountered — never force every opportunity to have every claim."""
    PROGRAM_IDENTITY = "program_identity"
    ORGANIZATION = "organization"
    PROGRAM_TYPE = "program_type"
    OPPORTUNITY_TYPE = "opportunity_type"
    DEGREE_LEVEL = "degree_level"
    FIELD = "field"
    STUDY_LOCATION = "study_location"
    FUNDING = "funding"
    FUNDING_SCOPE = "funding_scope"
    COMPENSATION = "compensation"
    TUITION_COVERAGE = "tuition_coverage"
    LIVING_SUPPORT = "living_support"
    TRAVEL_SUPPORT = "travel_support"
    DEADLINE = "deadline"
    APPLICATION_OPEN_DATE = "application_open_date"
    ELIGIBILITY = "eligibility"
    CITIZENSHIP_ELIGIBILITY = "citizenship_eligibility"
    ACADEMIC_REQUIREMENTS = "academic_requirements"
    LANGUAGE_REQUIREMENTS = "language_requirements"
    APPLICATION_URL = "application_url"
    PROGRAM_URL = "program_url"
    APPLICATION_STATUS = "application_status"
    PROGRAM_DURATION = "program_duration"


class Claim(BaseModel):
    """A single factual field about an opportunity, with provenance."""
    field: str                       # e.g. "deadline", "funding", "eligibility"
    value: Optional[str] = None
    status: ClaimStatus
    source_url: Optional[str] = None
    quote: Optional[str] = None      # verbatim supporting quote (required for VERIFIED)
    fetched_at: Optional[datetime] = None
    # --- Phase 2C extensions ---
    category: Optional[ClaimCategory] = None
    qualifiers: list[str] = Field(default_factory=list)   # "up to", "competitive", ...
    evidence_ids: list[str] = Field(default_factory=list) # what exactly supports this
    note: Optional[str] = None       # why a status was assigned (conflicts, staleness...)


class SourceKind(str, Enum):
    OFFICIAL = "official"            # host domain matches the opportunity's organization
    SECONDARY = "secondary"          # news, aggregator, forum — lead, not proof
    UNKNOWN = "unknown"


class SourceClassification(str, Enum):
    """Phase 2C granular, evidence-based source classification (domain/TLD/path
    rules only — never classified from page titles)."""
    OFFICIAL_PROGRAM = "official_program"
    OFFICIAL_UNIVERSITY = "official_university"
    OFFICIAL_GOVERNMENT = "official_government"
    OFFICIAL_FOUNDATION = "official_foundation"
    OFFICIAL_APPLICATION_PORTAL = "official_application_portal"
    OFFICIAL_DOCUMENT = "official_document"
    SECONDARY_REPUTABLE = "secondary_reputable"
    AGGREGATOR = "aggregator"
    UNKNOWN = "unknown"


class Evidence(BaseModel):
    """Purpose-specific evidence supporting claims. Minimal by design: a verbatim
    snippet, its source, and dates — never whole pages."""
    id: str
    source_url: str
    source_type: SourceClassification
    snippet: str                              # verbatim, capped
    category: Optional[ClaimCategory] = None  # claim this evidence supports
    evidence_date: Optional[str] = None       # date stated by the source, if any
    fetched_at: datetime
    provenance: str = "official_source_fetch" # how this evidence entered the system


class OpportunityCandidate(BaseModel):
    """A raw discovery result. A candidate, NEVER a verified fact."""
    name: str
    organization: Optional[str] = None
    url: Optional[str] = None
    source: str = "live_search"      # live_search | user_provided | curated_source (registry_booster reserved, no producer)
    discovered_via: str = ""         # provider/model that found it
    raw_details: Optional[str] = None
    found_in_queries: list[str] = Field(default_factory=list)  # Phase 2B: query themes that surfaced this candidate
    candidate_id: Optional[str] = None   # Phase 2C: stable session-scoped id (never persisted)
    # DQ4: unverified extraction hints. Verification stays the only authority;
    # none of these fields is ever presented as a verified claim.
    opportunity_type: Optional[str] = None
    objective_ids: list[str] = Field(default_factory=list)
    location_text: Optional[str] = None
    deadline_text: Optional[str] = None
    compensation_text: Optional[str] = None
    citations: list[str] = Field(default_factory=list)   # citation markers, never a source URL
    excluded_reason: Optional[str] = None   # DQ8 diagnostics: "wrong_type" (no UI exposure)


class VerifiedOpportunity(BaseModel):
    """An opportunity after the verification layer has processed its candidates."""
    candidate: OpportunityCandidate
    source_url: Optional[str] = None
    source_kind: SourceKind = SourceKind.UNKNOWN
    claims: list[Claim] = Field(default_factory=list)
    fetch_status: Optional[int] = None
    verified_at: Optional[datetime] = None
    # --- Phase 2C extensions ---
    candidate_id: Optional[str] = None
    source_classification: SourceClassification = SourceClassification.UNKNOWN
    evidence: list[Evidence] = Field(default_factory=list)
    unresolved: list[str] = Field(default_factory=list)     # categories looked for, not established
    conflicts: list[str] = Field(default_factory=list)      # categories with CONFLICTING claims
    stale_claims: list[str] = Field(default_factory=list)   # categories with STALE claims
    resolution_note: Optional[str] = None                   # why official verification was/wasn't established
    overall_status: str = "unverified"                      # verified|partially_verified|unverified|conflicting


# --- profile / matching -----------------------------------------------------

class EvidenceItem(BaseModel):
    """A single piece of user evidence ('I graduate Aug 2027', 'TA for 2 semesters')."""
    kind: str                        # e.g. "graduation_date", "experience", "publication"
    value: str
    note: Optional[str] = None


class Profile(BaseModel):
    """Session-scoped user profile. Never persisted beyond the session."""
    summary: str = ""
    evidence: list[EvidenceItem] = Field(default_factory=list)
    goals: list[str] = Field(default_factory=list)
    constraints: list[str] = Field(default_factory=list)


class Requirement(BaseModel):
    """One requirement attached to an opportunity."""
    kind: str                        # e.g. "degree_by_date", "nationality", "experience_years"
    description: str
    required_by: str = ""            # e.g. "AIMS AI for Science, round 1"


class MatchStatus(str, Enum):
    MATCH = "match"
    POTENTIAL_MATCH = "potential_match"
    GAP = "gap"
    UNCERTAIN = "uncertain"
    MISSING_EVIDENCE = "missing_evidence"


class MatchAssessment(BaseModel):
    """The eventual heart of Beyond: requirement vs evidence."""
    requirement: Requirement
    evidence: Optional[EvidenceItem] = None
    status: MatchStatus
    reason: str
    # every uncertain assessment must eventually resolve to: verify official rules,
    # or gather the missing evidence
    action_needed: Optional[str] = None


# --- Phase 2A: Brain profile analysis contract ------------------------------
#
# This is the output contract of profile analysis AND the input contract for the
# future Eyes -> Verification -> Matching pipeline. Every section below exists so
# later layers never have to re-derive or discard information:
#   evidence            -> feeds the matching engine (requirement vs evidence)
#   constraints         -> feed both search intent and eligibility matching
#   gaps/uncertainties  -> feed gap analysis and preparation advice
#   search_signals      -> feed search-intent generation for the Eyes layer

class ConstraintKind(str, Enum):
    GRADUATION_TIMING = "graduation_timing"
    FUNDING_REQUIREMENT = "funding_requirement"
    GEOGRAPHIC_PREFERENCE = "geographic_preference"
    DEGREE_PREFERENCE = "degree_preference"
    OTHER = "other"


class ProfileConstraint(BaseModel):
    kind: ConstraintKind
    value: str
    explicitly_stated: bool = True   # False = inferred by the analyzer, flagged


class ProfileGap(BaseModel):
    """Missing/weak evidence that may later affect eligibility or competitiveness."""
    area: str
    why_it_matters: str
    severity: str = "medium"         # low | medium | high


class ProfileUncertainty(BaseModel):
    """Information that cannot currently be established from what the user gave."""
    point: str
    how_to_resolve: str


class ObjectiveType(StrEnum):
    """Canonical opportunity objective types shared with the frontend contract."""
    INTERNSHIP = "internship"
    JOB = "job"
    PART_TIME_JOB = "part_time_job"
    SCHOLARSHIP = "scholarship"
    FELLOWSHIP = "fellowship"
    DEGREE_PROGRAM = "degree_program"
    RESEARCH_POSITION = "research_position"
    TRAINING = "training"
    COMPETITION = "competition"
    GRANT = "grant"
    OTHER = "other"


class Objective(BaseModel):
    """A distinct opportunity type or educational/career objective sought by the user.

    Extracted from the 4 profile fields, validated against original text.
    """
    id: str = "o1"
    type: ObjectiveType = ObjectiveType.OTHER
    field: Optional[str] = None
    level: Optional[str] = None
    compensation: str = "unknown"  # paid | unpaid | any | unknown
    schedule: str = "unknown"      # full_time | part_time | unknown
    geography: Optional[str] = None
    horizon: str = "now"           # now | later
    quote: str = ""
    source_fields: list[str] = Field(default_factory=list)

    @field_validator("type", mode="before")
    @classmethod
    def _coerce_type(cls, value: Any) -> ObjectiveType:
        if isinstance(value, ObjectiveType):
            return value
        if isinstance(value, str):
            try:
                return ObjectiveType(value.strip().lower())
            except ValueError:
                return ObjectiveType.OTHER
        return ObjectiveType.OTHER


class SearchSignals(BaseModel):
    """Structured signals that will later drive what the Eyes search for.
    None means 'not establishable from the profile' — never guess."""
    current_field: Optional[str] = None
    target_field: Optional[str] = None
    expected_graduation: Optional[str] = None
    target_degree: Optional[str] = None
    funding_requirement: Optional[str] = None
    geography: Optional[str] = None
    level_of_study_detail: Optional[str] = None
    additional: dict[str, str] = Field(default_factory=dict)
    objectives: list[Objective] = Field(default_factory=list)


class ProfileAnalysis(BaseModel):
    """The Brain's structured output for one user profile."""
    narrative_summary: str = ""
    user_evidence: list[EvidenceItem] = Field(default_factory=list)
    goals: list[str] = Field(default_factory=list)
    constraints: list[ProfileConstraint] = Field(default_factory=list)
    profile_gaps: list[ProfileGap] = Field(default_factory=list)
    profile_uncertainties: list[ProfileUncertainty] = Field(default_factory=list)
    search_signals: SearchSignals = Field(default_factory=SearchSignals)
    # --- Phase 2A sections A–J ---
    profile_snapshot: str = ""                                   # A
    strengths: list["AssessedStrength"] = Field(default_factory=list)  # B
    technical_capabilities: list["TechnicalCapability"] = Field(default_factory=list)  # C
    academic_profile: "SectionAssessment" = Field(default_factory=lambda: SectionAssessment())  # D
    leadership_impact: "SectionAssessment" = Field(default_factory=lambda: SectionAssessment())  # E
    professional_readiness: "SectionAssessment" = Field(default_factory=lambda: SectionAssessment())  # F
    career_direction: "CareerDirection" = Field(default_factory=lambda: CareerDirection())  # G
    competitive_strengths: list["AssessedStrength"] = Field(default_factory=list)  # H
    gaps: list["Gap"] = Field(default_factory=list)              # I
    preparation_priorities: list["PreparationPriority"] = Field(default_factory=list)  # J
    provider: str = ""               # which LLM produced this (provenance)
    analyzed_at: Optional[datetime] = None
    # B1 (§4.2): copied from the request after the LLM call, never from the model
    immediate_priority: Optional[str] = None


# --- Phase 2A input contract ------------------------------------------------

class ProfileInput(BaseModel):
    """Structured, mostly-optional profile input. Nothing is required — a sparse
    profile is valid and must produce honest 'not provided' assessments."""
    # education / academic
    education: list[str] = Field(default_factory=list)      # e.g. "BSc Computer Science"
    current_degree_program: Optional[str] = None
    university_institution: Optional[str] = None
    expected_graduation_date: Optional[str] = None
    country: Optional[str] = None
    field_of_study: Optional[str] = None
    academic_record: Optional[str] = None                   # GPA/classification if known
    research_experience: Optional[str] = None
    # skills / projects
    technical_skills: list[str] = Field(default_factory=list)
    projects: list[str] = Field(default_factory=list)
    # experience
    work_internship_experience: Optional[str] = None
    leadership_community_experience: Optional[str] = None
    achievements_awards: list[str] = Field(default_factory=list)
    portfolio_links: list[str] = Field(default_factory=list)  # GitHub etc. (stored, not fetched yet)
    # direction
    career_goals: list[str] = Field(default_factory=list)
    target_degree: Optional[str] = None
    target_fields_specializations: list[str] = Field(default_factory=list)
    preferred_study_locations: list[str] = Field(default_factory=list)
    funding_requirements: Optional[str] = None
    other_constraints: list[str] = Field(default_factory=list)
    # B1 (§4.2): the user's current objective, in their own words. Required by
    # the frontend only; the server accepts profiles without it.
    immediate_priority: Optional[str] = Field(None, max_length=500)
    # narrative
    personal_story_background: Optional[str] = None
    additional_evidence: list[str] = Field(default_factory=list)

    # --- B1 normalization and caps (§4.1, §4.3) ---------------------------------

    @field_validator("*", mode="before")
    @classmethod
    def _normalize(cls, value: Any) -> Any:
        if isinstance(value, str):
            return normalize_text(value)
        if isinstance(value, list):
            items = [normalize_text(v) if isinstance(v, str) else v for v in value]
            return [v for v in items if v is not None]
        return value

    @field_validator("*", mode="after")
    @classmethod
    def _cap(cls, value: Any, info: ValidationInfo) -> Any:
        name = info.field_name
        if isinstance(value, str):
            cap = PROFILE_STRING_CAPS.get(name, PROFILE_STRING_CAP)
            if len(value) > cap:
                raise ValueError(f"must be at most {cap} characters")
            if name == "immediate_priority" and not is_valid_priority(value):
                raise ValueError("must be at least 10 characters and contain at "
                                 "least 2 words")
        elif isinstance(value, list):
            if len(value) > PROFILE_LIST_MAX_ITEMS:
                raise ValueError(f"must have at most {PROFILE_LIST_MAX_ITEMS} items")
            cap = PROFILE_ITEM_CAPS.get(name, PROFILE_ITEM_CAP)
            if any(isinstance(v, str) and len(v) > cap for v in value):
                raise ValueError(f"each item must be at most {cap} characters")
        return value

    def is_empty(self) -> bool:
        """Server minimum rule (§4.3): nothing at all to analyze. (A stored CV
        would also count; CV upload is deferred, D2.)"""
        return all(v in (None, "", [], {}) for v in self.model_dump().values())

    def to_prompt_text(self) -> str:
        """Serialize for the LLM with field names preserved (evidence references
        point back to these names). Empty fields are omitted, not guessed."""
        lines = []
        for name, value in self.model_dump().items():
            if value in (None, "", [], {}):
                continue
            lines.append(f"{name}: {value}")
        return "\n".join(lines) or "(empty profile)"


# --- Phase 2A analysis section models ----------------------------------------

class EpistemicStatus(str, Enum):
    FACT = "fact"            # explicitly supplied by the user
    INFERENCE = "inference"  # reasonable interpretation of supplied information
    UNKNOWN = "unknown"      # cannot currently be established


class AssessedStrength(BaseModel):
    statement: str
    basis: EpistemicStatus = EpistemicStatus.FACT
    evidence_refs: list[str] = Field(default_factory=list)  # profile field names


class TechnicalCapability(BaseModel):
    skill: str
    relevance_to_goals: Optional[str] = None
    basis: EpistemicStatus = EpistemicStatus.FACT
    evidence_refs: list[str] = Field(default_factory=list)


class SectionAssessment(BaseModel):
    """D/E/F sections: narrative assessment + missing info, evidence-bounded."""
    assessment: str = ""
    missing_information: list[str] = Field(default_factory=list)
    basis: EpistemicStatus = EpistemicStatus.FACT


class CareerDirection(BaseModel):
    current_direction: str = ""
    target_direction: str = ""
    coherence: Optional[str] = None      # how coherent current profile is with goal
    basis: EpistemicStatus = EpistemicStatus.FACT


class Gap(BaseModel):
    area: str
    why_it_matters: str
    severity: str = "medium"             # low | medium | high
    missing_evidence: Optional[str] = None


class PreparationPriority(BaseModel):
    priority: str                        # high | medium | low
    action: str
    addresses_gap: Optional[str] = None  # must link to an identified gap


# --- Phase 2B: SearchIntent + discovery contracts ----------------------------

class SearchIntent(BaseModel):
    """WHAT the Eyes should search for, derived from ProfileAnalysis.

    Epistemic rule: every field must come from the profile. Unestablished
    dimensions (geography, degree, funding...) stay None — never invented.
    """
    primary_goal: Optional[str] = None
    target_degree: Optional[str] = None
    target_fields: list[str] = Field(default_factory=list)
    funding_requirement: Optional[str] = None
    geography: Optional[str] = None          # only when explicitly supported
    current_level: Optional[str] = None      # e.g. "final year BSc"
    themes: list[str] = Field(default_factory=list)             # search themes
    eligibility_signals: list[str] = Field(default_factory=list)
    constraints: list[str] = Field(default_factory=list)        # values only
    signals_to_explore: list[str] = Field(default_factory=list)  # gaps worth exploring
    objectives: list[Objective] = Field(default_factory=list)
    unsearched_objectives: list[Objective] = Field(default_factory=list)

    @classmethod
    def from_analysis(cls, analysis: "ProfileAnalysis") -> "SearchIntent":
        sig = analysis.search_signals
        searchable = [o for o in sig.objectives if o.horizon == "now"]
        unsearched = [o for o in sig.objectives if o.horizon != "now"]
        # B1 (§4.2): the user's immediate priority leads; the stated goals and
        # the degree/field fallback are unchanged behind it
        goal = analysis.immediate_priority or (analysis.goals[0] if analysis.goals else None)
        if goal is None and (sig.target_degree or sig.target_field):
            goal = " ".join(filter(None, [sig.target_degree, sig.target_field])) + " opportunities"
        # split compound target fields ("ML/AI" -> ["ML/AI", "ML", "AI"]) and dedupe
        raw_fields = [sig.target_field] if sig.target_field else []
        raw_fields += [p.strip() for p in (sig.target_field or "").replace(",", "/").split("/") if p.strip()]
        seen, target_fields = set(), []
        for f in raw_fields:
            if f not in seen:
                seen.add(f)
                target_fields.append(f)
        constraints = [c.value for c in analysis.constraints if c.explicitly_stated]
        return cls(
            primary_goal=goal,
            target_degree=sig.target_degree,
            target_fields=target_fields[:4],
            funding_requirement=sig.funding_requirement,
            geography=sig.geography,
            current_level=sig.level_of_study_detail,
            eligibility_signals=[c.kind.value for c in analysis.constraints
                                 if c.explicitly_stated][:5],
            constraints=constraints[:5],
            signals_to_explore=[g.area for g in analysis.profile_gaps
                                if g.severity != "low"][:3],
            objectives=searchable,
            unsearched_objectives=unsearched,
        )


class DiscoveryStatus(str, Enum):
    SUCCESS = "success"
    PARTIAL = "partial"                  # some queries failed or were skipped
    DEGRADED = "degraded"                # live search unavailable; user links only
    BUDGET_EXHAUSTED = "budget_exhausted"
    PROVIDER_UNAVAILABLE = "provider_unavailable"
    NO_CANDIDATES = "no_candidates"
    # fallback-discovery states (primary failed, curated source answered)
    FALLBACK_SUCCESS = "fallback_success"
    PRIMARY_FAILED_FALLBACK_FAILED = "primary_failed_fallback_failed"
    # Phase 2B S2: a planned search couldn't get the shared search slot in time
    SEARCH_BUSY = "search_busy"


# --- Phase 2D: matching / compatibility / ranking contracts -------------------

class RequirementStatus(str, Enum):
    """Status of one opportunity-requirement vs the student's evidence."""
    SUPPORTED = "supported"        # evidence on both sides aligns
    PARTIAL = "partial"           # alignment is real but incomplete
    CONTRADICTED = "contradicted" # evidence on both sides conflicts
    UNKNOWN = "unknown"           # cannot be established from current evidence
    NOT_APPLICABLE = "not_applicable"


class EligibilityStatus(str, Enum):
    ELIGIBLE = "eligible"                    # all evidenced requirements supported
    POTENTIALLY_ELIGIBLE = "potentially_eligible"  # supported + unknowns remain
    INELIGIBLE = "ineligible"                # an evidenced requirement is contradicted
    UNKNOWN = "unknown"                      # no eligibility evidence available


class ActionabilityStatus(str, Enum):
    ACTIONABLE = "actionable"                # verified current deadline ahead
    EXPIRED_PREP_TARGET = "expired_prep_target"  # stale/past deadline: useful as a
                                                  # future-cycle preparation target only
    CONFLICTING_DATES = "conflicting_dates"  # deadline evidence conflicts
    UNKNOWN_TIMING = "unknown_timing"        # no usable deadline evidence


class FundingFit(str, Enum):
    FULLY_FUNDED_INDICATED = "fully_funded_indicated"
    PARTIALLY_FUNDED_INDICATED = "partially_funded_indicated"
    FUNDING_AVAILABLE_UNCLEAR = "funding_available_unclear"
    NO_FUNDING_EVIDENCE = "no_funding_evidence"
    CONFLICTING_FUNDING = "conflicting_funding"
    UNKNOWN = "unknown"


class RequirementMatch(BaseModel):
    """One opportunity requirement compared with the student's evidence."""
    category: str                                   # dimension name
    requirement: str                                # what the opportunity requires (from claims)
    candidate_evidence: Optional[str] = None        # profile side
    opportunity_evidence: Optional[str] = None      # claim side (value/quote ref)
    status: RequirementStatus
    explanation: str
    evidence_ids: list[str] = Field(default_factory=list)
    confidence: str = "medium"                      # high | medium | low


class OpportunityMatch(BaseModel):
    """Phase 2D result for one verified opportunity."""
    candidate_id: Optional[str] = None
    opportunity_name: str = ""
    eligibility_status: EligibilityStatus
    compatibility_score: int                        # 0-100 over KNOWN dimensions
    confidence_score: int                           # 0-100: share of weight that is known
    requirement_matches: list[RequirementMatch] = Field(default_factory=list)
    strengths: list[str] = Field(default_factory=list)
    risks: list[str] = Field(default_factory=list)
    unknowns: list[str] = Field(default_factory=list)
    gaps: list[str] = Field(default_factory=list)
    ranking_reasons: list[str] = Field(default_factory=list)
    actionability_status: ActionabilityStatus
    funding_fit: FundingFit = FundingFit.UNKNOWN
    overall_status: Optional[str] = None            # carried from Phase 2C verification
    objective_ids: list[str] = Field(default_factory=list)


# --- Phase 2E: Opportunity Report contracts -----------------------------------

class ReportFunding(BaseModel):
    """Funding as known from 2C/2D — never expanded beyond evidence."""
    fit: str                                  # FundingFit value
    statement: str = "Funding could not be verified from the available evidence."
    verified_quote: Optional[str] = None      # only when a VERIFIED claim backs it
    status: str = "unknown"                   # verified | unverified | conflicting | unknown


class ReportDeadline(BaseModel):
    value: Optional[str] = None
    status: str                               # current | stale | unknown | conflicting
    note: str = ""


class ReportStrategy(BaseModel):
    """Application strategy derived from profile + match. Advice, not verified
    requirements — labeled as such."""
    emphasize: list[str] = Field(default_factory=list)
    prepare: list[str] = Field(default_factory=list)
    verify: list[str] = Field(default_factory=list)


class ReportEntry(BaseModel):
    """One ranked opportunity in the report. Every factual field is copied
    from 2C/2D outputs — this layer invents nothing."""
    rank: int
    candidate_id: Optional[str] = None
    name: str
    organization: Optional[str] = None
    source_url: Optional[str] = None
    priority_label: str                       # e.g. "high-priority", "preparation target"
    compatibility_score: int
    confidence_score: int
    eligibility_status: str
    actionability_status: str
    rationale: str                            # deterministic, traceable to match rows
    strengths: list[str] = Field(default_factory=list)
    gaps: list[str] = Field(default_factory=list)       # known gaps / partial matches
    risks: list[str] = Field(default_factory=list)      # contradicted
    unknowns: list[str] = Field(default_factory=list)
    funding: ReportFunding = Field(default_factory=ReportFunding)
    deadline: ReportDeadline = Field(default_factory=ReportDeadline)
    strategy: ReportStrategy = Field(default_factory=ReportStrategy)
    evidence_ids: list[str] = Field(default_factory=list)
    epistemic_notes: list[str] = Field(default_factory=list)
    objective_ids: list[str] = Field(default_factory=list)
    origin: Optional[str] = None
    query_themes: list[str] = Field(default_factory=list)
    query_indices: list[int] = Field(default_factory=list)


class ReportOverview(BaseModel):
    title: str
    n_opportunities: int
    profile_summary: str = ""
    generation_status: str = "complete"       # complete | partial
    ordering_basis: str = ("Phase 2D fit-based ranking (eligibility, actionability, "
                           "compatibility, funding, career alignment, confidence)")
    scores_disclaimer: str = ("Fit scores are evidence-based estimates, not "
                              "guarantees of eligibility or admission.")
    limitations: list[str] = Field(default_factory=list)
    discovery_metadata_available: bool = False
    discovery_status: Optional[str] = None
    discovery_complete: Optional[bool] = None
    fallback_used: Optional[bool] = None
    failed_query_indices: Optional[list[int]] = None
    failed_query_categories: Optional[list[str]] = None
    unresolved_objective_ids: Optional[list[str]] = None
    excluded_wrong_type: Optional[int] = None


class OpportunityReport(BaseModel):
    overview: ReportOverview
    entries: list[ReportEntry] = Field(default_factory=list)
    generated_at: Optional[datetime] = None


# --- Phase 2F: Strategic Action Plan contracts ---------------------------------

class ActionPriority(str, Enum):
    CRITICAL = "critical"      # uncertainty blocking an application decision
    HIGH = "high"              # materially improves readiness for top opportunities
    MEDIUM = "medium"          # reusable preparation / steady progress
    LOW = "low"                # nice-to-have, longer horizon


class PlanAction(BaseModel):
    action: str
    rationale: str
    priority: ActionPriority = ActionPriority.MEDIUM
    related_opportunity_ids: list[str] = Field(default_factory=list)
    related_dimension: Optional[str] = None       # profile gap / match dimension
    expected_outcome: str = ""
    effort: str = "medium"                        # low | medium | high
    dependency: Optional[str] = None


class PrepItem(BaseModel):
    item: str
    status: str                                   # verified_requirement | recommended_preparation
    reason: str
    official_requirement: bool = False


class GapAction(BaseModel):
    gap: str
    evidence: str                                 # what establishes this gap/unknown
    impact: str
    action: str
    timeframe: str                                # "30 days" | "3-6 months" | "ongoing"
    related_opportunities: list[str] = Field(default_factory=list)
    kind: str = "known_gap"                       # known_gap | unknown | contradicted | stale


class SkillAction(BaseModel):
    skill: str
    connected_to: str                             # why THIS student needs it
    action: str


class PortfolioAction(BaseModel):
    objective: str
    demonstrates: str
    artifact: str
    related_gap: Optional[str] = None
    timeframe: str = "3-6 months"


class NetworkingAction(BaseModel):
    action: str
    rationale: str


class SuccessMetric(BaseModel):
    horizon: str                                  # 30 days | 3 months | 6 months
    metric: str


class OpportunityNextSteps(BaseModel):
    candidate_id: Optional[str] = None
    name: str
    rank: int
    status_line: str                              # evidence-state summary
    steps: list[str]


class VerificationReminder(BaseModel):
    issue: str
    action: str
    related_opportunity_ids: list[str] = Field(default_factory=list)


class PlanOverview(BaseModel):
    direction: str
    primary_objective: str
    preparation_priorities: list[str] = Field(default_factory=list)
    n_priority_opportunities: int = 0
    evidence_note: str = ("Actions are based on the evidence currently available "
                          "in this session.")
    advice_disclaimer: str = ("Recommendations are strategic guidance, NOT official "
                              "program requirements unless explicitly marked as "
                              "verified.")


class StrategicActionPlan(BaseModel):
    overview: PlanOverview
    immediate_priorities: list[PlanAction] = Field(default_factory=list)
    thirty_day: list[PlanAction] = Field(default_factory=list)
    three_to_six_month: list[PlanAction] = Field(default_factory=list)
    application_preparation: list[PrepItem] = Field(default_factory=list)
    gap_actions: list[GapAction] = Field(default_factory=list)
    skill_development: list[SkillAction] = Field(default_factory=list)
    portfolio: list[PortfolioAction] = Field(default_factory=list)
    networking: list[NetworkingAction] = Field(default_factory=list)
    positioning: str = ""
    success_metrics: list[SuccessMetric] = Field(default_factory=list)
    opportunity_next_steps: list[OpportunityNextSteps] = Field(default_factory=list)
    verification_reminders: list[VerificationReminder] = Field(default_factory=list)
    generated_at: Optional[datetime] = None


# resolve forward references
ProfileAnalysis.model_rebuild()
SearchIntent.model_rebuild()

