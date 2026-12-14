"""Unit tests for DQ4: Robust candidate extraction and deduplication.

Covers:
- Valid JSON (array and object with keys).
- Markdown links: [Opportunity Name](https://example.com).
- Markdown tables: data rows parsed, headers/separators strictly rejected.
- Numbered and bulleted lists.
- Introductory text / generic explanations rejection.
- Malformed URLs rejected.
- Missing or too-short titles rejected.
- Duplicate URLs deduplicated (query themes preserved).
- Duplicate names and organizations deduplicated.
- Mixed valid and invalid entries in a single provider response.
"""
import json
from pathlib import Path

import pytest

from backend.app.discovery.dedupe import deduplicate
from backend.app.discovery.extraction import (
    clean_title,
    clean_url,
    extract_candidates,
    extract_json_candidates,
    extract_markdown_link_candidates,
    extract_markdown_table_candidates,
    normalize_citations,
)
from backend.app.schemas import OpportunityCandidate

FIXTURES = Path(__file__).parent / "fixtures" / "discovery"


def _fixture(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


def test_clean_url_validation():
    # Valid URLs
    assert clean_url("https://ox.ac.uk/scholarships") == "https://ox.ac.uk/scholarships"
    assert clean_url("http://sub.domain.org/path?q=1") == "http://sub.domain.org/path?q=1"
    assert clean_url("https://example.com/opp.") == "https://example.com/opp"
    assert clean_url("https://example.com/opp)") == "https://example.com/opp"
    assert clean_url("<https://example.com/opp>") == "https://example.com/opp"

    # Malformed URLs
    assert clean_url("not_a_url") is None
    assert clean_url("ftp://server.org/file") is None
    assert clean_url("https://localhost/opp") is None  # No dot in domain
    assert clean_url("https://bad domain.com") is None  # Space in netloc
    assert clean_url("https:///path") is None
    assert clean_url("") is None
    assert clean_url(None) is None


def test_clean_title_validation():
    # Valid titles
    assert clean_title("**Rhodes Scholarship**") == "Rhodes Scholarship"
    assert clean_title("1. Gates Cambridge Scholarship") == "Gates Cambridge Scholarship"
    assert clean_title("### DeepMind AI Fellowship") == "DeepMind AI Fellowship"
    assert clean_title("Google Summer of Code - Internships") == "Google Summer of Code - Internships"

    # Invalid / generic / intro titles
    assert clean_title("") is None
    assert clean_title("abc") is None  # < 4 chars
    assert clean_title("Click here") is None
    assert clean_title("Official website") is None
    assert clean_title("Here are the top 5 scholarships I found") is None
    assert clean_title("Based on your background and interests") is None
    assert clean_title("https://ox.ac.uk/scholarships") is None


def test_extract_json_array_candidates():
    json_text = """[
        {"name": "Erasmus Mundus Scholarship", "url": "https://erasmus-plus.ec.europa.eu/masters", "organization": "European Union"},
        {"title": "DAAD Postgraduate Grant", "link": "https://daad.de/grant", "host": "DAAD"}
    ]"""
    cands = extract_json_candidates(json_text)
    assert cands is not None
    assert len(cands) == 2
    assert cands[0].name == "Erasmus Mundus Scholarship"
    assert cands[0].url == "https://erasmus-plus.ec.europa.eu/masters"
    assert cands[0].organization == "European Union"
    assert cands[1].name == "DAAD Postgraduate Grant"
    assert cands[1].url == "https://daad.de/grant"


def test_extract_json_object_with_key():
    json_text = """```json
    {
        "opportunities": [
            {"program_name": "Knight-Hennessy Scholars", "official_url": "https://knight-hennessy.stanford.edu", "institution": "Stanford University"}
        ]
    }
    ```"""
    cands = extract_json_candidates(json_text)
    assert cands is not None
    assert len(cands) == 1
    assert cands[0].name == "Knight-Hennessy Scholars"
    assert cands[0].url == "https://knight-hennessy.stanford.edu"
    assert cands[0].organization == "Stanford University"


def test_extract_markdown_table_candidates():
    table_text = """
| Opportunity Name | Host Organization | Source URL | Funding |
| :--- | :--- | :--- | :--- |
| Gates Cambridge | University of Cambridge | https://gatescambridge.org | Full |
| Fulbright Foreign Student Program | US Department of State | https://foreign.fulbrightonline.org | Full |
    """
    cands = extract_markdown_table_candidates(table_text)
    assert len(cands) == 2
    assert cands[0].name == "Gates Cambridge"
    assert cands[0].organization == "University of Cambridge"
    assert cands[0].url == "https://gatescambridge.org"
    assert cands[1].name == "Fulbright Foreign Student Program"
    assert cands[1].url == "https://foreign.fulbrightonline.org"


def test_table_header_and_separator_rejection():
    text = """
| Program | Organization | URL |
| --- | --- | --- |
| | | |
| Details | Status | Link |
| --- | --- | --- |
    """
    cands = extract_markdown_table_candidates(text)
    # None of the header or separator rows must become candidates
    assert len(cands) == 0


def test_extract_markdown_links():
    text = """
Here are some recommendations:
- Check out the [DeepMind AI Fellowship](https://deepmind.google/fellowships) for graduate study.
- Also apply for [Schwarzman Scholars](https://schwarzmanstudents.org) in Beijing.
    """
    cands = extract_markdown_link_candidates(text)
    assert len(cands) == 2
    names = {c.name for c in cands}
    urls = {c.url for c in cands}
    assert "DeepMind AI Fellowship" in names
    assert "Schwarzman Scholars" in names
    assert "https://deepmind.google/fellowships" in urls
    assert "https://schwarzmanstudents.org" in urls


def test_numbered_list_extraction_with_intro_rejection():
    text = """
Here are the top 3 opportunities matching your search:

1. **Chevening Scholarships**
   URL: https://www.chevening.org/scholarships
   Host: UK Foreign, Commonwealth and Development Office

2. **Swiss Government Excellence Scholarships**
   URL: https://www.sbfi.admin.ch/scholarships
   Host: Swiss Confederation

These programs offer full funding for international candidates.
    """
    cands = extract_candidates(text)
    assert len(cands) == 2
    names = {c.name for c in cands}
    assert "Chevening Scholarships" in names
    assert "Swiss Government Excellence Scholarships" in names
    # Intro line and summary line must NOT be in candidates
    assert not any("here are the top" in c.name.lower() for c in cands)
    assert not any("these programs offer" in c.name.lower() for c in cands)


def test_duplicate_urls_and_names_deduplicated():
    text = """
1. [AIMS Fellowship](https://aims.ac.za/programmes?utm_source=test)
2. [AIMS Fellowship](https://aims.ac.za/programmes)
3. [AIMS Fellowship](https://aims.ac.za/programmes#details)
    """
    cands = extract_candidates(text)
    # All 3 point to the same normalized URL
    assert len(cands) == 1
    assert cands[0].name == "AIMS Fellowship"
    assert cands[0].url.startswith("https://aims.ac.za/programmes")


def test_mixed_valid_and_invalid_entries():
    text = """
Based on your search query, here is what I found:

| Program Name | URL |
| --- | --- |
| [Valid Scholarship A](https://valid-a.ac.za/info) | https://valid-a.ac.za/info |
| Invalid Entry | not-a-valid-url |
| [Click here](https://ignored-generic.org) | https://ignored-generic.org |
| | https://empty-title.org |
| [Valid Fellowship B](https://valid-b.edu/apply) | https://valid-b.edu/apply |
    """
    cands = extract_candidates(text)
    # Only Valid Scholarship A and Valid Fellowship B should be extracted
    assert len(cands) == 2
    names = {c.name for c in cands}
    assert "Valid Scholarship A" in names
    assert "Valid Fellowship B" in names
    assert "Click here" not in names
    assert "Invalid Entry" not in names


# --- DQ4 structured extraction, citations and dedupe merging --------------------------

def test_structured_json_fixture_extracts_all_approved_fields():
    cands = extract_candidates(_fixture("structured_response.txt"))
    assert len(cands) == 2
    first = cands[0]
    assert first.name == "Example Research Fellowship"
    assert first.url == "https://example.org/fellowships/research"
    assert first.opportunity_type == "fellowship"
    assert first.location_text == "Example Country"
    assert first.deadline_text == "15 March 2027"
    assert first.compensation_text == "fully funded"
    assert first.objective_ids == ["o1"]
    assert first.citations == ["【turn0search0】"]
    assert "research fellowship" in (first.raw_details or "").lower()


def test_missing_optional_structured_fields_remain_empty():
    cands = extract_candidates(_fixture("structured_response.txt"))
    second = cands[1]
    assert second.name == "Example Department Scholarship"
    assert second.opportunity_type == "scholarship"
    assert second.objective_ids == ["o1", "o2"]
    assert second.location_text is None
    assert second.deadline_text is None
    assert second.compensation_text is None
    assert second.citations == []


def test_incorrect_structured_field_types_are_ignored():
    text = json.dumps([{
        "name": "Example Typed Opportunity",
        "url": "https://example.org/typed",
        "opportunity_type": {"unexpected": "object"},
        "objective_ids": 42,
        "deadline_text": ["2027"],
        "citations": [123, None],
    }])
    cands = extract_json_candidates(text)
    assert cands is not None and len(cands) == 1
    cand = cands[0]
    assert cand.opportunity_type is None
    assert cand.objective_ids == []
    assert cand.deadline_text is None
    assert cand.citations == []


def test_malformed_json_falls_back_to_useful_text():
    cands = extract_candidates(_fixture("broken_json_response.txt"))
    assert len(cands) == 1
    assert cands[0].name == "Example Recovered Grant"
    assert cands[0].url == "https://example.org/grants/recovered"
    assert cands[0].deadline_text == "15 June 2027"


def test_ordinary_text_fixture_extracts_structured_hints():
    cands = extract_candidates(_fixture("text_response.txt"))
    names = {c.name for c in cands}
    assert "Example ML Scholarship" in names
    assert "Example Internship Programme" in names
    ml = next(c for c in cands if c.name == "Example ML Scholarship")
    assert ml.url == "https://example.org/ml-scholarship"
    assert ml.deadline_text == "6 March 2027"
    assert ml.location_text == "Example Country"
    assert ml.compensation_text == "fully funded"
    assert ml.citations == ["【turn0search1】"]


def test_citation_only_candidate_keeps_no_url():
    cands = extract_candidates(_fixture("citations_response.txt"))
    assert len(cands) == 1
    cand = cands[0]
    assert cand.name == "Example Cited Fellowship"
    assert cand.url is None              # never fabricate a source from a citation
    assert cand.citations == ["[cite:example-fellowship]", "【turn0search2】"]


def test_citation_normalization_drops_urls_duplicates_and_noise():
    result = normalize_citations([
        "【turn0search0】", "【turn0search0】",
        "https://example.org/not-a-citation", "free text with no marker",
    ])
    assert result == ["【turn0search0】"]
    assert normalize_citations("no marker here") == []


def test_deduplicate_merges_complementary_records_without_data_loss():
    a = OpportunityCandidate(
        name="Example Merge Grant", url="https://example.org/merge",
        source="live_search", discovered_via="a",
        raw_details="short", opportunity_type="grant",
        objective_ids=["o1"], found_in_queries=["grant:direct"],
        citations=["【turn0search0】"],
    )
    b = OpportunityCandidate(
        name="Example Merge Grant", url="https://example.org/merge?utm_source=x",
        source="live_search", discovered_via="b",
        raw_details="a longer raw description from the second query",
        location_text="Example Country", deadline_text="15 June 2027",
        objective_ids=["o2"], found_in_queries=["grant:field"],
        citations=["【turn0search1】", "【turn0search0】"],
    )
    merged = deduplicate([a, b])
    assert len(merged) == 1
    out = merged[0]
    assert out.raw_details == b.raw_details
    assert out.opportunity_type == "grant"
    assert out.location_text == "Example Country"
    assert out.deadline_text == "15 June 2027"
    assert out.objective_ids == ["o1", "o2"]
    assert out.found_in_queries == ["grant:direct", "grant:field"]
    assert out.citations == ["【turn0search0】", "【turn0search1】"]


def test_backward_compatible_candidate_shape_round_trips():
    legacy = OpportunityCandidate(
        name="Legacy Opportunity", url="https://example.org/legacy",
        source="live_search", discovered_via="legacy",
    )
    dumped = legacy.model_dump(mode="json")
    assert dumped["name"] == "Legacy Opportunity"
    assert dumped["objective_ids"] == []
    assert dumped["citations"] == []
    assert OpportunityCandidate.model_validate(dumped) == legacy


def test_dq4_fields_survive_verification_serialization():
    from backend.app.schemas import VerifiedOpportunity

    candidate = extract_candidates(_fixture("structured_response.txt"))[0]
    verified = VerifiedOpportunity(candidate=candidate, overall_status="unverified")
    restored = VerifiedOpportunity.model_validate(
        verified.model_dump(mode="json"))
    for field in ("opportunity_type", "objective_ids", "location_text",
                  "deadline_text", "compensation_text", "citations"):
        assert getattr(restored.candidate, field) == getattr(candidate, field)


# --- Q8 synthetic browser_search response structure & parser resilience ---


def _q8_fixture_dict() -> dict:
    return json.loads(_fixture("groq_browser_search_response.json"))


def test_q8_fixture_full_envelope_keeps_content_primary_ignores_reasoning_and_tracks_tokens():
    from unittest.mock import patch
    from backend.app.discovery.groq_search import GroqSearchProvider

    payload = _q8_fixture_dict()
    provider = GroqSearchProvider("test_key")

    with patch.object(provider, "_execute_request", return_value=payload):
        res = provider.discover("fully funded master ai scholarship")

    assert res.tokens_spent == 1460
    names = [c.name for c in res.candidates]
    assert names == [
        "Example Master AI Scholarship",
        "Example Graduate Research Assistantship in ML",
    ]
    # Primary curated URL is preserved
    assert res.candidates[0].url == "https://example.edu/scholarships/master-ai"
    # URL-less candidate resolves conservatively from executed_tools.search_results
    assert res.candidates[1].url == "https://example.org/graduate/ml-assistantship"
    # Reasoning scratchpad and uncurated extra search_results are never extracted/injected
    all_urls = {c.url for c in res.candidates}
    assert "https://decoy-reasoning.example.net/should-never-extract" not in all_urls
    assert "https://extra-unselected.example.com/random-page" not in all_urls
    assert "Decoy Reasoning Opportunity" not in names
    assert "Unrelated Extra Search Result Not Curated in Content" not in names


def test_q8_preserves_existing_valid_url_even_when_search_results_differ():
    from backend.app.discovery.extraction import extract_candidates_from_groq_response

    payload = _q8_fixture_dict()
    payload["choices"][0]["message"]["content"] = json.dumps([
        {
            "name": "Example Master AI Scholarship",
            "organization": "Example Institute of Technology",
            "url": "https://example.edu/scholarships/master-ai-official-portal",
        }
    ])
    cands = extract_candidates_from_groq_response(payload)
    assert len(cands) == 1
    assert cands[0].url == "https://example.edu/scholarships/master-ai-official-portal"


def test_q8_url_resolution_rejects_weak_or_unrelated_search_result_match():
    from backend.app.discovery.extraction import extract_candidates_from_groq_response

    payload = {
        "choices": [
            {
                "message": {
                    "role": "assistant",
                    "content": (
                        "1. **Completely Unrelated Quantum Biology Grant** [cite:qb-grant]\n"
                        "Funding for experimental quantum biology.\n"
                    ),
                    "reasoning": "Decoy https://decoy.example.net/qb",
                    "executed_tools": [
                        {
                            "index": 0,
                            "name": "browser_search",
                            "search_results": {
                                "results": [
                                    {
                                        "title": "General University Admissions Calendar",
                                        "url": "https://example.org/calendar",
                                        "content": "Academic calendar dates.",
                                        "score": 50,
                                    }
                                ]
                            },
                        }
                    ],
                }
            }
        ],
        "usage": {"total_tokens": 200},
    }
    cands = extract_candidates_from_groq_response(payload)
    assert len(cands) == 1
    assert cands[0].name == "Completely Unrelated Quantum Biology Grant"
    assert cands[0].url is None
    assert cands[0].citations == ["[cite:qb-grant]"]


def test_q8_never_injects_raw_search_results_when_content_has_curated_candidates():
    from backend.app.discovery.extraction import extract_candidates_from_groq_response

    payload = _q8_fixture_dict()
    # Keep only the first curated candidate (with explicit URL)
    payload["choices"][0]["message"]["content"] = json.dumps([
        {
            "name": "Example Master AI Scholarship",
            "url": "https://example.edu/scholarships/master-ai",
        }
    ])
    cands = extract_candidates_from_groq_response(payload)
    assert len(cands) == 1
    assert cands[0].name == "Example Master AI Scholarship"


@pytest.mark.parametrize(
    "bad_tools",
    [
        None,
        [],
        "not-a-list",
        [{"search_results": None}],
        [{"search_results": {"results": "not-a-list"}}],
        [{"search_results": {"results": [{"title": "Bad Scheme", "url": "javascript:alert(1)"}]}}],
        [{"search_results": {"results": [{"title": "Localhost", "url": "https://localhost/internal"}]}}],
    ],
)
def test_q8_handles_malformed_executed_tools_and_invalid_urls_safely(bad_tools):
    from backend.app.discovery.extraction import extract_candidates_from_groq_response

    payload = _q8_fixture_dict()
    payload["choices"][0]["message"]["executed_tools"] = bad_tools
    cands = extract_candidates_from_groq_response(payload)
    # Only the valid-URL curated candidate remains; malformed search results never crash or leak
    assert [c.name for c in cands] == ["Example Master AI Scholarship"]
    assert cands[0].url == "https://example.edu/scholarships/master-ai"


def test_q8_url_resolution_deduplicates_matching_resolved_urls():
    from backend.app.discovery.extraction import extract_candidates_from_groq_response

    payload = _q8_fixture_dict()
    payload["choices"][0]["message"]["content"] = json.dumps([
        {
            "name": "Example Graduate Research Assistantship in ML",
            "organization": "Example Global University",
            "url": "",
            "raw_details": "Master's research assistantship.",
            "citations": ["【turn0search1】"],
        },
        {
            "name": "Example Graduate Research Assistantship in ML",
            "organization": "Example Global University",
            "url": "https://example.org/graduate/ml-assistantship",
            "raw_details": "Full tuition waiver and stipend for graduate ML research assistants.",
            "objective_ids": ["o1"],
        },
    ])
    cands = extract_candidates_from_groq_response(payload)
    assert len(cands) == 1
    assert cands[0].url == "https://example.org/graduate/ml-assistantship"
    assert cands[0].objective_ids == ["o1"]
    assert cands[0].citations == ["【turn0search1】"]


def test_q8_url_resolution_declines_ambiguous_multi_domain_ties():
    from backend.app.discovery.extraction import extract_candidates_from_groq_response

    payload = {
        "choices": [
            {
                "message": {
                    "role": "assistant",
                    "content": (
                        "1. **Example Global AI Fellowship** [cite:global-ai]\n"
                        "Merit fellowship for Master's students.\n"
                    ),
                    "reasoning": "Ignore https://reasoning-only.example.net/ai",
                    "executed_tools": [
                        {
                            "index": 0,
                            "name": "browser_search",
                            "search_results": {
                                "results": [
                                    {
                                        "title": "Example Global AI Fellowship - North",
                                        "url": "https://north.example.edu/ai-fellowship",
                                        "content": "North fellowship details",
                                        "score": 90,
                                    },
                                    {
                                        "title": "Example Global AI Fellowship - South",
                                        "url": "https://south.example.org/ai-fellowship",
                                        "content": "South fellowship details",
                                        "score": 89,
                                    },
                                ]
                            },
                        }
                    ],
                }
            }
        ],
        "usage": {"total_tokens": 180},
    }
    cands = extract_candidates_from_groq_response(payload)
    assert len(cands) == 1
    assert cands[0].url is None
    assert cands[0].citations == ["[cite:global-ai]"]
