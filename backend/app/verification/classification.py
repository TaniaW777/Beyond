"""Phase 2C — source classification and official-source resolution.

Evidence-based only: domain, TLD, and path rules. Page titles are NEVER used
to classify a page as official (a title can say anything). Conservative by
design — anything not matching a rule is UNKNOWN, never guessed.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from urllib.parse import urlsplit

from ..schemas import SourceClassification

# Aggregator/scholarship-database domains (extended from the Phase 1 heuristic)
_AGGREGATOR_MARKERS = (
    "mastersportal", "scholarshipportal", "scholarshipdb", "scholarshippositions",
    "applykite", "scholar", "studyportals", "opportunitydesk", "afterschoolafrica",
    "udscholarships", "admissions", "studyabroad", "educan", "leverageedu",
)
# Reputable-news markers (secondary supporting evidence, never official)
_SECONDARY_REPUTABLE_MARKERS = ("news.", ".news", "blog.", "/blog", "medium.com",
                                "timeshighereducation", "nature.com", "reuters.com",
                                "bbc.", "theguardian.")
# Application-portal signals
_PORTAL_HOST_PREFIXES = ("apply.", "admissions.", "application.")
_PORTAL_PATH_MARKERS = ("/apply", "/applications/", "/application-form")

_UNIVERSITY_HOST = re.compile(r"(^|\.)([\w-]+)\.(edu|ac\.[a-z]{2}|edu\.[a-z]{2})$", re.I)
_GOVERNMENT_HOST = re.compile(r"(^|\.)(gov|gov\.[a-z]{2}|gouv\.[a-z]{2}|gc\.ca)$", re.I)
_FOUNDATION_HOST = re.compile(r"^(www\.)?(.*)(foundation|fund|trust|fonds)", re.I)
_PROGRAM_PATH = re.compile(r"/(scholarship|fellowship|programme|program|grant|bursary|award)s?/", re.I)
_DOCUMENT_PATH = re.compile(r"\.(pdf|docx?|xlsx?)$", re.I)


def classify_source(url: str) -> SourceClassification:
    host = urlsplit(url or "").netloc.lower().removeprefix("www.")
    path = urlsplit(url or "").path.lower()
    if not host:
        return SourceClassification.UNKNOWN
    if any(m in host for m in _AGGREGATOR_MARKERS):
        return SourceClassification.AGGREGATOR
    if any(m in host or m in path for m in _SECONDARY_REPUTABLE_MARKERS):
        return SourceClassification.SECONDARY_REPUTABLE
    if any(host.startswith(p) for p in _PORTAL_HOST_PREFIXES) or \
       any(m in path for m in _PORTAL_PATH_MARKERS):
        # application portal on an institutional domain
        if _UNIVERSITY_HOST.search(host) or _GOVERNMENT_HOST.search(host) or \
                _FOUNDATION_HOST.match(host):
            return SourceClassification.OFFICIAL_APPLICATION_PORTAL
        return SourceClassification.UNKNOWN
    if _DOCUMENT_PATH.search(path):
        if _UNIVERSITY_HOST.search(host) or _GOVERNMENT_HOST.search(host) or \
                _FOUNDATION_HOST.match(host):
            return SourceClassification.OFFICIAL_DOCUMENT
        return SourceClassification.UNKNOWN
    if _UNIVERSITY_HOST.search(host):
        if _PROGRAM_PATH.search(path + "/"):
            return SourceClassification.OFFICIAL_PROGRAM
        return SourceClassification.OFFICIAL_UNIVERSITY
    if _GOVERNMENT_HOST.search(host):
        return SourceClassification.OFFICIAL_GOVERNMENT
    if _FOUNDATION_HOST.match(host):
        return SourceClassification.OFFICIAL_FOUNDATION
    return SourceClassification.UNKNOWN


def is_official(c: SourceClassification) -> bool:
    return c.value.startswith("official_")


@dataclass
class SourceResolution:
    url: str | None                  # URL the verifier will fetch (never fabricated)
    classification: SourceClassification
    note: str                        # why this resolution was / wasn't established

    @property
    def official(self) -> bool:
        return is_official(self.classification)


def resolve_official_source(candidate_url: str | None,
                            organization: str | None = None) -> SourceResolution:
    """Conservatively resolve the source to verify against.

    Rules:
    - never fabricate a URL: we verify against the discovered URL or nothing
    - never trust a domain merely because it contains the organization name
    - if the discovered URL is not official, we still fetch it (it may carry
      evidence) but record that official verification was not established
    """
    if not candidate_url:
        return SourceResolution(None, SourceClassification.UNKNOWN,
                                "no URL in discovery result; cannot fetch a source "
                                "(official URL must not be fabricated)")
    c = classify_source(candidate_url)
    if c == SourceClassification.AGGREGATOR:
        note = ("discovered URL is an aggregator; treated as discovery context only. "
                "Official source not established — organization-domain guessing is "
                "deliberately not performed.")
    elif c == SourceClassification.SECONDARY_REPUTABLE:
        note = ("discovered URL is a reputable secondary source; usable as supporting "
                "evidence but cannot establish VERIFIED claims on its own.")
    elif is_official(c):
        note = f"discovered URL classified as {c.value} via domain/TLD/path evidence."
    else:
        note = (f"discovered URL classified UNKNOWN (domain rules inconclusive); "
                "claims from this source remain UNVERIFIED unless corroborated.")
    return SourceResolution(candidate_url, c, note)
