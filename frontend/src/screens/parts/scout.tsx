// Screen 05 Scout (F8): the user's checked opportunities (report entries),
// failures, and the honest discovery states of spec §7.6.
import { useState } from "react"

import type { ReportEntry } from "../../api/types"
import { go } from "../../navigation"
import type { Pipeline } from "../../session/pipeline"
import { RERUN_CONFIRM } from "../../session/rerun"
import { type Action, type ResultsView, type SessionState, isPipelineRunning } from "../../session/state"
import { Contents, EmptyState, Evidence, NextStep, Note, Para, PrimaryButton, SecondaryButton, Summary, two, waitText } from "../../ui/report"
import { errorText } from "./analysis"

export function hostOf(url: string | null): string {
  if (!url) return ""
  try { return new URL(url).hostname.replace(/^www\./, "") } catch { return url }
}

const DEADLINE_STATUS: Record<string, string> = {
  current: "from the official source", stale: "may be out of date", unknown: "not found on the source",
  conflicting: "the source gives conflicting dates",
}

/** The §7.6 note for a discovery outcome, or null when there's nothing to add. */
export function discoveryNote(view: ResultsView): { title: string; text: string } | null {
  const d = view.discovery
  if (!d) return null
  switch (d.status) {
    case "partial": return { title: "Some searches didn’t finish", text: "Results may be incomplete." }
    case "fallback_success": return { title: "Live search was unavailable",
      text: "These leads come from a curated source and are unverified until checked." }
    case "no_candidates": return { title: "No matching opportunities yet",
      text: "We didn’t find opportunities that match your profile yet. Adding detail to your answers can help." }
    case "search_busy": return { title: "Opportunity search is busy right now",
      text: `Try again ${waitText(d.retry_after_s ?? 30)}.${d.fallback_used ? " The leads shown come from a curated source and are unverified." : ""}` }
    case "budget_exhausted": case "provider_unavailable": case "primary_failed_fallback_failed": case "degraded":
      return { title: "Opportunity search is temporarily unavailable", text: "Please try again later." }
    default: return null
  }
}

