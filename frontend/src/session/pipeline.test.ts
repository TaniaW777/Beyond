import { describe, expect, it, vi } from "vitest"

import { ApiError } from "../api/client"
import type { DiscoverResponse } from "../api/types"
import actionPlan from "../test/fixtures/api/action_plan.json"
import advisorChat from "../test/fixtures/api/advisor_chat.json"
import discoverFixture from "../test/fixtures/api/discover.json"
import profile from "../test/fixtures/api/profile.json"
import report from "../test/fixtures/api/report.json"
import sessionCreated from "../test/fixtures/api/session_created.json"
import sessionSummary from "../test/fixtures/api/session_summary.json"
import verifyOne from "../test/fixtures/api/verify_one.json"
import { EMPTY_DRAFT } from "../forms/profile"
import { type Api, createPipeline } from "./pipeline"
import { createSessionStore } from "./SessionContext"
import { type SessionState, initialState } from "./state"

const DRAFT = { ...EMPTY_DRAFT, immediate_priority: "A fully funded Master's in ML/AI" }
const discover = discoverFixture as unknown as DiscoverResponse

function err(code: string, status: number, retryable = false, retryAfterS: number | null = null,
             detail: Record<string, unknown> = {}) {
  return new ApiError({ status, code, message: `${code} message`, retryable, retryAfterS, detail })
}

function fakeApi(over: Partial<Record<keyof Api, (...a: never[]) => unknown>> = {}) {
  const calls: string[] = []
  const base: Record<keyof Api, (...a: never[]) => unknown> = {
    createSession: async () => sessionCreated,
    restoreResults: async () => sessionSummary,
    submitProfile: async () => profile,
    discover: async () => discover,
    verifyOne: async (_s: string, _g: number, id: string) =>
      ({ verified: { ...verifyOne.verified, candidate_id: id }, cached: false }),
    match: async () => ({ ranking: [], matches: [], note: "" }),
    generateReport: async () => report,
    generateActionPlan: async () => actionPlan,
    getSession: async () => sessionSummary,
    getAnalysis: async () => profile.analysis,
    getReport: async () => report,
    getActionPlan: async () => actionPlan,
    getAdvisorHistory: async () => ({ messages: [] }),
    advisorChat: async () => advisorChat,
    deleteSession: async () => ({ deleted: true }),
  }
  const api = {} as Record<string, unknown>
  for (const name of Object.keys(base) as (keyof Api)[]) {
    const impl = over[name] ?? base[name]
    api[name] = vi.fn(async (...args: never[]) => {
      calls.push(name === "verifyOne" ? `verifyOne:${String(args[2])}` : name)
      return impl(...args)
    })
  }
  return { api: api as unknown as Api, calls }
}

function harness(over = {}, state: Partial<SessionState> = {}) {
  const { api, calls } = fakeApi(over)
  const store = createSessionStore({ ...initialState({ draft: DRAFT }), ...state })
  const sleeps: number[] = []
  const pipeline = createPipeline({
    api, getState: store.getState, dispatch: store.dispatch,
    sleep: async (ms) => { sleeps.push(ms) },
  })
  return { api, calls, store, pipeline, sleeps, state: () => store.getState() }
}

const SELECTED = discover.selected_ids

