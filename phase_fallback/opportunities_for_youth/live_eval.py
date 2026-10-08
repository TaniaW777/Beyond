"""Live evaluation: ~20 real OFY posts -> extraction metrics. No LLM, no Groq."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend"))
from provider import OFYPrototype

posts, stats = OFYPrototype(delay_s=0.8).discover(query="scholarship fellowship", limit=20)
n = len(posts)
def rate(field):
    return sum(1 for p in posts if getattr(p, field)) / n if n else 0.0
metrics = {
    "posts_evaluated": n,
    "retrieval_stats": stats,
    "retrieval_success_rate": round(stats["fetched"] / max(1, stats["fetched"] + stats["fetch_failures"]), 3),
    "title_rate": round(rate("title"), 3),
    "organization_rate": round(rate("organization"), 3),
    "type_rate": round(rate("opportunity_type"), 3),
    "deadline_rate": round(rate("deadline_raw"), 3),
    "eligibility_rate": round(rate("eligibility_raw"), 3),
    "funding_rate": round(rate("funding_raw"), 3),
    "destination_rate": round(rate("destination"), 3),
    "official_url_hint_rate": round(rate("official_url_hint"), 3),
    "duplicate_rate": round(stats["duplicates_skipped"] / max(1, stats["feed_urls"] + stats["search_urls"]), 3),
    "error_rate": round(stats["fetch_failures"] / max(1, n + stats["fetch_failures"]), 3),
}
print(json.dumps(metrics, indent=2))
print("\n--- sample extractions ---")
for p in posts[:6]:
    print(f"* {p.title}")
    print(f"    type={p.opportunity_type} dest={p.destination} pub={p.published}")
    print(f"    deadline: {(p.deadline_raw or '-')[:90]}")
    print(f"    funding:  {(p.funding_raw or '-')[:80]}")
    print(f"    hint:     {p.official_url_hint}")
print("\n--- incomplete/problematic ---")
for p in posts:
    if p.extraction_notes or not p.deadline_raw:
        print(f"* {p.title or p.source_url}: notes={p.extraction_notes} deadline={'yes' if p.deadline_raw else 'none'} hint={'yes' if p.official_url_hint else 'NONE'}")