function Card({ e, generation, shortlisted, dispatch }: {
  e: ReportEntry; generation: number; shortlisted: boolean; dispatch: (a: Action) => void
}) {
  const id = e.candidate_id ?? ""
  return (
    <div className="bg-white border border-[#e4e3dc] border-solid content-stretch flex flex-col gap-[18px] items-start p-[28px] relative rounded-[16px] shrink-0 w-full" data-name="Ranked opportunity" data-candidate={id}>
      <div className="content-stretch flex flex-wrap gap-[12px] items-center justify-between relative shrink-0 w-full" data-name="Rank and compatibility">
        <div className="content-stretch flex gap-[12px] items-center relative shrink-0" data-name="Rank and route">
          <p className="font-['Inter:Regular'] font-normal leading-[normal] text-[#62625a] text-[14px] whitespace-nowrap">{two(e.rank)}</p>
          <div className="bg-[#fff5d9] content-stretch flex items-start overflow-clip px-[11px] py-[6px] relative rounded-[100px] shrink-0" data-name="Status">
            <p className="font-['Inter:Regular'] font-normal leading-[normal] text-[#292925] text-[12px] whitespace-nowrap">{e.priority_label}</p>
          </div>
        </div>
        <p className="font-['Inter:Medium'] font-medium text-black whitespace-normal sm:whitespace-nowrap">
          <span className="leading-[normal] text-[18px]">{`${e.compatibility_score}/100 `}</span>
          <span className="leading-[normal] text-[12px]">compatibility · {e.confidence_score}% of the fit could be assessed</span>
        </p>
      </div>
      <div className="content-stretch flex flex-col gap-[8px] items-start relative shrink-0 w-full" data-name="Opportunity identity">
        <p className="font-['Inter:Medium'] font-medium leading-[1.3] text-[24px] text-black w-full">{e.name}</p>
        <p className="font-['Inter:Regular'] font-normal leading-[normal] text-[#62625a] text-[13px] w-full">
          {[e.organization, `eligibility: ${e.eligibility_status.replace(/_/g, " ")}`].filter(Boolean).join(" · ")}
        </p>
      </div>
      <Para>{e.rationale}</Para>
      <div className="content-stretch flex flex-wrap gap-[24px] items-start relative shrink-0 w-full" data-name="Route metadata">
        <div className="flex-1 min-w-[200px]"><Evidence label="Funding">{`${e.funding.statement} (${e.funding.status})`}</Evidence></div>
        <div className="flex-1 min-w-[200px]"><Evidence label="Deadline">
          {e.deadline.value ? `${e.deadline.value} · ${DEADLINE_STATUS[e.deadline.status] ?? e.deadline.status}` : "Not found on the source"}
        </Evidence></div>
      </div>
      {e.unknowns.length > 0 && (
        <p className="font-['Inter:Regular'] font-normal leading-[1.6] text-[#62625a] text-[13px] w-full">
          Still to confirm: {e.unknowns.slice(0, 3).join(" · ")}
        </p>
      )}
      <div className="bg-[#e4e3dc] h-px relative shrink-0 w-full" data-name="Divider" />
      <div className="content-stretch flex flex-wrap gap-[16px] items-center justify-between relative shrink-0 w-full" data-name="Source and detail">
        <p className="font-['Inter:Regular'] font-normal leading-[1.5] text-[#62625a] text-[12px]">
          {e.source_url ? `Source: ${hostOf(e.source_url)}` : "No source link"}
        </p>
        <div className="flex gap-[20px] items-center">
          <button type="button" className="cursor-pointer font-['Inter:Semi_Bold'] font-semibold text-[14px] text-black underline underline-offset-2"
            aria-pressed={shortlisted}
            onClick={(ev) => { ev.stopPropagation(); dispatch({ type: "shortlist/toggle", candidateId: id }) }}>
            {shortlisted ? "Remove from shortlist" : "Add to shortlist"}
          </button>
          <button type="button" className="cursor-pointer flex font-['Inter:Semi_Bold'] font-semibold gap-[8px] items-center text-[14px] text-black" data-name="Detail link"
            onClick={(ev) => { ev.stopPropagation(); go(`/opportunity?id=${encodeURIComponent(id)}&g=${generation}`) }}>
            Explore this route
            <img alt="" className="size-[18px]" src="./assets/d5a5d.svg" />
          </button>
        </div>
      </div>
    </div>
  )
}

