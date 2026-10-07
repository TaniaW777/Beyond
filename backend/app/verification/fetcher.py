"""Phase 2C — safe source fetching behind an abstraction.

One page per candidate, no crawling, no recursion. Only http/https; bounded
size; bounded time; redirects followed with the final URL recorded.
"""
from __future__ import annotations

import re
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timezone

_ALLOWED_SCHEMES = ("http", "https")
_MAX_BYTES = 750_000          # response-size cap
_MAX_TEXT_CHARS = 40_000      # text passed downstream (evidence stays smaller still)
_TIMEOUT_S = 30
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

    @property
    def ok(self) -> bool:
        return self.status is not None and 200 <= self.status < 300


_TAG_RE = re.compile(r"<(script|style)[^>]*>.*?</\1>|<[^>]+>", re.S | re.I)


def html_to_text(html: str) -> str:
    return re.sub(r"\s+", " ", _TAG_RE.sub(" ", html)).strip()


class SourceFetcher(ABC):
    @abstractmethod
    def fetch(self, url: str) -> FetchResult:
        ...


class SafeHttpFetcher(SourceFetcher):
    def __init__(self, timeout_s: int = _TIMEOUT_S, max_bytes: int = _MAX_BYTES):
        self.timeout_s = timeout_s
        self.max_bytes = max_bytes

    def fetch(self, url: str) -> FetchResult:
        import urllib.error
        import urllib.request

        result = FetchResult(requested_url=url)
        scheme = urlsplit_scheme(url)
        if scheme not in _ALLOWED_SCHEMES:
            result.error = f"unsupported scheme: {scheme!r}"
            return result
        req = urllib.request.Request(url, headers={"User-Agent": _UA})
        try:
            with urllib.request.urlopen(req, timeout=self.timeout_s) as r:
                raw = r.read(self.max_bytes + 1)
                result.truncated = len(raw) > self.max_bytes
                result.status = r.status
                result.final_url = r.geturl()
                result.content_type = (r.headers.get("Content-Type") or "").split(";")[0].strip()
                if "html" in (result.content_type or "") or not result.content_type:
                    text = html_to_text(raw[: self.max_bytes].decode("utf-8", "ignore"))
                    result.text = text[:_MAX_TEXT_CHARS]
                    result.truncated = result.truncated or len(text) > _MAX_TEXT_CHARS
                else:
                    # non-HTML (pdf etc.) — we record metadata but extract no text here
                    result.text = ""
        except urllib.error.HTTPError as e:
            result.status = e.code
            result.final_url = url
            result.error = f"HTTP {e.code}"
        except Exception as e:                     # timeouts, DNS, TLS, ...
            result.error = f"{type(e).__name__}: {str(e)[:120]}"
        return result


def urlsplit_scheme(url: str) -> str:
    from urllib.parse import urlsplit
    return urlsplit(url).scheme.lower()
