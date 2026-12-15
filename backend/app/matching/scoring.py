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
from .normalize import _UNFUNDED_EVIDENCE_RE
from ..schemas import ClaimCategory

# relative dimension weights (preserved intact; normalized over TOTAL_WEIGHT = 105)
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
    "objective_alignment": 0,        # feeds eligibility and wrong-type exclusion
}
TOTAL_WEIGHT = sum(WEIGHTS.values())

_STATUS_FRACTION = {
    RequirementStatus.SUPPORTED: 1.0,
    RequirementStatus.PARTIAL: 0.5,
    RequirementStatus.CONTRADICTED: 0.0,
    RequirementStatus.UNKNOWN: None,           # excluded from both sides
    RequirementStatus.NOT_APPLICABLE: None,    # excluded from both sides
}

# dimensions that participate in eligibility determination
_ELIGIBILITY_DIMS = {"citizenship_eligibility", "degree_level", "field",
                     "academic_requirements", "language_requirements",
                     "objective_alignment"}

# DQ5 Q5 (approved): a strong target needs both fit floors.
STRONG_FIT_COMPATIBILITY = 50
STRONG_FIT_CONFIDENCE = 40


def is_strong_target(*, compatibility_score: int, confidence_score: int,
                     has_supported: bool, eligibility: str,
                     alignment_contradicted: bool = False) -> bool:
    """Shared DQ5 strong-target policy: alignment not contradicted, eligibility
    not ineligible, at least one SUPPORTED dimension, compatibility >= 50 and
    confidence >= 40. Used by both report labels and action-plan eligibility.
    `eligibility` is the serialized status string, so it works for matches and
    for report entries without duplicating the thresholds in either module."""
    return (
        not alignment_contradicted
        and eligibility in ("eligible", "potentially_eligible")
        and has_supported
        and compatibility_score >= STRONG_FIT_COMPATIBILITY
        and confidence_score >= STRONG_FIT_CONFIDENCE
    )


def score_dimensions(rows: list[RequirementMatch]) -> tuple[int, int, dict]:
    """Returns (compatibility, confidence, per-dimension fractions)."""
    # Contradicted objective alignment (wrong opportunity type) forces zero compatibility
    if any(r.category == "objective_alignment" and r.status == RequirementStatus.CONTRADICTED
           for r in rows):
        known_w = sum(WEIGHTS.get(r.category, 0) for r in rows
                      if _STATUS_FRACTION.get(r.status) is not None)
        fracs = {r.category: _STATUS_FRACTION.get(r.status) for r in rows
                 if WEIGHTS.get(r.category, 0) > 0}
        return 0, (round(100 * known_w / TOTAL_WEIGHT) if TOTAL_WEIGHT else 0), fracs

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
    confidence = round(100 * known_weight / TOTAL_WEIGHT) if TOTAL_WEIGHT else 0
    return compatibility, confidence, fracs


def funding_fit_of(rows: list[RequirementMatch], v: VerifiedOpportunity) -> FundingFit:
    frow = next((r for r in rows if r.category == "funding"), None)
    if frow and frow.status == RequirementStatus.NOT_APPLICABLE:
        return FundingFit.UNKNOWN
    claim = _claim(v, ClaimCategory.FUNDING) or _claim(v, ClaimCategory.FUNDING_SCOPE)
    if claim is None:
        return FundingFit.NO_FUNDING_EVIDENCE
    if claim.status == ClaimStatus.CONFLICTING:
        return FundingFit.CONFLICTING_FUNDING
    val = ((claim.value or "") + " " + (claim.quote or "")).lower()
    if frow and frow.status == RequirementStatus.SUPPORTED and "full" in val:
        return FundingFit.FULLY_FUNDED_INDICATED
    if _UNFUNDED_EVIDENCE_RE.search(val):
        return FundingFit.NO_FUNDING_EVIDENCE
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
        obj_row = next((r for r in rows if r.category == "objective_alignment"), None)
        obj_ids = list(obj_row.evidence_ids) if obj_row and obj_row.evidence_ids else []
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
            overall_status=v.overall_status,
            objective_ids=obj_ids)
