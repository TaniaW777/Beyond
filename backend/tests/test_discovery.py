from backend.app.discovery.base import DiscoveryService
from backend.app.discovery.groq_search import GroqSearchProvider
from backend.tests.fakes import FakeSearch


def test_live_search_merges_user_links():
    svc = DiscoveryService(primary=FakeSearch(behavior="ok"))
    svc.user_links.add_link("https://example.org/user-found")
    res = svc.discover("AI scholarships Africa")
    assert res.degraded is False
    assert res.live_search_used is True
    sources = {c.source for c in res.candidates}
    assert sources == {"live_search", "user_provided"}


def test_quota_exhaustion_yields_explicit_degraded_state():
    svc = DiscoveryService(primary=FakeSearch(behavior="quota"))
    res = svc.discover("anything")
    assert res.degraded is True
    assert "quota exhausted" in res.degradation_reason
    assert res.live_search_used is False
    # degraded candidates may only be user-provided — never fake 'fresh' discovery
    assert all(c.source == "user_provided" for c in res.candidates)


def test_no_primary_means_degraded():
    svc = DiscoveryService(primary=None)
    svc.user_links.add_link("https://x.example.org/y")
    res = svc.discover("q")
    assert res.degraded and "not configured" in res.degradation_reason
    assert len(res.candidates) == 1


def test_groq_search_budget_guard():
    p = GroqSearchProvider(api_key="k", token_budget=1000)
    p.tokens_spent = 1000  # simulate budget already consumed
    try:
        p.discover("q")
        raise AssertionError("should have raised SearchQuotaExhaustedError")
    except Exception as e:
        assert "already spent" in str(e)


def test_candidate_extraction_from_answer_text():
    p = GroqSearchProvider(api_key="k")
    text = """**1. AIMS AI for Science Master's**
- Host: AIMS
- URL: https://ai.aims.ac.za/
- Funding: fully funded

**2. VLIR-UOS ICP Connect**
- URL: https://www.vliruos.be/en/scholarships
"""
    cands = p._extract_candidates(text)
    urls = [c.url for c in cands]
    assert "https://ai.aims.ac.za/" in urls
    assert any("vliruos" in u for u in urls)
    assert all(c.source == "live_search" for c in cands)
