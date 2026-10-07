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

from ..schemas import DiscoveryStatus, OpportunityCandidate
from .dedupe import deduplicate


class DiscoveryError(Exception):
    pass


class SearchQuotaExhaustedError(DiscoveryError):
    """Live search budget for the day is spent. Triggers the degraded state."""


class ProviderUnavailableDiscoveryError(DiscoveryError):
    """Live search provider failed unexpectedly (not a quota issue)."""


@dataclass
class QueryRun:
    theme: str
    query: str
    status: str = "pending"          # ok | quota_exhausted | provider_error | no_results
    candidates: int = 0
    error: str = ""


@dataclass
class DiscoveryRunResult:
    status: DiscoveryStatus
    candidates: list[OpportunityCandidate] = field(default_factory=list)
    query_runs: list[QueryRun] = field(default_factory=list)
    degraded_reason: str = ""
    tokens_spent: int = 0

    def summary(self) -> dict:
        return {
            "status": self.status.value,
            "n_candidates": len(self.candidates),
            "n_queries": len(self.query_runs),
            "degraded_reason": self.degraded_reason,
            "tokens_spent": self.tokens_spent,
        }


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

    # --- Phase 2B: multi-query discovery run --------------------------------

    def discover_run(self, queries: list[dict], *, max_results_per_query: int = 8
                     ) -> DiscoveryRunResult:
        """Execute targeted queries through the (single) live provider, stop
        cleanly on budget exhaustion or provider failure, deduplicate across
        queries, and always report an explicit status. Never invents candidates
        during degraded mode."""
        result = DiscoveryRunResult(status=DiscoveryStatus.SUCCESS)
        all_candidates: list[OpportunityCandidate] = []

        if self.primary is None or not self.primary.available():
            # degraded: user links only, honestly labeled
            links = self.user_links.discover("", max_results=max_results_per_query)
            result.candidates = links.candidates
            result.status = DiscoveryStatus.DEGRADED
            result.degraded_reason = "live search not configured or unavailable"
            return result

        any_ok = False
        for item in queries:
            run = QueryRun(theme=item["theme"], query=item["query"])
            result.query_runs.append(run)
            try:
                partial = self.primary.discover(item["query"],
                                                max_results=max_results_per_query)
            except SearchQuotaExhaustedError as e:
                run.status = "quota_exhausted"
                run.error = str(e)[:200]
                # stop cleanly; report what we already have
                if any_ok:
                    result.status = DiscoveryStatus.PARTIAL
                else:
                    result.status = DiscoveryStatus.BUDGET_EXHAUSTED
                    links = self.user_links.discover("", max_results=max_results_per_query)
                    all_candidates.extend(links.candidates)
                    result.degraded_reason = f"budget exhausted before any query: {e}"
                break
            except Exception as e:  # provider failed unexpectedly on this query
                run.status = "provider_error"
                run.error = f"{type(e).__name__}"
                continue
            any_ok = True
            run.status = "ok" if partial.candidates else "no_results"
            run.candidates = len(partial.candidates)
            result.tokens_spent += partial.tokens_spent
            for c in partial.candidates:
                c.found_in_queries = [item["theme"]]
            all_candidates.extend(partial.candidates)

        # merge in user links (labeled user_provided, never presented as fresh)
        links = self.user_links.discover("", max_results=max_results_per_query)
        all_candidates.extend(links.candidates)

        result.candidates = deduplicate(all_candidates)
        if result.status == DiscoveryStatus.SUCCESS:
            live = [c for c in result.candidates if c.source == "live_search"]
            if not any_ok:
                result.status = DiscoveryStatus.PROVIDER_UNAVAILABLE
                result.degraded_reason = "live provider failed on every query"
            elif not live and not result.candidates:
                result.status = DiscoveryStatus.NO_CANDIDATES
        return result
