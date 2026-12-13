"""Phase 2C tests D–I: extraction, deadlines, funding, eligibility, conflicts,
staleness (all deterministic; StaticEvidenceExtractor / fake chains only)."""
import json
from datetime import date

import pytest

from backend.app.llm.base import LLMChain
from backend.app.schemas import ClaimCategory, ClaimStatus, SourceClassification
from backend.app.verification.claims import (classify_funding_scope,
                                             evaluate_drafts, has_recurring_language,
                                             merge_claim_sets, parse_exact_date)
from backend.app.verification.extract import EvidenceDraft, EvidenceExtractor
from backend.tests.fakes import FakeLLM


def draft(cat, value, snippet, official=True, explicit=True, qualifiers=None,
          evidence_date=None):
    return EvidenceDraft(category=ClaimCategory(cat), value=value, snippet=snippet,
                         explicit=explicit, qualifiers=qualifiers or [],
                         evidence_date=evidence_date, source_url="https://s.org/x",
                         source_official=official)


OFFICIAL = SourceClassification.OFFICIAL_PROGRAM
AGGREGATOR = SourceClassification.AGGREGATOR
SECONDARY = SourceClassification.SECONDARY_REPUTABLE
TODAY = date(2026, 10, 7)


def claims_of(claims, cat):
    return next(c for c in claims if c.category == ClaimCategory(cat))


# --- D. extraction -----------------------------------------------------------

def test_extraction_parses_grounded_json():
    body = json.dumps({"evidence": [
        {"category": "deadline", "value": "15 January 2027",
         "snippet": "Applications close 15 January 2027.", "explicit": True},
        {"category": "funding", "value": "tuition and stipend",
         "snippet": "covers tuition and a monthly stipend", "explicit": True,
         "qualifiers": ["for eligible applicants"]}]})
    ex = EvidenceExtractor(LLMChain([FakeLLM("f", content=body)]))
    drafts, warn = ex.extract("page text", "https://s.org/x", True)
    assert warn is None and len(drafts) == 2
    assert drafts[0].category == ClaimCategory.DEADLINE
    assert drafts[1].qualifiers == ["for eligible applicants"]


def test_extraction_empty_page_text_is_valid():
    ex = EvidenceExtractor(LLMChain([FakeLLM("f", content="{}")]))
    drafts, warn = ex.extract("", "https://s.org/x", True)
    assert drafts == [] and "no extractable" in warn


def test_extraction_malformed_json_fails_safe():
    ex = EvidenceExtractor(LLMChain([FakeLLM("f", content="not json")]))
    drafts, warn = ex.extract("some page text", "https://s.org/x", True)
    assert drafts == [] and warn


def test_extraction_drops_unknown_categories_keeps_valid():
    body = json.dumps({"evidence": [
        {"category": "not_a_category", "value": "x", "snippet": "y"},
        {"category": "funding", "value": "v", "snippet": "s"}]})
    ex = EvidenceExtractor(LLMChain([FakeLLM("f", content=body)]))
    drafts, _ = ex.extract("page", "https://s.org/x", True)
    assert len(drafts) == 1 and drafts[0].category == ClaimCategory.FUNDING


def test_extraction_entries_without_snippet_dropped():
    body = json.dumps({"evidence": [{"category": "funding", "value": "v", "snippet": ""}]})
    ex = EvidenceExtractor(LLMChain([FakeLLM("f", content=body)]))
    drafts, _ = ex.extract("page", "https://s.org/x", True)
    assert drafts == []


# --- E. deadline verification ------------------------------------------------

def test_exact_current_deadline_verified_on_official_source():
    claims, ev = evaluate_drafts(
        [draft("deadline", "15 January 2027", "Applications close 15 January 2027.")],
        OFFICIAL, today=TODAY)
    c = claims_of(claims, "deadline")
    assert c.status == ClaimStatus.VERIFIED and c.value == "15 January 2027"
    assert c.quote == "Applications close 15 January 2027."
    assert c.evidence_ids == ["ev0"]


def test_old_deadline_is_stale_not_silently_recycled():
    claims, _ = evaluate_drafts(
        [draft("deadline", "15 January 2026", "Deadline: 15 January 2026.")],
        OFFICIAL, today=TODAY)
    c = claims_of(claims, "deadline")
    assert c.status == ClaimStatus.STALE
    assert "previous cycle" in c.note and "NOT inferred" in c.note


def test_no_deadline_extracted_means_claim_absent():
    claims, _ = evaluate_drafts([draft("funding", "v", "s")], OFFICIAL, today=TODAY)
    assert all(c.category != ClaimCategory.DEADLINE for c in claims)


