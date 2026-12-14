"""Web-discovery provider abstraction.

Discovery providers return CANDIDATES, never verified facts. The only wired
live provider is Groq browser search. When live discovery is genuinely
unavailable, DiscoveryService can use the wired Opportunities for Youth curated
fallback (DQ8), explicitly labelled `fallback_used` / `curated_source`; a
registry booster is deliberately NOT implemented. Fallback leads are never
presented as freshly discovered or verified — enforced by the `source` field
on every candidate.

DQ3: Accurate provider error classification, fault-tolerant multi-query
execution, bounded 429 retry, and per-query instrumentation.
"""
from __future__ import annotations

import logging
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Optional

from ..limits import SearchSlotBusyError
from ..schemas import DiscoveryStatus, OpportunityCandidate
from .dedupe import deduplicate

logger = logging.getLogger(__name__)


def _retry_fields(provider) -> tuple[int, Optional[int]]:
    """DQ3: normalized per-query retry count and requested wait (no secrets)."""
    count = int(getattr(provider, "last_retry_count", 0) or 0)
    wait = getattr(provider, "last_retry_after_s", None)
    return count, (max(1, int(wait)) if wait else None)


# DQ3: a query prevented by an earlier rate limit is neither a failure of that
# query nor "never attempted": it was planned, skipped, and must be recorded.
SKIPPED_RATE_LIMITED = "skipped_rate_limited"


# --- Error classification hierarchy (DQ3) ------------------------------------

class DiscoveryError(Exception):
    """Base discovery error with optional HTTP status and error category."""
    def __init__(self, message: str = "", *, http_status: Optional[int] = None,
                 error_category: Optional[str] = None):
        super().__init__(message)
        self.http_status = http_status
        self.error_category = error_category or "provider_error"


class SearchQuotaExhaustedError(DiscoveryError):
    """Live search budget for the day is spent. Triggers the degraded state."""
    def __init__(self, message: str = "", *, http_status: Optional[int] = 429,
                 error_category: str = "quota_exhausted"):
        super().__init__(message, http_status=http_status, error_category=error_category)


class SharedSearchBudgetExhaustedError(SearchQuotaExhaustedError):
    """S2: Beyond's own shared search budget (limits.SearchBudget) stopped the
    search, as opposed to the provider's quota (e.g. a Groq 429). Handled
    exactly like its base class; only the API reports the difference."""
    def __init__(self, message: str = ""):
        super().__init__(message, http_status=None, error_category="shared_budget_exhausted")


class ProviderUnavailableDiscoveryError(DiscoveryError):
    """Live search provider failed unexpectedly (not a quota issue)."""


class ProviderBadRequestError(ProviderUnavailableDiscoveryError):
    """HTTP 400: invalid request or provider request error."""
    def __init__(
        self,
        message: str = "",
        *,
        error_type: Optional[str] = None,
        error_code: Optional[str] = None,
        failure_kind: Optional[str] = None,
    ):
        super().__init__(message, http_status=400, error_category="bad_request")
        self.error_type = error_type
        self.error_code = error_code
        self.failure_kind = failure_kind


class ProviderAuthError(ProviderUnavailableDiscoveryError):
    """HTTP 401/403: authentication or permission error."""
    def __init__(self, message: str = "", http_status: int = 401):
        super().__init__(message, http_status=http_status, error_category="auth_error")


class ProviderNotFoundError(ProviderUnavailableDiscoveryError):
    """HTTP 404: endpoint or model not found."""
    def __init__(self, message: str = ""):
        super().__init__(message, http_status=404, error_category="not_found")


class ProviderRateLimitError(SearchQuotaExhaustedError):
    """HTTP 429: provider rate limit or quota exhaustion."""
    def __init__(self, message: str = "", requested_wait: Optional[float] = None):
        super().__init__(message, http_status=429, error_category="rate_limited")
        self.requested_wait = requested_wait


class ProviderServerError(ProviderUnavailableDiscoveryError):
    """HTTP 5xx: provider-side server error."""
    def __init__(self, message: str = "", http_status: int = 500):
        super().__init__(message, http_status=http_status, error_category="server_error")


class ProviderConnectionError(ProviderUnavailableDiscoveryError):
    """Network connection failure."""
    def __init__(self, message: str = ""):
        super().__init__(message, http_status=None, error_category="connection_error")


