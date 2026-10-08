"""Fallback integration tests: OFY triggers, labeling, dedup, 2C passthrough."""
import json

import pytest

from backend.app.discovery.base import (DiscoveryResult, DiscoveryService,
                                        DiscoveryStatus, SearchQuotaExhaustedError)
from backend.app.discovery.ofy import OfyFallbackProvider, parse_post
from backend.app.schemas import OpportunityCandidate
from backend.tests.fakes import FakeSearch

QUERIES = [{"theme": "a", "query": "q1"}]


def ofy_candidate(cid="f1", url="https://www.lse.ac.uk/apply", name="OFY Opp"):
    return OpportunityCandidate(name=name, url=url, source="curated_source",
                                discovered_via="opportunities_for_youth",
                                candidate_id=cid)


class FakeOFY:
    name = "opportunities_for_youth"

    def __init__(self, behavior="ok"):
        self.behavior = behavior
        self.calls = 0

    def available(self):
        return True

    def discover(self, query, *, max_results=8):
        self.calls += 1
        self.last_query = query
        if self.behavior == "fail":
            raise SearchQuotaExhaustedError("ofy down")
        if self.behavior == "empty":
            from backend.app.discovery.base import SearchQuotaExhaustedError as E
            raise E("ofy: no posts")
        return DiscoveryResult(candidates=[ofy_candidate()], live_search_used=False,
                               provider=self.name)


# 1. Groq succeeds -> OFY NOT called
def test_primary_success_skips_fallback():
    fb = FakeOFY()
    svc = DiscoveryService(primary=FakeSearch(behavior="ok"), fallback=fb)
    run = svc.discover_run(QUERIES, fallback_query="ml masters scholarship")
    assert run.status == DiscoveryStatus.SUCCESS
    assert fb.calls == 0 and run.fallback_used is False


# 2. Groq provider/quota failure -> OFY fallback called
def test_primary_quota_failure_triggers_fallback():
    fb = FakeOFY()
    svc = DiscoveryService(primary=FakeSearch(behavior="quota"), fallback=fb)
    run = svc.discover_run(QUERIES, fallback_query="ml masters scholarship")
    assert fb.calls == 1
    assert fb.last_query == "ml masters scholarship"
    assert run.status == DiscoveryStatus.FALLBACK_SUCCESS
    assert run.fallback_used and run.fallback_provider == "opportunities_for_youth"
    assert all(c.source == "curated_source" for c in run.candidates)


def test_primary_unavailable_all_queries_triggers_fallback():
    class Broken(FakeSearch):
        def discover(self, query, *, max_results=8):
            self.calls += 1
            raise RuntimeError("boom")
    fb = FakeOFY()
    run = DiscoveryService(primary=Broken(), fallback=fb).discover_run(
        QUERIES, fallback_query="q")
    assert run.status == DiscoveryStatus.FALLBACK_SUCCESS


# 3. Groq empty-but-successful -> OFY NOT called, status preserved
def test_empty_primary_success_does_not_trigger_fallback():
    class Empty(FakeSearch):
        def discover(self, query, *, max_results=8):
            self.calls += 1
            return DiscoveryResult(candidates=[], live_search_used=True,
                                   provider=self.name, tokens_spent=10)
    fb = FakeOFY()
    run = DiscoveryService(primary=Empty(), fallback=fb).discover_run(
        QUERIES, fallback_query="q")
    assert run.status == DiscoveryStatus.NO_CANDIDATES
    assert fb.calls == 0 and run.fallback_used is False


# 4. OFY candidates carry curated-source labeling
def test_fallback_candidates_labeled():
    run = DiscoveryService(primary=FakeSearch(behavior="quota"),
                           fallback=FakeOFY()).discover_run(QUERIES)
    assert run.candidates
    for c in run.candidates:
        assert c.source == "curated_source"
        assert c.discovered_via == "opportunities_for_youth"
        assert c.source != "live_search"


# 5. OFY returns nothing -> honest primary_failed_fallback_failed
def test_fallback_empty_reports_honest_failure():
    run = DiscoveryService(primary=FakeSearch(behavior="quota"),
                           fallback=FakeOFY(behavior="empty")).discover_run(QUERIES)
    assert run.status == DiscoveryStatus.PRIMARY_FAILED_FALLBACK_FAILED
    assert run.degraded_reason


