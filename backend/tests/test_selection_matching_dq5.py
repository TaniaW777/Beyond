"""Batch 3 (DQ5) Unit Tests: Type-Aware Selection, Objective Alignment & Honest Fit Scoring.

Covers all 12 required scenarios:
1. Internship objective excludes scholarship-only candidates.
2. Scholarship objective excludes unrelated jobs.
3. Correct opportunity type with matching field receives appropriate alignment.
4. Correct type but incompatible academic level is not ranked highly.
5. Multiple objectives preserve individual alignment.
6. Candidate satisfying multiple compatible objectives without duplicate reporting.
7. Wrong-type candidates never reach actionable recommendations.
8. Zero-fit candidates never receive rank 1.
9. Missing compatibility evidence does not produce a high-priority label.
10. Opportunities below minimum fit threshold excluded from actionable reporting.
11. No qualifying opportunities produces an honest empty/limited recommendation state.
12. Existing behavior unrelated to DQ5 remains unchanged.
"""
from datetime import date
import pytest

from backend.app.discovery.selection import (
    Selection,
    relevance_hits,
    select_for_verification,
)
from backend.app.matching.matcher import RequirementMatcher
from backend.app.matching.normalize import (
    COMPATIBLE_TYPES,
    infer_opportunity_type,
    is_type_compatible,
    is_wrong_type,
)
from backend.app.matching.ranking import rank
from backend.app.matching.scoring import (
    MatchingService,
    eligibility_of,
    is_strong_target,
    score_dimensions,
)
from backend.app.reporting.generator import (
    MINIMUM_FIT_COMPATIBILITY,
    ReportGenerator,
)
from backend.app.schemas import (
    ActionabilityStatus,
    Claim,
    ClaimCategory,
    ClaimStatus,
    EligibilityStatus,
    EvidenceItem,
    FundingFit,
    Objective,
    OpportunityCandidate,
    OpportunityMatch,
    ProfileAnalysis,
    RequirementMatch,
    RequirementStatus,
    SearchIntent,
    SearchSignals,
    SourceClassification,
    VerifiedOpportunity,
)

SVC = MatchingService()
GEN = ReportGenerator()
MATCHER = RequirementMatcher()
TODAY = date(2026, 11, 24)


def make_claim(cat, value, status=ClaimStatus.VERIFIED, quote="verified quote"):
    return Claim(
        field=cat.value if hasattr(cat, "value") else str(cat),
        value=value,
        status=status,
        quote=quote,
        category=cat,
        evidence_ids=["ev-test"],
        source_url="https://test.example.org",
    )


def make_vopp(claims, name="Test Opportunity", cid="c1", raw=""):
    return VerifiedOpportunity(
        candidate=OpportunityCandidate(
            candidate_id=cid,
            name=name,
            url="https://test.example.org/opp",
            source="live_search",
            raw_details=raw,
        ),
        source_classification=SourceClassification.OFFICIAL_PROGRAM,
        claims=claims,
        candidate_id=cid,
        overall_status="verified",
    )


def make_profile(objectives=None, **sig_kwargs):
    signals = {
        "current_field": "Computer Science",
        "target_field": "Machine Learning",
        "target_degree": "Master's",
        "funding_requirement": "Fully funded",
        "expected_graduation": "July 2027",
    }
    signals.update(sig_kwargs)
    if objectives is not None:
        signals["objectives"] = objectives
    return ProfileAnalysis(
        goals=["Advance career in tech"],
        user_evidence=[
            EvidenceItem(kind="graduation_date", value="July 2027"),
            EvidenceItem(kind="experience", value="1 year software internship"),
            EvidenceItem(kind="language", value="English fluent"),
        ],
        search_signals=SearchSignals(**signals),
        constraints=[],
        profile_gaps=[],
    )


# --- Scenario 1: Internship objective excludes scholarship-only candidates ---
def test_scenario_1_internship_objective_excludes_scholarship():
    obj = Objective(id="o1", type="internship", horizon="now")
    intent = SearchIntent(objectives=[obj])

    candidates = [
        OpportunityCandidate(
            candidate_id="c1",
            name="Chevening Scholarship",
            url="https://example.org/chevening",
            raw_details="Fully funded master's scholarship in the UK",
        ),
        OpportunityCandidate(
            candidate_id="c2",
            name="Google Software Engineering Internship",
            url="https://example.org/google-intern",
            raw_details="Summer 2027 software engineering internship",
        ),
    ]

    # Pre-verification selection excludes scholarship
    selection = select_for_verification(candidates, intent, ["broad"])
    assert "c1" not in selection.selected_ids
    assert "c2" in selection.selected_ids
    assert selection.excluded_wrong_type == 1

    # Matching marks scholarship as CONTRADICTED on objective_alignment
    p = make_profile(objectives=[obj])
    v_scholarship = make_vopp(
        [make_claim(ClaimCategory.PROGRAM_TYPE, "scholarship")],
        name="Chevening Scholarship",
        cid="c1",
    )
    m = SVC.match_one(p, v_scholarship)
    align_row = next(r for r in m.requirement_matches if r.category == "objective_alignment")
    assert align_row.status == RequirementStatus.CONTRADICTED
    assert m.compatibility_score == 0
    assert m.eligibility_status == EligibilityStatus.INELIGIBLE

    # Report excludes wrong-type candidate
    report = GEN.generate(p, [m], [v_scholarship])
    assert report.overview.n_opportunities == 0
    assert report.entries == []


