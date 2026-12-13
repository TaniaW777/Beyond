"""Phase 2C — claim construction and evaluation. Deterministic.

Evaluation rules (no LLM):
- VERIFIED requires an explicit, verbatim-snippet-backed draft from an
  official-classified source; secondary/aggregator sources cap at UNVERIFIED.
- multiple drafts per category: same normalized value -> corroborated;
  materially different values -> CONFLICTING with both values and quotes kept.
- deadlines: only exact stated dates count as dates; recurring language stays
  prose (UNVERIFIED, qualifier 'recurring-language'); a parsed date in the
  past -> STALE (evidence likely belongs to a previous cycle). No cycle
  inference — we never compute "next year's" deadline.
- funding: scope classification from coverage wording only; 'scholarship
  available' never becomes 'fully funded'; qualifiers always preserved.
"""
from __future__ import annotations

import re
from datetime import date, datetime
from typing import Iterable

from ..schemas import (Claim, ClaimCategory, ClaimStatus, Evidence,
                       SourceClassification, utcnow)
from .extract import EvidenceDraft

_MONTHS = {m: i + 1 for i, m in enumerate(
    ["january", "february", "march", "april", "may", "june", "july",
     "august", "september", "october", "november", "december"])}
_MONTH_RE = "|".join(_MONTHS)
_DATE_PATTERNS = [
    re.compile(rf"\b({_MONTH_RE})\.?\s+(\d{{1,2}})(?:st|nd|rd|th)?,?\s+(\d{{4}})\b", re.I),
    re.compile(rf"\b(\d{{1,2}})(?:st|nd|rd|th)?\s+({_MONTH_RE}),?\s+(\d{{4}})\b", re.I),
    re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b"),
]
_RECURRING_RE = re.compile(
    r"\b(usually|typically|generally|normally|annually|every year|each year|opens in)\b", re.I)

_COVERAGE = {
    "tuition_coverage": re.compile(r"tuition|fees are (covered|waived)", re.I),
    "living_support": re.compile(r"living (expenses|costs|stipend|allowance)|"
                                 r"monthly (stipend|allowance)|maintenance", re.I),
    "travel_support": re.compile(r"travel|flight|airfare|return ticket", re.I),
    "accommodation": re.compile(r"accommodation|housing|residen", re.I),
}
_FULLY_FUNDED_RE = re.compile(r"fully[ -]?funded|full(?:ly)? (scholarship|funding)|"
                              r"covers (tuition.{0,40}?(and|plus).{0,40}?(living|accommodation))", re.I | re.S)


def parse_exact_date(text: str) -> date | None:
    """Parse an explicitly stated date from text. Returns None when the text
    contains no exact date (recurring language is deliberately not a date)."""
    for pat in _DATE_PATTERNS:
        m = pat.search(text)
        if not m:
            continue
        g = m.groups()
        if pat is _DATE_PATTERNS[2]:                      # ISO yyyy-mm-dd
            try:
                return date(int(g[0]), int(g[1]), int(g[2]))
            except ValueError:
                return None
        if pat is _DATE_PATTERNS[0]:                      # Month D, YYYY
            month, day, year = _MONTHS[g[0].lower()], int(g[1]), int(g[2])
        else:                                             # D Month YYYY
            month, day, year = _MONTHS[g[1].lower()], int(g[0]), int(g[2])
        try:
            return date(year, month, day)
        except ValueError:
            continue
    return None


def has_recurring_language(text: str) -> bool:
    return bool(_RECURRING_RE.search(text))


def classify_funding_scope(value: str) -> str:
    """Deterministic scope classification from coverage wording only."""
    if _FULLY_FUNDED_RE.search(value):
        return "fully_funded_indicated"
    hits = [name for name, rx in _COVERAGE.items() if rx.search(value)]
    if hits:
        return "partial_coverage: " + ",".join(hits)
    if re.search(r"scholarship|funding|award|bursary|grant", value, re.I):
        return "coverage_unspecified"
    return "no_funding_language"


def _norm_value(category: ClaimCategory, value: str) -> str:
    v = " ".join(value.lower().split())
    if category == ClaimCategory.DEADLINE:
        d = parse_exact_date(value)
        return d.isoformat() if d else v        # exact dates normalize; prose stays prose
    if category in (ClaimCategory.FUNDING, ClaimCategory.FUNDING_SCOPE):
        return " ".join(sorted(v.replace(",", " ").split()))  # order-insensitive funding wording
    return v


def _make_evidence(d: EvidenceDraft, source_type: SourceClassification, idx: int) -> Evidence:
    return Evidence(
        id=f"ev{idx}", source_url=d.source_url, source_type=source_type,
        snippet=d.snippet[:500], category=d.category, evidence_date=d.evidence_date,
        fetched_at=utcnow(), provenance="source_fetch+grounded_extraction")


