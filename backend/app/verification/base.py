"""Verification layer abstraction.

Every discovery result is a CANDIDATE. The verification layer must: identify
the official source, retrieve it, extract information as quote-backed claims,
and mark missing/conflicting information honestly. Phase 1 implements the
retrieval primitive (HTTP fetch with source-kind classification); LLM-based
claim extraction is the next phase — the interface below is what it must fill.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from urllib.parse import urlparse

from ..schemas import (Claim, ClaimStatus, OpportunityCandidate,
                       SourceKind, VerifiedOpportunity, utcnow)


class VerificationError(Exception):
    pass


def classify_source(candidate_url: str, official_domain_hint: str = "") -> SourceKind:
    """Heuristic: an aggregator/news domain is a lead, not proof. Official means
    the candidate URL's domain matches the organization's own domain (from a
    trusted hint such as Wikidata tracing, or the org name in the host)."""
    if not candidate_url:
        return SourceKind.UNKNOWN
    host = urlparse(candidate_url).netloc.lower().removeprefix("www.")
    if not host:
        return SourceKind.UNKNOWN
    aggregator_markers = ("blog", "forum", "news", "portal", "scholarship-database",
                          "mastersportal", "scholarshipportal", "applykite")
    if any(m in host for m in aggregator_markers):
        return SourceKind.SECONDARY
    if official_domain_hint:
        hint = official_domain_hint.lower().removeprefix("www.")
        if hint and (host == hint or host.endswith("." + hint)):
            return SourceKind.OFFICIAL
    return SourceKind.UNKNOWN


class VerificationProvider(ABC):
    @abstractmethod
    def verify(self, candidate: OpportunityCandidate) -> VerifiedOpportunity:
        ...


class HttpFetchVerifier(VerificationProvider):
    """Phase 1 primitive: retrieve the candidate's URL and record what happened.
    Claim extraction (quote-backed) is a later phase; for now every detail the
    discovery layer produced stays UNVERIFIED — never promoted silently."""

    name = "http_fetch"

    def __init__(self, timeout_s: int = 30):
        self.timeout_s = timeout_s

    def verify(self, candidate: OpportunityCandidate) -> VerifiedOpportunity:
        import urllib.error
        import urllib.request

        result = VerifiedOpportunity(candidate=candidate)
        result.source_kind = classify_source(candidate.url or "")
        result.verified_at = utcnow()
        if not candidate.url:
            result.claims.append(Claim(
                field="source", value=None, status=ClaimStatus.MISSING,
                quote=None, source_url=None, fetched_at=utcnow()))
            return result
        req = urllib.request.Request(
            candidate.url, headers={"User-Agent":
                                    "Mozilla/5.0 (research-verification) BeyondApp/0.1"})
        try:
            with urllib.request.urlopen(req, timeout=self.timeout_s) as r:
                body = r.read(500_000).decode("utf-8", "ignore")
                result.fetch_status = r.status
                result.source_url = r.geturl()
        except urllib.error.HTTPError as e:
            result.fetch_status = e.code
            result.claims.append(Claim(
                field="source", value=f"HTTP {e.code}", status=ClaimStatus.STALE,
                source_url=candidate.url, fetched_at=utcnow()))
            return result
        except Exception as e:
            result.fetch_status = -1
            result.claims.append(Claim(
                field="source", value=f"unreachable ({type(e).__name__})",
                status=ClaimStatus.MISSING, source_url=candidate.url, fetched_at=utcnow()))
            return result
        # page retrieved; discovered details remain UNVERIFIED until an extractor
        # matches them to verbatim quotes from this page
        if candidate.raw_details:
            result.claims.append(Claim(
                field="discovered_details", value=candidate.raw_details[:300],
                status=ClaimStatus.UNVERIFIED, source_url=result.source_url,
                fetched_at=utcnow()))
        result.claims.append(Claim(
            field="page_retrieved", value=f"{len(body)} chars",
            status=ClaimStatus.VERIFIED, source_url=result.source_url,
            quote=None, fetched_at=utcnow()))
        return result
