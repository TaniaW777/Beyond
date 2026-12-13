"""R1 (user decision 2026-11-08): a rerun keeps the last successful results.
The last complete result set is snapshotted when a plan is built on a report
with entries; a new generation never clears it; restore-results puts it back
under a new generation. Fakes only; no network, no Groq."""
import copy

import pytest

from backend.tests.test_retrieval import pipeline, run_full_journey  # noqa: F401 (fixture)

PROFILE = {"profile": {"immediate_priority": "A fully funded Master's in ML/AI"}}


def summary(client, sid):
    return client.get(f"/api/session/{sid}").json()


def test_complete_run_is_snapshotted(client, pipeline):
    import backend.app.main as m
    sid, gen, out = run_full_journey(client)
    s = m.sessions.get(sid)
    assert s.data["last_good"]["generation"] == gen
    saved = s.data["last_good"]["data"]
    assert saved["report"] == out["report"] and saved["action_plan"] == out["plan"]
    assert summary(client, sid)["previous_results"] == {"generation": gen}


def test_snapshot_keeps_the_chat_of_its_generation(client, pipeline):
    import backend.app.main as m
    sid, gen, out = run_full_journey(client)        # includes 2 advisor messages
    chat = m.sessions.get(sid).data["last_good"]["data"]["chat"]
    assert [x["role"] for x in chat] == ["user", "assistant", "user", "assistant"]


def test_a_new_run_keeps_the_snapshot_and_restore_brings_it_back(client, pipeline):
    import backend.app.main as m
    sid, gen, out = run_full_journey(client)
    s = m.sessions.get(sid)
    before = copy.deepcopy(s.data["last_good"]["data"])
    # rerun: the profile succeeds (new generation, later results cleared)...
    r = client.post("/api/profile", json={"session_id": sid, **PROFILE})
    assert r.status_code == 200
    assert "report" not in s.data and "action_plan" not in s.data
    assert s.data["last_good"]["data"] == before     # ...but the snapshot survives
    # ...then the run fails: restore the earlier results
    r = client.post(f"/api/session/{sid}/restore-results")
    assert r.status_code == 200
    body = r.json()
    assert body["generation"] == s.generation and body["has_report"] and body["has_action_plan"]
    assert client.get(f"/api/session/{sid}/report").json() == out["report"]
    assert client.get(f"/api/session/{sid}/action-plan").json() == out["plan"]
    hist = client.get(f"/api/session/{sid}/advisor/history").json()["messages"]
    assert len(hist) == 4
    # the advisor works again on the restored results, at the new generation
    r = client.post("/api/advisor/chat", json={"session_id": sid, "generation": body["generation"],
                                               "message": "And now?"})
    assert r.status_code == 200
    assert len(s.data["last_good"]["data"]["chat"]) == 6


def test_restore_invalidates_requests_from_the_abandoned_run(client, pipeline):
    sid, gen, out = run_full_journey(client)
    rerun = client.post("/api/profile", json={"session_id": sid, **PROFILE}).json()
    client.post(f"/api/session/{sid}/restore-results")
    r = client.post("/api/discover", json={"session_id": sid, "generation": rerun["generation"]})
    assert r.status_code == 409 and r.json()["error"]["code"] == "stale_generation"


def test_restore_without_earlier_results_is_not_found(client, pipeline):
    sid = client.post("/api/session").json()["session_id"]
    r = client.post(f"/api/session/{sid}/restore-results")
    assert r.status_code == 404 and r.json()["error"]["code"] == "not_found"
    assert summary(client, sid)["previous_results"] is None
    r = client.post("/api/session/no-such/restore-results")
    assert r.status_code == 404 and r.json()["error"]["code"] == "session_not_found"


def test_a_run_without_checked_opportunities_is_not_a_success(client, pipeline, monkeypatch):
    """A plan can't be built without a report entry; nothing is snapshotted."""
    import backend.app.main as m
    from backend.app.verification.extract import StaticEvidenceExtractor
    from backend.app.verification.fetcher import FetchResult
    from backend.app.verification.pipeline import VerificationService

    class Down:
        def fetch(self, url):
            return FetchResult(requested_url=url, error="deadline_exceeded", error_kind="transient")

    monkeypatch.setattr(m, "verification_service",
                        VerificationService(fetcher=Down(), extractor=StaticEvidenceExtractor([])))
    p = client.post("/api/profile", json={"session_id": None, **PROFILE}).json()
    sid = p["session_id"]
    d = client.post("/api/discover", json={"session_id": sid}).json()
    for cid in d["selected_ids"]:
        assert client.post("/api/verify", json={"session_id": sid, "candidate_ids": [cid]}).status_code == 503
    assert client.post("/api/match", json={"session_id": sid}).status_code == 400
    assert "last_good" not in m.sessions.get(sid).data


def test_restore_runs_under_a_lease(client, pipeline):
    import backend.app.main as m
    sid, gen, out = run_full_journey(client)
    s = m.sessions.get(sid)
    with m.sessions.lease(s, "discover"):
        r = client.post(f"/api/session/{sid}/restore-results")
    assert r.status_code == 409 and r.json()["error"]["code"] == "operation_in_progress"


def test_end_session_removes_the_snapshot(client, pipeline):
    import backend.app.main as m
    sid, gen, out = run_full_journey(client)
    assert client.delete(f"/api/session/{sid}").status_code == 200
    assert m.sessions.get(sid) is None
