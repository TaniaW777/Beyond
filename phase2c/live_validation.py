"""ONE bounded live Phase 2C validation: verify 2 real candidates from the
Phase 2B live run (inference + fetch only; no search)."""
import json, sys
sys.path.insert(0, "."); sys.path.insert(0, "..")
from app.config import load_settings
from app.llm.groq import build_chain_from_config
from app.schemas import OpportunityCandidate
from app.verification.extract import EvidenceExtractor
from app.verification.fetcher import SafeHttpFetcher
from app.verification.pipeline import VerificationService

s = load_settings(); s.validate()
chain = build_chain_from_config(s.llm_chain, s.groq_api_key)
svc = VerificationService(fetcher=SafeHttpFetcher(),
                          extractor=EvidenceExtractor(chain))

# Real candidates produced by Phase 2B's live discovery run (2026-10-07)
candidates = [
    OpportunityCandidate(
        candidate_id="c1",
        name="AIMS AI for Science Master's (pan-African portal)",
        organization="African Institute for Mathematical Sciences",
        url="https://ai.aims.ac.za/",
        source="live_search", discovered_via="groq_browser_search",
        raw_details="Google DeepMind AI Master's Scholarships - administered by IIE"),
    OpportunityCandidate(
        candidate_id="c2",
        name="Data Science Africa Summer School 2026",
        organization="Data Science Africa",
        url="https://datascienceafrica.org/dsa-summer-schools/",
        source="live_search", discovered_via="groq_browser_search",
        raw_details="Fully funded master's in AI for Science"),
]
for v in svc.verify_many(candidates, limit=2):
    print("=" * 70)
    print(f"[{v.candidate_id}] {v.candidate.name}")
    print(f"  classification={v.source_classification.value} fetch={v.fetch_status} overall={v.overall_status}")
    print(f"  resolution: {v.resolution_note[:160]}")
    for c in v.claims:
        print(f"  {c.category.value if c.category else c.field:24s} {c.status.value:12s} "
              f"= {(c.value or '(conflict/none)')[:60]}")
        if c.quote: print(f"      quote: {c.quote[:100]}")
        if c.note: print(f"      note: {c.note[:120]}")
    if v.unresolved: print(f"  unresolved: {v.unresolved}")
