// R1 (rerun keeps the last successful results) and R2 (survive an interrupted
// analysis): pipeline behavior with a fake API.
import { describe, expect, it, vi } from "vitest"

import { ApiError } from "../api/client"
import type { SessionSummary } from "../api/types"
import { EMPTY_DRAFT } from "../forms/profile"
import { fakeApi, fixtures } from "../test/fakeApi"
import { createPipeline } from "./pipeline"
import { RERUN_CONFIRM, startRun } from "./rerun"
import { createSessionStore } from "./SessionContext"
import { type SessionState, hasCompleteResults, initialState, resultsView } from "./state"

const DRAFT = { ...EMPTY_DRAFT, immediate_priority: "A fully funded Master's in ML/AI" }
const err = (code: string, status: number, retryable = false, retryAfterS: number | null = null) =>
  new ApiError({ status, code, message: `${code} message`, retryable, retryAfterS })

function harness(over = {}, state: Partial<SessionState> = {}) {
  const { api, calls } = fakeApi(over)
  const store = createSessionStore({ ...initialState({ draft: DRAFT }), ...state })
  const pipeline = createPipeline({ api, getState: store.getState, dispatch: store.dispatch,
                                    sleep: async () => {}, pollMs: 1 })
  return { api, calls, store, pipeline, state: () => store.getState() }
}

async function completed() {
  const h = harness()
  await h.pipeline.run()
  expect(hasCompleteResults(h.state())).toBe(true)
  return h
}

describe("R1: a rerun keeps the last successful results", () => {
  it("a first successful run is recorded as earlier results", async () => {
    const h = await completed()
    expect(h.state().hasPreviousResults).toBe(true)
    expect(h.state().lastRun?.outcome).toBe("succeeded")
    expect(h.calls).not.toContain("restoreResults")
  })

  it("during a rerun the screens show the earlier results", async () => {
    const h = await completed()
    let release!: (v: unknown) => void
    h.api.discover = vi.fn(() => new Promise((r) => { release = r })) as never
    const run = h.pipeline.run()
    await vi.waitFor(() => expect(release).toBeDefined())
    const s = h.state()
    expect(s.report).toBeNull()                              // working state of the new run
    expect(resultsView(s).report).toEqual(fixtures.report)   // what the screens show
    expect(resultsView(s).plan).toEqual(fixtures.actionPlan)
    release(fixtures.discover)
    await run
  })

  it("a rate-limited rerun restores the earlier results on the server and shows why", async () => {
    const h = await completed()
    h.api.discover = vi.fn(async () => { throw err("rate_limited", 429, true, 3576) }) as never
    h.calls.length = 0
    await h.pipeline.run()
    expect(h.calls).toContain("restoreResults")
    const s = h.state()
    expect(s.previous).toBeNull()
    expect(s.report).toEqual(fixtures.report)
    expect(s.plan).toEqual(fixtures.actionPlan)
    expect(s.lastRun).toMatchObject({ outcome: "failed", restoredPrevious: true })
    expect(s.lastRun?.error?.code).toBe("rate_limited")
    expect(s.lastRun?.error?.retryAfterS).toBe(3576)
  })

  it("a rerun that checks nothing is not a success, and keeps the earlier results", async () => {
    const h = await completed()
    h.api.verifyOne = vi.fn(async () => { throw err("verification_temporarily_unavailable", 503, true, 5) }) as never
    await h.pipeline.run()
    expect(h.state().lastRun).toMatchObject({ outcome: "incomplete", restoredPrevious: true })
    expect(h.state().report).toEqual(fixtures.report)
  })

  it("a failed first run has nothing to restore", async () => {
    const h = harness({ submitProfile: async () => { throw err("analysis_unavailable", 503, true, 30) } })
    await h.pipeline.run()
    expect(h.calls).not.toContain("restoreResults")
    expect(h.state().lastRun).toMatchObject({ outcome: "failed" })
    expect(h.state().stageErrors.profile?.code).toBe("analysis_unavailable")
  })

  it("a successful rerun replaces the results", async () => {
    const h = await completed()
    await h.pipeline.run()
    expect(h.state().lastRun?.outcome).toBe("succeeded")
    expect(h.state().previous).toBeNull()
  })

  it("asks before rerunning when earlier results exist; cancel starts nothing", async () => {
    const h = await completed()
    h.calls.length = 0
    const confirm = vi.fn(() => false)
    expect(startRun(h.state(), h.pipeline, confirm)).toBe(false)
    expect(confirm).toHaveBeenCalledWith(RERUN_CONFIRM)
    expect(h.calls).toEqual([])
    const fresh = harness()
    const ask = vi.fn(() => true)
    expect(startRun(fresh.state(), fresh.pipeline, ask)).toBe(true)
    expect(ask).not.toHaveBeenCalled()                       // nothing to lose on a first run
  })
})

