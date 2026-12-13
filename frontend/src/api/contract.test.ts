// Contract check between the hand-written types and the backend's real
// responses. The fixtures are produced by backend/tests/test_contract_fixtures.py
// (which fails when they're out of date). Each KEYS object is typed
// Record<keyof T, true>, so TypeScript fails if it doesn't list exactly the
// fields of T, and the tests fail if the backend sends different fields.

import { describe, expect, it, vi } from "vitest"

import * as api from "./endpoints"
import type {
  AdvisorHistory,
  AdvisorResponse,
  ApiErrorBody,
  ClaimCategory,
  DiscoverResponse,
  MatchResponse,
  ObjectiveType,
  OpportunityCandidate,
  OpportunityMatch,
  OpportunityReport,
  ProfileAnalysis,
  ProfileResponse,
  ReportEntry,
  ReportOverview,
  SearchIntent,
  SessionCreated,
  SessionDiscoverySummary,
  SessionSummary,
  StrategicActionPlan,
  VerifiedOpportunity,
  VerifyOneResponse,
} from "./types"
import actionPlan from "../test/fixtures/api/action_plan.json"
import advisorChat from "../test/fixtures/api/advisor_chat.json"
import advisorHistory from "../test/fixtures/api/advisor_history.json"
import discover from "../test/fixtures/api/discover.json"
import errorBusy from "../test/fixtures/api/error_busy.json"
import matchFixture from "../test/fixtures/api/match.json"
import profile from "../test/fixtures/api/profile.json"
import report from "../test/fixtures/api/report.json"
import sessionCreated from "../test/fixtures/api/session_created.json"
import sessionSummary from "../test/fixtures/api/session_summary.json"
import verifyOne from "../test/fixtures/api/verify_one.json"

type Keys<T> = Record<keyof T, true>

const SESSION_CREATED: Keys<SessionCreated> = { session_id: true, expires_in_s: true, generation: true }
const SESSION_SUMMARY: Keys<SessionSummary> = {
  generation: true, expires_in_s: true, op_running: true, has_analysis: true, cv: true,
  discovery: true, verified_ids: true, failed_ids: true, has_report: true, has_action_plan: true,
  previous_results: true,
}
const SESSION_DISCOVERY: Keys<SessionDiscoverySummary> = {
  status: true, selected_ids: true, unchecked_without_url: true, provenance_available: true,
  complete: true, provider: true, fallback_used: true, fallback_provider: true,
  degraded_reason: true, shared_budget_exhausted: true, slot_busy: true,
  discovery_timestamp: true, queries: true, query_runs: true, tokens_spent: true,
  candidate_count: true, selection_statistics: true, objectives: true,
  unsearched_objective_ids: true, unresolved_objective_ids: true,
  failed_query_indices: true, failed_query_categories: true,
  unattempted_query_indices: true, limitations: true,
}
const PROFILE_RESPONSE: Keys<ProfileResponse> = { session_id: true, generation: true, cv_used: true, analysis: true }
const PROFILE_ANALYSIS: Keys<ProfileAnalysis> = {
  narrative_summary: true, user_evidence: true, goals: true, constraints: true, profile_gaps: true,
  profile_uncertainties: true, search_signals: true, profile_snapshot: true, strengths: true,
  technical_capabilities: true, academic_profile: true, leadership_impact: true,
  professional_readiness: true, career_direction: true, competitive_strengths: true, gaps: true,
  preparation_priorities: true, provider: true, analyzed_at: true, immediate_priority: true,
}
const DISCOVER: Keys<DiscoverResponse> = {
  status: true, generation: true, fallback_used: true, fallback_provider: true, degraded_reason: true,
  search_intent: true, queries: true, query_runs: true, tokens_spent: true, slot_busy: true,
  retry_after_s: true, shared_budget_exhausted: true, selected_ids: true,
  unchecked_without_url: true, candidates: true, note: true,
}
const SEARCH_INTENT: Keys<SearchIntent> = {
  primary_goal: true, target_degree: true, target_fields: true, funding_requirement: true,
  geography: true, current_level: true, themes: true, eligibility_signals: true, constraints: true,
  signals_to_explore: true, objectives: true, unsearched_objectives: true,
}
const CANDIDATE: Keys<OpportunityCandidate> = {
  name: true, organization: true, url: true, source: true, discovered_via: true, raw_details: true,
  found_in_queries: true, candidate_id: true, opportunity_type: true, objective_ids: true,
  location_text: true, deadline_text: true, compensation_text: true, citations: true,
  excluded_reason: true,
}
const VERIFY_ONE: Keys<VerifyOneResponse> = { verified: true, cached: true }
const VERIFIED: Keys<VerifiedOpportunity> = {
  candidate: true, source_url: true, source_kind: true, claims: true, fetch_status: true,
  verified_at: true, candidate_id: true, source_classification: true, evidence: true,
  unresolved: true, conflicts: true, stale_claims: true, resolution_note: true, overall_status: true,
}
const MATCH_RESPONSE: Keys<MatchResponse> = { ranking: true, matches: true, note: true }
const MATCH_RANKING_ITEM: Keys<MatchResponse["ranking"][number]> = {
  rank: true, candidate_id: true, opportunity: true, eligibility_status: true,
  compatibility_score: true, confidence_score: true, funding_fit: true, actionability_status: true,
}
const OPPORTUNITY_MATCH: Keys<OpportunityMatch> = {
  candidate_id: true, opportunity_name: true, eligibility_status: true,
  compatibility_score: true, confidence_score: true, requirement_matches: true,
  strengths: true, risks: true, unknowns: true, gaps: true, ranking_reasons: true,
  actionability_status: true, funding_fit: true, overall_status: true, objective_ids: true,
}
const REPORT: Keys<OpportunityReport> = { overview: true, entries: true, generated_at: true }
const REPORT_OVERVIEW: Keys<ReportOverview> = {
  title: true, n_opportunities: true, profile_summary: true, generation_status: true,
  ordering_basis: true, scores_disclaimer: true, limitations: true,
  discovery_metadata_available: true, discovery_status: true, discovery_complete: true,
  fallback_used: true, failed_query_indices: true, failed_query_categories: true,
  unresolved_objective_ids: true, excluded_wrong_type: true,
}
const REPORT_ENTRY: Keys<ReportEntry> = {
  rank: true, candidate_id: true, name: true, organization: true, source_url: true,
  priority_label: true, compatibility_score: true, confidence_score: true, eligibility_status: true,
  actionability_status: true, rationale: true, strengths: true, gaps: true, risks: true,
  unknowns: true, funding: true, deadline: true, strategy: true, evidence_ids: true,
  epistemic_notes: true, objective_ids: true, origin: true, query_themes: true,
  query_indices: true,
}
const PLAN: Keys<StrategicActionPlan> = {
  overview: true, immediate_priorities: true, thirty_day: true, three_to_six_month: true,
  application_preparation: true, gap_actions: true, skill_development: true, portfolio: true,
  networking: true, positioning: true, success_metrics: true, opportunity_next_steps: true,
  verification_reminders: true, generated_at: true,
}
const ADVISOR: Keys<AdvisorResponse> = {
  answer: true, key_considerations: true, facts_used: true, uncertainties: true, next_steps: true,
  referenced_opportunity_ids: true, disclaimer: true, provider: true, turn: true,
}
const HISTORY: Keys<AdvisorHistory> = { messages: true }
const ERROR: Keys<ApiErrorBody["error"]> = { code: true, message: true, retryable: true, detail: true }

