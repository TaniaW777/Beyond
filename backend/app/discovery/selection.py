"""Phase 2B B5 — deterministic selection of up to 5 candidates for
verification (spec rev 118 §7.3).

Uses only what exists before verification: name, organization, url, source,
raw_details, found_in_queries, the run's query order and the SearchIntent.
``relevance_hits`` is a text-overlap count used only for ordering; it's never
shown as a score and never stored on the candidate. No network calls.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from urllib.parse import urlsplit

from ..schemas import OpportunityCandidate, SearchIntent, SourceClassification
from ..verification.classification import classify_source, is_official
from ..matching.normalize import infer_opportunity_type, is_type_compatible, is_wrong_type

MAX_SELECTED = 5
MAX_PER_HOST = 2
MAX_RELEVANCE_HITS = 4
_FUNDING_WORDS = ("scholarship", "funded", "funding")
_ORIGIN_RANK = {"live_search": 2, "user_provided": 1, "curated_source": 0}


@dataclass(frozen=True)
class Selection:
    selected_ids: list[str]
    unchecked_without_url: int
    excluded_wrong_type: int = 0
    excluded_wrong_type_ids: tuple[str, ...] = ()


def _term_matches(term: str, text: str) -> bool:
    """Case-insensitive whole-word match of ``term`` in ``text``."""
    term = term.strip()
    if not term:
        return False
    return re.search(r"(?<!\w)" + re.escape(term) + r"(?!\w)", text, re.IGNORECASE) is not None


def relevance_hits(candidate: OpportunityCandidate, intent: SearchIntent) -> int:
    """How many distinct SearchIntent terms appear in name + organization +
    raw_details: each target field, the target degree, the geography, and
    (when a funding requirement is set) any of scholarship/funded/funding.
    Capped at 4."""
    text = " ".join(filter(None, [candidate.name, candidate.organization,
                                  candidate.raw_details]))
    terms = list(dict.fromkeys(t for t in [*intent.target_fields, intent.target_degree,
                                           intent.geography] if t))
    hits = sum(1 for t in terms if _term_matches(t, text))
    if intent.funding_requirement and any(_term_matches(w, text) for w in _FUNDING_WORDS):
        hits += 1
    return min(hits, MAX_RELEVANCE_HITS)


def source_quality(url: str) -> int:
    c = classify_source(url)
    if is_official(c):
        return 3
    return {SourceClassification.SECONDARY_REPUTABLE: 2,
            SourceClassification.AGGREGATOR: 0}.get(c, 1)


def host_of(url: str) -> str:
    try:
        host = (urlsplit(url).hostname or "").lower()
    except ValueError:
        host = ""
    return host.removeprefix("www.")


def _candidate_number(c: OpportunityCandidate, fallback: int) -> int:
    m = re.fullmatch(r"c(\d+)", c.candidate_id or "")
    return int(m.group(1)) if m else fallback


def select_for_verification(candidates: list[OpportunityCandidate], intent: SearchIntent,
                            query_order: list[str], k: int = MAX_SELECTED) -> Selection:
    k = max(0, min(k, MAX_SELECTED))
    with_url = [(i, c) for i, c in enumerate(candidates) if c.url]
    unchecked = len(candidates) - len(with_url)
    position = {theme: n for n, theme in enumerate(query_order)}

    active_objs = [o for o in intent.objectives if o.horizon == "now"] or intent.objectives

    # Filter wrong-type candidates (Q4: EXCLUDE)
    valid_with_url = []
    excluded_wrong_type = 0
    excluded_wrong_type_ids = []
    for i, c in with_url:
        cand_type = infer_opportunity_type(
            name=c.name, raw_details=c.raw_details or "",
            found_in_queries=c.found_in_queries,
            candidate_type=c.opportunity_type,
        )
        cand_text = f"{c.name} {c.raw_details or ''} {c.compensation_text or ''}"
        if active_objs and is_wrong_type(
            cand_type,
            active_objs,
            funding_requirement=intent.funding_requirement,
            target_degree=intent.target_degree,
            candidate_text=cand_text,
        ):
            excluded_wrong_type += 1
            c.excluded_reason = "wrong_type"   # kept for diagnostics only, never shown
            if c.candidate_id:
                excluded_wrong_type_ids.append(c.candidate_id)
        else:
            valid_with_url.append((i, c))

    def key(item):
        i, c = item
        best_theme = min((position.get(t, len(query_order)) for t in c.found_in_queries),
                         default=len(query_order))
        return (-relevance_hits(c, intent),
                -len(c.found_in_queries),
                -source_quality(c.url),
                -_ORIGIN_RANK.get(c.source, 0),
                best_theme,
                _candidate_number(c, i + 1))

    ranked = [c for _, c in sorted(valid_with_url, key=key)]
    chosen: list[OpportunityCandidate] = []
    per_host: dict[str, int] = {}

    # Type-aware fair allocation: each objective gets a selection place when candidates exist
    if len(active_objs) > 1:
        for obj in active_objs:
            if len(chosen) >= k:
                break
            for c in ranked:
                if c in chosen:
                    continue
                c_type = infer_opportunity_type(
                    name=c.name, raw_details=c.raw_details or "",
                    found_in_queries=c.found_in_queries,
                    candidate_type=c.opportunity_type,
                )
                cand_text = f"{c.name} {c.raw_details or ''} {c.compensation_text or ''}"
                if is_type_compatible(
                    c_type,
                    obj.type,
                    objective=obj,
                    funding_requirement=intent.funding_requirement,
                    target_degree=intent.target_degree,
                    candidate_text=cand_text,
                ):
                    h = host_of(c.url)
                    if per_host.get(h, 0) < MAX_PER_HOST:
                        chosen.append(c)
                        per_host[h] = per_host.get(h, 0) + 1
                        break

    for c in ranked:                       # variety: at most 2 from one host
        if len(chosen) == k:
            break
        if c in chosen:
            continue
        h = host_of(c.url)
        if per_host.get(h, 0) < MAX_PER_HOST:
            chosen.append(c)
            per_host[h] = per_host.get(h, 0) + 1
    taken = {id(c) for c in chosen}
    for c in ranked:                       # too few left: fill in sorted order
        if len(chosen) == k:
            break
        if id(c) not in taken:
            chosen.append(c)
            taken.add(id(c))
    order = {id(c): n for n, c in enumerate(ranked)}
    chosen.sort(key=lambda c: order[id(c)])
    return Selection(selected_ids=[c.candidate_id for c in chosen],
                     unchecked_without_url=unchecked,
                     excluded_wrong_type=excluded_wrong_type,
                     excluded_wrong_type_ids=tuple(excluded_wrong_type_ids))