describe("a full run", () => {
  it("runs every stage in order and stores each result", async () => {
    const h = harness()
    await h.pipeline.run()
    expect(h.calls).toEqual(["createSession", "submitProfile", "discover", ...SELECTED.map((id) => `verifyOne:${id}`),
                             "match", "generateReport", "generateActionPlan"])
    const s = h.state()
    expect(Object.values(s.stages)).toEqual(["done", "done", "done", "done", "done", "done"])
    expect(s.sessionId).toBe(profile.session_id)
    expect(s.generation).toBe(discover.generation)          // discovery moved it forward
    expect(s.submitted).toEqual(DRAFT)
    expect(s.discovery?.selected_ids).toEqual(SELECTED)
    expect(Object.values(s.verify).every((v) => v.state === "done")).toBe(true)
    expect(s.report).toEqual(report)
    expect(s.plan).toEqual(actionPlan)
  })

  it("sends the generation it holds with every later request", async () => {
    const h = harness()
    await h.pipeline.run()
    expect(h.api.discover).toHaveBeenCalledWith(profile.session_id, profile.generation)
    expect(h.api.verifyOne).toHaveBeenCalledWith(profile.session_id, discover.generation, SELECTED[0])
    expect(h.api.generateActionPlan).toHaveBeenCalledWith(profile.session_id, discover.generation)
  })

  it("R2: creates the session before the long profile request, and reuses it for a regeneration", async () => {
    const h = harness()
    await h.pipeline.run()
    expect(h.calls.slice(0, 2)).toEqual(["createSession", "submitProfile"])
    expect(h.api.submitProfile).toHaveBeenLastCalledWith(expect.any(Object), sessionCreated.session_id)
    h.calls.length = 0
    await h.pipeline.run()
    expect(h.calls).not.toContain("createSession")
    expect(h.api.submitProfile).toHaveBeenLastCalledWith(expect.any(Object), profile.session_id)
  })

  it("a second run while one is in progress joins it (no duplicate submission)", async () => {
    let release!: () => void
    const h = harness({ submitProfile: () => new Promise((r) => { release = () => r(profile) }) })
    const a = h.pipeline.run()
    const b = h.pipeline.run()
    expect(h.pipeline.running).toBe(true)
    await vi.waitFor(() => expect(release).toBeDefined())   // after createSession (R2)
    release()
    await Promise.all([a, b])
    expect(h.calls.filter((c) => c === "submitProfile")).toHaveLength(1)
  })
})

describe("failures stop the run at that stage", () => {
  it.each([
    ["profile", "submitProfile", err("analysis_unavailable", 503, true, 30)],
    ["discover", "discover", err("rate_limited", 429, true, 900)],
    ["match", "match", err("internal_error", 500)],
    ["report", "generateReport", err("prerequisite_missing", 400)],
    ["plan", "generateActionPlan", err("prerequisite_missing", 400)],
  ])("%s", async (stage, fn, error) => {
    const h = harness({ [fn]: async () => { throw error } })
    await h.pipeline.run()
    const s = h.state()
    expect(s.stages[stage as keyof typeof s.stages]).toBe("failed")
    expect(s.stageErrors[stage as keyof typeof s.stageErrors]).toBe(error)
    const order = ["profile", "discover", "verify", "match", "report", "plan"]
    for (const later of order.slice(order.indexOf(stage) + 1)) {
      expect(s.stages[later as keyof typeof s.stages]).toBe("idle")
    }
  })

  it("profile and discover are never retried automatically", async () => {
    const h = harness({ submitProfile: async () => { throw err("analysis_unavailable", 503, true, 30) } })
    await h.pipeline.run()
    expect(h.calls).toEqual(["createSession", "submitProfile"])
    expect(h.sleeps).toEqual([])
    const h2 = harness({ discover: async () => { throw err("busy", 429, true, 15) } })
    await h2.pipeline.run()
    expect(h2.calls.filter((c) => c === "discover")).toHaveLength(1)
  })

  it("match, report and plan are retried once after Retry-After", async () => {
    let n = 0
    const h = harness({ generateReport: async () => {
      n += 1
      if (n === 1) throw err("busy", 429, true, 15)
      return report
    } })
    await h.pipeline.run()
    expect(h.sleeps).toEqual([15_000])
    expect(h.state().stages.report).toBe("done")
    expect(n).toBe(2)
  })

  it("a retryable failure that happens again is reported, with no third attempt", async () => {
    const h = harness({ generateActionPlan: async () => { throw err("internal_error", 500, true) } })
    await h.pipeline.run()
    expect(h.calls.filter((c) => c === "generateActionPlan")).toHaveLength(2)
    expect(h.sleeps).toEqual([5_000])                   // no Retry-After: 5 s
    expect(h.state().stages.plan).toBe("failed")
  })

  it("resume() restarts from the failed stage", async () => {
    let fail = true
    const h = harness({ generateReport: async () => {
      if (fail) throw err("prerequisite_missing", 400)
      return report
    } })
    await h.pipeline.run()
    expect(h.state().stages.report).toBe("failed")
    fail = false
    h.calls.length = 0
    await h.pipeline.resume()
    expect(h.calls).toEqual(["generateReport", "generateActionPlan"])
    expect(h.state().stages.report).toBe("done")
  })
})

