"""Phase 2C — verification pipeline orchestration.

Candidate -> source resolution -> classification -> fetch -> grounded extraction
-> claim construction/evaluation -> VerifiedOpportunity.

Each stage is testable and injectable. The pipeline never discards a candidate
on failure: unreachable sources, empty extractions, and LLM unavailability all
produce explicit UNVERIFIED/NOT_FOUND outcomes with reasons.
"""
from __future__ import annotations

from ..schemas import (ClaimCategory, ClaimStatus, OpportunityCandidate,
                       SourceClassification, VerifiedOpportunity, utcnow)
from .claims import evaluate_drafts, merge_claim_sets
from .classification import is_official, resolve_official_source
from .extract import EvidenceExtractor
from .fetcher import FetchResult, SourceFetcher

# categories the verifier "looks for": absent -> recorded in unresolved (NOT_FOUND)
_SOUGHT_CATEGORIES = [
    ClaimCategory.DEADLINE, ClaimCategory.FUNDING, ClaimCategory.ELIGIBILITY,
    ClaimCategory.APPLICATION_URL, ClaimCategory.PROGRAM_IDENTITY]


class VerificationService:
    def __init__(self, fetcher: SourceFetcher, extractor: EvidenceExtractor):
        self.fetcher = fetcher
        self.extractor = extractor

    def verify(self, candidate: OpportunityCandidate) -> VerifiedOpportunity:
        resolution = resolve_official_source(candidate.url, candidate.organization)
        result = VerifiedOpportunity(
            candidate=candidate, candidate_id=candidate.candidate_id,
            source_url=resolution.url, verified_at=utcnow(),
            source_classification=resolution.classification,
            resolution_note=resolution.note)

        if resolution.url is None:
            result.overall_status = "unverified"
            result.unresolved = [c.value for c in _SOUGHT_CATEGORIES]
            result.resolution_note = (resolution.note +
                                      " all claims remain unverified.")
            return result

        fetch: FetchResult = self.fetcher.fetch(resolution.url)
        result.fetch_status = fetch.status
        result.source_url = fetch.final_url or fetch.requested_url

        if not fetch.ok or not fetch.text:
            result.overall_status = "unverified"
            result.unresolved = [c.value for c in _SOUGHT_CATEGORIES]
            reason = fetch.error or (f"HTTP {fetch.status}" if fetch.status else "no text")
            if fetch.ok and not fetch.text:
                reason = f"no extractable text (content-type: {fetch.content_type})"
            result.resolution_note = (f"{resolution.note} Source fetch failed: {reason}. "
                                      "Candidate preserved; claims unverified.")
            return result

        drafts, warning = self.extractor.extract(
            fetch.text, result.source_url, is_official(resolution.classification))
        claims, evidence = evaluate_drafts(drafts, resolution.classification)
        if warning:
            result.resolution_note = (f"{resolution.note} Extraction warning: {warning}.")
        else:
            result.resolution_note = resolution.note

        found = {c.category for c in claims if c.category}
        result.unresolved = [c.value for c in _SOUGHT_CATEGORIES if c not in found]
        result.claims = merge_claim_sets([claims])
        result.evidence = evidence
        result.conflicts = [c.field for c in result.claims
                            if c.status == ClaimStatus.CONFLICTING]
        result.stale_claims = [c.field for c in result.claims
                               if c.status == ClaimStatus.STALE]
        result.overall_status = self._overall(result)
        return result

    def verify_many(self, candidates: list[OpportunityCandidate],
                    limit: int = 3) -> list[VerifiedOpportunity]:
        return [self.verify(c) for c in candidates[:max(0, limit)]]

    @staticmethod
    def _overall(v: VerifiedOpportunity) -> str:
        statuses = [c.status for c in v.claims]
        if ClaimStatus.CONFLICTING in statuses:
            return "conflicting"
        verified = statuses.count(ClaimStatus.VERIFIED)
        if verified and (verified == len(statuses) or len(statuses) > 0):
            return "verified" if not any(
                s in (ClaimStatus.UNVERIFIED, ClaimStatus.STALE) for s in statuses
            ) else "partially_verified"
        if v.claims:
            return "partially_verified" if verified else "unverified"
        return "unverified"
