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


def deduplicate(candidates: list[OpportunityCandidate]) -> list[OpportunityCandidate]:
    by_url: dict[str, OpportunityCandidate] = {}
    by_name: dict[str, OpportunityCandidate] = {}
    merged: list[OpportunityCandidate] = []
    for c in candidates:
        key_url = normalize_url(c.url) if c.url else None
        existing = (by_url.get(key_url) if key_url else None) or by_name.get(_name_key(c))
        if existing is not None:
            # same opportunity found again (possibly by another query): keep the
            # richer record, preserve provenance from every query
            if len(c.raw_details or "") > len(existing.raw_details or ""):
                c.found_in_queries = sorted(set(existing.found_in_queries + c.found_in_queries))
                replacement = c
            else:
                existing.found_in_queries = sorted(set(existing.found_in_queries + c.found_in_queries))
                replacement = existing
            if replacement is c:
                merged[merged.index(existing)] = c
                if key_url:
                    by_url[key_url] = c
                by_name[_name_key(c)] = c
            continue
        c.found_in_queries = sorted(set(c.found_in_queries))
        merged.append(c)
        if key_url:
            by_url[key_url] = c
        by_name[_name_key(c)] = c
    return merged