describe("verification, one candidate at a time (spec §7.4)", () => {
  it("a temporary failure is retried once after Retry-After, then shown on its row; the loop goes on", async () => {
    const bad = SELECTED[1]
    const h = harness({ verifyOne: async (_s: string, _g: number, id: string) => {
      if (id === bad) throw err("verification_temporarily_unavailable", 503, true, 5, { candidate_id: id })
      return { verified: { ...verifyOne.verified, candidate_id: id }, cached: false }
    } })
    await h.pipeline.run()
    const s = h.state()
    expect(h.calls.filter((c) => c === `verifyOne:${bad}`)).toHaveLength(2)
    expect(h.sleeps).toEqual([5_000])
    expect(s.verify[bad].state).toBe("temporary_failure")
    expect(s.verify[bad].error?.code).toBe("verification_temporarily_unavailable")
    expect(s.verify[SELECTED[2]].state).toBe("done")    // carried on to the next one
    expect(s.stages.verify).toBe("done")
    expect(s.stages.report).toBe("done")                 // built on what was verified
  })

  it("a retry limit is shown on the row without a retry", async () => {
    const h = harness({ verifyOne: async () => { throw err("retry_limit_reached", 409) } })
    await h.pipeline.run()
    expect(h.sleeps).toEqual([])
    expect(Object.values(h.state().verify).every((v) => v.state === "temporary_failure")).toBe(true)
  })

  it("with nothing verified, match, report and plan are skipped (§7.5)", async () => {
    const h = harness({ verifyOne: async () => { throw err("verification_temporarily_unavailable", 503, true, 5) } })
    await h.pipeline.run()
    const s = h.state()
    expect([s.stages.match, s.stages.report, s.stages.plan]).toEqual(["skipped", "skipped", "skipped"])
    expect(h.calls).not.toContain("generateReport")
  })

  it("a discovery with nothing selected skips everything after it", async () => {
    const h = harness({ discover: async () => ({ ...discover, status: "search_busy", selected_ids: [],
                                                 candidates: [], slot_busy: true, retry_after_s: 30 }) })
    await h.pipeline.run()
    const s = h.state()
    expect(s.discovery?.status).toBe("search_busy")
    expect(s.discovery?.slot_busy).toBe(true)
    expect(s.stages.verify).toBe("done")
    expect([s.stages.match, s.stages.report, s.stages.plan]).toEqual(["skipped", "skipped", "skipped"])
  })

  it("retryCandidate re-checks one row, then rebuilds match, report and plan", async () => {
    let down = true
    const bad = SELECTED[0]
    const h = harness({ verifyOne: async (_s: string, _g: number, id: string) => {
      if (id === bad && down) throw err("verification_temporarily_unavailable", 503, true, 5)
      return { verified: { ...verifyOne.verified, candidate_id: id }, cached: false }
    } })
    await h.pipeline.run()
    expect(h.state().verify[bad].state).toBe("temporary_failure")
    down = false
    h.calls.length = 0
    await h.pipeline.retryCandidate(bad)
    expect(h.calls).toEqual([`verifyOne:${bad}`, "match", "generateReport", "generateActionPlan"])
    expect(h.state().verify[bad].state).toBe("done")
  })
})

