"""Bounded Phase 2E live validation. NO discovery, NO search budget.
Real: 2A analysis (1 LLM call) + 2C verification of two known candidates
(fetch + extraction) + 2D matching + 2E report. Checks preservation."""
import json, sys
sys.path.insert(0, "."); sys.path.insert(0, "..")
from app.config import load_settings
from app.llm.groq import build_chain_from_config
from app.analysis.profile_analyzer import ProfileAnalyzer
from app.schemas import ProfileInput, OpportunityCandidate
from app.verification.extract import EvidenceExtractor
from app.verification.fetcher import SafeHttpFetcher
from app.verification.pipeline import VerificationService
from app.matching.scoring import MatchingService
from app.matching.ranking import rank
from app.reporting.generator import ReportGenerator

s = load_settings(); s.validate()
chain = build_chain_from_config(s.llm_chain, s.groq_api_key)
profile_input = ProfileInput(
    current_degree_program="BSc Computer Science, final year",
    university_institution="University of Nairobi", country="Kenya",
    expected_graduation_date="July/August 2027", field_of_study="Computer Science",
    technical_skills=["Python", "TensorFlow"],
    work_internship_experience="6-month fintech internship; TA for Data Structures",
    achievements_awards=["National hackathon winner"],
    career_goals=["Fully funded Master's in ML/AI abroad"],
    target_degree="Master's", target_fields_specializations=["ML/AI"],
    funding_requirements="Fully funded (tuition + living)")
analysis = ProfileAnalyzer(chain).analyze(profile_input)
candidates = [
    OpportunityCandidate(candidate_id="c1", name="AIMS AI for Science Master's",
        organization="AIMS", url="https://ai.aims.ac.za/",
        source="live_search", discovered_via="groq_browser_search"),
    OpportunityCandidate(candidate_id="c2", name="Data Science Africa Summer School",
        organization="Data Science Africa",
        url="https://datascienceafrica.org/dsa-summer-schools/",
        source="live_search", discovered_via="groq_browser_search")]
verified = VerificationService(SafeHttpFetcher(), EvidenceExtractor(chain)).verify_many(candidates, 2)
matches = rank([MatchingService().match_one(analysis, v) for v in verified], analysis)
report = ReportGenerator().generate(analysis, matches, verified)
# preservation checks
assert [e.candidate_id for e in report.entries] == [m.candidate_id for m in matches]
for e, m in zip(report.entries, matches):
    assert e.compatibility_score == m.compatibility_score
    assert e.confidence_score == m.confidence_score
    assert e.eligibility_status == m.eligibility_status.value
    if m.funding_fit.value == "fully_funded_indicated":
        assert "full funding" in e.funding.statement.lower()
    if e.deadline.status == "stale":
        assert "No future deadline was inferred" in e.deadline.note
print("PRESERVATION CHECKS PASSED\n")
print(json.dumps(report.model_dump(mode="json"), indent=2, ensure_ascii=False)[:5000])
