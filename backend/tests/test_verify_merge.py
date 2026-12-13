"""Phase 2B B6 — verification per candidate: merge by ID, cached results,
temporary vs permanent failures, attempt and request caps (spec rev 118 §7.4,
§11.2.7, §12.1 B6). Fake fetchers and LLMs only; no network, no Groq."""
from contextlib import ExitStack

import pytest

from backend.app import limits
from backend.app.llm.base import LLMChain
from backend.app.verification.extract import (EvidenceExtractor, ExtractionOutcome,
                                              StaticEvidenceExtractor)
from backend.app.verification.fetcher import FetchResult
from backend.app.verification.pipeline import VerificationService
from backend.tests.fakes import FakeLLM
from backend.tests.test_verification_pipeline_api import (DRAFTS, OFFICIAL_PAGE,
                                                          make_candidate)

IDS = ["c1", "c2", "c3"]


class Fetcher:
    """Scripted per-URL fetch results; counts calls."""

    def __init__(self, results=None):
        self.results = results or {}
        self.calls = []

    def fetch(self, url):
        self.calls.append(url)
        r = self.results.get(url)
        if callable(r):
            r = r()
        return r or FetchResult(requested_url=url, final_url=url, status=200,
                                content_type="text/html", text=OFFICIAL_PAGE)


def url(cid):
    return f"https://www.uni{cid[1:]}.ac.za/programme"


TRANSIENT = lambda u: FetchResult(requested_url=u, error="deadline_exceeded",  # noqa: E731
                                  error_kind="transient")
PERMANENT = lambda u: FetchResult(requested_url=u, status=404, error="HTTP 404",  # noqa: E731
                                  error_kind="permanent")


@pytest.fixture()
def env(client, monkeypatch):
    import backend.app.main as m
    fetcher = Fetcher()
    monkeypatch.setattr(m, "verification_service", VerificationService(
        fetcher=fetcher, extractor=StaticEvidenceExtractor(DRAFTS)))
    sid = client.post("/api/session").json()["session_id"]
    s = m.sessions.get(sid)
    s.data["candidates"] = [make_candidate(candidate_id=c, name=f"Programme {c}",
                                           url=url(c)).model_dump(mode="json")
                            for c in IDS + ["c4"]]
    s.data["selected_ids"] = list(IDS)          # c4 was found but not selected
    return m, s, fetcher


def verify(client, s, *ids, **extra):
    body = {"session_id": s.id, **extra}
    if ids:
        body["candidate_ids"] = list(ids)
    return client.post("/api/verify", json=body)


# --- one candidate per request, merged by ID ---------------------------------------------

def test_single_id_returns_object_and_merges_in_selection_order(client, env):
    m, s, fetcher = env
    for cid in ("c3", "c1"):
        r = verify(client, s, cid)
        assert r.status_code == 200
        assert r.json()["verified"]["candidate_id"] == cid and r.json()["cached"] is False
    assert [v["candidate_id"] for v in s.data["verified"]] == ["c1", "c3"]   # selection order
    r = verify(client, s, "c2")
    assert [v["candidate_id"] for v in s.data["verified"]] == ["c1", "c2", "c3"]


def test_cached_result_makes_no_calls(client, env, monkeypatch):
    m, s, fetcher = env
    verify(client, s, "c1")
    first = s.data["verified"][0]
    lim = limits.Limiter(clock=limits.FakeClock(1_000.0))
    monkeypatch.setattr(limits, "_limiter", lim)
    n_before = len(fetcher.calls)
    r = verify(client, s, "c1")
    assert r.status_code == 200 and r.json() == {"verified": first, "cached": True}
    assert len(fetcher.calls) == n_before                  # no fetch, no LLM
    assert "verify" not in lim.snapshot().ip_store["testclient"].bufs   # no verify limit used
    assert s.data["verify_requests"] == 1                 # a cached answer isn't a request


def test_several_ids_and_default_to_selected(client, env):
    m, s, fetcher = env
    verify(client, s, "c2")
    r = verify(client, s)                                 # no IDs: every selected candidate
    assert r.status_code == 200
    body = r.json()
    assert [v["candidate_id"] for v in body["verified"]] == IDS
    assert body["cached_ids"] == ["c2"] and body["n_verified_runs"] == 2
    assert url("c4") not in fetcher.calls


def test_not_selected_and_unknown_ids(client, env):
    m, s, fetcher = env
    r = verify(client, s, "c4")
    assert r.status_code == 400
    assert r.json()["error"]["code"] == "not_selected"
    assert r.json()["error"]["detail"]["candidate_ids"] == ["c4"]
    r = verify(client, s, "zzz")
    assert r.status_code == 400 and "zzz" in r.json()["error"]["message"]   # message text kept by B7
    assert fetcher.calls == []


