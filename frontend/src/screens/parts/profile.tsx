// Screen 04 Profile (F7): the user's own ProfileAnalysis (spec §10 row 04,
// §10.1). "Global Competitiveness Assessment" has no backend field: hidden.
import type { AssessedStrength, ProfileAnalysis, SectionAssessment, TechnicalCapability } from "../../api/types"
import { go } from "../../navigation"
import { Contents, EmptyState, Evidence, Items, NextStep, Para, PrimaryButton, Section, Summary } from "../../ui/report"

const SECTIONS = ["Profile Snapshot", "Core Strengths & Competitive Advantages", "Technical Capabilities",
  "Leadership & Impact Trajectory", "Academic & Research Profile", "Professional Readiness",
  "Strategic Positioning", "Critical Gaps & Vulnerabilities", "Inferred Potential"]

const REF_NAMES: Record<string, string> = {
  personal_story_background: "your story", target_fields_specializations: "your field of interest",
  career_goals: "your career goals", immediate_priority: "your immediate priority",
}
const refs = (r: string[]) => r.map((x) => REF_NAMES[x] ?? x.replace(/_/g, " ")).join(", ")

function Assessment({ a }: { a: SectionAssessment }) {
  return (
    <>
      <Para muted={!a.assessment}>{a.assessment || "Not enough information was provided for this section."}</Para>
      {a.missing_information.length > 0 && (
        <Evidence label="Not established yet">{a.missing_information.join(" · ")}</Evidence>
      )}
    </>
  )
}

type Inferred = { text: string; refs: string[] }

export function inferredItems(a: ProfileAnalysis): Inferred[] {
  const from = (xs: (AssessedStrength | TechnicalCapability)[]) => xs
    .filter((x) => x.basis === "inference")
    .map((x) => ({ text: "statement" in x ? x.statement : `${x.skill}${x.relevance_to_goals ? ` (${x.relevance_to_goals})` : ""}`, refs: x.evidence_refs }))
  return [...from(a.strengths), ...from(a.competitive_strengths), ...from(a.technical_capabilities)]
}

export function ProfileReport({ analysis, isPrevious }: { analysis: ProfileAnalysis | null; isPrevious: boolean }) {
  if (!analysis) {
    return (
      <div className="w-full" data-name="Report body">
        <EmptyState title="No analysis yet"
          text="Your Strategic Profile Analysis appears here once you send your answers and the analysis finishes." />
      </div>
    )
  }
  const facts = [...analysis.strengths, ...analysis.competitive_strengths].filter((s) => s.basis === "fact")
  const tech = analysis.technical_capabilities.filter((t) => t.basis === "fact")
  const inferred = inferredItems(analysis)
  const top = analysis.preparation_priorities[0]
  const notEstablished = [...analysis.academic_profile.missing_information,
    ...analysis.profile_uncertainties.map((u) => u.point)].slice(0, 4)
  const cd = analysis.career_direction

  return (
    <>
      {/* full width below lg so the report body wraps under the contents (as on Scout) */}
      <div className="shrink-0 w-full lg:w-[252px]">
        <Contents entries={SECTIONS} />
      </div>
      <div className="content-stretch flex flex-[1_0_0] flex-col gap-[4px] items-start min-w-0 relative" data-name="Report body">
        {isPrevious && (
          <Para muted>These are your earlier results. A new analysis is running and replaces them only when it finishes successfully.</Para>
        )}
        <Summary eyebrow="THE THREAD TO BUILD ON"
          headline={analysis.immediate_priority ? `Your priority: ${analysis.immediate_priority}` : "Your starting point"}>
          <Para>{analysis.narrative_summary || analysis.profile_snapshot}</Para>
          <div className="flex flex-wrap gap-[28px] w-full">
            <div className="flex-1 min-w-[180px]"><Evidence label="Known">{facts.slice(0, 3).map((s) => s.statement).join(" · ") || "Nothing confirmed yet"}</Evidence></div>
            <div className="flex-1 min-w-[180px]"><Evidence label="Not established">{notEstablished.join(" · ") || "Nothing flagged"}</Evidence></div>
            <div className="flex-1 min-w-[180px]"><Evidence label="Next decision">{top ? top.action : "No priority suggested"}</Evidence></div>
          </div>
        </Summary>
        <Section n={1} title={SECTIONS[0]}>
          <Para muted={!analysis.profile_snapshot}>{analysis.profile_snapshot || "Not enough information was provided for this section."}</Para>
        </Section>
        <Section n={2} title={SECTIONS[1]}>
          <Items items={facts.map((s) => s.statement)} />
        </Section>
        <Section n={3} title={SECTIONS[2]}>
          <Items items={tech.map((t) => `${t.skill}${t.relevance_to_goals ? ` — relevance to your goals: ${t.relevance_to_goals}` : ""}`)} />
        </Section>
        <Section n={4} title={SECTIONS[3]}><Assessment a={analysis.leadership_impact} /></Section>
        <Section n={5} title={SECTIONS[4]}><Assessment a={analysis.academic_profile} /></Section>
        <Section n={6} title={SECTIONS[5]}><Assessment a={analysis.professional_readiness} /></Section>
        <Section n={7} title={SECTIONS[6]}>
          {cd.current_direction || cd.target_direction ? (
            <>
              <Evidence label="Where you are">{cd.current_direction || "Not stated"}</Evidence>
              <Evidence label="Where you want to go">{cd.target_direction || "Not stated"}</Evidence>
              {cd.coherence && <Evidence label="How well they connect">{cd.coherence}</Evidence>}
            </>
          ) : <Para muted>Not enough information was provided for this section.</Para>}
        </Section>
        <Section n={8} title={SECTIONS[7]}>
          <Items items={analysis.gaps.map((g) => `${g.area} (${g.severity}): ${g.why_it_matters}`)}
            empty="No gaps were identified from the information provided." />
          {analysis.profile_uncertainties.length > 0 && (
            <Evidence label="Open questions">
              {analysis.profile_uncertainties.map((u) => `${u.point} — ${u.how_to_resolve}`).join("\n")}
            </Evidence>
          )}
          {analysis.preparation_priorities.length > 0 && (
            <Evidence label="Where to focus">
              {analysis.preparation_priorities.map((p) => `${p.priority}: ${p.action}`).join("\n")}
            </Evidence>
          )}
        </Section>
        <Section n={9} title={SECTIONS[8]}>
          {inferred.length === 0
            ? <Para muted>No inferred potential was identified from the information provided.</Para>
            : inferred.map((item, i) => (
              <Evidence key={i} label="Inference, not a confirmed fact">
                {item.text}{item.refs.length ? `\nBased on: ${refs(item.refs)}` : ""}
              </Evidence>
            ))}
        </Section>
        <NextStep title="Turn clarity into a few good possibilities."
          text="See the opportunities Beyond found and checked for your priority, ranked by fit, not prestige.">
          <PrimaryButton onClick={() => go("/opportunities")}>Explore opportunities</PrimaryButton>
        </NextStep>
      </div>
    </>
  )
}