# --- Scenario 2: Scholarship objective excludes unrelated jobs ---
def test_scenario_2_scholarship_objective_excludes_unrelated_jobs():
    obj = Objective(id="o1", type="scholarship", horizon="now")
    intent = SearchIntent(objectives=[obj])

    candidates = [
        OpportunityCandidate(
            candidate_id="c1",
            name="Full-Time Software Engineer at Fintech Corp",
            url="https://example.org/job",
            raw_details="Junior engineer job opening",
        ),
        OpportunityCandidate(
            candidate_id="c2",
            name="Gates Cambridge Scholarship",
            url="https://example.org/gates",
            raw_details="Full-cost postgraduate scholarship",
        ),
    ]

    selection = select_for_verification(candidates, intent, ["broad"])
    assert "c1" not in selection.selected_ids
    assert "c2" in selection.selected_ids
    assert selection.excluded_wrong_type == 1

    p = make_profile(objectives=[obj])
    v_job = make_vopp(
        [make_claim(ClaimCategory.PROGRAM_TYPE, "full-time job")],
        name="Full-Time Software Engineer",
        cid="c1",
    )
    m = SVC.match_one(p, v_job)
    align_row = next(r for r in m.requirement_matches if r.category == "objective_alignment")
    assert align_row.status == RequirementStatus.CONTRADICTED
    assert m.compatibility_score == 0

    report = GEN.generate(p, [m], [v_job])
    assert report.entries == []


# --- Scenario 3: Correct opportunity type with matching field receives appropriate alignment ---
def test_scenario_3_correct_type_and_field_alignment():
    obj = Objective(id="o1", type="internship", field="Machine Learning", horizon="now")
    p = make_profile(objectives=[obj], target_field="Machine Learning")

    v_intern = make_vopp(
        [
            make_claim(ClaimCategory.PROGRAM_TYPE, "summer research internship"),
            make_claim(ClaimCategory.FIELD, "Machine Learning"),
            make_claim(ClaimCategory.DEADLINE, "15 March 2027"),
        ],
        name="AI / ML Research Internship",
        cid="c1",
    )
    m = SVC.match_one(p, v_intern)
    align_row = next(r for r in m.requirement_matches if r.category == "objective_alignment")
    assert align_row.status == RequirementStatus.SUPPORTED
    assert "o1" in align_row.evidence_ids
    assert m.compatibility_score >= 70


# --- Scenario 4: Correct type but incompatible academic level is not ranked highly ---
def test_scenario_4_incompatible_academic_level_penalized():
    obj = Objective(id="o1", type="scholarship", level="bachelor", horizon="now")
    p = make_profile(objectives=[obj], target_degree="Bachelor's")

    # Incompatible level: PhD fellowship
    v_phd = make_vopp(
        [
            make_claim(ClaimCategory.PROGRAM_TYPE, "fellowship"),
            make_claim(ClaimCategory.DEGREE_LEVEL, "PhD programme"),
            make_claim(ClaimCategory.FIELD, "Machine Learning"),
            make_claim(ClaimCategory.DEADLINE, "15 March 2027"),
        ],
        name="PhD Fellowship",
        cid="c1",
    )
    # Compatible level: Bachelor's scholarship
    v_bsc = make_vopp(
        [
            make_claim(ClaimCategory.PROGRAM_TYPE, "scholarship"),
            make_claim(ClaimCategory.DEGREE_LEVEL, "Bachelor's"),
            make_claim(ClaimCategory.FIELD, "Machine Learning"),
            make_claim(ClaimCategory.DEADLINE, "15 March 2027"),
        ],
        name="Undergraduate STEM Scholarship",
        cid="c2",
    )

    m_phd = SVC.match_one(p, v_phd)
    m_bsc = SVC.match_one(p, v_bsc)

    # PhD fellowship has contradicted degree level
    deg_row_phd = next(r for r in m_phd.requirement_matches if r.category == "degree_level")
    assert deg_row_phd.status == RequirementStatus.CONTRADICTED

    # Ranking: Bachelor's scholarship ranks strictly ahead of incompatible PhD fellowship
    ranked = rank([m_phd, m_bsc], p)
    assert ranked[0].candidate_id == "c2"
    assert ranked[1].candidate_id == "c1"


# --- Scenario 5: Multiple objectives preserve individual alignment ---
def test_scenario_5_multiple_objectives_preserve_individual_alignment():
    o1 = Objective(id="o1", type="internship", horizon="now")
    o2 = Objective(id="o2", type="scholarship", horizon="now")
    p = make_profile(objectives=[o1, o2])

    v_intern = make_vopp(
        [make_claim(ClaimCategory.PROGRAM_TYPE, "internship"),
         make_claim(ClaimCategory.FIELD, "Computer Science")],
        name="Software Internship",
        cid="c1",
    )
    v_schol = make_vopp(
        [make_claim(ClaimCategory.PROGRAM_TYPE, "scholarship"),
         make_claim(ClaimCategory.FIELD, "Computer Science")],
        name="Merit Scholarship",
        cid="c2",
    )

    m1 = SVC.match_one(p, v_intern)
    m2 = SVC.match_one(p, v_schol)

    row1 = next(r for r in m1.requirement_matches if r.category == "objective_alignment")
    row2 = next(r for r in m2.requirement_matches if r.category == "objective_alignment")

    assert row1.status == RequirementStatus.SUPPORTED
    assert "o1" in row1.evidence_ids
    assert "o1" in m1.objective_ids

    assert row2.status == RequirementStatus.SUPPORTED
    assert "o2" in row2.evidence_ids
    assert "o2" in m2.objective_ids


