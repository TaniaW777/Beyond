// Screen 03 Analysis (F5): the five stages, bound to the real pipeline state.
// A stage is shown complete only when its request has completed (UAT B1).
import React from "react"

import type { ApiError } from "../../api/client"
import { go } from "../../navigation"
import type { Pipeline } from "../../session/pipeline"
import { type SessionState, type Stage, hasCompleteResults, isPipelineRunning, resultsView } from "../../session/state"
import { Note, PrimaryButton, SecondaryButton, waitText } from "../../ui/report"

type RowState = "done" | "running" | "pending" | "failed" | "unavailable" | "incomplete"

interface Row {
  n: number
  title: string
  state: RowState
  detail: string
  link?: { label: string; to: string }
  error?: ApiError
}

/** A failure explained in plain words, with the wait time when there is one. */
export function errorText(error: ApiError | undefined): string {
  if (!error) return "Something went wrong."
  if (error.code === "rate_limited") return `${error.message} You can try again ${waitText(error.retryAfterS)}.`
  if (error.code === "busy") return `Beyond is busy right now. Please try again ${waitText(error.retryAfterS)}.`
  if (error.retryAfterS) return `${error.message} You can try again ${waitText(error.retryAfterS)}.`
  return error.message
}

function combine(state: SessionState, stages: Stage[]): "done" | "running" | "failed" | "skipped" | "idle" {
  const st = stages.map((s) => state.stages[s])
  if (st.includes("failed")) return "failed"
  if (st.includes("running")) return "running"
  if (st.every((s) => s === "done")) return "done"
  if (st.some((s) => s === "skipped")) return "skipped"
  return "idle"
}

export function stageRows(state: SessionState): Row[] {
  const s = state.stages
  const sent = s.profile !== "idle" || Boolean(state.analysis)
  const verifyItems = Object.values(state.verify)
  const checked = verifyItems.filter((v) => v.state === "done" || v.state === "temporary_failure").length
  const scout = combine(state, ["discover", "verify", "match", "report"])
  const firstError = (stages: Stage[]) => stages.map((x) => state.stageErrors[x]).find(Boolean)

  const scoutDetail = (): string => {
    if (s.discover === "running") return "In progress · searching for opportunities that fit your profile"
    if (s.verify === "running") return `In progress · checking ${Math.min(checked + 1, verifyItems.length)} of ${verifyItems.length} against their sources`
    if (scout === "running") return "In progress · ranking what was checked"
    if (scout === "done") {
      const n = state.report?.entries.length ?? 0
      return `Complete · ${n} ${n === 1 ? "opportunity" : "opportunities"} checked`
    }
    if (scout === "skipped") {
      const nothingFound = (state.discovery?.selected_ids.length ?? 0) === 0
      return nothingFound ? "Finished · no opportunity could be selected for checking"
                          : "Finished · none of the opportunities could be checked right now"
    }
    if (scout === "failed") return "Stopped · " + errorText(firstError(["discover", "verify", "match", "report"]))
    return "Pending · depends on strategic analysis"
  }

  const rows: Row[] = [
    { n: 1, title: "Understanding your story", state: sent ? "done" : "pending",
      detail: sent ? "Complete · your answers were sent for analysis" : "Pending · waiting for your answers" },
    { n: 2, title: "Building your strategic analysis",
      state: s.profile === "done" ? "done" : s.profile === "running" ? "running" : s.profile === "failed" ? "failed" : "pending",
      detail: s.profile === "done" ? "Complete · strengths, evidence and open questions"
        : s.profile === "running" ? "In progress · strengths, evidence and open questions"
        : s.profile === "failed" ? "Stopped · " + errorText(state.stageErrors.profile)
        : "Pending · starts when your answers are sent",
      link: s.profile === "done" ? { label: "View your analysis", to: "/profile" } : undefined,
      error: state.stageErrors.profile },
    { n: 3, title: "Scouting opportunities",
      state: scout === "done" ? "done" : scout === "running" ? "running" : scout === "failed" ? "failed"
        : scout === "skipped" ? "incomplete" : "pending",
      detail: scoutDetail(),
      link: scout === "done" || scout === "skipped" ? { label: "View opportunities", to: "/opportunities" } : undefined,
      error: firstError(["discover", "verify", "match", "report"]) },
    { n: 4, title: "Creating your action plan",
      state: s.plan === "done" ? "done" : s.plan === "running" ? "running" : s.plan === "failed" ? "failed"
        : s.plan === "skipped" ? "incomplete" : "pending",
      detail: s.plan === "done" ? "Complete · next 30 days and 3–6 months"
        : s.plan === "running" ? "In progress"
        : s.plan === "failed" ? "Stopped · " + errorText(state.stageErrors.plan)
        : s.plan === "skipped" ? "Not created · it needs at least one checked opportunity"
        : "Pending · depends on opportunities",
      link: s.plan === "done" ? { label: "View your action plan", to: "/action-plan" } : undefined,
      error: state.stageErrors.plan },
    { n: 5, title: "Preparing this week’s mission", state: "unavailable",
      detail: "Not available in this version" },
  ]
  return rows
}

const MARKER: Record<RowState, string> = {
  done: "bg-[#e9eddf]", running: "bg-[#fdbf2d]", pending: "bg-[#f7f6f1]", failed: "bg-[#f7f6f1]",
  unavailable: "bg-[#f7f6f1]", incomplete: "bg-[#f7f6f1]",
}

