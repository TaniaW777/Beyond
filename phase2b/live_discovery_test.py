"""ONE controlled real Groq Browser Search discovery run (Phase 2B).
Bounded: max 3 queries, single run, no retries."""
import json, sys
sys.path.insert(0, "."); sys.path.insert(0, "..")
from app.config import load_settings
from app.schemas import ProfileAnalysis, SearchIntent
from app.discovery.queries import QueryGenerator
from app.discovery.base import DiscoveryService
from app.discovery.groq_search import GroqSearchProvider

s = load_settings(); s.validate()
analysis = ProfileAnalysis.model_validate({
    "goals": ["Fully funded Master's in ML/AI abroad with strong industry links"],
    "search_signals": {"current_field": "Computer Science", "target_field": "ML/AI",
        "target_degree": "Master's", "funding_requirement": "Fully funded",
        "expected_graduation": "July/August 2027", "geography": None,
        "level_of_study_detail": "final year BSc"},
    "constraints": [
        {"kind": "funding_requirement", "value": "Fully funded", "explicitly_stated": True},
        {"kind": "graduation_timing", "value": "July/August 2027", "explicitly_stated": True}],
    "profile_gaps": [{"area": "research/publications", "why_it_matters": "x", "severity": "high"}],
})
intent = SearchIntent.from_analysis(analysis)
print("INTENT:", json.dumps(intent.model_dump()))
queries = QueryGenerator(max_queries=3).generate(intent)
print("\nQUERIES:")
for q in queries: print(" ", q["theme"], "::", q["query"])

provider = GroqSearchProvider(api_key=s.groq_api_key, token_budget=s.discovery_token_budget)
svc = DiscoveryService(primary=provider)
run = svc.discover_run(queries)
print("\nRUN:", run.summary())
for r in run.query_runs:
    print(f"  [{r.status}] {r.theme}: {r.query} -> {r.candidates} cands {r.error[:80]}")
print(f"\nCANDIDATES ({len(run.candidates)}):")
for c in run.candidates:
    print(f"  - {c.name[:70]} | {(c.url or 'NO URL')[:60]} | {c.source} | via {c.discovered_via[:25]} | queries={c.found_in_queries}")
    if c.raw_details: print(f"      raw: {(c.raw_details[:120] or '').strip()}")
verified_marks = [c for c in run.candidates if "verif" in (c.raw_details or "").lower() and "unverified" not in (c.raw_details or "").lower()]
print(f"\nbudget after run: {provider.tokens_spent}/{provider.token_budget}")