const sorted = (o: object) => Object.keys(o).sort()

describe("fixtures have exactly the fields the types declare", () => {
  it.each([
    ["session_created", sessionCreated, SESSION_CREATED],
    ["session_summary", sessionSummary, SESSION_SUMMARY],
    ["session_summary.discovery", sessionSummary.discovery, SESSION_DISCOVERY],
    ["profile", profile, PROFILE_RESPONSE],
    ["profile.analysis", profile.analysis, PROFILE_ANALYSIS],
    ["discover", discover, DISCOVER],
    ["discover.search_intent", discover.search_intent, SEARCH_INTENT],
    ["discover.candidates[0]", discover.candidates[0], CANDIDATE],
    ["verify_one", verifyOne, VERIFY_ONE],
    ["verify_one.verified", verifyOne.verified, VERIFIED],
    ["match", matchFixture, MATCH_RESPONSE],
    ["match.ranking[0]", matchFixture.ranking[0], MATCH_RANKING_ITEM],
    ["match.matches[0]", matchFixture.matches[0], OPPORTUNITY_MATCH],
    ["report", report, REPORT],
    ["report.overview", report.overview, REPORT_OVERVIEW],
    ["report.entries[0]", report.entries[0], REPORT_ENTRY],
    ["action_plan", actionPlan, PLAN],
    ["advisor_chat", advisorChat, ADVISOR],
    ["advisor_history", advisorHistory, HISTORY],
    ["error_busy.error", errorBusy.error, ERROR],
  ])("%s", (_name, fixture, keys) => {
    expect(fixture).toBeTruthy()
    expect(sorted(fixture as object)).toEqual(sorted(keys))
  })

  it("OpportunityMatch handles populated and empty objective_ids arrays", () => {
    const populated: OpportunityMatch = matchFixture.matches[0] as OpportunityMatch
    expect(Array.isArray(populated.objective_ids)).toBe(true)
    expect(populated.objective_ids).toEqual(["o1"])

    const emptyMatch: OpportunityMatch = { ...populated, objective_ids: [] }
    expect(emptyMatch.objective_ids).toEqual([])
  })

  it("the journey fixtures are internally consistent", () => {
    expect(discover.selected_ids.length).toBeGreaterThan(0)
    expect(discover.selected_ids.length).toBeLessThanOrEqual(5)
    expect(verifyOne.verified.candidate_id).toBe(discover.selected_ids[0])
    expect(report.entries.map((e) => e.candidate_id).sort()).toEqual([...discover.selected_ids].sort())
    expect(sessionSummary.generation).toBe(discover.generation)
    expect(advisorHistory.messages.map((m) => m.role)).toEqual(["user", "assistant"])
  })
})

