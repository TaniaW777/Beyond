"""Phase 2D — deterministic compatibility and confidence scoring.

compatibility_score: 0-100 computed ONLY over dimensions with known evidence
(UNKNOWN / NOT_APPLICABLE excluded from both numerator and denominator).
confidence_score: 0-100 share of total weight that was actually evaluable.
A fully-unknown opportunity scores (0, 0) — never a false positive.
"""
from __future__ import annotations

from ..schemas import (ActionabilityStatus, ClaimStatus, EligibilityStatus,
                       FundingFit, OpportunityMatch, ProfileAnalysis,
                       RequirementMatch, RequirementStatus, VerifiedOpportunity,
                       utcnow)
from .matcher import RequirementMatcher, _claim, _row
from ..schemas import ClaimCategory

# dimension weights (spec): total 100
WEIGHTS = {
    "degree_level": 20,
    "field": 20,
    "career_direction": 15,
    "citizenship_eligibility": 15,
    "funding": 15,
    "deadline": 5,
    "research": 5,
    "professional_experience": 5,
    "leadership_impact": 5,
    "graduation_timing": 0,          # eligibility-relevant modifier, not weighted
    "academic_requirements": 0,      # feeds eligibility, not the score
    "language_requirements": 0,      # eligibility-relevant when present
}

_STATUS_FRACTION = {
    RequirementStatus.SUPPORTED: 1.0,
    RequirementStatus.PARTIAL: 0.5,
    RequirementStatus.CONTRADICTED: 0.0,
    RequirementStatus.UNKNOWN: None,           # excluded from both sides
    RequirementStatus.NOT_APPLICABLE: None,    # excluded from both sides
}

# dimensions that participate in eligibility determination
_ELIGIBILITY_DIMS = {"citizenship_eligibility", "degree_level", "field",
                     "academic_requirements", "language_requirements"}


def score_dimensions(rows: list[RequirementMatch]) -> tuple[int, int, dict]:
    """Returns (compatibility, confidence, per-dimension fractions)."""
    num = den = 0.0
    known_weight = 0
    fracs = {}
    for r in rows:
        w = WEIGHTS.get(r.category, 0)
        if w == 0:
            continue
        frac = _STATUS_FRACTION[r.status]
        fracs[r.category] = frac
        if frac is None:
            continue
        num += frac * w
        den += w
        known_weight += w
    compatibility = round(100 * num / den) if den else 0
    confidence = known_weight  # weights total 100 -> already a percentage
    return compatibility, confidence, fracs


def funding_fit_of(rows: list[RequirementMatch], v: VerifiedOpportunity) -> FundingFit:
    frow = next((r for r in rows if r.category == "funding"), None)
    claim = _claim(v, ClaimCategory.FUNDING) or _claim(v, ClaimCategory.FUNDING_SCOPE)
    if claim is None:
        return FundingFit.NO_FUNDING_EVIDENCE
    if claim.status == ClaimStatus.CONFLICTING:
        return FundingFit.CONFLICTING_FUNDING
    val = ((claim.value or "") + " " + (claim.quote or "")).lower()
    if frow and frow.status == RequirementStatus.SUPPORTED and "full" in val:
        return FundingFit.FULLY_FUNDED_INDICATED
    if any(w in val for w in ("tuition", "stipend", "living", "travel", "accommodation")):
        return FundingFit.PARTIALLY_FUNDED_INDICATED
    if any(w in val for w in ("scholarship", "funding", "award")):
        return FundingFit.FUNDING_AVAILABLE_UNCLEAR
    return FundingFit.UNKNOWN


def eligibility_of(rows: list[RequirementMatch]) -> EligibilityStatus:
    elig_rows = [r for r in rows if r.category in _ELIGIBILITY_DIMS]
    if not elig_rows:
        return EligibilityStatus.UNKNOWN
    if any(r.status == RequirementStatus.CONTRADICTED for r in elig_rows):
        return EligibilityStatus.INELIGIBLE
    if all(r.status == RequirementStatus.SUPPORTED for r in elig_rows):
        return EligibilityStatus.ELIGIBLE
    if any(r.status == RequirementStatus.SUPPORTED for r in elig_rows):
        return EligibilityStatus.POTENTIALLY_ELIGIBLE
    return EligibilityStatus.UNKNOWN


def actionability_of(rows: list[RequirementMatch]) -> ActionabilityStatus:
    drow = next((r for r in rows if r.category == "deadline"), None)
    if drow is None:
        return ActionabilityStatus.UNKNOWN_TIMING
    if drow.status == RequirementStatus.SUPPORTED:
        return ActionabilityStatus.ACTIONABLE
    if drow.status == RequirementStatus.CONTRADICTED:
        return ActionabilityStatus.EXPIRED_PREP_TARGET
    if "conflict" in drow.explanation or "never silently resolved" in drow.explanation:
        return ActionabilityStatus.CONFLICTING_DATES
    return ActionabilityStatus.UNKNOWN_TIMING


def _explanations(rows, eligibility, compatibility, confidence, funding) -> OpportunityMatch:
    strengths, risks, unknowns, gaps = [], [], [], []
    for r in rows:
        if r.status == RequirementStatus.SUPPORTED:
            strengths.append(f"{r.category}: {r.explanation}")
        elif r.status == RequirementStatus.CONTRADICTED:
            risks.append(f"{r.category}: {r.explanation}")
        elif r.status == RequirementStatus.PARTIAL:
            gaps.append(f"{r.category}: {r.explanation}")
        elif r.status == RequirementStatus.UNKNOWN:
            unknowns.append(f"{r.category}: {r.explanation}")
    return strengths, risks, unknowns, gaps


class MatchingService:
    """Deterministic end-to-end: rows -> scores -> eligibility -> explanations."""

    def __init__(self, matcher: RequirementMatcher | None = None):
        self.matcher = matcher or RequirementMatcher()

    def match_one(self, profile: ProfileAnalysis, v: VerifiedOpportunity
                  ) -> OpportunityMatch:
        rows = self.matcher.match(profile, v)
        compatibility, confidence, _ = score_dimensions(rows)
        eligibility = eligibility_of(rows)
        actionability = actionability_of(rows)
        funding = funding_fit_of(rows, v)
        strengths, risks, unknowns, gaps = _explanations(
            rows, eligibility, compatibility, confidence, funding)
        reasons = [
            f"compatibility {compatibility}/100 over known evidence "
            f"(confidence {confidence}/100)",
            f"eligibility: {eligibility.value}",
            f"funding: {funding.value}",
            f"actionability: {actionability.value}",
        ]
        if eligibility == EligibilityStatus.POTENTIALLY_ELIGIBLE:
            reasons.append("eligible on current evidence but important "
                           "requirements remain unconfirmed")
        if confidence < 50:
            reasons.append("low evidence confidence — several dimensions unknown")
        return OpportunityMatch(
            candidate_id=v.candidate_id or v.candidate.candidate_id,
            opportunity_name=v.candidate.name,
            eligibility_status=eligibility,
            compatibility_score=compatibility,
            confidence_score=confidence,
            requirement_matches=rows,
            strengths=strengths, risks=risks, unknowns=unknowns, gaps=gaps,
            ranking_reasons=reasons,
            actionability_status=actionability,
            funding_fit=funding,
            overall_status=v.overall_status)
