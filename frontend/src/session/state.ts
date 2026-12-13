// Session state (spec rev 118 §9.2): one reducer, pure and unit-tested. Server
// results live only in memory; sessionStorage keeps the session ID, the
// generation and the text drafts (§6.4), never results.

import type { ApiError } from "../api/client"
import type {
  ChatMessage,
  DiscoverResponse,
  DiscoveryStatus,
  OpportunityReport,
  ProfileAnalysis,
  QueryRun,
  SessionDiscoverySummary,
  SessionSummary,
  StrategicActionPlan,
  VerifiedOpportunity,
} from "../api/types"
import { EMPTY_DRAFT, type ProfileDraft } from "../forms/profile"

export const STAGES = ["profile", "discover", "verify", "match", "report", "plan"] as const
export type Stage = (typeof STAGES)[number]
export type StageStatus = "idle" | "running" | "done" | "failed" | "skipped"

/** One planned or attempted discovery query and the objective it serves. */
export interface DiscoveryQuery {
  query_index: number
  theme: string
  query: string
  objective_id: string | null
}

/** Per-objective provenance: which queries and candidates belong to it (DQ6). */
export interface DiscoveryObjectiveProvenance {
  id: string
  type: string
  horizon: string
  query_indices: number[]
  attempted_query_indices: number[]
  found_candidate_ids: string[]
  selected_candidate_ids: string[]
  excluded_wrong_type_candidate_ids: string[]
}

/** What the screens need from a discovery run, plus the persisted DQ6
 * provenance record. After a page reload the summary is the only source, so
 * fields the backend did not persist stay `null` rather than being invented. */
export interface DiscoveryState {
  status: DiscoveryStatus
  selected_ids: string[]
  unchecked_without_url: number
  /** DQ6: null means unknown, e.g. a session that predates the record. */
  fallback_used: boolean | null
  slot_busy: boolean | null
  retry_after_s: number | null
  shared_budget_exhausted: boolean | null
  degraded_reason: string | null
  /** DQ6: the backend persisted a versioned provenance record. */
  provenance_available: boolean
  complete: boolean | null
  provider: { name: string; available: boolean } | null
  fallback_provider: string | null
  discovery_timestamp: string | null
  queries: DiscoveryQuery[] | null
  query_runs: QueryRun[] | null
  tokens_spent: number | null
  candidate_count: number | null
  selection_statistics: {
    selected_ids: string[]
    selected_count: number
    unchecked_without_url: number
    excluded_wrong_type: number
    excluded_wrong_type_ids: string[]
  } | null
  objectives: DiscoveryObjectiveProvenance[] | null
  unsearched_objective_ids: string[] | null
  unresolved_objective_ids: string[] | null
  failed_query_indices: number[] | null
  failed_query_categories: string[] | null
  unattempted_query_indices: number[] | null
  limitations: string[] | null
  /** candidate_id -> name, for rows such as "Couldn't check this one right now". */
  names: Record<string, string>
}

export type VerifyItemState = "pending" | "running" | "done" | "temporary_failure"
export interface VerifyItem {
  state: VerifyItemState
  result?: VerifiedOpportunity
  error?: ApiError
}

/** An advisor answer's supporting points (kept for answers received in this tab). */
export interface AnswerDetails {
  key_considerations: string[]
  uncertainties: string[]
  next_steps: string[]
  disclaimer: string | null
}
export type ChatEntry = ChatMessage & { details?: AnswerDetails }

export interface ChatState {
  messages: ChatEntry[]
  draft: string
  sending: boolean
  error?: ApiError
}

/** R2: a run in progress, kept in sessionStorage so a reload can find it. */
export interface RunMarker {
  /** The generation before the run started (a successful profile moves it). */
  startedGeneration: number
  /** True when earlier successful results exist (R1: keep them on failure). */
  rerun: boolean
}

/** What the result screens show. */
export interface ResultsView {
  analysis: ProfileAnalysis | null
  discovery: DiscoveryState | null
  verify: Record<string, VerifyItem>
  report: OpportunityReport | null
  plan: StrategicActionPlan | null
  messages: ChatEntry[]
}

