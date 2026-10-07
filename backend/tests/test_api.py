import os
import pytest

os.environ.setdefault("GROQ_API_KEY", "test-key-only")  # never a real key

from fastapi.testclient import TestClient  # noqa: E402

from backend.app.main import app  # noqa: E402


@pytest.fixture()
def client():
    return TestClient(app)


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200 and r.json()["status"] == "ok"


def test_status_exposes_chain_without_secrets(client):
    r = client.get("/api/status")
    body = r.json()
    assert r.status_code == 200
    assert body["llm_chain"][0]["provider"].startswith("groq:")
    assert "test-key-only" not in r.text and "GROQ_API_KEY" not in r.text


def test_session_lifecycle(client):
    sid = client.post("/api/session").json()["session_id"]
    assert client.delete(f"/api/session/{sid}").status_code == 200
    assert client.delete(f"/api/session/{sid}").status_code == 404


def test_match_endpoint(client):
    r = client.post("/api/match", json={
        "requirements": [{"kind": "degree_by_date",
                          "description": "Bachelor's degree by August 2027."}],
        "profile": {"summary": "", "evidence": [
            {"kind": "degree_by_date", "value": "graduation July 2027"}],
            "goals": [], "constraints": []}})
    assert r.status_code == 200
    assert r.json()["assessments"][0]["status"] == "potential_match"


def test_profile_analyze_endpoint_stores_in_session(client, monkeypatch):
    import backend.app.main as m
    from backend.tests.fakes import FakeLLM
    from backend.app.llm.base import LLMChain
    monkeypatch.setattr(m.analyzer, "chain", LLMChain([FakeLLM("fake", content='{"narrative_summary": "x", "search_signals": {}}')]))
    sid = client.post("/api/session").json()["session_id"]
    r = client.post("/api/profile/analyze",
                    json={"session_id": sid, "profile_text": "CS student"})
    assert r.status_code == 200
    assert r.json()["provider"] == "fake"
    # retrievable while session alive
    assert client.get(f"/api/session/{sid}/analysis").status_code == 200
    # gone after deletion — nothing persists beyond the session
    client.delete(f"/api/session/{sid}")
    assert client.get(f"/api/session/{sid}/analysis").status_code == 404


def test_profile_analyze_requires_valid_session(client, monkeypatch):
    r = client.post("/api/profile/analyze",
                    json={"session_id": "bogus", "profile_text": "x"})
    assert r.status_code == 404
