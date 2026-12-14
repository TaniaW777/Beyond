"""Temporary tests proving M5 DQ9 outgoing Groq call meter & Q8 schema capture."""
from __future__ import annotations

import io
import json
import urllib.error

import pytest

from backend.app.analysis.profile_analyzer import ProfileAnalyzer
from backend.app.discovery.base import DiscoveryService
from backend.app.discovery.groq_search import GroqSearchProvider
from backend.app.llm.base import LLMChain, QuotaExhaustedError
from backend.app.llm.groq import GroqProvider
from backend.app.schemas import DiscoveryStatus, ProfileInput


class _MockHttpResponse:
    def __init__(self, payload: dict):
        self._body = json.dumps(payload).encode("utf-8")

    def read(self) -> bytes:
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


def _http_err(code: int, *, headers: dict[str, str] | None = None, body: bytes = b"") -> urllib.error.HTTPError:
    return urllib.error.HTTPError(
        url="https://api.groq.com/openai/v1/chat/completions",
        code=code,
        msg=f"HTTP {code}",
        hdrs=headers or {},
        fp=io.BytesIO(body),
    )


def _valid_profile_json() -> str:
    return json.dumps({
        "summary": "Computer Science student seeking an ML scholarship.",
        "user_evidence": [{"kind": "degree", "value": "BSc CS"}],
        "goals": ["Master's scholarship in ML"],
        "constraints": [],
        "signal_to_explore": [],
        "section_assessments": {},
        "preparation_priorities": [],
        "profile_uncertainties": [],
        "search_signals": {
            "target_field": "Machine Learning",
            "target_degree": "Master's",
            "funding_requirement": "fully funded",
            "objectives": [{
                "id": "o1",
                "type": "scholarship",
                "field": "Machine Learning",
                "level": "Master's",
                "horizon": "now",
                "quote": "A fully funded Master's in ML",
                "source_fields": ["immediate_priority"],
            }],
        },
    })


def test_meter_inactive_without_env_dir(monkeypatch):
    monkeypatch.delenv("BEYOND_DQ9_LOG_DIR", raising=False)
    monkeypatch.setattr(
        "urllib.request.urlopen",
        lambda req, timeout=180: _MockHttpResponse({
            "choices": [{"message": {"content": "ok"}}],
            "usage": {"prompt_tokens": 1, "completion_tokens": 1},
        }),
    )
    resp = GroqProvider("openai/gpt-oss-120b", "k").complete([{"role": "user", "content": "hi"}])
    assert resp.content == "ok"


