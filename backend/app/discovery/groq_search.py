"""Groq built-in browser search as the live discovery provider.

Phase 0.5 measured: each call costs 11K–125K tokens against a rolling 200K/day
per-model budget; 'keep browsing brief' + low reasoning effort keeps it at the
low end. This provider tracks estimated spend and refuses (SearchQuotaExhaustedError)
once the configured budget is consumed — never silently over-spending into 429s.

DQ3: Accurate provider error classification, bounded 429 retry (max 1 retry, wait <= 10s,
cumulative run retry <= 20s), and per-query instrumentation.
DQ4: Robust candidate extraction using extraction.extract_candidates.
"""
from __future__ import annotations

import gzip
import json
import logging
import math
import re
import socket
import time
import urllib.error
import urllib.request
from typing import Any, Optional

from .. import limits
from ..schemas import OpportunityCandidate
from .base import (
    DiscoveryProvider,
    DiscoveryResult,
    ProviderAuthError,
    ProviderBadRequestError,
    ProviderConnectionError,
    ProviderNotFoundError,
    ProviderRateLimitError,
    ProviderResponseError,
    ProviderServerError,
    ProviderTimeoutError,
    ProviderUnavailableDiscoveryError,
    SearchQuotaExhaustedError,
    SharedSearchBudgetExhaustedError,
)
from .extraction import extract_candidates, extract_candidates_from_groq_response

logger = logging.getLogger(__name__)
_SAFE_TOKEN_RE = re.compile(r"[^a-zA-Z0-9_.\-]")
_DURATION_UNITS = {
    "ms": 0.001,
    "s": 1.0,
    "m": 60.0,
    "h": 3600.0,
    "d": 86400.0,
}
_DURATION_WHOLE_RE = re.compile(r"^(?:\d+(?:\.\d+)?\s*(?:ms|h|m|s|d)\s*)+$", re.IGNORECASE)
_DURATION_PART_RE = re.compile(r"(\d+(?:\.\d+)?)\s*(ms|h|m|s|d)", re.IGNORECASE)
_BODY_RETRY_RE = re.compile(
    r"try again in\s+(\d+(?:\.\d+)?(?:\s*(?:ms|h|m|s|d))(?:\s*\d+(?:\.\d+)?\s*(?:ms|h|m|s|d))*)",
    re.IGNORECASE,
)


def parse_retry_duration_seconds(value: Any) -> Optional[float]:
    """Parse plain numbers or compound duration strings (e.g. '1m12s', '250ms') into seconds."""
    if value is None:
        return None
    s = str(value).strip()
    if not s:
        return None
    if re.fullmatch(r"\d+(?:\.\d+)?", s):
        num = float(s)
        return num if math.isfinite(num) and num >= 0 else None
    if not _DURATION_WHOLE_RE.fullmatch(s):
        return None
    total = 0.0
    for amount_str, unit in _DURATION_PART_RE.findall(s):
        total += float(amount_str) * _DURATION_UNITS[unit.lower()]
    return round(total, 6) if math.isfinite(total) and total >= 0 else None


def _sanitize_error_tag(value: Any, max_len: int = 64) -> Optional[str]:
    """Return a concise safe ASCII identifier for HTTP error type/code logging."""
    if not isinstance(value, str):
        return None
    cleaned = _SAFE_TOKEN_RE.sub("", value.strip())[:max_len]
    return cleaned or None


def _read_http_error_text(err: urllib.error.HTTPError, max_bytes: int = 8192) -> str:
    """Safely read up to max_bytes from an HTTPError body (handling gzip) without raising."""
    try:
        raw = err.read(max_bytes)
        if not raw:
            return ""
        enc = ""
        if getattr(err, "headers", None):
            enc = str(err.headers.get("Content-Encoding") or "").lower()
        if "gzip" in enc or raw[:2] == b"\x1f\x8b":
            try:
                raw = gzip.decompress(raw)
            except Exception:
                pass
        return raw.decode("utf-8", errors="replace")
    except Exception:
        return ""

_API_URL = "https://api.groq.com/openai/v1/chat/completions"
_UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) BeyondApp/0.1"

