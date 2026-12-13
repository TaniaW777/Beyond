"""Phase 2E — Opportunity Report generator.

Pure reporting/synthesis: consumes ProfileAnalysis (2A), VerifiedOpportunity
(2C) and OpportunityMatch (2D) and renders a report. Every factual field is
copied or deterministically derived from those inputs — no LLM, no web, no
re-verification, no re-ranking, no invented facts. Unknown stays unknown;
stale stays stale; conflicting stays conflicting.
"""
from __future__ import annotations

from ..matching.scoring import is_strong_target
from ..schemas import (ActionabilityStatus, Claim, ClaimCategory, ClaimStatus,
                       EligibilityStatus, FundingFit, OpportunityMatch,
                       OpportunityReport, ProfileAnalysis, ReportDeadline,
                       ReportEntry, ReportFunding, ReportOverview,
                       ReportStrategy, RequirementStatus, VerifiedOpportunity, utcnow)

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
    "objective_alignment": "goal",
}


def _claim(v: VerifiedOpportunity, *cats: ClaimCategory) -> Claim | None:
    for cat in cats:
        for c in v.claims:
            ccat = c.category
            if ccat is None:
                try:
                    ccat = ClaimCategory(c.field)
                except ValueError:
                    continue
            if ccat == cat:
                return c
    return None


def _funding(m: OpportunityMatch, v: VerifiedOpportunity) -> ReportFunding:
    fit = m.funding_fit
    frow = next((r for r in m.requirement_matches if r.category == "funding"), None)
    if frow and frow.status == RequirementStatus.NOT_APPLICABLE:
        return ReportFunding(fit=FundingFit.UNKNOWN.value,
                             statement="Funding coverage is not applicable to employment/"
                                       "internship opportunities — compensation applies.",
                             status="unknown")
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
    # The verdict is the priority label (strong / moderate / weak); the rationale
    # only explains it, so it never claims "strong" on its own (DQ5/DQ7 wording).
    lead = "Fits because " if m.compatibility_score >= 40 else "Weak current fit: "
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


MINIMUM_FIT_COMPATIBILITY = 40
MINIMUM_FIT_CONFIDENCE = 20


def _is_wrong_type(m: OpportunityMatch) -> bool:
    return any(r.category == "objective_alignment" and r.status == RequirementStatus.CONTRADICTED
               for r in m.requirement_matches)


def _priority_label(m: OpportunityMatch) -> str:
    if _is_wrong_type(m):
        return "excluded (wrong opportunity type)"
    if m.eligibility_status == EligibilityStatus.INELIGIBLE:
        return "evidence suggests ineligibility — confirm before investing time"

    has_supported = any(r.status == RequirementStatus.SUPPORTED for r in m.requirement_matches)

    is_strong = is_strong_target(
        compatibility_score=m.compatibility_score,
        confidence_score=m.confidence_score,
        has_supported=has_supported,
        eligibility=m.eligibility_status.value,
        alignment_contradicted=_is_wrong_type(m),
    )

    is_moderate = (
        m.compatibility_score >= 40
        and m.eligibility_status in (EligibilityStatus.ELIGIBLE, EligibilityStatus.POTENTIALLY_ELIGIBLE)
    )

    if m.compatibility_score == 0 or not has_supported or m.compatibility_score < 40 or m.confidence_score < 20:
        return "weak match — not a recommended target"

    if is_strong:
        if m.actionability_status == ActionabilityStatus.ACTIONABLE:
            if m.eligibility_status == EligibilityStatus.ELIGIBLE:
                return "high-priority (apply-ready)"
            return "high-priority (verify eligibility before applying)"
        if m.actionability_status == ActionabilityStatus.EXPIRED_PREP_TARGET:
            if m.eligibility_status == EligibilityStatus.ELIGIBLE:
                return "future-cycle preparation target"
            return "future-cycle preparation target (verify eligibility)"
        return f"strong fit — {m.actionability_status.value}"

    if is_moderate:
        if m.actionability_status == ActionabilityStatus.ACTIONABLE:
            return "medium-priority (moderate fit)"
        if m.actionability_status == ActionabilityStatus.EXPIRED_PREP_TARGET:
            return "future-cycle preparation target (moderate fit)"
        return f"moderate fit — {m.actionability_status.value}"

    return "weak match — not a recommended target"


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
           p: ProfileAnalysis, query_indices: list[int]) -> ReportEntry:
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
        priority_label=_priority_label(m),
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
        epistemic_notes=notes,
        objective_ids=getattr(m, "objective_ids", []),
        origin=(v.candidate.source
                if "source" in v.candidate.model_fields_set else None),
        query_themes=list(v.candidate.found_in_queries),
        query_indices=query_indices)