# 6. OFY HTTP failure -> no crash, failure status preserved
def test_fallback_http_failure_no_crash():
    run = DiscoveryService(primary=FakeSearch(behavior="quota"),
                           fallback=FakeOFY(behavior="fail")).discover_run(QUERIES)
    assert run.status == DiscoveryStatus.PRIMARY_FAILED_FALLBACK_FAILED


# 7. duplicate opportunity across sources -> existing dedup preserved
def test_cross_source_dedup_preserved():
    class OFYDupe(FakeOFY):
        def discover(self, query, *, max_results=8):
            self.calls += 1
            # same URL as the live-search fake results (org0.example.org)
            return DiscoveryResult(candidates=[
                OpportunityCandidate(name="Fake Opp 0 duplicate", url="https://org0.example.org/program",
                                     source="curated_source",
                                     discovered_via="opportunities_for_youth")],
                live_search_used=False, provider=self.name)
    # primary partially succeeds (1 query ok) then... to mix sources we emulate a
    # budget_exhausted AFTER first query so both live + fallback contribute
    svc = DiscoveryService(primary=FakeSearch(behavior="ok", quota_after=1),
                           fallback=OFYDupe())
    run = svc.discover_run([{"theme": "a", "query": "q1"},
                            {"theme": "b", "query": "q2"}])
    urls = [c.url for c in run.candidates]
    assert len(urls) == len(set(urls)), urls
    statuses = {c.source for c in run.candidates}
    assert statuses <= {"live_search", "curated_source", "user_provided"}


# 8. OFY candidate reaches Phase 2C through the SAME pipeline (no special path)
def test_ofy_candidate_flows_through_existing_verification():
    from backend.app.verification.pipeline import VerificationService
    from backend.app.verification.extract import EvidenceDraft, StaticEvidenceExtractor
    from backend.app.verification.fetcher import FetchResult
    from backend.tests.test_verification_pipeline_api import FakeFetcher, make_candidate
    # take a fallback-produced candidate and verify exactly like any other
    c = ofy_candidate(url="https://aims.ac.za/programmes")
    svc = VerificationService(
        fetcher=FakeFetcher(FetchResult(requested_url="u", final_url="https://aims.ac.za/programmes",
                                        status=200, content_type="text/html",
                                        text="Applications close 6 March 2027.")),
        extractor=StaticEvidenceExtractor([
            EvidenceDraft(category=__import__("backend.app.schemas", fromlist=["ClaimCategory"]).ClaimCategory.DEADLINE,
                          value="6 March 2027", snippet="Applications close 6 March 2027.",
                          source_url="https://aims.ac.za/programmes")]))
    v = svc.verify(c)
    assert v.candidate.source == "curated_source"          # provenance preserved
    assert v.candidate.discovered_via == "opportunities_for_youth"
    dl = next(cl for cl in v.claims if cl.field == "deadline")
    assert dl.status.value == "verified"                    # via the normal 2C path only


# 9. official_url_hint stays a hint before verification
def test_official_url_hint_is_only_a_hint():
    html = ('<html><head><meta property="og:title" content="Fellowship 2027 - Opportunities for Youth"/></head>'
            '<body><article><h3>Funding</h3><p>Stipend available.</p>'
            '<a href="https://example.edu/apply">Apply</a></article></body></html>')
    fields = parse_post(html, "https://opportunitiesforyouth.org/2026/10/08/x/")
    assert fields["official_url_hint"] == "https://example.edu/apply"
    assert "official_url_hint" in fields and fields["official_url_hint"].startswith("https://")
    # the word 'official' must not appear as a claim of authority anywhere
    blob = json.dumps(fields).lower()
    assert "official" not in blob.replace("official_url_hint", "")
    # candidate conversion: URL is the hint, but nothing asserts verification
    cand = OfyFallbackProvider._to_candidate(fields)
    assert cand.source == "curated_source"
    assert cand.raw_details and "verified" not in cand.raw_details.lower()


# 10. existing Phase 2B behavior: no fallback configured -> unchanged statuses
def test_no_fallback_configured_preserves_2b_behavior():
    svc = DiscoveryService(primary=FakeSearch(behavior="quota"))
    run = svc.discover_run(QUERIES)
    assert run.status == DiscoveryStatus.BUDGET_EXHAUSTED
    assert run.fallback_used is False
