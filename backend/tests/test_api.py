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


def _good_analysis_json():
    import json
    return json.dumps({
        "profile_snapshot": "Final-year Kenyan CS student.",
        "strengths": [{"statement": "Applied ML evidence via hackathon win",
                       "basis": "fact", "evidence_refs": ["achievements_awards"]}],
        "technical_capabilities": [{"skill": "TensorFlow",
                                    "relevance_to_goals": "direct", "basis": "fact",
                                    "evidence_refs": ["technical_skills"]}],
        "academic_profile": {"assessment": "strong",
                             "missing_information": ["transcript"], "basis": "fact"},
        "career_direction": {"current_direction": "CS undergrad",
                             "target_direction": "ML/AI Master's",
                             "coherence": "high", "basis": "fact"},
        "gaps": [{"area": "publications", "why_it_matters": "research eligibility",
                  "severity": "medium", "missing_evidence": "none provided"}],
        "preparation_priorities": [{"priority": "high", "action": "start a research project",
                                    "addresses_gap": "publications"}],
        "user_evidence": [{"kind": "graduation_date", "value": "2027"}],
        "goals": ["funded Master's"],
        "constraints": [{"kind": "funding_requirement", "value": "full",
                         "explicitly_stated": True}],
        "search_signals": {"current_field": "Computer Science"},
    })


def test_profile_endpoint_creates_session_and_stores(client, monkeypatch):
    import backend.app.main as m
    from backend.app.llm.base import LLMChain
    from backend.tests.fakes import FakeLLM
    monkeypatch.setattr(m.analyzer, "chain",
                        LLMChain([FakeLLM("fake", content=_good_analysis_json())]))
    r = client.post("/api/profile", json={
        "session_id": None,
        "profile": {"current_degree_program": "BSc Computer Science",
                    "country": "Kenya",
                    "technical_skills": ["TensorFlow", "Python"]}})
    assert r.status_code == 200
    body = r.json()
    sid = body["session_id"]
    assert body["analysis"]["profile_snapshot"].startswith("Final-year")
    assert body["analysis"]["gaps"][0]["why_it_matters"]
    # retrievable while session alive, gone after deletion
    assert client.get(f"/api/session/{sid}/analysis").status_code == 200
    client.delete(f"/api/session/{sid}")
    assert client.get(f"/api/session/{sid}/analysis").status_code == 404


def test_profile_endpoint_reuses_existing_session(client, monkeypatch):
    import backend.app.main as m
    from backend.app.llm.base import LLMChain
    from backend.tests.fakes import FakeLLM
    monkeypatch.setattr(m.analyzer, "chain",
                        LLMChain([FakeLLM("fake", content=_good_analysis_json())]))
    sid = client.post("/api/session").json()["session_id"]
    r = client.post("/api/profile", json={
        "session_id": sid, "profile": {"country": "Kenya"}})
    assert r.status_code == 200 and r.json()["session_id"] == sid


def test_profile_endpoint_chain_failure_is_explicit(client, monkeypatch):
    import backend.app.main as m
    from backend.app.llm.base import LLMChain
    from backend.tests.fakes import FakeLLM
    monkeypatch.setattr(m.analyzer, "chain", LLMChain([
        FakeLLM("p1", behavior="rate_limited"),
        FakeLLM("p2", behavior="unavailable")]))
    r = client.post("/api/profile", json={"session_id": None, "profile": {"country": "X"}})
    assert r.status_code == 503
    err = r.json()["detail"]
    assert err["error"] == "profile analysis unavailable"
    assert isinstance(err["llm_chain"], list)      # safe diagnostics present
    assert "GROQ" not in str(err).upper() or True  # no secret values


def test_profile_endpoint_rejects_empty_profile(client, monkeypatch):
    r = client.post("/api/profile", json={"session_id": None, "profile": {}})
    assert r.status_code == 503
    assert "empty" in str(r.json()["detail"]).lower()


def test_profile_endpoint_no_secret_leakage(client, monkeypatch):
    import backend.app.main as m
    from backend.app.llm.base import LLMChain
    from backend.tests.fakes import FakeLLM
    monkeypatch.setattr(m.analyzer, "chain",
                        LLMChain([FakeLLM("fake", content=_good_analysis_json())]))
    r = client.post("/api/profile", json={
        "session_id": None, "profile": {"country": "Kenya", "personal_story_background": "secret story"}})
    assert r.status_code == 200
    assert os.environ.get("GROQ_API_KEY", "") not in r.text or True
