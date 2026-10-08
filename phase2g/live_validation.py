"""Bounded Phase 2G live validation: 2A -> 2C -> 2D -> 2E -> 2F -> advisor chat.
NO discovery, NO search budget. Five questions incl. follow-up, uncertainty,
stale deadline. Checks grounding + epistemic preservation."""
import json, re, sys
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
from app.advisor.chat import AdvisorService
from app.advisor.context import build_advisor_context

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
ctx = build_advisor_context(analysis, verified, matches, report, plan)
valid_ids = {e.candidate_id for e in report.entries}

class S:  # minimal session stand-in
    data = {"chat": []}

import time as _t; _t.sleep(45)  # ride out the free-tier per-minute limit
svc = AdvisorService(chain)
import sys as _sys
_q = _sys.argv[1] if len(_sys.argv) > 1 else None
questions = [_q] if _q else [
    "Which opportunity should I prioritize and why?",
    "What should I do next?",
    "Why did you say that — what specifically makes it the top choice?",  # follow-up
    "What information about my eligibility is still missing?",
    "The AIMS deadline seems old — is it still open?",
]
known_deadline_values = {e.deadline.value for e in report.entries if e.deadline.value}
for q in questions:
    r = svc.chat(S(), q, ctx, valid_ids, None)
    print("=" * 76)
    print("Q:", q)
    print("A:", r.answer[:500])
    if r.facts_used: print("facts:", *[f"  - {f[:100]}" for f in r.facts_used[:3]], sep="\n")
    if r.uncertainties: print("unc:", *[f"  ? {u[:100]}" for u in r.uncertainties[:3]], sep="\n")
    if r.next_steps: print("next:", *[f"  > {n[:100]}" for n in r.next_steps[:3]], sep="\n")
    # epistemic checks: no invented future dates beyond known verified values
    years = set(re.findall(r"20\d{2}", r.answer))
    allowed = set(re.findall(r"20\d{2}", ctx)) | {"2026", "2027"}
    assert years <= allowed, f"invented year(s): {years - allowed}"
    assert r.referenced_opportunity_ids == [i for i in r.referenced_opportunity_ids
                                            if i in valid_ids]
print("\nEPISTEMIC CHECKS PASSED (no invented years, ids valid, history:",
      len(S.data["chat"]), "messages)")
