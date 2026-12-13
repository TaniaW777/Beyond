// Beyond API types — hand-written copies of the backend contract (spec rev 118
// §8.2, §9.1). Field names match backend/app/schemas.py, advisor/chat.py and
// main.py exactly; the backend silently ignores unknown request fields, so a
// misspelled name here would be lost without an error.

// --- enums (schemas.py) ---------------------------------------------------------

export type DiscoveryStatus =
  | "success"
  | "partial"
  | "degraded"
  | "budget_exhausted"
  | "provider_unavailable"
  | "no_candidates"
  | "fallback_success"
  | "primary_failed_fallback_failed"
  | "search_busy"

export type ClaimCategory =
  | "program_identity"
  | "organization"
  | "program_type"
  | "opportunity_type"
  | "degree_level"
  | "field"
  | "study_location"
  | "funding"
  | "funding_scope"
  | "compensation"
  | "tuition_coverage"
  | "living_support"
  | "travel_support"
  | "deadline"
  | "application_open_date"
  | "eligibility"
  | "citizenship_eligibility"
  | "academic_requirements"
  | "language_requirements"
  | "application_url"
  | "program_url"
  | "application_status"
  | "program_duration"

export type ClaimStatus = "verified" | "unverified" | "missing" | "not_found" | "conflicting" | "stale"
export type SourceKind = "official" | "secondary" | "unknown"
export type SourceClassification =
  | "official_program"
  | "official_university"
  | "official_government"
  | "official_foundation"
  | "official_application_portal"
  | "official_document"
  | "secondary_reputable"
  | "aggregator"
  | "unknown"
export type EpistemicStatus = "fact" | "inference" | "unknown"
export type ConstraintKind =
  | "graduation_timing"
  | "funding_requirement"
  | "geographic_preference"
  | "degree_preference"
  | "other"
export type RequirementStatus = "supported" | "partial" | "contradicted" | "unknown" | "not_applicable"
export type EligibilityStatus = "eligible" | "potentially_eligible" | "ineligible" | "unknown"
export type ActionabilityStatus = "actionable" | "expired_prep_target" | "conflicting_dates" | "unknown_timing"
export type FundingFit =
  | "fully_funded_indicated"
  | "partially_funded_indicated"
  | "funding_available_unclear"
  | "no_funding_evidence"
  | "conflicting_funding"
  | "unknown"
export type ActionPriority = "critical" | "high" | "medium" | "low"
export type OverallVerificationStatus = "verified" | "partially_verified" | "unverified" | "conflicting"

export type ObjectiveType =
  | "internship"
  | "job"
  | "part_time_job"
  | "scholarship"
  | "fellowship"
  | "degree_program"
  | "research_position"
  | "training"
  | "competition"
  | "grant"
  | "other"

export interface Objective {
  id: string
  type: ObjectiveType
  field: string
  level?: string | null
  compensation?: "paid" | "unpaid" | "any" | string | null
  schedule?: "full_time" | "part_time" | "flexible" | string | null
  geography?: string | null
  horizon: "now" | "later"
  quote: string
  source_fields: string[]
}

// --- profile input (schemas.py ProfileInput; spec §4.1) ------------------------------

/** The frontend sends the four text inputs below; every other field is optional
 * and unused by the UI. CV upload is deferred (decision D2). */
export interface ProfileInput {
  immediate_priority?: string | null
  personal_story_background?: string | null
  target_fields_specializations?: string[]
  career_goals?: string[]
  education?: string[]
  current_degree_program?: string | null
  university_institution?: string | null
  expected_graduation_date?: string | null
  country?: string | null
  field_of_study?: string | null
  academic_record?: string | null
  research_experience?: string | null
  technical_skills?: string[]
  projects?: string[]
  work_internship_experience?: string | null
  leadership_community_experience?: string | null
  achievements_awards?: string[]
  portfolio_links?: string[]
  target_degree?: string | null
  preferred_study_locations?: string[]
  funding_requirements?: string | null
  other_constraints?: string[]
  additional_evidence?: string[]
}

// --- profile analysis (schemas.py ProfileAnalysis) --------------------------------------

