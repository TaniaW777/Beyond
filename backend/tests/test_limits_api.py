"""Phase 2B S2 — rate limits, slots and the search budget wired into the API
(spec §11.2, §11.2.1 session-creation atomicity, §11.2.2.2, §11.2.2.4, §12.5).

These tests install the REAL limiter (with a FakeClock), a fresh SessionStore
and real slots; the autouse conftest fixture only provides the disabled
defaults that every other test runs with. No Groq calls: every LLM, search and
fetch is a fake."""
import os
import subprocess
import sys
import threading
from contextlib import ExitStack
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from backend.app import limits
from backend.app.discovery.base import DiscoveryService
from backend.app.limits import FakeClock, Limiter, Slots
from backend.app.llm.base import LLMChain
from backend.app.sessions import SessionStore
from backend.app.verification.extract import EvidenceExtractor, StaticEvidenceExtractor
from backend.app.verification.fetcher import FetchResult
from backend.app.verification.pipeline import VerificationService
from backend.tests.fakes import FakeLLM, FakeSearch
from backend.tests.test_api import _good_analysis_json
from backend.tests.test_discovery_2b import FULL_SIG, make_analysis
from backend.tests.test_limits import in_window, snap
from backend.tests.test_verification_pipeline_api import DRAFTS, OFFICIAL_PAGE

T0 = 50_000.0
SHORT = 0.05
WAIT = 5.0
REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


@pytest.fixture()
def env(monkeypatch):
    import backend.app.main as m
    clock = FakeClock(T0)
    lim = Limiter(clock=clock)
    store = SessionStore(ttl_seconds=3600)
    monkeypatch.setattr(limits, "_limiter", lim)
    monkeypatch.setattr(m, "sessions", store)
    monkeypatch.setattr(m.settings, "trusted_proxy_hops", 1)   # client IP from XFF
    monkeypatch.setattr(m.analyzer, "chain",
                        LLMChain([FakeLLM("fake", content=_good_analysis_json())]))
    return SimpleNamespace(m=m, lim=lim, clock=clock, sessions=store,
                           client=TestClient(m.app, raise_server_exceptions=False))


def H(ip="198.51.100.1"):
    return {"X-Forwarded-For": ip}


PROFILE = {"profile": {"country": "Kenya", "current_degree_program": "BSc CS"}}


def assert_api_error(r, status, code):
    assert r.status_code == status, r.text
    body = r.json()
    assert set(body) == {"error"}
    assert body["error"]["code"] == code
    return body["error"]


def seeded_session(env, **data):
    s = env.sessions.create()
    s.data.update(data)
    return s


def analysis_data():
    return make_analysis(**FULL_SIG).model_dump(mode="json")


# --- limits through the API ----------------------------------------------------------

def test_eleventh_session_across_both_paths_is_rate_limited(env):
    c = env.client
    for i in range(10):
        if i % 2:
            r = c.post("/api/session", headers=H())
        else:
            r = c.post("/api/profile", json={"session_id": None, **PROFILE}, headers=H())
        # POST /api/session answers 201 since B7 (spec 8.2); the profile path 200
        assert r.status_code == (201 if i % 2 else 200) and r.json()["session_id"]
        env.clock.advance(10)
    # B2 (spec rev 118 §6.2): an unknown session is a 404 and creates nothing,
    # so it doesn't count toward the creation limit
    r = c.post("/api/profile", json={"session_id": "gone", **PROFILE}, headers=H())
    assert_api_error(r, 404, "session_not_found")
    r = c.post("/api/profile", json={"session_id": None, **PROFILE}, headers=H())
    err = assert_api_error(r, 429, "rate_limited")
    assert err["detail"] == {"limit": "session_create", "scope": "ip"}
    assert err["retryable"] is True
    assert r.headers["Retry-After"] == str(3600 - 100)
    assert "Please try again in" in err["message"]
    assert_api_error(c.post("/api/session", headers=H()), 429, "rate_limited")
    assert env.sessions.count() == 10
    assert c.post("/api/session", headers=H("198.51.100.2")).status_code == 201


def _discover_env(env, monkeypatch):
    monkeypatch.setattr(env.m, "discovery", DiscoveryService(primary=FakeSearch()))


