"""Contract fixtures shared with the frontend (execution plan §7).

Runs a full journey through the real API with fakes (no network, no Groq),
normalizes the values that change on every run (session ID, timestamps), and
compares the responses with the JSON files the frontend tests use, in
frontend/src/test/fixtures/api/. A field added, renamed or removed on either
side fails here or in the frontend tests.

To regenerate after an intended contract change:
    cd backend && BEYOND_WRITE_FIXTURES=1 .venv/Scripts/python.exe -m pytest tests/test_contract_fixtures.py -q -p no:cacheprovider
"""
import json
import os
from contextlib import ExitStack
from pathlib import Path

import pytest

from backend.app import limits
from backend.app.discovery.base import DiscoveryService
from backend.app.llm.base import LLMChain
from backend.app.verification.extract import StaticEvidenceExtractor
from backend.app.verification.fetcher import FetchResult
from backend.app.verification.pipeline import VerificationService
from backend.tests.fakes import FakeLLM, FakeSearch
from backend.tests.test_advisor_2g import GOOD_REPLY
from backend.tests.test_discovery_2b import FULL_SIG, make_analysis
from backend.tests.test_verification_pipeline_api import DRAFTS, OFFICIAL_PAGE

FIXTURE_DIR = Path(__file__).resolve().parents[2] / "frontend" / "src" / "test" / "fixtures" / "api"
FIXED_TIME = "2026-01-01T00:00:00Z"
FIXED_SESSION = "session-fixture"
PROFILE = {"immediate_priority": "A fully funded Master's in ML/AI",
           "personal_story_background": "Final-year Computer Science student.",
           "target_fields_specializations": ["ML/AI"],
           "career_goals": ["Applied ML research for public-interest work."]}


def normalize(value, session_id):
    if isinstance(value, dict):
        out = {}
        for k, v in value.items():
            if (k.endswith("_at") or k == "discovery_timestamp") and v is not None:
                out[k] = FIXED_TIME
            elif k == "session_id" and v is not None:
                out[k] = FIXED_SESSION
            elif k == "duration_ms":
                # wall-clock instrumentation is volatile; the key/shape is the
                # contract, the measured value is not.
                out[k] = 0
            else:
                out[k] = normalize(v, session_id)
        return out
    if isinstance(value, list):
        return [normalize(v, session_id) for v in value]
    if isinstance(value, str) and session_id and session_id in value:
        return value.replace(session_id, FIXED_SESSION)
    return value


class PageFetcher:
    def fetch(self, url):
        return FetchResult(requested_url=url, final_url=url, status=200,
                           content_type="text/html", text=OFFICIAL_PAGE)


def collect(client, monkeypatch) -> dict:
    import backend.app.main as m
    analysis_json = json.dumps(make_analysis(**FULL_SIG).model_dump(mode="json"))
    monkeypatch.setattr(m.analyzer, "chain", LLMChain([FakeLLM("fake", content=analysis_json)]))
    monkeypatch.setattr(m, "discovery", DiscoveryService(primary=FakeSearch()))
    monkeypatch.setattr(m, "verification_service", VerificationService(
        fetcher=PageFetcher(), extractor=StaticEvidenceExtractor(DRAFTS)))
    monkeypatch.setattr(m.advisor_service, "chain", LLMChain([FakeLLM("f", content=GOOD_REPLY)]))

    out: dict = {}
    out["session_created"] = client.post("/api/session").json()
    profile = client.post("/api/profile", json={"session_id": None, "profile": PROFILE})
    out["profile"] = profile.json()
    sid, gen = out["profile"]["session_id"], out["profile"]["generation"]
    out["discover"] = client.post("/api/discover", json={"session_id": sid,
                                                         "generation": gen}).json()
    gen = out["discover"]["generation"]
    first = out["discover"]["selected_ids"][0]
    out["verify_one"] = client.post("/api/verify", json={
        "session_id": sid, "generation": gen, "candidate_ids": [first]}).json()
    for cid in out["discover"]["selected_ids"][1:]:
        client.post("/api/verify", json={"session_id": sid, "generation": gen,
                                         "candidate_ids": [cid]})
    out["match"] = client.post("/api/match", json={"session_id": sid, "generation": gen}).json()
    out["report"] = client.post("/api/report", json={"session_id": sid,
                                                     "generation": gen}).json()
    out["action_plan"] = client.post("/api/action-plan", json={"session_id": sid,
                                                               "generation": gen}).json()
    out["advisor_chat"] = client.post("/api/advisor/chat", json={
        "session_id": sid, "generation": gen, "message": "Which opportunity first?"}).json()
    out["advisor_history"] = client.get(f"/api/session/{sid}/advisor/history").json()
    out["session_summary"] = client.get(f"/api/session/{sid}").json()

    # error envelopes the frontend must handle
    out["error_session_not_found"] = client.get("/api/session/no-such-session").json()
    out["error_validation"] = client.post("/api/discover", json={}).json()
    out["error_stale_generation"] = client.post("/api/discover", json={
        "session_id": sid, "generation": gen - 1}).json()
    slots = limits.Slots(wait_s={"llm": 0.01})
    monkeypatch.setattr(limits, "_slots", slots)
    with ExitStack() as stack:
        for _ in range(3):
            stack.enter_context(slots.hold("llm"))
        out["error_busy"] = client.post("/api/advisor/chat", json={
            "session_id": sid, "message": "Again?"}).json()
    monkeypatch.setattr(limits, "_limiter", limits.Limiter(clock=limits.FakeClock(1_000.0)))
    for _ in range(10):
        client.post("/api/session")
    out["error_rate_limited"] = client.post("/api/session").json()

    out["session_summary"]["expires_in_s"] = 3600       # wall-clock dependent
    return {name: normalize(body, sid) for name, body in out.items()}


def test_frontend_fixtures_are_current(client, monkeypatch):
    fixtures = collect(client, monkeypatch)
    if os.environ.get("BEYOND_WRITE_FIXTURES") == "1":
        FIXTURE_DIR.mkdir(parents=True, exist_ok=True)
        for name, body in fixtures.items():
            (FIXTURE_DIR / f"{name}.json").write_text(
                json.dumps(body, indent=2, ensure_ascii=False) + "\n", encoding="utf-8",
                newline="\n")   # LF on every OS (no CRLF churn when regenerated on Windows)
    for name, body in fixtures.items():
        path = FIXTURE_DIR / f"{name}.json"
        assert path.exists(), f"missing fixture {path.name}; regenerate (see module docstring)"
        stored = json.loads(path.read_text(encoding="utf-8"))
        assert stored == body, f"{path.name} is out of date; regenerate (see module docstring)"
    extra = {p.stem for p in FIXTURE_DIR.glob("*.json")} - set(fixtures)
    assert not extra, f"fixtures with no backend source: {sorted(extra)}"


def test_collected_responses_are_deterministic(client, monkeypatch):
    import backend.app.main as m
    from backend.app.sessions import SessionStore
    first = collect(client, monkeypatch)
    monkeypatch.setattr(m, "sessions", SessionStore())
    monkeypatch.setattr(limits, "_limiter", limits.Limiter(enabled=False))
    second = collect(client, monkeypatch)
    assert first == second
