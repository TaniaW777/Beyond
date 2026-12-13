"""Phase 2B B7 — every error uses the common envelope (spec rev 118 §8.1):
{"error": {"code", "message", "retryable", "detail"}}, with Retry-After on 429
and 503. One test per code the backend produces. (The cv_* codes,
length_required and cv_processing_timeout belong to the deferred CV upload,
decision D2.) Fakes only; no Groq."""
import threading
from contextlib import ExitStack

import pytest

from backend.app import limits
from backend.app.llm.base import LLMChain, LLMResponse
from backend.app.sessions import SessionStore
from backend.tests.fakes import FakeLLM
from backend.tests.test_api import _good_analysis_json

RETRYABLE = {"validation_error": False, "empty_profile": False, "session_not_found": False,
             "not_found": False, "prerequisite_missing": False, "not_selected": False,
             "unknown_ids": False, "message_invalid": False, "stale_generation": False,
             "session_ended": False, "operation_in_progress": True,
             "retry_limit_reached": False, "rate_limited": True, "busy": True,
             "analysis_unavailable": True, "verification_temporarily_unavailable": True,
             "advisor_unavailable": True, "server_at_capacity": True}
PROFILE = {"profile": {"immediate_priority": "A funded Master's in data science"}}


def envelope(r, status, code):
    assert r.status_code == status, r.text
    body = r.json()
    assert list(body) == ["error"]
    err = body["error"]
    assert set(err) == {"code", "message", "retryable", "detail"}
    assert err["code"] == code
    assert isinstance(err["message"], str) and err["message"]
    assert err["retryable"] is RETRYABLE[code]
    assert isinstance(err["detail"], dict)
    if status in (429, 503):
        assert int(r.headers["Retry-After"]) >= 1
    return err


@pytest.fixture()
def store(monkeypatch):
    import backend.app.main as m
    s = SessionStore()
    monkeypatch.setattr(m, "sessions", s)
    monkeypatch.setattr(m.analyzer, "chain",
                        LLMChain([FakeLLM("fake", content=_good_analysis_json())]))
    return s


def full_session(store):
    from backend.tests.test_advisor_2g import build_context_parts
    p, opps, matches, report, plan = build_context_parts()
    s = store.create()
    s.data.update(profile_analysis=p.model_dump(mode="json"),
                  verified=[o.model_dump(mode="json") for o in opps],
                  matches=[x.model_dump(mode="json") for x in matches],
                  report=report.model_dump(mode="json"),
                  action_plan=plan.model_dump(mode="json"))
    return s


# --- 422 / 404 / 400 ---------------------------------------------------------------------

def test_validation_error(client):
    err = envelope(client.post("/api/discover", json={"session_id": 5, "max_queries": 9}),
                   422, "validation_error")
    assert set(err["detail"]["fields"]) == {"session_id", "max_queries"}
    err = envelope(client.post("/api/profile", content=b"not json",
                               headers={"Content-Type": "application/json"}),
                   422, "validation_error")
    assert err["detail"]["fields"]


def test_empty_profile(client):
    envelope(client.post("/api/profile", json={"profile": {}}), 422, "empty_profile")


@pytest.mark.parametrize("method,path,body", [
    ("get", "/api/session/nope", None),
    ("get", "/api/session/nope/analysis", None),
    ("delete", "/api/session/nope", None),
    ("post", "/api/profile", {"session_id": "nope", **PROFILE}),
    ("post", "/api/discover", {"session_id": "nope"}),
    ("post", "/api/verify", {"session_id": "nope"}),
    ("post", "/api/match", {"session_id": "nope"}),
    ("post", "/api/report", {"session_id": "nope"}),
    ("post", "/api/action-plan", {"session_id": "nope"}),
    ("post", "/api/advisor/chat", {"session_id": "nope", "message": "hi"}),
])
def test_session_not_found(client, method, path, body):
    r = getattr(client, method)(path, json=body) if body else getattr(client, method)(path)
    envelope(r, 404, "session_not_found")