class ProviderTimeoutError(ProviderUnavailableDiscoveryError):
    """Request timed out."""
    def __init__(self, message: str = ""):
        super().__init__(message, http_status=None, error_category="timeout")


class ProviderResponseError(ProviderUnavailableDiscoveryError):
    """Unexpected or invalid provider response format."""
    def __init__(self, message: str = ""):
        super().__init__(message, http_status=None, error_category="parse_error")


# --- Per-query instrumentation (DQ3) -----------------------------------------

@dataclass
class QueryRun:
    theme: str
    query: str
    status: str = "pending"          # ok | quota_exhausted | rate_limited | provider_error | no_results | slot_busy | skipped_rate_limited
    candidates: int = 0
    error: str = ""
    # DQ3 Instrumentation
    query_index: int = 0
    objective_id: Optional[str] = None
    outcome: str = "pending"         # success | no_results | error | rate_limited | quota_exhausted | slot_busy | skipped_rate_limited
    http_status: Optional[int] = None
    error_category: Optional[str] = None
    duration_ms: int = 0
    tokens_spent: int = 0
    retry_count: int = 0
    retry_after_s: Optional[int] = None
    attempts: int = 1              # provider attempts for this query; 0 when skipped

    def to_dict(self) -> dict:
        return {
            "theme": self.theme,
            "query": self.query,
            "status": self.status,
            "candidates": self.candidates,
            "error": self.error,
            "query_index": self.query_index,
            "objective_id": self.objective_id,
            "outcome": self.outcome,
            "http_status": self.http_status,
            "error_category": self.error_category,
            "duration_ms": self.duration_ms,
            "tokens_spent": self.tokens_spent,
            "retry_count": self.retry_count,
            "retry_after_s": self.retry_after_s,
            "attempts": self.attempts,
        }


