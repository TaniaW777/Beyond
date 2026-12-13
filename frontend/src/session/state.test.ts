import { describe, expect, it } from "vitest"

import { ApiError } from "../api/client"
import type { DiscoverResponse, SessionSummary } from "../api/types"
import discoverFixture from "../test/fixtures/api/discover.json"
import profile from "../test/fixtures/api/profile.json"
import report from "../test/fixtures/api/report.json"
import sessionSummaryFixture from "../test/fixtures/api/session_summary.json"
import { EMPTY_DRAFT } from "../forms/profile"
import {
  STORAGE_KEY,
  type SessionState,
  clearStored,
  discoveryFromResponse,
  firstUnfinishedStage,
  initialState,
  loadStored,
  reducer,
  saveStored,
} from "./state"

const discover = discoverFixture as unknown as DiscoverResponse
const sessionSummary = sessionSummaryFixture as unknown as SessionSummary
const DRAFT = { ...EMPTY_DRAFT, immediate_priority: "A fully funded Master's in ML/AI" }

function withResults(): SessionState {
  let s = initialState({ draft: DRAFT })
  s = reducer(s, { type: "profile/succeeded", sessionId: "s1", generation: 1,
                   analysis: profile.analysis as never, submitted: DRAFT })
  s = reducer(s, { type: "discover/succeeded", response: discover })
  s = reducer(s, { type: "verify/item", candidateId: "c1", item: { state: "done" } })
  s = reducer(s, { type: "report/set", report: report as never })
  s = reducer(s, { type: "chat/succeeded", user: "q", assistant: "a" })
  s = reducer(s, { type: "shortlist/toggle", candidateId: "c1" })
  return s
}