def test_meter_counts_profile_repair_failover_retries_and_browser_search_once(monkeypatch, tmp_path):
    monkeypatch.setenv("BEYOND_DQ9_LOG_DIR", str(tmp_path))
    monkeypatch.setenv("BEYOND_DQ9_MAX_CALLS", "30")

    http_calls = 0

    def fake_urlopen(req, timeout=180):
        nonlocal http_calls
        http_calls += 1
        payload = json.loads(req.data.decode("utf-8"))
        # Distinguish browser_search vs chat completion calls
        if payload.get("tools"):
            # Query 1 hits one 429 then succeeds; Query 2 succeeds first try -> 3 total search calls
            if http_calls == 6:
                raise _http_err(429, headers={"Retry-After": "1"})
            return _MockHttpResponse({
                "id": "resp-secret-id",
                "model": payload["model"],
                "choices": [{
                    "index": 0,
                    "finish_reason": "stop",
                    "message": {
                        "role": "assistant",
                        "content": '```json\n[{"name": "Secret Opp Name", "url": "https://example.org/opp"}]\n```',
                        "executed_tools": [{"type": "browser_search", "arguments": "{\"query\":\"private user query\"}", "output": "raw html/snippet"}],
                    },
                }],
                "usage": {"total_tokens": 1200},
            })

        # Chat completion sequence:
        # Call 1-3: model 1 raises 429 x3 (exhausts 1+2 retries) -> failover to model 2
        # Call 4: model 2 returns invalid JSON -> triggers ProfileAnalyzer repair
        # Call 5: repair succeeds with valid JSON on model 1
        if http_calls <= 3:
            raise _http_err(429)
        if http_calls == 4:
            return _MockHttpResponse({"choices": [{"message": {"content": "{not-valid-json"}}]})
        return _MockHttpResponse({"choices": [{"message": {"content": _valid_profile_json()}}]})

    monkeypatch.setattr("urllib.request.urlopen", fake_urlopen)

    chain = LLMChain([
        GroqProvider("openai/gpt-oss-120b", "fake-secret-key"),
        GroqProvider("openai/gpt-oss-20b", "fake-secret-key"),
    ])
    analysis = ProfileAnalyzer(chain).analyze(ProfileInput(immediate_priority="A fully funded Master's in ML"))
    assert analysis.search_signals.target_degree == "Master's"

    # 3 failed attempts on model 1 + 1 bad JSON on model 2 + 1 repair attempt on model 1 = 5 chat HTTP calls
    assert http_calls == 5

    search_provider = GroqSearchProvider("fake-secret-key")
    svc = DiscoveryService(primary=search_provider)
    run_res = svc.discover_run([
        {"theme": "scholarship:funded", "query": "fully funded ML scholarships"},
        {"theme": "scholarship:merit", "query": "ML scholarships international"},
    ])
    assert run_res.status == DiscoveryStatus.SUCCESS
    # +1 retry on query 1 + 1 query 2 = 3 browser_search calls -> 8 total HTTP calls
    assert http_calls == 8

    count_doc = json.loads((tmp_path / "dq9_call_count.json").read_text(encoding="utf-8"))
    assert count_doc["total_calls"] == 8
    assert count_doc["limit"] == 30

    events = [json.loads(line) for line in (tmp_path / "dq9_calls.jsonl").read_text(encoding="utf-8").splitlines()]
    assert len(events) == 8
    assert [e["channel"] for e in events] == ["llm_chat"] * 5 + ["browser_search"] * 3
    assert [e["seq"] for e in events] == list(range(1, 9))

    # Q8 redacted structural file captures keys/types/flags without secret values/PII
    q8_text = (tmp_path / "q8_browser_search_structure.json").read_text(encoding="utf-8")
    assert "Secret Opp Name" not in q8_text
    assert "private user query" not in q8_text
    assert "fake-secret-key" not in q8_text
    assert "https://example.org" not in q8_text
    q8_doc = json.loads(q8_text)
    msg_fields = q8_doc["structure"]["fields"]["choices"]["item_schemas"][0]["fields"]["message"]["fields"]
    assert msg_fields["content"]["has_json_fence"] is True
    assert msg_fields["content"]["has_url"] is True
    assert "executed_tools" in msg_fields


def test_meter_enforces_hard_30_call_ceiling_without_retries_or_failover(monkeypatch, tmp_path):
    monkeypatch.setenv("BEYOND_DQ9_LOG_DIR", str(tmp_path))
    monkeypatch.delenv("BEYOND_DQ9_MAX_CALLS", raising=False)  # verifies default == 30

    real_urlopen_calls = 0

    def fake_urlopen(req, timeout=180):
        nonlocal real_urlopen_calls
        real_urlopen_calls += 1
        return _MockHttpResponse({
            "choices": [{"message": {"content": "ok"}}],
            "usage": {"total_tokens": 10},
        })

    monkeypatch.setattr("urllib.request.urlopen", fake_urlopen)

    chain = LLMChain([
        GroqProvider("openai/gpt-oss-120b", "fake-key"),
        GroqProvider("openai/gpt-oss-20b", "fake-key"),
    ])
    for _ in range(29):
        chain.complete([{"role": "user", "content": "ping"}])
    assert real_urlopen_calls == 29

    # 30th call via browser_search uses final allowed slot
    search_provider = GroqSearchProvider("fake-key")
    svc = DiscoveryService(primary=search_provider)
    res_30 = svc.discover_run([{"theme": "scholarship:funded", "query": "q1"}])
    assert res_30.status == DiscoveryStatus.NO_CANDIDATES
    assert real_urlopen_calls == 30

    # 31st call via LLMChain is blocked BEFORE urlopen and raises QuotaExhaustedError immediately (no failover)
    with pytest.raises(QuotaExhaustedError):
        chain.complete([{"role": "user", "content": "ping 31"}])
    assert real_urlopen_calls == 30

    # 31st/32nd calls via DiscoveryService are blocked BEFORE urlopen cleanly as budget_exhausted
    res_blocked = svc.discover_run([
        {"theme": "scholarship:funded", "query": "q2"},
        {"theme": "scholarship:merit", "query": "q3"},
    ])
    assert res_blocked.status == DiscoveryStatus.BUDGET_EXHAUSTED
    assert res_blocked.shared_budget_stopped is True
    assert real_urlopen_calls == 30

    count_doc = json.loads((tmp_path / "dq9_call_count.json").read_text(encoding="utf-8"))
    assert count_doc["total_calls"] == 30
    assert count_doc["limit"] == 30
