"""Phase 2B B8 — retrieval endpoints (spec rev 118 §8.2, §6.4): after a page
reload the frontend restores everything with GETs only. Full pipeline with
fakes; no network, no Groq."""
import json
import threading

import pytest

from backend.app.discovery.base import DiscoveryService
from backend.app.llm.base import LLMChain, LLMResponse
from backend.app.verification.extract import StaticEvidenceExtractor
from backend.app.verification.fetcher import FetchResult
from backend.app.verification.pipeline import VerificationService
from backend.tests.fakes import FakeLLM, FakeSearch
from backend.tests.test_advisor_2g import GOOD_REPLY
from backend.tests.test_discovery_2b import FULL_SIG, make_analysis
from backend.tests.test_verification_pipeline_api import DRAFTS, OFFICIAL_PAGE

PROFILE = {"profile": {"immediate_priority": "A fully funded Master's in ML/AI",
                       "personal_story_background": "Final-year CS student."}}


class PageFetcher:
    def fetch(self, url):
        return FetchResult(requested_url=url, final_url=url, status=200,
                           content_type="text/html", text=OFFICIAL_PAGE)


@pytest.fixture()
def pipeline(client, monkeypatch):
    import backend.app.main as m
    analysis_json = json.dumps(make_analysis(**FULL_SIG).model_dump(mode="json"))
    monkeypatch.setattr(m.analyzer, "chain", LLMChain([FakeLLM("fake", content=analysis_json)]))
    monkeypatch.setattr(m, "discovery", DiscoveryService(primary=FakeSearch()))
    monkeypatch.setattr(m, "verification_service", VerificationService(
        fetcher=PageFetcher(), extractor=StaticEvidenceExtractor(DRAFTS)))
    monkeypatch.setattr(m.advisor_service, "chain", LLMChain([FakeLLM("f", content=GOOD_REPLY)]))
    return m


def run_full_journey(client):
    """profile -> discover -> verify each selected -> match -> report -> plan -> chat"""
    out = {}
    r = client.post("/api/profile", json={"session_id": None, **PROFILE})
    assert r.status_code == 200
    out["profile"] = r.json()
    sid, gen = out["profile"]["session_id"], out["profile"]["generation"]
    r = client.post("/api/discover", json={"session_id": sid, "generation": gen})
    assert r.status_code == 200 and r.json()["selected_ids"]
    out["discover"] = r.json()
    gen = out["discover"]["generation"]
    out["verified"] = {}
    for cid in out["discover"]["selected_ids"]:
        r = client.post("/api/verify", json={"session_id": sid, "generation": gen,
                                             "candidate_ids": [cid]})
        assert r.status_code == 200
        out["verified"][cid] = r.json()["verified"]
    for step, path in (("match", "/api/match"), ("report", "/api/report"),
                       ("plan", "/api/action-plan")):
        r = client.post(path, json={"session_id": sid, "generation": gen})
        assert r.status_code == 200, (step, r.text)
        out[step] = r.json()
    out["chat"] = []
    for message in ("Which opportunity first?", "And after that?"):
        r = client.post("/api/advisor/chat", json={"session_id": sid, "generation": gen,
                                                   "message": message})
        assert r.status_code == 200
        out["chat"].append((message, r.json()["answer"]))
    return sid, gen, out


def test_reload_restores_everything_with_gets_only(client, pipeline):
    sid, gen, out = run_full_journey(client)
    # --- the "reload": only GETs from here on
    summary = client.get(f"/api/session/{sid}").json()
    assert summary["generation"] == gen and summary["has_analysis"]
    assert summary["discovery"]["selected_ids"] == out["discover"]["selected_ids"]
    assert summary["verified_ids"] == out["discover"]["selected_ids"]
    assert summary["failed_ids"] == []
    assert summary["has_report"] and summary["has_action_plan"]
    assert client.get(f"/api/session/{sid}/analysis").json() == out["profile"]["analysis"]
    assert client.get(f"/api/session/{sid}/report").json() == out["report"]
    assert client.get(f"/api/session/{sid}/action-plan").json() == out["plan"]
    history = client.get(f"/api/session/{sid}/advisor/history").json()
    expected = []
    for message, answer in out["chat"]:
        expected += [{"role": "user", "content": message},
                     {"role": "assistant", "content": answer}]
    assert history == {"messages": expected}


def test_missing_results_are_not_found(client, pipeline):
    sid = client.post("/api/session").json()["session_id"]
    for path, what in (("report", "opportunity report"), ("action-plan", "action plan")):
        r = client.get(f"/api/session/{sid}/{path}")
        assert r.status_code == 404
        assert r.json()["error"]["code"] == "not_found" and what in r.json()["error"]["message"]
    assert client.get(f"/api/session/{sid}/advisor/history").json() == {"messages": []}
    for path in ("report", "action-plan", "advisor/history"):
        r = client.get(f"/api/session/no-such-session/{path}")
        assert r.status_code == 404 and r.json()["error"]["code"] == "session_not_found"


def test_history_is_bounded_and_content_only(client, pipeline):
    import backend.app.main as m
    sid = client.post("/api/session").json()["session_id"]
    m.sessions.get(sid).data["chat"] = [
        {"role": "user" if i % 2 == 0 else "assistant", "content": f"m{i}", "extra": "x"}
        for i in range(14)]
    msgs = client.get(f"/api/session/{sid}/advisor/history").json()["messages"]
    assert [x["content"] for x in msgs] == [f"m{i}" for i in range(4, 14)]   # last 10
    assert all(set(x) == {"role", "content"} for x in msgs)


def test_gets_are_allowed_while_an_operation_runs(client, pipeline):
    import backend.app.main as m
    sid, gen, out = run_full_journey(client)
    entered, release = threading.Event(), threading.Event()

    class Blocking(FakeLLM):
        def complete(self, messages, **k):
            entered.set()
            assert release.wait(5)
            return LLMResponse(content=GOOD_REPLY, provider="b", model="fake")

    m.advisor_service.chain = LLMChain([Blocking("b")])
    t = threading.Thread(target=lambda: client.post(
        "/api/advisor/chat", json={"session_id": sid, "message": "third"}))
    t.start()
    assert entered.wait(5)
    assert client.get(f"/api/session/{sid}").json()["op_running"] == "advisor"
    assert client.get(f"/api/session/{sid}/report").status_code == 200
    assert client.get(f"/api/session/{sid}/action-plan").status_code == 200
    assert len(client.get(f"/api/session/{sid}/advisor/history").json()["messages"]) == 4
    release.set()
    t.join(5)
    assert len(client.get(f"/api/session/{sid}/advisor/history").json()["messages"]) == 6


def test_gets_change_nothing(client, pipeline):
    import backend.app.main as m
    import copy
    sid, gen, out = run_full_journey(client)
    s = m.sessions.get(sid)
    before = (copy.deepcopy(s.data), s.generation)
    for path in ("", "/analysis", "/report", "/action-plan", "/advisor/history"):
        assert client.get(f"/api/session/{sid}{path}").status_code == 200
    assert (s.data, s.generation) == before


def test_regeneration_makes_old_results_unavailable(client, pipeline):
    sid, gen, out = run_full_journey(client)
    r = client.post("/api/profile", json={"session_id": sid, **PROFILE})
    assert r.status_code == 200 and r.json()["generation"] == gen + 1
    assert client.get(f"/api/session/{sid}/report").status_code == 404
    assert client.get(f"/api/session/{sid}/action-plan").status_code == 404
    assert client.get(f"/api/session/{sid}/advisor/history").json() == {"messages": []}
