"""Bounded Phase 2D live validation. NO web discovery, NO search budget.
Real: Phase 2A profile analysis (1 LLM call) + Phase 2C re-verification of two
candidates from the Phase 2B live run (fetch + grounded extraction). Then the
deterministic matcher/ranker runs twice for the determinism check."""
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

s = load_settings(); s.validate()
chain = build_chain_from_config(s.llm_chain, s.groq_api_key)

profile_input = ProfileInput(
    current_degree_program="BSc Computer Science, final year",
    university_institution="University of Nairobi", country="Kenya",
    expected_graduation_date="July/August 2027", field_of_study="Computer Science",
    technical_skills=["Python", "TensorFlow", "SQL"],
    work_internship_experience="6-month fintech internship; TA for Data Structures",
    achievements_awards=["National hackathon winner"],
    career_goals=["Fully funded Master's in ML/AI abroad"],
    target_degree="Master's", target_fields_specializations=["ML/AI"],
    funding_requirements="Fully funded (tuition + living)")
analysis = ProfileAnalyzer(chain).analyze(profile_input)
print("PROFILE ANALYSIS ok:", analysis.provider)

candidates = [
    OpportunityCandidate(candidate_id="c1", name="AIMS AI for Science Master's",
        organization="AIMS", url="https://ai.aims.ac.za/",
        source="live_search", discovered_via="groq_browser_search"),
    OpportunityCandidate(candidate_id="c2", name="Data Science Africa Summer School",
        organization="Data Science Africa",
        url="https://datascienceafrica.org/dsa-summer-schools/",
        source="live_search", discovered_via="groq_browser_search")]
svc = VerificationService(fetcher=SafeHttpFetcher(), extractor=EvidenceExtractor(chain))
verified = svc.verify_many(candidates, limit=2)
for v in verified:
    print(f"VERIFIED {v.candidate_id}: overall={v.overall_status} claims={len(v.claims)}")

msvc = MatchingService()
r1 = rank([msvc.match_one(analysis, v) for v in verified], analysis)
r2 = rank([msvc.match_one(analysis, v) for v in reversed(verified)], analysis)
assert [m.candidate_id for m in r1] == [m.candidate_id for m in r2], "NON-DETERMINISTIC!"
assert [m.compatibility_score for m in r1] == [m.compatibility_score for m in r2]
print("DETERMINISM: identical across runs\n")
for i, m in enumerate(r1, 1):
    print("=" * 72)
    print(f"#{i} {m.opportunity_name}  [{m.candidate_id}]")
    print(f"  eligibility={m.eligibility_status.value} compatibility={m.compatibility_score} "
          f"confidence={m.confidence_score} funding={m.funding_fit.value} "
          f"actionability={m.actionability_status.value}")
    for r in m.requirement_matches:
        print(f"    {r.category:26s} {r.status.value:14s} {r.explanation[:88]}")
    if m.strengths: print("  strengths:", *["    + " + x[:90] for x in m.strengths[:3]], sep="\n")
    if m.unknowns:  print("  unknowns:", *["    ? " + x[:90] for x in m.unknowns[:3]], sep="\n")
    if m.risks:     print("  risks:", *["    ! " + x[:90] for x in m.risks[:3]], sep="\n")