def test_at_most_five_ids_and_limit_is_ignored(client, env):
    m, s, fetcher = env
    assert verify(client, s, *[f"c{i}" for i in range(1, 7)]).status_code == 422
    assert client.post("/api/verify", json={"session_id": s.id, "candidate_ids": []}) \
        .status_code == 422
    r = verify(client, s, limit=1)                        # limit no longer truncates
    assert len(r.json()["verified"]) == 3


def test_nothing_selected_is_not_selected(client, env):
    m, s, fetcher = env
    s.data["selected_ids"] = []
    r = verify(client, s)
    assert r.status_code == 400 and r.json()["error"]["code"] == "not_selected"


# --- temporary vs permanent ------------------------------------------------------------------

def test_temporary_fetch_failure_is_not_saved_and_retry_merges(client, env):
    m, s, fetcher = env
    fetcher.results[url("c2")] = lambda: TRANSIENT(url("c2"))
    verify(client, s, "c1")
    r = verify(client, s, "c2")
    assert r.status_code == 503
    err = r.json()["error"]
    assert err["code"] == "verification_temporarily_unavailable" and err["retryable"] is True
    assert err["detail"] == {"candidate_id": "c2"} and r.headers["Retry-After"] == "5"
    assert [v["candidate_id"] for v in s.data["verified"]] == ["c1"]       # not stored
    assert s.data["verification_failures"]["c2"]["attempts"] == 1
    assert "deadline_exceeded" in s.data["verification_failures"]["c2"]["reason"]
    assert client.get(f"/api/session/{s.id}").json()["failed_ids"] == ["c2"]
    del fetcher.results[url("c2")]                        # the source is back
    r = verify(client, s, "c2")
    assert r.status_code == 200 and r.json()["cached"] is False
    assert [v["candidate_id"] for v in s.data["verified"]] == ["c1", "c2"]
    assert "c2" not in s.data["verification_failures"]


def test_permanent_failure_is_saved_as_unverified(client, env):
    m, s, fetcher = env
    fetcher.results[url("c1")] = lambda: PERMANENT(url("c1"))
    r = verify(client, s, "c1")
    assert r.status_code == 200
    v = r.json()["verified"]
    assert v["overall_status"] == "unverified" and v["candidate_id"] == "c1"
    assert s.data["verified"] == [v]
    assert not s.data.get("verification_failures")


@pytest.mark.parametrize("behavior", ["unavailable", "busy"])
def test_extraction_quota_or_busy_is_temporary(client, env, monkeypatch, behavior):
    m, s, fetcher = env
    llm = FakeLLM("p1", behavior=behavior, content='{"evidence": []}')
    monkeypatch.setattr(m, "verification_service", VerificationService(
        fetcher=fetcher, extractor=EvidenceExtractor(LLMChain([llm], sleep_fn=lambda s: None))))
    slots = limits.Slots(wait_s={"llm": 0.05})
    monkeypatch.setattr(limits, "_slots", slots)
    with ExitStack() as stack:
        if behavior == "busy":                            # every llm slot taken elsewhere
            for _ in range(3):
                stack.enter_context(slots.hold("llm"))
        r = verify(client, s, "c1")
    assert r.status_code == 503
    assert r.json()["error"]["code"] == "verification_temporarily_unavailable"
    assert "verified" not in s.data
    reason = s.data["verification_failures"]["c1"]["reason"]
    assert ("LLM busy" in reason) if behavior == "busy" else ("LLM capacity exhausted" in reason)
    assert slots.free("llm") == 3 and slots.free("verify") == 2


def test_verify_slot_busy_is_still_429_and_records_nothing(client, env, monkeypatch):
    m, s, fetcher = env
    slots = limits.Slots(wait_s={"verify": 0.05})
    monkeypatch.setattr(limits, "_slots", slots)
    with ExitStack() as stack:
        for _ in range(2):
            stack.enter_context(slots.hold("verify"))
        r = verify(client, s, "c1")
    assert r.status_code == 429 and r.json()["error"]["code"] == "busy"
    assert "verified" not in s.data and not s.data.get("verification_failures")


# --- caps -------------------------------------------------------------------------------------

def test_three_attempts_per_candidate_then_retry_limit(client, env):
    m, s, fetcher = env
    fetcher.results[url("c1")] = lambda: TRANSIENT(url("c1"))
    for attempt in range(1, 4):
        assert verify(client, s, "c1").status_code == 503
        assert s.data["verification_failures"]["c1"]["attempts"] == attempt
    n_calls = len(fetcher.calls)
    r = verify(client, s, "c1")
    assert r.status_code == 409
    assert r.json()["error"]["code"] == "retry_limit_reached"
    assert r.json()["error"]["detail"] == {"candidate_id": "c1", "attempts": 3}
    assert len(fetcher.calls) == n_calls                  # no 4th attempt ran
    assert verify(client, s, "c2").status_code == 200      # other candidates unaffected