export type RunOutcome = "succeeded" | "failed" | "incomplete" | "interrupted"
export interface LastRun {
  outcome: RunOutcome
  error?: ApiError
  /** R1: the earlier successful results were put back. */
  restoredPrevious?: boolean
}

export interface SessionState {
  sessionId: string | null
  generation: number
  draft: ProfileDraft
  /** What the current analysis was built from (null before a successful submission). */
  submitted: ProfileDraft | null
  stages: Record<Stage, StageStatus>
  stageErrors: Partial<Record<Stage, ApiError>>
  analysis: ProfileAnalysis | null
  discovery: DiscoveryState | null
  verify: Record<string, VerifyItem>
  report: OpportunityReport | null
  plan: StrategicActionPlan | null
  chat: ChatState
  /** candidate_ids, this tab only. */
  shortlist: string[]
  /** The backend no longer knows this session (expired, ended or restarted). */
  sessionLost: boolean
  /** True while the stored session is being restored after a page load. */
  restoring: boolean
  /** R2: the run in progress (persisted). */
  run: RunMarker | null
  /** R1: the earlier results shown while a rerun is running. */
  previous: ResultsView | null
  /** R1: the server holds a complete earlier result set. */
  hasPreviousResults: boolean
  lastRun: LastRun | null
}

const IDLE_STAGES: Record<Stage, StageStatus> = {
  profile: "idle", discover: "idle", verify: "idle", match: "idle", report: "idle", plan: "idle",
}
const EMPTY_CHAT: ChatState = { messages: [], draft: "", sending: false }

export function initialState(stored?: Partial<Pick<SessionState, "sessionId" | "generation" | "draft" | "submitted" | "run">>): SessionState {
  return {
    sessionId: stored?.sessionId ?? null,
    generation: stored?.generation ?? 0,
    draft: { ...EMPTY_DRAFT, ...(stored?.draft ?? {}) },
    submitted: stored?.submitted ?? null,
    stages: { ...IDLE_STAGES },
    stageErrors: {},
    analysis: null,
    discovery: null,
    verify: {},
    report: null,
    plan: null,
    chat: { ...EMPTY_CHAT },
    shortlist: [],
    sessionLost: false,
    restoring: Boolean(stored?.sessionId),
    run: stored?.run ?? null,
    previous: null,
    hasPreviousResults: false,
    lastRun: null,
  }
}

/** The results the screens show: during a rerun (or until a failed rerun's
 * earlier results are restored) the previous successful results (R1). */
export function resultsView(state: SessionState): ResultsView {
  if (state.previous) return state.previous
  return {
    analysis: state.analysis, discovery: state.discovery, verify: state.verify,
    report: state.report, plan: state.plan, messages: state.chat.messages,
  }
}

/** A complete, successful result set exists to show. */
export function hasCompleteResults(state: SessionState): boolean {
  const v = resultsView(state)
  return Boolean(v.plan && v.report && v.report.entries.length > 0)
}

/** Live discovery response -> state. DQ6 fields carried by the response are
 * kept verbatim; summary-only fields stay null because the response omits them. */
export function discoveryFromResponse(r: DiscoverResponse): DiscoveryState {
  const names: Record<string, string> = {}
  for (const c of r.candidates) if (c.candidate_id) names[c.candidate_id] = c.name
  const query_runs = r.query_runs ?? []
  return {
    status: r.status,
    selected_ids: [...r.selected_ids],
    unchecked_without_url: r.unchecked_without_url,
    fallback_used: r.fallback_used,
    slot_busy: r.slot_busy,
    retry_after_s: r.retry_after_s,
    shared_budget_exhausted: r.shared_budget_exhausted,
    degraded_reason: r.degraded_reason,
    provenance_available: true,
    complete: null,
    provider: null,
    fallback_provider: r.fallback_provider || null,
    discovery_timestamp: null,
    queries: r.queries.map((q, i) => ({
      query_index: i,
      theme: q.theme,
      query: q.query,
      objective_id: query_runs.find((run) => run.query_index === i)?.objective_id ?? null,
    })),
    query_runs: r.query_runs,
    tokens_spent: r.tokens_spent,
    candidate_count: r.candidates.length,
    selection_statistics: null,
    objectives: null,
    unsearched_objective_ids: null,
    unresolved_objective_ids: null,
    failed_query_indices: null,
    failed_query_categories: null,
    unattempted_query_indices: null,
    limitations: null,
    names,
  }
}

