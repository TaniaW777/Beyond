"""Bounded exponential backoff tests (sleep mocked; deterministic)."""
import pytest

from backend.app.llm.base import (AuthError, LLMChain, LLMResponse,
                                  ProviderUnavailableError, QuotaExhaustedError,
                                  RateLimitError, RETRY_DELAYS_S, MAX_RETRY_DELAY_S)
from backend.tests.fakes import FakeLLM


class Scripted(FakeLLM):
    """Fails N times with the given error, then succeeds."""
    def __init__(self, name, errors, content="ok"):
        super().__init__(name, content=content)
        self.errors = list(errors)      # exception instances to raise in order
        self.attempts = 0

    def complete(self, messages, **k):
        self.attempts += 1
        if self.errors:
            raise self.errors.pop(0)
        return LLMResponse(content=self._content, provider=self.name,
                           model="fake", json_mode=k.get("json_mode", False))


def chain_with(*providers):
    sleeps = []
    chain = LLMChain(list(providers), sleep_fn=sleeps.append)
    return chain, sleeps


def test_429_retry_then_success():
    p = Scripted("p1", [RateLimitError("429")])
    chain, sleeps = chain_with(p)
    r = chain.complete([{"role": "user", "content": "hi"}])
    assert r.provider == "p1" and p.attempts == 2
    assert sleeps == [RETRY_DELAYS_S[0]]


def test_429_persistent_then_chain_continues():
    p1 = Scripted("p1", [RateLimitError("429")] * 10)
    p2 = FakeLLM("p2")
    chain, sleeps = chain_with(p1, p2)
    r = chain.complete([{"role": "user", "content": "hi"}])
    assert r.provider == "p2"
    assert p1.attempts == 1 + len(RETRY_DELAYS_S)          # bounded retries
    assert sleeps == list(RETRY_DELAYS_S)
    assert any("x%d attempts" % (1 + len(RETRY_DELAYS_S)) in e
               for e in r.error_trail)


def test_timeout_retry_then_success():
    p = Scripted("p1", [ProviderUnavailableError("groq unreachable (TimeoutError)")])
    chain, sleeps = chain_with(p)
    r = chain.complete([{"role": "user", "content": "hi"}])
    assert r.provider == "p1" and p.attempts == 2 and sleeps == [1.0]


def test_connection_failure_retry_then_success():
    p = Scripted("p1", [ProviderUnavailableError("groq unreachable (ConnectionError)"),
                        ProviderUnavailableError("groq unreachable (ConnectionError)")])
    chain, sleeps = chain_with(p)
    r = chain.complete([{"role": "user", "content": "hi"}])
    assert r.provider == "p1" and p.attempts == 3
    assert sleeps == [1.0, 2.0]


def test_auth_error_never_retried():
    p = Scripted("p1", [AuthError("groq HTTP 401")])
    p2 = FakeLLM("p2")
    chain, sleeps = chain_with(p, p2)
    with pytest.raises(QuotaExhaustedError, match="Authentication"):
        chain.complete([{"role": "user", "content": "hi"}])
    assert p.attempts == 1 and p2.calls == 0 and sleeps == []


def test_programming_error_never_retried():
    class Buggy(FakeLLM):
        def complete(self, messages, **k):
            self.calls += 1
            raise TypeError("our bug")
    p = Buggy("p1")
    chain, sleeps = chain_with(p, FakeLLM("p2"))
    with pytest.raises(TypeError):
        chain.complete([{"role": "user", "content": "hi"}])
    assert p.calls == 1 and sleeps == []


def test_retry_limit_respected_no_unbounded_loop():
    p = Scripted("p1", [RateLimitError("429")] * 100)
    chain, sleeps = chain_with(p)
    with pytest.raises(QuotaExhaustedError):
        chain.complete([{"role": "user", "content": "hi"}])
    assert p.attempts == 1 + len(RETRY_DELAYS_S) == 3
    assert sleeps == [1.0, 2.0]                    # exactly the bounded sequence


def test_max_backoff_delay_respected():
    assert max(RETRY_DELAYS_S) <= MAX_RETRY_DELAY_S
    assert sum(RETRY_DELAYS_S) <= 2 * MAX_RETRY_DELAY_S   # total wait stays tiny
    # and the chain never schedules more than the sequence per provider
    p = Scripted("p1", [RateLimitError("429")] * 99)
    chain, sleeps = chain_with(p)
    try:
        chain.complete([{"role": "user", "content": "hi"}])
    except QuotaExhaustedError:
        pass
    assert all(d <= MAX_RETRY_DELAY_S for d in sleeps) and len(sleeps) == 2


def test_success_path_unchanged_no_sleeps():
    p1, p2 = FakeLLM("p1"), FakeLLM("p2")
    chain, sleeps = chain_with(p1, p2)
    r = chain.complete([{"role": "user", "content": "hi"}])
    assert r.provider == "p1" and p2.calls == 0 and sleeps == []


def test_exhaustion_still_clean_with_trail():
    chain, sleeps = chain_with(FakeLLM("p1", behavior="rate_limited"),
                               FakeLLM("p2", behavior="unavailable"))
    with pytest.raises(QuotaExhaustedError, match="p1.*p2"):
        chain.complete([{"role": "user", "content": "hi"}])
    assert len(sleeps) == 2 * len(RETRY_DELAYS_S)   # per-provider bounded retries
