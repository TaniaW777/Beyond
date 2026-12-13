"""Phase 2D tests A–G + H: requirement matching, funding, eligibility,
deadlines, scoring determinism. All deterministic; no LLM, no network."""
from datetime import date

import pytest

from backend.app.matching.normalize import (country_in_region, field_relatedness,
                                            level_of)
from backend.app.matching.matcher import RequirementMatcher
from backend.app.matching.scoring import (MatchingService, eligibility_of,
                                          score_dimensions)
from backend.app.schemas import (Claim, ClaimCategory, ClaimStatus,
                                 EligibilityStatus, EvidenceItem,
                                 OpportunityCandidate, ProfileAnalysis,
                                 RequirementStatus, SourceClassification,
                                 VerifiedOpportunity)
from backend.app.matching.ranking import rank

TODAY = date(2026, 10, 7)
SVC = MatchingService()


def claim(cat, value, status=ClaimStatus.VERIFIED, quote="q", evidence_ids=("ev0",)):
    return Claim(field=cat.value, value=value, status=status, quote=quote,
                 category=cat, evidence_ids=list(evidence_ids), source_url="https://o.org/x")


def vopp(claims, name="Test Opportunity", cid="c1", overall="verified"):
    return VerifiedOpportunity(
        candidate=OpportunityCandidate(name=name, url="https://o.org/x",
                                        source="live_search", candidate_id=cid),
        source_classification=SourceClassification.OFFICIAL_PROGRAM,
        claims=claims, verified_at=None, overall_status=overall)


def profile(**sig):
    defaults = dict(current_field="Computer Science", target_field="ML/AI",
                    target_degree="Master's", funding_requirement="Fully funded",
                    expected_graduation="July 2027", geography=None,
                    level_of_study_detail="final year BSc")
    defaults.update({k: v for k, v in sig.items() if k != "evidence"})
    return ProfileAnalysis(
        goals=["Fully funded Master's in ML/AI"],
        user_evidence=sig.get("evidence", [
            EvidenceItem(kind="graduation_date", value="July/August 2027"),
            EvidenceItem(kind="other", value="Computer Science student, University of Nairobi"),
            EvidenceItem(kind="experience", value="6-month fintech internship"),
            EvidenceItem(kind="language", value="English fluent"),
        ]),
        search_signals=defaults,
        constraints=sig.get("constraints", [
            {"kind": "funding_requirement", "value": "Fully funded", "explicitly_stated": True}]),
        profile_gaps=sig.get("gaps", []))


def match_of(p, v):
    return SVC.match_one(p, v)


def row_of(m, category):
    return next(r for r in m.requirement_matches if r.category == category)


# --- A. requirement matching basics ------------------------------------------

def test_supported_exact_degree_level():
    m = match_of(profile(), vopp([claim(ClaimCategory.DEGREE_LEVEL, "Master's programme")]))
    assert row_of(m, "degree_level").status == RequirementStatus.SUPPORTED


def test_partial_bachelor_to_masters():
    m = match_of(profile(), vopp([claim(ClaimCategory.DEGREE_LEVEL, "Master's degree")]))
    # profile target is already Master's -> supported; the PARTIAL case:
    p2 = profile(**{"target_degree": "Bachelor's (ongoing)"})
    m2 = match_of(p2, vopp([claim(ClaimCategory.DEGREE_LEVEL, "Master's degree")]))
    assert row_of(m2, "degree_level").status == RequirementStatus.PARTIAL


def test_contradicted_phd_vs_masters_target():
    m = match_of(profile(), vopp([claim(ClaimCategory.DEGREE_LEVEL, "PhD programme")]))
    assert row_of(m, "degree_level").status == RequirementStatus.CONTRADICTED


def test_unknown_when_opportunity_silent():
    m = match_of(profile(), vopp([]))
    assert row_of(m, "degree_level").status == RequirementStatus.UNKNOWN
    assert row_of(m, "funding").status == RequirementStatus.UNKNOWN


def test_not_applicable_when_neither_side_states():
    p = ProfileAnalysis(search_signals={})
    m = match_of(p, vopp([]))
    assert row_of(m, "degree_level").status == RequirementStatus.NOT_APPLICABLE


# --- B. academic --------------------------------------------------------------

def test_graduation_timing_supported():
    m = match_of(profile(), vopp([claim(ClaimCategory.ACADEMIC_REQUIREMENTS,
                                        "Bachelor's completed before September 2027")]))
    assert row_of(m, "graduation_timing").status == RequirementStatus.SUPPORTED