export function StageRows({ state, pipeline }: { state: SessionState; pipeline: Pipeline }) {
  const rows = stageRows(state)
  const running = isPipelineRunning(state)
  return (
    <>
      {rows.map((row, i) => (
        <div
          key={row.n}
          className={`${i < rows.length - 1 ? "border-[#e4e3dc] border-b border-solid " : ""}content-stretch flex gap-[22px] items-center py-[25px] relative shrink-0 w-full`}
          data-name="Dependency stage"
          data-stage-state={row.state}
        >
          <div className={`${MARKER[row.state]} content-stretch flex items-center justify-center relative rounded-[100px] shrink-0 size-[38px]`} data-name="Stage marker">
            <p className="[word-break:break-word] font-['Inter:Medium'] font-medium leading-[normal] not-italic relative shrink-0 text-[16px] text-black whitespace-nowrap">
              {row.state === "done" ? "✓" : row.state === "failed" ? "!" : String(row.n).padStart(2, "0")}
            </p>
          </div>
          <div className="[word-break:break-word] content-stretch flex flex-[1_0_0] flex-col gap-[8px] items-start leading-[normal] min-w-0 not-italic relative" data-name="Stage detail">
            <p className="font-['Inter:Medium'] font-medium relative shrink-0 text-[18px] text-black">{row.title}</p>
            <p className="font-['Inter:Regular'] font-normal leading-[1.5] relative shrink-0 text-[#62625a] text-[13px] w-full" role={row.state === "failed" ? "alert" : undefined}>
              {row.detail}
            </p>
            {row.state === "running" && (
              <div className="bg-[#f7f6f1] content-stretch flex h-[4px] items-start relative rounded-[4px] shrink-0 w-full max-w-[330px]" data-name="Progress indicator">
                <div className="animate-pulse bg-[#fdbf2d] h-[4px] relative rounded-[4px] shrink-0 w-[130px]" data-name="Activity" />
              </div>
            )}
            {row.link && (
              <button type="button" className="cursor-pointer font-['Inter:Semi_Bold'] font-semibold text-[13px] text-black underline underline-offset-2"
                onClick={(e) => { e.stopPropagation(); go(row.link!.to) }}>
                {row.link.label}
              </button>
            )}
            {row.state === "failed" && !running && row.n > 2 && (
              <button type="button" className="cursor-pointer font-['Inter:Semi_Bold'] font-semibold text-[13px] text-black underline underline-offset-2"
                onClick={(e) => { e.stopPropagation(); void pipeline.resume() }}>
                Retry this step
              </button>
            )}
          </div>
        </div>
      ))}
    </>
  )
}

/** The note in the right column: what is happening, and what to do next. */
export function OutcomeNote({ state, pipeline }: { state: SessionState; pipeline: Pipeline }) {
  const running = isPipelineRunning(state) || (state.restoring && Boolean(state.run))
  const last = state.lastRun
  if (running) {
    return (
      <Note title={state.previous ? "Running your new analysis" : "Working on your analysis"}>
        This can take a few minutes. Keep this tab open. If the page reloads, Beyond picks up
        where it left off.{state.previous ? " Your earlier results stay available until the new ones are ready." : ""}
      </Note>
    )
  }
  if (last && last.outcome !== "succeeded") {
    const title = last.outcome === "interrupted" ? "Your analysis was interrupted"
      : last.outcome === "incomplete" ? "Your analysis couldn’t be completed"
      : "Your analysis didn’t finish"
    return (
      <div className="flex flex-col gap-[16px] w-full">
        <Note title={title} role="alert">
          {last.error ? errorText(last.error) + " " : last.outcome === "incomplete"
            ? "None of the opportunities found could be checked against their sources right now. "
            : "The page was reloaded or closed before the analysis finished. "}
          {last.restoredPrevious ? "Your earlier results are still available." : ""}
        </Note>
        <div className="flex flex-wrap gap-[12px]">
          <PrimaryButton onClick={() => go("/recover")}>See recovery options</PrimaryButton>
          {last.restoredPrevious && <SecondaryButton onClick={() => go("/profile")}>View earlier results</SecondaryButton>}
        </div>
      </div>
    )
  }
  if (hasCompleteResults(state)) {
    const v = resultsView(state)
    return (
      <div className="flex flex-col gap-[16px] w-full">
        <Note title="Your results are ready">
          {`Your analysis, ${v.report?.entries.length ?? 0} checked ${(v.report?.entries.length ?? 0) === 1 ? "opportunity" : "opportunities"} and your action plan are ready. Review each one before relying on it; providers decide eligibility, funding and admissions.`}
        </Note>
        <div className="flex flex-wrap gap-[12px]">
          <PrimaryButton onClick={() => go("/profile")}>View your analysis</PrimaryButton>
          <SecondaryButton onClick={() => go("/opportunities")}>Opportunities</SecondaryButton>
        </div>
      </div>
    )
  }
  if (state.analysis && state.stages.verify === "done") {
    return (
      <div className="flex flex-col gap-[16px] w-full">
        <Note title="Your analysis is ready">
          No opportunity could be checked against its source this time, so there is no action plan yet.
        </Note>
        <PrimaryButton onClick={() => go("/opportunities")}>View opportunities</PrimaryButton>
      </div>
    )
  }
  return (
    <div className="flex flex-col gap-[16px] w-full">
      <Note title="Nothing is running">Your analysis starts when you send your answers from the review page.</Note>
      <PrimaryButton onClick={() => go("/review")}>Review your answers</PrimaryButton>
    </div>
  )
}
