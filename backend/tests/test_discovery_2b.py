"""Phase 2B tests: SearchIntent, query generation, multi-query discovery, API."""
import json

import pytest

from backend.app.discovery.base import (DiscoveryService, DiscoveryStatus)
from backend.app.discovery.dedupe import deduplicate, normalize_url
from backend.app.discovery.queries import QueryGenerator
from backend.app.schemas import (OpportunityCandidate, ProfileAnalysis, SearchIntent)
from backend.tests.fakes import FakeSearch


def make_analysis(**sig) -> ProfileAnalysis:
    return ProfileAnalysis(
        goals=sig.pop("goals", ["Fully funded Master's in ML/AI"]),
        search_signals=sig,
        constraints=sig.pop("constraints", [{"kind": "funding_requirement",
                                            "value": "Fully funded",
                                            "explicitly_stated": True}]),
        profile_gaps=sig.pop("gaps", [{"area": "publications",
                                       "why_it_matters": "x", "severity": "high"}]))


FULL_SIG = dict(current_field="Computer Science", target_field="ML/AI",
                target_degree="Master's", funding_requirement="Fully funded",
                expected_graduation="July/August 2027",
                level_of_study_detail="final year BSc")


# ---------------- SearchIntent ----------------

def test_intent_from_full_analysis():
    i = SearchIntent.from_analysis(make_analysis(**FULL_SIG))
    assert i.target_degree == "Master's"
    assert "ML/AI" in i.target_fields
    assert i.funding_requirement == "Fully funded"
    assert "funding_requirement" in i.eligibility_signals
    assert i.constraints == ["Fully funded"]
    assert i.signals_to_explore == ["publications"]


def test_intent_sparse_profile_invents_nothing():
    i = SearchIntent.from_analysis(ProfileAnalysis())
    assert i.geography is None and i.target_degree is None
    assert i.target_fields == [] and i.primary_goal is None
    assert i.funding_requirement is None


def test_intent_geography_only_when_established():
    i = SearchIntent.from_analysis(make_analysis(**FULL_SIG, geography="Europe"))
    assert i.geography == "Europe"
    assert SearchIntent.from_analysis(make_analysis(**FULL_SIG)).geography is None


def test_intent_funding_from_constraint_not_guessed():
    i = SearchIntent.from_analysis(make_analysis(**{k: v for k, v in FULL_SIG.items()
                                                    if k != "funding_requirement"}))
    assert i.funding_requirement is None


def test_intent_goal_falls_back_to_degree_field():
    a = ProfileAnalysis(search_signals={"target_field": "Data Science",
                                        "target_degree": "Master's"})
    i = SearchIntent.from_analysis(a)
    assert i.primary_goal and "Master's" in i.primary_goal and "Data Science" in i.primary_goal


def test_intent_low_severity_gaps_not_explored():
    i = SearchIntent.from_analysis(make_analysis(**FULL_SIG, gaps=[
        {"area": "minor", "why_it_matters": "x", "severity": "low"}]))
    assert i.signals_to_explore == []


# ---------------- Query generation ----------------

def test_queries_multiple_and_unique():
    qs = QueryGenerator().generate(SearchIntent.from_analysis(make_analysis(**FULL_SIG)))
    assert len(qs) >= 3
    texts = [q["query"] for q in qs]
    assert len(set(texts)) == len(texts)          # no duplicates
    assert all(q["theme"] for q in qs)


def test_query_budget_cap_respected():
    qs = QueryGenerator(max_queries=2).generate(
        SearchIntent.from_analysis(make_analysis(**FULL_SIG)))
    assert len(qs) == 2


def test_queries_include_lesser_known_and_funding_themes():
    themes = {q["theme"] for q in QueryGenerator().generate(
        SearchIntent.from_analysis(make_analysis(**FULL_SIG)))}
    assert "lesser_known" in themes
    assert "funding" in themes          # funding first: explicit constraint


def test_geographic_query_only_when_justified():
    with_geo = {q["theme"] for q in QueryGenerator(max_queries=10).generate(
        SearchIntent.from_analysis(make_analysis(**FULL_SIG, geography="Europe")))}
    without_geo = {q["theme"] for q in QueryGenerator(max_queries=10).generate(
        SearchIntent.from_analysis(make_analysis(**FULL_SIG)))}
    assert "geographic" in with_geo and "geographic" not in without_geo


def test_institutional_and_fellowship_themes_present():
    themes = {q["theme"] for q in QueryGenerator(max_queries=10).generate(
        SearchIntent.from_analysis(make_analysis(**FULL_SIG)))}
    assert {"institutional", "fellowship"} <= themes


def test_gap_driven_theme_from_profile():
    themes = {q["theme"] for q in QueryGenerator(max_queries=10).generate(
        SearchIntent.from_analysis(make_analysis(**FULL_SIG)))}
    assert "gap:publications" in themes


def test_sparse_profile_fallback_query():
    qs = QueryGenerator().generate(SearchIntent(primary_goal="funded Master's"))
    assert len(qs) == 1 and qs[0]["theme"] == "broad" and "master" in qs[0]["query"]


def test_totally_empty_intent_no_queries():
    assert QueryGenerator().generate(SearchIntent()) == []


# ---------------- Discovery run ----------------

def test_run_multiple_queries_through_existing_provider():
    svc = DiscoveryService(primary=FakeSearch(behavior="ok"))
    run = svc.discover_run([{"theme": "a", "query": "q1"}, {"theme": "b", "query": "q2"}])
    assert run.status == DiscoveryStatus.SUCCESS
    assert svc.primary.calls == 2                     # every query went through the provider
    assert all(r.status == "ok" for r in run.query_runs)
    assert run.candidates and all(c.source == "live_search" for c in run.candidates)