@dataclass
class DiscoveryRunResult:
    status: DiscoveryStatus
    candidates: list[OpportunityCandidate] = field(default_factory=list)
    query_runs: list[QueryRun] = field(default_factory=list)
    degraded_reason: str = ""
    tokens_spent: int = 0
    fallback_used: bool = False          # curated fallback answered, NOT live search
    fallback_provider: str = ""
    # S2: True iff a planned search wasn't attempted because the shared search
    # slot couldn't be acquired in time (spec 11.2.2.1)
    slot_busy: bool = False
    # S2: True iff Beyond's shared search budget (not the provider's quota)
    # prevented a planned search in this run
    shared_budget_stopped: bool = False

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
            except SearchSlotBusyError:
                reason = "search slot busy"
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
        busy = result.status == DiscoveryStatus.SEARCH_BUSY
        if self.fallback is None or not self.fallback.available():
            if busy:
                result.degraded_reason += "; curated fallback unavailable"
            return
        try:
            fb = self.fallback.discover(fallback_query or "scholarship")
        except Exception as e:
            if not busy:      # S2: search_busy keeps its status
                result.status = DiscoveryStatus.PRIMARY_FAILED_FALLBACK_FAILED
            result.degraded_reason = (
                f"{result.degraded_reason}; fallback failed: {type(e).__name__}")
            return
        if busy:
            # S2: keep search_busy; curated leads keep their curated_source label
            if not fb.candidates:
                result.degraded_reason += "; curated fallback returned no leads"
                return
            result.candidates = list(fb.candidates) + result.candidates
            result.fallback_used = True
            result.fallback_provider = self.fallback.name
            return
        result.candidates = list(fb.candidates) + result.candidates
        result.status = DiscoveryStatus.FALLBACK_SUCCESS
        result.fallback_used = True
        result.fallback_provider = self.fallback.name

    # --- Phase 2B & DQ3: resilient multi-query discovery run -----------------

    def discover_run(self, queries: list[dict], *, max_results_per_query: int = 8,
                     fallback_query: str | None = None,
                     generation: int | None = None) -> DiscoveryRunResult:
        """Execute targeted queries through the (single) live provider.

        DQ3 resilience:
        - Accurately classifies provider errors.
        - Continues with remaining queries if one query fails.
        - Records rich per-query instrumentation without leaking sensitive data.
        - Preserves S2 slots, shared budget guard, and clean status reporting.
        """
        result = DiscoveryRunResult(status=DiscoveryStatus.SUCCESS)
        all_candidates: list[OpportunityCandidate] = []

        if self.primary is None or not self.primary.available():
            # degraded: user links only, honestly labeled
            links = self.user_links.discover("", max_results=max_results_per_query)
            result.candidates = links.candidates
            result.status = DiscoveryStatus.DEGRADED
            result.degraded_reason = "live search not configured or unavailable"
            return result

        # Reset per-run retry time budget if provider tracks it
        if hasattr(self.primary, "total_retry_time_s"):
            self.primary.total_retry_time_s = 0.0

        any_ok = False
        had_quota_or_rate_limit = False

        for idx, item in enumerate(queries):
            t0 = time.perf_counter()
            query_str = item["query"]
            theme_str = item["theme"]
            obj_id = item.get("objective_id")
            if not obj_id and ":" in theme_str:
                parts = theme_str.split(":")
                if len(parts) >= 2 and parts[0].startswith("o"):
                    obj_id = parts[0]

            run = QueryRun(
                theme=theme_str,
                query=query_str,
                query_index=idx,
                objective_id=obj_id,
            )
            result.query_runs.append(run)

            try:
                hint: dict = {}
                if getattr(self.primary, "accepts_objective_hint", False):
                    hint["objective_hint"] = {"id": obj_id, "theme": theme_str}
                partial = self.primary.discover(
                    query_str, max_results=max_results_per_query, **hint
                )
            except SharedSearchBudgetExhaustedError as e:
                # Beyond's own internal search budget guard: stops the run
                duration_ms = int((time.perf_counter() - t0) * 1000)
                run.status = "quota_exhausted"
                run.error_category = "shared_budget_exhausted"
                run.error = run.error_category
                run.outcome = "quota_exhausted"
                run.duration_ms = duration_ms
                result.shared_budget_stopped = True
                if any_ok:
                    result.status = DiscoveryStatus.PARTIAL
                else:
                    result.status = DiscoveryStatus.BUDGET_EXHAUSTED
                    links = self.user_links.discover("", max_results=max_results_per_query)
                    all_candidates.extend(links.candidates)
                    result.degraded_reason = "budget exhausted before any query"
                break
            except SearchSlotBusyError:
                # S2: Search slot unavailable; stops the run
                duration_ms = int((time.perf_counter() - t0) * 1000)
                run.status = "slot_busy"
                run.error = "search slot busy"
                run.error_category = "slot_busy"
                run.outcome = "slot_busy"
                run.duration_ms = duration_ms
                result.slot_busy = True
                if any_ok:
                    result.status = DiscoveryStatus.PARTIAL
                else:
                    result.status = DiscoveryStatus.SEARCH_BUSY
                    errors = sum(1 for r in result.query_runs if r.status in ("provider_error", "rate_limited"))
                    result.degraded_reason = (
                        "live search busy: the shared search slot wasn't available in time"
                        + (f" (after {errors} provider error(s))" if errors else ""))
                break
            except (ProviderRateLimitError, SearchQuotaExhaustedError) as e:
                duration_ms = int((time.perf_counter() - t0) * 1000)
                had_quota_or_rate_limit = True
                run.status = "quota_exhausted"
                run.http_status = getattr(e, "http_status", 429)
                run.error_category = getattr(e, "error_category", "rate_limited")
                run.error = run.error_category
                run.outcome = "rate_limited"
                run.duration_ms = duration_ms
                run.retry_count, run.retry_after_s = _retry_fields(self.primary)
                run.attempts = run.retry_count + 1
                # DQ3: planned queries after the rate-limited one were not
                # attempted. Record them explicitly so they are distinguishable
                # from failures and from genuinely unattempted queries.
                for skipped_idx, skipped_item in enumerate(queries[idx + 1:], start=idx + 1):
                    result.query_runs.append(QueryRun(
                        theme=skipped_item["theme"],
                        query=skipped_item["query"],
                        query_index=skipped_idx,
                        objective_id=skipped_item.get("objective_id"),
                        status=SKIPPED_RATE_LIMITED,
                        outcome=SKIPPED_RATE_LIMITED,
                        error_category="rate_limited",
                        attempts=0,
                    ))
                if any_ok:
                    result.status = DiscoveryStatus.PARTIAL
                else:
                    result.status = DiscoveryStatus.BUDGET_EXHAUSTED
                    links = self.user_links.discover("", max_results=max_results_per_query)
                    all_candidates.extend(links.candidates)
                    result.degraded_reason = "budget exhausted before any query"
                break
            except ProviderAuthError as e:
                # DQ3: 401/403 means every remaining query would fail too.
                # Stop the provider loop and let the curated fallback run.
                duration_ms = int((time.perf_counter() - t0) * 1000)
                run.status = "provider_error"
                run.http_status = getattr(e, "http_status", 401)
                run.error_category = getattr(e, "error_category", "auth_error")
                run.error = run.error_category
                run.outcome = "error"
                run.duration_ms = duration_ms
                run.retry_count, run.retry_after_s = _retry_fields(self.primary)
                run.attempts = run.retry_count + 1
                result.status = DiscoveryStatus.PROVIDER_UNAVAILABLE
                result.degraded_reason = "provider authentication failed"
                break
            except DiscoveryError as e:
                # Specific classified provider error: record and continue to next query
                duration_ms = int((time.perf_counter() - t0) * 1000)
                run.status = "provider_error"
                run.http_status = getattr(e, "http_status", None)
                run.error_category = getattr(e, "error_category", "provider_error")
                run.error = run.error_category
                run.outcome = "error"
                run.duration_ms = duration_ms
                run.retry_count, run.retry_after_s = _retry_fields(self.primary)
                run.attempts = run.retry_count + 1
                continue
            except Exception as e:
                # Unexpected error: record and continue to next query
                duration_ms = int((time.perf_counter() - t0) * 1000)
                run.status = "provider_error"
                run.error = f"{type(e).__name__}"
                run.error_category = "unexpected_error"
                run.outcome = "error"
                run.duration_ms = duration_ms
                continue

            # Query succeeded!
            duration_ms = int((time.perf_counter() - t0) * 1000)
            any_ok = True
            run.status = "ok" if partial.candidates else "no_results"
            run.outcome = "success" if partial.candidates else "no_results"
            run.candidates = len(partial.candidates)
            run.tokens_spent = getattr(partial, "tokens_spent", 0)
            run.http_status = 200
            run.duration_ms = duration_ms
            run.retry_count, run.retry_after_s = _retry_fields(self.primary)
            run.attempts = run.retry_count + 1
            result.tokens_spent += run.tokens_spent
            for c in partial.candidates:
                c.found_in_queries = [item["theme"]]
                if obj_id and not c.objective_ids:
                    c.objective_ids = [obj_id]
            all_candidates.extend(partial.candidates)

        # Merge in user links (labeled user_provided, never presented as fresh)
        links = self.user_links.discover("", max_results=max_results_per_query)
        all_candidates.extend(links.candidates)

        result.candidates = deduplicate(all_candidates)

        # Status resolution
        if result.status == DiscoveryStatus.SUCCESS:
            live = [c for c in result.candidates if c.source == "live_search"]
            if not any_ok:
                if had_quota_or_rate_limit:
                    result.status = DiscoveryStatus.BUDGET_EXHAUSTED
                    result.degraded_reason = "rate limit or quota exhausted on every query"
                else:
                    result.status = DiscoveryStatus.PROVIDER_UNAVAILABLE
                    result.degraded_reason = "live provider failed on every query"
            elif any(r.status in ("provider_error", "quota_exhausted", "rate_limited") for r in result.query_runs):
                result.status = DiscoveryStatus.PARTIAL
            elif not live and not result.candidates:
                result.status = DiscoveryStatus.NO_CANDIDATES

        # DQ3: one safe INFO line per planned query. Deliberately omits query
        # text, session IDs, credentials and raw provider response bodies.
        provider_name = getattr(self.primary, "name", "") if self.primary else ""
        for run in result.query_runs:
            logger.info(
                "dq3_query generation=%s query_index=%s provider=%s theme=%s status=%s "
                "outcome=%s category=%s http_status=%s candidates=%s tokens=%s "
                "retry=%s duration_ms=%s",
                generation, run.query_index, provider_name, run.theme, run.status,
                run.outcome, run.error_category, run.http_status, run.candidates,
                run.tokens_spent, run.retry_count, run.duration_ms,
            )

        # Fallback triggered ONLY on genuine primary unavailability or exhaustion
        if result.status in (DiscoveryStatus.PROVIDER_UNAVAILABLE,
                             DiscoveryStatus.BUDGET_EXHAUSTED,
                             DiscoveryStatus.DEGRADED,
                             DiscoveryStatus.SEARCH_BUSY):
            self._try_fallback(result, fallback_query)

        return result