def test_third_discovery_per_session_and_fifth_per_ip(env, monkeypatch):
    _discover_env(env, monkeypatch)
    c = env.client
    s1, s2, s3 = (seeded_session(env, profile_analysis=analysis_data()) for _ in range(3))
    assert c.post("/api/discover", json={"session_id": s1.id}, headers=H()).status_code == 200
    env.clock.advance(100)
    assert c.post("/api/discover", json={"session_id": s1.id}, headers=H()).status_code == 200
    env.clock.advance(50)
    r = c.post("/api/discover", json={"session_id": s1.id}, headers=H())
    err = assert_api_error(r, 429, "rate_limited")
    assert err["detail"] == {"limit": "discover", "scope": "session"}
    assert r.headers["Retry-After"] == str(3600 - 150)
    for _ in range(2):
        assert c.post("/api/discover", json={"session_id": s2.id}, headers=H()).status_code == 200
    env.clock.advance(25)
    r = c.post("/api/discover", json={"session_id": s3.id}, headers=H())   # 5th from the IP
    err = assert_api_error(r, 429, "rate_limited")
    assert err["detail"] == {"limit": "discover", "scope": "ip"}
    assert r.headers["Retry-After"] == str(3600 - 175)
    assert "s3" not in env.lim.snapshot().session_store and \
        s3.id not in env.lim.snapshot().session_store   # rejected: nothing recorded
    assert "candidates" not in s3.data


def test_601st_request_is_rate_limited_and_health_still_ok(env):
    c = env.client
    for _ in range(600):
        assert c.get("/api/status", headers=H()).status_code == 200
    r = c.get("/api/status", headers=H())
    err = assert_api_error(r, 429, "rate_limited")
    assert err["detail"] == {"limit": "general", "scope": "ip"}
    assert int(r.headers["Retry-After"]) == 3600
    for _ in range(5):
        h = c.get("/health", headers=H())
        assert h.status_code == 200 and h.json() == {"status": "ok", "phase": "1-foundation"}
    assert_api_error(c.post("/api/session", headers=H()), 429, "rate_limited")
    assert in_window(env.lim, "ip", "198.51.100.1", "general") == 600


def test_status_reports_rate_limits_without_secrets(env):
    body = env.client.get("/api/status", headers=H()).json()
    rl = body["rate_limits"]
    assert rl["enabled"] is True
    assert rl["limits"]["per_ip"]["general"] == 600
    assert rl["limits"]["per_session"]["discover"] == 2
    assert rl["slots"] == {"search": 1, "llm": 3, "verify": 2}
    assert rl["search_budget_remaining"] == limits.get_search_budget().remaining()
    assert "test-key-only" not in str(body)


def test_501st_session_is_server_at_capacity(env):
    for _ in range(500):
        env.sessions.create()
    r = env.client.post("/api/session", headers=H())
    err = assert_api_error(r, 503, "server_at_capacity")
    assert err["detail"] == {"resource": "sessions"}
    assert r.headers["Retry-After"] == "60"
    assert "maximum number of active sessions" in err["message"]
    assert env.sessions.count() == 500


def test_session_cap_and_full_key_store_have_different_resource(env, monkeypatch):
    for _ in range(500):
        env.sessions.create()
    cap = assert_api_error(env.client.post("/api/session", headers=H()), 503,
                           "server_at_capacity")
    small = Limiter(clock=env.clock, ip_capacity=1)
    monkeypatch.setattr(limits, "_limiter", small)
    assert env.client.get("/api/status", headers=H("203.0.113.1")).status_code == 200
    env.clock.advance(40)
    r = env.client.get("/api/status", headers=H("203.0.113.2"))   # unseen IP, store full
    full = assert_api_error(r, 503, "server_at_capacity")
    assert full["detail"] == {"resource": "rate_limit_tracking"}
    assert cap["detail"]["resource"] != full["detail"]["resource"]
    assert full["message"] != cap["message"]
    assert r.headers["Retry-After"] == str(3600 - 40)
    assert env.client.get("/api/status", headers=H("203.0.113.1")).status_code == 200


def test_max_queries_limited_to_1_to_4(env, monkeypatch):
    _discover_env(env, monkeypatch)
    s = seeded_session(env, profile_analysis=analysis_data())
    for bad in (0, 5, 10):
        r = env.client.post("/api/discover", json={"session_id": s.id, "max_queries": bad},
                            headers=H())
        assert r.status_code == 422
    assert in_window(env.lim, "session", s.id, "discover") == 0
    r = env.client.post("/api/discover", json={"session_id": s.id, "max_queries": 1},
                        headers=H())
    assert r.status_code == 200 and len(r.json()["queries"]) == 1