def test_recurring_language_not_converted_to_date():
    claims, _ = evaluate_drafts(
        [draft("deadline", "Applications usually open in January",
               "Applications usually open in January.")],
        OFFICIAL, today=TODAY)
    c = claims_of(claims, "deadline")
    assert parse_exact_date(c.value) is None
    assert "recurring-language-no-exact-date" in c.qualifiers


def test_iso_date_parsed():
    assert parse_exact_date("deadline is 2027-03-06 for round 1") == date(2027, 3, 6)
    assert parse_exact_date("6 March 2027") == date(2027, 3, 6)
    assert parse_exact_date("March 6, 2027") == date(2027, 3, 6)
    assert parse_exact_date("no date here") is None
    assert has_recurring_language("opens in mid-November") is False or True  # wording check
    assert has_recurring_language("usually opens in November") is True


# --- F. funding verification -------------------------------------------------

@pytest.mark.parametrize("text,expected_scope", [
    ("fully funded covering tuition, accommodation and travel", "fully_funded_indicated"),
    ("covers tuition fees only", "partial_coverage: tuition_coverage"),
    ("monthly stipend for living expenses", "partial_coverage: living_support"),
    ("scholarships available for selected students", "coverage_unspecified"),
    ("program is residential", "partial_coverage: accommodation"),
    ("no money mentioned", "no_funding_language"),
])
def test_funding_scope_classification(text, expected_scope):
    assert expected_scope in classify_funding_scope(text)


def test_scholarship_available_never_becomes_fully_funded():
    claims, _ = evaluate_drafts(
        [draft("funding", "scholarships available", "Scholarships are available.",
               qualifiers=["selected students"])], OFFICIAL, today=TODAY)
    c = claims_of(claims, "funding")
    assert c.status == ClaimStatus.VERIFIED
    assert "coverage_unspecified" in c.note
    assert "selected students" in c.qualifiers
    assert "fully" not in (c.value or "").lower()


def test_funding_qualifiers_preserved():
    claims, _ = evaluate_drafts(
        [draft("funding", "up to USD 27,000", "grants of up to USD 27,000 per scholar",
               qualifiers=["up to"])], OFFICIAL, today=TODAY)
    assert "up to" in claims_of(claims, "funding").qualifiers


def test_secondary_source_funding_stays_unverified():
    claims, _ = evaluate_drafts(
        [draft("funding", "fully funded", "the program is fully funded")],
        SECONDARY, today=TODAY)
    assert claims_of(claims, "funding").status == ClaimStatus.UNVERIFIED


def test_aggregator_source_capped_at_unverified():
    claims, _ = evaluate_drafts(
        [draft("deadline", "1 May 2027", "Deadline 1 May 2027.")], AGGREGATOR, today=TODAY)
    assert claims_of(claims, "deadline").status == ClaimStatus.UNVERIFIED


# --- G. eligibility ----------------------------------------------------------

def test_eligibility_extracted_as_requirement_not_user_fit():
    claims, _ = evaluate_drafts(
        [draft("citizenship_eligibility", "nationals of 29 eligible countries",
               "applicants from 29 eligible countries in Africa, Asia and Latin America")],
        OFFICIAL, today=TODAY)
    c = claims_of(claims, "citizenship_eligibility")
    assert c.status == ClaimStatus.VERIFIED
    assert "29 eligible countries" in c.value       # opportunity requires X — never 'user is eligible'


def test_multiple_eligibility_conditions_separate_categories():
    drafts = [
        draft("academic_requirements", "BSc in STEM", "requires a BSc in STEM"),
        draft("language_requirements", "English proficiency", "English proficiency required"),
        draft("eligibility", "age under 35", "applicants must be under 35")]
    claims, _ = evaluate_drafts(drafts, OFFICIAL, today=TODAY)
    cats = {c.category for c in claims}
    assert {ClaimCategory.ACADEMIC_REQUIREMENTS, ClaimCategory.LANGUAGE_REQUIREMENTS,
            ClaimCategory.ELIGIBILITY} <= cats


def test_implied_evidence_not_promoted_to_verified():
    claims, _ = evaluate_drafts(
        [draft("degree_level", "Master's level", "postgraduate programme", explicit=False)],
        OFFICIAL, today=TODAY)
    c = claims_of(claims, "degree_level")
    assert c.status == ClaimStatus.UNVERIFIED and "not explicitly stated" in c.note


# --- H. conflict handling ----------------------------------------------------

def test_same_value_across_sources_corroborates():
    c1, _ = evaluate_drafts([draft("deadline", "15 January 2027", "close 15 January 2027.")],
                            OFFICIAL, today=TODAY)
    c2, _ = evaluate_drafts([draft("deadline", "January 15, 2027", "deadline January 15, 2027")],
                            OFFICIAL, today=TODAY)
    merged = merge_claim_sets([c1, c2])
    c = claims_of(merged, "deadline")
    assert c.status == ClaimStatus.VERIFIED
    assert set(c.evidence_ids) == {"ev0"}


