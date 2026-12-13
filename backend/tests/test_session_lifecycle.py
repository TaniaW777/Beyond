"""Phase 2B B2 — session lifecycle (spec rev 118 §6.1–6.2, §12.1 B2): rolling
expiry, leases (one expensive operation per session, no expiry while leased),
generations with start- and commit-time checks, results cleared only after a
successful profile, 404 for unknown sessions, GET /api/session/{id}, and S2's
per-session checks running inside the lease. No Groq: every LLM is a fake."""
import threading
from types import SimpleNamespace

import pytest

from backend.app import limits
from backend.app import sessions as sessions_module
from backend.app.errors import ApiError
from backend.app.limits import FakeClock
from backend.app.llm.base import LLMChain, LLMResponse
from backend.app.sessions import SessionStore
from backend.tests.fakes import FakeLLM
from backend.tests.test_api import _good_analysis_json

WAIT = 5.0
PROFILE = {"profile": {"immediate_priority": "A funded Master's in data science"}}
DOWNSTREAM = {"candidates": [{"candidate_id": "c1", "name": "x"}],
              "selected_ids": ["c1"], "verified": [{"candidate_id": "c1"}],
              "verification_failures": {"c2": {}}, "matches": [{"m": 1}],
              "report": {"entries": []}, "action_plan": {"overview": {}},
              "discovery": {"status": "success"},
              "chat": [{"role": "user", "content": "hi"}]}


@pytest.fixture()
def clock(monkeypatch):
    c = FakeClock(10_000.0)
    monkeypatch.setattr(sessions_module, "time", SimpleNamespace(monotonic=c))
    return c


@pytest.fixture()
def store(monkeypatch):
    import backend.app.main as m
    s = SessionStore(ttl_seconds=3600)
    monkeypatch.setattr(m, "sessions", s)
    monkeypatch.setattr(m.analyzer, "chain",
                        LLMChain([FakeLLM("fake", content=_good_analysis_json())]))
    return s


class BlockingLLM(FakeLLM):
    """Blocks inside the model call until released, so a request stays in
    progress while the test does something else."""

    def __init__(self, content):
        super().__init__("blocking", content=content)
        self.entered = threading.Event()
        self.release = threading.Event()

    def complete(self, messages, **k):
        self.entered.set()
        assert self.release.wait(WAIT)
        return LLMResponse(content=self._content, provider=self.name, model="fake")


def in_background(fn):
    out = {}

    def run():
        out["response"] = fn()

    t = threading.Thread(target=run)
    t.start()
    return t, out


# --- rolling expiry (§6.1) ---------------------------------------------------------

def test_expiry_rolls_with_activity(clock):
    store = SessionStore(ttl_seconds=10)
    s = store.create()
    clock.advance(8)
    assert store.get(s.id) is s                     # activity at +8
    clock.advance(8)                                # +16: past created_at + ttl
    assert store.get(s.id) is s                     # still alive: expiry rolled
    clock.advance(9.999)
    assert store.get(s.id) is s
    clock.advance(10)                               # 10 s without activity
    assert store.get(s.id) is None
    assert store.count() == 0


def test_get_without_touch_does_not_extend(clock):
    store = SessionStore(ttl_seconds=10)
    s = store.create()
    clock.advance(9)
    assert store.get(s.id, touch=False) is s
    clock.advance(1)
    assert store.get(s.id) is None


def test_no_expiry_while_leased(clock):
    store = SessionStore(ttl_seconds=10)
    s = store.create()
    with store.lease(s, "discover"):
        clock.advance(500)                          # far past the TTL
        assert store.count() == 1                   # the sweep skips it
        assert store.get(s.id, touch=False) is s
    # leaving the lease counts as activity: the TTL starts again from here
    clock.advance(9)
    assert store.get(s.id, touch=False) is s
    clock.advance(1)
    assert store.get(s.id) is None


def test_status_and_health_do_not_touch_sessions(client, store, clock):
    s = store.create()
    clock.advance(3599)
    client.get("/api/status")
    client.get("/health")
    clock.advance(1)
    assert store.get(s.id) is None


def test_requests_naming_a_session_touch_it(client, store, clock):
    s = store.create()
    clock.advance(3000)
    assert client.get(f"/api/session/{s.id}").status_code == 200
    clock.advance(3000)                             # 6000 s after creation
    assert client.get(f"/api/session/{s.id}/analysis").status_code == 404   # no analysis yet
    assert store.get(s.id, touch=False) is s        # but the session is alive