export interface EvidenceItem {
  kind: string
  value: string
  note?: string | null
}
export interface ProfileConstraint {
  kind: ConstraintKind
  value: string
  explicitly_stated: boolean
}
export interface ProfileGap {
  area: string
  why_it_matters: string
  severity: string
}
export interface ProfileUncertainty {
  point: string
  how_to_resolve: string
}
export interface SearchSignals {
  current_field: string | null
  target_field: string | null
  expected_graduation: string | null
  target_degree: string | null
  funding_requirement: string | null
  geography: string | null
  level_of_study_detail: string | null
  additional: Record<string, string>
  objectives?: Objective[]
}
export interface AssessedStrength {
  statement: string
  basis: EpistemicStatus
  evidence_refs: string[]
}
export interface TechnicalCapability {
  skill: string
  relevance_to_goals: string | null
  basis: EpistemicStatus
  evidence_refs: string[]
}
export interface SectionAssessment {
  assessment: string
  missing_information: string[]
  basis: EpistemicStatus
}
export interface CareerDirection {
  current_direction: string
  target_direction: string
  coherence: string | null
  basis: EpistemicStatus
}
export interface Gap {
  area: string
  why_it_matters: string
  severity: string
  missing_evidence: string | null
}
export interface PreparationPriority {
  priority: string
  action: string
  addresses_gap: string | null
}
export interface ProfileAnalysis {
  narrative_summary: string
  user_evidence: EvidenceItem[]
  goals: string[]
  constraints: ProfileConstraint[]
  profile_gaps: ProfileGap[]
  profile_uncertainties: ProfileUncertainty[]
  search_signals: SearchSignals
  profile_snapshot: string
  strengths: AssessedStrength[]
  technical_capabilities: TechnicalCapability[]
  academic_profile: SectionAssessment
  leadership_impact: SectionAssessment
  professional_readiness: SectionAssessment
  career_direction: CareerDirection
  competitive_strengths: AssessedStrength[]
  gaps: Gap[]
  preparation_priorities: PreparationPriority[]
  provider: string
  analyzed_at: string | null
  immediate_priority: string | null
}

export interface ProfileResponse {
  session_id: string
  generation: number
  cv_used: boolean
  analysis: ProfileAnalysis
}

// --- sessions (main.py) ----------------------------------------------------------------

export interface SessionCreated {
  session_id: string
  expires_in_s: number
  generation: number
}
export interface SessionSummary {
  generation: number
  expires_in_s: number
  op_running: string | null
  has_analysis: boolean
  cv: null
  discovery: SessionDiscoverySummary | null
  verified_ids: string[]
  failed_ids: string[]
  has_report: boolean
  has_action_plan: boolean
  /** R1: a complete earlier result set that a failed rerun can restore. */
  previous_results: { generation: number } | null
}
export interface SessionDiscoverySummary {
  status: DiscoveryStatus
  selected_ids: string[]
  unchecked_without_url: number
  provenance_available?: boolean
  complete?: boolean | null
  provider?: { name: string; available: boolean } | null
  fallback_used?: boolean | null
  fallback_provider?: string | null
  degraded_reason?: string | null
  shared_budget_exhausted?: boolean | null
  slot_busy?: boolean | null
  discovery_timestamp?: string | null
  queries?: {
    query_index: number
    theme: string
    query: string
    objective_id: string | null
  }[] | null
  query_runs?: QueryRun[] | null
  tokens_spent?: number | null
  candidate_count?: number | null
  selection_statistics?: {
    selected_ids: string[]
    selected_count: number
    unchecked_without_url: number
    excluded_wrong_type: number
    excluded_wrong_type_ids: string[]
  } | null
  objectives?: {
    id: string
    type: string
    horizon: string
    query_indices: number[]
    attempted_query_indices: number[]
    found_candidate_ids: string[]
    selected_candidate_ids: string[]
    excluded_wrong_type_candidate_ids: string[]
  }[] | null
  unsearched_objective_ids?: string[] | null
  unresolved_objective_ids?: string[] | null
  failed_query_indices?: number[] | null
  failed_query_categories?: string[] | null
  unattempted_query_indices?: number[] | null
  limitations?: string[] | null
}

// --- discovery (main.py discover; schemas.py SearchIntent, OpportunityCandidate) ------------