export function ScoutReport({ state, view, pipeline, dispatch }: {
  state: SessionState; view: ResultsView; pipeline: Pipeline; dispatch: (a: Action) => void
}) {
  const [byFit, setByFit] = useState(false)
  const running = isPipelineRunning(state)
  const entries = [...(view.report?.entries ?? [])]
  if (byFit) entries.sort((a, b) => b.compatibility_score - a.compatibility_score)
  const failures = Object.entries(view.verify).filter(([, v]) => v.state === "temporary_failure")
  const pending = Object.entries(view.verify).filter(([, v]) => v.state === "pending" || v.state === "running")
  const note = discoveryNote(view)
  const discoverError = state.stageErrors.discover
  const refresh = () => {
    if (window.confirm(RERUN_CONFIRM)) void pipeline.run("discover")
  }

  if (!view.discovery && !discoverError) {
    return (
      <div className="w-full" data-name="Report body">
        <EmptyState title="No opportunities yet"
          text={state.analysis ? "The opportunity search hasn’t run yet for this analysis." : "Opportunities appear here after your analysis runs."}
          action={state.analysis ? "Follow your analysis" : "Start your analysis"} to={state.analysis ? "/analysis" : "/start"} />
      </div>
    )
  }

  return (
    <>
      <div className="flex flex-col gap-[28px] shrink-0 w-full lg:w-[252px]">
        <Contents entries={["Your search direction", `${entries.length} checked ${entries.length === 1 ? "opportunity" : "opportunities"}`, "Verify before shortlisting", "Next: your action plan"]} />
        <div className="bg-white border border-[#e4e3dc] border-solid flex flex-col gap-[8px] p-[20px] rounded-[16px] w-full" data-name="Session shortlist">
          <p className="font-['Inter:Medium'] font-medium leading-[normal] text-[18px] text-black">Shortlist · {state.shortlist.length}</p>
          <p className="font-['Inter:Regular'] font-normal leading-[1.65] text-[#62625a] text-[13px]">
            {state.shortlist.length
              ? state.shortlist.map((id) => view.report?.entries.find((x) => x.candidate_id === id)?.name ?? id).join(" · ")
              : "Add routes while exploring. This shortlist exists only in this tab and won’t carry over."}
          </p>
        </div>
      </div>
      <div className="content-stretch flex flex-[1_0_0] flex-col gap-[16px] items-start min-w-0 relative" data-name="Report body">
        {state.previous && <Para muted>These are your earlier results. A new search is running and replaces them only when it finishes successfully.</Para>}
        {discoverError && <Note title="The opportunity search didn’t run" role="alert">{errorText(discoverError)}</Note>}
        {note && <Note title={note.title} role="status">{note.text}</Note>}
        <Summary eyebrow="YOUR SEARCH DIRECTION" headline={view.analysis?.immediate_priority || "Opportunities for your profile"}>
          <Para>Found by searching for your priority and field, then checked one by one against each opportunity’s own source. Compatibility is an estimate of fit, not an admission probability.</Para>
        </Summary>
        <div className="flex flex-wrap gap-[16px] items-center justify-between w-full" data-name="Within-report controls">
          <p className="font-['Inter:Regular'] font-normal text-[#62625a] text-[13px]" data-name="Result summary">
            {entries.length} checked {entries.length === 1 ? "opportunity" : "opportunities"}{byFit ? " · highest fit first" : " · in ranked order"}
          </p>
          {entries.length > 1 && (
            <SecondaryButton onClick={() => setByFit(!byFit)}>{byFit ? "Ranked order" : "Highest fit"}</SecondaryButton>
          )}
        </div>
        <div className="flex flex-col gap-[16px] w-full" data-name="Full ranked report">
          {entries.map((e) => (
            <Card key={e.candidate_id ?? e.name} e={e} generation={state.generation}
              shortlisted={state.shortlist.includes(e.candidate_id ?? "")} dispatch={dispatch} />
          ))}
        </div>
        {entries.length === 0 && view.discovery && !running && (
          <Para muted>No opportunity could be checked against its source this time.</Para>
        )}
        {failures.map(([id, v]) => (
          <div key={id} className="border border-[#e4e3dc] border-solid flex flex-wrap gap-[16px] items-center justify-between p-[20px] rounded-[16px] w-full" data-name="Check failed" data-candidate={id}>
            <div className="flex flex-col gap-[4px]">
              <p className="font-['Inter:Medium'] font-medium text-[16px] text-black">{view.discovery?.names[id] ?? `Opportunity ${id}`}</p>
              <p className="font-['Inter:Regular'] font-normal text-[#62625a] text-[13px]" role="status">
                Couldn’t check this one right now.{v.error?.retryAfterS ? ` Try again ${waitText(v.error.retryAfterS)}.` : ""}
              </p>
            </div>
            {!state.previous && <SecondaryButton disabled={running} onClick={() => void pipeline.retryCandidate(id)}>Retry</SecondaryButton>}
          </div>
        ))}
        {pending.length > 0 && running && <Para muted>{`Checking ${pending.length} more ${pending.length === 1 ? "opportunity" : "opportunities"}…`}</Para>}
        {(view.discovery?.unchecked_without_url ?? 0) > 0 && (
          <Para muted>{`${view.discovery!.unchecked_without_url} other leads were found without a source link and weren’t checked.`}</Para>
        )}
        <div className="flex flex-wrap gap-[12px]">
          <SecondaryButton disabled={running} onClick={refresh}>Refresh opportunity report</SecondaryButton>
          <SecondaryButton icon="pencil" onClick={() => go("/edit-inputs")}>Edit inputs</SecondaryButton>
        </div>
        <NextStep title="A shortlist is only the beginning." text="Turn the most promising routes into a preparation plan for the next 30 days and 3–6 months.">
          <PrimaryButton disabled={!view.plan} onClick={() => go("/action-plan")}>Open action plan</PrimaryButton>
        </NextStep>
      </div>
    </>
  )
}
