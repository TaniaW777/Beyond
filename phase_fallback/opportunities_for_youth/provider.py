"""Isolated Opportunities for Youth discovery prototype — INVESTIGATION ONLY.

NOT wired into production discovery. Fetches real OFY posts via plain HTTP
(no LLM, no Groq) and converts them into UNVERIFIED candidate records
compatible with the existing Phase 2C verification pipeline.

Epistemic rules: everything here is curated-source discovery evidence.
Nothing is verified; funding is never inferred from the word "scholarship";
an external link is only a HINT that 2C must adjudicate.
"""
from __future__ import annotations

import json
import re
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field, asdict
from pathlib import Path

# allow importing the production schema without modifying production code
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend"))
from app.schemas import OpportunityCandidate  # noqa: E402  (read-only import)

SOURCE_LABEL = "curated_source"
PROVIDER_LABEL = "opportunities_for_youth"
RSS_URL = "https://opportunitiesforyouth.org/feed/"
SEARCH_URL = "https://opportunitiesforyouth.org/?s={q}"
_UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) BeyondPrototype/0.1 (research)"
_TIMEOUT_S = 25
_MAX_BYTES = 750_000
_MAX_HINTS = 5

_SKIP_LINK_MARKERS = (
    "facebook.", "twitter.", "x.com", "linkedin.", "whatsapp", "wa.me",
    "telegram", "t.me", "pinterest", "reddit", "bsky.app", "instagram",
    "youtube", "wp.com", "wordpress", "w.org", "gmpg.org", "googletagmanager",
    "elegantthemes", "sjv.io", "mailto:", "feed", "comment", "share",
    "opportunitiesforyouth.org", "/cdn-cgi/",
)


def http_get(url: str, timeout_s: int = _TIMEOUT_S) -> tuple[int, str]:
    """Returns (status, body). status 0 means transport-level failure."""
    try:
        req = urllib.request.Request(url, headers={"User-Agent": _UA})
        with urllib.request.urlopen(req, timeout=timeout_s) as r:
            return r.status, r.read(_MAX_BYTES).decode("utf-8", "ignore")
    except urllib.error.HTTPError as e:
        return e.code, ""
    except Exception as e:                       # timeouts, DNS, TLS, ...
        return 0, f"__error__{type(e).__name__}"


@dataclass
class OFYPost:
    """Prototype-local extraction record. All fields UNVERIFIED."""
    title: str | None = None
    organization: str | None = None
    opportunity_type: str | None = None
    deadline_raw: str | None = None             # verbatim text after a deadline heading
    eligibility_raw: str | None = None
    funding_raw: str | None = None
    destination: str | None = None
    published: str | None = None
    source_url: str | None = None
    official_url_hint: str | None = None        # HINT ONLY — 2C adjudicates
    external_link_candidates: list[str] = field(default_factory=list)
    extraction_notes: list[str] = field(default_factory=list)

    def to_candidate(self, candidate_id: str | None = None) -> OpportunityCandidate:
        """Lossless conversion to the existing production schema (read-only)."""
        return OpportunityCandidate(
            candidate_id=candidate_id,
            name=self.title or "(untitled OFY post)",
            organization=self.organization,
            url=self.source_url,
            source=SOURCE_LABEL,
            discovered_via=PROVIDER_LABEL,
            raw_details=json.dumps(asdict(self), ensure_ascii=False)[:4000])


# --- parsing -----------------------------------------------------------------

_TYPE_KEYWORDS = (
    ("internship", "internship"), ("fellowship", "fellowship"),
    ("scholarship", "scholarship"), ("grant", "grant"), ("competition", "competition"),
    ("training", "training"), ("conference", "conference"), ("jobs", "job"),
    ("job", "job"), ("prize", "competition"), ("accelerator", "program"),
)