describe("R2: survive an interrupted analysis", () => {
  const summary = (over: Partial<SessionSummary>): SessionSummary =>
    ({ ...(fixtures.sessionSummary as SessionSummary), ...over })

  it("waits while the server still runs the interrupted request, then continues the run", async () => {
    let polls = 0
    const h = harness({
      getSession: async () => {
        polls += 1
        if (polls < 3) return summary({ op_running: "profile", generation: 0, has_analysis: false,
          discovery: null, verified_ids: [], has_report: false, has_action_plan: false })
        return summary({ op_running: null, generation: 1, has_analysis: true, discovery: null,
          verified_ids: [], failed_ids: [], has_report: false, has_action_plan: false, previous_results: null })
      },
    }, { sessionId: "session-fixture", restoring: true, run: { startedGeneration: 0, rerun: false } })
    await h.pipeline.restore()
    expect(polls).toBeGreaterThanOrEqual(3)
    // the profile committed while the page was gone: the run continues from discovery
    expect(h.calls.filter((c) => c === "discover")).toHaveLength(1)
    expect(h.calls).not.toContain("submitProfile")
    expect(h.state().lastRun?.outcome).toBe("succeeded")
    expect(h.state().run).toBeNull()
  })

  it("a profile request that never completed is reported as interrupted", async () => {
    const h = harness({
      getSession: async () => summary({ op_running: null, generation: 0, has_analysis: false, discovery: null,
        verified_ids: [], failed_ids: [], has_report: false, has_action_plan: false, previous_results: null }),
    }, { sessionId: "session-fixture", restoring: true, run: { startedGeneration: 0, rerun: false } })
    await h.pipeline.restore()
    expect(h.state().lastRun).toMatchObject({ outcome: "interrupted", restoredPrevious: false })
    expect(h.calls).not.toContain("submitProfile")
  })

  it("an interrupted rerun brings the earlier results back", async () => {
    const h = harness({
      getSession: async () => summary({ op_running: null, generation: 4 }),
    }, { sessionId: "session-fixture", restoring: true, run: { startedGeneration: 4, rerun: true } })
    await h.pipeline.restore()
    expect(h.calls).toContain("restoreResults")
    expect(h.state().lastRun).toMatchObject({ outcome: "interrupted", restoredPrevious: true })
    expect(h.state().report).toEqual(fixtures.report)
  })

  it("after discovery committed, verification continues with the unchecked candidates", async () => {
    const sel = fixtures.discover.selected_ids
    const h = harness({
      getSession: async () => summary({ op_running: null, generation: 2, has_analysis: true,
        discovery: { status: "success", selected_ids: sel, unchecked_without_url: 0 },
        verified_ids: [sel[0]], failed_ids: [], has_report: false, has_action_plan: false, previous_results: null }),
    }, { sessionId: "session-fixture", restoring: true, run: { startedGeneration: 0, rerun: false } })
    await h.pipeline.restore()
    expect(h.calls.filter((c) => c.startsWith("verifyOne"))).toEqual(sel.slice(1).map((id) => `verifyOne:${id}`))
    expect(h.calls).toEqual(expect.arrayContaining(["match", "generateReport", "generateActionPlan"]))
  })

  it("a reload without a run in progress only restores", async () => {
    const h = harness({}, { sessionId: "session-fixture", restoring: true })
    await h.pipeline.restore()
    expect(h.calls.sort()).toEqual(["getActionPlan", "getAdvisorHistory", "getAnalysis", "getReport", "getSession"])
  })
})