/** Restored session summary -> state (DQ6 C.6). Every provenance field is
 * copied as persisted; a legacy summary yields null/unknown, never `false`. */
export function discoveryFromSummary(d: SessionDiscoverySummary): DiscoveryState {
  return {
    status: d.status,
    selected_ids: [...d.selected_ids],
    unchecked_without_url: d.unchecked_without_url,
    fallback_used: d.fallback_used ?? null,
    slot_busy: d.slot_busy ?? null,
    retry_after_s: null,
    shared_budget_exhausted: d.shared_budget_exhausted ?? null,
    degraded_reason: d.degraded_reason ?? null,
    provenance_available: d.provenance_available === true,
    complete: d.complete ?? null,
    provider: d.provider ?? null,
    fallback_provider: d.fallback_provider ?? null,
    discovery_timestamp: d.discovery_timestamp ?? null,
    queries: d.queries ?? null,
    query_runs: d.query_runs ?? null,
    tokens_spent: d.tokens_spent ?? null,
    candidate_count: d.candidate_count ?? null,
    selection_statistics: d.selection_statistics ?? null,
    objectives: d.objectives ?? null,
    unsearched_objective_ids: d.unsearched_objective_ids ?? null,
    unresolved_objective_ids: d.unresolved_objective_ids ?? null,
    failed_query_indices: d.failed_query_indices ?? null,
    failed_query_categories: d.failed_query_categories ?? null,
    unattempted_query_indices: d.unattempted_query_indices ?? null,
    limitations: d.limitations ?? null,
    names: {},
  }
}

export type Action =
  | { type: "draft/set"; field: keyof ProfileDraft; value: string }
  | { type: "draft/replace"; draft: ProfileDraft }
  | { type: "draft/reset_to_submitted" }
  | { type: "stage/start"; stage: Stage }
  | { type: "stage/fail"; stage: Stage; error: ApiError }
  | { type: "stage/skip"; stage: Stage }
  | { type: "stage/done"; stage: Stage }
  | { type: "profile/succeeded"; sessionId: string; generation: number; analysis: ProfileAnalysis; submitted: ProfileDraft }
  | { type: "discover/succeeded"; response: DiscoverResponse }
  | { type: "verify/item"; candidateId: string; item: VerifyItem }
  | { type: "report/set"; report: OpportunityReport }
  | { type: "plan/set"; plan: StrategicActionPlan }
  | { type: "chat/draft"; value: string }
  | { type: "chat/sending" }
  | { type: "chat/succeeded"; user: string; assistant: string; details?: AnswerDetails }
  | { type: "chat/failed"; error: ApiError }
  | { type: "shortlist/toggle"; candidateId: string }
  | { type: "session/restored"; summary: SessionSummary; analysis: ProfileAnalysis | null; report: OpportunityReport | null; plan: StrategicActionPlan | null; messages: ChatMessage[] }
  | { type: "session/restore_done" }
  | { type: "session/lost" }
  | { type: "session/ended" }
  | { type: "session/created"; sessionId: string; generation: number }
  | { type: "run/started"; marker: RunMarker; previous: ResultsView | null }
  | { type: "run/finished"; outcome: RunOutcome; error?: ApiError; restoredPrevious?: boolean }

const after = (stage: Stage): Stage[] => STAGES.slice(STAGES.indexOf(stage) + 1)