# --- shared search budget --------------------------------------------------------------

class CountingSearch(FakeSearch):
    pass


class FakeOFY:
    name = "opportunities_for_youth"

    def available(self):
        return True

    def discover(self, query, *, max_results=8):
        from backend.app.discovery.base import DiscoveryResult
        from backend.app.schemas import OpportunityCandidate
        return DiscoveryResult(candidates=[OpportunityCandidate(
            name="Curated Lead", url="https://www.lse.ac.uk/apply", source="curated_source",
            discovered_via="opportunities_for_youth")], live_search_used=False,
            provider=self.name)


def test_budget_exhausted_precheck_starts_no_search(env, monkeypatch):
    primary = CountingSearch()
    monkeypatch.setattr(env.m, "discovery", DiscoveryService(primary=primary, fallback=FakeOFY()))
    budget = limits.get_search_budget()
    budget.record(budget.total - budget.threshold() + 1)        # remaining < threshold
    s = seeded_session(env, profile_analysis=analysis_data())
    r = env.client.post("/api/discover", json={"session_id": s.id}, headers=H())
    assert r.status_code == 200
    b = r.json()
    assert b["status"] == "budget_exhausted" and b["shared_budget_exhausted"] is True
    assert primary.calls == 0 and b["query_runs"] == []
    assert b["slot_busy"] is False and b["retry_after_s"] is None
    assert b["candidates"] and all(c["source"] == "curated_source" for c in b["candidates"])
    # the individual limits passed and were counted; the pre-check still applied
    assert in_window(env.lim, "session", s.id, "discover") == 1


def test_budget_with_room_runs_searches(env, monkeypatch):
    primary = CountingSearch()
    monkeypatch.setattr(env.m, "discovery", DiscoveryService(primary=primary))
    budget = limits.get_search_budget()
    budget.record(budget.total - budget.threshold())            # exactly the threshold left
    s = seeded_session(env, profile_analysis=analysis_data())
    b = env.client.post("/api/discover", json={"session_id": s.id}, headers=H()).json()
    assert b["status"] == "success" and primary.calls >= 1
    assert b["shared_budget_exhausted"] is False


def _groq_transport(monkeypatch, *, tokens=100, http_status=None):
    """Fake transport for the real GroqSearchProvider: either a 200 answer
    spending ``tokens``, or an HTTPError with ``http_status`` (e.g. Groq 429)."""
    import io
    import json
    import urllib.error
    import urllib.request
    calls = []

    class Resp:
        def read(self):
            return json.dumps({"choices": [{"message": {"content":
                               "1. Real Opportunity Program https://org.example.org/p"}}],
                               "usage": {"total_tokens": tokens}}).encode()

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    def fake_urlopen(req, timeout=None):
        calls.append(req.full_url)
        if http_status is not None:
            raise urllib.error.HTTPError(req.full_url, http_status, "quota", {},
                                         io.BytesIO(b""))
        return Resp()

    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)
    return calls


def _discover(env, s):
    r = env.client.post("/api/discover", json={"session_id": s.id}, headers=H())
    assert r.status_code == 200
    return r.json()


def test_provider_quota_with_fallback_is_not_budget_exhausted(env, monkeypatch):
    """Groq's own 429 (provider quota): existing handling, curated leads kept,
    never reported as Beyond's shared budget."""
    from backend.app.discovery.groq_search import GroqSearchProvider
    calls = _groq_transport(monkeypatch, http_status=429)
    monkeypatch.setattr(env.m, "discovery", DiscoveryService(
        primary=GroqSearchProvider("k"), fallback=FakeOFY()))
    s = seeded_session(env, profile_analysis=analysis_data())
    b = _discover(env, s)
    assert len(calls) == 1                                # Groq was reached and refused
    assert b["status"] == "fallback_success"
    assert b["shared_budget_exhausted"] is False
    assert b["fallback_used"] is True and b["fallback_provider"] == "opportunities_for_youth"
    assert b["candidates"] and all(c["source"] == "curated_source" for c in b["candidates"])
    # DQ3: the refused query failed; the later planned queries are recorded as
    # explicitly skipped by the rate limit, not as failures or unattempted.
    statuses = [r["status"] for r in b["query_runs"]]
    assert statuses[0] == "quota_exhausted"
    assert len(statuses) > 1
    assert statuses[1:] == ["skipped_rate_limited"] * (len(statuses) - 1)
    # DQ6 persists a safe error category instead of the raw provider message,
    # so no provider text or secret can leak into session state.
    assert b["query_runs"][0]["error_category"] == "rate_limited"
    assert b["query_runs"][0]["http_status"] == 429
    # a fake provider raising the generic quota error is treated the same way
    monkeypatch.setattr(env.m, "discovery", DiscoveryService(
        primary=FakeSearch(behavior="quota"), fallback=FakeOFY()))
    b = _discover(env, seeded_session(env, profile_analysis=analysis_data()))
    assert b["status"] == "fallback_success" and b["shared_budget_exhausted"] is False


