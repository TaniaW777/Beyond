"""Opportunities for Youth fallback discovery provider (production).

Promoted from the validated isolated prototype (phase_fallback/opportunities_
for_youth, commit 95c51a4; live-evaluated 20/20 retrieval, 0 errors).

Role: FALLBACK ONLY — wired into DiscoveryService as the secondary provider,
invoked when the primary Groq browser search is genuinely unavailable
(provider/quota failure). Empty-but-successful primary searches do NOT
trigger this fallback.

Epistemic rules (unchanged from the prototype): everything from OFY is
UNVERIFIED; candidates carry source="curated_source" and discovered_via=
"opportunities_for_youth"; external links are official_url_hint ONLY —
Phase 2C verification remains the sole authority for deadline, funding,
eligibility and any claim status. No verification happens here.
"""
from __future__ import annotations

import json
import re
import time
import urllib.parse

from ..net.safe_http import safe_get
from ..schemas import OpportunityCandidate
from .base import DiscoveryProvider, DiscoveryResult, SearchQuotaExhaustedError

RSS_URL = "https://opportunitiesforyouth.org/feed/"
SEARCH_URL = "https://opportunitiesforyouth.org/?s={q}"
_UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) BeyondApp/0.1 (research)"
_TIMEOUT_S = 25
_MAX_BYTES = 750_000
_MAX_POSTS = 8          # bounded retrieval — never a crawl

_SKIP_LINK_MARKERS = (
    "facebook.", "twitter.", "x.com", "linkedin.", "whatsapp", "wa.me",
    "telegram", "t.me", "pinterest", "reddit", "bsky.app", "instagram",
    "lnkd.in", "bit.ly", "tinyurl",
    "youtube", "wp.com", "wordpress", "w.org", "gmpg.org", "googletagmanager",
    "elegantthemes", "sjv.io", "mailto:", "feed", "comment", "share",
    "opportunitiesforyouth.org", "/cdn-cgi/",
)

_TYPE_KEYWORDS = (
    ("internship", "internship"), ("fellowship", "fellowship"),
    ("scholarship", "scholarship"), ("grant", "grant"), ("competition", "competition"),
    ("training", "training"), ("conference", "conference"), ("jobs", "job"),
    ("job", "job"), ("prize", "competition"), ("accelerator", "program"),
)


def http_get(url: str, timeout_s: int = _TIMEOUT_S, retry_on_403: bool = True
             ) -> tuple[int, str]:
    """Live-observed behavior (2026-10-08): OFY burst-rate-limits with 403 and
    recovers after ~30s — one bounded retry with backoff, then honest failure.

    Phase 2B S1: fetched through safe_get (validated, pinned destination; every
    redirect re-checked; one total deadline). Text only for an ok response."""
    try:
        r = safe_get(url, max_bytes=_MAX_BYTES, timeout_s=timeout_s, user_agent=_UA)
    except Exception:
        return 0, ""
    if r.status == 403 and retry_on_403:
        time.sleep(30)
        return http_get(url, timeout_s, retry_on_403=False)
    if r.ok:
        return r.status, r.body.decode("utf-8", "ignore")
    return (r.status or 0), ""


