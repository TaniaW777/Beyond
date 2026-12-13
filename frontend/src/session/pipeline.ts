// The analysis pipeline (spec rev 118 §7.4, §7.5, §9.4; UAT remediation R1, R2):
//   [create session] -> profile -> discover -> verify (one selected candidate at
//   a time) -> match -> report -> plan
//
// Retries (§9.4): at most one automatic retry, only for retryable errors,
// after Retry-After (or 5 s), and only for verify, match, report and plan.
// Profile and discover are never retried automatically: they create a new
// generation and spend shared quota.
//
// R1 (user decision 2026-11-08): a run is successful only when a plan is built
// on a report with at least one checked opportunity. When a rerun fails, is
// rate-limited, finds nothing or is interrupted, the earlier successful
// results are restored on the server (POST /restore-results) and reloaded.
//
// R2: the session is created before the long profile request, so its ID is
// stored first; a run marker in sessionStorage lets a reload find the run,
// wait while the server still works on it, then continue or report it.

import { ApiError, isApiError } from "../api/client"
import * as endpoints from "../api/endpoints"
import type { SessionSummary } from "../api/types"
import { toProfileInput } from "../forms/profile"
import {
  type Action,
  type SessionState,
  type Stage,
  STAGES,
  firstUnfinishedStage,
  hasCompleteResults,
  resultsView,
} from "./state"

export type Api = Pick<typeof endpoints,
  | "createSession" | "submitProfile" | "discover" | "verifyOne" | "match" | "generateReport"
  | "generateActionPlan" | "getSession" | "getAnalysis" | "getReport" | "getActionPlan"
  | "getAdvisorHistory" | "advisorChat" | "deleteSession" | "restoreResults">

export interface PipelineDeps {
  api: Api
  getState: () => SessionState
  dispatch: (action: Action) => void
  sleep?: (ms: number) => Promise<void>
  /** R2: how often to ask whether an interrupted operation is still running. */
  pollMs?: number
  /** R2: give up waiting after this long (the longest request is ~17 min). */
  maxPollMs?: number
}

export const DEFAULT_RETRY_DELAY_S = 5
const AUTO_RETRY: ReadonlySet<Stage> = new Set(["verify", "match", "report", "plan"])
const OP_STAGE: Record<string, Stage> = {
  profile: "profile", discover: "discover", verify: "verify", match: "match", report: "report",
  action_plan: "plan",
}

const realSleep = (ms: number) => new Promise<void>((resolve) => setTimeout(resolve, ms))

function retryDelayMs(error: ApiError): number {
  return Math.max(error.retryAfterS ?? DEFAULT_RETRY_DELAY_S, 1) * 1000
}

const unexpected = () => new ApiError({
  status: 0, code: "internal_error", message: "Something went wrong. Please try again.", retryable: true })

/** Thrown inside a run to stop it after the state was already handled. */
class Stop extends Error {}