def test_provider_quota_without_fallback_keeps_existing_handling(env, monkeypatch):
    """No curated fallback configured: the pre-S2 provider-quota status of
    discover_run is unchanged (test_ofy_fallback #10); the shared flag stays false."""
    from backend.app.discovery.groq_search import GroqSearchProvider
    _groq_transport(monkeypatch, http_status=429)
    monkeypatch.setattr(env.m, "discovery", DiscoveryService(primary=GroqSearchProvider("k")))
    b = _discover(env, seeded_session(env, profile_analysis=analysis_data()))
    assert b["status"] == "budget_exhausted"              # unchanged discover_run status
    assert b["shared_budget_exhausted"] is False
    assert b["fallback_used"] is False and b["candidates"] == []


def test_shared_budget_stop_with_fallback_reports_budget_exhausted(env, monkeypatch):
    """Beyond's shared budget stops the search inside the run (the provider's
    guard): budget_exhausted + shared flag, curated leads kept and labeled."""
    from backend.app.discovery.groq_search import GroqSearchProvider
    calls = _groq_transport(monkeypatch)
    monkeypatch.setattr(env.m, "discovery", DiscoveryService(
        primary=GroqSearchProvider("k", token_budget=5_000), fallback=FakeOFY()))
    limits.get_search_budget().record(5_000)              # pre-check passes (195k left)
    b = _discover(env, seeded_session(env, profile_analysis=analysis_data()))
    assert calls == []                                    # no search reached Groq
    assert b["status"] == "budget_exhausted"
    assert b["shared_budget_exhausted"] is True
    assert b["fallback_used"] is True
    assert b["candidates"] and all(c["source"] == "curated_source" for c in b["candidates"])
    assert [r["status"] for r in b["query_runs"]] == ["quota_exhausted"]
    # Beyond's own shared budget is a distinct category from a provider 429.
    assert b["query_runs"][0]["error_category"] == "shared_budget_exhausted"
    assert b["query_runs"][0]["http_status"] is None


def test_shared_budget_stop_after_live_results_is_partial(env, monkeypatch):
    """The shared budget runs out mid-run: live results kept (partial, no
    fallback), and the flag says the shared budget prevented later searches."""
    from backend.app.discovery.groq_search import GroqSearchProvider
    monkeypatch.setattr(limits, "_search_budget", limits.SearchBudget(20_000))
    calls = _groq_transport(monkeypatch, tokens=20_000)
    fb = FakeOFY()
    monkeypatch.setattr(env.m, "discovery", DiscoveryService(
        primary=GroqSearchProvider("k", token_budget=20_000), fallback=fb))
    b = _discover(env, seeded_session(env, profile_analysis=analysis_data()))
    assert len(calls) == 1
    assert b["status"] == "partial"
    assert b["shared_budget_exhausted"] is True
    assert b["fallback_used"] is False
    assert b["candidates"] and all(c["source"] == "live_search" for c in b["candidates"])
    assert [r["status"] for r in b["query_runs"]][:2] == ["ok", "quota_exhausted"]


def test_provider_quota_after_live_results_is_partial_not_shared(env, monkeypatch):
    from backend.tests.fakes import FakeSearch as FS
    monkeypatch.setattr(env.m, "discovery", DiscoveryService(
        primary=FS(quota_after=1), fallback=FakeOFY()))
    b = _discover(env, seeded_session(env, profile_analysis=analysis_data()))
    assert b["status"] == "partial" and b["shared_budget_exhausted"] is False
    assert all(c["source"] == "live_search" for c in b["candidates"])