describe("endpoint functions send the backend's exact request shape", () => {
  function capture(body: unknown, status = 200) {
    const fetchMock = vi.fn(async () => new Response(JSON.stringify(body), { status }))
    vi.stubGlobal("fetch", fetchMock)
    return () => {
      const [url, init] = fetchMock.mock.calls.at(-1) as unknown as [string, RequestInit]
      return { url, method: init.method, json: init.body ? JSON.parse(init.body as string) : undefined }
    }
  }

  it("session endpoints", async () => {
    const last = capture(sessionCreated, 201)
    expect(await api.createSession()).toEqual(sessionCreated)
    expect(last()).toEqual({ url: "/api/session", method: "POST", json: undefined })
    await api.getSession("a/b")
    expect(last().url).toBe("/api/session/a%2Fb")             // IDs are encoded
    await api.deleteSession("s1")
    expect(last()).toMatchObject({ url: "/api/session/s1", method: "DELETE" })
  })

  it("profile, discover, verify, match, report, plan, chat", async () => {
    const last = capture({})
    await api.submitProfile({ immediate_priority: "A funded Master's" })
    expect(last()).toEqual({ url: "/api/profile", method: "POST",
      json: { session_id: null, profile: { immediate_priority: "A funded Master's" } } })
    await api.submitProfile({ immediate_priority: "A funded Master's" }, "s1")
    expect(last().json.session_id).toBe("s1")
    await api.discover("s1", 3)
    expect(last()).toEqual({ url: "/api/discover", method: "POST", json: { session_id: "s1", generation: 3 } })
    await api.verifyOne("s1", 3, "c2")
    expect(last().json).toEqual({ session_id: "s1", generation: 3, candidate_ids: ["c2"] })
    for (const [fn, url] of [[api.match, "/api/match"], [api.generateReport, "/api/report"],
                             [api.generateActionPlan, "/api/action-plan"]] as const) {
      await fn("s1", 3)
      expect(last()).toEqual({ url, method: "POST", json: { session_id: "s1", generation: 3 } })
    }
    await api.advisorChat("s1", 3, "What first?")
    expect(last().json).toEqual({ session_id: "s1", generation: 3, message: "What first?" })
  })

  it("retrieval endpoints", async () => {
    const last = capture({})
    for (const [fn, suffix] of [[api.getAnalysis, "analysis"], [api.getReport, "report"],
                                [api.getActionPlan, "action-plan"],
                                [api.getAdvisorHistory, "advisor/history"]] as const) {
      await fn("s1")
      expect(last()).toEqual({ url: `/api/session/s1/${suffix}`, method: "GET", json: undefined })
    }
  })

  it("long operations get aligned timeouts without flattening non-180s routes", () => {
    expect(api.TIMEOUTS_MS).toEqual({ profile: 195_000, discover: 1_020_000, verify: 120_000,
                                      chat: 195_000, default: 15_000 })
  })

  it("ObjectiveType matches the backend canonical ObjectiveType enum", () => {
    const ALL_OBJECTIVE_TYPES: Record<ObjectiveType, true> = {
      internship: true,
      job: true,
      part_time_job: true,
      scholarship: true,
      fellowship: true,
      degree_program: true,
      research_position: true,
      training: true,
      competition: true,
      grant: true,
      other: true,
    }
    expect(Object.keys(ALL_OBJECTIVE_TYPES).sort()).toEqual([
      "competition", "degree_program", "fellowship", "grant", "internship",
      "job", "other", "part_time_job", "research_position", "scholarship", "training",
    ])
  })

  it("ClaimCategory includes opportunity_type and compensation alongside all backend categories", () => {
    const ALL_CLAIM_CATEGORIES: Record<ClaimCategory, true> = {
      program_identity: true,
      organization: true,
      program_type: true,
      opportunity_type: true,
      degree_level: true,
      field: true,
      study_location: true,
      funding: true,
      funding_scope: true,
      compensation: true,
      tuition_coverage: true,
      living_support: true,
      travel_support: true,
      deadline: true,
      application_open_date: true,
      eligibility: true,
      citizenship_eligibility: true,
      academic_requirements: true,
      language_requirements: true,
      application_url: true,
      program_url: true,
      application_status: true,
      program_duration: true,
    }
    expect(Object.keys(ALL_CLAIM_CATEGORIES)).toHaveLength(23)
  })
})
