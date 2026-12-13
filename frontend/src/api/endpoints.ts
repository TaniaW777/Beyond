// One function per Beyond endpoint (spec rev 118 §8.2, §9.1). Timeouts exceed
// backend Groq socket timeouts cleanly: profile 195 s (GroqProvider 180 s +
// 15 s margin), discover 1,020 s (4 searches x 240 s + margin), verify 120 s,
// chat 195 s (GroqProvider 180 s + 15 s margin), everything else 15 s.

import { request } from "./client"
import type {
  AdvisorHistory,
  AdvisorResponse,
  DiscoverResponse,
  MatchResponse,
  OpportunityReport,
  ProfileAnalysis,
  ProfileInput,
  ProfileResponse,
  SessionCreated,
  SessionSummary,
  StrategicActionPlan,
  VerifyOneResponse,
} from "./types"

export const TIMEOUTS_MS = {
  profile: 195_000,
  discover: 1_020_000,
  verify: 120_000,
  chat: 195_000,
  default: 15_000,
} as const

const enc = encodeURIComponent

export function createSession(): Promise<SessionCreated> {
  return request("POST", "/api/session")
}

export function getSession(sessionId: string): Promise<SessionSummary> {
  return request("GET", `/api/session/${enc(sessionId)}`)
}

export function deleteSession(sessionId: string): Promise<{ deleted: boolean }> {
  return request("DELETE", `/api/session/${enc(sessionId)}`)
}

/** Without a session ID the backend creates one (counted as a session creation). */
export function submitProfile(profile: ProfileInput, sessionId?: string | null): Promise<ProfileResponse> {
  return request("POST", "/api/profile", {
    json: { session_id: sessionId ?? null, profile },
    timeoutMs: TIMEOUTS_MS.profile,
  })
}

export function getAnalysis(sessionId: string): Promise<ProfileAnalysis> {
  return request("GET", `/api/session/${enc(sessionId)}/analysis`)
}

export function discover(sessionId: string, generation: number): Promise<DiscoverResponse> {
  return request("POST", "/api/discover", {
    json: { session_id: sessionId, generation },
    timeoutMs: TIMEOUTS_MS.discover,
  })
}

/** One candidate per request (spec §7.4). */
export function verifyOne(sessionId: string, generation: number, candidateId: string): Promise<VerifyOneResponse> {
  return request("POST", "/api/verify", {
    json: { session_id: sessionId, generation, candidate_ids: [candidateId] },
    timeoutMs: TIMEOUTS_MS.verify,
  })
}

export function match(sessionId: string, generation: number): Promise<MatchResponse> {
  return request("POST", "/api/match", { json: { session_id: sessionId, generation } })
}

export function generateReport(sessionId: string, generation: number): Promise<OpportunityReport> {
  return request("POST", "/api/report", { json: { session_id: sessionId, generation } })
}

export function getReport(sessionId: string): Promise<OpportunityReport> {
  return request("GET", `/api/session/${enc(sessionId)}/report`)
}

export function generateActionPlan(sessionId: string, generation: number): Promise<StrategicActionPlan> {
  return request("POST", "/api/action-plan", { json: { session_id: sessionId, generation } })
}

export function getActionPlan(sessionId: string): Promise<StrategicActionPlan> {
  return request("GET", `/api/session/${enc(sessionId)}/action-plan`)
}

export function advisorChat(sessionId: string, generation: number, message: string): Promise<AdvisorResponse> {
  return request("POST", "/api/advisor/chat", {
    json: { session_id: sessionId, generation, message },
    timeoutMs: TIMEOUTS_MS.chat,
  })
}

/** R1: put the last successful result set back after a rerun failed. */
export function restoreResults(sessionId: string): Promise<SessionSummary> {
  return request("POST", `/api/session/${enc(sessionId)}/restore-results`)
}

export function getAdvisorHistory(sessionId: string): Promise<AdvisorHistory> {
  return request("GET", `/api/session/${enc(sessionId)}/advisor/history`)
}