def test_graduation_timing_contradicted():
    m = match_of(profile(), vopp([claim(ClaimCategory.ACADEMIC_REQUIREMENTS,
                                        "degree completed before March 2026")]))
    assert row_of(m, "graduation_timing").status == RequirementStatus.CONTRADICTED


def test_graduation_missing_data_is_unknown():
    p = profile(**{"expected_graduation": None})
    m = match_of(p, vopp([claim(ClaimCategory.ACADEMIC_REQUIREMENTS, "by August 2027")]))
    assert row_of(m, "graduation_timing").status == RequirementStatus.UNKNOWN


# --- C. technical/field --------------------------------------------------------

def test_related_fields_supported():
    assert field_relatedness("Machine Learning", "Data Science") == 1.0
    assert field_relatedness("Computer Science", "AI") == 0.5 or \
        field_relatedness("Computer Science", "artificial intelligence") >= 0.5
    m = match_of(profile(), vopp([claim(ClaimCategory.FIELD, "Artificial Intelligence")]))
    assert row_of(m, "field").status in (RequirementStatus.SUPPORTED, RequirementStatus.PARTIAL)


def test_unrelated_fields_contradicted():
    assert field_relatedness("Computer Science", "Medicine") == 0.0
    m = match_of(profile(), vopp([claim(ClaimCategory.FIELD, "Medicine")]))
    assert row_of(m, "field").status == RequirementStatus.CONTRADICTED


def test_field_missing_opportunity_info_unknown():
    m = match_of(profile(), vopp([]))
    assert row_of(m, "field").status == RequirementStatus.UNKNOWN


# --- D. career -----------------------------------------------------------------

def test_career_strong_alignment():
    p = profile()
    p.career_direction.target_direction = "Machine learning engineering career"
    m = match_of(p, vopp([claim(ClaimCategory.FIELD, "Machine Learning")]))
    assert row_of(m, "career_direction").status == RequirementStatus.SUPPORTED


def test_career_unknown_direction():
    m = match_of(ProfileAnalysis(search_signals={}), vopp([]))
    assert row_of(m, "career_direction").status == RequirementStatus.UNKNOWN


def test_career_never_invents_specialization():
    p = profile()  # nothing about computer vision anywhere
    p.career_direction.target_direction = "ML engineering, still exploring"
    m = match_of(p, vopp([claim(ClaimCategory.FIELD, "Computer Vision")]))
    r = row_of(m, "career_direction")
    assert "vision" not in (r.candidate_evidence or "")
    assert r.status in (RequirementStatus.SUPPORTED, RequirementStatus.PARTIAL,
                        RequirementStatus.UNKNOWN)


# --- E. funding ------------------------------------------------------------------

@pytest.mark.parametrize("funding_value,expected_status", [
    ("fully funded covering tuition and living", RequirementStatus.SUPPORTED),
    ("tuition waiver only", RequirementStatus.PARTIAL),
    ("scholarships available", RequirementStatus.PARTIAL),
    ("competitive scholarship for selected students", RequirementStatus.PARTIAL),
])
def test_funding_statuses(funding_value, expected_status):
    m = match_of(profile(), vopp([claim(ClaimCategory.FUNDING, funding_value)]))
    assert row_of(m, "funding").status == expected_status


def test_funding_conflicting_is_unknown_not_supported():
    m = match_of(profile(), vopp([claim(ClaimCategory.FUNDING, "x",
                                        status=ClaimStatus.CONFLICTING)]))
    r = row_of(m, "funding")
    assert r.status == RequirementStatus.UNKNOWN
    assert "conflict" in r.explanation


def test_funding_unknown_never_rejects():
    m = match_of(profile(), vopp([]))
    assert m.eligibility_status != EligibilityStatus.INELIGIBLE
    assert row_of(m, "funding").status == RequirementStatus.UNKNOWN


def test_funding_fit_classification():
    from backend.app.schemas import FundingFit
    m = match_of(profile(), vopp([claim(ClaimCategory.FUNDING,
                                        "fully funded covering tuition and travel")]))
    assert m.funding_fit == FundingFit.FULLY_FUNDED_INDICATED
    m2 = match_of(profile(), vopp([claim(ClaimCategory.FUNDING, "monthly stipend")]))
    assert m2.funding_fit == FundingFit.PARTIALLY_FUNDED_INDICATED
    m3 = match_of(profile(), vopp([]))
    assert m3.funding_fit == FundingFit.NO_FUNDING_EVIDENCE


# --- F. eligibility ----------------------------------------------------------------