class ReportGenerator:
    """Deterministic: identical inputs produce an identical report (except
    generated_at). Ranking is taken from the supplied ordered matches."""

    def generate(self, profile: ProfileAnalysis,
                 matches: list[OpportunityMatch],
                 verified: list[VerifiedOpportunity],
                 filter_below_threshold: bool = False,
                 discovery: dict | None = None) -> OpportunityReport:
        by_id = {v.candidate_id or v.candidate.candidate_id: v for v in verified}

        # Exclude wrong-type opportunities completely (Q4: EXCLUDE)
        valid_matches = [m for m in matches if not _is_wrong_type(m)]

        # Check for qualifying opportunities (fit threshold)
        qualifying = [m for m in valid_matches
                      if m.compatibility_score >= MINIMUM_FIT_COMPATIBILITY
                      and m.eligibility_status != EligibilityStatus.INELIGIBLE]

        # Determine which matches to include in report entries:
        if filter_below_threshold:
            candidate_matches = qualifying
        else:
            candidate_matches = valid_matches

        query_runs = discovery.get("query_runs") if isinstance(discovery, dict) else None
        indices_by_theme: dict[str, set[int]] = {}
        if isinstance(query_runs, list):
            for query_run in query_runs:
                if not isinstance(query_run, dict):
                    continue
                theme = query_run.get("theme")
                query_index = query_run.get("query_index")
                if isinstance(theme, str) and type(query_index) is int:
                    indices_by_theme.setdefault(theme, set()).add(query_index)

        entries = []
        for i, m in enumerate(candidate_matches, start=1):
            v = by_id.get(m.candidate_id)
            if v is None:
                continue                     # match without verified data: skip, never guess
            query_indices = sorted({
                query_index
                for theme in v.candidate.found_in_queries
                for query_index in indices_by_theme.get(theme, set())
            })
            entries.append(_entry(i, m, v, profile, query_indices))

        provenance_available = (
            isinstance(discovery, dict) and discovery.get("provenance_version") == 1
        )
        discovery_complete = (
            discovery.get("complete") if provenance_available else None
        )
        failed_query_indices = (
            list(discovery.get("failed_query_indices") or [])
            if provenance_available else None
        )
        failed_query_categories = (
            list(discovery.get("failed_query_categories") or [])
            if provenance_available else None
        )
        unresolved_objective_ids = None
        if provenance_available:
            unresolved_value = discovery.get("unresolved_objective_ids")
            if isinstance(unresolved_value, list):
                unresolved_objective_ids = unresolved_value
        fallback_used = (
            discovery.get("fallback_used") if provenance_available else None
        )
        excluded_wrong_type = None
        if isinstance(discovery, dict):
            if type(discovery.get("excluded_wrong_type")) is int:
                excluded_wrong_type = discovery["excluded_wrong_type"]
            else:
                selection_statistics = discovery.get("selection_statistics")
                if isinstance(selection_statistics, dict) and type(
                    selection_statistics.get("excluded_wrong_type")
                ) is int:
                    excluded_wrong_type = selection_statistics["excluded_wrong_type"]

        limitations = [
            "Fit scores are evidence-based estimates based on information available "
            "at generation time; they are not guarantees of eligibility or funding.",
            "Unknown fields were not inferred: verify eligibility scope, deadlines, "
            "and funding coverage on official pages before applying.",
        ]
        if not entries:
            limitations.append("No opportunities in this run met the minimum compatibility threshold for your stated objectives.")
        if any(e.deadline.status == "stale" for e in entries):
            limitations.append("Some deadlines belong to past cycles; no future "
                               "dates were inferred.")
        if not provenance_available:
            limitations.append(
                "Discovery provenance is unavailable; search completeness could not "
                "be established."
            )
        elif discovery_complete is not True:
            limitations.append(
                "Discovery was incomplete or could not be confirmed complete; "
                "these results may not cover all opportunities."
            )
        if fallback_used is True:
            limitations.append(
                "A curated fallback was used; those leads are not live-search results."
            )
        if failed_query_categories:
            limitations.append(
                "Some discovery queries failed ("
                + ", ".join(sorted(set(failed_query_categories)))
                + "); results may be incomplete."
            )
        if unresolved_objective_ids:
            limitations.append(
                "No candidates were associated with objective IDs: "
                + ", ".join(unresolved_objective_ids)
                + "."
            )
        elif provenance_available and unresolved_objective_ids is None:
            limitations.append(
                "Some discovery candidates could not be attributed to individual objectives."
            )
        if excluded_wrong_type:
            limitations.append(
                f"{excluded_wrong_type} wrong-type candidate(s) were excluded from "
                "verification."
            )
        overview = ReportOverview(
            title="Beyond — Strategic Opportunity Report",
            n_opportunities=len(entries),
            profile_summary=profile.profile_snapshot or profile.narrative_summary[:300],
            generation_status=(
                "complete"
                if provenance_available and discovery_complete is True
                else "partial"
            ),
            limitations=limitations,
            discovery_metadata_available=provenance_available,
            discovery_status=(
                discovery.get("status") if isinstance(discovery, dict) else None
            ),
            discovery_complete=discovery_complete,
            fallback_used=fallback_used,
            failed_query_indices=failed_query_indices,
            failed_query_categories=failed_query_categories,
            unresolved_objective_ids=unresolved_objective_ids,
            excluded_wrong_type=excluded_wrong_type)
        return OpportunityReport(overview=overview, entries=entries,
                                 generated_at=utcnow())
