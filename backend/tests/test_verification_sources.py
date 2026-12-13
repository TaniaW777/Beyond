"""Phase 2C tests A–C: classification, URL handling, fetching."""
import io

import pytest

from backend.app.verification.classification import (SourceClassification,
                                                     classify_source,
                                                     is_official,
                                                     resolve_official_source)
from backend.app.verification.fetcher import (FetchResult, SafeHttpFetcher,
                                              html_to_text)


# --- A. source classification ------------------------------------------------

@pytest.mark.parametrize("url,expected", [
    ("https://www.sun.ac.za/english/departments", SourceClassification.OFFICIAL_UNIVERSITY),
    ("https://aims.ac.za/programmes", SourceClassification.OFFICIAL_PROGRAM),
    ("https://www.harvard.edu/cs", SourceClassification.OFFICIAL_UNIVERSITY),
    ("https://vliruos.be/en/scholarships/icp-connect", SourceClassification.OFFICIAL_PROGRAM
     if False else SourceClassification.UNKNOWN),  # plain .org: rules inconclusive -> conservative
    ("https://www.education.gov.za/bursaries", SourceClassification.OFFICIAL_GOVERNMENT),
    ("https://www.mastercardfoundation.org/programs", SourceClassification.OFFICIAL_FOUNDATION),
    ("https://www.rotrystfoundation.org/", SourceClassification.OFFICIAL_FOUNDATION),
    ("https://apply.aims.ac.za/", SourceClassification.OFFICIAL_APPLICATION_PORTAL),
    ("https://www.mastersportal.com/studies/1", SourceClassification.AGGREGATOR),
    ("https://scholarshipdb.net/post/1", SourceClassification.AGGREGATOR),
    ("https://news.mak.ac.ug/2026/04/x", SourceClassification.SECONDARY_REPUTABLE),
    ("https://blog.example.org/post", SourceClassification.SECONDARY_REPUTABLE),
    ("https://randomsite.net/x", SourceClassification.UNKNOWN),
    ("", SourceClassification.UNKNOWN),
])
def test_classification_rules(url, expected):
    assert classify_source(url) == expected


def test_title_never_used_for_classification():
    # same URL shape, no title involved — classification depends only on URL evidence
    assert classify_source("https://official-looking-name.net/") == SourceClassification.UNKNOWN


def test_is_official():
    assert is_official(SourceClassification.OFFICIAL_PROGRAM)
    assert not is_official(SourceClassification.AGGREGATOR)
    assert not is_official(SourceClassification.SECONDARY_REPUTABLE)


def test_resolution_no_url_never_fabricates():
    r = resolve_official_source(None, organization="AIMS")
    assert r.url is None
    assert "fabricated" in r.note or "cannot" in r.note


def test_resolution_aggregator_explains_why_official_not_established():
    r = resolve_official_source("https://www.mastersportal.com/x")
    assert not r.official
    assert "aggregator" in r.note


def test_resolution_official_source():
    r = resolve_official_source("https://www.sun.ac.za/english/departments")
    assert r.official and r.url


# --- B/C. URL handling + fetching --------------------------------------------

class FakeResponse:
    def __init__(self, status=200, url="https://final.example.org/x",
                 body=b"<html><body>hello world</body></html>",
                 content_type="text/html; charset=utf-8"):
        self.status = status
        self.url = url
        self._body = body
        self.headers = {"Content-Type": content_type}

    def read(self, n=-1):
        return self._body[:n] if n > 0 else self._body

    def geturl(self):
        return self.url

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def _patch_transport(monkeypatch, response_or_error):
    """Phase 2B S1: SafeHttpFetcher no longer uses urllib; replace its default
    transport (safe_get) with a fake that follows safe_get's contract: an
    HTTPError becomes a non-ok SafeResponse with no body; a raised exception
    propagates (the fetcher reports it); bodies are capped at max_bytes."""
    import urllib.error
    from backend.app.net.safe_http import SafeResponse
    from backend.app.verification import fetcher as fetcher_module

    def fake_transport(url, *, max_bytes, timeout_s):
        if isinstance(response_or_error, urllib.error.HTTPError):
            return SafeResponse(status=response_or_error.code, final_url=url,
                                error=f"HTTP {response_or_error.code}",
                                error_kind="permanent")
        if isinstance(response_or_error, Exception):
            raise response_or_error
        r = response_or_error
        body = r.read()
        return SafeResponse(status=r.status, final_url=r.geturl(),
                            content_type=r.headers["Content-Type"].split(";")[0].strip(),
                            body=body[:max_bytes], truncated=len(body) > max_bytes)
    monkeypatch.setattr(fetcher_module, "_default_transport", fake_transport)


def test_fetch_success_records_final_url_and_text(monkeypatch):
    _patch_transport(monkeypatch, FakeResponse())
    r = SafeHttpFetcher().fetch("https://start.example.org/a")
    assert r.ok and r.status == 200
    assert r.final_url == "https://final.example.org/x"      # redirect recorded
    assert r.content_type == "text/html"
    assert "hello world" in r.text


def test_fetch_404_is_structured_error(monkeypatch):
    import urllib.error
    _patch_transport(monkeypatch, urllib.error.HTTPError(
        "url", 404, "Not Found", {}, io.BytesIO(b"")))
    r = SafeHttpFetcher().fetch("https://x.example.org/missing")
    assert r.status == 404 and not r.ok and r.error == "HTTP 404"


def test_fetch_timeout_is_safe(monkeypatch):
    _patch_transport(monkeypatch, TimeoutError("timed out"))
    r = SafeHttpFetcher().fetch("https://slow.example.org/")
    assert not r.ok and "TimeoutError" in r.error


def test_fetch_rejects_unsupported_scheme():
    r = SafeHttpFetcher().fetch("ftp://example.org/file")
    assert not r.ok and "unsupported scheme" in r.error


def test_fetch_malformed_url_is_safe():
    r = SafeHttpFetcher().fetch("not a url at all")
    assert not r.ok and r.error


def test_fetch_non_html_records_content_type_without_text(monkeypatch):
    _patch_transport(monkeypatch, FakeResponse(body=b"%PDF-1.7", content_type="application/pdf"))
    r = SafeHttpFetcher().fetch("https://x.example.org/doc.pdf")
    assert r.ok and r.content_type == "application/pdf" and r.text == ""


def test_fetch_oversized_response_is_truncated(monkeypatch):
    _patch_transport(monkeypatch, FakeResponse(body=b"<html>" + b"x" * 2_000_000 + b"</html>"))
    f = SafeHttpFetcher(max_bytes=100_000)
    r = f.fetch("https://big.example.org/")
    assert r.ok and r.truncated and len(r.text) <= 40_001


def test_html_to_text_strips_scripts_and_tags():
    html = "<html><script>var x=1;</script><style>.a{}</style><p>Applications close 15 January 2027.</p></html>"
    text = html_to_text(html)
    assert "Applications close 15 January 2027." in text
    assert "var x" not in text and "<p>" not in text
