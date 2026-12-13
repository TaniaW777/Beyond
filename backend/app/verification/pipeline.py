"""Phase 2C — verification pipeline orchestration.

Candidate -> source resolution -> classification -> fetch -> grounded extraction
-> claim construction/evaluation -> VerifiedOpportunity.

Each stage is testable and injectable. The pipeline never discards a candidate
on failure: unreachable sources, empty extractions, and LLM unavailability all
produce explicit UNVERIFIED/NOT_FOUND outcomes with reasons.
"""
from __future__ import annotations

from dataclasses import dataclass

from .. import limits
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


@dataclass
class VerificationOutcome:
    """B6 (spec 7.4): one candidate's verification and whether it failed only
    temporarily (a fetch timeout, reset, temporary DNS failure, HTTP 429 or 5xx,
    or extraction hit provider quota or a busy llm slot). A transient outcome
    must not be stored as the candidate's final result."""
    result: VerifiedOpportunity
    transient: bool = False
    reason: str = ""


class VerificationService:
    def __init__(self, fetcher: SourceFetcher, extractor: EvidenceExtractor):
        self.fetcher = fetcher
        self.extractor = extractor

    def verify(self, candidate: OpportunityCandidate) -> VerifiedOpportunity:
        return self._verify(candidate, detailed=False).result

    def verify_detailed(self, candidate: OpportunityCandidate) -> VerificationOutcome:
        return self._verify(candidate, detailed=True)

    def _verify(self, candidate: OpportunityCandidate, *,
                detailed: bool) -> VerificationOutcome:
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
            return VerificationOutcome(result)          # no URL: permanent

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
            # S1 classifies fetch failures; only "transient" ones are retried
            return VerificationOutcome(result, transient=fetch.error_kind == "transient",
                                       reason=f"source fetch failed: {reason}")

        official = is_official(resolution.classification)
        if detailed:
            outcome = self.extractor.extract_detailed(fetch.text, result.source_url, official)
            if outcome.transient:
                return VerificationOutcome(result, transient=True,
                                           reason=outcome.warning or "extraction unavailable")
            drafts, warning = outcome.drafts, outcome.warning
        else:
            drafts, warning = self.extractor.extract(fetch.text, result.source_url, official)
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
        return VerificationOutcome(result)

    def verify_many_detailed(self, candidates: list[OpportunityCandidate]
                             ) -> list[VerificationOutcome]:
        """B6: verify_detailed for each candidate, each inside its own verify
        slot (S2, released before the next one). VerifyBusyError propagates."""
        outcomes: list[VerificationOutcome] = []
        for c in candidates:
            with limits.get_slots().hold("verify"):
                outcomes.append(self.verify_detailed(c))
        return outcomes

    def verify_many(self, candidates: list[OpportunityCandidate],
                    limit: int = 3) -> list[VerifiedOpportunity]:
        # S2: one verify slot per candidate (fetch + extraction), released
        # before the next one. VerifyBusyError/LLMBusyError propagate and the
        # caller commits nothing (atomic request, spec 11.2.2.4).
        results: list[VerifiedOpportunity] = []
        for c in candidates[:max(0, limit)]:
            with limits.get_slots().hold("verify"):
                results.append(self.verify(c))
        return results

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