export interface SearchIntent {
  primary_goal: string | null
  target_degree: string | null
  target_fields: string[]
  funding_requirement: string | null
  geography: string | null
  current_level: string | null
  themes: string[]
  eligibility_signals: string[]
  constraints: string[]
  signals_to_explore: string[]
  objectives?: Objective[]
  unsearched_objectives?: Objective[]
}
export interface OpportunityCandidate {
  name: string
  organization: string | null
  url: string | null
  source: "live_search" | "user_provided" | "curated_source" | "registry_booster" | string
  discovered_via: string
  raw_details: string | null
  found_in_queries: string[]
  candidate_id: string | null
  /** DQ4: unverified extraction hints, never verified claims. */
  opportunity_type?: string | null
  objective_ids?: string[]
  location_text?: string | null
  deadline_text?: string | null
  compensation_text?: string | null
  citations?: string[]
  excluded_reason?: string | null
}
export interface QueryRun {
  theme: string
  query: string
  status: string
  candidates: number
  error: string
  query_index?: number
  objective_id?: string | null
  outcome?: string
  http_status?: number | null
  error_category?: string | null
  duration_ms?: number
  tokens_spent?: number
  retry_count?: number
  retry_after_s?: number | null
  attempts?: number
}
export interface DiscoverResponse {
  status: DiscoveryStatus
  generation: number
  fallback_used: boolean
  fallback_provider: string
  degraded_reason: string
  search_intent: SearchIntent
  queries: { theme: string; query: string }[]
  query_runs: QueryRun[]
  tokens_spent: number
  slot_busy: boolean
  retry_after_s: number | null
  shared_budget_exhausted: boolean
  selected_ids: string[]
  unchecked_without_url: number
  candidates: OpportunityCandidate[]
  note: string
}

// --- verification (schemas.py VerifiedOpportunity) -------------------------------------

export interface Claim {
  field: string
  value: string | null
  status: ClaimStatus
  source_url: string | null
  quote: string | null
  fetched_at: string | null
  category: ClaimCategory | string | null
  qualifiers: string[]
  evidence_ids: string[]
  note: string | null
}
export interface Evidence {
  id: string
  source_url: string
  source_type: SourceClassification
  snippet: string
  category: ClaimCategory | string | null
  evidence_date: string | null
  fetched_at: string
  provenance: string
}
export interface VerifiedOpportunity {
  candidate: OpportunityCandidate
  source_url: string | null
  source_kind: SourceKind
  claims: Claim[]
  fetch_status: number | null
  verified_at: string | null
  candidate_id: string | null
  source_classification: SourceClassification
  evidence: Evidence[]
  unresolved: string[]
  conflicts: string[]
  stale_claims: string[]
  resolution_note: string | null
  overall_status: OverallVerificationStatus | string
}
/** POST /api/verify with one candidate ID (the frontend's only use). */
export interface VerifyOneResponse {
  verified: VerifiedOpportunity
  cached: boolean
}

// --- matching (schemas.py OpportunityMatch) ----------------------------------------------

export interface RequirementMatch {
  category: string
  requirement: string
  candidate_evidence: string | null
  opportunity_evidence: string | null
  status: RequirementStatus
  explanation: string
  evidence_ids: string[]
  confidence: string
}
export interface OpportunityMatch {
  candidate_id: string | null
  opportunity_name: string
  eligibility_status: EligibilityStatus
  compatibility_score: number
  confidence_score: number
  requirement_matches: RequirementMatch[]
  strengths: string[]
  risks: string[]
  unknowns: string[]
  gaps: string[]
  ranking_reasons: string[]
  actionability_status: ActionabilityStatus
  funding_fit: FundingFit
  overall_status: string | null
  objective_ids: string[]
}
export interface MatchResponse {
  ranking: {
    rank: number
    candidate_id: string | null
    opportunity: string
    eligibility_status: EligibilityStatus
    compatibility_score: number
    confidence_score: number
    funding_fit: FundingFit
    actionability_status: ActionabilityStatus
  }[]
  matches: OpportunityMatch[]
  note: string
}

// --- report (schemas.py OpportunityReport) -------------------------------------------------

