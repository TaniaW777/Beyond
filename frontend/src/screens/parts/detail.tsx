// Screen 06 Detail (F9): one checked opportunity, looked up by the URL's
// candidate ID and generation (spec §7.7, §10 row 06). An unknown or earlier
// ID never falls back to a sample.
import type { ReportEntry } from "../../api/types"
import { go } from "../../navigation"
import { Contents, EmptyState, Evidence, Items, NextStep, Para, PrimaryButton, Section, Summary } from "../../ui/report"
import { hostOf } from "./scout"

export const DETAIL_SECTIONS = ["Why this could fit you", "Your Competitive Strengths", "Potential Concerns",
  "Strategic Application Tips", "Funding Coverage", "Deadline", "Official Application Source"]

export function detailParams(search: string): { id: string | null; g: number | null } {
  const p = new URLSearchParams(search)
  const g = p.get("g")
  return { id: p.get("id"), g: g !== null && /^\d+$/.test(g) ? Number(g) : null }
}

export function findEntry(entries: ReportEntry[] | undefined, id: string | null): ReportEntry | null {
  if (!id || !entries) return null
  return entries.find((e) => e.candidate_id === id) ?? null
}

export function StaleDetail() {
  return (
    <div className="w-full" data-name="Report body">
      <EmptyState title="This opportunity isn’t in your current report"
        text="This opportunity was part of an earlier version of your report, or the link is incomplete."
        action="Back to your opportunities" to="/opportunities" />
    </div>
  )
}

export function DetailReport({ e }: { e: ReportEntry }) {
  const concerns = [...e.gaps, ...e.risks, ...e.unknowns]
  return (
    <>
      {/* full width below lg so the report body wraps under the contents (as on Scout) */}
      <div className="shrink-0 w-full lg:w-[252px]">
        <Contents entries={DETAIL_SECTIONS} />
      </div>
      <div className="content-stretch flex flex-[1_0_0] flex-col gap-[4px] items-start min-w-0 overflow-visible relative" data-name="Report body">
        <Summary eyebrow="COMPATIBILITY" headline={`${e.compatibility_score}/100`}>
          <Para>{`An estimate of fit from the evidence available (${e.confidence_score}% of the fit could be assessed). It is not an admission probability.`}</Para>
          <div className="flex flex-wrap gap-[28px] w-full">
            <div className="flex-1 min-w-[180px]"><Evidence label="Eligibility">{e.eligibility_status.replace(/_/g, " ")}</Evidence></div>
            <div className="flex-1 min-w-[180px]"><Evidence label="Timing">{e.actionability_status.replace(/_/g, " ")}</Evidence></div>
          </div>
        </Summary>
        <Section n={1} title={DETAIL_SECTIONS[0]}><Para>{e.rationale}</Para></Section>
        <Section n={2} title={DETAIL_SECTIONS[1]}>
          <Items items={e.strengths} empty="No specific strength could be matched from the evidence available." />
        </Section>
        <Section n={3} title={DETAIL_SECTIONS[2]}>
          <Items items={concerns} empty="No concern was identified from the evidence available." />
        </Section>
        <Section n={4} title={DETAIL_SECTIONS[3]}>
          {e.strategy.emphasize.length > 0 && <Evidence label="Emphasize">{e.strategy.emphasize.join("\n")}</Evidence>}
          {e.strategy.prepare.length > 0 && <Evidence label="Prepare">{e.strategy.prepare.join("\n")}</Evidence>}
          {e.strategy.verify.length > 0 && <Evidence label="Verify with the provider">{e.strategy.verify.join("\n")}</Evidence>}
          {!e.strategy.emphasize.length && !e.strategy.prepare.length && !e.strategy.verify.length &&
            <Para muted>No specific tips could be derived from the evidence available.</Para>}
        </Section>
        <Section n={5} title={DETAIL_SECTIONS[4]}>
          <Para>{e.funding.statement}</Para>
          <Evidence label="Status">{`${e.funding.status} · fit: ${e.funding.fit.replace(/_/g, " ")}`}</Evidence>
          {e.funding.verified_quote && <Evidence label="From the source">{`“${e.funding.verified_quote}”`}</Evidence>}
        </Section>
        <Section n={6} title={DETAIL_SECTIONS[5]}>
          <Para muted={!e.deadline.value}>{e.deadline.value ?? "No deadline was found on the source."}</Para>
          <Evidence label="Status">{e.deadline.status}</Evidence>
          {e.deadline.note && <Para muted>{e.deadline.note}</Para>}
        </Section>
        <Section n={7} title={DETAIL_SECTIONS[6]}>
          {e.source_url ? (
            <>
              <Para>{`Checked against ${hostOf(e.source_url)}. Follow it to the provider’s application page; do not apply through an unofficial listing.`}</Para>
              <a href={e.source_url} target="_blank" rel="noopener noreferrer"
                className="bg-white border border-[#e4e3dc] border-solid flex font-['Inter:Semi_Bold'] font-semibold gap-[12px] h-[52px] items-center px-[22px] rounded-[100px] text-[14px] text-black"
                onClick={(ev) => ev.stopPropagation()}>
                Open official source
                <img alt="" className="size-[18px]" src="./assets/2db75.svg" />
              </a>
            </>
          ) : <Para muted>No source link is available for this opportunity.</Para>}
        </Section>
        <NextStep title="Make preparation feel manageable." text="Your action plan turns these checks into steps for the next 30 days and 3–6 months.">
          <PrimaryButton onClick={() => go("/action-plan")}>Open action plan</PrimaryButton>
        </NextStep>
      </div>
    </>
  )
}