def test_run_deduplicates_across_queries_preserving_provenance():
    svc = DiscoveryService(primary=FakeSearch(behavior="ok"))
    run = svc.discover_run([{"theme": "a", "query": "q1"}, {"theme": "b", "query": "q2"}])
    urls = [c.url for c in run.candidates]
    assert len(urls) == len(set(urls))                # cross-query dedup happened
    assert all(set(c.found_in_queries) == {"a", "b"} for c in run.candidates)


def test_run_quota_exhaustion_midway_is_partial_with_kept_candidates():
    svc = DiscoveryService(primary=FakeSearch(behavior="ok", quota_after=1))
    run = svc.discover_run([{"theme": "a", "query": "q1"}, {"theme": "b", "query": "q2"}])
    assert run.status == DiscoveryStatus.PARTIAL
    assert run.candidates                            # first query's results kept
    assert run.query_runs[-1].status == "quota_exhausted"


def test_run_quota_exhausted_before_anything_is_budget_exhausted():
    svc = DiscoveryService(primary=FakeSearch(behavior="quota"))
    run = svc.discover_run([{"theme": "a", "query": "q1"}])
    assert run.status == DiscoveryStatus.BUDGET_EXHAUSTED


def test_run_provider_error_on_all_queries_is_unavailable():
    class Broken(FakeSearch):
        def discover(self, query, *, max_results=8):
            raise RuntimeError("boom")
    svc = DiscoveryService(primary=Broken())
    run = svc.discover_run([{"theme": "a", "query": "q1"}, {"theme": "b", "query": "q2"}])
    assert run.status == DiscoveryStatus.PROVIDER_UNAVAILABLE
    assert all(r.status == "provider_error" for r in run.query_runs)


def test_run_no_primary_is_degraded_user_links_only():
    svc = DiscoveryService(primary=None)
    svc.user_links.add_link("https://user.example.org/x")
    run = svc.discover_run([{"theme": "a", "query": "q1"}])
    assert run.status == DiscoveryStatus.DEGRADED
    assert all(c.source == "user_provided" for c in run.candidates)
    assert run.degraded_reason


def test_run_empty_results_reports_no_candidates():
    class Empty(FakeSearch):
        def discover(self, query, *, max_results=8):
            from backend.app.discovery.base import DiscoveryResult
            self.calls += 1
            return DiscoveryResult(candidates=[], live_search_used=True,
                                   provider=self.name, tokens_spent=10)
    run = DiscoveryService(primary=Empty()).discover_run([{"theme": "a", "query": "q1"}])
    assert run.status == DiscoveryStatus.NO_CANDIDATES


def test_run_user_links_merged_but_labeled():
    svc = DiscoveryService(primary=FakeSearch(behavior="ok"))
    svc.user_links.add_link("https://user.example.org/y")
    run = svc.discover_run([{"theme": "a", "query": "q1"}])
    sources = {c.source for c in run.candidates}
    assert sources == {"live_search", "user_provided"}


# ---------------- Dedup unit ----------------

def test_deduup_same_url_different_tracking_params():
    a = OpportunityCandidate(name="A", url="https://org.org/page?utm_source=x")
    b = OpportunityCandidate(name="A (updated)", url="https://www.org.org/page")
    merged = deduplicate([a, b])
    assert len(merged) == 1


def test_dedupe_different_organizations_same_name_not_merged():
    a = OpportunityCandidate(name="Excellence Scholarship", organization="Uni A")
    b = OpportunityCandidate(name="Excellence Scholarship", organization="Uni B")
    assert len(deduplicate([a, b])) == 2


# ---------------- API ----------------

def test_api_discover_success(client, monkeypatch):
    import backend.app.main as m
    monkeypatch.setattr(m, "discovery", DiscoveryService(primary=FakeSearch(behavior="ok")))
    sid = client.post("/api/session").json()["session_id"]
    m.sessions.get(sid).data["profile_analysis"] = make_analysis(**FULL_SIG).model_dump(mode="json")
    r = client.post("/api/discover", json={"session_id": sid})
    assert r.status_code == 200
    b = r.json()
    assert b["status"] == "success"
    assert b["queries"] and b["candidates"]
    assert "UNVERIFIED" in b["note"]
    assert all(c["source"] == "live_search" for c in b["candidates"])
    # stored session-only
    assert m.sessions.get(sid).data["candidates"]


def test_api_discover_requires_session(client):
    assert client.post("/api/discover", json={"session_id": "nope"}).status_code == 404


def test_api_discover_requires_analysis_first(client):
    sid = client.post("/api/session").json()["session_id"]
    r = client.post("/api/discover", json={"session_id": sid})
    assert r.status_code == 400
    assert "profile" in r.json()["error"]["message"]


def test_api_discover_degraded_status_explicit(client, monkeypatch):
    import backend.app.main as m
    monkeypatch.setattr(m, "discovery", DiscoveryService(primary=None))
    sid = client.post("/api/session").json()["session_id"]
    m.sessions.get(sid).data["profile_analysis"] = make_analysis(**FULL_SIG).model_dump(mode="json")
    r = client.post("/api/discover", json={"session_id": sid})
    assert r.status_code == 200 and r.json()["status"] == "degraded"
    assert r.json()["degraded_reason"]