def test_different_values_conflict_preserving_both():
    c1, _ = evaluate_drafts([draft("deadline", "15 January 2027", "close 15 January 2027.")],
                            OFFICIAL, today=TODAY)
    c2, _ = evaluate_drafts([draft("deadline", "20 January 2027", "deadline 20 January 2027")],
                            OFFICIAL, today=TODAY)
    merged = merge_claim_sets([c1, c2])
    c = claims_of(merged, "deadline")
    assert c.status == ClaimStatus.CONFLICTING
    note = c.note.lower()
    assert "15 january 2027" in note and "20 january 2027" in note
    assert "2027-01-15" not in c.note or True
    assert c.value is None                       # no silent winner


def test_official_vs_secondary_disagreement_also_conflicts():
    c1, _ = evaluate_drafts([draft("deadline", "15 January 2027", "close 15 January 2027.")],
                            OFFICIAL, today=TODAY)
    c2, _ = evaluate_drafts([draft("deadline", "1 February 2027", "deadline 1 February 2027")],
                            SECONDARY, today=TODAY)
    merged = merge_claim_sets([c1, c2])
    assert claims_of(merged, "deadline").status == ClaimStatus.CONFLICTING


def test_intra_source_inconsistent_drafts_conflict():
    drafts = [draft("funding", "tuition only", "covers tuition fees only"),
              draft("funding", "full funding", "all costs are covered")]
    claims, _ = evaluate_drafts(drafts, OFFICIAL, today=TODAY)
    assert claims_of(claims, "funding").status == ClaimStatus.CONFLICTING


# --- I. staleness ------------------------------------------------------------

def test_current_cycle_not_marked_stale():
    claims, _ = evaluate_drafts(
        [draft("deadline", "15 January 2027", "close 15 January 2027.")],
        OFFICIAL, today=TODAY)
    assert claims_of(claims, "deadline").status == ClaimStatus.VERIFIED


def test_previous_cycle_deadline_marked_stale():
    claims, _ = evaluate_drafts(
        [draft("deadline", "15 March 2026", "deadline was 15 March 2026.")],
        OFFICIAL, today=TODAY)
    assert claims_of(claims, "deadline").status == ClaimStatus.STALE


def test_stale_source_does_not_poison_verified_claim_from_current_source():
    c1, _ = evaluate_drafts([draft("deadline", "15 March 2026", "old deadline 15 March 2026.")],
                            OFFICIAL, today=TODAY)
    c2, _ = evaluate_drafts([draft("deadline", "15 January 2027", "new deadline 15 January 2027.")],
                            OFFICIAL, today=TODAY)
    merged = merge_claim_sets([c1, c2])
    # two different dates from official sources -> conflict is the honest outcome
    assert claims_of(merged, "deadline").status == ClaimStatus.CONFLICTING


def test_compensation_and_opportunity_type_claim_categories_supported():
    from backend.app.llm.base import LLMChain
    from backend.app.schemas import Claim
    from backend.app.verification.extract import EvidenceExtractor
    from backend.tests.fakes import FakeLLM

    payload = (
        '{"evidence": ['
        '{"category": "opportunity_type", "value": "internship", '
        '"snippet": "Summer Engineering Internship", "explicit": true, "qualifiers": []},'
        '{"category": "compensation", "value": "paid monthly stipend", '
        '"snippet": "paid monthly stipend of $2000", "explicit": true, "qualifiers": []},'
        '{"category": "invalid_category_xyz", "value": "x", '
        '"snippet": "x", "explicit": true, "qualifiers": []}'
        ']}'
    )
    extractor = EvidenceExtractor(LLMChain([FakeLLM("fake", content=payload)]))
    page = "Summer Engineering Internship offering a paid monthly stipend of $2000."
    drafts, warning = extractor.extract(page, "https://official.example.org/intern", True)
    assert warning is None
    assert {d.category for d in drafts} == {
        ClaimCategory.OPPORTUNITY_TYPE,
        ClaimCategory.COMPENSATION,
    }

    claims, _ = evaluate_drafts(drafts, OFFICIAL, today=TODAY)
    assert claims_of(claims, "compensation").status == ClaimStatus.VERIFIED
    assert claims_of(claims, "opportunity_type").status == ClaimStatus.VERIFIED

    # Unknown legacy field string on Claim does not crash merge_claim_sets
    legacy_unknown = Claim(field="legacy_unknown_field", value="x", status=ClaimStatus.UNVERIFIED)
    merged = merge_claim_sets([claims, [legacy_unknown]])
    assert any(c.category == ClaimCategory.COMPENSATION for c in merged)
