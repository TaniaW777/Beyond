// A fake Beyond API built from the backend contract fixtures
// (backend/tests/test_contract_fixtures.py). Each method can be overridden.
import { vi } from "vitest"

import type { Api } from "../session/pipeline"
import actionPlan from "./fixtures/api/action_plan.json"
import advisorChat from "./fixtures/api/advisor_chat.json"
import discover from "./fixtures/api/discover.json"
import profile from "./fixtures/api/profile.json"
import report from "./fixtures/api/report.json"
import sessionCreated from "./fixtures/api/session_created.json"
import sessionSummary from "./fixtures/api/session_summary.json"
import verifyOne from "./fixtures/api/verify_one.json"

export const fixtures = { actionPlan, advisorChat, discover, profile, report, sessionCreated, sessionSummary, verifyOne }

type Impl = (...args: never[]) => unknown

export function fakeApi(over: Partial<Record<keyof Api, Impl>> = {}) {
  const calls: string[] = []
  const base: Record<keyof Api, Impl> = {
    createSession: async () => sessionCreated,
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
    restoreResults: async () => sessionSummary,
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

/** Put a session in sessionStorage so the provider restores it on load. */
export function storeSession(extra: Record<string, unknown> = {}) {
  window.sessionStorage.setItem("beyond.v1", JSON.stringify({
    session_id: "session-fixture", generation: sessionSummary.generation,
    draft: { immediate_priority: "A fully funded Master's in ML/AI", personal_story_background: "",
             primary_field: "ML/AI", career_goals_text: "" },
    submitted: { immediate_priority: "A fully funded Master's in ML/AI", personal_story_background: "",
                 primary_field: "ML/AI", career_goals_text: "" },
    run: null, ...extra }))
}