describe("reducer", () => {
  it("a successful profile clears every later result (a new generation)", () => {
    const s = reducer(withResults(), { type: "profile/succeeded", sessionId: "s1", generation: 3,
                                       analysis: profile.analysis as never, submitted: DRAFT })
    expect(s.generation).toBe(3)
    expect(s.discovery).toBeNull()
    expect(s.verify).toEqual({})
    expect(s.report).toBeNull()
    expect(s.chat.messages).toEqual([])
    expect(s.shortlist).toEqual([])
    expect(s.stages.profile).toBe("done")
    expect(s.stages.discover).toBe("idle")
  })

  it("a new discovery clears verification, report, plan and chat, and lists the selection", () => {
    const s = reducer(withResults(), { type: "discover/succeeded", response: { ...discover, generation: 7 } })
    expect(s.generation).toBe(7)
    expect(Object.keys(s.verify)).toEqual(discover.selected_ids)
    expect(Object.values(s.verify).every((v) => v.state === "pending")).toBe(true)
    expect(s.report).toBeNull()
    expect(s.chat.messages).toEqual([])
    expect(s.discovery?.names[discover.selected_ids[0]]).toBe(discover.candidates[0].name)
  })

  it("stage errors are set on failure and cleared when the stage starts again", () => {
    const e = new ApiError({ status: 503, code: "analysis_unavailable", message: "m", retryable: true })
    let s = reducer(initialState(), { type: "stage/fail", stage: "profile", error: e })
    expect(s.stages.profile).toBe("failed")
    expect(s.stageErrors.profile).toBe(e)
    expect(firstUnfinishedStage(s)).toBe("profile")
    s = reducer(s, { type: "stage/start", stage: "profile" })
    expect(s.stageErrors.profile).toBeUndefined()
    expect(s.stages.profile).toBe("running")
  })

  it("session/lost keeps the drafts and the unsent chat message, and forgets server data", () => {
    let s = withResults()
    s = reducer(s, { type: "chat/draft", value: "unsent" })
    s = reducer(s, { type: "session/lost" })
    expect(s.sessionLost).toBe(true)
    expect(s.sessionId).toBeNull()
    expect(s.submitted).toBeNull()
    expect(s.analysis).toBeNull()
    expect(s.draft).toEqual(DRAFT)
    expect(s.chat.draft).toBe("unsent")
  })

  it("session/ended returns to the initial state", () => {
    expect(reducer(withResults(), { type: "session/ended" })).toEqual(initialState())
  })

  it("draft editing and cancel (Screen 11)", () => {
    let s = withResults()
    s = reducer(s, { type: "draft/set", field: "immediate_priority", value: "A research internship" })
    expect(s.draft.immediate_priority).toBe("A research internship")
    s = reducer(s, { type: "draft/reset_to_submitted" })
    expect(s.draft).toEqual(DRAFT)
  })

  it("shortlist toggles", () => {
    let s = reducer(initialState(), { type: "shortlist/toggle", candidateId: "c2" })
    expect(s.shortlist).toEqual(["c2"])
    s = reducer(s, { type: "shortlist/toggle", candidateId: "c2" })
    expect(s.shortlist).toEqual([])
  })

  it("restored state maps the summary onto stages", () => {
    const s = reducer(initialState({ sessionId: "s1" }), {
      type: "session/restored",
      summary: { generation: 4, expires_in_s: 3000, op_running: null, has_analysis: true, cv: null,
                 discovery: { status: "partial", selected_ids: ["c1", "c2"], unchecked_without_url: 1 },
                 verified_ids: [], failed_ids: ["c1", "c2"], has_report: false, has_action_plan: false,
                 previous_results: null },
      analysis: profile.analysis as never, report: null, plan: null, messages: [],
    })
    expect(s.restoring).toBe(false)
    expect(s.generation).toBe(4)
    expect(s.verify).toEqual({ c1: { state: "temporary_failure" }, c2: { state: "temporary_failure" } })
    expect(s.stages).toEqual({ profile: "done", discover: "done", verify: "done",
                               match: "skipped", report: "skipped", plan: "skipped" })
    expect(s.discovery?.unchecked_without_url).toBe(1)
  })

  describe("DQ6 discovery provenance", () => {
    function restore(summary: SessionSummary): SessionState {
      return reducer(initialState({ sessionId: "s1" }), {
        type: "session/restored", summary,
        analysis: profile.analysis as never, report: null, plan: null, messages: [],
      })
    }

    it("restores every persisted provenance field from the summary", () => {
      const s = restore(sessionSummary)
      const d = s.discovery!
      expect(d.provenance_available).toBe(true)
      expect(d.complete).toBe(true)
      expect(d.fallback_used).toBe(false)
      expect(d.slot_busy).toBe(false)
      expect(d.shared_budget_exhausted).toBe(false)
      expect(d.provider).toEqual({ name: "fake_search", available: true })
      expect(d.discovery_timestamp).toBe("2026-01-01T00:00:00Z")
      expect(d.query_runs).toEqual(sessionSummary.discovery!.query_runs)
      expect(d.query_runs?.[0].query_index).toBe(0)
      expect(d.query_runs?.[0].objective_id).toBe("o1")
      expect(d.queries).toEqual(sessionSummary.discovery!.queries)
      expect(d.tokens_spent).toBe(4000)
      expect(d.candidate_count).toBe(3)
      expect(d.selection_statistics?.selected_count).toBe(3)
      expect(d.objectives?.[0]).toMatchObject({
        id: "o1", query_indices: [0, 2], attempted_query_indices: [0, 2],
        selected_candidate_ids: ["c1", "c2", "c3"],
      })
      expect(d.unsearched_objective_ids).toEqual([])
      expect(d.unresolved_objective_ids).toEqual([])
      expect(d.failed_query_indices).toEqual([])
      expect(d.failed_query_categories).toEqual([])
      expect(d.unattempted_query_indices).toEqual([])
      expect(d.limitations).toEqual([])
    })

    it("keeps a legacy summary's unknown provenance as null, not false", () => {
      const legacy: SessionSummary = {
        ...sessionSummary,
        discovery: { status: "partial", selected_ids: ["c1"], unchecked_without_url: 2 },
      }
      const d = restore(legacy).discovery!
      expect(d.provenance_available).toBe(false)
      expect(d.selected_ids).toEqual(["c1"])
      expect(d.unchecked_without_url).toBe(2)
      expect(d.complete).toBeNull()
      expect(d.provider).toBeNull()
      expect(d.fallback_used).toBeNull()
      expect(d.fallback_provider).toBeNull()
      expect(d.degraded_reason).toBeNull()
      expect(d.shared_budget_exhausted).toBeNull()
      expect(d.slot_busy).toBeNull()
      expect(d.discovery_timestamp).toBeNull()
      expect(d.queries).toBeNull()
      expect(d.query_runs).toBeNull()
      expect(d.tokens_spent).toBeNull()
      expect(d.candidate_count).toBeNull()
      expect(d.selection_statistics).toBeNull()
      expect(d.objectives).toBeNull()
      expect(d.unsearched_objective_ids).toBeNull()
      expect(d.unresolved_objective_ids).toBeNull()
      expect(d.failed_query_indices).toBeNull()
      expect(d.failed_query_categories).toBeNull()
      expect(d.unattempted_query_indices).toBeNull()
      expect(d.limitations).toBeNull()
    })

    it("keeps the provenance carried by a live discovery response", () => {
      const d = discoveryFromResponse(discover)
      expect(d.provenance_available).toBe(true)
      expect(d.query_runs).toEqual(discover.query_runs)
      expect(d.queries?.[0]).toEqual({
        query_index: 0, theme: discover.queries[0].theme,
        query: discover.queries[0].query, objective_id: "o1",
      })
      expect(d.tokens_spent).toBe(discover.tokens_spent)
      expect(d.candidate_count).toBe(discover.candidates.length)
      expect(d.fallback_used).toBe(discover.fallback_used)
      // summary-only fields are not invented for a live response
      expect(d.complete).toBeNull()
      expect(d.provider).toBeNull()
      expect(d.objectives).toBeNull()
    })
  })
})

describe("sessionStorage (key beyond.v1, spec §6.4)", () => {
  it("stores only the session ID, generation and drafts — never results", () => {
    const s = withResults()
    saveStored(s)
    const raw = JSON.parse(window.sessionStorage.getItem(STORAGE_KEY)!)
    expect(Object.keys(raw).sort()).toEqual(["draft", "generation", "run", "session_id", "submitted"])
    expect(raw.session_id).toBe("s1")
    expect(JSON.stringify(raw)).not.toContain(report.overview.title)
    expect(loadStored()).toEqual({ session_id: "s1", generation: s.generation, draft: DRAFT, submitted: DRAFT, run: null })
  })

  it("survives corrupt or missing data", () => {
    window.sessionStorage.setItem(STORAGE_KEY, "{not json")
    expect(loadStored()).toBeNull()
    clearStored()
    expect(loadStored()).toBeNull()
  })

  it("a stored session starts in the restoring state", () => {
    expect(initialState({ sessionId: "s1" }).restoring).toBe(true)
    expect(initialState().restoring).toBe(false)
  })
})