def test_fifteen_verify_requests_per_generation(client, env):
    m, s, fetcher = env
    s.data["verify_requests"] = 14
    fetcher.results[url("c1")] = lambda: TRANSIENT(url("c1"))
    assert verify(client, s, "c1").status_code == 503     # the 15th request
    r = verify(client, s, "c2")
    assert r.status_code == 409
    assert r.json()["error"]["detail"] == {"limit": "verify_requests_per_generation", "max": 15}


def test_caps_reset_with_a_new_generation():
    from backend.app.sessions import SessionStore
    store = SessionStore()
    s = store.create()
    s.data.update(verify_requests=15, verification_failures={"c1": {"attempts": 3}})
    with store.lease(s, "discover") as lease:
        lease.start_generation()
    assert "verify_requests" not in s.data and "verification_failures" not in s.data


# --- match and report never contain temporary failures ----------------------------------------

def test_match_and_report_only_use_final_results(client, env, monkeypatch):
    m, s, fetcher = env
    from backend.tests.test_discovery_2b import FULL_SIG, make_analysis
    s.data["profile_analysis"] = make_analysis(**FULL_SIG).model_dump(mode="json")
    fetcher.results[url("c2")] = lambda: TRANSIENT(url("c2"))
    assert verify(client, s, "c1").status_code == 200
    assert verify(client, s, "c2").status_code == 503
    matches = client.post("/api/match", json={"session_id": s.id}).json()["matches"]
    assert [x["candidate_id"] for x in matches] == ["c1"]
    report = client.post("/api/report", json={"session_id": s.id}).json()
    assert [e["candidate_id"] for e in report["entries"]] == ["c1"]


# --- extractor and pipeline units --------------------------------------------------------------

def test_extract_detailed_outcomes():
    ok = EvidenceExtractor(LLMChain([FakeLLM("p", content='{"evidence": []}')]))
    assert ok.extract_detailed("page text", "https://x.ac.za", True) == ExtractionOutcome([], None)
    empty = ok.extract_detailed("   ", "https://x.ac.za", True)
    assert empty.transient is False and empty.warning == "no extractable page text"
    quota = EvidenceExtractor(LLMChain([FakeLLM("p", behavior="unavailable")],
                                       sleep_fn=lambda s: None))
    out = quota.extract_detailed("page text", "https://x.ac.za", True)
    assert out.transient is True and "LLM capacity exhausted" in out.warning
    # extract() keeps its pre-B6 behavior: quota is a warning, not transient
    assert quota.extract("page text", "https://x.ac.za", True)[0] == []


def test_malformed_output_after_repair_is_not_temporary():
    bad = EvidenceExtractor(LLMChain([FakeLLM("p", content="not json")]))
    out = bad.extract_detailed("page text", "https://x.ac.za", True)
    assert out.transient is False and "extraction failed after repair" in out.warning


def test_extract_still_propagates_llm_busy(monkeypatch):
    slots = limits.Slots(wait_s={"llm": 0.05})
    monkeypatch.setattr(limits, "_slots", slots)
    ex = EvidenceExtractor(LLMChain([FakeLLM("p", content='{"evidence": []}')]))
    with ExitStack() as stack:
        for _ in range(3):
            stack.enter_context(slots.hold("llm"))
        with pytest.raises(limits.LLMBusyError):
            ex.extract("page text", "https://x.ac.za", True)
        assert ex.extract_detailed("page text", "https://x.ac.za", True).transient is True


def test_static_extractor_subclass_is_honoured():
    out = StaticEvidenceExtractor(DRAFTS).extract_detailed(OFFICIAL_PAGE, "u", True)
    assert out.transient is False and len(out.drafts) == len(DRAFTS)


def test_verify_detailed_classifies_fetch_failures():
    c = make_candidate()
    svc = lambda r: VerificationService(fetcher=Fetcher({c.url: r}),  # noqa: E731
                                        extractor=StaticEvidenceExtractor(DRAFTS))
    assert svc(TRANSIENT(c.url)).verify_detailed(c).transient is True
    assert svc(PERMANENT(c.url)).verify_detailed(c).transient is False
    assert svc(None).verify_detailed(c).result.overall_status == "verified"
    no_url = make_candidate(url=None)
    assert svc(None).verify_detailed(no_url).transient is False      # permanent: no URL