def test_search_busy_response_has_retry_after(env, monkeypatch):
    from backend.tests.test_slots import BusySearch
    monkeypatch.setattr(env.m, "discovery", DiscoveryService(primary=BusySearch(),
                                                             fallback=FakeOFY()))
    s = seeded_session(env, profile_analysis=analysis_data())
    r = env.client.post("/api/discover", json={"session_id": s.id}, headers=H())
    assert r.status_code == 200 and r.headers["Retry-After"] == "30"
    b = r.json()
    assert b["status"] == "search_busy" and b["slot_busy"] is True
    assert b["retry_after_s"] == 30 and b["fallback_used"] is True
    assert all(c["source"] == "curated_source" for c in b["candidates"])


# --- busy versus quota (§11.2.2.2) --------------------------------------------------

@pytest.fixture()
def held_llm(monkeypatch):
    slots = Slots(wait_s={"llm": SHORT})
    monkeypatch.setattr(limits, "_slots", slots)
    with ExitStack() as stack:
        for _ in range(3):
            stack.enter_context(slots.hold("llm"))
        yield slots
    assert slots.free("llm") == 3


def assert_busy(r, slot, retry="15"):
    err = assert_api_error(r, 429, "busy")
    assert err["detail"] == {"slot": slot} and err["retryable"] is True
    assert r.headers["Retry-After"] == retry


def test_profile_busy_is_429_and_stores_nothing(env, held_llm):
    s = env.sessions.create()
    r = env.client.post("/api/profile", json={"session_id": s.id, **PROFILE}, headers=H())
    assert_busy(r, "llm")
    assert s.data["profile"] is None and "profile_analysis" not in s.data
    r = env.client.post("/api/profile", json={"session_id": None, **PROFILE}, headers=H())
    assert_busy(r, "llm")
    assert "session_id" not in r.text and env.sessions.count() == 1   # new one removed


def test_profile_quota_keeps_old_503(env, monkeypatch):
    monkeypatch.setattr(env.m.analyzer, "chain", LLMChain([
        FakeLLM("p1", behavior="rate_limited"), FakeLLM("p2", behavior="unavailable")]))
    r = env.client.post("/api/profile", json={"session_id": None, **PROFILE}, headers=H())
    assert r.status_code == 503
    assert r.json()["error"]["code"] == "analysis_unavailable"      # B7 envelope


def _advisor_session(env, monkeypatch, chain):
    from backend.tests.test_advisor_2g import GOOD_REPLY, build_context_parts
    monkeypatch.setattr(env.m.advisor_service, "chain",
                        chain or LLMChain([FakeLLM("f", content=GOOD_REPLY)]))
    p, opps, matches, report, plan = build_context_parts()
    return seeded_session(
        env, profile_analysis=p.model_dump(mode="json"),
        verified=[o.model_dump(mode="json") for o in opps],
        matches=[x.model_dump(mode="json") for x in matches],
        report=report.model_dump(mode="json"), action_plan=plan.model_dump(mode="json"))


def test_advisor_busy_is_429_and_history_unchanged(env, monkeypatch, held_llm):
    s = _advisor_session(env, monkeypatch, None)
    r = env.client.post("/api/advisor/chat", json={"session_id": s.id, "message": "q"},
                        headers=H())
    assert_busy(r, "llm")
    assert s.data["chat"] == []


def test_advisor_quota_keeps_old_503(env, monkeypatch):
    s = _advisor_session(env, monkeypatch, LLMChain([FakeLLM("a", behavior="unavailable")]))
    r = env.client.post("/api/advisor/chat", json={"session_id": s.id, "message": "q"},
                        headers=H())
    assert r.status_code == 503 and r.json()["error"]["code"] == "advisor_unavailable"


def test_advisor_success_with_real_limiter(env, monkeypatch):
    s = _advisor_session(env, monkeypatch, None)
    r = env.client.post("/api/advisor/chat", json={"session_id": s.id, "message": "q"},
                        headers=H())
    assert r.status_code == 200
    assert in_window(env.lim, "session", s.id, "advisor") == 1


# --- verification atomicity (§11.2.2.4) ------------------------------------------------

def candidates_data():
    from backend.tests.test_verification_pipeline_api import make_candidate
    return [make_candidate(candidate_id="c1").model_dump(mode="json"),
            make_candidate(candidate_id="c2", name="Second Programme",
                           url="https://www.sun.ac.za/english/x").model_dump(mode="json"),
            make_candidate(candidate_id="c3", name="Third Programme",
                           url="https://www.uct.ac.za/y").model_dump(mode="json")]