def evaluate_drafts(drafts: list[EvidenceDraft],
                    source_type: SourceClassification,
                    today: date | None = None) -> tuple[list[Claim], list[Evidence]]:
    """Turn extraction drafts into evaluated claims + their evidence."""
    today = today or utcnow().date()
    evidence: list[Evidence] = []
    for i, d in enumerate(drafts):
        evidence.append(_make_evidence(d, source_type, i))

    by_cat: dict[ClaimCategory, list[int]] = {}
    for i, d in enumerate(drafts):
        by_cat.setdefault(d.category, []).append(i)

    claims: list[Claim] = []
    for cat, idxs in by_cat.items():
        group = [drafts[i] for i in idxs]
        values = {_norm_value(cat, d.value) for d in group}
        official = source_type.value.startswith("official_")
        fetched = utcnow()

        if len(values) > 1:
            # material disagreement between drafts from this source(s)
            claims.append(Claim(
                field=cat.value, value=None, status=ClaimStatus.CONFLICTING,
                source_url=group[0].source_url,
                quote=" | ".join(d.snippet for d in group[:3])[:500],
                fetched_at=fetched, category=cat,
                qualifiers=sorted({q for d in group for q in d.qualifiers}),
                evidence_ids=[f"ev{i}" for i in idxs],
                note=f"sources/evidence disagree on {cat.value}: "
                     + " vs ".join(sorted(values))[:300]))
            continue

        d = group[0]
        base = dict(field=cat.value, value=d.value, fetched_at=fetched, category=cat,
                    qualifiers=d.qualifiers, evidence_ids=[f"ev{i}" for i in idxs],
                    source_url=d.source_url)

        # status: explicit + official + verbatim snippet -> VERIFIED, else UNVERIFIED
        status = (ClaimStatus.VERIFIED
                  if (official and d.explicit and d.snippet) else ClaimStatus.UNVERIFIED)

        # --- deadline-specific handling ---
        if cat in (ClaimCategory.DEADLINE, ClaimCategory.APPLICATION_OPEN_DATE):
            exact = parse_exact_date(d.value) or parse_exact_date(d.snippet)
            if exact is None:
                if has_recurring_language(d.value + " " + d.snippet):
                    base["qualifiers"] = sorted(set(d.qualifiers + ["recurring-language-no-exact-date"]))
                    base["note"] = ("source uses recurring/typical timing language; "
                                    "no exact date stated — not converted to a deadline")
            elif exact < today:
                status = ClaimStatus.STALE
                base["note"] = (f"stated date {exact.isoformat()} is in the past — "
                                "evidence likely belongs to a previous cycle; next "
                                "cycle is NOT inferred")

        # --- funding qualifier hygiene (deterministic, wording-only) ---
        if cat in (ClaimCategory.FUNDING, ClaimCategory.FUNDING_SCOPE):
            scope = classify_funding_scope(d.value + " " + d.snippet)
            base["note"] = ((base.get("note") or "") + f" [funding scope: {scope}]").strip()

        if not d.explicit and official:
            base["note"] = ((base.get("note") or "") +
                            " [implied but not explicitly stated — kept unverified]").strip()

        claims.append(Claim(status=status, quote=d.snippet, **base))
    return claims, evidence


def merge_claim_sets(claim_sets: Iterable[list[Claim]]) -> list[Claim]:
    """Merge claims from multiple sources per category, preserving conflicts.
    Same verified value across sources corroborates; differing values conflict;
    an official source's value does NOT get overridden by a secondary one —
    disagreement is preserved as CONFLICTING regardless of source rank."""
    by_cat: dict[ClaimCategory, list[Claim]] = {}
    for cs in claim_sets:
        for c in cs:
            cat = c.category
            if cat is None:
                try:
                    cat = ClaimCategory(c.field)
                except ValueError:
                    continue
            by_cat.setdefault(cat, []).append(c)
    merged: list[Claim] = []
    for cat, group in by_cat.items():
        official_vals = {_norm_value(cat, c.value or "") for c in group
                         if c.status == ClaimStatus.VERIFIED and c.value}
        all_vals = {_norm_value(cat, c.value or "") for c in group if c.value}
        if len(official_vals) > 1 or (len(official_vals) == 1 and len(all_vals) > 1
                                      and all_vals != official_vals):
            merged.append(Claim(
                field=cat.value, value=None, status=ClaimStatus.CONFLICTING,
                source_url=group[0].source_url,
                quote=" | ".join(filter(None, {c.quote for c in group if c.quote}))[:500],
                fetched_at=utcnow(), category=cat,
                qualifiers=sorted({q for c in group for q in c.qualifiers}),
                evidence_ids=sorted({e for c in group for e in c.evidence_ids}),
                note="conflicting values preserved: " +
                     " vs ".join(sorted({c.value for c in group if c.value}))[:300]))
        else:
            # keep the strongest status present; keep all evidence ids
            best = max(group, key=lambda c: _rank(c.status))
            best.evidence_ids = sorted({e for c in group for e in c.evidence_ids})
            if any(c.status == ClaimStatus.STALE for c in group) and best.status == ClaimStatus.VERIFIED:
                best.status = ClaimStatus.STALE
                best.note = ((best.note or "") + " [another source carries stale evidence]").strip()
            merged.append(best)
    return merged


_RANK = {ClaimStatus.VERIFIED: 4, ClaimStatus.UNVERIFIED: 2,
         ClaimStatus.STALE: 1, ClaimStatus.NOT_FOUND: 1, ClaimStatus.MISSING: 0,
         ClaimStatus.CONFLICTING: 0}


def _rank(s: ClaimStatus) -> int:
    return _RANK.get(s, 0)