# --- Scenario 6: Candidate satisfying multiple compatible objectives without duplicate reporting ---
def test_scenario_6_no_duplicate_reporting_for_multi_compatible_candidate():
    o1 = Objective(id="o1", type="internship", horizon="now")
    o2 = Objective(id="o2", type="research_position", horizon="now")
    p = make_profile(objectives=[o1, o2])

    # Research internship satisfies both internship and research_position
    v_dual = make_vopp(
        [
            make_claim(ClaimCategory.PROGRAM_TYPE, "research internship"),
            make_claim(ClaimCategory.FIELD, "Machine Learning"),
            make_claim(ClaimCategory.DEADLINE, "15 March 2027"),
        ],
        name="Deep Learning Research Internship",
        cid="c1",
    )

    m = SVC.match_one(p, v_dual)
    report = GEN.generate(p, [m], [v_dual])

    # Exactly one report entry produced
    assert len(report.entries) == 1
    assert report.entries[0].candidate_id == "c1"
    assert report.overview.n_opportunities == 1


# --- Scenario 7: Wrong-type candidates never reach actionable recommendations ---
def test_scenario_7_wrong_type_candidates_never_reach_actionable_recommendations():
    obj = Objective(id="o1", type="internship", horizon="now")
    p = make_profile(objectives=[obj])

    v_wrong = make_vopp(
        [make_claim(ClaimCategory.PROGRAM_TYPE, "scholarship")],
        name="Study Abroad Scholarship",
        cid="c1",
    )
    v_right = make_vopp(
        [
            make_claim(ClaimCategory.PROGRAM_TYPE, "internship"),
            make_claim(ClaimCategory.FIELD, "Machine Learning"),
            make_claim(ClaimCategory.DEADLINE, "15 March 2027"),
        ],
        name="Tech Summer Internship",
        cid="c2",
    )

    m_wrong = SVC.match_one(p, v_wrong)
    m_right = SVC.match_one(p, v_right)

    report = GEN.generate(p, [m_wrong, m_right], [v_wrong, v_right])

    # Only c2 reaches report entries
    candidate_ids = [e.candidate_id for e in report.entries]
    assert "c1" not in candidate_ids
    assert "c2" in candidate_ids
    assert len(report.entries) == 1


# --- Scenario 8: Zero-fit candidates never receive rank 1 ---
def test_scenario_8_zero_fit_candidates_never_receive_rank_1():
    p = make_profile()

    # Zero-fit candidate (contradicted field)
    v_zero = make_vopp(
        [make_claim(ClaimCategory.FIELD, "Ancient History")],
        name="Zero Fit Opp",
        cid="c1",
    )
    # Good fit candidate
    v_good = make_vopp(
        [
            make_claim(ClaimCategory.DEGREE_LEVEL, "Master's"),
            make_claim(ClaimCategory.FIELD, "Machine Learning"),
            make_claim(ClaimCategory.DEADLINE, "15 March 2027"),
        ],
        name="Good Fit Opp",
        cid="c2",
    )

    m_zero = SVC.match_one(p, v_zero)
    m_good = SVC.match_one(p, v_good)

    assert m_zero.compatibility_score == 0
    assert m_good.compatibility_score > 0

    # In ranking, zero-fit is ranked after the candidate with fit
    ranked = rank([m_zero, m_good], p)
    assert ranked[0].candidate_id == "c2"
    assert ranked[1].candidate_id == "c1"

    # In actionable reporting with ONLY zero-fit candidates, zero-fit NEVER receives rank 1
    report = GEN.generate(p, [m_zero], [v_zero], filter_below_threshold=True)
    assert report.overview.n_opportunities == 0
    assert len(report.entries) == 0


# --- Scenario 9: Missing compatibility evidence does not produce a high-priority label ---
def test_scenario_9_missing_evidence_does_not_produce_high_priority_label():
    p = make_profile()

    # Opp with only 1 claim (deadline), so degree, field, funding are all UNKNOWN
    # High compatibility on known dimensions (100%), but confidence is only 5%
    v_sparse = make_vopp(
        [make_claim(ClaimCategory.DEADLINE, "15 March 2027")],
        name="Sparse Evidence Opp",
        cid="c1",
    )
    m = SVC.match_one(p, v_sparse)
    assert m.confidence_score < 40

    report = GEN.generate(p, [m], [v_sparse])
    assert len(report.entries) == 1
    entry = report.entries[0]
    # Priority label must NOT be high-priority
    assert "high-priority" not in entry.priority_label.lower()
    assert "weak match" in entry.priority_label.lower() or "not a recommended" in entry.priority_label.lower()


# --- Scenario 10: Opportunities below minimum threshold excluded from actionable reporting ---
def test_scenario_10_opportunities_below_threshold_excluded():
    p = make_profile()

    v_low = make_vopp(
        [
            make_claim(ClaimCategory.FIELD, "Philosophy"),  # contradicted field
            make_claim(ClaimCategory.DEADLINE, "15 March 2027"),
        ],
        name="Low Fit Opp",
        cid="c1",
    )
    v_high = make_vopp(
        [
            make_claim(ClaimCategory.DEGREE_LEVEL, "Master's"),
            make_claim(ClaimCategory.FIELD, "Machine Learning"),
            make_claim(ClaimCategory.FUNDING, "fully funded"),
            make_claim(ClaimCategory.DEADLINE, "15 March 2027"),
        ],
        name="High Fit Opp",
        cid="c2",
    )

    m_low = SVC.match_one(p, v_low)
    m_high = SVC.match_one(p, v_high)

    assert m_low.compatibility_score < MINIMUM_FIT_COMPATIBILITY
    assert m_high.compatibility_score >= MINIMUM_FIT_COMPATIBILITY

    # When actionable filtering is applied, low-fit opp is excluded
    report = GEN.generate(p, [m_low, m_high], [v_low, v_high], filter_below_threshold=True)
    cids = [e.candidate_id for e in report.entries]
    assert "c1" not in cids
    assert "c2" in cids
    assert len(report.entries) == 1