# --- leases (§6.1) ---------------------------------------------------------------

def test_second_operation_is_operation_in_progress():
    store = SessionStore()
    s = store.create()
    with store.lease(s, "discover"):
        with pytest.raises(ApiError) as e:
            with store.lease(s, "advisor"):
                pass
        assert e.value.status == 409 and e.value.code == "operation_in_progress"
        assert e.value.retryable is True and e.value.detail == {"op_running": "discover"}
        assert s.op_running == "discover" and s.active_ops == 1
    assert s.op_running is None and s.active_ops == 0


def test_lease_released_on_error():
    store = SessionStore()
    s = store.create()
    with pytest.raises(RuntimeError):
        with store.lease(s, "verify"):
            raise RuntimeError("boom")
    assert s.op_running is None and s.active_ops == 0
    with store.lease(s, "verify"):                  # usable again
        pass


def test_commit_checks_generation_and_identity():
    store = SessionStore()
    s = store.create()
    with store.lease(s, "match") as lease:
        s.generation += 1                           # moved while the work ran
        with pytest.raises(ApiError) as e:
            lease.commit(lambda: s.data.__setitem__("matches", ["new"]))
        assert e.value.code == "stale_generation"
        assert e.value.detail == {"current_generation": 1}
    assert "matches" not in s.data
    with store.lease(s, "match") as lease:
        store.delete(s.id)                          # ended while the work ran
        with pytest.raises(ApiError) as e:
            lease.commit(lambda: s.data.__setitem__("matches", ["new"]))
        assert e.value.code == "session_ended"
    assert "matches" not in s.data


def test_new_generation_commit_clears_later_results():
    store = SessionStore()
    s = store.create()
    s.data.update({k: v for k, v in DOWNSTREAM.items()})
    with store.lease(s, "profile") as lease:
        lease.commit(lambda: s.data.__setitem__("profile_analysis", {"new": 1}),
                     new_generation=True)
    assert s.generation == 1
    for key in ("candidates", "selected_ids", "verified", "verification_failures",
                "matches", "report", "action_plan", "discovery"):
        assert key not in s.data
    assert s.data["chat"] == [] and s.data["profile_analysis"] == {"new": 1}


# --- profile and generations through the API (§6.2) -----------------------------------

def test_profile_response_carries_generation(client, store):
    r = client.post("/api/profile", json={"session_id": None, **PROFILE})
    assert r.status_code == 200
    body = r.json()
    assert body["generation"] == 1 and body["cv_used"] is False
    r = client.post("/api/profile", json={"session_id": body["session_id"], **PROFILE})
    assert r.json()["generation"] == 2


def test_new_session_starts_at_generation_zero(client, store):
    body = client.post("/api/session").json()
    assert body["generation"] == 0 and body["expires_in_s"] == 3600


def test_unknown_session_on_profile_is_404_and_creates_nothing(client, store):
    r = client.post("/api/profile", json={"session_id": "no-such-session", **PROFILE})
    assert r.status_code == 404
    assert r.json()["error"]["code"] == "session_not_found"
    assert store.count() == 0


def test_successful_regeneration_clears_later_results(client, store):
    s = store.create()
    s.data.update({**DOWNSTREAM, "profile_analysis": {"old": True}})
    r = client.post("/api/profile", json={"session_id": s.id, **PROFILE})
    assert r.status_code == 200
    assert s.generation == 1 and s.data["chat"] == []
    assert s.data["profile_analysis"] != {"old": True}
    for key in ("candidates", "verified", "matches", "report", "action_plan"):
        assert key not in s.data


def test_failed_regeneration_keeps_earlier_results(client, store, monkeypatch):
    import backend.app.main as m
    s = store.create()
    s.data.update({**DOWNSTREAM, "profile_analysis": {"old": True}})
    s.generation = 3
    monkeypatch.setattr(m.analyzer, "chain", LLMChain([FakeLLM("p", behavior="unavailable")]))
    r = client.post("/api/profile", json={"session_id": s.id, **PROFILE})
    assert r.status_code == 503
    assert s.generation == 3
    assert s.data["profile_analysis"] == {"old": True}
    for key, value in DOWNSTREAM.items():
        assert s.data[key] == value
    assert s.op_running is None and s.active_ops == 0


