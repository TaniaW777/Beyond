from backend.app.matching.base import assess, assess_all
from backend.app.schemas import (EvidenceItem, MatchStatus, Requirement)
from backend.app.verification.base import classify_source


def test_date_compatibility_is_potential_match():
    r = Requirement(kind="degree_by_date",
                    description="Bachelor's degree by August 2027.")
    e = EvidenceItem(kind="degree_by_date", value="Expected graduation: July/August 2027.")
    a = assess(r, e)
    assert a.status == MatchStatus.POTENTIAL_MATCH
    assert "must be verified" in a.reason


def test_late_graduation_is_a_gap():
    r = Requirement(kind="degree_by_date", description="Degree by March 2026.")
    e = EvidenceItem(kind="degree_by_date", value="Graduating August 2027.")
    a = assess(r, e)
    assert a.status == MatchStatus.GAP


def test_missing_evidence():
    r = Requirement(kind="nationality", description="Citizens of eligible countries.")
    a = assess(r, None)
    assert a.status == MatchStatus.MISSING_EVIDENCE
    assert a.action_needed


def test_non_date_requirement_is_honestly_uncertain():
    r = Requirement(kind="experience_years", description="2 years experience preferred.")
    e = EvidenceItem(kind="experience_years", value="6-month internship")
    a = assess(r, e)
    assert a.status == MatchStatus.UNCERTAIN


def test_assess_all_pairs_by_kind():
    reqs = [Requirement(kind="degree_by_date", description="by August 2027."),
            Requirement(kind="nationality", description="eligible countries")]
    ev = [EvidenceItem(kind="degree_by_date", value="graduation May 2027")]
    results = assess_all(reqs, ev)
    assert results[0].status == MatchStatus.POTENTIAL_MATCH
    assert results[1].status == MatchStatus.MISSING_EVIDENCE


def test_source_classification():
    assert classify_source("https://www.vliruos.be/en/scholarships", "vliruos.be") == "official"
    assert classify_source("https://mastersportal.com/x") == "secondary"
    assert classify_source("") == "unknown"
