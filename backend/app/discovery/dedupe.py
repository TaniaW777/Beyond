"""Phase 2B — cross-query deduplication and the multi-query discovery run.

Dedup keys: normalized URL when available, else normalized name+organization.
Similar names alone never merge (rule: don't merge clearly different
opportunities). Provenance is preserved: a candidate found by several queries
keeps every query theme in found_in_queries.
"""
from __future__ import annotations

from urllib.parse import urlsplit, urlunsplit

from ..schemas import DiscoveryStatus, OpportunityCandidate

_TRACK_PARAMS = ("utm_source", "utm_medium", "utm_campaign", "utm_term", "utm_content",
                 "gclid", "fbclid", "ref")


def normalize_url(url: str) -> str:
    try:
        parts = urlsplit(url.strip().replace("\u2011", "-"))
    except ValueError:
        return url.strip().lower()
    host = parts.netloc.lower().removeprefix("www.")
    path = parts.path.rstrip("/") or "/"
    query = "&".join(sorted(
        kv for kv in parts.query.split("&") if kv and not kv.startswith(_TRACK_PARAMS)))
    return urlunsplit(("", host, path, query, ""))


def _name_key(c: OpportunityCandidate) -> str:
    name = " ".join(c.name.lower().split())
    org = " ".join((c.organization or "").lower().split())
    return f"{name}|{org}"


def _merge_fields(target: OpportunityCandidate,
                  source: OpportunityCandidate) -> OpportunityCandidate:
    """Merge DQ4 extraction hints without overwriting a present value."""
    for field in ("opportunity_type", "location_text", "deadline_text",
                  "compensation_text"):
        if not getattr(target, field) and getattr(source, field):
            setattr(target, field, getattr(source, field))
    for field in ("objective_ids", "found_in_queries", "citations"):
        setattr(target, field, sorted(set(getattr(target, field)) | set(getattr(source, field))))
    return target


def deduplicate(candidates: list[OpportunityCandidate]) -> list[OpportunityCandidate]:
    by_url: dict[str, OpportunityCandidate] = {}
    by_name: dict[str, OpportunityCandidate] = {}
    merged: list[OpportunityCandidate] = []
    for c in candidates:
        key_url = normalize_url(c.url) if c.url else None
        existing = (by_url.get(key_url) if key_url else None) or by_name.get(_name_key(c))
        if existing is not None:
            # same opportunity found again (possibly by another query): keep the
            # richer record, but merge every provenance/structured hint from
            # both records. Empty values never overwrite present ones.
            if len(c.raw_details or "") > len(existing.raw_details or ""):
                replacement = _merge_fields(c, existing)
            else:
                replacement = _merge_fields(existing, c)
            if replacement is not existing:
                merged[merged.index(existing)] = replacement
            if key_url:
                by_url[key_url] = replacement
            by_name[_name_key(replacement)] = replacement
            continue
        c.found_in_queries = sorted(set(c.found_in_queries))
        c.objective_ids = sorted(set(c.objective_ids))
        c.citations = sorted(set(c.citations))
        merged.append(c)
        if key_url:
            by_url[key_url] = c
        by_name[_name_key(c)] = c
    return merged