def test_failed_first_profile_leaves_no_session(client, store, monkeypatch):
    import backend.app.main as m
    monkeypatch.setattr(m.analyzer, "chain", LLMChain([FakeLLM("p", behavior="unavailable")]))
    assert client.post("/api/profile", json={"session_id": None, **PROFILE}).status_code == 503
    assert store.count() == 0


ENDPOINTS = [
    ("/api/discover", {}),
    ("/api/verify", {}),
    ("/api/match", {}),
    ("/api/report", {}),
    ("/api/action-plan", {}),
    ("/api/advisor/chat", {"message": "hello"}),
]


@pytest.mark.parametrize("path,extra", ENDPOINTS)
def test_generation_mismatch_is_stale_generation(client, store, path, extra):
    s = store.create()
    s.generation = 2
    r = client.post(path, json={"session_id": s.id, "generation": 1, **extra})
    assert r.status_code == 409
    err = r.json()["error"]
    assert err["code"] == "stale_generation" and err["detail"] == {"current_generation": 2}
    assert s.op_running is None and s.active_ops == 0


@pytest.mark.parametrize("path,extra", ENDPOINTS)
def test_matching_or_absent_generation_is_accepted(client, store, path, extra):
    s = store.create()
    s.generation = 2
    for gen in ({"generation": 2}, {}):
        r = client.post(path, json={"session_id": s.id, **gen, **extra})
        assert r.status_code == 400                 # past the generation check: prerequisites


def test_deleted_while_running_is_session_ended(client, store, monkeypatch):
    import backend.app.main as m
    llm = BlockingLLM(_good_analysis_json())
    monkeypatch.setattr(m.analyzer, "chain", LLMChain([llm]))
    s = store.create()
    t, out = in_background(lambda: client.post("/api/profile",
                                               json={"session_id": s.id, **PROFILE}))
    assert llm.entered.wait(WAIT)
    assert client.delete(f"/api/session/{s.id}").status_code == 200   # DELETE always allowed
    llm.release.set()
    t.join(WAIT)
    r = out["response"]
    assert r.status_code == 409 and r.json()["error"]["code"] == "session_ended"
    assert "profile_analysis" not in s.data and s.generation == 0


def test_second_tab_gets_409_and_consumes_no_limits(client, store, monkeypatch):
    import backend.app.main as m
    lim = limits.Limiter(clock=FakeClock(1_000.0))
    monkeypatch.setattr(limits, "_limiter", lim)
    llm = BlockingLLM(_good_analysis_json())
    monkeypatch.setattr(m.analyzer, "chain", LLMChain([llm]))
    s = store.create()
    s.data["profile_analysis"] = {"x": 1}
    t, out = in_background(lambda: client.post("/api/profile",
                                               json={"session_id": s.id, **PROFILE}))
    assert llm.entered.wait(WAIT)
    r = client.post("/api/discover", json={"session_id": s.id})
    assert r.status_code == 409 and r.json()["error"]["code"] == "operation_in_progress"
    assert "discover" not in lim.snapshot().session_store[s.id].bufs   # not counted
    llm.release.set()
    t.join(WAIT)
    assert out["response"].status_code == 200


def test_advisor_is_one_message_at_a_time(client, store, monkeypatch):
    import backend.app.main as m
    from backend.tests.test_advisor_2g import GOOD_REPLY, build_context_parts
    llm = BlockingLLM(GOOD_REPLY)
    monkeypatch.setattr(m.advisor_service, "chain", LLMChain([llm]))
    p, opps, matches, report, plan = build_context_parts()
    s = store.create()
    s.data.update(profile_analysis=p.model_dump(mode="json"),
                  verified=[o.model_dump(mode="json") for o in opps],
                  matches=[x.model_dump(mode="json") for x in matches],
                  report=report.model_dump(mode="json"),
                  action_plan=plan.model_dump(mode="json"))
    t, out = in_background(lambda: client.post(
        "/api/advisor/chat", json={"session_id": s.id, "message": "first"}))
    assert llm.entered.wait(WAIT)
    r = client.post("/api/advisor/chat", json={"session_id": s.id, "message": "second"})
    assert r.status_code == 409 and r.json()["error"]["code"] == "operation_in_progress"
    llm.release.set()
    t.join(WAIT)
    assert out["response"].status_code == 200
    assert [msg["content"] for msg in s.data["chat"] if msg["role"] == "user"] == ["first"]