describe("generation and session changes (spec §9.4, §6.4)", () => {
  it("409 stale_generation reloads the state with GETs, with no retry", async () => {
    const h = harness({ generateReport: async () => { throw err("stale_generation", 409, false, null,
                                                              { current_generation: 9 }) } })
    await h.pipeline.run()
    expect(h.calls.filter((c) => c === "generateReport")).toHaveLength(1)
    expect(h.calls).toEqual(expect.arrayContaining(["getSession", "getAnalysis", "getReport",
                                                    "getActionPlan", "getAdvisorHistory"]))
    const s = h.state()
    expect(s.generation).toBe(sessionSummary.generation)  // the server's current state
    expect(s.report).toEqual(report)
  })

  it("409 operation_in_progress (another tab) on discover fails the stage honestly, no retry, no reload", async () => {
    const busy = err("operation_in_progress", 409, true, null, { op_running: "discover" })
    const h = harness({ discover: async () => { throw busy } })
    await h.pipeline.run()
    const s = h.state()
    expect(h.calls.filter((c) => c === "discover")).toHaveLength(1)
    expect(h.sleeps).toEqual([])
    expect(h.calls).not.toContain("getSession")            // not treated as a stale generation
    expect(s.stages.discover).toBe("failed")
    expect(s.stageErrors.discover).toBe(busy)
    expect(s.sessionLost).toBe(false)
    expect(s.sessionId).toBe(profile.session_id)
    expect(s.draft).toEqual(DRAFT)
  })

  it("409 operation_in_progress on a deterministic stage is retried once, then reported", async () => {
    const h = harness({ generateReport: async () => {
      throw err("operation_in_progress", 409, true, null, { op_running: "verify" })
    } })
    await h.pipeline.run()
    const s = h.state()
    expect(h.calls.filter((c) => c === "generateReport")).toHaveLength(2)
    expect(h.sleeps).toEqual([5_000])
    expect(h.calls).not.toContain("getSession")
    expect(s.stages.report).toBe("failed")
    expect(s.stageErrors.report?.code).toBe("operation_in_progress")
    expect(s.stages.plan).toBe("idle")
  })

  it("409 session_ended (ended in another tab) reloads with GETs; the 404 shows the session as lost, drafts kept", async () => {
    const h = harness({
      generateReport: async () => { throw err("session_ended", 409) },
      getSession: async () => { throw err("session_not_found", 404) },
    })
    await h.pipeline.run()
    const s = h.state()
    expect(h.calls.filter((c) => c === "generateReport")).toHaveLength(1)   // never retried
    expect(h.sleeps).toEqual([])
    expect(h.calls).toContain("getSession")
    expect(s.sessionLost).toBe(true)
    expect(s.sessionId).toBeNull()
    expect(s.report).toBeNull()
    expect(s.draft).toEqual(DRAFT)
  })

  it("409 stale_generation whose session is gone by the reload ends as session lost, not stuck", async () => {
    const h = harness({
      generateActionPlan: async () => { throw err("stale_generation", 409, false, null, { current_generation: 9 }) },
      getSession: async () => { throw err("session_not_found", 404) },
    })
    await h.pipeline.run()
    expect(h.state().sessionLost).toBe(true)
    expect(h.state().draft).toEqual(DRAFT)
  })

  it("409 session_ended on an advisor message keeps the draft text and shows the session as lost", async () => {
    const h = harness({
      advisorChat: async () => { throw err("session_ended", 409) },
      getSession: async () => { throw err("session_not_found", 404) },
    })
    await h.pipeline.run()
    await h.pipeline.sendChat("Which opportunity first?")
    const s = h.state()
    expect(h.calls.filter((c) => c === "advisorChat")).toHaveLength(1)
    expect(s.sessionLost).toBe(true)
    expect(s.draft).toEqual(DRAFT)
  })

  it("409 session_ended on a candidate retry reloads and shows the session as lost", async () => {
    let ended = false
    const h = harness({
      verifyOne: async (_s: string, _g: number, id: string) => {
        if (ended) throw err("session_ended", 409)
        return { verified: { ...verifyOne.verified, candidate_id: id }, cached: false }
      },
      getSession: async () => { if (ended) throw err("session_not_found", 404); return sessionSummary },
    })
    await h.pipeline.run()
    ended = true
    await h.pipeline.retryCandidate(SELECTED[0])
    expect(h.state().sessionLost).toBe(true)
  })

  it("other 409s (operation_in_progress) do not trigger a reload", async () => {
    const h = harness({ discover: async () => { throw err("operation_in_progress", 409, true) } })
    await h.pipeline.run()
    expect(h.calls).not.toContain("getSession")
    expect(h.state().sessionLost).toBe(false)
  })

  it("404 session_not_found resets to the drafts", async () => {
    const h = harness({ discover: async () => { throw err("session_not_found", 404) } })
    await h.pipeline.run()
    const s = h.state()
    expect(s.sessionLost).toBe(true)
    expect(s.sessionId).toBeNull()
    expect(s.analysis).toBeNull()
    expect(s.draft).toEqual(DRAFT)                         // the user's answers are kept
    // the next run starts a new session, created before the profile request
    h.calls.length = 0
    await h.pipeline.run()
    expect(h.calls.slice(0, 2)).toEqual(["createSession", "submitProfile"])
  })

  it("restore() rebuilds state from GETs only", async () => {
    const h = harness({}, { sessionId: "session-fixture", restoring: true })
    await h.pipeline.restore()
    const s = h.state()
    expect(h.calls.sort()).toEqual(["getActionPlan", "getAdvisorHistory", "getAnalysis", "getReport",
                                    "getSession"])
    expect(s.restoring).toBe(false)
    expect(s.analysis).toEqual(profile.analysis)
    expect(s.discovery?.selected_ids).toEqual(sessionSummary.discovery.selected_ids)
    expect(Object.values(s.verify).every((v) => v.state === "done")).toBe(true)
    expect(s.stages).toEqual({ profile: "done", discover: "done", verify: "done", match: "done",
                               report: "done", plan: "done" })
  })

  it("restore() of a session the server no longer knows marks it lost", async () => {
    const h = harness({ getSession: async () => { throw err("session_not_found", 404) } },
                      { sessionId: "gone", restoring: true })
    await h.pipeline.restore()
    expect(h.state().sessionLost).toBe(true)
    expect(h.state().draft).toEqual(DRAFT)
  })

  it("concurrent restore() calls share one set of GETs", async () => {
    const h = harness({}, { sessionId: "session-fixture", restoring: true })
    await Promise.all([h.pipeline.restore(), h.pipeline.restore()])
    expect(h.calls.filter((c) => c === "getSession")).toHaveLength(1)
  })
})

