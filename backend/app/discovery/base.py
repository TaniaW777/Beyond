"""Web-discovery provider abstraction.

Discovery providers return CANDIDATES, never verified facts. The only wired
live provider is Groq browser search. There is deliberately NO invented second
live provider — when live discovery is unavailable, DiscoveryService returns
an explicitly degraded result (user-provided links / registry booster only,
labeled as such). Cached or registry data must never be presented as freshly
discovered — enforced by the `source` field on every candidate.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field

from ..schemas import OpportunityCandidate


class DiscoveryError(Exception):
    pass


class SearchQuotaExhaustedError(DiscoveryError):
    """Live search budget for the day is spent. Triggers the degraded state."""


@dataclass
class DiscoveryResult:
    candidates: list[OpportunityCandidate] = field(default_factory=list)
    live_search_used: bool = False
    degraded: bool = False
    degradation_reason: str = ""
    provider: str = ""
    tokens_spent: int = 0


class DiscoveryProvider(ABC):
    """A source of opportunity candidates."""

    name: str = "abstract"

    @abstractmethod
    def discover(self, query: str, *, max_results: int = 8) -> DiscoveryResult:
        ...

    @abstractmethod
    def available(self) -> bool:
        ...


class UserLinksSource(DiscoveryProvider):
    """User-supplied opportunity links — always available, honestly labeled."""
    name = "user_links"

    def __init__(self):
        self._links: list[str] = []

    def add_link(self, url: str) -> None:
        if url not in self._links:
            self._links.append(url)

    def available(self) -> bool:
        return True

    def discover(self, query: str, *, max_results: int = 8) -> DiscoveryResult:
        cands = [OpportunityCandidate(name=url, url=url, source="user_provided",
                                      discovered_via="user_links")
                 for url in self._links[:max_results]]
        return DiscoveryResult(candidates=cands, live_search_used=False,
                                degraded=False, provider=self.name)


class DiscoveryService:
    """Primary live provider + user links. Falls back to an EXPLICIT degraded
    state when live search fails or its quota is exhausted."""

    def __init__(self, primary: DiscoveryProvider | None):
        self.primary = primary
        self.user_links = UserLinksSource()

    def discover(self, query: str, *, max_results: int = 8) -> DiscoveryResult:
        if self.primary is not None and self.primary.available():
            try:
                result = self.primary.discover(query, max_results=max_results)
                # merge in user links (labeled) alongside live results
                extra = self.user_links.discover(query, max_results=max_results)
                result.candidates.extend(extra.candidates)
                return result
            except SearchQuotaExhaustedError as e:
                reason = f"live search quota exhausted: {e}"
        else:
            reason = "live search not configured"
        # degraded state: user links only, clearly marked
        result = self.user_links.discover(query, max_results=max_results)
        result.degraded = True
        result.degradation_reason = reason
        return result