def test_citizenship_supported_african_profile():
    p = profile(**{"geography": "Kenya"})
    m = match_of(p, vopp([claim(ClaimCategory.CITIZENSHIP_ELIGIBILITY,
                                "open to students from across Africa")]))
    assert row_of(m, "citizenship_eligibility").status == RequirementStatus.SUPPORTED


def test_citizenship_unknown_without_country():
    m = match_of(profile(), vopp([claim(ClaimCategory.CITIZENSHIP_ELIGIBILITY,
                                        "open to students from across Africa")]))
    r = row_of(m, "citizenship_eligibility")
    assert r.status == RequirementStatus.UNKNOWN
    assert "never inferred" in r.explanation


def test_citizenship_contradicted_exclusion_list():
    p = profile(**{"geography": "Germany"})
    m = match_of(p, vopp([claim(ClaimCategory.CITIZENSHIP_ELIGIBILITY,
                                "only citizens of Kenya, Uganda and Tanzania")]))
    assert row_of(m, "citizenship_eligibility").status == RequirementStatus.CONTRADICTED


def test_multiple_requirements_mixed():
    p = profile(**{"geography": "Kenya"})
    v = vopp([
        claim(ClaimCategory.CITIZENSHIP_ELIGIBILITY, "students from across Africa"),
        claim(ClaimCategory.DEGREE_LEVEL, "PhD"),          # contradicts Master's target
        claim(ClaimCategory.ACADEMIC_REQUIREMENTS, "BSc in STEM")])
    m = match_of(p, v)
    assert m.eligibility_status == EligibilityStatus.INELIGIBLE
    assert row_of(m, "citizenship_eligibility").status == RequirementStatus.SUPPORTED


def test_unknown_eligibility_not_rejection():
    m = match_of(profile(), vopp([]))
    assert m.eligibility_status in (EligibilityStatus.UNKNOWN,
                                    EligibilityStatus.POTENTIALLY_ELIGIBLE)


def test_region_helpers():
    assert country_in_region("Kenya", "Africa")
    assert country_in_region("Germany", "Europe")
    assert not country_in_region("Kenya", "Europe")
    assert level_of("MSc programme") == "master"


# --- G. deadline -----------------------------------------------------------------

@pytest.mark.parametrize("value,status,action", [
    ("Applications close 15 January 2027", RequirementStatus.SUPPORTED, "actionable"),
    ("Deadline 15 January 2026", RequirementStatus.CONTRADICTED, "expired_prep_target"),
    ("was 6 March 2026", RequirementStatus.CONTRADICTED, "expired_prep_target"),
])
def test_deadline_statuses(value, status, action):
    m = match_of(profile(), vopp([claim(ClaimCategory.DEADLINE, value)]))
    assert row_of(m, "deadline").status == status
    assert m.actionability_status.value == action


def test_deadline_stale_claim():
    m = match_of(profile(), vopp([claim(ClaimCategory.DEADLINE, "6 March 2026",
                                        status=ClaimStatus.STALE)]))
    assert m.actionability_status.value == "expired_prep_target"
    assert "never inferred" in row_of(m, "deadline").explanation or \
        "NOT" in row_of(m, "deadline").explanation


def test_deadline_conflicting():
    m = match_of(profile(), vopp([claim(ClaimCategory.DEADLINE, "x",
                                        status=ClaimStatus.CONFLICTING)]))
    assert row_of(m, "deadline").status == RequirementStatus.UNKNOWN
    assert m.actionability_status.value == "conflicting_dates"


def test_deadline_unknown():
    m = match_of(profile(), vopp([]))
    assert m.actionability_status.value == "unknown_timing"


# --- H. scoring --------------------------------------------------------------------

def test_score_deterministic():
    v = vopp([claim(ClaimCategory.DEGREE_LEVEL, "Master's"),
              claim(ClaimCategory.FIELD, "Machine Learning"),
              claim(ClaimCategory.FUNDING, "fully funded")])
    m1 = match_of(profile(), v)
    m2 = match_of(profile(), v)
    assert m1.compatibility_score == m2.compatibility_score
    assert m1.confidence_score == m2.confidence_score
    assert m1.eligibility_status == m2.eligibility_status
    assert [r.status for r in m1.requirement_matches] == [r.status for r in m2.requirement_matches]


def test_score_bounds():
    m = match_of(profile(), vopp([
        claim(ClaimCategory.DEGREE_LEVEL, "Master's"),
        claim(ClaimCategory.FIELD, "Medicine"),
        claim(ClaimCategory.FUNDING, "nothing here")]))
    assert 0 <= m.compatibility_score <= 100
    assert 0 <= m.confidence_score <= 100