class ScriptedFetcher:
    def __init__(self, on_fetch=None):
        self.calls = 0
        self.on_fetch = on_fetch

    def fetch(self, url):
        self.calls += 1
        if self.on_fetch:
            self.on_fetch(self.calls)
        return FetchResult(requested_url=url, final_url=url, status=200,
                           content_type="text/html", text=OFFICIAL_PAGE)


def _verify_env(env, monkeypatch, fetcher, extractor=None, prior=None):
    slots = Slots(wait_s={"verify": SHORT, "llm": SHORT})
    monkeypatch.setattr(limits, "_slots", slots)
    monkeypatch.setattr(env.m, "verification_service", VerificationService(
        fetcher=fetcher, extractor=extractor or StaticEvidenceExtractor(DRAFTS)))
    # B6: verification takes only the run's selected candidates
    s = seeded_session(env, candidates=candidates_data(), selected_ids=["c1", "c2", "c3"])
    if prior is not None:
        s.data["verified"] = prior
    return s, slots


def _verify(env, s, ids=("c1", "c2")):
    """The request under test checks two candidates (an all-or-nothing request)."""
    return env.client.post("/api/verify", json={"session_id": s.id, "candidate_ids": list(ids)},
                           headers=H())


def _prior_results(env, monkeypatch):
    """Results committed by an earlier successful request (case 5). Since B6 an
    already-verified ID is answered from the cache, so the earlier request
    verified a different candidate (c3) than the failing request (c1, c2)."""
    s, _ = _verify_env(env, monkeypatch, ScriptedFetcher())
    r = _verify(env, s, ids=["c3"])
    assert r.status_code == 200 and r.json()["verified"]["candidate_id"] == "c3"
    return s.data["verified"]


def _assert_failed_atomically(r, s, before, slots, slot):
    assert_busy(r, slot)
    assert "verified" not in r.json()
    assert s.data.get("verified") == before          # deep-equal to the snapshot
    assert slots.free("verify") == 2 and slots.free("llm") == 3


def _assert_failed_temporarily(r, s, before, slots, failed_ids):
    """B6 (spec 7.4, 11.2.7): extraction that couldn't run (busy llm slot or
    provider quota) is a temporary failure: 503, recorded in
    verification_failures, never in verified; the request stays atomic."""
    err = assert_api_error(r, 503, "verification_temporarily_unavailable")
    assert err["retryable"] is True and err["detail"] == {"candidate_ids": failed_ids}
    assert r.headers["Retry-After"] == "5"
    assert s.data.get("verified") == before          # deep-equal to the snapshot
    assert sorted(s.data["verification_failures"]) == sorted(failed_ids)
    assert all(s.data["verification_failures"][i]["attempts"] == 1 for i in failed_ids)
    assert slots.free("verify") == 2 and slots.free("llm") == 3


@pytest.mark.parametrize("with_prior", [False, True])
def test_verify_contention_before_first_candidate(env, monkeypatch, with_prior):
    prior = _prior_results(env, monkeypatch) if with_prior else None
    fetcher = ScriptedFetcher()
    s, slots = _verify_env(env, monkeypatch, fetcher, prior=prior)
    before = s.data.get("verified")
    import copy
    frozen = copy.deepcopy(before)
    with ExitStack() as stack:
        for _ in range(2):
            stack.enter_context(slots.hold("verify"))
        r = _verify(env, s)
    assert fetcher.calls == 0                       # the verifier never ran
    _assert_failed_atomically(r, s, frozen, slots, "verify")


@pytest.mark.parametrize("with_prior", [False, True])
def test_verify_contention_after_first_candidate(env, monkeypatch, with_prior):
    import copy
    prior = _prior_results(env, monkeypatch) if with_prior else None
    holder = {}

    def on_fetch(n):
        if n != 1:
            return
        slot = limits.get_slots()._slots["verify"]
        assert slot.acquire(0)                      # take the one free verify slot
        holder["held"] = 1
        # a second contender queues (FIFO) for the slot this request releases
        t = threading.Thread(target=lambda: holder.update(
            second=slot.acquire(WAIT)))
        t.start()
        holder["thread"] = t
        with slot._cond:
            assert slot._cond.wait_for(lambda: len(slot._queue) >= 1, WAIT)

    fetcher = ScriptedFetcher(on_fetch)
    s, slots = _verify_env(env, monkeypatch, fetcher, prior=prior)
    frozen = copy.deepcopy(s.data.get("verified"))
    r = _verify(env, s)
    holder["thread"].join(WAIT)
    assert holder["second"] is True and fetcher.calls == 1   # 2nd candidate never started
    slot = slots._slots["verify"]
    slot.release()
    slot.release()
    _assert_failed_atomically(r, s, frozen, slots, "verify")


