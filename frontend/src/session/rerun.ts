// R1 (user decision 2026-11-08): warn and confirm before rerunning when
// earlier successful results exist. They stay until the new run succeeds.
import type { Pipeline } from "./pipeline"
import { type SessionState, firstUnfinishedStage, hasCompleteResults } from "./state"

export const RERUN_CONFIRM =
  "Run a new analysis?\n\n" +
  "This repeats the analysis, the opportunity search and the checks. It uses shared search " +
  "quota and can take a few minutes. Your current results stay available until the new " +
  "analysis finishes successfully; if it fails, they are kept."

export function needsRerunConfirmation(state: SessionState): boolean {
  return hasCompleteResults(state) || state.hasPreviousResults
}

/** Start a fresh run from the profile, after confirmation when it replaces
 * earlier results. Returns false when the user cancelled. */
export function startRun(state: SessionState, pipeline: Pipeline,
                         confirm: (message: string) => boolean = (m) => window.confirm(m)): boolean {
  if (needsRerunConfirmation(state) && !confirm(RERUN_CONFIRM)) return false
  void pipeline.run("profile")
  return true
}

/** Retry after a failure: continue an unfinished first run from its failed
 * stage; otherwise (earlier results restored, or nothing analysed) run again. */
export function retryRun(state: SessionState, pipeline: Pipeline,
                         confirm: (message: string) => boolean = (m) => window.confirm(m)): boolean {
  const from = firstUnfinishedStage(state)
  if (state.analysis && !state.hasPreviousResults && from && from !== "profile") {
    void pipeline.run(from)
    return true
  }
  return startRun(state, pipeline, confirm)
}