# --- Scenario 11: No qualifying opportunities produces an honest empty recommendation state ---
def test_scenario_11_no_qualifying_opportunities_produces_honest_empty_state():
    p = make_profile()

    v_zero = make_vopp(
        [make_claim(ClaimCategory.FIELD, "Law")],
        name="Incompatible Opp",
        cid="c1",
    )
    m = SVC.match_one(p, v_zero)

    report = GEN.generate(p, [m], [v_zero], filter_below_threshold=True)
    assert report.overview.n_opportunities == 0
    assert len(report.entries) == 0
    assert any("minimum compatibility threshold" in lim.lower() for lim in report.overview.limitations)


# --- Scenario 12: Existing behavior unrelated to DQ5 remains unchanged ---
def test_scenario_12_legacy_unrelated_behavior_unchanged():
    # Profile without objectives
    p = ProfileAnalysis(
        search_signals=SearchSignals(
            current_field="Computer Science",
            target_field="Data Science",
            target_degree="Master's",
            funding_requirement="Fully funded",
        )
    )
    v = make_vopp(
        [
            make_claim(ClaimCategory.DEGREE_LEVEL, "Master's"),
            make_claim(ClaimCategory.FIELD, "Data Science"),
            make_claim(ClaimCategory.FUNDING, "fully funded"),
            make_claim(ClaimCategory.DEADLINE, "15 March 2027"),
        ],
        name="Legacy Data Science Opp",
        cid="c1",
    )
    m = SVC.match_one(p, v)

    # Objective alignment evaluates honestly to NOT_APPLICABLE
    align_row = next(r for r in m.requirement_matches if r.category == "objective_alignment")
    assert align_row.status == RequirementStatus.NOT_APPLICABLE

    # Overall compatibility remains high (~100)
    assert m.compatibility_score >= 90
    assert m.eligibility_status in (EligibilityStatus.ELIGIBLE, EligibilityStatus.POTENTIALLY_ELIGIBLE)

    report = GEN.generate(p, [m], [v])
    assert report.overview.n_opportunities == 1
    assert report.entries[0].rank == 1
    assert "high-priority" in report.entries[0].priority_label


# --- Targeted DQ5 remediation: opportunity-type evidence precedence ----------

def test_explicit_candidate_type_overrides_internship_query_themes():
    obj = Objective(id="o1", type="internship", field="ML", horizon="now")
    intent = SearchIntent(objectives=[obj])
    candidate = OpportunityCandidate(
        candidate_id="c1", name="Example Scholarship Only",
        url="https://example.org/scholarship",
        raw_details="Fully funded master's scholarship",
        found_in_queries=["internship:direct", "internship:opportunities"],
        opportunity_type="scholarship",
    )

    selection = select_for_verification([candidate], intent, ["internship:direct"])

    assert selection.selected_ids == []
    assert selection.excluded_wrong_type == 1
    assert selection.excluded_wrong_type_ids == ("c1",)
    assert candidate.excluded_reason == "wrong_type"


def test_explicit_internship_type_retains_type_despite_scholarship_query():
    obj = Objective(id="o1", type="scholarship", field="ML", horizon="now")
    intent = SearchIntent(objectives=[obj])
    candidate = OpportunityCandidate(
        candidate_id="c2", name="Example ML Internship",
        url="https://example.org/internship",
        raw_details="A paid summer internship in applied machine learning",
        found_in_queries=["scholarship:funded"],
        opportunity_type="internship",
    )

    selection = select_for_verification([candidate], intent, ["scholarship:funded"])

    assert selection.selected_ids == []
    assert selection.excluded_wrong_type == 1
    assert candidate.excluded_reason == "wrong_type"


def test_verified_record_type_takes_precedence_over_conflicting_query_themes():
    obj = Objective(id="o1", type="internship", field="ML", horizon="now")
    p = make_profile(objectives=[obj])
    verified = make_vopp(
        [make_claim(ClaimCategory.PROGRAM_TYPE, "scholarship")],
        name="Scholarship Found By Internship Query",
        cid="c1",
    )
    verified.candidate.found_in_queries = ["internship:direct"]
    verified.candidate.opportunity_type = "internship"

    m = SVC.match_one(p, verified)
    align = next(r for r in m.requirement_matches
                 if r.category == "objective_alignment")

    assert align.status == RequirementStatus.CONTRADICTED
    assert m.compatibility_score == 0
    assert m.eligibility_status == EligibilityStatus.INELIGIBLE
    report = GEN.generate(p, [m], [verified])
    assert report.entries == []


def test_query_themes_still_infer_type_when_explicit_evidence_is_absent():
    assert infer_opportunity_type(
        name="Example Opportunity",
        raw_details="No explicit type words here",
        found_in_queries=["scholarship:funded"],
    ) == "scholarship"
    assert infer_opportunity_type(
        name="Example Route",
        raw_details="No explicit type words here",
        found_in_queries=[],
    ) is None


def test_ambiguous_candidate_without_type_does_not_become_strong_target():
    obj = Objective(id="o1", type="internship", field="ML", horizon="now")
    p = make_profile(objectives=[obj])
    verified = make_vopp([], name="Example Route", cid="c1")
    verified.candidate.found_in_queries = []

    m = SVC.match_one(p, verified)
    align = next(r for r in m.requirement_matches
                 if r.category == "objective_alignment")
    report = GEN.generate(p, [m], [verified])

    assert align.status == RequirementStatus.UNKNOWN
    assert is_strong_target(
        compatibility_score=m.compatibility_score,
        confidence_score=m.confidence_score,
        has_supported=any(r.status == RequirementStatus.SUPPORTED
                          for r in m.requirement_matches),
        eligibility=m.eligibility_status.value,
    ) is False
    assert report.overview.n_opportunities == 1
    assert report.entries[0].priority_label == "weak match — not a recommended target"