/** Results built on an earlier generation are dropped (spec §6.2, §7.1). */
function clearFrom(state: SessionState, stage: Stage): SessionState {
  const stages = { ...state.stages }
  const stageErrors = { ...state.stageErrors }
  for (const s of after(stage)) {
    stages[s] = "idle"
    delete stageErrors[s]
  }
  const next = { ...state, stages, stageErrors }
  if (stage === "profile") next.discovery = null
  if (stage === "profile" || stage === "discover") {
    next.verify = {}
    next.report = null
    next.plan = null
    next.chat = { ...EMPTY_CHAT, draft: state.chat.draft }
    next.shortlist = []
  }
  return next
}

export function reducer(state: SessionState, action: Action): SessionState {
  switch (action.type) {
    case "draft/set":
      return { ...state, draft: { ...state.draft, [action.field]: action.value } }
    case "draft/replace":
      return { ...state, draft: { ...action.draft } }
    case "draft/reset_to_submitted":
      return state.submitted ? { ...state, draft: { ...state.submitted } } : state
    case "stage/start": {
      const stageErrors = { ...state.stageErrors }
      delete stageErrors[action.stage]
      return { ...state, stages: { ...state.stages, [action.stage]: "running" }, stageErrors }
    }
    case "stage/fail":
      return {
        ...state,
        stages: { ...state.stages, [action.stage]: "failed" },
        stageErrors: { ...state.stageErrors, [action.stage]: action.error },
      }
    case "stage/skip":
      return { ...state, stages: { ...state.stages, [action.stage]: "skipped" } }
    case "stage/done":
      return { ...state, stages: { ...state.stages, [action.stage]: "done" } }
    case "profile/succeeded": {
      const cleared = clearFrom(state, "profile")
      return {
        ...cleared,
        sessionId: action.sessionId,
        generation: action.generation,
        analysis: action.analysis,
        submitted: { ...action.submitted },
        sessionLost: false,
        stages: { ...cleared.stages, profile: "done" },
      }
    }
    case "discover/succeeded": {
      const cleared = clearFrom(state, "discover")
      const verify: Record<string, VerifyItem> = {}
      for (const id of action.response.selected_ids) verify[id] = { state: "pending" }
      return {
        ...cleared,
        generation: action.response.generation,
        discovery: discoveryFromResponse(action.response),
        verify,
        stages: { ...cleared.stages, discover: "done" },
      }
    }
    case "verify/item":
      return { ...state, verify: { ...state.verify, [action.candidateId]: action.item } }
    case "report/set":
      return { ...state, report: action.report }
    case "plan/set":
      return { ...state, plan: action.plan }
    case "chat/draft":
      return { ...state, chat: { ...state.chat, draft: action.value } }
    case "chat/sending":
      return { ...state, chat: { ...state.chat, sending: true, error: undefined } }
    case "chat/succeeded":
      return {
        ...state,
        chat: {
          messages: [...state.chat.messages,
            { role: "user", content: action.user },
            { role: "assistant", content: action.assistant, details: action.details }],
          draft: "",
          sending: false,
        },
      }
    case "chat/failed": // the draft is kept (spec §9.4)
      return { ...state, chat: { ...state.chat, sending: false, error: action.error } }
    case "shortlist/toggle": {
      const has = state.shortlist.includes(action.candidateId)
      return {
        ...state,
        shortlist: has ? state.shortlist.filter((id) => id !== action.candidateId)
                       : [...state.shortlist, action.candidateId],
      }
    }
    case "session/restored": {
      const { summary } = action
      const verify: Record<string, VerifyItem> = {}
      for (const id of summary.discovery?.selected_ids ?? []) {
        verify[id] = summary.verified_ids.includes(id) ? { state: "done" }
          : summary.failed_ids.includes(id) ? { state: "temporary_failure" } : { state: "pending" }
      }
      const anyVerified = summary.verified_ids.length > 0
      const stages: Record<Stage, StageStatus> = {
        profile: action.analysis ? "done" : "idle",
        discover: summary.discovery ? "done" : "idle",
        verify: summary.discovery && Object.values(verify).every((v) => v.state !== "pending") ? "done" : "idle",
        match: action.report ? "done" : "idle",
        report: action.report ? "done" : "idle",
        plan: action.plan ? "done" : "idle",
      }
      if (summary.discovery && !anyVerified && stages.verify === "done") {
        stages.match = stages.report = stages.plan = "skipped"
      }
      return {
        ...state,
        generation: summary.generation,
        analysis: action.analysis,
        discovery: summary.discovery ? discoveryFromSummary(summary.discovery) : null,
        verify,
        report: action.report,
        plan: action.plan,
        chat: { ...state.chat, messages: action.messages },
        stages,
        stageErrors: {},
        restoring: false,
        hasPreviousResults: Boolean(summary.previous_results),
      }
    }
    case "session/restore_done":
      return { ...state, restoring: false }
    case "session/created":
      return { ...state, sessionId: action.sessionId, generation: action.generation, sessionLost: false }
    case "run/started":
      return { ...state, run: action.marker, previous: action.previous, lastRun: null }
    case "run/finished": {
      const succeeded = action.outcome === "succeeded"
      return {
        ...state,
        run: null,
        previous: null,
        hasPreviousResults: state.hasPreviousResults || succeeded,
        lastRun: { outcome: action.outcome, error: action.error, restoredPrevious: action.restoredPrevious },
      }
    }
    case "session/lost": // §6.4: keep the drafts, forget everything from the server
      return { ...initialState({ draft: state.draft }), sessionLost: true, chat: { ...EMPTY_CHAT, draft: state.chat.draft } }
    case "session/ended":
      return initialState()
    default:
      return state
  }
}