def test_not_found(client, store):
    s = store.create()
    envelope(client.get(f"/api/session/{s.id}/analysis"), 404, "not_found")
    envelope(client.get("/api/no-such-route"), 404, "not_found")


@pytest.mark.parametrize("path,extra,step", [
    ("/api/discover", {}, "profile"),
    ("/api/verify", {}, "discover"),
    ("/api/match", {}, "profile"),
    ("/api/report", {}, "profile"),
    ("/api/action-plan", {}, "profile"),
    ("/api/advisor/chat", {"message": "hi"}, "profile"),
])
def test_prerequisite_missing(client, store, path, extra, step):
    s = store.create()
    err = envelope(client.post(path, json={"session_id": s.id, **extra}),
                   400, "prerequisite_missing")
    assert err["detail"] == {"missing_step": step}


def test_prerequisite_missing_names_each_step(client, store):
    s = full_session(store)
    del s.data["action_plan"]
    err = envelope(client.post("/api/advisor/chat", json={"session_id": s.id, "message": "hi"}),
                   400, "prerequisite_missing")
    assert err["detail"] == {"missing_step": "action_plan"}
    del s.data["report"]
    err = envelope(client.post("/api/action-plan", json={"session_id": s.id}),
                   400, "prerequisite_missing")
    assert err["detail"] == {"missing_step": "report"}


def test_not_selected(client, store):
    s = store.create()
    s.data.update(candidates=[{"candidate_id": "c1", "name": "x", "url": "https://a.ac.za"}],
                  selected_ids=[])
    err = envelope(client.post("/api/verify", json={"session_id": s.id, "candidate_ids": ["c1"]}),
                   400, "not_selected")
    assert err["detail"]["candidate_ids"] == ["c1"]


def test_unknown_ids(client, store):
    s = full_session(store)
    err = envelope(client.post("/api/report", json={"session_id": s.id,
                                                    "opportunity_ids": ["zz"]}),
                   400, "unknown_ids")
    assert err["detail"] == {"ids": ["zz"]}
    envelope(client.post("/api/advisor/chat", json={"session_id": s.id, "message": "hi",
                                                    "opportunity_id": "zz"}),
             400, "unknown_ids")


def test_message_invalid(client, store):
    s = full_session(store)
    for message in ("   ", "x" * 2001):
        envelope(client.post("/api/advisor/chat", json={"session_id": s.id, "message": message}),
                 400, "message_invalid")


# --- 409 --------------------------------------------------------------------------------------

def test_stale_generation(client, store):
    s = store.create()
    err = envelope(client.post("/api/discover", json={"session_id": s.id, "generation": 7}),
                   409, "stale_generation")
    assert err["detail"] == {"current_generation": 0}


class BlockingLLM(FakeLLM):
    def __init__(self):
        super().__init__("blocking", content=_good_analysis_json())
        self.entered, self.release = threading.Event(), threading.Event()

    def complete(self, messages, **k):
        self.entered.set()
        assert self.release.wait(5)
        return LLMResponse(content=self._content, provider=self.name, model="fake")


def _profile_in_background(client, store, monkeypatch):
    import backend.app.main as m
    llm = BlockingLLM()
    monkeypatch.setattr(m.analyzer, "chain", LLMChain([llm]))
    s = store.create()
    out = {}
    t = threading.Thread(target=lambda: out.update(r=client.post(
        "/api/profile", json={"session_id": s.id, **PROFILE})))
    t.start()
    assert llm.entered.wait(5)
    return s, llm, t, out


def test_operation_in_progress(client, store, monkeypatch):
    s, llm, t, out = _profile_in_background(client, store, monkeypatch)
    err = envelope(client.post("/api/discover", json={"session_id": s.id}),
                   409, "operation_in_progress")
    assert err["detail"] == {"op_running": "profile"}
    llm.release.set()
    t.join(5)


def test_session_ended(client, store, monkeypatch):
    s, llm, t, out = _profile_in_background(client, store, monkeypatch)
    client.delete(f"/api/session/{s.id}")
    llm.release.set()
    t.join(5)
    envelope(out["r"], 409, "session_ended")