def test_advisor_history_written_only_on_commit(client, store, monkeypatch):
    import backend.app.main as m
    from backend.tests.test_advisor_2g import GOOD_REPLY, build_context_parts
    p, opps, matches, report, plan = build_context_parts()
    s = store.create()
    s.data.update(profile_analysis=p.model_dump(mode="json"),
                  verified=[o.model_dump(mode="json") for o in opps],
                  matches=[x.model_dump(mode="json") for x in matches],
                  report=report.model_dump(mode="json"),
                  action_plan=plan.model_dump(mode="json"))
    llm = BlockingLLM(GOOD_REPLY)
    monkeypatch.setattr(m.advisor_service, "chain", LLMChain([llm]))
    t, out = in_background(lambda: client.post(
        "/api/advisor/chat", json={"session_id": s.id, "message": "first"}))
    assert llm.entered.wait(WAIT)
    assert s.data["chat"] == []                     # nothing visible mid-call
    store.delete(s.id)
    llm.release.set()
    t.join(WAIT)
    assert out["response"].json()["error"]["code"] == "session_ended"
    assert s.data["chat"] == []


# --- GET /api/session/{id} (§8.2) ------------------------------------------------------

def test_session_summary(client, store, clock):
    s = store.create()
    s.generation = 4
    s.data.update(profile_analysis={"x": 1}, discovery={"status": "partial"},
                  selected_ids=["c1", "c2"], unchecked_without_url=3,
                  verified=[{"candidate_id": "c1"}],
                  verification_failures={"c2": {"kind": "transient"}},
                  report={"entries": []})
    clock.advance(600)
    r = client.get(f"/api/session/{s.id}")
    assert r.status_code == 200
    assert r.json() == {
        "generation": 4, "expires_in_s": 3600, "op_running": None, "has_analysis": True,
        "cv": None,
        "discovery": {
            "status": "partial", "selected_ids": ["c1", "c2"],
            "unchecked_without_url": 3,
            # DQ6 provenance fields stay explicitly unavailable for legacy
            # sessions that predate the provenance record.
            "provenance_available": False, "complete": None, "provider": None,
            "fallback_used": None, "fallback_provider": None, "degraded_reason": None,
            "shared_budget_exhausted": None, "slot_busy": None,
            "discovery_timestamp": None, "queries": None, "query_runs": None,
            "tokens_spent": None, "candidate_count": None,
            "selection_statistics": None, "objectives": None,
            "unsearched_objective_ids": None, "unresolved_objective_ids": None,
            "failed_query_indices": None, "failed_query_categories": None,
            "unattempted_query_indices": None, "limitations": None,
        },
        "verified_ids": ["c1"], "failed_ids": ["c2"],
        "has_report": True, "has_action_plan": False,
        "previous_results": None}                       # R1 (2026-11-08)
    # no raw profile content, only state (exact equality above already proves
    # the shape; this pins the profile_analysis key that seeded the session)
    assert "x" not in r.json()["discovery"]


def test_session_summary_empty_and_404(client, store):
    s = store.create()
    body = client.get(f"/api/session/{s.id}").json()
    assert body["generation"] == 0 and body["has_analysis"] is False
    assert body["discovery"] is None and body["verified_ids"] == []
    r = client.get("/api/session/no-such-session")
    assert r.status_code == 404 and r.json()["error"]["code"] == "session_not_found"


def test_discover_records_state_and_generation(client, store, monkeypatch):
    import backend.app.main as m
    from backend.app.discovery.base import DiscoveryService
    from backend.tests.fakes import FakeSearch
    from backend.tests.test_discovery_2b import FULL_SIG, make_analysis
    monkeypatch.setattr(m, "discovery", DiscoveryService(primary=FakeSearch()))
    s = store.create()
    s.generation = 1
    s.data["profile_analysis"] = make_analysis(**FULL_SIG).model_dump(mode="json")
    r = client.post("/api/discover", json={"session_id": s.id, "generation": 1})
    # B5 (spec 7.1): starting a run moves the generation forward
    assert r.status_code == 200 and r.json()["generation"] == 2
    assert client.get(f"/api/session/{s.id}").json()["discovery"]["status"] == "success"