@pytest.mark.parametrize("with_prior", [False, True])
def test_verify_llm_busy_during_second_extraction(env, monkeypatch, with_prior):
    import copy
    prior = _prior_results(env, monkeypatch) if with_prior else None
    taken = []

    def on_fetch(n):
        if n == 2:                                  # all llm slots busy elsewhere
            slot = limits.get_slots()._slots["llm"]
            for _ in range(3):
                assert slot.acquire(0)
                taken.append(1)

    llm = FakeLLM("p1", content='{"evidence": []}')
    s, slots = _verify_env(env, monkeypatch, ScriptedFetcher(on_fetch),
                           extractor=EvidenceExtractor(LLMChain([llm])), prior=prior)
    frozen = copy.deepcopy(s.data.get("verified"))
    r = _verify(env, s)
    assert llm.calls == 1 and len(taken) == 3       # 1st extraction ran, 2nd was busy
    for _ in taken:
        slots._slots["llm"].release()
    _assert_failed_temporarily(r, s, frozen, slots, ["c2"])


def test_verify_quota_keeps_no_claims_warning(env, monkeypatch):
    """Provider quota during extraction. S2 kept "no claims plus a warning"; B6
    (spec 11.2.7) makes it a temporary failure: nothing is stored as a final
    "unverified" result, and the reason is recorded for the retry."""
    s, slots = _verify_env(env, monkeypatch, ScriptedFetcher(), extractor=EvidenceExtractor(
        LLMChain([FakeLLM("p1", behavior="unavailable")])))
    r = _verify(env, s)
    _assert_failed_temporarily(r, s, None, slots, ["c1", "c2"])
    assert all("LLM capacity exhausted" in f["reason"]
               for f in s.data["verification_failures"].values())


# --- session creation atomicity (§11.2.1) ------------------------------------------------

CREATION_PATHS = [
    ("post", "/api/session", None),
    ("post", "/api/profile", {"session_id": None, **PROFILE}),
]


def fail_in_group2(env, exc):
    """A before-commit hook that fails only in the admission that created a
    session (the general admission, group 1, commits first and is left alone)."""
    def hook():
        if len(env.sessions._sessions) > 0:
            raise exc
    return hook


def _create(env, path, body, ip="198.51.100.1"):
    return env.client.post(path, json=body, headers=H(ip)) if body is not None \
        else env.client.post(path, headers=H(ip))


@pytest.mark.parametrize("method,path,body", CREATION_PATHS)
def test_session_cap_rejection_records_nothing(env, method, path, body):
    for _ in range(500):
        env.sessions.create()
    r = _create(env, path, body)
    assert_api_error(r, 503, "server_at_capacity")
    assert in_window(env.lim, "ip", "198.51.100.1", "session_create") == 0
    assert in_window(env.lim, "ip", "198.51.100.1", "profile") == 0
    assert in_window(env.lim, "ip", "198.51.100.1", "general") == 1   # group 1 stays
    assert env.sessions.count() == 500


@pytest.mark.parametrize("method,path,body", CREATION_PATHS)
def test_session_creation_failure_leaves_no_session_or_records(env, monkeypatch,
                                                               method, path, body):
    def boom():
        raise RuntimeError("create failed")

    monkeypatch.setattr(env.sessions, "create", boom)
    r = _create(env, path, body)
    assert_api_error(r, 500, "internal_error")
    assert "session_id" not in r.text
    assert env.sessions.count() == 0
    assert in_window(env.lim, "ip", "198.51.100.1", "session_create") == 0


@pytest.mark.parametrize("method,path,body", CREATION_PATHS)
def test_session_creation_commit_failure_leaves_no_session_or_limiter_records(
        env, method, path, body):
    before = snap(env.lim)
    calls = []

    def fail_before_commit():
        n = len(env.sessions._sessions)
        calls.append(n)
        if n:                                     # group 2: the session exists now
            raise MemoryError("injected after create, before commit")

    env.lim._before_commit_hook = fail_before_commit
    r = _create(env, path, body)
    assert calls == [0, 1]                        # group 1 committed, group 2 failed
    assert_api_error(r, 500, "internal_error")
    assert "session_id" not in r.text
    assert env.sessions.count() == 0              # compensated
    ip_after, sess_after = snap(env.lim)
    # only group 1 (general) was recorded, by its own earlier commit
    assert [k for k, *_ in ip_after] == ["198.51.100.1"]
    assert set(ip_after[0][3]) == {"general"}
    assert sess_after == before[1]