def test_wrong_type_candidate_does_not_reappear_in_plan_or_advisor():
    from backend.app.advisor.context import build_advisor_context
    from backend.app.planning.generator import ActionPlanGenerator

    obj = Objective(id="o1", type="internship", field="ML", horizon="now")
    p = make_profile(objectives=[obj])
    wrong = make_vopp(
        [make_claim(ClaimCategory.PROGRAM_TYPE, "scholarship")],
        name="Wrong Type Scholarship", cid="c9",
    )
    right = make_vopp(
        [make_claim(ClaimCategory.PROGRAM_TYPE, "internship"),
         make_claim(ClaimCategory.FIELD, "Machine Learning"),
         make_claim(ClaimCategory.DEADLINE, "15 March 2027")],
        name="Tech Summer Internship", cid="c2",
    )
    matches = [SVC.match_one(p, wrong), SVC.match_one(p, right)]
    report = GEN.generate(p, matches, [wrong, right])
    plan = ActionPlanGenerator().generate(p, report)

    assert "c9" not in [e.candidate_id for e in report.entries]
    assert "c9" not in [s.candidate_id for s in plan.opportunity_next_steps]
    valid = {e.candidate_id for e in report.entries}
    ctx = build_advisor_context(
        p, [v for v in [wrong, right] if v.candidate_id in valid],
        [m for m in matches if m.candidate_id in valid], report, plan)
    assert "Wrong Type Scholarship" not in ctx and "c9" not in ctx


def test_s4_reproduction_explicit_scholarship_is_excluded():
    candidate = OpportunityCandidate(
        candidate_id="c1", name="Example Scholarship Only",
        url="https://example.org/scholarship",
        raw_details="Fully funded master's scholarship",
        found_in_queries=[
            "internship:direct", "internship:opportunities",
            "internship:programs", "internship:roles"],
    )
    obj = Objective(id="o1", type="internship", field="ML", horizon="now")
    intent = SearchIntent(objectives=[obj])

    assert candidate.opportunity_type is None
    selection = select_for_verification([candidate], intent, [
        "internship:direct", "internship:opportunities",
        "internship:programs", "internship:roles"])
    assert selection.selected_ids == []
    assert selection.excluded_wrong_type == 1
    assert selection.excluded_wrong_type_ids == ("c1",)
    assert candidate.excluded_reason == "wrong_type"


def test_objective_type_taxonomy_aligned_in_normalize():
    from backend.app.matching.normalize import COMPATIBLE_TYPES, OPPORTUNITY_TYPES, infer_opportunity_type
    from backend.app.schemas import ObjectiveType

    canonical = {t.value for t in ObjectiveType}
    assert OPPORTUNITY_TYPES == canonical
    assert set(COMPATIBLE_TYPES.keys()) == canonical

    assert infer_opportunity_type(name="ML Research Grant 2027", candidate_type="grant") == "grant"
    assert infer_opportunity_type(name="Applied AI Training Program", raw_details="6-week bootcamp") == "training"
    assert infer_opportunity_type(name="Global AI Hackathon Competition") == "competition"

    # Cross-type safety: training matches training, competition matches competition
    assert not is_wrong_type("training", [Objective(id="o1", type="training", horizon="now")])
    assert is_wrong_type("competition", [Objective(id="o1", type="training", horizon="now")])
    assert not is_wrong_type("grant", [Objective(id="o1", type="scholarship", horizon="now")])


@pytest.mark.parametrize("opp_type", ["job", "part_time_job", "internship"])
def test_employment_and_internship_never_get_fully_funded_fit(opp_type):
    obj = Objective(id="o1", type=opp_type, field="Computer Science", horizon="now")
    p = make_profile(objectives=[obj])
    v = make_vopp(
        [
            make_claim(ClaimCategory.PROGRAM_TYPE, opp_type),
            make_claim(ClaimCategory.FUNDING, "full-time position funded with stipend"),
            make_claim(ClaimCategory.FIELD, "Computer Science"),
        ],
        name=f"Example {opp_type}",
        cid="c_emp",
    )
    m = SVC.match_one(p, v)
    frow = next(r for r in m.requirement_matches if r.category == "funding")
    assert frow.status == RequirementStatus.NOT_APPLICABLE
    assert m.funding_fit == FundingFit.UNKNOWN

    report = GEN.generate(p, [m], [v])
    assert report.entries[0].funding.fit != FundingFit.FULLY_FUNDED_INDICATED.value
    assert "compensation applies" in report.entries[0].funding.statement


def test_scholarship_retains_fully_funded_classification():
    obj = Objective(id="o1", type="scholarship", field="Machine Learning", horizon="now")
    p = make_profile(objectives=[obj])
    v = make_vopp(
        [
            make_claim(ClaimCategory.PROGRAM_TYPE, "scholarship"),
            make_claim(ClaimCategory.FUNDING, "fully funded covering tuition and living"),
            make_claim(ClaimCategory.FIELD, "Machine Learning"),
        ],
        name="Example Merit Scholarship",
        cid="c_sch",
    )
    m = SVC.match_one(p, v)
    frow = next(r for r in m.requirement_matches if r.category == "funding")
    assert frow.status == RequirementStatus.SUPPORTED
    assert m.funding_fit == FundingFit.FULLY_FUNDED_INDICATED

    report = GEN.generate(p, [m], [v])
    assert report.entries[0].funding.fit == FundingFit.FULLY_FUNDED_INDICATED.value


