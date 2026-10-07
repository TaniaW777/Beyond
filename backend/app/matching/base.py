"""Requirement/evidence matching — deterministic seed, LLM-assist later.

Phase 1 implements a deliberately simple, auditable comparator for date-based
requirements (the pattern from the spec example). The interface is what matters:
every assessment carries a status, a reason, and (when uncertain) the action
that would resolve the uncertainty. An LLM-assisted matcher will implement the
same interface next phase.
"""
from __future__ import annotations

import re
from datetime import datetime

from ..schemas import (EvidenceItem, MatchAssessment, MatchStatus, Requirement)

_MONTHS = ("january|february|march|april|may|june|july|august|september|"
           "october|november|december")
_DATE_RE = re.compile(
    rf"(?P<month>{_MONTHS})\.?\s*(?P<day>\d{{1,2}})?,?\s*(?P<year>20\d{{2}})", re.I)


def _parse_year_month(text: str) -> tuple[int, int] | None:
    """Extract a (year, month) pair from free text; month defaults to 1."""
    m = _DATE_RE.search(text)
    if m:
        month_num = ("jan feb mar apr may jun jul aug sep oct nov dec").split().index(
            m.group("month").lower()[:3]) + 1
        return int(m.group("year")), month_num
    y = re.search(r"(20\d{2})", text)
    return (int(y.group(1)), 1) if y else None


def assess(requirement: Requirement, evidence: EvidenceItem | None) -> MatchAssessment:
    """Deterministic first cut. Requirements about dates get date logic;
    everything else honestly returns UNCERTAIN pending the LLM matcher."""
    if requirement.kind == "degree_by_date":
        if evidence is None:
            return MatchAssessment(
                requirement=requirement, status=MatchStatus.MISSING_EVIDENCE,
                reason="No evidence provided about degree timing.",
                action_needed="Ask the user for their expected graduation date.")
        req_date = _parse_year_month(requirement.description)
        ev_date = _parse_year_month(evidence.value)
        if req_date is None:
            return MatchAssessment(
                requirement=requirement, evidence=evidence, status=MatchStatus.UNCERTAIN,
                reason="Could not parse the deadline date from the requirement text.",
                action_needed="Verify the official eligibility rules.")
        if ev_date is None:
            return MatchAssessment(
                requirement=requirement, evidence=evidence, status=MatchStatus.UNCERTAIN,
                reason="Could not parse a date from the user's evidence.",
                action_needed="Confirm the expected graduation date with the user.")
        ry, rm = req_date
        ey, em = ev_date
        if (ey, em) <= (ry, rm):
            return MatchAssessment(
                requirement=requirement, evidence=evidence,
                status=MatchStatus.POTENTIAL_MATCH,
                reason=(f"Expected graduation ({evidence.value}) appears compatible "
                        f"with the requirement ('{requirement.description}'), but the "
                        "official eligibility rules must be verified."),
                action_needed="Confirm on the official programme page.")
        return MatchAssessment(
            requirement=requirement, evidence=evidence, status=MatchStatus.GAP,
            reason=(f"Expected graduation ({evidence.value}) is after the required "
                    f"date ('{requirement.description}')."),
            action_needed="Look for programmes with a later start, or accelerate graduation.")
    # non-date requirements: honest default until the LLM matcher exists
    if evidence is None:
        return MatchAssessment(
            requirement=requirement, status=MatchStatus.MISSING_EVIDENCE,
            reason=f"No evidence of kind '{requirement.kind}' provided.",
            action_needed="Collect this evidence from the user.")
    return MatchAssessment(
        requirement=requirement, evidence=evidence, status=MatchStatus.UNCERTAIN,
        reason="Deterministic matcher only handles date requirements for now; "
               "LLM-assisted assessment pending.",
        action_needed="Assess manually or wait for the LLM matcher.")


def assess_all(requirements: list[Requirement],
               evidence: list[EvidenceItem]) -> list[MatchAssessment]:
    by_kind: dict[str, EvidenceItem] = {}
    for e in evidence:
        by_kind.setdefault(e.kind, e)
    return [assess(r, by_kind.get(r.kind)) for r in requirements]