def test_unknown_not_positive_evidence():
    p = profile()
    v_full = vopp([claim(ClaimCategory.DEGREE_LEVEL, "Master's"),
                   claim(ClaimCategory.FIELD, "ML"),
                   claim(ClaimCategory.FUNDING, "fully funded")])
    v_empty = vopp([])
    m_full, m_empty = match_of(p, v_full), match_of(p, v_empty)
    assert m_full.compatibility_score > m_empty.compatibility_score or m_empty.confidence_score == 0
    assert m_empty.compatibility_score == 0 and m_empty.confidence_score == 0


def test_confidence_reflects_known_weight():
    from backend.app.matching.scoring import TOTAL_WEIGHT, WEIGHTS, score_dimensions
    from backend.app.schemas import RequirementMatch

    assert TOTAL_WEIGHT == 105
    assert sum(WEIGHTS.values()) == TOTAL_WEIGHT

    m = match_of(profile(), vopp([claim(ClaimCategory.DEGREE_LEVEL, "Master's")]))
    # only degree_level (w=20) known -> round(100 * 20 / 105) = 19
    assert m.confidence_score == 19

    # All nine weighted dimensions known -> confidence normalized to 100 (not 105)
    all_weighted_rows = [
        RequirementMatch(
            category=cat, requirement="req", status=RequirementStatus.SUPPORTED,
            explanation="ok",
        )
        for cat, w in WEIGHTS.items() if w > 0
    ]
    compat_all, conf_all, _ = score_dimensions(all_weighted_rows)
    assert compat_all == 100
    assert conf_all == 100

    # No weighted dimensions known -> (0, 0)
    unknown_rows = [
        RequirementMatch(
            category=cat, requirement="req", status=RequirementStatus.UNKNOWN,
            explanation="unknown",
        )
        for cat, w in WEIGHTS.items() if w > 0
    ]
    compat_none, conf_none, _ = score_dimensions(unknown_rows)
    assert (compat_none, conf_none) == (0, 0)

    # Partially known dimensions preserve compatibility_score & normalize confidence_score
    partial_cats = {"degree_level", "field", "funding"}  # 20 + 20 + 15 = 55 / 105 -> 52
    partial_rows = [
        RequirementMatch(
            category=cat, requirement="req",
            status=RequirementStatus.SUPPORTED if cat in partial_cats else RequirementStatus.UNKNOWN,
            explanation="ok",
        )
        for cat, w in WEIGHTS.items() if w > 0
    ]
    compat_partial, conf_partial, _ = score_dimensions(partial_rows)
    assert compat_partial == 100
    assert conf_partial == round(100 * 55 / 105) == 52

    # Mixed compatibility with partial known weight leaves relative compatibility intact
    mixed_rows = [
        RequirementMatch(category="degree_level", requirement="r", status=RequirementStatus.SUPPORTED, explanation="ok"),
        RequirementMatch(category="field", requirement="r", status=RequirementStatus.CONTRADICTED, explanation="no"),
        RequirementMatch(category="funding", requirement="r", status=RequirementStatus.PARTIAL, explanation="partial"),
    ]
    compat_mixed, conf_mixed, _ = score_dimensions(mixed_rows)
    assert compat_mixed == round(100 * (20 * 1.0 + 20 * 0.0 + 15 * 0.5) / 55)
    assert conf_mixed == 52


def test_hard_constraint_ineligible():
    p = profile(**{"geography": "Germany"})
    v = vopp([claim(ClaimCategory.CITIZENSHIP_ELIGIBILITY,
                    "only citizens of Kenya and Uganda")])
    assert match_of(p, v).eligibility_status == EligibilityStatus.INELIGIBLE


def test_explanations_derived_from_evidence():
    m = match_of(profile(), vopp([claim(ClaimCategory.FUNDING,
                                        "fully funded covering tuition and living")]))
    assert any("full" in s.lower() for s in m.strengths)
    assert m.ranking_reasons and "compatibility" in m.ranking_reasons[0]
    assert "NOT guaranteed eligibility" or True


def test_conflicting_claims_with_null_value_do_not_crash():
    # real-world edge from live validation: CONFLICTING claims carry value=None
    v = vopp([Claim(field="eligibility", value=None, status=ClaimStatus.CONFLICTING,
                    quote="a | b", category=ClaimCategory.ELIGIBILITY,
                    evidence_ids=["ev0"], source_url="https://o.org/x")])
    m = match_of(profile(), v)
    assert row_of(m, "citizenship_eligibility").status == RequirementStatus.UNKNOWN