@pytest.mark.parametrize("method,path,body", CREATION_PATHS)
def test_no_capacity_consumed_after_failed_admission(env, monkeypatch, method, path, body):
    env.lim._before_commit_hook = fail_in_group2(env, RuntimeError("x"))
    assert _create(env, path, body).status_code == 500
    env.lim._before_commit_hook = None
    for _ in range(10):
        assert _create(env, path, body).status_code in (200, 201)   # 201: POST /api/session (B7)
    assert_api_error(_create(env, path, body), 429, "rate_limited")   # exactly at 11
    assert env.sessions.count() == 10


@pytest.mark.parametrize("method,path,body", CREATION_PATHS)
def test_compensation_failure_leaves_limiter_consistent_and_orphan_expires(
        env, monkeypatch, method, path, body):
    import backend.app.sessions as sessions_module
    before_sessions = snap(env.lim)[1]

    def delete_fails(sid):
        raise MemoryError("delete failed too")

    env.lim._before_commit_hook = fail_in_group2(env, RuntimeError("commit failed"))
    monkeypatch.setattr(env.sessions, "delete", delete_fails)
    r = _create(env, path, body)
    assert_api_error(r, 500, "internal_error")
    assert "session_id" not in r.text
    assert in_window(env.lim, "ip", "198.51.100.1", "session_create") == 0
    assert snap(env.lim)[1] == before_sessions
    assert env.sessions.count() == 1              # the orphan, never handed out
    later = sessions_module.time.monotonic() + 3600 + 1
    monkeypatch.setattr(sessions_module, "time", SimpleNamespace(monotonic=lambda: later))
    assert env.sessions.count() == 0              # expired after the TTL


@pytest.mark.parametrize("failure", ["prepare", "create", "commit", "compensation"])
@pytest.mark.parametrize("method,path,body", CREATION_PATHS)
def test_failed_admission_never_returns_success_response(env, monkeypatch, failure,
                                                         method, path, body):
    if failure == "prepare":
        original = Limiter.admit

        def admit_with_prepare_failure(self, *a, **k):
            def hook(what):
                raise MemoryError("prepare failed")
            self._prepare_hook = hook
            try:
                return original(self, *a, **k)
            finally:
                self._prepare_hook = None

        monkeypatch.setattr(Limiter, "admit", admit_with_prepare_failure)
    elif failure == "create":
        monkeypatch.setattr(env.sessions, "create",
                            lambda: (_ for _ in ()).throw(MemoryError("create")))
    else:
        env.lim._before_commit_hook = fail_in_group2(env, MemoryError("commit"))
        if failure == "compensation":
            monkeypatch.setattr(env.sessions, "delete",
                                lambda sid: (_ for _ in ()).throw(MemoryError("delete")))
    before_sessions = snap(env.lim)[1]
    r = _create(env, path, body)
    assert not 200 <= r.status_code < 300
    assert r.status_code == 500
    assert "session_id" not in r.text
    assert in_window(env.lim, "ip", "198.51.100.1", "session_create") == 0
    assert snap(env.lim)[1] == before_sessions


# --- always on by default (§11.2.6) ------------------------------------------------------------

def test_limiter_enabled_by_default_in_a_separate_interpreter():
    code = (
        "import os\n"
        "os.environ.setdefault('GROQ_API_KEY', 'test-key-only')\n"
        "from fastapi.testclient import TestClient\n"
        "import backend.app.main as m\n"
        "from backend.app import limits\n"
        "assert limits.get_limiter().enabled is True\n"
        "c = TestClient(m.app)\n"
        "codes = [c.post('/api/session').status_code for _ in range(11)]\n"
        "assert codes == [201] * 10 + [429], codes\n"
        "assert c.get('/api/status').json()['rate_limits']['enabled'] is True\n"
        "print('LIMITER_ON')\n")
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", GROQ_API_KEY="test-key-only")
    env.pop("TRUSTED_PROXY_HOPS", None)
    out = subprocess.run([sys.executable, "-c", code], cwd=REPO_ROOT, env=env,
                         capture_output=True, text=True, timeout=120)
    assert out.returncode == 0, out.stderr[-2000:]
    assert "LIMITER_ON" in out.stdout