def _strip_tags(fragment: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", fragment)).strip()


def parse_feed_urls(feed_xml: str) -> list[str]:
    return list(dict.fromkeys(re.findall(r"<link>(https://opportunitiesforyouth\.org/2\d{3}/[^<]+)</link>", feed_xml)))


def parse_search_result_urls(html: str) -> list[str]:
    return list(dict.fromkeys(re.findall(
        r'href="(https://opportunitiesforyouth\.org/2\d{3}/[^"#]+)"', html)))


def _section_after(html: str, heading_re: str, max_chars: int = 400) -> str | None:
    """Grab the text that follows a heading matching heading_re (h2-h4/strong)."""
    m = re.search(rf"<h[234][^>]*>[^<]*{heading_re}[^<]*</h[234]>(.*?)(?=<h[234]|<footer|$)",
                  html, re.S | re.I)
    if not m:
        return None
    return _strip_tags(m.group(1))[:max_chars] or None


_SITE_SUFFIX = re.compile(r"\s*[-|]\s*Opportunities for Youth\s*$")
_TRACKING_QUERY = re.compile(r"([?&])(_gl|utm_[a-z]+|fbclid|gclid)=[^&]*")


def _article_body(html: str) -> str:
    """Scope extraction to the article/entry content to avoid sidebar widgets."""
    m = re.search(r"<article[^>]*>(.*?)</article>", html, re.S | re.I)
    if m:
        return m.group(1)
    m = re.search(r'class="[^"]*entry-content[^"]*"[^>]*>(.*?)(?:</article>|<footer)', html, re.S | re.I)
    return m.group(1) if m else html


def parse_post(html: str, url: str) -> OFYPost:
    post = OFYPost(source_url=url)
    if not html or "__error__" in html[:40]:
        post.extraction_notes.append("fetch failed or empty body")
        return post
    body = _article_body(html)
    t = re.search(r'property="og:title"\s+content="([^"]+)"', html) or \
        re.search(r"<title>([^<]+)</title>", html)
    if t:
        title = _SITE_SUFFIX.sub("", t.group(1).split("|")[0].strip()).strip()
        post.title = title[:250] or None
    else:
        post.extraction_notes.append("no title found")

    d = re.search(r'"datePublished"\s*:\s*"([^"]+)"', html) or \
        re.search(r'datetime="([^"]+)"', html)
    if d:
        post.published = d.group(1)[:30]

    for key, rx in (("deadline_raw", r"deadline"), ("eligibility_raw", r"eligib"),
                    ("funding_raw", r"(?:funding|benefits?|financial)")):
        val = _section_after(body, rx)
        if val:
            setattr(post, key, val)

    # opportunity type: keyword in title/body headings (never invented beyond these)
    haystack = (post.title or "").lower()
    for kw, label in _TYPE_KEYWORDS:
        if kw in haystack:
            post.opportunity_type = label
            break

    # destination: naive "in <Place>" from title
    if post.title:
        m = re.search(r"\b(?:in|at)\s+([A-Z][A-Za-z ()]{2,40}?)(?=[,:–—]|$)", post.title)
        if m:
            post.destination = m.group(1).strip()[:60]

    # external link candidates (filtered) — hints only
    seen: set[str] = set()
    for link in re.findall(r'href="(https?://[^"]+)"', html):
        low = link.lower()
        if any(s in low for s in _SKIP_LINK_MARKERS) or link in seen:
            continue
        clean = _TRACKING_QUERY.sub(r"", link).rstrip("?&")
        seen.add(clean)
        post.external_link_candidates.append(clean[:300])
        if len(post.external_link_candidates) >= _MAX_HINTS:
            break
    if post.external_link_candidates:
        post.official_url_hint = post.external_link_candidates[0]
    else:
        post.extraction_notes.append("no external (non-social/affiliate) link found")
    return post


class OFYPrototype:
    """RSS-first retrieval with optional keyword search; URL-deduplicated."""

    def __init__(self, delay_s: float = 1.0):
        self.delay_s = delay_s

    def discover(self, query: str | None = None, limit: int = 20
                 ) -> tuple[list[OFYPost], dict]:
        stats = {"feed_urls": 0, "search_urls": 0, "fetched": 0,
                 "fetch_failures": 0, "duplicates_skipped": 0}
        urls: list[str] = []
        status, body = http_get(RSS_URL)
        if status == 200 and body:
            urls.extend(parse_feed_urls(body))
            stats["feed_urls"] = len(urls)
        if query:
            status, body = http_get(SEARCH_URL.format(q=urllib.parse.quote(query)))
            if status == 200 and body:
                found = parse_search_result_urls(body)
                stats["search_urls"] = len(found)
                before = len(urls)
                urls.extend(u for u in found if u not in urls)
                stats["duplicates_skipped"] += len(found) - (len(urls) - before)

        posts: list[OFYPost] = []
        seen: set[str] = set()
        for u in urls:
            if u in seen:
                stats["duplicates_skipped"] += 1
                continue
            seen.add(u)
            if len(posts) >= limit:
                break
            status, body = http_get(u)
            if status != 200:
                stats["fetch_failures"] += 1
                if status == 0:
                    continue                     # transport error: skip, don't crash
                posts.append(OFYPost(source_url=u,
                                     extraction_notes=[f"HTTP {status}"]))
                continue
            stats["fetched"] += 1
            posts.append(parse_post(body, u))
            time.sleep(self.delay_s)             # stay gentle
        return posts, stats


import urllib.parse  # noqa: E402  (used above; kept at bottom for stdlib clarity)