export interface ReportFunding {
  fit: string
  statement: string
  verified_quote: string | null
  status: "verified" | "unverified" | "conflicting" | "unknown" | string
}
export interface ReportDeadline {
  value: string | null
  status: "current" | "stale" | "unknown" | "conflicting" | string
  note: string
}
export interface ReportStrategy {
  emphasize: string[]
  prepare: string[]
  verify: string[]
}
export interface ReportEntry {
  rank: number
  candidate_id: string | null
  name: string
  organization: string | null
  source_url: string | null
  priority_label: string
  compatibility_score: number
  confidence_score: number
  eligibility_status: string
  actionability_status: string
  rationale: string
  strengths: string[]
  gaps: string[]
  risks: string[]
  unknowns: string[]
  funding: ReportFunding
  deadline: ReportDeadline
  strategy: ReportStrategy
  evidence_ids: string[]
  epistemic_notes: string[]
  objective_ids: string[]
  origin: string | null
  query_themes: string[]
  query_indices: number[]
}
export interface ReportOverview {
  title: string
  n_opportunities: number
  profile_summary: string
  generation_status: string
  ordering_basis: string
  scores_disclaimer: string
  limitations: string[]
  discovery_metadata_available: boolean
  discovery_status: string | null
  discovery_complete: boolean | null
  fallback_used: boolean | null
  failed_query_indices: number[] | null
  failed_query_categories: string[] | null
  unresolved_objective_ids: string[] | null
  excluded_wrong_type: number | null
}
export interface OpportunityReport {
  overview: ReportOverview
  entries: ReportEntry[]
  generated_at: string | null
}

// --- action plan (schemas.py StrategicActionPlan) -----------------------------------------

export interface PlanAction {
  action: string
  rationale: string
  priority: ActionPriority
  related_opportunity_ids: string[]
  related_dimension: string | null
  expected_outcome: string
  effort: string
  dependency: string | null
}
export interface PrepItem {
  item: string
  status: string
  reason: string
  official_requirement: boolean
}
export interface GapAction {
  gap: string
  evidence: string
  impact: string
  action: string
  timeframe: string
  related_opportunities: string[]
  kind: string
}
export interface SkillAction {
  skill: string
  connected_to: string
  action: string
}
export interface PortfolioAction {
  objective: string
  demonstrates: string
  artifact: string
  related_gap: string | null
  timeframe: string
}
export interface NetworkingAction {
  action: string
  rationale: string
}
export interface SuccessMetric {
  horizon: string
  metric: string
}
export interface OpportunityNextSteps {
  candidate_id: string | null
  name: string
  rank: number
  status_line: string
  steps: string[]
}
export interface VerificationReminder {
  issue: string
  action: string
  related_opportunity_ids: string[]
}
export interface PlanOverview {
  direction: string
  primary_objective: string
  preparation_priorities: string[]
  n_priority_opportunities: number
  evidence_note: string
  advice_disclaimer: string
}
export interface StrategicActionPlan {
  overview: PlanOverview
  immediate_priorities: PlanAction[]
  thirty_day: PlanAction[]
  three_to_six_month: PlanAction[]
  application_preparation: PrepItem[]
  gap_actions: GapAction[]
  skill_development: SkillAction[]
  portfolio: PortfolioAction[]
  networking: NetworkingAction[]
  positioning: string
  success_metrics: SuccessMetric[]
  opportunity_next_steps: OpportunityNextSteps[]
  verification_reminders: VerificationReminder[]
  generated_at: string | null
}

// --- advisor (advisor/chat.py AdvisorResponse) -----------------------------------------------

export interface AdvisorResponse {
  answer: string
  key_considerations: string[]
  facts_used: string[]
  uncertainties: string[]
  next_steps: string[]
  referenced_opportunity_ids: string[]
  disclaimer: string | null
  provider: string
  turn: number
}
export interface ChatMessage {
  role: "user" | "assistant"
  content: string
}
export interface AdvisorHistory {
  messages: ChatMessage[]
}

// --- errors (errors.py; spec §8.1) --------------------------------------------------------------

export type ApiErrorCode =
  | "validation_error"
  | "empty_profile"
  | "session_not_found"
  | "not_found"
  | "prerequisite_missing"
  | "not_selected"
  | "unknown_ids"
  | "message_invalid"
  | "stale_generation"
  | "session_ended"
  | "operation_in_progress"
  | "retry_limit_reached"
  | "rate_limited"
  | "busy"
  | "analysis_unavailable"
  | "verification_temporarily_unavailable"
  | "advisor_unavailable"
  | "server_at_capacity"
  | "internal_error"
  | "method_not_allowed"
  | "http_error"
  // produced by the frontend client itself
  | "network"
  | "timeout"

export interface ApiErrorBody {
  error: {
    code: ApiErrorCode | string
    message: string
    retryable: boolean
    detail: Record<string, unknown>
  }
}