export function createPipeline({
  api, getState, dispatch, sleep = realSleep, pollMs = 2_000, maxPollMs = 20 * 60_000,
}: PipelineDeps) {
  let running: Promise<void> | null = null
  let restoring: Promise<void> | null = null

  async function once<T>(stage: Stage, call: () => Promise<T>): Promise<T> {
    try {
      return await call()
    } catch (e) {
      if (!isApiError(e)) throw e
      if (AUTO_RETRY.has(stage) && e.retryable) {
        await sleep(retryDelayMs(e))
        return call()
      }
      throw e
    }
  }

  /** Common handling for a failed stage; always throws Stop. */
  async function failed(stage: Stage, e: unknown): Promise<never> {
    const error = isApiError(e) ? e : unexpected()
    if (error.code === "session_not_found") {
      dispatch({ type: "session/lost" })
      throw new Stop()
    }
    dispatch({ type: "stage/fail", stage, error })
    await reloadAfterConflict(error)
    throw new Stop()
  }

  /** §8.1/§9.4: after 409 stale_generation (another tab or a restore moved the
   * session on) or 409 session_ended (the session was ended while this request
   * ran), reload the state with GETs, no retry. A 404 on that reload means the
   * session is gone: show the session-lost state and keep the drafts (§6.4). */
  async function reloadAfterConflict(error: ApiError): Promise<void> {
    const sid = getState().sessionId
    if (!sid || (error.code !== "stale_generation" && error.code !== "session_ended")) return
    try {
      await loadFromServer(sid)
    } catch (e) {
      if (isApiError(e) && e.code === "session_not_found") dispatch({ type: "session/lost" })
      // anything else: the original error stays on screen
    }
  }

  function current() {
    const s = getState()
    return { sid: s.sessionId, gen: s.generation }
  }

  const steps: Record<Stage, () => Promise<void>> = {
    async profile() {
      const s = getState()
      dispatch({ type: "stage/start", stage: "profile" })
      try {
        const r = await api.submitProfile(toProfileInput(s.draft), s.sessionId)
        dispatch({ type: "profile/succeeded", sessionId: r.session_id, generation: r.generation,
                   analysis: r.analysis, submitted: s.draft })
      } catch (e) {
        await failed("profile", e)
      }
    },
    async discover() {
      const { sid, gen } = current()
      dispatch({ type: "stage/start", stage: "discover" })
      try {
        const r = await api.discover(sid!, gen)
        dispatch({ type: "discover/succeeded", response: r })
      } catch (e) {
        await failed("discover", e)
      }
    },
    async verify() {
      dispatch({ type: "stage/start", stage: "verify" })
      const ids = getState().discovery?.selected_ids ?? []
      for (const id of ids) {
        const item = getState().verify[id]
        if (item?.state === "done") continue
        const { sid, gen } = current()
        dispatch({ type: "verify/item", candidateId: id, item: { state: "running" } })
        try {
          const r = await once("verify", () => api.verifyOne(sid!, gen, id))
          dispatch({ type: "verify/item", candidateId: id, item: { state: "done", result: r.verified } })
        } catch (e) {
          // a temporary failure, or one that stays after its single retry, is
          // shown on its row with a Retry button; the loop carries on (§7.4)
          if (isApiError(e) && ["verification_temporarily_unavailable", "retry_limit_reached",
                                "busy", "rate_limited", "timeout", "network"].includes(e.code)) {
            dispatch({ type: "verify/item", candidateId: id, item: { state: "temporary_failure", error: e } })
            continue
          }
          dispatch({ type: "verify/item", candidateId: id, item: { state: "pending" } })
          await failed("verify", e)
        }
      }
      dispatch({ type: "stage/done", stage: "verify" })
    },
    async match() {
      await deterministic("match", async (sid, gen) => { await api.match(sid, gen) })
    },
    async report() {
      await deterministic("report", async (sid, gen) => {
        dispatch({ type: "report/set", report: await api.generateReport(sid, gen) })
      })
    },
    async plan() {
      await deterministic("plan", async (sid, gen) => {
        dispatch({ type: "plan/set", plan: await api.generateActionPlan(sid, gen) })
      })
    },
  }

  /** match, report and plan run only when at least one candidate is verified (§7.5). */
  async function deterministic(stage: Stage, call: (sid: string, gen: number) => Promise<void>) {
    const anyVerified = Object.values(getState().verify).some((v) => v.state === "done")
    if (!anyVerified) {
      dispatch({ type: "stage/skip", stage })
      return
    }
    const { sid, gen } = current()
    dispatch({ type: "stage/start", stage })
    try {
      await once(stage, () => call(sid!, gen))
      dispatch({ type: "stage/done", stage })
    } catch (e) {
      await failed(stage, e)
    }
  }

  /** The run's outcome (R1). Success replaces the shown results; anything
   * else on a rerun brings the earlier successful results back. */
  async function finish(): Promise<void> {
    const s = getState()
    if (s.sessionLost || !s.run) {
      if (s.run) dispatch({ type: "run/finished", outcome: "failed" })
      return
    }
    const succeeded = s.stages.plan === "done" && (s.report?.entries.length ?? 0) > 0
    if (succeeded) {
      dispatch({ type: "run/finished", outcome: "succeeded" })
      return
    }
    const failedStage = STAGES.find((st) => s.stages[st] === "failed")
    const error = failedStage ? s.stageErrors[failedStage] : undefined
    const restored = s.run.rerun ? await restorePrevious() : false
    dispatch({ type: "run/finished", outcome: error ? "failed" : "incomplete", error, restoredPrevious: restored })
  }

  /** R1: put the earlier successful results back on the server, then reload them. */
  async function restorePrevious(): Promise<boolean> {
    const sid = getState().sessionId
    if (!sid) return false
    try {
      await api.restoreResults(sid)
    } catch (e) {
      if (isApiError(e) && e.code === "session_not_found") dispatch({ type: "session/lost" })
      return false
    }
    await loadFromServer(sid)
    return true
  }

  async function runFrom(from: Stage): Promise<void> {
    try {
      for (const stage of STAGES.slice(STAGES.indexOf(from))) await steps[stage]()
    } catch (e) {
      if (!(e instanceof Stop)) throw e
    }
    await finish()
  }

  /** Make sure a session exists before the long profile request (R2). */
  async function ensureSession(): Promise<boolean> {
    const s = getState()
    if (s.sessionId && !s.sessionLost) return true
    dispatch({ type: "stage/start", stage: "profile" })
    try {
      const created = await api.createSession()
      dispatch({ type: "session/created", sessionId: created.session_id, generation: created.generation })
      return true
    } catch (e) {
      dispatch({ type: "stage/fail", stage: "profile", error: isApiError(e) ? e : unexpected() })
      dispatch({ type: "run/finished", outcome: "failed", error: isApiError(e) ? e : unexpected() })
      return false
    }
  }

  /** Run the pipeline from `from` (the default is a fresh start). A second
   * call while a run is in progress joins it (no duplicate submissions). */
  function run(from: Stage = "profile"): Promise<void> {
    if (running) return running
    // the first stage starts now, synchronously: screens never see the previous
    // run's error for the stage that is being retried
    dispatch({ type: "stage/start", stage: from })
    running = (async () => {
      if (from === "profile") {
        const before = getState()
        const complete = hasCompleteResults(before)
        if (!(await ensureSession())) return
        dispatch({ type: "run/started",
                   marker: { startedGeneration: getState().generation,
                             rerun: complete || before.hasPreviousResults },
                   previous: complete ? resultsView(before) : null })
      } else if (from === "discover") {
        // a new search replaces the opportunities: same R1 rules as a rerun
        const before = getState()
        const complete = hasCompleteResults(before)
        dispatch({ type: "run/started",
                   marker: { startedGeneration: before.generation,
                             rerun: complete || before.hasPreviousResults },
                   previous: complete ? resultsView(before) : null })
      } else if (!getState().run) {
        const s = getState()
        dispatch({ type: "run/started", marker: { startedGeneration: s.generation,
                                                  rerun: s.hasPreviousResults }, previous: null })
      }
      await runFrom(from)
    })().finally(() => {
      running = null
    })
    return running
  }

  /** Restart from the first stage that failed or never ran. */
  function resume(): Promise<void> {
    const from = firstUnfinishedStage(getState())
    return from ? run(from) : Promise.resolve()
  }

  /** Retry one candidate's verification (its row's Retry button), then
   * rebuild match, report and plan, which are cheap and deterministic (§7.5). */
  async function retryCandidate(candidateId: string): Promise<void> {
    if (running) return running
    const { sid, gen } = current()
    dispatch({ type: "verify/item", candidateId, item: { state: "running" } })
    try {
      const r = await api.verifyOne(sid!, gen, candidateId)
      dispatch({ type: "verify/item", candidateId, item: { state: "done", result: r.verified } })
    } catch (e) {
      if (isApiError(e) && e.code === "session_not_found") {
        dispatch({ type: "session/lost" })
        return
      }
      dispatch({ type: "verify/item", candidateId, item: { state: "temporary_failure",
        error: isApiError(e) ? e : undefined } })
      if (isApiError(e)) await reloadAfterConflict(e)
      return
    }
    return run("match")
  }

  async function loadFromServer(sid: string, known?: SessionSummary): Promise<SessionSummary> {
    const summary = known ?? await api.getSession(sid)
    const [analysis, report, plan, history] = await Promise.all([
      summary.has_analysis ? api.getAnalysis(sid) : Promise.resolve(null),
      summary.has_report ? api.getReport(sid) : Promise.resolve(null),
      summary.has_action_plan ? api.getActionPlan(sid) : Promise.resolve(null),
      api.getAdvisorHistory(sid),
    ])
    dispatch({ type: "session/restored", summary, analysis, report, plan, messages: history.messages })
    return summary
  }

  /** Reload everything the backend holds for this session, with GETs only
   * (§6.4, §9.4), then continue an interrupted run (R2). Concurrent calls
   * share one run. */
  function restore(): Promise<void> {
    if (!restoring) restoring = doRestore().finally(() => { restoring = null })
    return restoring
  }

  async function doRestore(): Promise<void> {
    const sid = getState().sessionId
    if (!sid) {
      dispatch({ type: "session/restore_done" })
      return
    }
    try {
      let summary = await api.getSession(sid)
      const marker = getState().run
      let fresh = true
      // R2: the request from before the reload may still be running on the server
      if (marker && summary.op_running) {
        fresh = false
        const stage = OP_STAGE[summary.op_running]
        if (stage) dispatch({ type: "stage/start", stage })
        const deadline = Date.now() + maxPollMs
        while (summary.op_running && Date.now() < deadline) {
          await sleep(pollMs)
          summary = await api.getSession(sid)
        }
      }
      summary = await loadFromServer(sid, fresh ? summary : undefined)
      if (marker) await continueAfterReload(marker.startedGeneration, summary)
    } catch (e) {
      if (isApiError(e) && e.code === "session_not_found") dispatch({ type: "session/lost" })
      else dispatch({ type: "session/restore_done" })
    }
  }

  /** R2: decide what an interrupted run did, and carry on from there. */
  async function continueAfterReload(startedGeneration: number, summary: SessionSummary) {
    const profileCommitted = summary.generation > startedGeneration && summary.has_analysis
    if (!profileCommitted) {
      // the profile request never completed: nothing of the new run exists
      const restored = getState().run?.rerun && summary.previous_results ? await restorePrevious() : false
      dispatch({ type: "run/finished", outcome: "interrupted", restoredPrevious: restored })
      return
    }
    const from = firstUnfinishedStage(getState())
    if (from === null || from === "profile") {
      await finish()
      return
    }
    await run(from)
  }

  /** One advisor message. No automatic retry; a failure keeps the draft (§9.4). */
  async function sendChat(message: string): Promise<void> {
    const { sid, gen } = current()
    if (!sid || getState().chat.sending) return
    dispatch({ type: "chat/sending" })
    try {
      const r = await api.advisorChat(sid, gen, message)
      dispatch({ type: "chat/succeeded", user: message.trim(), assistant: r.answer,
                 details: { key_considerations: r.key_considerations, uncertainties: r.uncertainties,
                            next_steps: r.next_steps, disclaimer: r.disclaimer } })
    } catch (e) {
      if (isApiError(e) && e.code === "session_not_found") {
        dispatch({ type: "session/lost" })
        return
      }
      dispatch({ type: "chat/failed", error: isApiError(e) ? e : unexpected() })
      if (isApiError(e)) await reloadAfterConflict(e)
    }
  }

  /** End session (every screen): DELETE, then forget everything. A 404 means
   * the session is already gone, which is the outcome we want. */
  async function endSession(): Promise<void> {
    const sid = getState().sessionId
    if (sid) {
      try {
        await api.deleteSession(sid)
      } catch {
        // 404: already gone. Any other failure: still forget it locally; the
        // server drops it after an hour without activity.
      }
    }
    dispatch({ type: "session/ended" })
  }

  return { run, resume, retryCandidate, restore, sendChat, endSession,
           get running() { return running !== null } }
}

export type Pipeline = ReturnType<typeof createPipeline>
