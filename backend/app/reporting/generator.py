"""Phase 2E — Opportunity Report generator.

Pure reporting/synthesis: consumes ProfileAnalysis (2A), VerifiedOpportunity
(2C) and OpportunityMatch (2D) and renders a report. Every factual field is
copied or deterministically derived from those inputs — no LLM, no web, no
re-verification, no re-ranking, no invented facts. Unknown stays unknown;
stale stays stale; conflicting stays conflicting.
"""
from __future__ import annotations

from ..schemas import (ActionabilityStatus, Claim, ClaimCategory, ClaimStatus,
                       EligibilityStatus, FundingFit, OpportunityMatch,
                       OpportunityReport, ProfileAnalysis, ReportDeadline,
                       ReportEntry, ReportFunding, ReportOverview,
                       ReportStrategy, VerifiedOpportunity, utcnow)

_CATEGORY_LABEL = {
    "degree_level": "degree level",
    "field": "field of study",
    "career_direction": "career direction",
    "citizenship_eligibility": "eligibility scope",
    "funding": "funding coverage",
    "deadline": "application timing",
    "research": "research experience",
    "professional_experience": "professional experience",
    "leadership_impact": "leadership and impact",
    "graduation_timing": "graduation timing",
    "academic_requirements": "academic background",
    "language_requirements": "language readiness",
}


def _claim(v: VerifiedOpportunity, *cats: ClaimCategory) -> Claim | None:
    for cat in cats:
        for c in v.claims:
            if (c.category or ClaimCategory(c.field)) == cat:
                return c
    return None


def _funding(m: OpportunityMatch, v: VerifiedOpportunity) -> ReportFunding:
    fit = m.funding_fit
    claim = _claim(v, ClaimCategory.FUNDING, ClaimCategory.FUNDING_SCOPE)
    if fit == FundingFit.FULLY_FUNDED_INDICATED:
        status = "verified" if claim and claim.status == ClaimStatus.VERIFIED else "unverified"
        statement = ("Verified evidence indicates full funding"
                     + (f": \"{claim.value}\"" if claim and claim.value else "."))
        return ReportFunding(fit=fit.value, statement=statement,
                             verified_quote=claim.quote if status == "verified" else None,
                             status=status)
    if fit == FundingFit.PARTIALLY_FUNDED_INDICATED:
        status = "verified" if claim and claim.status == ClaimStatus.VERIFIED else "unverified"
        return ReportFunding(fit=fit.value,
                             statement=("Evidence indicates partial funding components"
                                        + (f": \"{claim.value}\"" if claim and claim.value
                                           else ".")
                                        + " — exact coverage requires confirmation."),
                             verified_quote=claim.quote if status == "verified" else None,
                             status=status)
    if fit == FundingFit.CONFLICTING_FUNDING:
        return ReportFunding(fit=fit.value,
                             statement="Funding information is conflicting across the "
                                       "available evidence.",
                             status="conflicting")
    if fit == FundingFit.NO_FUNDING_EVIDENCE:
        return ReportFunding(fit=fit.value,
                             statement="No funding evidence was found for this "
                                       "opportunity.",
                             status="unknown")
    return ReportFunding(fit=fit.value,
                         statement="Funding could not be verified from the available "
                                   "evidence.",
                         status="unknown")


def _deadline(m: OpportunityMatch, v: VerifiedOpportunity) -> ReportDeadline:
    claim = _claim(v, ClaimCategory.DEADLINE)
    if claim is None or claim.status == ClaimStatus.NOT_FOUND:
        return ReportDeadline(value=None, status="unknown",
                              note="Deadline not verified.")
    if claim.status == ClaimStatus.CONFLICTING:
        return ReportDeadline(value=None, status="conflicting",
                              note="Deadline evidence conflicts between sources; no "
                                   "single date is endorsed.")
    if m.actionability_status == ActionabilityStatus.EXPIRED_PREP_TARGET:
        return ReportDeadline(value=claim.value, status="stale",
                              note=(f"The verified deadline ({claim.value}) belongs to "
                                     "a past application cycle. No future deadline was "
                                     "inferred; watch for the next cycle's official "
                                     "announcement."))
    if m.actionability_status == ActionabilityStatus.ACTIONABLE:
        return ReportDeadline(value=claim.value, status="current",
                              note="Verified deadline is ahead; opportunity is "
                                   "actionable now.")
    return ReportDeadline(value=claim.value, status="unknown",
                          note="A deadline is reported but could not be established "
                               "as an exact current date.")


def _rationale(m: OpportunityMatch) -> str:
    supported = [r for r in m.requirement_matches
                 if r.status.value == "supported"][:3]
    parts = [f"your {_CATEGORY_LABEL.get(r.category, r.category)} aligns with the "
             f"opportunity ({r.explanation.split(';')[0].lower().strip()})"
             for r in supported]
    lead = ("Strong fit because " if m.compatibility_score >= 70
            else "Possible fit because " if m.compatibility_score >= 40
            else "Weak current fit: ")
    base = lead + ("; ".join(parts) if parts else
                   "no positively matched dimensions are currently established from "
                   "the available evidence")
    if m.confidence_score < 50:
        base += ". Confidence is limited — several important requirements remain "
        base += "unverified."
    if m.actionability_status == ActionabilityStatus.EXPIRED_PREP_TARGET:
        base += " The currently known deadline is for a past cycle, so this is a "
        base += "future-cycle preparation target rather than an immediate application."
    return base


