"""Bounded Phase 2F live validation: 2A -> 2C -> 2D -> 2E -> 2F.
NO discovery, NO search budget. Verifies readability + preservation."""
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
from app.planning.generator import ActionPlanGenerator

s = load_settings(); s.validate()
chain = build_chain_from_config(s.llm_chain, s.groq_api_key)
analysis = ProfileAnalyzer(chain).analyze(ProfileInput(
    current_degree_program="BSc Computer Science, final year",
    university_institution="University of Nairobi", country="Kenya",
    expected_graduation_date="July/August 2027", field_of_study="Computer Science",
    technical_skills=["Python", "TensorFlow"],
    work_internship_experience="6-month fintech internship; TA for Data Structures",
    achievements_awards=["National hackathon winner"],
    career_goals=["Fully funded Master's in ML/AI abroad"],
    target_degree="Master's", target_fields_specializations=["ML/AI"],
    funding_requirements="Fully funded (tuition + living)"))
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
plan = ActionPlanGenerator().generate(analysis, report)
plan2 = ActionPlanGenerator().generate(analysis, report)
assert plan.model_dump(exclude={"generated_at": True}) == plan2.model_dump(exclude={"generated_at": True}), "NON-DETERMINISTIC"
assert [s_.name for s_ in plan.opportunity_next_steps] == [e.name for e in report.entries]
print("DETERMINISM + RANKING PRESERVED\n")
out = plan.model_dump(mode="json")
print(json.dumps(out, indent=2, ensure_ascii=False)[:5500])
