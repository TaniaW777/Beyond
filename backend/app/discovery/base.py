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
    fallback_used: bool = False          # curated fallback answered, NOT live search
    fallback_provider: str = ""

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
    """Primary live provider + curated fallback + user links.

    Fallback trigger: ONLY when the primary provider is genuinely unavailable
    for discovery (not configured, provider error on every query, or quota
    exhausted). An empty-but-successful primary search does NOT trigger the
    fallback — that remains NO_CANDIDATES. Fallback candidates come from a
    curated source and are labeled as such; they are never presented as live
    search results and flow through Phase 2C verification unchanged."""

    def __init__(self, primary: DiscoveryProvider | None,
                 fallback: DiscoveryProvider | None = None):
        self.primary = primary
        self.fallback = fallback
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

    def _try_fallback(self, result: DiscoveryRunResult,
                      fallback_query: str | None) -> None:
        """Attempt curated-source fallback; update result in place. Never
        fabricates: OFY failure is reported honestly."""
        if self.fallback is None or not self.fallback.available():
            return
        try:
            fb = self.fallback.discover(fallback_query or "scholarship")
        except Exception as e:
            result.status = DiscoveryStatus.PRIMARY_FAILED_FALLBACK_FAILED
            result.degraded_reason = (
                f"{result.degraded_reason}; fallback failed: {type(e).__name__}")
            return
        result.candidates = list(fb.candidates) + result.candidates
        result.status = DiscoveryStatus.FALLBACK_SUCCESS
        result.fallback_used = True
        result.fallback_provider = self.fallback.name

    # --- Phase 2B: multi-query discovery run --------------------------------

    def discover_run(self, queries: list[dict], *, max_results_per_query: int = 8,
                     fallback_query: str | None = None) -> DiscoveryRunResult:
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

        # fallback ONLY on genuine primary unavailability — never on a
        # successful-but-empty search (NO_CANDIDATES stays NO_CANDIDATES)
        if result.status in (DiscoveryStatus.PROVIDER_UNAVAILABLE,
                             DiscoveryStatus.BUDGET_EXHAUSTED,
                             DiscoveryStatus.DEGRADED):
            self._try_fallback(result, fallback_query)
        return result