def test_compensation_validation_uses_only_verified_claims_never_raw_details():
    obj = Objective(id="o1", type="internship", field="Computer Science", compensation="paid", horizon="now")
    p = make_profile(objectives=[obj])

    # 1. Verified unpaid compensation contradicts paid objective
    v_verified_unpaid = make_vopp(
        [
            make_claim(ClaimCategory.OPPORTUNITY_TYPE, "internship"),
            Claim(
                field="compensation",
                value="unpaid volunteer internship",
                status=ClaimStatus.VERIFIED,
                quote="This is an unpaid internship.",
                category=ClaimCategory.COMPENSATION,
                evidence_ids=["ev0"],
                source_url="https://official.example.org/intern",
            ),
        ],
        name="Verified Unpaid Internship",
        cid="c_unpaid",
    )
    m_unpaid = SVC.match_one(p, v_verified_unpaid)
    align_unpaid = next(r for r in m_unpaid.requirement_matches if r.category == "objective_alignment")
    assert align_unpaid.status == RequirementStatus.CONTRADICTED
    assert "unpaid" in align_unpaid.explanation

    # 2. Unverified claim & unverified discovery raw_details saying unpaid must NOT contradict
    v_unverified = make_vopp(
        [
            make_claim(ClaimCategory.PROGRAM_TYPE, "internship"),
            Claim(
                field="compensation",
                value="unpaid",
                status=ClaimStatus.UNVERIFIED,
                quote="unpaid rumor",
                category=None,  # also checks field-name fallback for Claim(field="compensation")
                evidence_ids=["ev1"],
                source_url="https://blog.example.org/intern",
            ),
        ],
        name="Unverified Rumor Internship",
        cid="c_unver",
    )
    v_unverified.candidate.raw_details = "Unpaid summer internship rumor on forum"
    m_unver = SVC.match_one(p, v_unverified)
    align_unver = next(r for r in m_unver.requirement_matches if r.category == "objective_alignment")
    assert align_unver.status == RequirementStatus.SUPPORTED

    # 3. Verified paid compensation confirms alignment cleanly
    v_paid = make_vopp(
        [
            make_claim(ClaimCategory.OPPORTUNITY_TYPE, "internship"),
            Claim(
                field="compensation",
                value="paid monthly stipend",
                status=ClaimStatus.VERIFIED,
                quote="Interns receive a paid monthly stipend.",
                category=ClaimCategory.COMPENSATION,
                evidence_ids=["ev2"],
                source_url="https://official.example.org/paid",
            ),
        ],
        name="Verified Paid Internship",
        cid="c_paid",
    )
    m_paid = SVC.match_one(p, v_paid)
    align_paid = next(r for r in m_paid.requirement_matches if r.category == "objective_alignment")
    assert align_paid.status == RequirementStatus.SUPPORTED
    assert "verified compensation confirms paid" in align_paid.explanation


# --- M5 Journey 1 Regression Tests: Conditional Funded Master's Compatibility ---


def _masters_funded_profile():
    obj = Objective(
        id="o1",
        type="degree_program",
        field="Machine Learning",
        level="Master's",
        compensation="unknown",
        horizon="now",
        quote="A fully funded Master's in ML/AI",
        source_fields=["immediate_priority"],
    )
    return obj, make_profile(
        objectives=[obj],
        target_degree="Master's",
        funding_requirement="Fully funded",
    )


def test_funded_masters_accepts_graduate_scholarship_in_selection_and_matching():
    obj, p = _masters_funded_profile()
    intent = SearchIntent.from_analysis(p)
    cand = OpportunityCandidate(
        candidate_id="c_grad_schol",
        name="Example AI Master's Scholarship",
        url="https://example.edu/ai-masters-scholarship",
        source="live_search",
        opportunity_type="scholarship",
        found_in_queries=["degree:funded"],
        raw_details="Full tuition and stipend scholarship for incoming MSc students in ML.",
    )
    sel = select_for_verification([cand], intent, ["degree:funded"])
    assert sel.selected_ids == ["c_grad_schol"]
    assert sel.excluded_wrong_type == 0

    v = make_vopp(
        [
            make_claim(ClaimCategory.PROGRAM_TYPE, "scholarship"),
            make_claim(ClaimCategory.DEGREE_LEVEL, "Master's"),
            make_claim(ClaimCategory.FIELD, "Machine Learning"),
            make_claim(ClaimCategory.FUNDING, "fully funded full tuition and stipend"),
        ],
        name=cand.name,
        cid=cand.candidate_id,
        raw=cand.raw_details or "",
    )
    m = SVC.match_one(p, v)
    align = next(r for r in m.requirement_matches if r.category == "objective_alignment")
    assert align.status in (RequirementStatus.SUPPORTED, RequirementStatus.PARTIAL)
    assert obj.id in m.objective_ids