_PROMPT = (
    "You are an opportunity-discovery assistant. Objective: {objective_label}. "
    "Using web search, find REAL opportunities matching: {q}. "
    "Return ONLY a fenced JSON array (```json ... ```) of objects with these "
    "fields and types: name (string), organization (string), url (string, the "
    "official or most authoritative source URL), opportunity_type (string), "
    "location (string), deadline_text (string), compensation_text (string), "
    "evidence (string, raw unverified context from the page), objective_ids "
    "(array of strings) and citations (array of citation markers you actually "
    "saw). Use an empty string or [] for unknown fields. Attribute each "
    "opportunity to the objective ids it serves; never invent ids, URLs, "
    "citations or facts. Do not present unverified funding, deadline or "
    "eligibility text as verified. Keep browsing brief."
)


class GroqSearchProvider(DiscoveryProvider):
    name = "groq_browser_search"
    accepts_objective_hint = True   # DQ4: prompt names the objective it serves

    def __init__(
        self,
        api_key: str,
        model: str = "openai/gpt-oss-120b",
        token_budget: int = 200_000,
        budget: "limits.SearchBudget | None" = None,
        max_retry_wait_s: float = 10.0,
        max_total_retry_time_s: float = 20.0,
    ):
        self._key = api_key
        self.model = model
        self.token_budget = token_budget
        self._budget = budget
        self.max_retry_wait_s = max_retry_wait_s
        self.max_total_retry_time_s = max_total_retry_time_s
        self.total_retry_time_s: float = 0.0
        self.last_retry_count: int = 0
        self.last_retry_after_s: Optional[float] = None
        self.last_bad_request_info: Optional[dict[str, Optional[str]]] = None
        self.last_rate_limit_info: Optional[dict[str, Any]] = None

    @property
    def budget(self) -> "limits.SearchBudget":
        return self._budget if self._budget is not None else limits.get_search_budget()

    @property
    def tokens_spent(self) -> int:
        """Rolling 24 h estimate of search tokens spent (process-wide)."""
        return self.budget.spent()

    @tokens_spent.setter
    def tokens_spent(self, value: int) -> None:
        self.budget.set_spent(value)

    def available(self) -> bool:
        return bool(self._key)

    def _extract_candidates(self, text: str) -> list[OpportunityCandidate]:
        """DQ4: High-reliability candidate extraction supporting JSON, markdown tables,
        links, and structured blocks with strict URL and title validation."""
        return extract_candidates(text, default_source="live_search", default_via=self.name)

    def _parse_retry_wait(self, err: urllib.error.HTTPError) -> Optional[float]:
        """Extract requested wait in seconds from Retry-After header, reset headers, or body.
        Returns None if no wait was specified or could not be parsed."""
        # 1. Retry-After and rate-limit reset headers (plain float or compound e.g. '1m12s')
        if err.headers:
            header_val = err.headers.get("Retry-After")
            parsed = parse_retry_duration_seconds(header_val)
            if parsed is not None:
                return parsed

            for h in ("x-ratelimit-reset-requests", "x-ratelimit-reset-tokens"):
                val = err.headers.get(h)
                parsed = parse_retry_duration_seconds(val)
                if parsed is not None:
                    return parsed

        # 2. Error body text (e.g. 'Please try again in 3.5s' or '1m12s')
        text = _read_http_error_text(err)
        if text:
            m = _BODY_RETRY_RE.search(text)
            if m:
                parsed = parse_retry_duration_seconds(m.group(1))
                if parsed is not None:
                    return parsed

        return None

    def _safe_rate_limit_meta(
        self,
        err: urllib.error.HTTPError,
        requested_wait: Optional[float],
        will_retry: bool,
    ) -> dict[str, Any]:
        """Collect safe numeric rate-limit metadata without logging credentials or raw bodies."""
        def _safe_int_hdr(name: str) -> Optional[int]:
            if not err.headers:
                return None
            val = err.headers.get(name)
            if isinstance(val, (int, float)):
                return int(val)
            if isinstance(val, str) and val.strip().isdigit():
                return int(val.strip())
            return None

        meta = {
            "requested_wait_s": requested_wait,
            "will_retry": will_retry,
            "remaining_requests": _safe_int_hdr("x-ratelimit-remaining-requests"),
            "remaining_tokens": _safe_int_hdr("x-ratelimit-remaining-tokens"),
            "limit_requests": _safe_int_hdr("x-ratelimit-limit-requests"),
            "limit_tokens": _safe_int_hdr("x-ratelimit-limit-tokens"),
        }
        self.last_rate_limit_info = meta
        logger.warning(
            "groq_search http_429 model=%s wait_s=%s will_retry=%s req_rem=%s tok_rem=%s",
            self.model,
            requested_wait,
            will_retry,
            meta["remaining_requests"],
            meta["remaining_tokens"],
        )
        return meta

    def _extract_safe_http_400_info(self, e: urllib.error.HTTPError) -> dict[str, Any]:
        """Safely inspect HTTP 400 payload for classification without logging raw bodies/queries."""
        err_type: Optional[str] = None
        err_code: Optional[str] = None
        has_json = False
        has_failed_gen = False
        msg_hint = ""
        ctype_raw = ""
        if getattr(e, "headers", None):
            ctype_raw = str(e.headers.get("Content-Type") or "").split(";")[0].strip()
        ctype = _sanitize_error_tag(ctype_raw.replace("/", "_")) or "unknown"

        text = _read_http_error_text(e)
        body_bytes = len(text.encode("utf-8")) if text else 0
        if text:
            try:
                payload = json.loads(text)
                if isinstance(payload, dict):
                    has_json = True
                    err_obj = payload.get("error") if isinstance(payload.get("error"), dict) else payload
                    err_type = _sanitize_error_tag(err_obj.get("type"))
                    err_code = _sanitize_error_tag(err_obj.get("code"))
                    has_failed_gen = (
                        "failed_generation" in err_obj or "failed_generation" in payload
                    )
                    raw_msg = err_obj.get("message") or payload.get("message") or payload.get("detail")
                    if isinstance(raw_msg, str):
                        msg_hint = raw_msg[:400].lower()
            except Exception:
                pass

        type_l = (err_type or "").lower()
        code_l = (err_code or "").lower()
        if (
            "tool" in code_l
            or "tool" in type_l
            or "function" in code_l
            or has_failed_gen
            or any(k in msg_hint for k in ("tool call", "tool_use", "browser_search", "failed to call a function"))
        ):
            kind = "tool_execution"
        elif (
            type_l == "invalid_request_error"
            or any(k in code_l for k in ("schema", "invalid", "validation", "json"))
            or any(k in msg_hint for k in ("schema", "response_format", "json_validate", "validation"))
        ):
            kind = "schema_validation"
        else:
            kind = "bad_request"

        info: dict[str, Any] = {
            "kind": kind,
            "error_type": err_type,
            "error_code": err_code,
            "content_type": ctype,
            "has_json": has_json,
            "has_failed_generation": has_failed_gen,
            "body_bytes": body_bytes,
        }
        self.last_bad_request_info = info
        logger.warning(
            "groq_search http_400 kind=%s type=%s code=%s ctype=%s json=%s failed_gen=%s bytes=%d model=%s",
            kind,
            err_type or "unknown",
            err_code or "unknown",
            ctype,
            has_json,
            has_failed_gen,
            body_bytes,
            self.model,
        )
        return info

    def _classify_http_error(self, e: urllib.error.HTTPError) -> None:
        """Classify HTTP status codes into specific typed discovery errors."""
        code = e.code
        reason = getattr(e, "reason", "")
        if code == 400:
            info = self._extract_safe_http_400_info(e)
            detail = (
                f"groq search HTTP 400 ({info['kind']}): "
                f"type={info['error_type'] or 'unknown'}, "
                f"code={info['error_code'] or 'unknown'}"
            )
            raise ProviderBadRequestError(
                detail,
                error_type=info["error_type"],
                error_code=info["error_code"],
                failure_kind=info["kind"],
            )
        if code in (401, 403):
            raise ProviderAuthError(f"groq search HTTP {code}: {reason}", http_status=code)
        if code == 404:
            raise ProviderNotFoundError(f"groq search HTTP 404: {reason}")
        if code == 429:
            raise ProviderRateLimitError(f"groq search 429 ({self.model})")
        if 500 <= code < 600:
            raise ProviderServerError(f"groq search HTTP {code}: {reason}", http_status=code)
        raise ProviderUnavailableDiscoveryError(f"groq search HTTP {code}: {reason}")

    def _classify_url_error(self, e: urllib.error.URLError) -> None:
        """Classify URLError into timeout or connection errors."""
        reason = getattr(e, "reason", None)
        if isinstance(reason, (socket.timeout, TimeoutError)) or "timed out" in str(reason).lower():
            raise ProviderTimeoutError(f"groq search timeout: {reason}")
        raise ProviderConnectionError(f"groq search connection error: {reason}")

    def _execute_request(self, req: urllib.request.Request, timeout: int = 240) -> dict:
        """Executes a single HTTP request within the shared search concurrency slot."""
        with limits.get_slots().hold("search"):
            budget = limits.get_groq_call_budget()
            if budget.reserve_slot("browser_search", self.model) is None:
                logger.warning(
                    "Groq outgoing call BLOCKED by call budget (%d/%s) channel=browser_search model=%s",
                    budget.spent(), budget.max_calls, self.model,
                )
                raise SharedSearchBudgetExhaustedError(
                    "Groq request limit reached"
                )
            with urllib.request.urlopen(req, timeout=timeout) as r:
                raw = r.read()
                try:
                    return json.loads(raw.decode("utf-8"))
                except Exception as ex:
                    raise ProviderResponseError(f"malformed JSON from provider: {ex}")

    def discover(self, query: str, *, max_results: int = 8,
                 objective_hint: Optional[dict] = None) -> DiscoveryResult:
        if self.tokens_spent >= self.token_budget:
            # Beyond's shared budget, not Groq's quota (a subclass of the
            # quota error, so discovery handles it exactly as before)
            raise SharedSearchBudgetExhaustedError(
                f"estimated {self.tokens_spent}/{self.token_budget} tokens already spent today")

        objective_label = "the user's stated objective"
        if objective_hint:
            label = objective_hint.get("id") or objective_hint.get("theme")
            if label:
                objective_label = str(label)
        body = json.dumps({
            "model": self.model,
            "messages": [{"role": "user", "content": _PROMPT.format(
                q=query, objective_label=objective_label)}],
            "tools": [{"type": "browser_search"}],
            "max_completion_tokens": 3000,
            "reasoning_effort": "low",
        }).encode()
        req = urllib.request.Request(
            _API_URL, data=body,
            headers={"Content-Type": "application/json",
                     "Authorization": f"Bearer {self._key}",
                     "User-Agent": _UA})

        self.last_retry_count = 0
        self.last_retry_after_s = None
        self.last_bad_request_info = None
        self.last_rate_limit_info = None
        data: Optional[dict] = None

        try:
            data = self._execute_request(req)
        except urllib.error.HTTPError as e:
            if e.code == 429:
                # Bounded 429 retry: at most once, requested wait <= 10s, total run retry <= 20s
                requested_wait = self._parse_retry_wait(e)
                self.last_retry_after_s = requested_wait
                will_retry = (
                    requested_wait is not None
                    and requested_wait <= self.max_retry_wait_s
                    and (self.total_retry_time_s + requested_wait) <= self.max_total_retry_time_s
                )
                self._safe_rate_limit_meta(e, requested_wait, will_retry)
                if will_retry:
                    time.sleep(requested_wait)
                    self.total_retry_time_s += requested_wait
                    self.last_retry_count = 1
                    try:
                        data = self._execute_request(req)
                    except urllib.error.HTTPError as e2:
                        self._classify_http_error(e2)
                    except urllib.error.URLError as e2:
                        self._classify_url_error(e2)
                else:
                    raise ProviderRateLimitError(
                        f"groq search 429 ({self.model})",
                        requested_wait=requested_wait,
                    )
            elif 500 <= e.code < 600:
                # DQ3: one retry after 2 s for retryable server errors, bounded
                # by the same per-run cumulative retry budget as HTTP 429.
                if (self.total_retry_time_s + 2.0) <= self.max_total_retry_time_s:
                    time.sleep(2.0)
                    self.total_retry_time_s += 2.0
                    self.last_retry_count = 1
                    self.last_retry_after_s = 2.0
                    try:
                        data = self._execute_request(req)
                    except urllib.error.HTTPError as e2:
                        self._classify_http_error(e2)
                    except urllib.error.URLError as e2:
                        self._classify_url_error(e2)
                else:
                    self._classify_http_error(e)
            else:
                self._classify_http_error(e)
        except urllib.error.URLError as e:
            self._classify_url_error(e)
        except (socket.timeout, TimeoutError):
            raise ProviderTimeoutError("groq search connection timed out")

        if data is None:
            raise ProviderResponseError("empty or unparseable response from provider")

        message = ((data.get("choices") or [{}])[0] or {}).get("message") or {}
        if not isinstance(message, dict):
            message = {}
        text = message.get("content", "") or ""
        executed_tools = message.get("executed_tools")
        candidates = (
            extract_candidates_from_groq_response(
                data,
                default_source="live_search",
                default_via=self.name,
                text_extractor=self._extract_candidates,
            )
            if executed_tools is not None
            else self._extract_candidates(text)
        )
        spent = (data.get("usage") or {}).get("total_tokens", 0)
        self.budget.record(spent)
        return DiscoveryResult(
            candidates=candidates[:max_results],
            live_search_used=True, degraded=False,
            provider=self.name, tokens_spent=spent)
