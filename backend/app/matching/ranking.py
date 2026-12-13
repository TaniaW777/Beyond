"""Phase 2D — ranking.

Order (deterministic, fit-based; prestige/search-position never enter the key):
1. eligibility viability      (potentially_eligible ranks between eligible and the rest)
2. actionability              (actionable > unknown > conflicting > expired-prep-target)
3. compatibility score
4. funding fit               (when the profile requires funding)
5. career alignment          (from requirement rows)
6. confidence
7. stable tie-break           (candidate_id) — guarantees stable ordering for ties
"""
from __future__ import annotations

from ..schemas import (ActionabilityStatus, EligibilityStatus, FundingFit,
                       OpportunityMatch, ProfileAnalysis, RequirementStatus)

_ELIG_RANK = {EligibilityStatus.ELIGIBLE: 3,
              EligibilityStatus.POTENTIALLY_ELIGIBLE: 2,
              EligibilityStatus.UNKNOWN: 1,
              EligibilityStatus.INELIGIBLE: 0}

_ACTION_RANK = {ActionabilityStatus.ACTIONABLE: 3,
                ActionabilityStatus.UNKNOWN_TIMING: 2,
                ActionabilityStatus.CONFLICTING_DATES: 1,
                ActionabilityStatus.EXPIRED_PREP_TARGET: 0}

_FUNDING_RANK = {FundingFit.FULLY_FUNDED_INDICATED: 5,
                 FundingFit.PARTIALLY_FUNDED_INDICATED: 4,
                 FundingFit.FUNDING_AVAILABLE_UNCLEAR: 3,
                 FundingFit.UNKNOWN: 2,
                 FundingFit.NO_FUNDING_EVIDENCE: 1,
                 FundingFit.CONFLICTING_FUNDING: 1}


def _career_alignment(m: OpportunityMatch) -> int:
    row = next((r for r in m.requirement_matches if r.category == "career_direction"), None)
    if row is None:
        return 0
    return {RequirementStatus.SUPPORTED: 2,
            RequirementStatus.PARTIAL: 1}.get(row.status, 0)


def _profile_requires_funding(profile: ProfileAnalysis) -> bool:
    return any(c.kind.value == "funding_requirement" and c.explicitly_stated
               for c in profile.constraints)


def _is_wrong_type(m: OpportunityMatch) -> bool:
    return any(r.category == "objective_alignment" and r.status == RequirementStatus.CONTRADICTED
               for r in m.requirement_matches)


def rank_key(m: OpportunityMatch, profile: ProfileAnalysis):
    has_fit = 1 if (m.compatibility_score > 0 and not _is_wrong_type(m)) else 0
    return (
        has_fit,
        _ELIG_RANK[m.eligibility_status],
        _ACTION_RANK[m.actionability_status],
        m.compatibility_score,
        _FUNDING_RANK[m.funding_fit] if _profile_requires_funding(profile) else 0,
        _career_alignment(m),
        m.confidence_score,
        m.candidate_id or m.opportunity_name,   # stable tie-break
    )


def rank(matches: list[OpportunityMatch], profile: ProfileAnalysis
         ) -> list[OpportunityMatch]:
    return sorted(matches, key=lambda m: rank_key(m, profile), reverse=True)