def test_retry_limit_reached(client, store):
    s = store.create()
    s.data.update(candidates=[{"candidate_id": "c1", "name": "x", "url": "https://a.ac.za"}],
                  selected_ids=["c1"], verification_failures={"c1": {"attempts": 3}})
    err = envelope(client.post("/api/verify", json={"session_id": s.id, "candidate_ids": ["c1"]}),
                   409, "retry_limit_reached")
    assert err["detail"]["candidate_id"] == "c1"


# --- 429 / 503 ----------------------------------------------------------------------------------

def test_rate_limited(client, store, monkeypatch):
    monkeypatch.setattr(limits, "_limiter", limits.Limiter(clock=limits.FakeClock(1_000.0)))
    for _ in range(10):
        client.post("/api/session")
    envelope(client.post("/api/session"), 429, "rate_limited")


def test_busy(client, store, monkeypatch):
    slots = limits.Slots(wait_s={"llm": 0.05})
    monkeypatch.setattr(limits, "_slots", slots)
    with ExitStack() as stack:
        for _ in range(3):
            stack.enter_context(slots.hold("llm"))
        err = envelope(client.post("/api/profile", json=PROFILE), 429, "busy")
    assert err["detail"] == {"slot": "llm"}


def test_analysis_unavailable(client, store, monkeypatch):
    import backend.app.main as m
    monkeypatch.setattr(m.analyzer, "chain", LLMChain([FakeLLM("p", behavior="unavailable")]))
    err = envelope(client.post("/api/profile", json=PROFILE), 503, "analysis_unavailable")
    assert isinstance(err["detail"]["llm_chain"], list) and err["detail"]["reason"]
    assert "test-key-only" not in str(err)                  # no secret in diagnostics


def test_verification_temporarily_unavailable(client, store, monkeypatch):
    import backend.app.main as m
    from backend.app.verification.fetcher import FetchResult
    from backend.app.verification.pipeline import VerificationService
    from backend.tests.test_verification_pipeline_api import DRAFTS
    from backend.app.verification.extract import StaticEvidenceExtractor

    class Down:
        def fetch(self, url):
            return FetchResult(requested_url=url, error="deadline_exceeded",
                               error_kind="transient")

    monkeypatch.setattr(m, "verification_service", VerificationService(
        fetcher=Down(), extractor=StaticEvidenceExtractor(DRAFTS)))
    s = store.create()
    s.data.update(candidates=[{"candidate_id": "c1", "name": "x", "url": "https://a.ac.za"}],
                  selected_ids=["c1"])
    err = envelope(client.post("/api/verify", json={"session_id": s.id, "candidate_ids": ["c1"]}),
                   503, "verification_temporarily_unavailable")
    assert err["detail"] == {"candidate_id": "c1"}


def test_advisor_unavailable(client, store, monkeypatch):
    import backend.app.main as m
    monkeypatch.setattr(m.advisor_service, "chain",
                        LLMChain([FakeLLM("a", behavior="unavailable")]))
    s = full_session(store)
    envelope(client.post("/api/advisor/chat", json={"session_id": s.id, "message": "hi"}),
             503, "advisor_unavailable")


def test_server_at_capacity(client, store, monkeypatch):
    monkeypatch.setattr(limits, "_limiter", limits.Limiter(clock=limits.FakeClock(1_000.0),
                                                           max_sessions=1))
    store.create()
    err = envelope(client.post("/api/session"), 503, "server_at_capacity")
    assert err["detail"] == {"resource": "sessions"}


def test_every_code_in_the_table_is_covered():
    """Guard: the table above lists exactly the codes this file exercises."""
    import inspect
    import sys
    source = inspect.getsource(sys.modules[__name__])
    for code in RETRYABLE:
        assert source.count(f'"{code}"') >= 2, code


def test_create_session_is_201(client):
    r = client.post("/api/session")
    assert r.status_code == 201 and r.json()["generation"] == 0