def test_funded_masters_accepts_graduate_assistantship_and_fellowship_respecting_cap():
    obj, p = _masters_funded_profile()
    intent = SearchIntent.from_analysis(p)
    cands = [
        OpportunityCandidate(
            candidate_id="c_gra",
            name="Graduate Research Assistantship in ML",
            url="https://example1.edu/gra-ml",
            source="live_search",
            found_in_queries=["degree:assistantships"],
            raw_details="Master's graduate research assistantship covering tuition waiver and stipend.",
        ),
        OpportunityCandidate(
            candidate_id="c_fell",
            name="Example Graduate AI Fellowship",
            url="https://example2.edu/grad-fellowship",
            source="live_search",
            opportunity_type="fellowship",
            found_in_queries=["degree:assistantships"],
            raw_details="Fellowship for graduate students pursuing a Master's in AI.",
        ),
        OpportunityCandidate(
            candidate_id="c_deg1",
            name="MSc AI Funded Track 1",
            url="https://example3.edu/msc1",
            source="live_search",
            opportunity_type="degree_program",
            found_in_queries=["degree:funded"],
            raw_details="Fully funded MSc in Machine Learning",
        ),
        OpportunityCandidate(
            candidate_id="c_deg2",
            name="MSc AI Funded Track 2",
            url="https://example4.edu/msc2",
            source="live_search",
            opportunity_type="degree_program",
            found_in_queries=["degree:funded"],
            raw_details="Fully funded MSc in AI",
        ),
        OpportunityCandidate(
            candidate_id="c_deg3",
            name="MSc AI Funded Track 3",
            url="https://example5.edu/msc3",
            source="live_search",
            opportunity_type="degree_program",
            found_in_queries=["degree:funded"],
            raw_details="Fully funded Master's in ML",
        ),
        OpportunityCandidate(
            candidate_id="c_deg4",
            name="MSc AI Funded Track 4",
            url="https://example6.edu/msc4",
            source="live_search",
            opportunity_type="degree_program",
            found_in_queries=["degree:funded"],
            raw_details="Fully funded Master's in Machine Learning",
        ),
    ]
    sel = select_for_verification(cands, intent, ["degree:funded", "degree:assistantships"])
    # Cap of 5 candidates remains intact; GRA and fellowship are eligible rather than wrong_type
    assert len(sel.selected_ids) == 5
    assert sel.excluded_wrong_type == 0
    assert not any(c.excluded_reason == "wrong_type" for c in cands)

    v_gra = make_vopp(
        [
            make_claim(ClaimCategory.PROGRAM_TYPE, "Graduate Research Assistantship"),
            make_claim(ClaimCategory.DEGREE_LEVEL, "Master's"),
            make_claim(ClaimCategory.FIELD, "Machine Learning"),
            make_claim(ClaimCategory.FUNDING, "tuition waiver and stipend for MSc students"),
        ],
        name="Graduate Research Assistantship in ML",
        cid="c_gra",
        raw="Master's graduate research assistantship with tuition waiver and stipend.",
    )
    m_gra = SVC.match_one(p, v_gra)
    align_gra = next(r for r in m_gra.requirement_matches if r.category == "objective_alignment")
    assert align_gra.status != RequirementStatus.CONTRADICTED
    assert obj.id in m_gra.objective_ids


def test_scholarship_only_objective_still_excludes_self_funded_degree_program():
    sch_obj = Objective(
        id="o1",
        type="scholarship",
        field="Machine Learning",
        level="Master's",
        horizon="now",
        quote="ML scholarship",
        source_fields=["immediate_priority"],
    )
    p = make_profile(objectives=[sch_obj], funding_requirement="Fully funded")
    intent = SearchIntent.from_analysis(p)
    self_funded_deg = OpportunityCandidate(
        candidate_id="c_self_msc",
        name="Self-Funded MSc in Machine Learning",
        url="https://example.edu/self-funded-msc",
        source="live_search",
        opportunity_type="degree_program",
        raw_details="Tuition-paying MSc degree program; students self-fund tuition.",
    )
    sel = select_for_verification([self_funded_deg], intent, ["scholarship:funded"])
    assert sel.selected_ids == []
    assert sel.excluded_wrong_type == 1
    assert sel.excluded_wrong_type_ids == ("c_self_msc",)

    v_deg = make_vopp(
        [make_claim(ClaimCategory.PROGRAM_TYPE, "degree_program")],
        name=self_funded_deg.name,
        cid=self_funded_deg.candidate_id,
    )
    m_deg = SVC.match_one(p, v_deg)
    align = next(r for r in m_deg.requirement_matches if r.category == "objective_alignment")
    assert align.status == RequirementStatus.CONTRADICTED


def test_funded_masters_excludes_undergraduate_scholarship():
    _, p = _masters_funded_profile()
    intent = SearchIntent.from_analysis(p)
    ug_schol = OpportunityCandidate(
        candidate_id="c_ug",
        name="Example Undergraduate Merit Scholarship",
        url="https://example.edu/ug-scholarship",
        source="live_search",
        opportunity_type="scholarship",
        raw_details="Four-year bachelor's degree tuition award for incoming undergraduate freshmen.",
    )
    sel = select_for_verification([ug_schol], intent, ["degree:funded"])
    assert sel.selected_ids == []
    assert sel.excluded_wrong_type == 1
    assert sel.excluded_wrong_type_ids == ("c_ug",)


@pytest.mark.parametrize(
    ("cid", "name", "otype", "raw"),
    [
        (
            "c_emp_res",
            "Full-Time Research Assistant Job (Staff)",
            "research_position",
            "Full-time salaried research assistant employment in industry lab.",
        ),
        (
            "c_postdoc",
            "Postdoctoral Research Fellow",
            "research_position",
            "Postdoctoral fellowship for PhD holders.",
        ),
        (
            "c_travel",
            "ML Conference Travel Grant",
            "grant",
            "Standalone travel grant covering airfare to conference.",
        ),
        (
            "c_travel_schol",
            "Graduate Conference Travel Scholarship",
            "scholarship",
            "Conference travel reimbursement for graduate students presenting papers.",
        ),
        (
            "c_intern",
            "ML Summer Internship",
            "internship",
            "12-week summer software engineering internship.",
        ),
        (
            "c_comp",
            "Global AI Hackathon",
            "competition",
            "Student coding competition with cash prizes.",
        ),
        (
            "c_train",
            "Applied AI Bootcamp",
            "training",
            "6-week intensive training workshop.",
        ),
    ],
)
def test_funded_masters_excludes_unrelated_types_and_employment(cid, name, otype, raw):
    _, p = _masters_funded_profile()
    intent = SearchIntent.from_analysis(p)
    cand = OpportunityCandidate(
        candidate_id=cid,
        name=name,
        url=f"https://example.org/{cid}",
        source="live_search",
        opportunity_type=otype,
        raw_details=raw,
    )
    sel = select_for_verification([cand], intent, ["degree:funded"])
    assert sel.selected_ids == []
    assert sel.excluded_wrong_type == 1
    assert sel.excluded_wrong_type_ids == (cid,)


