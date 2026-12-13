// Screen 07 Plan (F10): the user's StrategicActionPlan (spec §10 row 07). The
// backend plans the next 30 days and 3–6 months, so only those two horizons
// are shown (no monthly timeline is invented).
import type { PlanAction, StrategicActionPlan } from "../../api/types"
import { go } from "../../navigation"
import { Contents, EmptyState, Evidence, Items, NextStep, Para, PrimaryButton, Section, Summary } from "../../ui/report"

export const PLAN_SECTIONS = ["Critical Gaps Analysis", "Quick Wins · next 30 days", "Medium-term Strategic Moves · 3–6 months",
  "Application Materials", "Mentorship & Networking", "Skill Development Roadmap", "Portfolio",
  "Next Steps per Opportunity", "Competitive Positioning Statement", "Success Metrics"]

const action = (a: PlanAction) =>
  `${a.action}${a.rationale ? ` — ${a.rationale}` : ""}${a.priority ? ` (${a.priority} priority)` : ""}`

export function PlanReport({ plan, isPrevious }: { plan: StrategicActionPlan | null; isPrevious: boolean }) {
  if (!plan) {
    return (
      <div className="w-full" data-name="Report body">
        <EmptyState title="No action plan yet"
          text="Your plan is created after at least one opportunity has been checked against its source."
          action="Follow your analysis" to="/analysis" />
      </div>
    )
  }
  const o = plan.overview
  return (
    <>
      {/* full width below lg so the report body wraps under the contents (as on Scout) */}
      <div className="shrink-0 w-full lg:w-[252px]">
        <Contents entries={PLAN_SECTIONS} />
      </div>
      <div className="content-stretch flex flex-[1_0_0] flex-col gap-[4px] items-start min-w-0 overflow-visible relative" data-name="Report body">
        {isPrevious && <Para muted>This is your earlier plan. A new analysis is running and replaces it only when it finishes successfully.</Para>}
        <Summary eyebrow="FIRST CLARITY. THEN EVIDENCE. THEN APPLICATIONS." headline={o.direction || o.primary_objective}>
          <Para>{o.primary_objective}</Para>
          {o.preparation_priorities.length > 0 && <Evidence label="Preparation priorities">{o.preparation_priorities.join(" · ")}</Evidence>}
          <Para muted>{o.advice_disclaimer}</Para>
        </Summary>
        <Section n={1} title={PLAN_SECTIONS[0]}>
          <Items items={plan.gap_actions.map((g) => `${g.gap}: ${g.action} (${g.timeframe})${g.impact ? ` — ${g.impact}` : ""}`)}
            empty="No gaps were identified from the evidence available." />
        </Section>
        <Section n={2} title={PLAN_SECTIONS[1]}>
          <Items items={[...plan.immediate_priorities, ...plan.thirty_day].map(action)} empty="No actions in this area yet." />
        </Section>
        <Section n={3} title={PLAN_SECTIONS[2]}>
          <Items items={plan.three_to_six_month.map(action)} empty="No actions in this area yet." />
        </Section>
        <Section n={4} title={PLAN_SECTIONS[3]}>
          <Items items={plan.application_preparation.map((p) =>
            `${p.item} — ${p.official_requirement ? "Official requirement" : "Recommended preparation"}: ${p.reason}`)}
            empty="No actions in this area yet." />
        </Section>
        <Section n={5} title={PLAN_SECTIONS[4]}>
          <Items items={plan.networking.map((n) => `${n.action} — ${n.rationale}`)} empty="No actions in this area yet." />
        </Section>
        <Section n={6} title={PLAN_SECTIONS[5]}>
          <Items items={plan.skill_development.map((s) => `${s.skill}: ${s.action} (${s.connected_to})`)} empty="No actions in this area yet." />
        </Section>
        <Section n={7} title={PLAN_SECTIONS[6]}>
          <Items items={plan.portfolio.map((p) => `${p.objective}: ${p.artifact} — shows ${p.demonstrates} (${p.timeframe})`)} empty="No actions in this area yet." />
        </Section>
        <Section n={8} title={PLAN_SECTIONS[7]}>
          {plan.opportunity_next_steps.length === 0 && <Para muted>No actions in this area yet.</Para>}
          {plan.opportunity_next_steps.map((o) => (
            <Evidence key={o.candidate_id ?? o.name} label={`${o.rank}. ${o.name}`}>{[o.status_line, ...o.steps.map((s) => `• ${s}`)].join("\n")}</Evidence>
          ))}
          {plan.verification_reminders.length > 0 && (
            <Evidence label="Verify before relying on it">{plan.verification_reminders.map((r) => `${r.issue}: ${r.action}`).join("\n")}</Evidence>
          )}
        </Section>
        <Section n={9} title={PLAN_SECTIONS[8]}>
          <Para muted={!plan.positioning}>{plan.positioning || "No positioning statement could be written from the evidence available."}</Para>
        </Section>
        <Section n={10} title={PLAN_SECTIONS[9]}>
          <Items items={plan.success_metrics.map((m) => `${m.horizon}: ${m.metric}`)} empty="No metrics yet." />
        </Section>
        <NextStep title="Not sure what to tackle first?" text="Ask the advisor to help you choose, using your analysis, opportunities and this plan.">
          <PrimaryButton onClick={() => go("/advisor")}>Ask the advisor</PrimaryButton>
        </NextStep>
      </div>
    </>
  )
}
