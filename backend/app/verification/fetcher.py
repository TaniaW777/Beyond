"""Phase 2C — safe source fetching behind an abstraction.

One page per candidate, no crawling, no recursion. Since Phase 2B S1 the
network work is done by ``app.net.safe_http.safe_get``: http/https only,
validated and pinned destinations, every redirect re-checked, one total
deadline, bounded size. A failed or blocked fetch never carries text.
"""
from __future__ import annotations

import re
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Callable, Optional

from ..net.safe_http import SafeResponse, safe_get

_MAX_BYTES = 750_000          # response-size cap
_MAX_TEXT_CHARS = 40_000      # text passed downstream (evidence stays smaller still)
_TIMEOUT_S = 30               # one total deadline for the whole fetch
_UA = "Mozilla/5.0 (research-verification) BeyondApp/0.1"


@dataclass
class FetchResult:
    requested_url: str
    final_url: str | None = None
    status: int | None = None
    content_type: str | None = None
    text: str = ""                   # extracted text (capped), "" when unavailable
    fetched_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    error: str | None = None
    truncated: bool = False
    blocked: bool = False            # destination refused by the fetch rules
    error_kind: str | None = None    # "transient" | "permanent" | None

    @property
    def ok(self) -> bool:
        return (self.status is not None and 200 <= self.status < 300
                and self.error is None and not self.blocked)


_TAG_RE = re.compile(r"<(script|style)[^>]*>.*?</\1>|<[^>]+>", re.S | re.I)


def html_to_text(html: str) -> str:
    return re.sub(r"\s+", " ", _TAG_RE.sub(" ", html)).strip()


class SourceFetcher(ABC):
    @abstractmethod
    def fetch(self, url: str) -> FetchResult:
        ...


Transport = Callable[..., SafeResponse]


def _default_transport(url: str, *, max_bytes: int, timeout_s: float) -> SafeResponse:
    return safe_get(url, max_bytes=max_bytes, timeout_s=timeout_s, user_agent=_UA)


class SafeHttpFetcher(SourceFetcher):
    """``transport`` exists for tests; production always uses ``safe_get`` with
    its default (production-only) address policy."""

    def __init__(self, timeout_s: int = _TIMEOUT_S, max_bytes: int = _MAX_BYTES,
                 transport: Optional[Transport] = None):
        self.timeout_s = timeout_s
        self.max_bytes = max_bytes
        self._transport = transport or _default_transport

    def fetch(self, url: str) -> FetchResult:
        result = FetchResult(requested_url=url)
        try:
            resp = self._transport(url, max_bytes=self.max_bytes, timeout_s=self.timeout_s)
        except Exception as e:                     # defensive: transport must not raise
            result.error = f"{type(e).__name__}: {str(e)[:120]}"
            result.error_kind = "transient"
            return result
        result.status = resp.status
        result.final_url = resp.final_url
        result.content_type = resp.content_type
        result.error = resp.error
        result.error_kind = resp.error_kind
        result.blocked = resp.blocked
        if not result.ok:
            return result                          # never any text on failure
        result.truncated = resp.truncated
        if "html" in (result.content_type or "") or not result.content_type:
            text = html_to_text(resp.body.decode("utf-8", "ignore"))
            result.text = text[:_MAX_TEXT_CHARS]
            result.truncated = result.truncated or len(text) > _MAX_TEXT_CHARS
        else:
            # non-HTML (pdf etc.) — we record metadata but extract no text here
            result.text = ""
        return result


def urlsplit_scheme(url: str) -> str:
    from urllib.parse import urlsplit
    return urlsplit(url).scheme.lower()
