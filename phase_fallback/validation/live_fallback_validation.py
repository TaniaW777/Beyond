"""Controlled live validation of the OFY fallback integration.
A: primary Groq path exercised via the real provider state (no quota spent:
   status checked without a live search call — the code path is covered by
   the mocked tests; here we confirm wiring).
B: forced fallback via test seam (quota-failing primary) -> REAL OFY retrieval.
C: one real OFY candidate -> REAL Phase 2C verification (fetch + LLM).
"""
import json, sys
sys.path.insert(0, "."); sys.path.insert(0, "..")
from app.config import load_settings
from app.llm.groq import build_chain_from_config
from app.discovery.base import DiscoveryService, SearchQuotaExhaustedError
from app.discovery.ofy import OfyFallbackProvider
from app.verification.extract import EvidenceExtractor
from app.verification.fetcher import SafeHttpFetcher
from app.verification.pipeline import VerificationService

s = load_settings(); s.validate()

# A: primary provider wiring unchanged (no live search call, no quota spent)
from app.main import discovery as wired  # the production-wired service
print("A. primary:", type(wired.primary).__name__ if wired.primary else None,
      "| fallback:", type(wired.fallback).__name__)
assert wired.fallback is not None and wired.primary is not None

# B: seam-forced fallback (quota-failing primary) -> real OFY retrieval
class QuotaPrimary:
    name = "groq_browser_search"
    def available(self): return True
    def discover(self, q, *, max_results=8):
        raise SearchQuotaExhaustedError("simulated quota exhaustion (test seam)")
svc = DiscoveryService(primary=QuotaPrimary(), fallback=OfyFallbackProvider(max_posts=3))
run = svc.discover_run([{"theme": "broad", "query": "ml master scholarship"}],
                       fallback_query="machine learning master scholarship")
print(f"\nB. status={run.status.value} fallback_used={run.fallback_used} "
      f"provider={run.fallback_provider} candidates={len(run.candidates)}")
for c in run.candidates:
    print(f"   - [{c.source}] {c.name[:70]} | hint={c.url[:60]}")
assert run.status.value == "fallback_success" and run.candidates
assert all(c.source == "curated_source" for c in run.candidates)

# C: one OFY candidate -> the REAL existing 2C pipeline (fetch + LLM, no search)
chain = build_chain_from_config(s.llm_chain, s.groq_api_key)
verifier = VerificationService(fetcher=SafeHttpFetcher(), extractor=EvidenceExtractor(chain))
target = next(c for c in run.candidates if c.url)
target.candidate_id = "f1"
v = verifier.verify(target)
print(f"\nC. verified run: overall={v.overall_status} classification="
      f"{v.source_classification.value} fetch={v.fetch_status} claims={len(v.claims)}")
for cl in v.claims[:6]:
    print(f"   {cl.field:26s} {cl.status.value:12s} = {(cl.value or '-')[:55]}")
print(f"   provenance preserved: source={v.candidate.source} via={v.candidate.discovered_via}")
assert v.candidate.source == "curated_source"          # never relabeled
print("\nLIVE FALLBACK VALIDATION PASSED")
