"""Failure-classification hardening tests (deterministic; no network)."""
import io
import json

import pytest

from backend.app.llm.base import (AuthError, LLMChain, QuotaExhaustedError,
                                  RateLimitError)
from backend.app.llm.groq import GroqProvider
from backend.tests.fakes import FakeLLM

KEY = "test-key-only-not-real"


def chain(*behaviors_or_providers):
    provs = [p if isinstance(p, FakeLLM) else FakeLLM(f"p{i+1}", behavior=b)
             for i, (p, b) in enumerate(
                 (x, x) if isinstance(x, str) else (x, None)
                 for x in behaviors_or_providers)]
    return LLMChain(provs), provs


# --- A/B. 401/403 from primary -> auth fail-fast, no further Groq calls -------

def _patch_urlopen(monkeypatch, response_or_error):
    import urllib.request as ur
    def fake_open(req, timeout=None):
        if isinstance(response_or_error, Exception):
            raise response_or_error
        return response_or_error
    monkeypatch.setattr(ur, "urlopen", fake_open)


def _http_error(code):
    import urllib.error
    return urllib.error.HTTPError("url", code, "x", {}, io.BytesIO(b""))


@pytest.mark.parametrize("code", [401, 403])
def test_auth_failure_from_primary_fails_fast(monkeypatch, code):
    _patch_urlopen(monkeypatch, _http_error(code))
    calls = []
    provider = GroqProvider("m1", KEY)
    chain = LLMChain([provider, GroqProvider("m2", KEY), GroqProvider("m3", KEY)])

    import backend.app.llm.groq as groq_mod
    real_complete = GroqProvider.complete
    def counting_complete(self, *a, **k):
        calls.append(self.model)
        return real_complete(self, *a, **k)
    monkeypatch.setattr(GroqProvider, "complete", counting_complete)

    with pytest.raises(QuotaExhaustedError, match="Authentication"):
        chain.complete([{"role": "user", "content": "hi"}])
    assert calls == ["m1"]                       # 20B and Qwen never called


# --- C. auth failure from a later provider -> same fail-fast -----------------

def test_auth_failure_from_later_provider_fails_fast(monkeypatch):
    from backend.app.llm.base import LLMResponse
    state = {"n": 0}

    def scripted(self, *a, **k):
        state["n"] += 1
        if state["n"] == 1:                       # first provider rate-limited
            raise RateLimitError("groq 429")
        if state["n"] == 2:                        # second provider hit auth error
            raise AuthError("groq HTTP 401: credential rejected")
        return LLMResponse(content="x", provider=self.name, model=self.model)

    monkeypatch.setattr(GroqProvider, "complete", scripted)
    chain = LLMChain([GroqProvider("m1", KEY), GroqProvider("m2", KEY),
                      GroqProvider("m3", KEY)])
    with pytest.raises(QuotaExhaustedError, match="Authentication"):
        chain.complete([{"role": "user", "content": "hi"}])
    assert state["n"] == 2                        # third provider never called


# --- D. HTTP 200 malformed JSON -> recoverable, next provider tried -----------

def test_malformed_200_json_falls_through(monkeypatch):
    class BadBody:
        status = 200
        def read(self, n=-1):
            return b"this is not json{{{"
        def __enter__(self): return self
        def __exit__(self, *a): return False
    _patch_urlopen(monkeypatch, BadBody())
    with pytest.raises(ProviderUnavailable := __import__(
            "backend.app.llm.base", fromlist=["ProviderUnavailableError"]).ProviderUnavailableError):
        GroqProvider("m1", KEY).complete([{"role": "user", "content": "hi"}])


def test_malformed_200_json_chain_falls_to_next_provider(monkeypatch):
    import backend.app.llm.groq as groq_mod
    from backend.app.llm.base import LLMResponse
    real = GroqProvider.complete
    state = {"n": 0}

    def scripted(self, *a, **k):
        from backend.app.llm.base import ProviderUnavailableError
        if self.model == "m1":           # malformed on every attempt
            state["n"] += 1
            raise ProviderUnavailableError("groq returned malformed JSON body")
        return LLMResponse(content="recovered", provider=self.name, model=self.model)

    monkeypatch.setattr(GroqProvider, "complete", scripted)
    chain = LLMChain([GroqProvider("m1", KEY), GroqProvider("m2", KEY)])
    r = chain.complete([{"role": "user", "content": "hi"}])
    assert r.content == "recovered" and r.provider == "groq:m2"


