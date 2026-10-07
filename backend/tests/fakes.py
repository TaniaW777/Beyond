"""Shared test fakes: LLM and discovery providers with scriptable behavior.
No network, no paid services, no real keys."""
from __future__ import annotations

from backend.app.discovery.base import DiscoveryProvider, DiscoveryResult, SearchQuotaExhaustedError
from backend.app.llm.base import LLMProvider, LLMResponse, ProviderUnavailableError, RateLimitError
from backend.app.schemas import OpportunityCandidate


class FakeLLM(LLMProvider):
    def __init__(self, name="fake", behavior="ok", content='{"ok": true}'):
        self._name = name
        self.behavior = behavior  # ok | rate_limited | unavailable
        self._content = content
        self.calls = 0

    @property
    def name(self):  # type: ignore[override]
        return self._name

    def available(self) -> bool:
        return self.behavior != "unconfigured"

    def complete(self, messages, *, temperature=0.3, max_tokens=2000, json_mode=False):
        self.calls += 1
        if self.behavior == "rate_limited":
            raise RateLimitError(f"{self._name} 429")
        if self.behavior == "unavailable":
            raise ProviderUnavailableError(f"{self._name} down")
        return LLMResponse(content=self._content, provider=self._name,
                           model="fake-model", json_mode=json_mode)


class FakeSearch(DiscoveryProvider):
    def __init__(self, behavior="ok", quota_after=0):
        self.behavior = behavior  # ok | quota
        self.quota_after = quota_after
        self.calls = 0

    @property
    def name(self):  # type: ignore[override]
        return "fake_search"

    def available(self) -> bool:
        return True

    def discover(self, query, *, max_results=8):
        self.calls += 1
        if self.behavior == "quota" or (self.quota_after and self.calls > self.quota_after):
            raise SearchQuotaExhaustedError("fake budget spent")
        cands = [OpportunityCandidate(name=f"Fake Opp {i}", url=f"https://org{i}.example.org/program",
                                      source="live_search", discovered_via="fake_search")
                 for i in range(3)]
        return DiscoveryResult(candidates=cands[:max_results], live_search_used=True,
                                provider=self.name, tokens_spent=1000)
