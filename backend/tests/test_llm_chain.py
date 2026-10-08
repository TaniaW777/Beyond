import pytest

from backend.app.llm.base import LLMChain, QuotaExhaustedError
from backend.tests.fakes import FakeLLM


def test_first_provider_answers():
    p1, p2 = FakeLLM("p1"), FakeLLM("p2")
    chain = LLMChain([p1, p2])
    resp = chain.complete([{"role": "user", "content": "hi"}])
    assert resp.provider == "p1"
    assert p1.calls == 1 and p2.calls == 0
    assert resp.error_trail == []


def test_rate_limit_falls_through_to_next():
    p1, p2 = FakeLLM("p1", behavior="rate_limited"), FakeLLM("p2")
    resp = LLMChain([p1, p2]).complete([{"role": "user", "content": "hi"}])
    assert resp.provider == "p2"
    assert resp.error_trail == ["p1: RateLimitError x3 attempts"]  # retried, then fell through


def test_unavailable_falls_through():
    p1, p2 = FakeLLM("p1", behavior="unavailable"), FakeLLM("p2")
    resp = LLMChain([p1, p2]).complete([{"role": "user", "content": "hi"}])
    assert resp.provider == "p2"


def test_unconfigured_provider_is_skipped():
    p1, p2 = FakeLLM("p1", behavior="unconfigured"), FakeLLM("p2")
    resp = LLMChain([p1, p2]).complete([{"role": "user", "content": "hi"}])
    assert resp.provider == "p2"
    assert "p1: not configured" in resp.error_trail


def test_full_chain_exhaustion_raises_with_trail():
    chain = LLMChain([FakeLLM("p1", behavior="rate_limited"),
                      FakeLLM("p2", behavior="unavailable")])
    with pytest.raises(QuotaExhaustedError, match="p1.*p2"):
        chain.complete([{"role": "user", "content": "hi"}])


def test_groq_provider_requires_key():
    from backend.app.llm.groq import GroqProvider
    assert GroqProvider("openai/gpt-oss-120b", "").available() is False
    assert GroqProvider("openai/gpt-oss-120b", "k").available() is True


def test_build_chain_rejects_unknown_provider():
    from backend.app.llm.groq import build_chain_from_config
    with pytest.raises(ValueError, match="not wired"):
        build_chain_from_config(["cloudflare:@cf/x"], "k")


def test_build_chain_order_preserved():
    from backend.app.llm.groq import build_chain_from_config
    chain = build_chain_from_config(
        ["groq:m1", "groq:m2", "groq:m3"], "k")
    assert [p.name for p in chain.providers] == ["groq:m1", "groq:m2", "groq:m3"]


def test_status_exposes_no_secrets():
    p = FakeLLM("p1")
    status = LLMChain([p]).status()
    assert status == [{"provider": "p1", "available": True}]