# --- E. structurally invalid 200 (missing fields) -> recoverable --------------

def test_missing_fields_200_is_recoverable(monkeypatch):
    class EmptyChoices:
        status = 200
        def read(self, n=-1):
            return json.dumps({"unexpected": "shape"}).encode()
        def __enter__(self): return self
        def __exit__(self, *a): return False
    _patch_urlopen(monkeypatch, EmptyChoices())
    from backend.app.llm.base import ProviderUnavailableError
    with pytest.raises(ProviderUnavailableError, match="malformed response"):
        GroqProvider("m1", KEY).complete([{"role": "user", "content": "hi"}])


# --- F/G. timeout / connection error -> recoverable ----------------------------

@pytest.mark.parametrize("exc", [TimeoutError("timed out"),
                                 ConnectionError("reset by peer")])
def test_transport_errors_recoverable(monkeypatch, exc):
    _patch_urlopen(monkeypatch, exc)
    from backend.app.llm.base import ProviderUnavailableError
    with pytest.raises(ProviderUnavailableError, match="unreachable"):
        GroqProvider("m1", KEY).complete([{"role": "user", "content": "hi"}])


def test_transport_error_chain_continues():
    from backend.app.llm.base import LLMResponse, ProviderUnavailableError
    class Flaky(FakeLLM):
        def complete(self, messages, **k):
            self.calls += 1
            if self.behavior == "flaky":
                raise ProviderUnavailableError("groq unreachable (ConnectionError)")
            return super().complete(messages, **k)
    chain = LLMChain([Flaky("p1", behavior="flaky"), FakeLLM("p2")])
    r = chain.complete([{"role": "user", "content": "hi"}])
    assert r.provider == "p2"


# --- H. genuine programming errors NOT swallowed -------------------------------

@pytest.mark.parametrize("bug", [NameError("x"), AttributeError("x"),
                                 TypeError("x"), AssertionError("bug")])
def test_programming_errors_not_swallowed(bug):
    class Buggy(FakeLLM):
        def complete(self, messages, **k):
            raise bug
    with pytest.raises((NameError, AttributeError, TypeError, AssertionError)):
        LLMChain([Buggy("p1"), FakeLLM("p2")]).complete(
            [{"role": "user", "content": "hi"}])


# --- I. healthy primary: later providers untouched ------------------------------

def test_healthy_primary_skips_rest():
    chain = LLMChain([FakeLLM("p1"), FakeLLM("p2"), FakeLLM("p3")])
    r = chain.complete([{"role": "user", "content": "hi"}])
    assert r.provider == "p1"
    assert chain.providers[1].calls == 0 and chain.providers[2].calls == 0


# --- J. 429 behavior intact ------------------------------------------------------

def test_429_still_falls_through():
    chain = LLMChain([FakeLLM("p1", behavior="rate_limited"), FakeLLM("p2")])
    r = chain.complete([{"role": "user", "content": "hi"}])
    assert r.provider == "p2" and any(
        e.startswith("p1: RateLimitError") for e in r.error_trail)


# --- K. full exhaustion intact ----------------------------------------------------

def test_full_recoverable_failure_exhaustion_intact():
    chain = LLMChain([FakeLLM("p1", behavior="rate_limited"),
                      FakeLLM("p2", behavior="unavailable")])
    with pytest.raises(QuotaExhaustedError, match="p1.*p2"):
        chain.complete([{"role": "user", "content": "hi"}])


# --- L. no secret leakage ----------------------------------------------------------

def test_no_secret_leakage_in_failures(monkeypatch):
    _patch_urlopen(monkeypatch, _http_error(401))
    provider = GroqProvider("m1", KEY)
    with pytest.raises(AuthError) as ei:
        provider.complete([{"role": "user", "content": "hi"}])
    assert KEY not in str(ei.value)
    chain = LLMChain([provider, GroqProvider("m2", KEY)])
    with pytest.raises(QuotaExhaustedError) as ei2:
        chain.complete([{"role": "user", "content": "hi"}])
    assert KEY not in str(ei2.value)
    status = chain.status()
    assert KEY not in str(status)
