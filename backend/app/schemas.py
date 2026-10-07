"""Core data structures for Beyond.

Privacy rule encoded here: everything user-related exists only inside a session.
Verification rule encoded here: every factual claim carries provenance and a
status; nothing is ever a bare "fact".
"""
from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


# --- verification -----------------------------------------------------------

class ClaimStatus(str, Enum):
    VERIFIED = "verified"            # supported by a verbatim quote from the official source
    UNVERIFIED = "unverified"        # stated somewhere but not confirmed on official page
    MISSING = "missing"              # not found anywhere
    CONFLICTING = "conflicting"      # sources disagree — surfaced, never silently resolved
    STALE = "stale"                  # source looks outdated; may be discontinued


class Claim(BaseModel):
    """A single factual field about an opportunity, with provenance."""
    field: str                       # e.g. "deadline", "funding", "eligibility"
    value: Optional[str] = None
    status: ClaimStatus
    source_url: Optional[str] = None
    quote: Optional[str] = None      # verbatim supporting quote (required for VERIFIED)
    fetched_at: Optional[datetime] = None


class SourceKind(str, Enum):
    OFFICIAL = "official"            # host domain matches the opportunity's organization
    SECONDARY = "secondary"          # news, aggregator, forum — lead, not proof
    UNKNOWN = "unknown"


class OpportunityCandidate(BaseModel):
    """A raw discovery result. A candidate, NEVER a verified fact."""
    name: str
    organization: Optional[str] = None
    url: Optional[str] = None
    source: str = "live_search"      # "live_search" | "user_provided" | "registry_booster"
    discovered_via: str = ""         # provider/model that found it
    raw_details: Optional[str] = None


class VerifiedOpportunity(BaseModel):
    """An opportunity after the verification layer has processed its candidates."""
    candidate: OpportunityCandidate
    source_url: Optional[str] = None
    source_kind: SourceKind = SourceKind.UNKNOWN
    claims: list[Claim] = Field(default_factory=list)
    fetch_status: Optional[int] = None
    verified_at: Optional[datetime] = None


# --- profile / matching -----------------------------------------------------

class EvidenceItem(BaseModel):
    """A single piece of user evidence ('I graduate Aug 2027', 'TA for 2 semesters')."""
    kind: str                        # e.g. "graduation_date", "experience", "publication"
    value: str
    note: Optional[str] = None


class Profile(BaseModel):
    """Session-scoped user profile. Never persisted beyond the session."""
    summary: str = ""
    evidence: list[EvidenceItem] = Field(default_factory=list)
    goals: list[str] = Field(default_factory=list)
    constraints: list[str] = Field(default_factory=list)


class Requirement(BaseModel):
    """One requirement attached to an opportunity."""
    kind: str                        # e.g. "degree_by_date", "nationality", "experience_years"
    description: str
    required_by: str = ""            # e.g. "AIMS AI for Science, round 1"


class MatchStatus(str, Enum):
    MATCH = "match"
    POTENTIAL_MATCH = "potential_match"
    GAP = "gap"
    UNCERTAIN = "uncertain"
    MISSING_EVIDENCE = "missing_evidence"


class MatchAssessment(BaseModel):
    """The eventual heart of Beyond: requirement vs evidence."""
    requirement: Requirement
    evidence: Optional[EvidenceItem] = None
    status: MatchStatus
    reason: str
    # every uncertain assessment must eventually resolve to: verify official rules,
    # or gather the missing evidence
    action_needed: Optional[str] = None