def _strip_tags(fragment: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", fragment)).strip()


def _article_body(html: str) -> str:
    m = re.search(r"<article[^>]*>(.*?)</article>", html, re.S | re.I)
    if m:
        return m.group(1)
    m = re.search(r'class="[^"]*entry-content[^"]*"[^>]*>(.*?)(?:</article>|<footer)',
                  html, re.S | re.I)
    return m.group(1) if m else html


_SITE_SUFFIX = re.compile(r"\s*[-|]\s*Opportunities for Youth\s*$")
_TRACKING_QUERY = re.compile(r"([?&])(_gl|utm_[a-z]+|fbclid|gclid)=[^&]*")


def parse_feed_urls(feed_xml: str) -> list[str]:
    return list(dict.fromkeys(re.findall(
        r"<link>(https://opportunitiesforyouth\.org/2\d{3}/[^<]+)</link>", feed_xml)))


def parse_search_result_urls(html: str) -> list[str]:
    return list(dict.fromkeys(re.findall(
        r'href="(https://opportunitiesforyouth\.org/2\d{3}/[^"#]+)"', html)))


def _section_after(html: str, heading_re: str, max_chars: int = 400) -> str | None:
    m = re.search(rf"<h[234][^>]*>[^<]*(?:{heading_re})[^<]*</h[234]>"
                  rf"(.*?)(?=<h[234]|<footer|$)", html, re.S | re.I)
    if not m:
        return None
    return _strip_tags(m.group(1))[:max_chars] or None


def parse_post(html: str, url: str) -> dict:
    """Extract UNVERIFIED fields from one OFY post page (pure, testable)."""
    post: dict = {"source_url": url, "notes": []}
    if not html:
        post["notes"].append("empty body")
        return post
    body = _article_body(html)
    t = re.search(r'property="og:title"\s+content="([^"]+)"', html) or \
        re.search(r"<title>([^<]+)</title>", html)
    post["title"] = _SITE_SUFFIX.sub("", t.group(1).split("|")[0].strip()).strip()[:250] \
        if t else None
    d = re.search(r'"datePublished"\s*:\s*"([^"]+)"', html) or \
        re.search(r'datetime="([^"]+)"', html)
    if d:
        post["published"] = d.group(1)[:30]
    for key, rx in (("deadline_raw", "deadline"), ("eligibility_raw", "eligib"),
                    ("funding_raw", "funding|benefits?|financial")):
        val = _section_after(body, rx)
        if val:
            post[key] = val
    title = (post.get("title") or "").lower()
    post["opportunity_type"] = next(
        (label for kw, label in _TYPE_KEYWORDS if kw in title), None)
    if post.get("title"):
        m = re.search(r"\b(?:in|at)\s+([A-Z][A-Za-z ()]{2,40}?)(?=[,:–—]|$)", post["title"])
        if m:
            post["destination"] = m.group(1).strip()[:60]
    candidates, seen = [], set()
    for link in re.findall(r'href="(https?://[^"]+)"', html):
        if any(s in link.lower() for s in _SKIP_LINK_MARKERS):
            continue
        clean = _TRACKING_QUERY.sub(r"\1", link).rstrip("?&")
        if clean in seen:
            continue
        seen.add(clean)
        candidates.append(clean[:300])
        if len(candidates) >= 5:
            break
    post["external_link_candidates"] = candidates
    post["official_url_hint"] = candidates[0] if candidates else None  # HINT ONLY
    return post


class OfyFallbackProvider(DiscoveryProvider):
    """Fallback discovery via the site's search + RSS. Bounded to a few posts."""
    name = "opportunities_for_youth"

    def __init__(self, delay_s: float = 0.8, max_posts: int = _MAX_POSTS):
        self.delay_s = delay_s
        self.max_posts = max_posts

    def available(self) -> bool:
        return True

    def discover(self, query: str, *, max_results: int = 8) -> DiscoveryResult:
        urls: list[str] = []
        status, body = http_get(SEARCH_URL.format(q=urllib.parse.quote(query or "scholarship")))
        if status == 200 and body:
            urls.extend(parse_search_result_urls(body))
        status, body = http_get(RSS_URL)                 # recent items top-up
        if status == 200 and body:
            for u in parse_feed_urls(body):
                if u not in urls:
                    urls.append(u)
        if not urls:
            raise SearchQuotaExhaustedError(
                "opportunities_for_youth unreachable or returned no post urls")
        candidates: list[OpportunityCandidate] = []
        for u in urls[: self.max_posts]:
            status, body = http_get(u)
            if status != 200:
                continue                                 # skip failures, no crash
            fields = parse_post(body, u)
            candidates.append(self._to_candidate(fields))
            time.sleep(self.delay_s)                     # stay gentle
        if not candidates:
            raise SearchQuotaExhaustedError(
                "opportunities_for_youth: no posts could be fetched")
        return DiscoveryResult(candidates=candidates, live_search_used=False,
                               degraded=False, provider=self.name)

    @staticmethod
    def _to_candidate(fields: dict) -> OpportunityCandidate:
        return OpportunityCandidate(
            name=fields.get("title") or "(untitled OFY post)",
            url=fields.get("official_url_hint") or fields.get("source_url"),
            source="curated_source",
            discovered_via="opportunities_for_youth",
            raw_details=json.dumps(fields, ensure_ascii=False)[:4000])