def test_unfunded_degree_program_does_not_globally_admit_scholarships_or_research_jobs():
    unfunded_obj = Objective(
        id="o1",
        type="degree_program",
        field="Computer Science",
        level="Master's",
        compensation="unknown",
        horizon="now",
        quote="Master's in Computer Science",
    )
    assert not is_type_compatible(
        "scholarship",
        "degree_program",
        objective=unfunded_obj,
        funding_requirement=None,
        target_degree="Master's",
        candidate_text="Master's Merit Scholarship",
    )
    assert not is_type_compatible(
        "research_position",
        "degree_program",
        objective=unfunded_obj,
        funding_requirement=None,
        target_degree="Master's",
        candidate_text="Graduate Research Assistantship in ML",
    )


def test_funding_requirement_from_search_signals_and_objectives_propagates_to_matcher():
    """When search_signals.funding_requirement or funded Master's quote sets funding need
    (without a separate p.constraints entry), matcher/scoring/ranking honor it cleanly."""
    obj = Objective(
        id="o1",
        type="degree_program",
        field="Machine Learning",
        level="Master's",
        compensation="paid",
        horizon="now",
        quote="A funded Master's degree in Machine Learning",
        source_fields=["immediate_priority"],
    )
    # Note: make_profile() leaves p.constraints empty by default
    p = make_profile(
        objectives=[obj],
        target_degree="Master's",
        funding_requirement="funded",
    )
    assert p.constraints == []

    # 1. Fully funded evidence -> SUPPORTED, no "does not state funding" caveat
    v_full = make_vopp(
        [
            make_claim(ClaimCategory.PROGRAM_TYPE, "scholarship"),
            make_claim(ClaimCategory.DEGREE_LEVEL, "Master's"),
            make_claim(ClaimCategory.FIELD, "Machine Learning"),
            make_claim(ClaimCategory.FUNDING, "full tuition fee waiver and a stipend"),
        ],
        name="Example Full MSc Scholarship",
        cid="c_full",
        raw="Master's scholarship in ML",
    )
    m_full = SVC.match_one(p, v_full)
    f_full = next(r for r in m_full.requirement_matches if r.category == "funding")
    assert f_full.status == RequirementStatus.SUPPORTED
    assert f_full.candidate_evidence == "funding required"
    assert "does not state funding" not in f_full.explanation
    assert m_full.funding_fit == FundingFit.FULLY_FUNDED_INDICATED

    # 2. Partial funding evidence -> PARTIAL, no false caveat
    v_partial = make_vopp(
        [
            make_claim(ClaimCategory.PROGRAM_TYPE, "scholarship"),
            make_claim(ClaimCategory.DEGREE_LEVEL, "Master's"),
            make_claim(ClaimCategory.FIELD, "Machine Learning"),
            make_claim(ClaimCategory.FUNDING, "partial tuition waiver available"),
        ],
        name="Example Partial MSc Award",
        cid="c_part",
        raw="Master's scholarship in ML",
    )
    m_partial = SVC.match_one(p, v_partial)
    f_part = next(r for r in m_partial.requirement_matches if r.category == "funding")
    assert f_part.status == RequirementStatus.PARTIAL
    assert "does not state funding" not in f_part.explanation
    assert m_partial.funding_fit == FundingFit.PARTIALLY_FUNDED_INDICATED

    # 3. Unknown funding -> UNKNOWN, never fully funded
    v_unk = make_vopp(
        [
            make_claim(ClaimCategory.PROGRAM_TYPE, "degree_program"),
            make_claim(ClaimCategory.DEGREE_LEVEL, "Master's"),
            make_claim(ClaimCategory.FIELD, "Machine Learning"),
        ],
        name="Graduate Research Assistantship in ML",
        cid="c_unk",
    )
    m_unk = SVC.match_one(p, v_unk)
    f_unk = next(r for r in m_unk.requirement_matches if r.category == "funding")
    assert f_unk.status == RequirementStatus.UNKNOWN
    assert f_unk.candidate_evidence == "funding required"
    assert m_unk.funding_fit == FundingFit.NO_FUNDING_EVIDENCE

    # 4. Explicitly unfunded / no-scholarship opportunity -> CONTRADICTED (never PARTIAL)
    v_unfunded = make_vopp(
        [
            make_claim(ClaimCategory.PROGRAM_TYPE, "degree_program"),
            make_claim(ClaimCategory.DEGREE_LEVEL, "Master's"),
            make_claim(ClaimCategory.FIELD, "Machine Learning"),
            make_claim(ClaimCategory.FUNDING, "self-funded; no scholarship or funding available"),
        ],
        name="Self-Funded MSc ML",
        cid="c_unfunded",
    )
    m_unfunded = SVC.match_one(p, v_unfunded)
    f_unfunded = next(r for r in m_unfunded.requirement_matches if r.category == "funding")
    assert f_unfunded.status == RequirementStatus.CONTRADICTED
    assert m_unfunded.funding_fit == FundingFit.NO_FUNDING_EVIDENCE

    # Ranking honors funding preference without requiring duplicate p.constraints entries
    ranked = rank([m_unfunded, m_partial, m_full], p)
    assert [m.candidate_id for m in ranked] == ["c_full", "c_part", "c_unfunded"]