/** The pipeline's next stage to run after a failure (resume()). */
export function firstUnfinishedStage(state: SessionState): Stage | null {
  for (const s of STAGES) {
    if (state.stages[s] === "failed" || state.stages[s] === "idle") return s
  }
  return null
}

/** True while any stage runs (buttons that start work are disabled). */
export function isPipelineRunning(state: SessionState): boolean {
  return STAGES.some((s) => state.stages[s] === "running")
}

// --- sessionStorage (spec §6.4): key beyond.v1 --------------------------------------------

export const STORAGE_KEY = "beyond.v1"

export interface StoredSession {
  session_id: string | null
  generation: number
  draft: ProfileDraft
  submitted: ProfileDraft | null
  /** R2: a run in progress. */
  run: RunMarker | null
}

export function loadStored(storage: Storage | undefined = safeStorage()): StoredSession | null {
  if (!storage) return null
  try {
    const raw = storage.getItem(STORAGE_KEY)
    if (!raw) return null
    const v = JSON.parse(raw) as Partial<StoredSession>
    return {
      session_id: typeof v.session_id === "string" ? v.session_id : null,
      generation: typeof v.generation === "number" ? v.generation : 0,
      draft: { ...EMPTY_DRAFT, ...(v.draft ?? {}) },
      submitted: v.submitted ? { ...EMPTY_DRAFT, ...v.submitted } : null,
      run: v.run && typeof v.run.startedGeneration === "number"
        ? { startedGeneration: v.run.startedGeneration, rerun: Boolean(v.run.rerun) } : null,
    }
  } catch {
    return null
  }
}

export function saveStored(state: SessionState, storage: Storage | undefined = safeStorage()): void {
  if (!storage) return
  const value: StoredSession = {
    session_id: state.sessionId,
    generation: state.generation,
    draft: state.draft,
    submitted: state.submitted,
    run: state.run,
  }
  try {
    storage.setItem(STORAGE_KEY, JSON.stringify(value))
  } catch {
    // storage full or blocked: the session keeps working, only reload restore is lost
  }
}

export function clearStored(storage: Storage | undefined = safeStorage()): void {
  try {
    storage?.removeItem(STORAGE_KEY)
  } catch {
    // ignore
  }
}

function safeStorage(): Storage | undefined {
  try {
    return typeof window !== "undefined" ? window.sessionStorage : undefined
  } catch {
    return undefined
  }
}