describe("advisor chat and ending the session", () => {
  it("a sent message is added with its answer", async () => {
    const h = harness({}, { sessionId: "s1", generation: 2 })
    await h.pipeline.sendChat("  Which opportunity first?  ")
    expect(h.api.advisorChat).toHaveBeenCalledWith("s1", 2, "  Which opportunity first?  ")
    expect(h.state().chat.messages).toEqual([{ role: "user", content: "Which opportunity first?" },
                                             { role: "assistant", content: advisorChat.answer,
                                               details: { key_considerations: advisorChat.key_considerations,
                                                          uncertainties: advisorChat.uncertainties,
                                                          next_steps: advisorChat.next_steps,
                                                          disclaimer: advisorChat.disclaimer } }])
  })

  it("a failed message keeps the draft and shows the error; no automatic retry", async () => {
    const h = harness({ advisorChat: async () => { throw err("advisor_unavailable", 503, true, 30) } },
                      { sessionId: "s1" })
    h.store.dispatch({ type: "chat/draft", value: "my question" })
    await h.pipeline.sendChat("my question")
    const s = h.state()
    expect(s.chat.draft).toBe("my question")
    expect(s.chat.error?.code).toBe("advisor_unavailable")
    expect(s.chat.sending).toBe(false)
    expect(h.calls.filter((c) => c === "advisorChat")).toHaveLength(1)
  })

  it("timeout errors never trigger automatic duplicate profile or chat POSTs", async () => {
    const hProfile = harness({ submitProfile: async () => { throw err("timeout", 0, true) } })
    await hProfile.pipeline.run()
    expect(hProfile.calls.filter((c) => c === "submitProfile")).toHaveLength(1)
    expect(hProfile.state().stages.profile).toBe("failed")
    expect(hProfile.state().stageErrors.profile?.code).toBe("timeout")

    const hChat = harness({ advisorChat: async () => { throw err("timeout", 0, true) } }, { sessionId: "s1" })
    hChat.store.dispatch({ type: "chat/draft", value: "long advisor question" })
    await hChat.pipeline.sendChat("long advisor question")
    expect(hChat.calls.filter((c) => c === "advisorChat")).toHaveLength(1)
    expect(hChat.state().chat.draft).toBe("long advisor question")
    expect(hChat.state().chat.error?.code).toBe("timeout")
    expect(hChat.state().chat.sending).toBe(false)
  })

  it("endSession deletes on the server and forgets everything; 404 counts as done", async () => {
    const h = harness({}, { sessionId: "s1" })
    await h.pipeline.run()
    await h.pipeline.endSession()
    expect(h.api.deleteSession).toHaveBeenCalledWith(profile.session_id)
    expect(h.state()).toEqual(initialState())
    const h2 = harness({ deleteSession: async () => { throw err("session_not_found", 404) } },
                       { sessionId: "gone" })
    await h2.pipeline.endSession()
    expect(h2.state()).toEqual(initialState())
  })
})