_PRIORITY_LABEL = {
    (EligibilityStatus.ELIGIBLE, ActionabilityStatus.ACTIONABLE):
        "high-priority (apply-ready)",
    (EligibilityStatus.POTENTIALLY_ELIGIBLE, ActionabilityStatus.ACTIONABLE):
        "high-priority (verify eligibility before applying)",
    (EligibilityStatus.ELIGIBLE, ActionabilityStatus.EXPIRED_PREP_TARGET):
        "future-cycle preparation target",
    (EligibilityStatus.POTENTIALLY_ELIGIBLE, ActionabilityStatus.EXPIRED_PREP_TARGET):
        "future-cycle preparation target (verify eligibility)",
    (EligibilityStatus.INELIGIBLE, ActionabilityStatus.ACTIONABLE):
        "evidence suggests ineligibility — confirm before investing time",
}


def _strategy(m: OpportunityMatch, v: VerifiedOpportunity,
              p: ProfileAnalysis) -> ReportStrategy:
    emphasize, prepare, verify = [], [], []
    for r in m.requirement_matches:
        label = _CATEGORY_LABEL.get(r.category, r.category)
        if r.status.value == "supported" and r.candidate_evidence:
            emphasize.append(f"your {label} strength: {r.candidate_evidence[:120]}")
        elif r.status.value == "partial":
            prepare.append(f"strengthen the partial match on {label} "
                           f"({r.explanation[:100]})")
        elif r.status.value == "unknown":
            verify.append(f"{label} is unverified for this opportunity — "
                          f"{r.explanation[:100]}")
        elif r.status.value == "contradicted" and r.category != "deadline":
            verify.append(f"{label} appears contradicted — confirm the official "
                          f"rules before applying ({r.explanation[:80]})")
    # generic-but-honest preparation advice (advice, not verified requirements)
    if not any("CV" in x or "documents" in x for x in prepare):
        prepare.append("standard application materials (CV, transcripts, statement) "
                       "as with any application — the opportunity's exact document "
                       "list is not verified here")
    if m.actionability_status == ActionabilityStatus.EXPIRED_PREP_TARGET:
        verify.append("the next application cycle's official announcement")
    return ReportStrategy(emphasize=emphasize[:4], prepare=prepare[:4], verify=verify[:5])


def _entry(rank: int, m: OpportunityMatch, v: VerifiedOpportunity,
           p: ProfileAnalysis) -> ReportEntry:
    notes = []
    conflicts = set(v.conflicts) | {c.field for c in v.claims
                                    if c.status == ClaimStatus.CONFLICTING}
    stale = set(v.stale_claims) | {c.field for c in v.claims
                                   if c.status == ClaimStatus.STALE}
    notes += [f"conflicting: {c}" for c in sorted(conflicts)]
    notes += [f"stale: {c}" for c in sorted(stale)]
    notes += [f"unresolved (looked for, not found): {u}" for u in v.unresolved]
    return ReportEntry(
        rank=rank,
        candidate_id=m.candidate_id,
        name=m.opportunity_name or v.candidate.name,
        organization=v.candidate.organization,
        source_url=v.source_url or v.candidate.url,
        priority_label=_PRIORITY_LABEL.get(
            (m.eligibility_status, m.actionability_status),
            f"{m.eligibility_status.value} / {m.actionability_status.value}"),
        compatibility_score=m.compatibility_score,
        confidence_score=m.confidence_score,
        eligibility_status=m.eligibility_status.value,
        actionability_status=m.actionability_status.value,
        rationale=_rationale(m),
        strengths=m.strengths, gaps=m.gaps, risks=m.risks, unknowns=m.unknowns,
        funding=_funding(m, v),
        deadline=_deadline(m, v),
        strategy=_strategy(m, v, p),
        evidence_ids=sorted({e for r in m.requirement_matches for e in r.evidence_ids}),
        epistemic_notes=notes)


class ReportGenerator:
    """Deterministic: identical inputs produce an identical report (except
    generated_at). Ranking is taken from the supplied ordered matches."""

    def generate(self, profile: ProfileAnalysis,
                 matches: list[OpportunityMatch],
                 verified: list[VerifiedOpportunity]) -> OpportunityReport:
        by_id = {v.candidate_id or v.candidate.candidate_id: v for v in verified}
        entries = []
        for i, m in enumerate(matches, start=1):
            v = by_id.get(m.candidate_id)
            if v is None:
                continue                     # match without verified data: skip, never guess
            entries.append(_entry(i, m, v, profile))
        limitations = [
            "Fit scores are evidence-based estimates based on information available "
            "at generation time; they are not guarantees of eligibility or funding.",
            "Unknown fields were not inferred: verify eligibility scope, deadlines, "
            "and funding coverage on official pages before applying.",
        ]
        if any(e.deadline.status == "stale" for e in entries):
            limitations.append("Some deadlines belong to past cycles; no future "
                               "dates were inferred.")
        overview = ReportOverview(
            title="Beyond — Strategic Opportunity Report",
            n_opportunities=len(entries),
            profile_summary=profile.profile_snapshot or profile.narrative_summary[:300],
            limitations=limitations)
        return OpportunityReport(overview=overview, entries=entries,
                                 generated_at=utcnow())
